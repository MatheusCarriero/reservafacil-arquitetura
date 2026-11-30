from fastapi.testclient import TestClient

from app.api.dependencies import (
    obter_database,
    obter_repositorio_salas,
    obter_repositorio_usuarios,
)
from app.infrastructure.database import Database
from app.infrastructure.repositorios.repositorio_salas_sqlite import (
    RepositorioSalasSQLite,
)
from app.infrastructure.repositorios.repositorio_usuarios_sqlite import (
    RepositorioUsuariosSQLite,
)
from app.main import app


def test_endpoints_de_cadastro_e_consulta(tmp_path):
    database = Database(tmp_path / "api.db")
    database.inicializar()
    usuarios = RepositorioUsuariosSQLite(database)
    salas = RepositorioSalasSQLite(database)

    app.dependency_overrides[obter_repositorio_usuarios] = lambda: usuarios
    app.dependency_overrides[obter_repositorio_salas] = lambda: salas

    try:
        with TestClient(app) as client:
            resposta_usuario = client.post(
                "/usuarios",
                json={"nome": "Leandro", "email": "leandro@exemplo.com"},
            )
            assert resposta_usuario.status_code == 201
            usuario_id = resposta_usuario.json()["id"]

            assert client.get(f"/usuarios/{usuario_id}").status_code == 200
            assert len(client.get("/usuarios").json()) == 1

            resposta_sala = client.post(
                "/salas",
                json={"nome": "Sala de reuniao", "capacidade": 10},
            )
            assert resposta_sala.status_code == 201
            sala_id = resposta_sala.json()["id"]

            assert client.get(f"/salas/{sala_id}").status_code == 200
            assert len(client.get("/salas").json()) == 1
    finally:
        app.dependency_overrides.clear()


def test_endpoint_retorna_409_para_email_duplicado(tmp_path):
    database = Database(tmp_path / "duplicado.db")
    database.inicializar()
    usuarios = RepositorioUsuariosSQLite(database)
    usuarios.criar("Ana", "ana@exemplo.com")
    app.dependency_overrides[obter_repositorio_usuarios] = lambda: usuarios

    try:
        with TestClient(app) as client:
            resposta = client.post(
                "/usuarios",
                json={"nome": "Outra Ana", "email": "ana@exemplo.com"},
            )
        assert resposta.status_code == 409
    finally:
        app.dependency_overrides.clear()


def test_api_utiliza_banco_temporario(tmp_path):
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        database = obter_database()

        assert database.database_path == str(tmp_path / "reservafacil.db")

        assert client.get("/usuarios").json() == []
        assert client.get("/salas").json() == []
