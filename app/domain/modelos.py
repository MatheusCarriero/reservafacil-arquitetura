from dataclasses import dataclass
from datetime import datetime

from app.domain.estados_reserva import (
    EstadoReserva,
    StatusReserva,
    estado_da_reserva,
)


@dataclass(frozen=True, slots=True)
class Usuario:
    id: int
    nome: str
    email: str


@dataclass(frozen=True, slots=True)
class Sala:
    id: int
    nome: str
    capacidade: int
    ativa: bool = True


@dataclass(frozen=True, slots=True)
class SolicitacaoReserva:
    usuario_id: int
    sala_id: int
    inicio: datetime
    fim: datetime


@dataclass(frozen=True, slots=True)
class ContextoPoliticaReserva:
    quantidade_reservas_ativas_usuario: int


@dataclass(frozen=True, slots=True)
class Reserva:
    id: int
    usuario_id: int
    sala_id: int
    inicio: datetime
    fim: datetime
    status: StatusReserva = StatusReserva.ATIVA

    @property
    def estado(self) -> EstadoReserva:
        return estado_da_reserva(self.status)

    def cancelar(self, agora: datetime) -> "Reserva":
        return self.estado.cancelar(self, agora)

    def concluir(self, agora: datetime) -> "Reserva":
        return self.estado.concluir(self, agora)
