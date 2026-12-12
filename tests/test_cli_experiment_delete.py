"""Pruebas CLI `dueldb experiment delete` + RN09 — CU-01; RF01; RNF04; RNF08; RN09; Feature A 1.7."""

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
from dueldb.configuracion import CAMPO_ID
from dueldb.modelo_generado.entidades import Experimento, Prueba

RAIZ = Path(__file__).resolve().parents[1]
DUELDB_DB = "DUELDB_DB"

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


def _db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, nombre: str = "dueldb-delete.sqlite3") -> Path:
    """`DUELDB_DB`; base aislada por prueba."""
    db_path = tmp_path / nombre
    monkeypatch.setenv(DUELDB_DB, str(db_path))
    return db_path


def _conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    crear_esquema(conn)
    return conn


def _crear_experimento(db_path: Path, **overrides: Any) -> Experimento:
    """Crea `Experimento` por repo; `id` lo asigna repo; parámetros preservados."""
    datos = _datos_validos(**overrides)
    datos["id"] = 0
    experimento = Experimento.model_validate(datos, strict=True)
    conn = _conn(db_path)
    try:
        creado = ExperimentoRepo(conn).create(experimento)
        conn.commit()
        return creado
    finally:
        conn.close()


def _crear_prueba(db_path: Path, experimento_id: int, num_repeticion: int = 1) -> Prueba:
    """Crea `Prueba` vinculada mediante `PruebaRepo`; no usa SQL ni mocks."""
    inicio = datetime(2026, 12, 11, 12, 0, 0, tzinfo=UTC)
    prueba = Prueba.model_validate(
        {
            "id": 0,
            "experimentoId": experimento_id,
            "numRepeticion": num_repeticion,
            "fechaInicio": inicio,
            "fechaFin": inicio + timedelta(minutes=1),
            "estado": "VALIDA",
            "parametros": {"escenario": "ingesta-eventos", "motor": "PostgreSQL"},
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
    """Contenido persistido `Experimento`, `Prueba`, `Escenario`, `LimitesRecursos`, `MotorBD`; sin mutaciones."""
    conn = sqlite3.connect(str(db_path))
    try:
        experimentos = conn.execute("SELECT id, datos FROM experimentos ORDER BY id ASC").fetchall()
        pruebas = conn.execute("SELECT id, experimento_id, datos FROM pruebas ORDER BY id ASC").fetchall()
        return {"experimentos": experimentos, "pruebas": pruebas}
    finally:
        conn.close()


def _prueba_repo_read(db_path: Path, id_prueba: int) -> Prueba | None:
    conn = sqlite3.connect(str(db_path))
    try:
        return PruebaRepo(conn).get(id_prueba)
    finally:
        conn.close()


def _prueba_repo_list_by_experimento(db_path: Path, id_experimento: int) -> list[Prueba]:
    conn = sqlite3.connect(str(db_path))
    try:
        return PruebaRepo(conn).list_by_experimento(id_experimento)
    finally:
        conn.close()


def _invocar(argumentos: list[str]) -> Any:
    return CliRunner().invoke(cli, argumentos)


def _invocar_delete(id_experimento: int | str) -> Any:
    return _invocar(["experiment", "delete", str(id_experimento)])


def _list() -> Any:
    return _invocar(["experiment", "list"])


def _show(id_experimento: int | str) -> Any:
    return _invocar(["experiment", "show", str(id_experimento)])


def _lista_json(resultado: Any) -> list[dict[str, Any]]:
    assert resultado.exit_code == 0, resultado.output
    _sin_traceback(resultado.output)
    datos = json.loads(resultado.output)
    assert isinstance(datos, list)
    return datos


def _sin_traceback(salida: str) -> None:
    for marca in MARCAS_TRACEBACK:
        assert marca not in salida


def _campo_motivo(salida: str, campo: str) -> None:
    """Canonical `campo + motivo`; `campo: motivo`; no traceback."""
    marcador = f"{campo}: "
    assert salida.strip(), salida
    assert marcador in salida, salida
    motivo = salida.split(marcador, 1)[1].splitlines()[0].strip()
    assert motivo, salida
    _sin_traceback(salida)


def test_experiment_delete_id1_elimina_solo_id1_id2_permanece_list_show_y_modelo_intacto(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Delete id1 sin `Prueba`; list/show; id2 conserva `Experimento`, `Escenario`, `LimitesRecursos`, `MotorBD`."""
    db_path = _db(tmp_path, monkeypatch)
    id1 = _crear_experimento(db_path, nombre="Primero").id
    creado2 = _crear_experimento(
        db_path,
        nombre="Segundo",
        descripcion="No se toca.",
        motores=[
            {"nombre": "PostgreSQL", "version": "18.1"},
            {"nombre": "MongoDB", "version": "8.2.1"},
        ],
        escenarios=[
            {"nombre": "consulta-json", "tipo": "CONSULTA", "clientesConcurrentes": 8},
            {"nombre": "mixto-eventos", "tipo": "MIXTO", "clientesConcurrentes": 2},
        ],
        limites={"cpu": 4.0, "ramBytes": 4_294_967_296, "discoBytes": 21_474_836_480},
    )
    id2 = creado2.id
    assert id1 == 1
    assert id2 == 2
    id2_antes = creado2.model_dump(mode="json")
    pruebas_antes = _snapshot(db_path)["pruebas"]

    resultado = _invocar_delete(id1)

    assert resultado.exit_code == 0, resultado.output
    _sin_traceback(resultado.output)

    lista = _lista_json(_list())
    assert [experimento["id"] for experimento in lista] == [id2]
    assert lista[0] == id2_antes
    for escenario in lista[0]["escenarios"]:
        assert set(escenario.keys()) == {"nombre", "tipo", "clientesConcurrentes"}
        assert escenario["nombre"]
        assert escenario["tipo"] in {"INGESTA", "CONSULTA", "MIXTO"}
        assert type(escenario["clientesConcurrentes"]) is int
    assert lista[0]["nombre"] == id2_antes["nombre"]
    assert lista[0]["motores"] == id2_antes["motores"]
    assert lista[0]["limites"] == id2_antes["limites"]

    id1_show = _show(id1)
    assert id1_show.exit_code != 0
    _campo_motivo(id1_show.output, CAMPO_ID)

    id2_show_resultado = _show(id2)
    assert id2_show_resultado.exit_code == 0, id2_show_resultado.output
    id2_show = json.loads(id2_show_resultado.output)
    assert id2_show == id2_antes

    assert _snapshot(db_path)["pruebas"] == pruebas_antes == []


def test_experiment_delete_id_inexistente_rechaza_id_motivo_sin_cambios(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`id` inexistente; salida `id: <motivo>`; no elimina `Experimento`; no elimina `Prueba`; no toca otros."""
    db_path = _db(tmp_path, monkeypatch)
    id1 = _crear_experimento(db_path, nombre="Uno").id
    id2 = _crear_experimento(db_path, nombre="Dos").id
    prueba = _crear_prueba(db_path, id2)
    antes = _snapshot(db_path)
    id_inexistente = id2 + 999

    resultado = _invocar_delete(id_inexistente)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, CAMPO_ID)
    assert str(id_inexistente) in resultado.output
    assert _snapshot(db_path) == antes
    assert _prueba_repo_read(db_path, prueba.id) == prueba
    assert _show(id1).exit_code == 0
    assert _show(id2).exit_code == 0


def test_experiment_delete_rn09_prueba_vinculada_rechaza_sin_eliminar_experimento_ni_prueba(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RN09: al menos una `Prueba` vinculada bloquea `delete`; `Experimento`, `Prueba`, `id2` idénticos."""
    db_path = _db(tmp_path, monkeypatch)
    creado1 = _crear_experimento(db_path, nombre="Con prueba")
    creado2 = _crear_experimento(db_path, nombre="Otro")
    id1 = creado1.id
    id2 = creado2.id
    prueba = _crear_prueba(db_path, id1)
    antes = _snapshot(db_path)
    assert len(antes["experimentos"]) == 2
    assert len(antes["pruebas"]) == 1

    resultado = _invocar_delete(id1)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, CAMPO_ID)
    assert "RN09" in resultado.output
    assert _snapshot(db_path) == antes

    mostrado = _show(id1)
    assert mostrado.exit_code == 0, mostrado.output
    assert json.loads(mostrado.output) == creado1.model_dump(mode="json")

    prueba_leida = _prueba_repo_read(db_path, prueba.id)
    assert prueba_leida == prueba
    assert prueba_leida.experimentoId == id1
    assert _prueba_repo_list_by_experimento(db_path, id1) == [prueba]

    id2_mostrado = _show(id2)
    assert id2_mostrado.exit_code == 0, id2_mostrado.output
    assert json.loads(id2_mostrado.output) == creado2.model_dump(mode="json")


def test_experiment_delete_sin_prueba_permite_con_prueba_en_otros_y_no_las_borra(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RN09 condicional: `Prueba` en otro `Experimento` no bloquea `id1`; no borra `Prueba`; `id2` permanece."""
    db_path = _db(tmp_path, monkeypatch)
    id1 = _crear_experimento(db_path, nombre="Sin prueba").id
    creado2 = _crear_experimento(db_path, nombre="Otro con Prueba vinculada")
    id2 = creado2.id
    prueba_otro = _crear_prueba(db_path, id2)
    antes = _snapshot(db_path)
    pruebas_antes = antes["pruebas"]
    assert _prueba_repo_list_by_experimento(db_path, id1) == []

    resultado = _invocar_delete(id1)

    assert resultado.exit_code == 0, resultado.output
    lista = _lista_json(_list())
    ids = [experimento["id"] for experimento in lista]
    assert id1 not in ids
    assert id2 in ids
    assert ids == sorted(ids)
    assert len(lista) == 1
    assert lista[0] == creado2.model_dump(mode="json")

    assert _prueba_repo_list_by_experimento(db_path, id1) == []
    assert _prueba_repo_read(db_path, prueba_otro.id) == prueba_otro
    assert _prueba_repo_list_by_experimento(db_path, id2) == [prueba_otro]
    assert _snapshot(db_path)["pruebas"] == pruebas_antes
    assert len(_snapshot(db_path)["pruebas"]) == 1

    id2_mostrado = _show(id2)
    assert id2_mostrado.exit_code == 0, id2_mostrado.output
    assert json.loads(id2_mostrado.output) == creado2.model_dump(mode="json")


def test_experiment_delete_base_inexistente_id_inexistente_rechaza_id_motivo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`id` inexistente con base vacía; no crea `Experimento`; no crea `Prueba`; `id` + motivo."""
    db_path = _db(tmp_path, monkeypatch, "no-existe-delete.sqlite3")

    resultado = _invocar_delete(1)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, CAMPO_ID)
    assert "1" in resultado.output


def test_ejemplo_real_experiments_ejemplo_experimento_yaml_delete(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Archivo real `experiments/ejemplo-experimento.yaml`; `create` + `delete`; list/show; archivo intacto."""
    db_path = _db(tmp_path, monkeypatch, "ejemplo-real-delete.sqlite3")
    archivo_real = RAIZ / "experiments" / "ejemplo-experimento.yaml"
    original_archivo = archivo_real.read_text(encoding="utf-8")

    resultado_create = _invocar(["experiment", "create", str(archivo_real)])

    assert resultado_create.exit_code == 0, resultado_create.output
    match = re.search(r"(?m)^id: (\d+)$", resultado_create.output)
    assert match is not None, resultado_create.output
    id_experimento = int(match.group(1))
    assert id_experimento == 1
    _snapshot(db_path)  # `DUELDB_DB`; `crear_esquema` no requiere tocar `experiments/`.

    resultado_delete = _invocar_delete(id_experimento)

    assert resultado_delete.exit_code == 0, resultado_delete.output
    _sin_traceback(resultado_delete.output)
    assert _lista_json(_list()) == []

    mostrado = _show(id_experimento)
    assert mostrado.exit_code != 0
    _campo_motivo(mostrado.output, CAMPO_ID)
    assert _snapshot(db_path)["pruebas"] == []
    assert archivo_real.read_text(encoding="utf-8") == original_archivo
