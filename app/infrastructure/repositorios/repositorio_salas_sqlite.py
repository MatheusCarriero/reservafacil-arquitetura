import sqlite3

from app.domain.modelos import Sala
from app.infrastructure.database import Database


class RepositorioSalasSQLite:
    def __init__(self, database: Database) -> None:
        self.database = database

    def criar(self, nome: str, capacidade: int) -> Sala:
        nome = nome.strip()
        if not nome:
            raise ValueError("O nome da sala e obrigatorio.")
        if capacidade <= 0:
            raise ValueError("A capacidade deve ser maior que zero.")

        try:
            with self.database.conectar() as connection:
                cursor = connection.execute(
                    "INSERT INTO salas (nome, capacidade) VALUES (?, ?)",
                    (nome, capacidade),
                )
                sala_id = cursor.lastrowid
        except sqlite3.IntegrityError as error:
            raise ValueError(
                "Os dados informados para a sala sao invalidos."
            ) from error

        return Sala(
            id=sala_id,
            nome=nome,
            capacidade=capacidade,
            ativa=True,
        )

    def obter(self, sala_id: int) -> Sala | None:
        with self.database.conectar() as connection:
            row = connection.execute(
                "SELECT id, nome, capacidade, ativa FROM salas WHERE id = ?",
                (sala_id,),
            ).fetchone()
        return self._mapear(row)

    def listar(self, apenas_ativas: bool = False) -> list[Sala]:
        query = "SELECT id, nome, capacidade, ativa FROM salas"
        if apenas_ativas:
            query += " WHERE ativa = 1"
        query += " ORDER BY id"

        with self.database.conectar() as connection:
            rows = connection.execute(query).fetchall()
        return [self._mapear(row) for row in rows if row is not None]

    @staticmethod
    def _mapear(row: sqlite3.Row | None) -> Sala | None:
        if row is None:
            return None
        return Sala(
            id=row["id"],
            nome=row["nome"],
            capacidade=row["capacidade"],
            ativa=bool(row["ativa"]),
        )
