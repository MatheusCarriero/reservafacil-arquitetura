from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from app.domain.contratos import (
    PoliticaReserva,
    PublicadorEventosReserva,
    RepositorioReservas,
    RepositorioSalas,
    RepositorioUsuarios,
    ValidadorContextoReserva,
)
from app.domain.estados_reserva import StatusReserva
from app.domain.eventos import EventoReserva, TipoEventoReserva
from app.domain.excecoes import (
    ConflitoHorarioError,
    HorarioReservaInvalidoError,
    ReservaNaoEncontradaError,
    SalaInativaError,
    SalaNaoEncontradaError,
    TransicaoReservaInvalidaError,
    UsuarioNaoEncontradoError,
)
from app.domain.modelos import (
    ContextoPoliticaReserva,
    Reserva,
    Sala,
    SolicitacaoReserva,
)

Relogio = Callable[[], datetime]


def relogio_utc() -> datetime:
    return datetime.now(UTC)


class ServicoReservas:
    """Coordena os casos de uso de reserva.

    Depende apenas dos contratos do dominio, o que permite trocar o
    SQLite, as politicas e o publicador sem alterar esta classe.
    """

    def __init__(
        self,
        reservas: RepositorioReservas,
        usuarios: RepositorioUsuarios,
        salas: RepositorioSalas,
        publicador: PublicadorEventosReserva,
        politicas: Sequence[PoliticaReserva] = (),
        relogio: Relogio = relogio_utc,
    ) -> None:
        self._reservas = reservas
        self._usuarios = usuarios
        self._salas = salas
        self._publicador = publicador
        self._politicas = tuple(politicas)
        self._relogio = relogio

    def criar(self, solicitacao: SolicitacaoReserva) -> Reserva:
        solicitacao = self._normalizar_periodo(solicitacao)
        self._validar_horario(solicitacao.inicio, solicitacao.fim)
        self._garantir_usuario(solicitacao.usuario_id)
        self._garantir_sala_ativa(solicitacao.sala_id)

        reserva_id = self._reservas.criar_se_disponivel(
            solicitacao,
            validar_contexto=self._validador_de_politicas(solicitacao),
        )
        if reserva_id is None:
            raise ConflitoHorarioError(
                "A sala ja possui reserva em horario sobreposto."
            )

        reserva = Reserva(
            id=reserva_id,
            usuario_id=solicitacao.usuario_id,
            sala_id=solicitacao.sala_id,
            inicio=solicitacao.inicio,
            fim=solicitacao.fim,
            status=StatusReserva.ATIVA,
        )
        self._publicar(TipoEventoReserva.CRIADA, reserva)
        return reserva

    def verificar_disponibilidade(
        self,
        sala_id: int,
        inicio: datetime,
        fim: datetime,
    ) -> bool:
        self._validar_periodo(inicio, fim)
        self._garantir_sala(sala_id)
        return not self._reservas.existe_conflito(
            sala_id,
            inicio.astimezone(UTC),
            fim.astimezone(UTC),
        )

    def obter(self, reserva_id: int) -> Reserva:
        reserva = self._reservas.obter(reserva_id)
        if reserva is None:
            raise ReservaNaoEncontradaError("Reserva nao encontrada.")
        return reserva

    def listar(
        self,
        usuario_id: int | None = None,
        sala_id: int | None = None,
        status: StatusReserva | None = None,
    ) -> list[Reserva]:
        return self._reservas.listar(
            usuario_id=usuario_id,
            sala_id=sala_id,
            status=status,
        )

    def cancelar(self, reserva_id: int) -> Reserva:
        reserva = self.obter(reserva_id)
        cancelada = reserva.cancelar(self._relogio())
        self._salvar_transicao(reserva, cancelada)
        self._publicar(TipoEventoReserva.CANCELADA, cancelada)
        return cancelada

    def concluir(self, reserva_id: int) -> Reserva:
        reserva = self.obter(reserva_id)
        concluida = reserva.concluir(self._relogio())
        self._salvar_transicao(reserva, concluida)
        return concluida

    @staticmethod
    def _normalizar_periodo(solicitacao: SolicitacaoReserva) -> SolicitacaoReserva:
        ServicoReservas._validar_periodo(solicitacao.inicio, solicitacao.fim)
        return SolicitacaoReserva(
            usuario_id=solicitacao.usuario_id,
            sala_id=solicitacao.sala_id,
            inicio=solicitacao.inicio.astimezone(UTC),
            fim=solicitacao.fim.astimezone(UTC),
        )

    @staticmethod
    def _validar_periodo(inicio: datetime, fim: datetime) -> None:
        if inicio.tzinfo is None or fim.tzinfo is None:
            raise HorarioReservaInvalidoError(
                "Inicio e fim precisam informar o fuso horario."
            )
        if inicio >= fim:
            raise HorarioReservaInvalidoError(
                "O inicio da reserva deve ser anterior ao fim."
            )

    def _validar_horario(self, inicio: datetime, fim: datetime) -> None:
        if inicio <= self._relogio():
            raise HorarioReservaInvalidoError(
                "Nao e possivel criar reservas para horarios passados."
            )

    def _garantir_usuario(self, usuario_id: int) -> None:
        if self._usuarios.obter(usuario_id) is None:
            raise UsuarioNaoEncontradoError("Usuario nao encontrado.")

    def _garantir_sala(self, sala_id: int) -> Sala:
        sala = self._salas.obter(sala_id)
        if sala is None:
            raise SalaNaoEncontradaError("Sala nao encontrada.")
        return sala

    def _garantir_sala_ativa(self, sala_id: int) -> None:
        if not self._garantir_sala(sala_id).ativa:
            raise SalaInativaError("A sala esta inativa e nao aceita reservas.")

    def _validador_de_politicas(
        self,
        solicitacao: SolicitacaoReserva,
    ) -> ValidadorContextoReserva | None:
        # O servico nao conhece as politicas concretas (Strategy): apenas
        # aplica cada uma ao contexto que o repositorio calcula na transacao.
        if not self._politicas:
            return None

        def validar(contexto: ContextoPoliticaReserva) -> None:
            for politica in self._politicas:
                politica.validar(solicitacao, contexto)

        return validar

    def _salvar_transicao(self, anterior: Reserva, nova: Reserva) -> None:
        atualizou = self._reservas.atualizar_status(
            anterior.id,
            anterior.status,
            nova.status,
        )
        if not atualizou:
            raise TransicaoReservaInvalidaError(
                "A reserva foi alterada por outra operacao. Consulte-a novamente."
            )

    def _publicar(self, tipo: TipoEventoReserva, reserva: Reserva) -> None:
        self._publicador.publicar(
            EventoReserva(
                tipo=tipo,
                reserva_id=reserva.id,
                usuario_id=reserva.usuario_id,
                sala_id=reserva.sala_id,
                ocorrido_em=self._relogio(),
            )
        )
