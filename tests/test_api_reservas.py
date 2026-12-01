from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import (
    obter_publicador_eventos,
    obter_repositorio_reservas,
    obter_repositorio_salas,
    obter_repositorio_usuarios,
    obter_servico_reservas,
)
from app.application.servico_reservas import ServicoReservas
from app.main import app

AGORA = datetime(2026, 12, 1, 8, 0, tzinfo=UTC)
INICIO = "2026-12-02T10:00:00Z"
FIM = "2026-12-02T11:00:00Z"


@pytest.fixture
def client():
    def servico_com_relogio_fixo() -> ServicoReservas:
        return ServicoReservas(
            reservas=obter_repositorio_reservas(),
            usuarios=obter_repositorio_usuarios(),
            salas=obter_repositorio_salas(),
            publicador=obter_publicador_eventos(),
            relogio=lambda: AGORA,
        )

    app.dependency_overrides[obter_servico_reservas] = servico_com_relogio_fixo
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def usuario_id(client):
    resposta = client.post(
        "/usuarios",
        json={"nome": "Ana", "email": "ana@exemplo.com"},
    )
    return resposta.json()["id"]


@pytest.fixture
def sala_id(client):
    resposta = client.post("/salas", json={"nome": "Sala 01", "capacidade": 10})
    return resposta.json()["id"]


def reservar(client, usuario_id, sala_id, inicio=INICIO, fim=FIM):
    return client.post(
        "/reservas",
        json={
            "usuario_id": usuario_id,
            "sala_id": sala_id,
            "inicio": inicio,
            "fim": fim,
        },
    )


def test_criar_consultar_e_listar_reserva(client, usuario_id, sala_id):
    resposta = reservar(client, usuario_id, sala_id)

    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["status"] == "ativa"
    assert datetime.fromisoformat(corpo["inicio"]) == datetime(
        2026, 12, 2, 10, 0, tzinfo=UTC
    )

    assert client.get(f"/reservas/{corpo['id']}").json() == corpo
    assert client.get("/reservas").json() == [corpo]
    assert client.get("/reservas", params={"sala_id": sala_id}).json() == [corpo]
    assert client.get("/reservas", params={"status": "cancelada"}).json() == []


def test_horario_em_conflito_retorna_409(client, usuario_id, sala_id):
    reservar(client, usuario_id, sala_id)

    resposta = reservar(
        client,
        usuario_id,
        sala_id,
        "2026-12-02T07:30:00-03:00",
        "2026-12-02T09:00:00-03:00",
    )

    assert resposta.status_code == 409
    assert len(client.get("/reservas").json()) == 1


def test_reservas_consecutivas_retornam_201(client, usuario_id, sala_id):
    assert reservar(client, usuario_id, sala_id).status_code == 201
    resposta = reservar(client, usuario_id, sala_id, FIM, "2026-12-02T12:00:00Z")

    assert resposta.status_code == 201


@pytest.mark.parametrize(
    ("usuario", "sala"),
    [(999, None), (None, 999)],
)
def test_usuario_ou_sala_inexistente_retorna_404(
    client, usuario_id, sala_id, usuario, sala
):
    resposta = reservar(client, usuario or usuario_id, sala or sala_id)

    assert resposta.status_code == 404


@pytest.mark.parametrize(
    ("inicio", "fim"),
    [
        (FIM, INICIO),
        (INICIO, INICIO),
        ("2026-12-02T10:00:00", "2026-12-02T11:00:00"),
        ("2026-11-30T10:00:00Z", "2026-11-30T11:00:00Z"),
    ],
)
def test_horario_invalido_retorna_422(client, usuario_id, sala_id, inicio, fim):
    resposta = reservar(client, usuario_id, sala_id, inicio, fim)

    assert resposta.status_code == 422
    assert client.get("/reservas").json() == []


def test_cancelamento(client, usuario_id, sala_id):
    reserva_id = reservar(client, usuario_id, sala_id).json()["id"]

    resposta = client.post(f"/reservas/{reserva_id}/cancelamento")

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "cancelada"
    assert client.post(f"/reservas/{reserva_id}/cancelamento").status_code == 409
    assert reservar(client, usuario_id, sala_id).status_code == 201


def test_conclusao_antes_do_fim_retorna_409(client, usuario_id, sala_id):
    reserva_id = reservar(client, usuario_id, sala_id).json()["id"]

    resposta = client.post(f"/reservas/{reserva_id}/conclusao")

    assert resposta.status_code == 409
    assert client.get(f"/reservas/{reserva_id}").json()["status"] == "ativa"


def test_reserva_inexistente_retorna_404(client):
    assert client.get("/reservas/999").status_code == 404
    assert client.post("/reservas/999/cancelamento").status_code == 404
    assert client.post("/reservas/999/conclusao").status_code == 404


def test_consultar_disponibilidade(client, usuario_id, sala_id):
    parametros = {"sala_id": sala_id, "inicio": INICIO, "fim": FIM}

    assert client.get("/reservas/disponibilidade", params=parametros).json()[
        "disponivel"
    ]

    reservar(client, usuario_id, sala_id)
    resposta = client.get("/reservas/disponibilidade", params=parametros)

    assert resposta.status_code == 200
    assert resposta.json()["disponivel"] is False


def test_disponibilidade_com_erros(client, sala_id):
    sala_inexistente = {"sala_id": 999, "inicio": INICIO, "fim": FIM}
    periodo_invertido = {"sala_id": sala_id, "inicio": FIM, "fim": INICIO}

    assert (
        client.get("/reservas/disponibilidade", params=sala_inexistente).status_code
        == 404
    )
    assert (
        client.get("/reservas/disponibilidade", params=periodo_invertido).status_code
        == 422
    )
