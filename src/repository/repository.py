import sqlite3
from datetime import datetime, timezone
from typing import Optional

from domain.domain import Figurinha, FigurinhaNotFoundError, PosicaoFigurinha, TipoFigurinha


class FigurinhaRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS figurinha (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    numero TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    posicao TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

    def _row_to_figurinha(self, row):
        return Figurinha(
            id=row["id"],
            numero=row["numero"],
            tipo=TipoFigurinha(row["tipo"]),
            posicao=PosicaoFigurinha(row["posicao"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def create(self, numero: str, tipo: TipoFigurinha, posicao: PosicaoFigurinha) -> Figurinha:
        now = datetime.now(timezone.utc).isoformat()
        with self._get_conn() as conn:
            cursor = conn.execute(
                "INSERT INTO figurinha (numero, tipo, posicao, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (numero, tipo.value, posicao.value, now, now),
            )
            new_id = cursor.lastrowid
        return self.find_by_id(new_id)

    def find_all(self, posicao: Optional[PosicaoFigurinha] = None, tipo: Optional[TipoFigurinha] = None) -> list[Figurinha]:
        with self._get_conn() as conn:
            if posicao and tipo:
                rows = conn.execute(
                    "SELECT * FROM figurinha WHERE posicao = ? AND tipo = ?",
                    (posicao.value, tipo.value)
                ).fetchall()
            elif posicao:
                rows = conn.execute(
                    "SELECT * FROM figurinha WHERE posicao = ?",
                    (posicao.value,)
                ).fetchall()
            elif tipo:
                rows = conn.execute(
                    "SELECT * FROM figurinha WHERE tipo = ?",
                    (tipo.value,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM figurinha").fetchall()
        return [self._row_to_figurinha(r) for r in rows]

    def find_by_id(self, id: int) -> Figurinha:
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM figurinha WHERE id = ?", (id,)).fetchone()
        if row is None:
            raise FigurinhaNotFoundError()
        return self._row_to_figurinha(row)

    def update(self, id: int, numero: str, tipo: TipoFigurinha, posicao: PosicaoFigurinha) -> Figurinha:
        self.find_by_id(id)
        now = datetime.now(timezone.utc).isoformat()
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE figurinha SET numero = ?, tipo = ?, posicao = ?, updated_at = ? WHERE id = ?",
                (numero, tipo.value, posicao.value, now, id),
            )
        return self.find_by_id(id)

    def delete(self, id: int):
        self.find_by_id(id)
        with self._get_conn() as conn:
            conn.execute("DELETE FROM figurinha WHERE id = ?", (id,))
