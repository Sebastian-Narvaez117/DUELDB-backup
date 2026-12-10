"""Pruebas CRUD repos generados `Experimento`/`Prueba` — CU-01; RF01; RNF04; D6; Feature A 1.1."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import dueldb.almacen
from dueldb.almacen.repositorio import ExperimentoRepo, PruebaRepo, crear_esquema
from dueldb.modelo_generado.entidades import Experimento, Prueba

SCHEMA_SQL = Path(dueldb.almacen.__file__).parent / "schema.sql"


def _experimento_datos(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "id": 0,
        "nombre": "Comparación JSONB vs MongoDB",
        "descripcion": "Experimento reproducible sin secretos.",
        "motores": [
            {"nombre": "PostgreSQL", "version": "17.4"},
            {"nombre": "MongoDB", "version": "8.0.4"},
        ],
        "escenarios": [
            {"nombre": "ingesta-eventos", "tipo": "INGESTA", "clientesConcurrentes": 4},
            {"nombre": "consulta-json", "tipo": "CONSULTA", "clientesConcurrentes": 4},
        ],
        "semilla": 42,
        "duracionWarmup": 5.0,
        "duracionMedicion": 30.0,
        "timeoutOperacion": 10.0,
        "intervaloMuestreo": 1.0,
        "repeticiones": 5,
        "limites": {"cpu": 2.0, "ramBytes": 2_147_483_648, "discoBytes": 10_737_418_240},
        "umbralError": 0.01,
        "maxDescartes": 3,
        "mínimos": {"repeticiones": 5, "motores": 2, "escenarios": 1},
        "umbrales": {"umbralError": 0.01, "maxDescartes": 3, "intervaloMuestreo": 1},
    }
    base.update(overrides)
    return base


def _experimento(**overrides: object) -> Experimento:
    return Experimento.model_validate(_experimento_datos(**overrides), strict=True)


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    crear_esquema(conn)
    return conn


def test_experimento_repo_crud_completo() -> None:
    """`ExperimentoRepo`: create/read/update/delete/list; `id` repo; parámetros preservados. CU-01; RF01."""
    conn = _conn()
    repo = ExperimentoRepo(conn)

    assert repo.list() == []

    creado = repo.create(_experimento(id=999, nombre="original"))
    assert isinstance(creado.id, int)
    assert creado.id != 999, "repo asigna `id`, no se reutiliza `id` de entrada"
    assert creado.nombre == "original"

    leido = repo.get(creado.id)
    assert leido == creado

    varios = repo.create(_experimento(nombre="otro"))
    listado = repo.list()
    assert [e.id for e in listado] == sorted(e.id for e in listado)
    assert {e.id for e in listado} == {creado.id, varios.id}

    actualizado = creado.model_copy(update={"nombre": "actualizado", "descripcion": "nueva"})
    resultado_update = repo.update(actualizado)
    assert resultado_update == actualizado
    assert repo.get(creado.id) == actualizado

    assert repo.delete(creado.id) is True
    assert repo.get(creado.id) is None
    assert repo.get(varios.id) == varios, "no borra otros `Experimento`"


def test_prueba_repo_crud_completo() -> None:
    """`PruebaRepo` CRUD generado; `Prueba` vinculada por `experimentoId`. RF01; RN09; D6."""
    conn = _conn()
    experimento = ExperimentoRepo(conn).create(_experimento())
    repo = PruebaRepo(conn)

    assert repo.list() == []

    inicio = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)
    fin = datetime(2026, 12, 10, 9, 30, tzinfo=UTC)
    prueba = Prueba.model_validate(
        {
            "id": 0,
            "experimentoId": experimento.id,
            "numRepeticion": 1,
            "fechaInicio": inicio,
            "fechaFin": fin,
            "estado": "VALIDA",
            "parametros": {"motor": "PostgreSQL", "escenario": "ingesta-eventos"},
        },
        strict=True,
    )

    creada = repo.create(prueba)
    assert isinstance(creada.id, int)
    assert creada.id != 0
    assert repo.get(creada.id) == creada
    assert repo.list() == [creada]

    actualizada = creada.model_copy(update={"estado": "DESCARTADA", "parametros": {"motivo": "RN06"}})
    assert repo.update(actualizada) == actualizada
    assert repo.get(creada.id) == actualizada

    assert repo.delete(creada.id) is True
    assert repo.get(creada.id) is None


def test_schema_sql_igual_renderizado() -> None:
    """`almacen/schema.sql` emitido; `crear_esquema` ejecuta SQLite vacía. D6."""
    assert SCHEMA_SQL.read_text(encoding="utf-8").strip()
    conn = sqlite3.connect(":memory:")
    crear_esquema(conn)
    tablas = {fila[0] for fila in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"experimentos", "pruebas"}.issubset(tablas)
