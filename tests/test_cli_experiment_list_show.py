"""Pruebas CLI `dueldb experiment list/show` — CU-01; RF01; RNF04; RNF08; Feature A 1.5."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from dueldb.almacen.repositorio import ExperimentoRepo, PruebaRepo, crear_esquema
from dueldb.cli import cli
from dueldb.modelo_generado.entidades import Experimento, Prueba

RAIZ = Path(__file__).resolve().parents[1]
DUELDB_DB = "DUELDB_DB"

CAMPOS_EXPERIMENTO_COMPLETOS = [
    "id",
    "nombre",
    "descripcion",
    "motores",
    "escenarios",
    "semilla",
    "duracionWarmup",
    "duracionMedicion",
    "timeoutOperacion",
    "intervaloMuestreo",
    "repeticiones",
    "limites",
    "umbralError",
    "maxDescartes",
    "mínimos",
    "umbrales",
]

CAMPOS_ESCENARIO = ["nombre", "tipo", "clientesConcurrentes"]

MARCAS_TRACEBACK = (
    "Traceback (most recent call last)",
    "Traceback",
    "ValidationError",
    "ScannerError",
    "ConstructorError",
    "ComposerError",
)


def _datos_validos(**overrides: Any) -> dict[str, Any]:
    """`Experimento` válido; `Escenario` reducido; sin secretos; no `mezcla`; no `tamanioLote`."""
    datos: dict[str, Any] = {
        "id": 0,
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


def _db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, nombre: str = "dueldb-test.sqlite3") -> Path:
    """`DUELDB_DB`; mismo mecanismo que `experiment create`; sin crear la base aquí."""
    db_path = tmp_path / nombre
    monkeypatch.setenv(DUELDB_DB, str(db_path))
    return db_path


def _invocar(argumentos: list[str]) -> Any:
    return CliRunner().invoke(cli, argumentos)


def _list() -> Any:
    return _invocar(["experiment", "list"])


def _show(id_experimento: int | str) -> Any:
    return _invocar(["experiment", "show", str(id_experimento)])


def _sin_traceback(salida: str) -> None:
    for marca in MARCAS_TRACEBACK:
        assert marca not in salida


def _campo_motivo(salida: str, campo: str) -> None:
    """Canonical `campo + motivo`; `campo: motivo`; no traceback."""
    marcador = f"{campo}: "
    assert salida.strip()
    assert marcador in salida, salida
    motivo = salida.split(marcador, 1)[1].splitlines()[0].strip()
    assert motivo, salida
    _sin_traceback(salida)


def _conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    crear_esquema(conn)
    return conn


def _db_vacia(db_path: Path) -> Path:
    conn = _conn(db_path)
    conn.commit()
    conn.close()
    return db_path


def _crear_experimento(db_path: Path, **overrides: Any) -> Experimento:
    """Crea `Experimento` por repo; `id` lo asigna repo; parámetros preservados."""
    datos = _datos_validos(**overrides)
    experimento = Experimento.model_validate(datos, strict=True)
    conn = _conn(db_path)
    try:
        creado = ExperimentoRepo(conn).create(experimento)
        conn.commit()
        return creado
    finally:
        conn.close()


def _crear_prueba(db_path: Path, experimento_id: int) -> Prueba:
    """`Prueba` vinculada; no borra ni altera `Experimento`; `Prueba` permanece; RN09 no bloquea `list/show`."""
    inicio = datetime(2026, 12, 11, 12, 0, 0, tzinfo=UTC)
    prueba = Prueba.model_validate(
        {
            "id": 0,
            "experimentoId": experimento_id,
            "numRepeticion": 1,
            "fechaInicio": inicio,
            "fechaFin": inicio + timedelta(minutes=1),
            "estado": "VALIDA",
            "parametros": {"escenario": "ingesta-eventos"},
        },
        strict=True,
    )
    conn = _conn(db_path)
    try:
        creada = PruebaRepo(conn).create(prueba)
        conn.commit()
        return creada
    finally:
        conn.close()


def _snapshot(db_path: Path) -> dict[str, list[tuple[Any, ...]]]:
    """Contenido persistido `Experimento` + `Prueba`; sin mutaciones."""
    conn = sqlite3.connect(str(db_path))
    try:
        experimentos = conn.execute("SELECT id, datos FROM experimentos ORDER BY id ASC").fetchall()
        pruebas = conn.execute("SELECT id, experimento_id, datos FROM pruebas ORDER BY id ASC").fetchall()
        return {"experimentos": experimentos, "pruebas": pruebas}
    finally:
        conn.close()


def _lista_json(resultado: Any) -> list[dict[str, Any]]:
    assert resultado.exit_code == 0, resultado.output
    _sin_traceback(resultado.output)
    datos = json.loads(resultado.stdout)
    assert isinstance(datos, list)
    return datos


def _objeto_json(resultado: Any) -> dict[str, Any]:
    assert resultado.exit_code == 0, resultado.output
    _sin_traceback(resultado.output)
    datos = json.loads(resultado.stdout)
    assert isinstance(datos, dict)
    return datos


def test_experiment_list_base_vacia_exit_0_sin_registrar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Lista vacía; base vacía; `list` no registra; `id`,`nombre`,`descripcion`,`motores`,`escenarios`; sin error."""
    db_path = _db(tmp_path, monkeypatch)
    _db_vacia(db_path)
    antes = _snapshot(db_path)

    resultado = _list()

    assert resultado.exit_code == 0, resultado.output
    assert _lista_json(resultado) == []
    assert _snapshot(db_path) == antes
    _sin_traceback(resultado.output)


