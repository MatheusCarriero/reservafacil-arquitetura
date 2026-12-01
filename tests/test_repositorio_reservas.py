import threading
from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.domain.estados_reserva import StatusReserva
from app.domain.modelos import SolicitacaoReserva
from app.infrastructure.database import Database
from app.infrastructure.repositorios.repositorio_reservas_sqlite import (
    RepositorioReservasSQLite,
)
from app.infrastructure.repositorios.repositorio_salas_sqlite import (
    RepositorioSalasSQLite,
)
from app.infrastructure.repositorios.repositorio_usuarios_sqlite import (
    RepositorioUsuariosSQLite,
)

INICIO = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
FIM = INICIO + timedelta(hours=1)


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "reservas.db")
    database.inicializar()
    return database


@pytest.fixture
def repositorio(database):
    return RepositorioReservasSQLite(database)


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


def test_criar_e_obter_reserva(repositorio, usuario_id, sala_id):
    reserva_id = repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))

    reserva = repositorio.obter(reserva_id)

    assert reserva is not None
    assert reserva.usuario_id == usuario_id
    assert reserva.sala_id == sala_id
    assert reserva.inicio == INICIO
    assert reserva.fim == FIM
    assert reserva.inicio.tzinfo is not None
    assert reserva.status == StatusReserva.ATIVA


def test_obter_reserva_inexistente_retorna_none(repositorio):
    assert repositorio.obter(999) is None


@pytest.mark.parametrize(
    ("inicio", "fim"),
    [
        (INICIO, FIM),
        (INICIO - timedelta(minutes=30), INICIO + timedelta(minutes=1)),
        (FIM - timedelta(minutes=1), FIM + timedelta(minutes=30)),
        (INICIO + timedelta(minutes=10), FIM - timedelta(minutes=10)),
        (INICIO - timedelta(hours=1), FIM + timedelta(hours=1)),
    ],
)
def test_horario_sobreposto_nao_e_criado(repositorio, usuario_id, sala_id, inicio, fim):
    repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))

    assert repositorio.existe_conflito(sala_id, inicio, fim) is True
    assert (
        repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id, inicio, fim))
        is None
    )
    assert len(repositorio.listar(sala_id=sala_id)) == 1


def test_reservas_consecutivas_sao_permitidas(repositorio, usuario_id, sala_id):
    repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))

    seguinte = repositorio.criar_se_disponivel(
        solicitar(usuario_id, sala_id, FIM, FIM + timedelta(hours=1))
    )
    anterior = repositorio.criar_se_disponivel(
        solicitar(usuario_id, sala_id, INICIO - timedelta(hours=1), INICIO)
    )

    assert seguinte is not None
    assert anterior is not None


def test_mesmo_horario_em_salas_diferentes(database, repositorio, usuario_id, sala_id):
    outra_sala_id = RepositorioSalasSQLite(database).criar("Sala 02", 5).id

    assert repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))
    assert repositorio.criar_se_disponivel(solicitar(usuario_id, outra_sala_id))


def test_conflito_considera_fusos_horarios_diferentes(repositorio, usuario_id, sala_id):
    repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))
    brasilia = timezone(timedelta(hours=-3))
    mesmo_periodo_em_brasilia = INICIO.astimezone(brasilia)

    assert (
        repositorio.criar_se_disponivel(
            solicitar(
                usuario_id,
                sala_id,
                mesmo_periodo_em_brasilia,
                mesmo_periodo_em_brasilia + timedelta(minutes=30),
            )
        )
        is None
    )


def test_reserva_cancelada_libera_o_horario(repositorio, usuario_id, sala_id):
    reserva_id = repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))
    repositorio.atualizar_status(
        reserva_id, StatusReserva.ATIVA, StatusReserva.CANCELADA
    )

    assert repositorio.existe_conflito(sala_id, INICIO, FIM) is False
    assert repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))


def test_reservas_simultaneas_nao_geram_conflito_persistido(
    database, usuario_id, sala_id
):
    quantidade = 8
    barreira = threading.Barrier(quantidade)
    resultados: list[int | None] = []
    erros: list[BaseException] = []
    trava_resultados = threading.Lock()

    def reservar() -> None:
        repositorio = RepositorioReservasSQLite(database)
        try:
            barreira.wait()
            resultado = repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))
        except BaseException as error:
            with trava_resultados:
                erros.append(error)
            return
        with trava_resultados:
            resultados.append(resultado)

    threads = [threading.Thread(target=reservar) for _ in range(quantidade)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert erros == []
    assert len([r for r in resultados if r is not None]) == 1
    assert resultados.count(None) == quantidade - 1
    assert len(RepositorioReservasSQLite(database).listar(sala_id=sala_id)) == 1


def test_atualizar_status_exige_status_atual(repositorio, usuario_id, sala_id):
    reserva_id = repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))

    assert repositorio.atualizar_status(
        reserva_id, StatusReserva.ATIVA, StatusReserva.CANCELADA
    )
    assert not repositorio.atualizar_status(
        reserva_id, StatusReserva.ATIVA, StatusReserva.CONCLUIDA
    )
    assert repositorio.obter(reserva_id).status == StatusReserva.CANCELADA


def test_listar_com_filtros_e_contar_ativas(database, repositorio, usuario_id, sala_id):
    outro_usuario_id = (
        RepositorioUsuariosSQLite(database).criar("Bruno", "bruno@exemplo.com").id
    )
    primeira = repositorio.criar_se_disponivel(solicitar(usuario_id, sala_id))
    repositorio.criar_se_disponivel(
        solicitar(usuario_id, sala_id, FIM, FIM + timedelta(hours=1))
    )
    repositorio.criar_se_disponivel(
        solicitar(
            outro_usuario_id,
            sala_id,
            FIM + timedelta(hours=1),
            FIM + timedelta(hours=2),
        )
    )
    repositorio.atualizar_status(primeira, StatusReserva.ATIVA, StatusReserva.CANCELADA)

    assert len(repositorio.listar()) == 3
    assert len(repositorio.listar(usuario_id=usuario_id)) == 2
    assert [r.id for r in repositorio.listar(status=StatusReserva.CANCELADA)] == [
        primeira
    ]
    assert repositorio.contar_ativas_por_usuario(usuario_id) == 1
    assert repositorio.contar_ativas_por_usuario(outro_usuario_id) == 1


def test_data_sem_fuso_horario_e_rejeitada(repositorio, usuario_id, sala_id):
    with pytest.raises(ValueError):
        repositorio.criar_se_disponivel(
            solicitar(usuario_id, sala_id, datetime(2026, 12, 2, 10), FIM)
        )


def test_usuario_inexistente_viola_chave_estrangeira(repositorio, sala_id):
    with pytest.raises(ValueError):
        repositorio.criar_se_disponivel(solicitar(999, sala_id))
