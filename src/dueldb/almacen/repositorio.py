# Código generado por `dueldb.modelo.generador`; no editar a mano.
# Repositorios CRUD `Experimento` / `Prueba`; CU-01; RF01; RNF04; D6; RN09.
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from dueldb.modelo_generado.entidades import Experimento, Prueba

SCHEMA_SQL = Path(__file__).with_name("schema.sql")

# Entidades relacionadas generadas: Experimento, Prueba.


def _json_dumps(valor: Any) -> str:
    return json.dumps(valor, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _parse_datetime(valor: str) -> datetime:
    if valor.endswith("Z"):
        valor = valor[:-1] + "+00:00"
    return datetime.fromisoformat(valor)


def _experimento_desde_fila(fila: sqlite3.Row | tuple[Any, ...]) -> Experimento:
    id_experimento = int(fila[0])
    datos = json.loads(str(fila[1]))
    datos["id"] = id_experimento
    return Experimento.model_validate(datos, strict=True)


def _prueba_desde_fila(fila: sqlite3.Row | tuple[Any, ...]) -> Prueba:
    id_prueba = int(fila[0])
    experimento_id = int(fila[1])
    datos = json.loads(str(fila[2]))
    datos["id"] = id_prueba
    datos["experimentoId"] = experimento_id
    for campo in ("fechaInicio", "fechaFin"):
        if isinstance(datos[campo], str):
            datos[campo] = _parse_datetime(datos[campo])
    return Prueba.model_validate(datos, strict=True)


def crear_esquema(conn: sqlite3.Connection) -> None:
    """Crea tablas, FK, índices y guardas RN09 en SQLite vacía. D6; D7; RN09."""
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))


class ExperimentoRepo:
    """CRUD `Experimento`; `id` asignado por repo; `id` inmutable. CU-01; RF01."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create(self, experimento: Experimento) -> Experimento:
        validado = Experimento.model_validate(experimento, strict=True)
        datos = validado.model_dump(mode="json", exclude={"id"})
        cursor = self.conn.execute(
            "INSERT INTO experimentos (datos) VALUES (?)",
            (_json_dumps(datos),),
        )
        if cursor.lastrowid is None:  # pragma: no cover - SQLite asigna id
            raise RuntimeError("SQLite no asignó `id` para `Experimento`.")
        return validado.model_copy(update={"id": int(cursor.lastrowid)})

    def get(self, id: int) -> Experimento | None:
        fila = self.conn.execute("SELECT id, datos FROM experimentos WHERE id = ?", (id,)).fetchone()
        if fila is None:
            return None
        return _experimento_desde_fila(fila)

    def list(self) -> list[Experimento]:
        filas = self.conn.execute("SELECT id, datos FROM experimentos ORDER BY id ASC").fetchall()
        return [_experimento_desde_fila(fila) for fila in filas]

    def update(self, experimento: Experimento) -> Experimento | None:
        validado = Experimento.model_validate(experimento, strict=True)
        datos = validado.model_dump(mode="json", exclude={"id"})
        cursor = self.conn.execute(
            "UPDATE experimentos SET datos = ? WHERE id = ?",
            (_json_dumps(datos), validado.id),
        )
        if cursor.rowcount == 0:
            return None
        return validado

    def delete(self, id: int) -> bool:
        cursor = self.conn.execute("DELETE FROM experimentos WHERE id = ?", (id,))
        return cursor.rowcount > 0


class PruebaRepo:
    """CRUD `Prueba`; vinculada por `experimentoId`; RN09 con `Experimento`. D6."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create(self, prueba: Prueba) -> Prueba:
        validada = Prueba.model_validate(prueba, strict=True)
        datos = validada.model_dump(mode="json", exclude={"id", "experimentoId"})
        cursor = self.conn.execute(
            "INSERT INTO pruebas (experimento_id, datos) VALUES (?, ?)",
            (validada.experimentoId, _json_dumps(datos)),
        )
        if cursor.lastrowid is None:  # pragma: no cover - SQLite asigna id
            raise RuntimeError("SQLite no asignó `id` para `Prueba`.")
        return validada.model_copy(update={"id": int(cursor.lastrowid)})

    def get(self, id: int) -> Prueba | None:
        fila = self.conn.execute(
            "SELECT id, experimento_id, datos FROM pruebas WHERE id = ?",
            (id,),
        ).fetchone()
        if fila is None:
            return None
        return _prueba_desde_fila(fila)

    def list(self) -> list[Prueba]:
        filas = self.conn.execute("SELECT id, experimento_id, datos FROM pruebas ORDER BY id ASC").fetchall()
        return [_prueba_desde_fila(fila) for fila in filas]

    def list_by_experimento(self, experimento_id: int) -> list[Prueba]:
        filas = self.conn.execute(
            "SELECT id, experimento_id, datos FROM pruebas WHERE experimento_id = ? ORDER BY id ASC",
            (experimento_id,),
        ).fetchall()
        return [_prueba_desde_fila(fila) for fila in filas]

    def exists_by_experimento(self, experimento_id: int) -> bool:
        fila = self.conn.execute(
            "SELECT 1 FROM pruebas WHERE experimento_id = ? LIMIT 1",
            (experimento_id,),
        ).fetchone()
        return fila is not None

    def update(self, prueba: Prueba) -> Prueba | None:
        validada = Prueba.model_validate(prueba, strict=True)
        datos = validada.model_dump(mode="json", exclude={"id", "experimentoId"})
        cursor = self.conn.execute(
            "UPDATE pruebas SET experimento_id = ?, datos = ? WHERE id = ?",
            (validada.experimentoId, _json_dumps(datos), validada.id),
        )
        if cursor.rowcount == 0:
            return None
        return validada

    def delete(self, id: int) -> bool:
        cursor = self.conn.execute("DELETE FROM pruebas WHERE id = ?", (id,))
        return cursor.rowcount > 0


__all__ = ["ExperimentoRepo", "PruebaRepo", "crear_esquema"]
