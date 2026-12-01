from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import AwareDatetime, BaseModel, Field

from app.api.dependencies import obter_servico_reservas
from app.application.servico_reservas import ServicoReservas
from app.domain.estados_reserva import StatusReserva
from app.domain.excecoes import (
    ConflitoHorarioError,
    HorarioReservaInvalidoError,
    RecursoNaoEncontradoError,
    ReservaRejeitadaPorPoliticaError,
    SalaInativaError,
    TransicaoReservaInvalidaError,
)
from app.domain.modelos import Reserva, SolicitacaoReserva

router = APIRouter(prefix="/reservas", tags=["Reservas"])

Servico = Annotated[ServicoReservas, Depends(obter_servico_reservas)]

_STATUS_POR_ERRO: tuple[tuple[type[Exception], int], ...] = (
    (RecursoNaoEncontradoError, status.HTTP_404_NOT_FOUND),
    (ConflitoHorarioError, status.HTTP_409_CONFLICT),
    (TransicaoReservaInvalidaError, status.HTTP_409_CONFLICT),
    (SalaInativaError, status.HTTP_409_CONFLICT),
    (HorarioReservaInvalidoError, status.HTTP_422_UNPROCESSABLE_CONTENT),
    (ReservaRejeitadaPorPoliticaError, status.HTTP_422_UNPROCESSABLE_CONTENT),
)

_ERROS_TRATADOS = tuple(erro for erro, _ in _STATUS_POR_ERRO)


class ReservaEntrada(BaseModel):
    usuario_id: int = Field(gt=0)
    sala_id: int = Field(gt=0)
    inicio: AwareDatetime
    fim: AwareDatetime


class ReservaSaida(BaseModel):
    id: int
    usuario_id: int
    sala_id: int
    inicio: datetime
    fim: datetime
    status: StatusReserva


class DisponibilidadeSaida(BaseModel):
    sala_id: int
    inicio: datetime
    fim: datetime
    disponivel: bool


def _resposta(reserva: Reserva) -> ReservaSaida:
    return ReservaSaida(
        id=reserva.id,
        usuario_id=reserva.usuario_id,
        sala_id=reserva.sala_id,
        inicio=reserva.inicio,
        fim=reserva.fim,
        status=reserva.status,
    )


def _erro_http(error: Exception) -> HTTPException:
    for tipo_erro, codigo in _STATUS_POR_ERRO:
        if isinstance(error, tipo_erro):
            return HTTPException(status_code=codigo, detail=str(error))
    raise error


@router.post("", response_model=ReservaSaida, status_code=status.HTTP_201_CREATED)
def criar_reserva(dados: ReservaEntrada, servico: Servico) -> ReservaSaida:
    solicitacao = SolicitacaoReserva(
        usuario_id=dados.usuario_id,
        sala_id=dados.sala_id,
        inicio=dados.inicio,
        fim=dados.fim,
    )
    try:
        reserva = servico.criar(solicitacao)
    except _ERROS_TRATADOS as error:
        raise _erro_http(error) from error
    return _resposta(reserva)


@router.get("", response_model=list[ReservaSaida])
def listar_reservas(
    servico: Servico,
    usuario_id: Annotated[int | None, Query()] = None,
    sala_id: Annotated[int | None, Query()] = None,
    status_reserva: Annotated[StatusReserva | None, Query(alias="status")] = None,
) -> list[ReservaSaida]:
    reservas = servico.listar(
        usuario_id=usuario_id,
        sala_id=sala_id,
        status=status_reserva,
    )
    return [_resposta(reserva) for reserva in reservas]


@router.get("/disponibilidade", response_model=DisponibilidadeSaida)
def consultar_disponibilidade(
    servico: Servico,
    sala_id: Annotated[int, Query(gt=0)],
    inicio: Annotated[AwareDatetime, Query()],
    fim: Annotated[AwareDatetime, Query()],
) -> DisponibilidadeSaida:
    try:
        disponivel = servico.verificar_disponibilidade(sala_id, inicio, fim)
    except _ERROS_TRATADOS as error:
        raise _erro_http(error) from error
    return DisponibilidadeSaida(
        sala_id=sala_id,
        inicio=inicio,
        fim=fim,
        disponivel=disponivel,
    )


@router.get("/{reserva_id}", response_model=ReservaSaida)
def obter_reserva(reserva_id: int, servico: Servico) -> ReservaSaida:
    try:
        reserva = servico.obter(reserva_id)
    except _ERROS_TRATADOS as error:
        raise _erro_http(error) from error
    return _resposta(reserva)


@router.post("/{reserva_id}/cancelamento", response_model=ReservaSaida)
def cancelar_reserva(reserva_id: int, servico: Servico) -> ReservaSaida:
    try:
        reserva = servico.cancelar(reserva_id)
    except _ERROS_TRATADOS as error:
        raise _erro_http(error) from error
    return _resposta(reserva)


@router.post("/{reserva_id}/conclusao", response_model=ReservaSaida)
def concluir_reserva(reserva_id: int, servico: Servico) -> ReservaSaida:
    try:
        reserva = servico.concluir(reserva_id)
    except _ERROS_TRATADOS as error:
        raise _erro_http(error) from error
    return _resposta(reserva)
