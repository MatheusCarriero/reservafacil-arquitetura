import sqlite3
from datetime import UTC, datetime

from app.domain.contratos import ValidadorContextoReserva
from app.domain.estados_reserva import StatusReserva
from app.domain.modelos import ContextoPoliticaReserva, Reserva, SolicitacaoReserva
from app.infrastructure.database import Database

# Reservas canceladas liberam o horario; as demais continuam ocupando a sala.
_CONSULTA_CONFLITO = """
    SELECT 1 FROM reservas
    WHERE sala_id = ?
      AND status <> 'cancelada'
      AND inicio < ?
      AND fim > ?
    LIMIT 1
"""

_COLUNAS = "id, usuario_id, sala_id, inicio, fim, status"

_CONSULTA_ATIVAS_USUARIO = (
    "SELECT COUNT(*) FROM reservas WHERE usuario_id = ? AND status = ?"
)


def _para_texto(momento: datetime) -> str:
    # Formato fixo em UTC: a comparacao de texto no SQLite segue a ordem
    # cronologica somente se todas as datas tiverem o mesmo formato.
    if momento.tzinfo is None:
        raise ValueError("Datas de reserva precisam informar o fuso horario.")
    return momento.astimezone(UTC).isoformat(timespec="microseconds")


def _contar_ativas(connection: sqlite3.Connection, usuario_id: int) -> int:
    row = connection.execute(
        _CONSULTA_ATIVAS_USUARIO,
        (usuario_id, StatusReserva.ATIVA.value),
    ).fetchone()
    return row[0]


class RepositorioReservasSQLite:
    def __init__(self, database: Database) -> None:
        self.database = database

    def existe_conflito(self, sala_id: int, inicio: datetime, fim: datetime) -> bool:
        with self.database.conectar() as connection:
            row = connection.execute(
                _CONSULTA_CONFLITO,
                (sala_id, _para_texto(fim), _para_texto(inicio)),
            ).fetchone()
        return row is not None

    def criar_se_disponivel(
        self,
        solicitacao: SolicitacaoReserva,
        validar_contexto: ValidadorContextoReserva | None = None,
    ) -> int | None:
        inicio = _para_texto(solicitacao.inicio)
        fim = _para_texto(solicitacao.fim)

        try:
            with self.database.conectar() as connection:
                # BEGIN IMMEDIATE obtem o bloqueio de escrita antes da consulta.
                # Assim, duas solicitacoes simultaneas nao conseguem verificar
                # o mesmo horario livre e inserir reservas conflitantes.
                connection.execute("BEGIN IMMEDIATE")
                if validar_contexto is not None:
                    # As politicas rodam sob o mesmo bloqueio: um limite por
                    # usuario nao pode ser furado por pedidos simultaneos.
                    # Se uma politica recusar, a excecao desfaz a transacao.
                    validar_contexto(
                        ContextoPoliticaReserva(
                            quantidade_reservas_ativas_usuario=_contar_ativas(
                                connection, solicitacao.usuario_id
                            ),
                        )
                    )
                conflito = connection.execute(
                    _CONSULTA_CONFLITO,
                    (solicitacao.sala_id, fim, inicio),
                ).fetchone()
                if conflito is not None:
                    return None

                cursor = connection.execute(
                    "INSERT INTO reservas (usuario_id, sala_id, inicio, fim, status) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (
                        solicitacao.usuario_id,
                        solicitacao.sala_id,
                        inicio,
                        fim,
                        StatusReserva.ATIVA.value,
                    ),
                )
                return cursor.lastrowid
        except sqlite3.IntegrityError as error:
            raise ValueError(
                "Os dados informados para a reserva sao invalidos."
            ) from error

    def obter(self, reserva_id: int) -> Reserva | None:
        with self.database.conectar() as connection:
            row = connection.execute(
                f"SELECT {_COLUNAS} FROM reservas WHERE id = ?",
                (reserva_id,),
            ).fetchone()
        return self._mapear(row)

    def listar(
        self,
        usuario_id: int | None = None,
        sala_id: int | None = None,
        status: StatusReserva | None = None,
    ) -> list[Reserva]:
        filtros: list[str] = []
        parametros: list[object] = []
        if usuario_id is not None:
            filtros.append("usuario_id = ?")
            parametros.append(usuario_id)
        if sala_id is not None:
            filtros.append("sala_id = ?")
            parametros.append(sala_id)
        if status is not None:
            filtros.append("status = ?")
            parametros.append(status.value)

        query = f"SELECT {_COLUNAS} FROM reservas"
        if filtros:
            query += " WHERE " + " AND ".join(filtros)
        query += " ORDER BY inicio, id"

        with self.database.conectar() as connection:
            rows = connection.execute(query, parametros).fetchall()
        return [self._mapear(row) for row in rows if row is not None]

    def contar_ativas_por_usuario(self, usuario_id: int) -> int:
        with self.database.conectar() as connection:
            return _contar_ativas(connection, usuario_id)

    def atualizar_status(
        self,
        reserva_id: int,
        status_atual: StatusReserva,
        novo_status: StatusReserva,
    ) -> bool:
        # A condicao sobre o status atual impede que duas operacoes
        # concorrentes apliquem transicoes a partir do mesmo estado.
        with self.database.conectar() as connection:
            cursor = connection.execute(
                "UPDATE reservas SET status = ? WHERE id = ? AND status = ?",
                (novo_status.value, reserva_id, status_atual.value),
            )
        return cursor.rowcount == 1

    @staticmethod
    def _mapear(row: sqlite3.Row | None) -> Reserva | None:
        if row is None:
            return None
        return Reserva(
            id=row["id"],
            usuario_id=row["usuario_id"],
            sala_id=row["sala_id"],
            inicio=datetime.fromisoformat(row["inicio"]),
            fim=datetime.fromisoformat(row["fim"]),
            status=StatusReserva(row["status"]),
        )
