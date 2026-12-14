"""Pruebas CLI `dueldb experiment run` — RF09; RN06; CU-02; RNF04; Feature B 1.3."""

from __future__ import annotations

import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

from click.testing import CliRunner

from dueldb.almacen.repositorio import ExperimentoRepo, PruebaRepo, crear_esquema
from dueldb.cli import cli
from dueldb.modelo_generado.entidades import Experimento

DUELDB_DB = "DUELDB_DB"
RAIZ = Path(__file__).resolve().parents[1]

MARCAS_TRACEBACK = (
    "Traceback (most recent call last)",
    "Traceback",
    "ValidationError",
)


def _datos_validos(**overrides: Any) -> dict[str, Any]:
    """`Experimento` válido sin `id`; 2 motores × 1 escenario × 5 repeticiones."""
    datos: dict[str, Any] = {
        "nombre": "Comparación JSONB vs MongoDB",
        "descripcion": "Experimento reproducible sin credenciales.",
        "motores": [
            {"nombre": "PostgreSQL", "version": "17.4"},
            {"nombre": "MongoDB", "version": "8.0.4"},
        ],
        "escenarios": [
            {"nombre": "ingesta-eventos", "tipo": "INGESTA", "clientesConcurrentes": 4},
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
    datos.update(overrides)
    return datos


def _db(tmp_path: Path, monkeypatch: Any, nombre: str = "dueldb-run.sqlite3") -> Path:
    """`DUELDB_DB` temporal; mismo mecanismo que el resto de la CLI."""
    db_path = tmp_path / nombre
    monkeypatch.setenv(DUELDB_DB, str(db_path))
    return db_path


def _conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    crear_esquema(conn)
    return conn


def _crear_experimento(db_path: Path, datos: dict[str, Any] | None = None) -> Experimento:
    experimento = Experimento.model_validate(
        {**(datos or _datos_validos()), "id": 0}, strict=True
    )
    conn = _conn(db_path)
    try:
        creado = ExperimentoRepo(conn).create(experimento)
        conn.commit()
        return creado
    finally:
        conn.close()


def _pruebas(db_path: Path, experimento_id: int) -> list[Any]:
    conn = _conn(db_path)
    try:
        return PruebaRepo(conn).list_by_experimento(experimento_id)
    finally:
        conn.close()


def _invocar(argumentos: list[str]) -> Any:
    return CliRunner().invoke(cli, argumentos)


def _sin_traceback(salida: str) -> None:
    for marca in MARCAS_TRACEBACK:
        assert marca not in salida


def _mensaje(resultado: Any) -> str:
    salida = resultado.output.strip()
    if salida.startswith("Error: "):
        salida = salida.removeprefix("Error: ")
    return salida


def _prefijo_campo(resultado: Any, campo: str) -> str:
    """Mensaje `campo: motivo` como primera línea; sin traceback. RF09; RNF04."""
    _sin_traceback(resultado.output)
    mensaje = _mensaje(resultado)
    assert mensaje.startswith(f"{campo}: "), resultado.output
    motivo = mensaje.split(f"{campo}: ", 1)[1].splitlines()[0].strip()
    assert motivo, resultado.output
    return mensaje


def _conteo(salida: str, campo: str) -> int:
    coincidencia = re.search(rf"^{re.escape(campo)}: (\d+)$", salida, flags=re.MULTILINE)
    assert coincidencia, salida
    return int(coincidencia.group(1))


def test_run_exito_salida_0_con_conteos_y_pruebas_guardadas(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """Éxito: salida 0, `id`/`validas`/`descartadas`; solo cuentan las VALIDA. RF09; RN06; CU-02."""
    db_path = _db(tmp_path, monkeypatch)
    experimento = _crear_experimento(db_path)

    resultado = _invocar(
        ["experiment", "run", str(experimento.id), "--tasas-error", "0.5,0.001"]
    )

    assert resultado.exit_code == 0, resultado.output
    assert resultado.exception is None
    _sin_traceback(resultado.output)
    assert _conteo(resultado.output, "id") == experimento.id
    assert _conteo(resultado.output, "validas") == 10
    assert _conteo(resultado.output, "descartadas") == 10

    pruebas = _pruebas(db_path, experimento.id)
    assert len(pruebas) == 20
    validas_por_motor = Counter(
        p.parametros["motor"] for p in pruebas if p.estado == "VALIDA"
    )
    assert validas_por_motor == {"PostgreSQL": 5, "MongoDB": 5}
    assert sum(p.estado == "DESCARTADA" for p in pruebas) == 10


def test_run_id_inexistente_mensaje_id_y_cero_pruebas(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """`id` inexistente: salida ≠ 0, mensaje `id: <motivo>`, ninguna `Prueba` guardada. RF09; CU-02."""
    db_path = _db(tmp_path, monkeypatch)
    _crear_experimento(db_path)

    resultado = _invocar(["experiment", "run", "999", "--tasas-error", "0.001"])

    assert resultado.exit_code != 0
    _prefijo_campo(resultado, "id")
    assert _pruebas(db_path, 999) == []
    assert _pruebas(db_path, 1) == []


def test_run_tasas_invalidas_mensaje_tasas_error_y_cero_pruebas(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """Ausente, vacía, token vacío, no numérica, no finita o fuera de [0, 1]: `tasas-error: ` y cero `Prueba`. RF09; RNF04."""
    db_path = _db(tmp_path, monkeypatch)
    experimento = _crear_experimento(db_path)
    id_experimento = str(experimento.id)

    casos: list[list[str]] = [
        ["experiment", "run", id_experimento],
        ["experiment", "run", id_experimento, "--tasas-error", ""],
        ["experiment", "run", id_experimento, "--tasas-error", "0.1,,0.2"],
        ["experiment", "run", id_experimento, "--tasas-error", "abc"],
        ["experiment", "run", id_experimento, "--tasas-error", "nan"],
        ["experiment", "run", id_experimento, "--tasas-error", "inf"],
        ["experiment", "run", id_experimento, "--tasas-error", "1.5"],
        ["experiment", "run", id_experimento, "--tasas-error", "-0.1"],
    ]
    for argumentos in casos:
        resultado = _invocar(argumentos)
        assert resultado.exit_code != 0, (argumentos, resultado.output)
        _prefijo_campo(resultado, "tasas-error")
        assert _pruebas(db_path, experimento.id) == [], argumentos


def test_run_parada_maxdescartes_salida_distinta_0_y_pruebas_conservadas(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """Parada por `maxDescartes`: salida ≠ 0, mensaje `maxDescartes: `, lo guardado permanece. RF09; RN06; CU-02."""
    db_path = _db(tmp_path, monkeypatch)
    experimento = _crear_experimento(db_path)

    resultado = _invocar(
        ["experiment", "run", str(experimento.id), "--tasas-error", "0.5"]
    )

    assert resultado.exit_code != 0
    mensaje = _prefijo_campo(resultado, "maxDescartes")
    assert "motor=PostgreSQL" in mensaje
    assert "escenario=ingesta-eventos" in mensaje
    assert "repeticion=1" in mensaje
    assert "descartes=3" in mensaje

    pruebas = _pruebas(db_path, experimento.id)
    assert len(pruebas) == 3
    assert all(p.estado == "DESCARTADA" for p in pruebas)
    assert all(p.numRepeticion == 1 for p in pruebas)


def test_run_con_ejemplo_real_yaml_create_y_run_completo(
    tmp_path: Path, monkeypatch: Any
) -> None:
    """Archivo real `experiments/ejemplo-experimento.yaml`: create + run con tasas válidas. RF09; CU-02."""
    db_path = _db(tmp_path, monkeypatch, "dueldb-run-ejemplo.sqlite3")
    archivo = RAIZ / "experiments" / "ejemplo-experimento.yaml"

    creado = _invocar(["experiment", "create", str(archivo)])
    assert creado.exit_code == 0, creado.output
    id_experimento = _conteo(creado.output, "id")

    resultado = _invocar(
        ["experiment", "run", str(id_experimento), "--tasas-error", "0.001"]
    )

    assert resultado.exit_code == 0, resultado.output
    assert resultado.exception is None
    _sin_traceback(resultado.output)
    assert _conteo(resultado.output, "id") == id_experimento
    # Ejemplo real: 2 motores × 3 escenarios × 5 repeticiones, todas válidas.
    assert _conteo(resultado.output, "validas") == 30
    assert _conteo(resultado.output, "descartadas") == 0

    pruebas = _pruebas(db_path, id_experimento)
    assert len(pruebas) == 30
    assert all(p.estado == "VALIDA" for p in pruebas)