def test_experiment_list_base_inexistente_no_crea_db_ni_falla(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Base vacía/inexistente; `list` ordena por `id`; no registra; no crea la base si no existe."""
    db_path = _db(tmp_path, monkeypatch, "no-existe.sqlite3")

    resultado = _list()

    assert resultado.exit_code == 0, resultado.output
    assert json.loads(resultado.stdout) == []
    assert not db_path.exists()
    assert list(tmp_path.iterdir()) == []
    _sin_traceback(resultado.output)


def test_experiment_list_uno_muestra_experimento_por_id(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Uno; `show`/`list` por `id`; `nombre`; `descripcion`; `motores`; `escenarios`; `Escenario` reducido."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path, nombre="Solo uno")

    lista = _lista_json(_list())

    assert len(lista) == 1
    experimento = lista[0]
    assert experimento["id"] == creado.id
    assert experimento["nombre"] == "Solo uno"
    assert experimento["motores"] == [motor.model_dump(mode="json") for motor in creado.motores]
    assert experimento["escenarios"] == [escenario.model_dump(mode="json") for escenario in creado.escenarios]
    for escenario in experimento["escenarios"]:
        assert set(escenario.keys()) == set(CAMPOS_ESCENARIO)
        assert "mezcla" not in escenario
        assert "tamanioLote" not in escenario


def test_experiment_list_varios_ordena_por_id_y_muestra_campos_completos(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Varios; lista estable por `id`; `nombre`; `descripcion`; `motores`; `escenarios`; `semilla`; `limites`;
    `mínimos`; `umbrales`; `repeticiones`; `umbralError`; `maxDescartes`; duraciones; `Escenario`."""
    db_path = _db(tmp_path, monkeypatch)
    _crear_experimento(db_path, nombre="Zeta")
    _crear_experimento(db_path, nombre="Alfa")
    _crear_experimento(db_path, nombre="Medio")

    lista = _lista_json(_list())

    assert len(lista) == 3
    ids = [experimento["id"] for experimento in lista]
    assert ids == sorted(ids)
    assert ids == sorted(ids, reverse=False)
    nombres_en_orden_id = [experimento["nombre"] for experimento in lista]
    assert nombres_en_orden_id == ["Zeta", "Alfa", "Medio"]
    assert nombres_en_orden_id != sorted(nombres_en_orden_id)

    for experimento in lista:
        assert set(CAMPOS_EXPERIMENTO_COMPLETOS).issubset(experimento.keys())
        assert isinstance(experimento["motores"], list)
        assert isinstance(experimento["escenarios"], list)
        assert isinstance(experimento["limites"], dict)
        assert set(experimento["limites"].keys()) == {"cpu", "ramBytes", "discoBytes"}
        assert isinstance(experimento["mínimos"], dict)
        assert isinstance(experimento["umbrales"], dict)
        assert isinstance(experimento["repeticiones"], int)
        assert isinstance(experimento["umbralError"], (int, float))
        assert isinstance(experimento["maxDescartes"], int)
        assert isinstance(experimento["semilla"], int)
        assert isinstance(experimento["duracionWarmup"], (int, float))
        assert isinstance(experimento["duracionMedicion"], (int, float))
        assert isinstance(experimento["timeoutOperacion"], (int, float))
        assert isinstance(experimento["intervaloMuestreo"], (int, float))
        for escenario in experimento["escenarios"]:
            assert set(CAMPOS_ESCENARIO).issubset(escenario.keys())


def test_experiment_show_existente_muestra_campos_completos_y_escenario(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`show` existente por `id`; `nombre`; `descripcion`; `motores`; `escenarios`; `semilla`; `limites`;
    `mínimos`; `umbrales`; `repeticiones`; `umbralError`; `maxDescartes`; duraciones; `Escenario`; no altera."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path)
    id_experimento = creado.id
    antes = _snapshot(db_path)

    experimento = _objeto_json(_show(id_experimento))

    assert experimento == creado.model_dump(mode="json")
    for campo in CAMPOS_EXPERIMENTO_COMPLETOS:
        assert campo in experimento
    for escenario in experimento["escenarios"]:
        assert set(escenario.keys()) == set(CAMPOS_ESCENARIO)
        assert escenario["tipo"] in {"INGESTA", "CONSULTA", "MIXTO"}
        assert escenario["nombre"]
        assert type(escenario["clientesConcurrentes"]) is int
    assert _snapshot(db_path) == antes


def test_experiment_show_id_inexistente_rechaza_campo_motivo_sin_traceback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`show` inexistente; `id` inexistente rechaza `id` + motivo; salida distinta de 0; mensaje claro; no muta."""
    db_path = _db(tmp_path, monkeypatch)
    _db_vacia(db_path)
    antes = _snapshot(db_path)

    resultado = _show(999)

    assert resultado.exit_code != 0
    salida = resultado.output
    _campo_motivo(salida, "id")
    assert "999" in salida
    assert "no existe" in salida.lower() or "no encontrado" in salida.lower() or "inexistente" in salida.lower()
    assert _snapshot(db_path) == antes


def test_experiment_show_base_inexistente_rechaza_sin_crear_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`show` con `id` inexistente y base inexistente; no crea la base; `id` + motivo; no mutaciones."""
    db_path = _db(tmp_path, monkeypatch, "no-existe-show.sqlite3")

    resultado = _show(1)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, "id")
    assert not db_path.exists()
    assert list(tmp_path.iterdir()) == []


def test_experiment_list_show_no_mutan_experimento_prueba_ni_otros_datos(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`list` no registra; `show` no altera; `Experimento`, `Prueba`, `Escenario`, `MotorBD`, `LimitesRecursos`; no borra."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path)
    _crear_prueba(db_path, creado.id)
    antes = _snapshot(db_path)

    lista = _list()
    mostrado = _show(creado.id)

    assert lista.exit_code == 0, lista.output
    assert mostrado.exit_code == 0, mostrado.output
    assert _snapshot(db_path) == antes


def test_ejemplo_real_experiments_ejemplo_experimento_yaml_list_show(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Archivo real `experiments/ejemplo-experimento.yaml`; `experiment create` + `list` + `show`; CU-01; RF01; RNF04."""
    db_path = _db(tmp_path, monkeypatch, "ejemplo-real.sqlite3")
    archivo = RAIZ / "experiments" / "ejemplo-experimento.yaml"
    original = archivo.read_text(encoding="utf-8")

    resultado_create = _invocar(["experiment", "create", str(archivo)])

    assert resultado_create.exit_code == 0, resultado_create.output
    match = re.search(r"(?m)^id: (\d+)$", resultado_create.output)
    assert match is not None, resultado_create.output
    id_experimento = int(match.group(1))

    lista = _lista_json(_list())
    assert len(lista) == 1
    experimento_lista = lista[0]
    assert experimento_lista["id"] == id_experimento
    assert experimento_lista["nombre"] == "Comparación PostgreSQL JSONB vs MongoDB"
    assert experimento_lista["descripcion"].startswith("Experimento reproducible")
    assert len(experimento_lista["motores"]) == 2
    assert [motor["nombre"] for motor in experimento_lista["motores"]] == ["PostgreSQL", "MongoDB"]
    assert len(experimento_lista["escenarios"]) == 3
    assert {escenario["tipo"] for escenario in experimento_lista["escenarios"]} == {"INGESTA", "CONSULTA", "MIXTO"}
    assert all(escenario["clientesConcurrentes"] == 4 for escenario in experimento_lista["escenarios"])
    assert experimento_lista["semilla"] == 42
    assert experimento_lista["repeticiones"] == 5
    assert experimento_lista["umbralError"] == 0.01
    assert experimento_lista["maxDescartes"] == 3
    assert experimento_lista["limites"] == {"cpu": 2.0, "ramBytes": 2_147_483_648, "discoBytes": 10_737_418_240}
    assert experimento_lista["mínimos"] == {"repeticiones": 5, "motores": 2, "escenarios": 1}
    assert experimento_lista["umbrales"] == {"umbralError": 0.01, "maxDescartes": 3, "intervaloMuestreo": 1}
    assert experimento_lista["duracionWarmup"] == 5.0
    assert experimento_lista["duracionMedicion"] == 30.0
    assert experimento_lista["timeoutOperacion"] == 10.0
    assert experimento_lista["intervaloMuestreo"] == 1.0

    experimento_show = _objeto_json(_show(id_experimento))
    assert experimento_show == experimento_lista
    assert experimento_show["motores"] == [
        {"nombre": "PostgreSQL", "version": "17.4"},
        {"nombre": "MongoDB", "version": "8.0.4"},
    ]
    assert experimento_show["escenarios"] == [
        {"nombre": "ingesta-eventos", "tipo": "INGESTA", "clientesConcurrentes": 4},
        {"nombre": "consulta-json", "tipo": "CONSULTA", "clientesConcurrentes": 4},
        {"nombre": "mixto-eventos", "tipo": "MIXTO", "clientesConcurrentes": 4},
    ]
    assert set(CAMPOS_EXPERIMENTO_COMPLETOS).issubset(experimento_show.keys())
    assert archivo.read_text(encoding="utf-8") == original
    assert db_path.exists()
    _sin_traceback(resultado_create.output)
