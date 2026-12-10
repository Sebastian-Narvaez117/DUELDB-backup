"""Pruebas de esquema SQLite generado — D6; CU-01; RF01; RNF04; Feature A 1.1."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import dueldb.almacen

SCHEMA_SQL = Path(dueldb.almacen.__file__).parent / "schema.sql"


def _schema() -> str:
    assert SCHEMA_SQL.is_file(), f"falta {SCHEMA_SQL}"
    return SCHEMA_SQL.read_text(encoding="utf-8")


def test_sqlite_vacia_crea_tablas() -> None:
    """SQLite vacía crea tablas `experimentos`,`pruebas`. RF01; RNF04; D6."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(_schema())

        tablas = {
            fila[0]
            for fila in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        }
        assert {"experimentos", "pruebas"}.issubset(tablas)
    finally:
        conn.close()


def test_schema_crud_fk_rn09() -> None:
    """Esquema emitido incluye PK, FK `ON DELETE RESTRICT`, datos JSON, guardas RN09. D6; D7; RN09."""
    schema = _schema()

    assert "experimentos.id INTEGER PRIMARY KEY" in schema or "id INTEGER PRIMARY KEY" in schema
    assert "pruebas" in schema
    assert "experimento_id" in schema
    assert "ON DELETE RESTRICT" in schema
    assert "datos" in schema
    assert "json_valid" in schema
    assert "BEFORE UPDATE ON experimentos" in schema
    assert "BEFORE DELETE ON experimentos" in schema
