from datetime import datetime
from typing import Protocol

from app.domain.eventos import EventoReserva
from app.domain.modelos import (
    ContextoPoliticaReserva,
    Sala,
    SolicitacaoReserva,
    Usuario,
)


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
    ) -> int | None: ...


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
