from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.application.servico_reservas import ServicoReservas
from app.domain.estados_reserva import StatusReserva
from app.domain.eventos import EventoReserva, TipoEventoReserva
from app.domain.excecoes import (
    ConflitoHorarioError,
    HorarioReservaInvalidoError,
    ReservaNaoEncontradaError,
    ReservaRejeitadaPorPoliticaError,
    SalaInativaError,
    SalaNaoEncontradaError,
    TransicaoReservaInvalidaError,
    UsuarioNaoEncontradoError,
)
from app.domain.modelos import ContextoPoliticaReserva, SolicitacaoReserva
from app.infrastructure.database import Database
from app.infrastructure.publicador_eventos import PublicadorEventosEmMemoria
from app.infrastructure.repositorios.repositorio_reservas_sqlite import (
    RepositorioReservasSQLite,
)
from app.infrastructure.repositorios.repositorio_salas_sqlite import (
    RepositorioSalasSQLite,
)
from app.infrastructure.repositorios.repositorio_usuarios_sqlite import (
    RepositorioUsuariosSQLite,
)

AGORA = datetime(2026, 12, 1, 8, 0, tzinfo=UTC)
INICIO = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
FIM = INICIO + timedelta(hours=1)


class RelogioControlado:
    def __init__(self, agora: datetime) -> None:
        self.agora = agora

    def __call__(self) -> datetime:
        return self.agora


class ObservadorGravador:
    def __init__(self) -> None:
        self.recebidos: list[EventoReserva] = []

    def notificar(self, evento: EventoReserva) -> None:
        self.recebidos.append(evento)


class PoliticaQueRejeita:
    def __init__(self) -> None:
        self.contextos: list[ContextoPoliticaReserva] = []

    def validar(
        self,
        solicitacao: SolicitacaoReserva,
        contexto: ContextoPoliticaReserva,
    ) -> None:
        self.contextos.append(contexto)
        raise ReservaRejeitadaPorPoliticaError("Limite de reservas atingido.")


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "servico.db")
    database.inicializar()
    return database


@pytest.fixture
def relogio():
    return RelogioControlado(AGORA)


@pytest.fixture
def observador():
    return ObservadorGravador()


def criar_servico(database, relogio, observador, politicas=()) -> ServicoReservas:
    publicador = PublicadorEventosEmMemoria()
    publicador.registrar(observador)
    return ServicoReservas(
        reservas=RepositorioReservasSQLite(database),
        usuarios=RepositorioUsuariosSQLite(database),
        salas=RepositorioSalasSQLite(database),
        publicador=publicador,
        politicas=politicas,
        relogio=relogio,
    )


@pytest.fixture
def servico(database, relogio, observador):
    return criar_servico(database, relogio, observador)


@pytest.fixture
def usuario_id(database):
    return RepositorioUsuariosSQLite(database).criar("Ana", "ana@exemplo.com").id


@pytest.fixture
def sala_id(database):
    return RepositorioSalasSQLite(database).criar("Sala 01", 10).id


def solicitar(
    usuario_id: int,
    sala_id: int,
    inicio: datetime = INICIO,
    fim: datetime = FIM,
) -> SolicitacaoReserva:
    return SolicitacaoReserva(
        usuario_id=usuario_id,
        sala_id=sala_id,
        inicio=inicio,
        fim=fim,
    )


def test_criar_reserva_persiste_e_publica_evento(
    servico, observador, usuario_id, sala_id
):
    reserva = servico.criar(solicitar(usuario_id, sala_id))

    assert reserva.status == StatusReserva.ATIVA
    assert servico.obter(reserva.id) == reserva
    assert observador.recebidos == [
        EventoReserva(
            tipo=TipoEventoReserva.CRIADA,
            reserva_id=reserva.id,
            usuario_id=usuario_id,
            sala_id=sala_id,
            ocorrido_em=AGORA,
        )
    ]


def test_criar_reserva_normaliza_horarios_para_utc(servico, usuario_id, sala_id):
    brasilia = timezone(timedelta(hours=-3))

    reserva = servico.criar(
        solicitar(
            usuario_id,
            sala_id,
            INICIO.astimezone(brasilia),
            FIM.astimezone(brasilia),
        )
    )

    assert reserva.inicio == INICIO
    assert reserva.inicio.utcoffset() == timedelta(0)
    assert servico.obter(reserva.id).inicio == INICIO


def test_horario_sobreposto_e_rejeitado_sem_novo_evento(
    servico, observador, usuario_id, sala_id
):
    servico.criar(solicitar(usuario_id, sala_id))

    with pytest.raises(ConflitoHorarioError):
        servico.criar(
            solicitar(usuario_id, sala_id, INICIO + timedelta(minutes=30), FIM)
        )

    assert len(servico.listar(sala_id=sala_id)) == 1
    assert len(observador.recebidos) == 1


def test_usuario_inexistente_e_rejeitado(servico, sala_id):
    with pytest.raises(UsuarioNaoEncontradoError):
        servico.criar(solicitar(999, sala_id))


def test_sala_inexistente_e_rejeitada(servico, usuario_id):
    with pytest.raises(SalaNaoEncontradaError):
        servico.criar(solicitar(usuario_id, 999))


