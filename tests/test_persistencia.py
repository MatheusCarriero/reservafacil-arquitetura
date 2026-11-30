import sqlite3

import pytest

from app.domain.excecoes import EmailJaCadastradoError
from app.infrastructure.database import Database
from app.infrastructure.repositorios.repositorio_salas_sqlite import (
    RepositorioSalasSQLite,
)
from app.infrastructure.repositorios.repositorio_usuarios_sqlite import (
    RepositorioUsuariosSQLite,
)


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "teste.db")
    database.inicializar()
    return database


def test_criar_e_obter_usuario(database):
    repositorio = RepositorioUsuariosSQLite(database)

    usuario = repositorio.criar(" Ana ", "ANA@EXEMPLO.COM")

    assert usuario.id > 0
    assert usuario.nome == "Ana"
    assert usuario.email == "ana@exemplo.com"
    assert repositorio.obter(usuario.id) == usuario


def test_email_de_usuario_nao_pode_ser_repetido(database):
    repositorio = RepositorioUsuariosSQLite(database)
    repositorio.criar("Ana", "ana@exemplo.com")

    with pytest.raises(EmailJaCadastradoError):
        repositorio.criar("Outra Ana", "ANA@EXEMPLO.COM")


def test_listar_usuarios(database):
    repositorio = RepositorioUsuariosSQLite(database)
    repositorio.criar("Ana", "ana@exemplo.com")
    repositorio.criar("Bruno", "bruno@exemplo.com")

    assert [usuario.nome for usuario in repositorio.listar()] == ["Ana", "Bruno"]


def test_criar_e_obter_sala(database):
    repositorio = RepositorioSalasSQLite(database)

    sala = repositorio.criar(" Sala 01 ", 12)

    assert sala.id > 0
    assert sala.nome == "Sala 01"
    assert sala.capacidade == 12
    assert sala.ativa is True
    assert repositorio.obter(sala.id) == sala


def test_capacidade_invalida_nao_e_aceita(database):
    repositorio = RepositorioSalasSQLite(database)

    with pytest.raises(ValueError, match="maior que zero"):
        repositorio.criar("Sala 01", 0)


def test_listar_salas_ativas(database):
    repositorio = RepositorioSalasSQLite(database)
    sala = repositorio.criar("Sala ativa", 8)

    assert repositorio.listar(apenas_ativas=True) == [sala]


def test_conexao_e_fechada_apos_uso(database):
    with database.conectar() as connection:
        connection.execute("SELECT 1")

    with pytest.raises(sqlite3.ProgrammingError):
        connection.execute("SELECT 1")


def test_transacao_desfeita_em_caso_de_erro(database):
    with pytest.raises(RuntimeError):
        with database.conectar() as connection:
            connection.execute(
                "INSERT INTO usuarios (nome, email) VALUES (?, ?)",
                ("Ana", "ana@exemplo.com"),
            )
            raise RuntimeError("Erro simulado")

    repositorio = RepositorioUsuariosSQLite(database)

    assert repositorio.listar() == []
