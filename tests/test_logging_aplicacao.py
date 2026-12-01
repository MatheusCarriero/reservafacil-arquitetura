import json
import logging
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.domain.eventos import EventoReserva, TipoEventoReserva
from app.infrastructure.logging_config import FormatadorJson
from app.infrastructure.observador_log import ObservadorLogReserva
from app.main import app


def _handlers_json() -> list[logging.Handler]:
    return [
        handler
        for handler in logging.getLogger().handlers
        if isinstance(handler.formatter, FormatadorJson)
    ]


def _remover_handlers_json() -> None:
    raiz = logging.getLogger()
    for handler in _handlers_json():
        raiz.removeHandler(handler)


@pytest.fixture
def logging_restaurado():
    raiz = logging.getLogger()
    nivel_original = raiz.level
    _remover_handlers_json()
    yield
    _remover_handlers_json()
    raiz.setLevel(nivel_original)


def test_inicializacao_da_aplicacao_configura_logs_em_json(
    logging_restaurado,
):
    assert _handlers_json() == []

    with TestClient(app):
        assert len(_handlers_json()) == 1
        assert logging.getLogger().level == logging.INFO


def test_evento_de_reserva_sai_em_json_com_a_aplicacao_no_ar(
    logging_restaurado,
    capsys,
):
    evento = EventoReserva(
        tipo=TipoEventoReserva.CRIADA,
        reserva_id=1,
        usuario_id=2,
        sala_id=3,
        ocorrido_em=datetime(2026, 11, 30, 10, 0, tzinfo=UTC),
    )

    with TestClient(app):
        ObservadorLogReserva().notificar(evento)

    linhas_json = [
        linha for linha in capsys.readouterr().err.splitlines() if linha.startswith("{")
    ]
    registros = [json.loads(linha) for linha in linhas_json]
    registro = next(r for r in registros if r["mensagem"] == "evento_reserva")
    assert registro["nivel"] == "INFO"
    assert registro["tipo_evento"] == "reserva.criada"
    assert registro["reserva_id"] == 1
    assert registro["ocorrido_em"] == "2026-11-30T10:00:00+00:00"
