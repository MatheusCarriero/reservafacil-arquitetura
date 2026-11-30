import sqlite3

from app.domain.modelos import Usuario
from app.infrastructure.database import Database


class EmailJaCadastradoError(ValueError):
    """Indica que o e-mail ja pertence a outro usuario."""


class RepositorioUsuariosSQLite:
    def __init__(self, database: Database) -> None:
        self.database = database

    def criar(self, nome: str, email: str) -> Usuario:
        nome = nome.strip()
        email = email.strip().lower()
        if not nome or not email:
            raise ValueError("Nome e e-mail sao obrigatorios.")

        try:
            with self.database.conectar() as connection:
                cursor = connection.execute(
                    "INSERT INTO usuarios (nome, email) VALUES (?, ?)",
                    (nome, email),
                )
                usuario_id = cursor.lastrowid
        except sqlite3.IntegrityError as error:
            if "usuarios.email" in str(error).lower():
                raise EmailJaCadastradoError(
                    "Ja existe um usuario cadastrado com este e-mail."
                ) from error
            raise ValueError(
                "Os dados informados para o usuario sao invalidos."
            ) from error

        return Usuario(id=usuario_id, nome=nome, email=email)

    def obter(self, usuario_id: int) -> Usuario | None:
        with self.database.conectar() as connection:
            row = connection.execute(
                "SELECT id, nome, email FROM usuarios WHERE id = ?",
                (usuario_id,),
            ).fetchone()
        return self._mapear(row)

    def obter_por_email(self, email: str) -> Usuario | None:
        with self.database.conectar() as connection:
            row = connection.execute(
                "SELECT id, nome, email FROM usuarios WHERE email = ?",
                (email.strip(),),
            ).fetchone()
        return self._mapear(row)

    def listar(self) -> list[Usuario]:
        with self.database.conectar() as connection:
            rows = connection.execute(
                "SELECT id, nome, email FROM usuarios ORDER BY id"
            ).fetchall()
        return [self._mapear(row) for row in rows if row is not None]

    @staticmethod
    def _mapear(row: sqlite3.Row | None) -> Usuario | None:
        if row is None:
            return None
        return Usuario(id=row["id"], nome=row["nome"], email=row["email"])
