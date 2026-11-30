from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.api.dependencies import obter_repositorio_salas
from app.domain.contratos import RepositorioSalas
from app.domain.modelos import Sala

router = APIRouter(prefix="/salas", tags=["Salas"])


class SalaEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    capacidade: int = Field(gt=0, le=10000)


class SalaSaida(BaseModel):
    id: int
    nome: str
    capacidade: int
    ativa: bool


def _resposta(sala: Sala) -> SalaSaida:
    return SalaSaida(
        id=sala.id,
        nome=sala.nome,
        capacidade=sala.capacidade,
        ativa=sala.ativa,
    )


@router.post("", response_model=SalaSaida, status_code=status.HTTP_201_CREATED)
def cadastrar_sala(
    dados: SalaEntrada,
    repositorio: Annotated[RepositorioSalas, Depends(obter_repositorio_salas)],
) -> SalaSaida:
    try:
        sala = repositorio.criar(dados.nome, dados.capacidade)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    return _resposta(sala)


@router.get("", response_model=list[SalaSaida])
def listar_salas(
    repositorio: Annotated[RepositorioSalas, Depends(obter_repositorio_salas)],
    apenas_ativas: bool = Query(default=False),
) -> list[SalaSaida]:
    return [_resposta(sala) for sala in repositorio.listar(apenas_ativas=apenas_ativas)]


@router.get("/{sala_id}", response_model=SalaSaida)
def obter_sala(
    sala_id: int,
    repositorio: Annotated[RepositorioSalas, Depends(obter_repositorio_salas)],
) -> SalaSaida:
    sala = repositorio.obter(sala_id)
    if sala is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sala nao encontrada.",
        )
    return _resposta(sala)
