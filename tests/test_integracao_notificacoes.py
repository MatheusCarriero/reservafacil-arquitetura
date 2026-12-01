from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.api.dependencies import (
    obter_observador_notificacao,
    obter_publicador_eventos,
)
from app.main import app


def test_api_gera_notificacoes_ao_criar_e_cancelar_reserva():
    obter_publicador_eventos.cache_clear()
    obter_observador_notificacao.cache_clear()

    try:
        with TestClient(app) as cliente:
            usuario = cliente.post(
                "/usuarios",
                json={"nome": "Ana", "email": "ana@exemplo.com"},
            )
            sala = cliente.post(
                "/salas",
                json={"nome": "Sala 01", "capacidade": 10},
            )

            assert usuario.status_code == 201
            assert sala.status_code == 201

            usuario_id = usuario.json()["id"]
            sala_id = sala.json()["id"]

            inicio = datetime.now(UTC) + timedelta(days=2)
            fim = inicio + timedelta(hours=1)

            resposta = cliente.post(
                "/reservas",
                json={
                    "usuario_id": usuario_id,
                    "sala_id": sala_id,
                    "inicio": inicio.isoformat(),
                    "fim": fim.isoformat(),
                },
            )

            assert resposta.status_code == 201
            reserva_id = resposta.json()["id"]

            observador = obter_observador_notificacao()

            assert observador.notificacoes == (
                f"Reserva {reserva_id} criada na sala "
                f"{sala_id} pelo usuário {usuario_id}.",
            )

            cancelamento = cliente.post(f"/reservas/{reserva_id}/cancelamento")

            assert cancelamento.status_code == 200

            assert observador.notificacoes[-1] == (
                f"Reserva {reserva_id} da sala {sala_id} "
                f"cancelada pelo usuário {usuario_id}."
            )

            assert len(observador.notificacoes) == 2

    finally:
        obter_publicador_eventos.cache_clear()
        obter_observador_notificacao.cache_clear()
