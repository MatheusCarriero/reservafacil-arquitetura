"""Politicas de reserva, implementadas com o padrao Strategy.

Cada politica e uma estrategia independente que segue o contrato
`PoliticaReserva`. O servico de reservas recebe uma lista de politicas
e aplica todas, sem conhecer as classes concretas. Para criar uma nova
regra, basta escrever outra classe e registra-la na composicao da
aplicacao.
"""

from collections.abc import Callable
from datetime import datetime, timedelta

from app.domain.excecoes import ReservaRejeitadaPorPoliticaError
from app.domain.modelos import ContextoPoliticaReserva, SolicitacaoReserva


def _descrever(duracao: timedelta) -> str:
    horas, resto = divmod(int(duracao.total_seconds()), 3600)
    minutos = resto // 60
    if horas and minutos:
        return f"{horas}h{minutos:02d}min"
    if horas:
        return f"{horas}h"
    return f"{minutos}min"


class PoliticaDuracaoMaxima:
    """Recusa reservas mais longas que o limite configurado."""

    def __init__(self, duracao_maxima: timedelta) -> None:
        if duracao_maxima <= timedelta(0):
            raise ValueError("A duracao maxima deve ser positiva.")
        self.duracao_maxima = duracao_maxima

    def validar(
        self,
        solicitacao: SolicitacaoReserva,
        contexto: ContextoPoliticaReserva,
    ) -> None:
        if solicitacao.fim - solicitacao.inicio > self.duracao_maxima:
            raise ReservaRejeitadaPorPoliticaError(
                "A reserva excede a duracao maxima de "
                f"{_descrever(self.duracao_maxima)}."
            )


class PoliticaLimiteReservasAtivas:
    """Limita quantas reservas ativas um usuario pode manter ao mesmo tempo."""

    def __init__(self, limite: int) -> None:
        if limite <= 0:
            raise ValueError("O limite de reservas ativas deve ser positivo.")
        self.limite = limite

    def validar(
        self,
        solicitacao: SolicitacaoReserva,
        contexto: ContextoPoliticaReserva,
    ) -> None:
        if contexto.quantidade_reservas_ativas_usuario >= self.limite:
            raise ReservaRejeitadaPorPoliticaError(
                f"O usuario ja possui {self.limite} reserva(s) ativa(s), "
                "o limite permitido."
            )


class PoliticaAntecedenciaMaxima:
    """Recusa reservas que comecam longe demais no futuro."""

    def __init__(
        self,
        antecedencia_maxima: timedelta,
        relogio: Callable[[], datetime],
    ) -> None:
        if antecedencia_maxima <= timedelta(0):
            raise ValueError("A antecedencia maxima deve ser positiva.")
        self.antecedencia_maxima = antecedencia_maxima
        self._relogio = relogio

    def validar(
        self,
        solicitacao: SolicitacaoReserva,
        contexto: ContextoPoliticaReserva,
    ) -> None:
        if solicitacao.inicio - self._relogio() > self.antecedencia_maxima:
            raise ReservaRejeitadaPorPoliticaError(
                "A reserva so pode ser feita com ate "
                f"{self.antecedencia_maxima.days} dia(s) de antecedencia."
            )
