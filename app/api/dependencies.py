import os
from functools import lru_cache
from pathlib import Path

from app.application.servico_reservas import ServicoReservas
from app.infrastructure.database import Database
from app.infrastructure.observador_log import ObservadorLogReserva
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
def obter_publicador_eventos() -> PublicadorEventosEmMemoria:
    publicador = PublicadorEventosEmMemoria()
    publicador.registrar(ObservadorLogReserva())
    return publicador


def obter_servico_reservas() -> ServicoReservas:
    return ServicoReservas(
        reservas=obter_repositorio_reservas(),
        usuarios=obter_repositorio_usuarios(),
        salas=obter_repositorio_salas(),
        publicador=obter_publicador_eventos(),
    )
