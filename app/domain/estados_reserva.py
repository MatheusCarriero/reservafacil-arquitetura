"""Estados de uma reserva, implementados com o padrao State.

Cada estado decide quais transicoes sao permitidas. Assim, a regra
"o que pode ser feito com uma reserva" fica em uma classe por estado,
e nao espalhada em condicionais pelo servico e pela API.
"""

from __future__ import annotations

from abc import ABC
from dataclasses import replace
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, ClassVar

from app.domain.excecoes import TransicaoReservaInvalidaError

if TYPE_CHECKING:
    from app.domain.modelos import Reserva


class StatusReserva(StrEnum):
    ATIVA = "ativa"
    CANCELADA = "cancelada"
    CONCLUIDA = "concluida"


class EstadoReserva(ABC):
    """Por padrao, nenhuma transicao e permitida."""

    status: ClassVar[StatusReserva]

    def cancelar(self, reserva: Reserva, agora: datetime) -> Reserva:
        raise TransicaoReservaInvalidaError(
            f"Uma reserva {self.status.value} nao pode ser cancelada."
        )

    def concluir(self, reserva: Reserva, agora: datetime) -> Reserva:
        raise TransicaoReservaInvalidaError(
            f"Uma reserva {self.status.value} nao pode ser concluida."
        )


class EstadoAtiva(EstadoReserva):
    status = StatusReserva.ATIVA

    def cancelar(self, reserva: Reserva, agora: datetime) -> Reserva:
        if agora >= reserva.inicio:
            raise TransicaoReservaInvalidaError(
                "Uma reserva so pode ser cancelada antes do horario de inicio."
            )
        return replace(reserva, status=StatusReserva.CANCELADA)

    def concluir(self, reserva: Reserva, agora: datetime) -> Reserva:
        if agora < reserva.fim:
            raise TransicaoReservaInvalidaError(
                "Uma reserva so pode ser concluida apos o horario de fim."
            )
        return replace(reserva, status=StatusReserva.CONCLUIDA)


class EstadoCancelada(EstadoReserva):
    status = StatusReserva.CANCELADA


class EstadoConcluida(EstadoReserva):
    status = StatusReserva.CONCLUIDA


_ESTADOS: dict[StatusReserva, EstadoReserva] = {
    estado.status: estado
    for estado in (EstadoAtiva(), EstadoCancelada(), EstadoConcluida())
}


def estado_da_reserva(status: StatusReserva) -> EstadoReserva:
    return _ESTADOS[status]
