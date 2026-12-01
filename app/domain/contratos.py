from collections.abc import Callable
from datetime import datetime
from typing import Protocol

from app.domain.estados_reserva import StatusReserva
from app.domain.eventos import EventoReserva
from app.domain.modelos import (
    ContextoPoliticaReserva,
    Reserva,
    Sala,
    SolicitacaoReserva,
    Usuario,
)

ValidadorContextoReserva = Callable[[ContextoPoliticaReserva], None]


class RepositorioUsuarios(Protocol):
    def criar(self, nome: str, email: str) -> Usuario: ...

    def obter(self, usuario_id: int) -> Usuario | None: ...

    def obter_por_email(self, email: str) -> Usuario | None: ...

    def listar(self) -> list[Usuario]: ...


class RepositorioSalas(Protocol):
    def criar(self, nome: str, capacidade: int) -> Sala: ...

    def obter(self, sala_id: int) -> Sala | None: ...

    def listar(self, apenas_ativas: bool = False) -> list[Sala]: ...


class RepositorioReservas(Protocol):
    def existe_conflito(
        self,
        sala_id: int,
        inicio: datetime,
        fim: datetime,
    ) -> bool: ...

    def criar_se_disponivel(
        self,
        solicitacao: SolicitacaoReserva,
        validar_contexto: ValidadorContextoReserva | None = None,
    ) -> int | None: ...

    def obter(self, reserva_id: int) -> Reserva | None: ...

    def listar(
        self,
        usuario_id: int | None = None,
        sala_id: int | None = None,
        status: StatusReserva | None = None,
    ) -> list[Reserva]: ...

    def contar_ativas_por_usuario(self, usuario_id: int) -> int: ...

    def atualizar_status(
        self,
        reserva_id: int,
        status_atual: StatusReserva,
        novo_status: StatusReserva,
    ) -> bool: ...


class PoliticaReserva(Protocol):
    def validar(
        self,
        solicitacao: SolicitacaoReserva,
        contexto: ContextoPoliticaReserva,
    ) -> None: ...


class ObservadorReserva(Protocol):
    def notificar(self, evento: EventoReserva) -> None: ...


class PublicadorEventosReserva(Protocol):
    def registrar(self, observador: ObservadorReserva) -> None: ...

    def publicar(self, evento: EventoReserva) -> None: ...