def test_sala_inativa_nao_aceita_reserva(database, servico, usuario_id, sala_id):
    with database.conectar() as connection:
        connection.execute("UPDATE salas SET ativa = 0 WHERE id = ?", (sala_id,))

    with pytest.raises(SalaInativaError):
        servico.criar(solicitar(usuario_id, sala_id))


@pytest.mark.parametrize(
    ("inicio", "fim"),
    [
        (INICIO, INICIO),
        (FIM, INICIO),
        (datetime(2026, 12, 2, 10, 0), datetime(2026, 12, 2, 11, 0)),
        (AGORA, AGORA + timedelta(hours=1)),
        (AGORA - timedelta(hours=2), AGORA - timedelta(hours=1)),
    ],
)
def test_horarios_invalidos_sao_rejeitados(servico, usuario_id, sala_id, inicio, fim):
    with pytest.raises(HorarioReservaInvalidoError):
        servico.criar(solicitar(usuario_id, sala_id, inicio, fim))

    assert servico.listar() == []


def test_politica_que_rejeita_impede_a_persistencia(
    database, relogio, observador, usuario_id, sala_id
):
    politica = PoliticaQueRejeita()
    servico = criar_servico(database, relogio, observador, politicas=[politica])

    with pytest.raises(ReservaRejeitadaPorPoliticaError):
        servico.criar(solicitar(usuario_id, sala_id))

    assert politica.contextos == [
        ContextoPoliticaReserva(quantidade_reservas_ativas_usuario=0)
    ]
    assert servico.listar() == []
    assert observador.recebidos == []


def test_cancelar_reserva_atualiza_estado_e_publica_evento(
    servico, observador, usuario_id, sala_id
):
    reserva = servico.criar(solicitar(usuario_id, sala_id))

    cancelada = servico.cancelar(reserva.id)

    assert cancelada.status == StatusReserva.CANCELADA
    assert servico.obter(reserva.id).status == StatusReserva.CANCELADA
    assert [evento.tipo for evento in observador.recebidos] == [
        TipoEventoReserva.CRIADA,
        TipoEventoReserva.CANCELADA,
    ]
    assert servico.verificar_disponibilidade(sala_id, INICIO, FIM) is True


def test_reserva_cancelada_nao_pode_ser_cancelada_novamente(
    servico, observador, usuario_id, sala_id
):
    reserva = servico.criar(solicitar(usuario_id, sala_id))
    servico.cancelar(reserva.id)

    with pytest.raises(TransicaoReservaInvalidaError):
        servico.cancelar(reserva.id)

    assert len(observador.recebidos) == 2


def test_cancelamento_apos_o_inicio_e_bloqueado(servico, relogio, usuario_id, sala_id):
    reserva = servico.criar(solicitar(usuario_id, sala_id))
    relogio.agora = INICIO

    with pytest.raises(TransicaoReservaInvalidaError):
        servico.cancelar(reserva.id)

    assert servico.obter(reserva.id).status == StatusReserva.ATIVA


def test_concluir_reserva_apos_o_fim(servico, relogio, usuario_id, sala_id):
    reserva = servico.criar(solicitar(usuario_id, sala_id))

    with pytest.raises(TransicaoReservaInvalidaError):
        servico.concluir(reserva.id)

    relogio.agora = FIM
    concluida = servico.concluir(reserva.id)

    assert concluida.status == StatusReserva.CONCLUIDA
    assert servico.obter(reserva.id).status == StatusReserva.CONCLUIDA
    with pytest.raises(TransicaoReservaInvalidaError):
        servico.cancelar(reserva.id)


def test_transicao_concorrente_e_detectada(
    database, servico, observador, usuario_id, sala_id
):
    reserva = servico.criar(solicitar(usuario_id, sala_id))
    repositorio = RepositorioReservasSQLite(database)

    class RepositorioComAlteracaoConcorrente(RepositorioReservasSQLite):
        def obter(self, reserva_id):
            # Le a versao ativa e, em seguida, outra operacao cancela a reserva.
            lida = super().obter(reserva_id)
            repositorio.atualizar_status(
                reserva_id, StatusReserva.ATIVA, StatusReserva.CANCELADA
            )
            return lida

    servico._reservas = RepositorioComAlteracaoConcorrente(database)

    with pytest.raises(TransicaoReservaInvalidaError):
        servico.cancelar(reserva.id)

    assert len(observador.recebidos) == 1


def test_reserva_inexistente(servico):
    with pytest.raises(ReservaNaoEncontradaError):
        servico.obter(999)
    with pytest.raises(ReservaNaoEncontradaError):
        servico.cancelar(999)


def test_verificar_disponibilidade(servico, usuario_id, sala_id):
    assert servico.verificar_disponibilidade(sala_id, INICIO, FIM) is True

    servico.criar(solicitar(usuario_id, sala_id))

    assert servico.verificar_disponibilidade(sala_id, INICIO, FIM) is False
    assert (
        servico.verificar_disponibilidade(sala_id, FIM, FIM + timedelta(hours=1))
        is True
    )


def test_disponibilidade_valida_sala_e_periodo(servico, sala_id):
    with pytest.raises(SalaNaoEncontradaError):
        servico.verificar_disponibilidade(999, INICIO, FIM)
    with pytest.raises(HorarioReservaInvalidoError):
        servico.verificar_disponibilidade(sala_id, FIM, INICIO)
