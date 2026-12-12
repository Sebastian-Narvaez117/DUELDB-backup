"""Verificación Feature A 1.8; CU-01; RF01; RNF01; RNF04; RNF05; RNF08; RN09."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml
from click.testing import CliRunner, Result

from dueldb.almacen.repositorio import PruebaRepo
from dueldb.cli import cli
from dueldb.modelo import generador
from dueldb.modelo_generado.entidades import Prueba

DUELDB_DB = "DUELDB_DB"


def _datos_validos(**overrides: Any) -> dict[str, Any]:
    """`Experimento` válido sin `id`; `Escenario` reducido; sin secretos."""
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


def _escribir_yaml(directorio: Path, nombre: str, datos: dict[str, Any]) -> Path:
    archivo = directorio / nombre
    archivo.write_text(yaml.safe_dump(datos, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return archivo


def _invocar(argumentos: list[str]) -> Result:
    return CliRunner().invoke(cli, argumentos)


def _exigir_exito(resultado: Result, contexto: str) -> None:
    assert resultado.exit_code == 0, f"{contexto}: {resultado.output}\n{resultado.exception!r}"
    assert "Traceback" not in resultado.output, resultado.output


def _exigir_rechazo_rn09(resultado: Result, accion: str) -> None:
    assert resultado.exit_code != 0, resultado.output
    assert "id:" in resultado.output, resultado.output
    assert "RN09" in resultado.output, resultado.output
    assert accion in resultado.output or "pruebas" in resultado.output, resultado.output
    assert "Traceback" not in resultado.output, resultado.output


def _id_de_creacion(resultado: Result) -> int:
    _exigir_exito(resultado, "experiment create")
    salida = resultado.output.strip()
    assert salida.startswith("id: "), salida
    return int(salida.removeprefix("id: ").strip())


def _lista(resultado: Result) -> list[dict[str, Any]]:
    _exigir_exito(resultado, "experiment list")
    datos = json.loads(resultado.output)
    assert isinstance(datos, list)
    return datos


def _mostrado(resultado: Result) -> dict[str, Any]:
    _exigir_exito(resultado, "experiment show")
    datos = json.loads(resultado.output)
    assert isinstance(datos, dict)
    return datos


def _snapshot(db_path: Path) -> dict[str, list[tuple[Any, ...]]]:
    """Snapshot idéntico de `Experimento` + `Prueba` persistidos; RN09 no cambia nada."""
    conn = sqlite3.connect(db_path)
    try:
        experimentos = conn.execute("SELECT id, datos FROM experimentos ORDER BY id ASC").fetchall()
        pruebas = conn.execute(
            "SELECT id, experimento_id, datos FROM pruebas ORDER BY id ASC"
        ).fetchall()
        return {"experimentos": experimentos, "pruebas": pruebas}
    finally:
        conn.close()


def _crear_prueba_vinculada(db_path: Path, experimento_id: int) -> Prueba:
    """`Prueba` persistida por repo generated; Feature B no se implementa."""
    inicio = datetime(2026, 12, 11, 12, 0, 0, tzinfo=UTC)
    prueba = Prueba.model_validate(
        {
            "id": 0,
            "experimentoId": experimento_id,
            "numRepeticion": 1,
            "fechaInicio": inicio,
            "fechaFin": inicio + timedelta(minutes=1),
            "estado": "VALIDA",
            "parametros": {"motor": "PostgreSQL", "escenario": "ingesta-eventos"},
        },
        strict=True,
    )
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        creada = PruebaRepo(conn).create(prueba)
        conn.commit()
        return creada
    finally:
        conn.close()


def test_cli_ciclo_completo_create_list_show_update_delete_base_temporal(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """CU-01; RF01; RNF04; RNF08; `create`→`list`→`show`→`update`→`delete`."""
    db_path = tmp_path / "dueldb-temporal.sqlite3"
    monkeypatch.setenv(DUELDB_DB, str(db_path))

    original = _datos_validos()
    archivo_original = _escribir_yaml(tmp_path, "experimento-original.yaml", original)

    id_experimento = _id_de_creacion(_invocar(["experiment", "create", str(archivo_original)]))
    assert db_path.is_file()
    esperado = {**original, "id": id_experimento}

    lista = _lista(_invocar(["experiment", "list"]))
    assert lista == [esperado]

    mostrado = _mostrado(_invocar(["experiment", "show", str(id_experimento)]))
    assert mostrado == esperado

    actualizados = _datos_validos(
        nombre="Consulta analítica actualizada",
        descripcion="Reemplazo completo sin credenciales.",
    )
    archivo_actualizado = _escribir_yaml(tmp_path, "experimento-actualizado.yaml", actualizados)

    resultado_update = _invocar(["experiment", "update", str(id_experimento), str(archivo_actualizado)])
    _exigir_exito(resultado_update, "experiment update")
    assert _mostrado(_invocar(["experiment", "show", str(id_experimento)])) == {
        **actualizados,
        "id": id_experimento,
    }

    resultado_delete = _invocar(["experiment", "delete", str(id_experimento)])
    _exigir_exito(resultado_delete, "experiment delete")
    assert _lista(_invocar(["experiment", "list"])) == []
    rechazo = _invocar(["experiment", "show", str(id_experimento)])
    assert rechazo.exit_code != 0
    assert f"id: no existe un Experimento con id={id_experimento}" in rechazo.output


def test_rn09_prueba_vinculada_update_delete_rechazados_nada_cambia(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """RN09; CU-01; `Experimento` + `Prueba` idénticos tras `update`/`delete` rechazados."""
    db_path = tmp_path / "dueldb-rn09.sqlite3"
    monkeypatch.setenv(DUELDB_DB, str(db_path))

    archivo_original = _escribir_yaml(tmp_path, "experimento-rn09.yaml", _datos_validos())
    id_experimento = _id_de_creacion(_invocar(["experiment", "create", str(archivo_original)]))
    _crear_prueba_vinculada(db_path, id_experimento)

    antes = _snapshot(db_path)
    assert len(antes["experimentos"]) == 1
    assert len(antes["pruebas"]) == 1

    archivo_cambiado = _escribir_yaml(
        tmp_path,
        "experimento-rn09-cambiado.yaml",
        _datos_validos(nombre="No se puede modificar", descripcion="RN09 bloquea cambios."),
    )

    _exigir_rechazo_rn09(
        _invocar(["experiment", "update", str(id_experimento), str(archivo_cambiado)]),
        "modificar",
    )
    assert _snapshot(db_path) == antes

    _exigir_rechazo_rn09(_invocar(["experiment", "delete", str(id_experimento)]), "eliminar")
    assert _snapshot(db_path) == antes


def test_regeneracion_archivos_generados_identicos_byte_a_byte(tmp_path: Path) -> None:
    """RF01; RNF01; RNF04; RNF05; `modelo/domain.yaml` + Jinja2 regenera sin diff."""
    renderizado = generador.renderizar()
    assert renderizado.keys() == generador.SALIDAS.keys()
    raiz_paquete = generador.RAIZ_PAQUETE

    for relativa, contenido in renderizado.items():
        checked_in = raiz_paquete / relativa
        assert checked_in.is_file(), f"falta salida generada: {relativa}"
        assert checked_in.read_text(encoding="utf-8") == contenido, relativa
        assert checked_in.read_bytes() == contenido.encode("utf-8"), relativa

    destino = tmp_path / "dueldb-regenerado"
    escrito = generador.generar(destino)
    assert escrito == renderizado

    for relativa in renderizado:
        regenerado = destino / relativa
        original = raiz_paquete / relativa
        assert regenerado.read_bytes() == original.read_bytes(), relativa
        assert regenerado.read_text(encoding="utf-8") == renderizado[relativa], relativa
