import os
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from app.application.servico_reservas import ServicoReservas, relogio_utc
from app.domain.contratos import PoliticaReserva
from app.domain.politicas_reserva import (
    PoliticaAntecedenciaMaxima,
    PoliticaDuracaoMaxima,
    PoliticaLimiteReservasAtivas,
)
from app.infrastructure.database import Database
from app.infrastructure.observador_log import ObservadorLogReserva
from app.infrastructure.observador_notificacao import ObservadorNotificacaoInterna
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


@lru_cache
def obter_database() -> Database:
    database_path = os.getenv(
        "RESERVAFACIL_DATABASE",
        str(Path("data") / "reservafacil.db"),
    )
    database = Database(database_path)
    database.inicializar()
    return database


def obter_repositorio_usuarios() -> RepositorioUsuariosSQLite:
    return RepositorioUsuariosSQLite(obter_database())


def obter_repositorio_salas() -> RepositorioSalasSQLite:
    return RepositorioSalasSQLite(obter_database())


def obter_repositorio_reservas() -> RepositorioReservasSQLite:
    return RepositorioReservasSQLite(obter_database())


@lru_cache
def obter_observador_notificacao() -> ObservadorNotificacaoInterna:
    return ObservadorNotificacaoInterna()


@lru_cache
def obter_publicador_eventos() -> PublicadorEventosEmMemoria:
    publicador = PublicadorEventosEmMemoria()
    publicador.registrar(ObservadorLogReserva())
    publicador.registrar(obter_observador_notificacao())
    return publicador


DURACAO_MAXIMA_RESERVA = timedelta(hours=4)
LIMITE_RESERVAS_ATIVAS_POR_USUARIO = 3
ANTECEDENCIA_MAXIMA_RESERVA = timedelta(days=90)


def obter_politicas_reserva() -> tuple[PoliticaReserva, ...]:
    # Ponto unico de configuracao das estrategias: incluir ou trocar uma
    # politica nao exige alterar o ServicoReservas.
    return (
        PoliticaDuracaoMaxima(DURACAO_MAXIMA_RESERVA),
        PoliticaLimiteReservasAtivas(LIMITE_RESERVAS_ATIVAS_POR_USUARIO),
        PoliticaAntecedenciaMaxima(ANTECEDENCIA_MAXIMA_RESERVA, relogio_utc),
    )


def obter_servico_reservas() -> ServicoReservas:
    return ServicoReservas(
        reservas=obter_repositorio_reservas(),
        usuarios=obter_repositorio_usuarios(),
        salas=obter_repositorio_salas(),
        publicador=obter_publicador_eventos(),
        politicas=obter_politicas_reserva(),
    )
