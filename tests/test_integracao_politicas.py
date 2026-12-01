import threading
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import (
    ANTECEDENCIA_MAXIMA_RESERVA,
    DURACAO_MAXIMA_RESERVA,
    LIMITE_RESERVAS_ATIVAS_POR_USUARIO,
    obter_politicas_reserva,
    obter_servico_reservas,
)
from app.application.servico_reservas import ServicoReservas
from app.domain.eventos import EventoReserva
from app.domain.excecoes import ReservaRejeitadaPorPoliticaError
from app.domain.modelos import ContextoPoliticaReserva, SolicitacaoReserva
from app.domain.politicas_reserva import (
    PoliticaAntecedenciaMaxima,
    PoliticaDuracaoMaxima,
    PoliticaLimiteReservasAtivas,
)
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
from app.main import app

AGORA = datetime(2026, 12, 1, 8, 0, tzinfo=UTC)
INICIO = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)


class ObservadorGravador:
    def __init__(self) -> None:
        self.recebidos: list[EventoReserva] = []

    def notificar(self, evento: EventoReserva) -> None:
        self.recebidos.append(evento)


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "politicas.db")
    database.inicializar()
    return database


@pytest.fixture
def usuario_id(database):
    return RepositorioUsuariosSQLite(database).criar("Ana", "ana@exemplo.com").id


def criar_sala(database, nome: str = "Sala 01") -> int:
    return RepositorioSalasSQLite(database).criar(nome, 10).id


def criar_servico(database, politicas, observador=None) -> ServicoReservas:
    publicador = PublicadorEventosEmMemoria()
    if observador is not None:
        publicador.registrar(observador)
    return ServicoReservas(
        reservas=RepositorioReservasSQLite(database),
        usuarios=RepositorioUsuariosSQLite(database),
        salas=RepositorioSalasSQLite(database),
        publicador=publicador,
        politicas=politicas,
        relogio=lambda: AGORA,
    )


def solicitar(
    usuario_id: int,
    sala_id: int,
    inicio: datetime = INICIO,
    duracao: timedelta = timedelta(hours=1),
) -> SolicitacaoReserva:
    return SolicitacaoReserva(
        usuario_id=usuario_id,
        sala_id=sala_id,
        inicio=inicio,
        fim=inicio + duracao,
    )


def test_politica_que_recusa_nao_persiste_nem_publica(database, usuario_id):
    sala_id = criar_sala(database)
    observador = ObservadorGravador()
    servico = criar_servico(
        database,
        [PoliticaDuracaoMaxima(timedelta(hours=4))],
        observador,
    )

    with pytest.raises(ReservaRejeitadaPorPoliticaError):
        servico.criar(solicitar(usuario_id, sala_id, duracao=timedelta(hours=5)))

    assert servico.listar() == []
    assert observador.recebidos == []


@pytest.mark.parametrize(
    ("politicas", "aceita"),
    [
        ([], True),
        ([PoliticaDuracaoMaxima(timedelta(hours=6))], True),
        ([PoliticaDuracaoMaxima(timedelta(hours=4))], False),
        ([PoliticaLimiteReservasAtivas(1)], True),
        ([PoliticaAntecedenciaMaxima(timedelta(hours=12), lambda: AGORA)], False),
    ],
)
def test_servico_usa_a_estrategia_configurada(database, usuario_id, politicas, aceita):
    sala_id = criar_sala(database)
    servico = criar_servico(database, politicas)
    solicitacao = solicitar(usuario_id, sala_id, duracao=timedelta(hours=5))

    if aceita:
        assert servico.criar(solicitacao).id > 0
    else:
        with pytest.raises(ReservaRejeitadaPorPoliticaError):
            servico.criar(solicitacao)


def test_varias_politicas_sao_aplicadas_em_conjunto(database, usuario_id):
    sala_id = criar_sala(database)
    servico = criar_servico(
        database,
        [
            PoliticaDuracaoMaxima(timedelta(hours=4)),
            PoliticaLimiteReservasAtivas(1),
        ],
    )

    servico.criar(solicitar(usuario_id, sala_id))

    with pytest.raises(ReservaRejeitadaPorPoliticaError, match="1 reserva"):
        servico.criar(solicitar(usuario_id, sala_id, INICIO + timedelta(hours=2)))


