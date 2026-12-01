from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.dependencies import obter_database
from app.api.reservas import router as reservas_router
from app.api.salas import router as salas_router
from app.api.saude import router as saude_router
from app.api.usuarios import router as usuarios_router
from app.infrastructure.logging_config import configurar_logging


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configurar_logging()
    obter_database().inicializar()
    yield


app = FastAPI(
    title="ReservaFácil",
    description="API para gerenciamento de reservas de salas.",
    version="0.2.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["Infraestrutura"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(usuarios_router)
app.include_router(salas_router)
app.include_router(saude_router)
app.include_router(reservas_router)
