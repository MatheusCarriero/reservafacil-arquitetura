from datetime import UTC, datetime, timedelta

import pytest

from app.domain.estados_reserva import (
    EstadoAtiva,
    EstadoCancelada,
    EstadoConcluida,
    StatusReserva,
    estado_da_reserva,
)
from app.domain.excecoes import TransicaoReservaInvalidaError
from app.domain.modelos import Reserva

INICIO = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
FIM = INICIO + timedelta(hours=1)


def criar_reserva(status: StatusReserva = StatusReserva.ATIVA) -> Reserva:
    return Reserva(
        id=1,
        usuario_id=2,
        sala_id=3,
        inicio=INICIO,
        fim=FIM,
        status=status,
    )


@pytest.mark.parametrize(
    ("status", "classe"),
    [
        (StatusReserva.ATIVA, EstadoAtiva),
        (StatusReserva.CANCELADA, EstadoCancelada),
        (StatusReserva.CONCLUIDA, EstadoConcluida),
    ],
)
def test_cada_status_possui_um_estado(status, classe):
    assert isinstance(estado_da_reserva(status), classe)
    assert isinstance(criar_reserva(status).estado, classe)


def test_reserva_ativa_pode_ser_cancelada_antes_do_inicio():
    reserva = criar_reserva()

    cancelada = reserva.cancelar(INICIO - timedelta(minutes=1))

    assert cancelada.status == StatusReserva.CANCELADA
    assert cancelada.id == reserva.id
    assert reserva.status == StatusReserva.ATIVA


@pytest.mark.parametrize("agora", [INICIO, INICIO + timedelta(minutes=30), FIM])
def test_reserva_ativa_nao_pode_ser_cancelada_apos_o_inicio(agora):
    with pytest.raises(TransicaoReservaInvalidaError):
        criar_reserva().cancelar(agora)


@pytest.mark.parametrize("agora", [FIM, FIM + timedelta(days=1)])
def test_reserva_ativa_pode_ser_concluida_apos_o_fim(agora):
    concluida = criar_reserva().concluir(agora)

    assert concluida.status == StatusReserva.CONCLUIDA


def test_reserva_ativa_nao_pode_ser_concluida_antes_do_fim():
    with pytest.raises(TransicaoReservaInvalidaError):
        criar_reserva().concluir(FIM - timedelta(seconds=1))


@pytest.mark.parametrize(
    "status",
    [StatusReserva.CANCELADA, StatusReserva.CONCLUIDA],
)
def test_estados_finais_nao_aceitam_transicoes(status):
    reserva = criar_reserva(status)

    with pytest.raises(TransicaoReservaInvalidaError):
        reserva.cancelar(INICIO - timedelta(days=1))
    with pytest.raises(TransicaoReservaInvalidaError):
        reserva.concluir(FIM + timedelta(days=1))