def test_limite_considera_apenas_reservas_ativas(database, usuario_id):
    sala_id = criar_sala(database)
    servico = criar_servico(database, [PoliticaLimiteReservasAtivas(2)])
    primeira = servico.criar(solicitar(usuario_id, sala_id))
    servico.criar(solicitar(usuario_id, sala_id, INICIO + timedelta(hours=2)))
    terceira = solicitar(usuario_id, sala_id, INICIO + timedelta(hours=4))

    with pytest.raises(ReservaRejeitadaPorPoliticaError):
        servico.criar(terceira)

    servico.cancelar(primeira.id)

    assert servico.criar(terceira).id > 0


def test_limite_e_respeitado_com_pedidos_simultaneos(database, usuario_id):
    quantidade = 8
    salas = [criar_sala(database, f"Sala {numero}") for numero in range(quantidade)]
    barreira = threading.Barrier(quantidade)
    criadas: list[int] = []
    recusadas: list[ReservaRejeitadaPorPoliticaError] = []
    erros: list[BaseException] = []
    trava = threading.Lock()

    def reservar(sala_id: int) -> None:
        servico = criar_servico(database, [PoliticaLimiteReservasAtivas(1)])
        try:
            barreira.wait()
            reserva = servico.criar(solicitar(usuario_id, sala_id))
        except ReservaRejeitadaPorPoliticaError as recusa:
            with trava:
                recusadas.append(recusa)
            return
        except BaseException as error:
            with trava:
                erros.append(error)
            return
        with trava:
            criadas.append(reserva.id)

    threads = [threading.Thread(target=reservar, args=(sala,)) for sala in salas]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert erros == []
    assert len(criadas) == 1
    assert len(recusadas) == quantidade - 1
    repositorio = RepositorioReservasSQLite(database)
    assert repositorio.contar_ativas_por_usuario(usuario_id) == 1


def test_repositorio_entrega_o_contexto_e_desfaz_se_a_politica_recusar(
    database, usuario_id
):
    sala_id = criar_sala(database)
    repositorio = RepositorioReservasSQLite(database)
    repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))
    contextos: list[ContextoPoliticaReserva] = []

    def recusar(contexto: ContextoPoliticaReserva) -> None:
        contextos.append(contexto)
        raise ReservaRejeitadaPorPoliticaError("recusada")

    with pytest.raises(ReservaRejeitadaPorPoliticaError):
        repositorio.criar_se_disponivel(
            solicitar(usuario_id, sala_id, INICIO + timedelta(hours=2)),
            validar_contexto=recusar,
        )

    assert contextos == [ContextoPoliticaReserva(quantidade_reservas_ativas_usuario=1)]
    assert len(repositorio.listar()) == 1


def test_composicao_registra_as_politicas_padrao():
    esperadas = [
        PoliticaDuracaoMaxima,
        PoliticaLimiteReservasAtivas,
        PoliticaAntecedenciaMaxima,
    ]

    assert [type(politica) for politica in obter_politicas_reserva()] == esperadas
    assert [type(p) for p in obter_servico_reservas()._politicas] == esperadas


def _horario(dias: float, horas: float = 1) -> tuple[str, str]:
    inicio = (datetime.now(UTC) + timedelta(days=dias)).replace(microsecond=0)
    return inicio.isoformat(), (inicio + timedelta(hours=horas)).isoformat()


def test_api_aplica_as_politicas_padrao():
    with TestClient(app) as client:
        usuario = client.post(
            "/usuarios",
            json={"nome": "Ana", "email": "ana@exemplo.com"},
        ).json()["id"]
        sala = client.post("/salas", json={"nome": "Sala 01", "capacidade": 5}).json()[
            "id"
        ]

        def reservar(inicio: str, fim: str):
            return client.post(
                "/reservas",
                json={
                    "usuario_id": usuario,
                    "sala_id": sala,
                    "inicio": inicio,
                    "fim": fim,
                },
            )

        horas_acima = DURACAO_MAXIMA_RESERVA / timedelta(hours=1) + 1
        longa = reservar(*_horario(1, horas=horas_acima))
        assert longa.status_code == 422
        assert "duracao maxima" in longa.json()["detail"]

        dias_acima = ANTECEDENCIA_MAXIMA_RESERVA.days + 1
        distante = reservar(*_horario(dias_acima))
        assert distante.status_code == 422
        assert "antecedencia" in distante.json()["detail"]

        for dia in range(LIMITE_RESERVAS_ATIVAS_POR_USUARIO):
            assert reservar(*_horario(dia + 1)).status_code == 201
        excedente = reservar(*_horario(LIMITE_RESERVAS_ATIVAS_POR_USUARIO + 1))
        assert excedente.status_code == 422
        assert "limite" in excedente.json()["detail"]

        assert len(client.get("/reservas").json()) == LIMITE_RESERVAS_ATIVAS_POR_USUARIO
