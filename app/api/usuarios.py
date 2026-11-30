from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.api.dependencies import obter_repositorio_usuarios
from app.domain.contratos import RepositorioUsuarios
from app.domain.modelos import Usuario
from app.infrastructure.repositorios.repositorio_usuarios_sqlite import (
    EmailJaCadastradoError,
)

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


class UsuarioEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=120)
    email: EmailStr


class UsuarioSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: str


def _resposta(usuario: Usuario) -> UsuarioSaida:
    return UsuarioSaida(id=usuario.id, nome=usuario.nome, email=usuario.email)


@router.post(
    "",
    response_model=UsuarioSaida,
    status_code=status.HTTP_201_CREATED,
)
def cadastrar_usuario(
    dados: UsuarioEntrada,
    repositorio: Annotated[RepositorioUsuarios, Depends(obter_repositorio_usuarios)],
) -> UsuarioSaida:
    try:
        usuario = repositorio.criar(dados.nome, str(dados.email))
    except EmailJaCadastradoError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error
    return _resposta(usuario)


@router.get("", response_model=list[UsuarioSaida])
def listar_usuarios(
    repositorio: Annotated[RepositorioUsuarios, Depends(obter_repositorio_usuarios)],
) -> list[UsuarioSaida]:
    return [_resposta(usuario) for usuario in repositorio.listar()]


@router.get("/{usuario_id}", response_model=UsuarioSaida)
def obter_usuario(
    usuario_id: int,
    repositorio: Annotated[RepositorioUsuarios, Depends(obter_repositorio_usuarios)],
) -> UsuarioSaida:
    usuario = repositorio.obter(usuario_id)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario nao encontrado.",
        )
    return _resposta(usuario)
