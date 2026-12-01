from datetime import UTC, datetime, timedelta

import pytest

from app.domain.contratos import PoliticaReserva
from app.domain.excecoes import ReservaRejeitadaPorPoliticaError
from app.domain.modelos import ContextoPoliticaReserva, SolicitacaoReserva
from app.domain.politicas_reserva import (
    PoliticaAntecedenciaMaxima,
    PoliticaDuracaoMaxima,
    PoliticaLimiteReservasAtivas,
)

AGORA = datetime(2026, 12, 1, 8, 0, tzinfo=UTC)
INICIO = datetime(2026, 12, 2, 10, 0, tzinfo=UTC)
SEM_RESERVAS = ContextoPoliticaReserva(quantidade_reservas_ativas_usuario=0)


def solicitar(
    inicio: datetime = INICIO,
    duracao: timedelta = timedelta(hours=1),
) -> SolicitacaoReserva:
    return SolicitacaoReserva(
        usuario_id=1,
        sala_id=1,
        inicio=inicio,
        fim=inicio + duracao,
    )


def contexto(ativas: int) -> ContextoPoliticaReserva:
    return ContextoPoliticaReserva(quantidade_reservas_ativas_usuario=ativas)


@pytest.mark.parametrize(
    "duracao",
    [timedelta(minutes=30), timedelta(hours=4)],
)
def test_duracao_dentro_do_limite_e_aceita(duracao):
    politica = PoliticaDuracaoMaxima(timedelta(hours=4))

    politica.validar(solicitar(duracao=duracao), SEM_RESERVAS)


def test_duracao_acima_do_limite_e_recusada():
    politica = PoliticaDuracaoMaxima(timedelta(hours=4))

    with pytest.raises(ReservaRejeitadaPorPoliticaError, match="4h"):
        politica.validar(
            solicitar(duracao=timedelta(hours=4, minutes=1)),
            SEM_RESERVAS,
        )


@pytest.mark.parametrize("ativas", [0, 2])
def test_usuario_abaixo_do_limite_pode_reservar(ativas):
    PoliticaLimiteReservasAtivas(3).validar(solicitar(), contexto(ativas))


@pytest.mark.parametrize("ativas", [3, 5])
def test_usuario_no_limite_nao_pode_reservar(ativas):
    with pytest.raises(ReservaRejeitadaPorPoliticaError, match="3 reserva"):
        PoliticaLimiteReservasAtivas(3).validar(solicitar(), contexto(ativas))


@pytest.mark.parametrize(
    "inicio",
    [AGORA + timedelta(hours=1), AGORA + timedelta(days=90)],
)
def test_reserva_dentro_da_antecedencia_e_aceita(inicio):
    politica = PoliticaAntecedenciaMaxima(timedelta(days=90), lambda: AGORA)

    politica.validar(solicitar(inicio=inicio), SEM_RESERVAS)


def test_reserva_alem_da_antecedencia_e_recusada():
    politica = PoliticaAntecedenciaMaxima(timedelta(days=90), lambda: AGORA)

    with pytest.raises(ReservaRejeitadaPorPoliticaError, match="90 dia"):
        politica.validar(
            solicitar(inicio=AGORA + timedelta(days=90, minutes=1)),
            SEM_RESERVAS,
        )


def test_antecedencia_usa_o_relogio_no_momento_da_validacao():
    agora = [AGORA]
    politica = PoliticaAntecedenciaMaxima(timedelta(days=1), lambda: agora[0])
    solicitacao = solicitar(inicio=AGORA + timedelta(days=2))

    with pytest.raises(ReservaRejeitadaPorPoliticaError):
        politica.validar(solicitacao, SEM_RESERVAS)

    agora[0] = AGORA + timedelta(days=1)
    politica.validar(solicitacao, SEM_RESERVAS)


@pytest.mark.parametrize(
    "criar",
    [
        lambda: PoliticaDuracaoMaxima(timedelta(0)),
        lambda: PoliticaLimiteReservasAtivas(0),
        lambda: PoliticaAntecedenciaMaxima(timedelta(days=-1), lambda: AGORA),
    ],
)
def test_configuracao_invalida_e_rejeitada(criar):
    with pytest.raises(ValueError):
        criar()


def test_politicas_sao_intercambiaveis_pelo_contrato():
    politicas: list[PoliticaReserva] = [
        PoliticaDuracaoMaxima(timedelta(hours=4)),
        PoliticaLimiteReservasAtivas(3),
        PoliticaAntecedenciaMaxima(timedelta(days=90), lambda: AGORA),
    ]

    for politica in politicas:
        politica.validar(solicitar(), SEM_RESERVAS)
