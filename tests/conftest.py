import pytest

from app.api.dependencies import obter_database


@pytest.fixture(autouse=True)
def isolar_banco_de_dados(tmp_path, monkeypatch):
    obter_database.cache_clear()

    monkeypatch.setenv(
        "RESERVAFACIL_DATABASE",
        str(tmp_path / "reservafacil.db"),
    )

    try:
        yield
    finally:
        obter_database.cache_clear()
