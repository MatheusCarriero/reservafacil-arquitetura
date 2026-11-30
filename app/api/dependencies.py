import os
from functools import lru_cache
from pathlib import Path

from app.infrastructure.database import Database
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
