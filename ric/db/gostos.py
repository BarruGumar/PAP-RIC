"""Gostos / preferências mínimas (SQLite)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from ric.db.connection import Database

_ALLOWED = frozenset({"musica", "historia", "comida", "outro"})


@dataclass(frozen=True)
class Gosto:
    id: int
    categoria: str
    valor: str
    criado_em: str


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def normalizar_categoria(raw: str | None) -> str:
    c = (raw or "outro").strip().casefold()
    if c in {"música", "music"}:
        c = "musica"
    if c in {"história", "historias", "histórias", "story"}:
        c = "historia"
    if c not in _ALLOWED:
        return "outro"
    return c


class GostosStore:
    def __init__(self, db: Database) -> None:
        self.db = db

    def add(self, *, categoria: str, valor: str) -> Gosto:
        cat = normalizar_categoria(categoria)
        val = (valor or "").strip()
        if not val:
            raise ValueError("valor vazio")
        if len(val) > 120:
            val = val[:120]
        criado = _now()
        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO gostos (categoria, valor, criado_em) VALUES (?, ?, ?)",
                (cat, val, criado),
            )
            conn.commit()
            gid = int(cur.lastrowid)
        return Gosto(id=gid, categoria=cat, valor=val, criado_em=criado)

    def listar(self, categoria: str | None = None, *, limit: int = 40) -> list[Gosto]:
        lim = max(1, min(int(limit), 100))
        with self.db.connect() as conn:
            if categoria:
                cat = normalizar_categoria(categoria)
                rows = conn.execute(
                    "SELECT id, categoria, valor, criado_em FROM gostos "
                    "WHERE categoria = ? ORDER BY id DESC LIMIT ?",
                    (cat, lim),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, categoria, valor, criado_em FROM gostos "
                    "ORDER BY id DESC LIMIT ?",
                    (lim,),
                ).fetchall()
        return [
            Gosto(
                id=int(r["id"]),
                categoria=str(r["categoria"]),
                valor=str(r["valor"]),
                criado_em=str(r["criado_em"]),
            )
            for r in rows
        ]
