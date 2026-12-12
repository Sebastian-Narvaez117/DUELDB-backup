"""Pruebas CLI `dueldb experiment update` + RN09 — CU-01; RF01; RNF04; RNF08; RN09; Feature A 1.6."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml
from click.testing import CliRunner

from dueldb.almacen.repositorio import ExperimentoRepo, PruebaRepo, crear_esquema
from dueldb.cli import cli
from dueldb.configuracion import CAMPO_ID, MOTIVO_ID_NO_PERMITIDO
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

CAMPOS_OBLIGATORIOS_EXPERIMENTO = [
    "nombre",
    "descripcion",
    "motores",
    "escenarios",
    "semilla",
    "duracionWarmup",
    "duracionMedicion",
    "timeoutOperacion",
    "intervaloMuestreo",
    "limites",
    "umbralError",
    "maxDescartes",
    "mínimos",
    "umbrales",
]

CAMPOS_UPDATE_COMPLETOS = [
    "nombre",
    "descripcion",
    "motores",
    "escenarios",
    "semilla",
    "limites",
    "mínimos",
    "umbrales",
    "repeticiones",
    "umbralError",
    "maxDescartes",
    "duracionWarmup",
    "duracionMedicion",
    "timeoutOperacion",
    "intervaloMuestreo",
]


def _datos_validos(**overrides: Any) -> dict[str, Any]:
    """`Experimento` válido sin `id`; `Escenario` reducido; no `mezcla`; no `tamanioLote`; sin secretos."""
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
        "intervaloMuestreo": 1,
        "repeticiones": 5,
        "limites": {"cpu": 2.0, "ramBytes": 2_147_483_648, "discoBytes": 10_737_418_240},
        "umbralError": 0.01,
        "maxDescartes": 3,
        "mínimos": {"repeticiones": 5, "motores": 2, "escenarios": 1},
        "umbrales": {"umbralError": 0.01, "maxDescartes": 3, "intervaloMuestreo": 1},
    }
    datos.update(overrides)
    return datos


def _datos_actualizados() -> dict[str, Any]:
    """Reemplazo completo con cambios en todos los campos; `tipo`; `Escenario`; `mínimos`; `umbrales`."""
    return {
        "nombre": "Consulta analítica actualizada",
        "descripcion": "Reemplazo completo, no patch; sin credenciales.",
        "motores": [
            {"nombre": "PostgreSQL", "version": "18.1"},
            {"nombre": "MongoDB", "version": "8.2.1"},
        ],
        "escenarios": [
            {"nombre": "consulta-intensiva", "tipo": "CONSULTA", "clientesConcurrentes": 8},
        ],
        "semilla": 1337,
        "duracionWarmup": 12.5,
        "duracionMedicion": 45.0,
        "timeoutOperacion": 20.0,
        "intervaloMuestreo": 2.0,
        "repeticiones": 6,
        "limites": {"cpu": 4.0, "ramBytes": 4_294_967_296, "discoBytes": 21_474_836_480},
        "umbralError": 0.02,
        "maxDescartes": 4,
        "mínimos": {"repeticiones": 6, "motores": 2, "escenarios": 1},
        "umbrales": {"umbralError": 0.02, "maxDescartes": 4, "intervaloMuestreo": 2},
    }


def _escribir_yaml(tmp_path: Path, datos: Any, nombre: str = "experimento-update.yaml") -> Path:
    archivo = tmp_path / nombre
    archivo.write_text(yaml.safe_dump(datos, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return archivo


def _db(tmp_path: Path, monkeypatch: Any, nombre: str = "dueldb-update.sqlite3") -> Path:
    """`DUELDB_DB`; mismo mecanismo `experiment create/list/show`."""
    db_path = tmp_path / nombre
    monkeypatch.setenv(DUELDB_DB, str(db_path))
    return db_path


def _conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    crear_esquema(conn)
    return conn


def _crear_experimento(db_path: Path, datos: dict[str, Any] | None = None) -> Experimento:
    """Crea `Experimento` por repo; `id` asignado por repo; no secretos; `Prueba` no se crea aquí."""
    experimento = Experimento.model_validate(
        {**(datos or _datos_validos()), "id": 0},
        strict=True,
    )
    conn = _conn(db_path)
    try:
        creado = ExperimentoRepo(conn).create(experimento)
        conn.commit()
        return creado
    finally:
        conn.close()


def _crear_prueba(db_path: Path, experimento_id: int) -> Prueba:
    """Crea `Prueba` vinculada mediante `PruebaRepo`; ningún comando CLI crea `Prueba` en Feature A."""
    inicio = datetime(2026, 12, 11, 12, 0, 0, tzinfo=UTC)
    prueba = Prueba.model_validate(
        {
            "id": 0,
            "experimentoId": experimento_id,
            "numRepeticion": 1,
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
    """Contenido persistido `Experimento`, `Prueba`, `Escenario`, `MotorBD`, `LimitesRecursos`; sin mutaciones."""
    conn = sqlite3.connect(str(db_path))
    try:
        experimentos = conn.execute("SELECT id, datos FROM experimentos ORDER BY id ASC").fetchall()
        pruebas = conn.execute("SELECT id, experimento_id, datos FROM pruebas ORDER BY id ASC").fetchall()
        return {"experimentos": experimentos, "pruebas": pruebas}
    finally:
        conn.close()


def _invocar(argumentos: list[str]) -> Any:
    return CliRunner().invoke(cli, argumentos)


def _invocar_update(id_experimento: int | str, archivo: Path | None) -> Any:
    argumentos = ["experiment", "update", str(id_experimento)]
    if archivo is not None:
        argumentos.append(str(archivo))
    return _invocar(argumentos)


def _mostrar(id_experimento: int) -> Any:
    return _invocar(["experiment", "show", str(id_experimento)])


def _sin_traceback(salida: str) -> None:
    for marca in MARCAS_TRACEBACK:
        assert marca not in salida


def _campo_motivo(salida: str, campo: str) -> None:
    """Canonical `campo + motivo`; `campo: motivo`; `loc` + `msg`; no traceback."""
    assert salida.strip(), salida
    marcador = f"{campo}: "
    assert marcador in salida, salida
    motivo = salida.split(marcador, 1)[1].splitlines()[0].strip()
    assert motivo, salida
    _sin_traceback(salida)


def _mensaje(resultado: Any) -> str:
    salida = resultado.output.strip()
    if salida.startswith("Error: "):
        salida = salida.removeprefix("Error: ")
    return salida


def test_experiment_update_reemplaza_completo_revalida_id_inmutable_y_sin_prueba_permite(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """Update válido sin `Prueba`; reemplazo completo no patch; `id` inmutable; no borra otros `Experimento`."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path, _datos_validos(nombre="Original", descripcion="Antes"))
    id_experimento = creado.id
    otro = _crear_experimento(db_path, _datos_validos(nombre="No tocar"))

    actualizado = _datos_actualizados()
    archivo = _escribir_yaml(tmp_path, actualizado)

    resultado = _invocar_update(id_experimento, archivo)

    assert resultado.exit_code == 0, resultado.output
    _sin_traceback(resultado.output)

    mostrado_resultado = _mostrar(id_experimento)
    assert mostrado_resultado.exit_code == 0, mostrado_resultado.output
    mostrado = json.loads(mostrado_resultado.output)

    esperado = Experimento.model_validate(
        {**actualizado, "id": id_experimento},
        strict=True,
    ).model_dump(mode="json")
    assert mostrado == esperado
    for campo in CAMPOS_UPDATE_COMPLETOS:
        assert campo in mostrado
    assert mostrado["id"] == id_experimento
    assert mostrado["nombre"] != "Original"
    assert mostrado["descripcion"] != "Antes"
    assert mostrado["escenarios"][0]["nombre"] == "consulta-intensiva"
    assert mostrado["escenarios"][0]["tipo"] == "CONSULTA"
    assert mostrado["escenarios"][0]["clientesConcurrentes"] == 8
    assert {motor["nombre"] for motor in mostrado["motores"]} == {"PostgreSQL", "MongoDB"}
    assert mostrado["motores"] != [{"nombre": "PostgreSQL", "version": "17.4"}, {"nombre": "MongoDB", "version": "8.0.4"}]

    lista = json.loads(_invocar(["experiment", "list"]).output)
    por_id = {experimento["id"]: experimento for experimento in lista}
    assert por_id[id_experimento] == esperado
    assert por_id[otro.id]["nombre"] == "No tocar"
    assert por_id[otro.id] == otro.model_dump(mode="json")
    assert _snapshot(db_path)["pruebas"] == []


def test_experiment_update_campo_obligatorio_ausente_rechaza_original_intacto(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """`campo obligatorio ausente`; reemplazo completo no rellena; no original change; `campo + motivo`."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path)
    antes = _snapshot(db_path)

    for campo in CAMPOS_OBLIGATORIOS_EXPERIMENTO:
        datos = _datos_actualizados()
        del datos[campo]
        archivo = _escribir_yaml(tmp_path, datos, f"falta-{campo}.yaml")

        resultado = _invocar_update(creado.id, archivo)

        assert resultado.exit_code != 0, campo
        _campo_motivo(resultado.output, campo)
        assert _snapshot(db_path) == antes, campo


def test_experiment_update_tipo_rango_minimos_y_revalidacion_compartida_original_intacto(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """Invalid type; rango; `mínimos`; `umbrales`; `repeticiones`; `motores`; `escenarios`; `limites`; duraciones; `tipo`."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path)
    antes = _snapshot(db_path)

    casos: list[tuple[str, Any]] = [
        ("nombre", {"nombre": 1}),
        ("repeticiones", {"repeticiones": "5"}),
        ("repeticiones", {"repeticiones": 4}),
        ("motores", {"motores": []}),
        ("motores", {"motores": "PostgreSQL"}),
        ("escenarios", {"escenarios": []}),
        ("semilla", {"semilla": "42"}),
        ("semilla", {"semilla": True}),
        ("duracionWarmup", {"duracionWarmup": "5"}),
        ("duracionMedicion", {"duracionMedicion": None}),
        ("timeoutOperacion", {"timeoutOperacion": "10"}),
        ("intervaloMuestreo", {"intervaloMuestreo": False}),
        ("umbralError", {"umbralError": 1.1}),
        ("umbralError", {"umbralError": -0.1}),
        ("umbralError", {"umbralError": "1%"}),
        ("maxDescartes", {"maxDescartes": 1.5}),
    ]

    for numero, (campo, mutaciones) in enumerate(casos):
        datos = _datos_actualizados()
        datos.update(mutaciones)
        archivo = _escribir_yaml(tmp_path, datos, f"invalido-{numero}.yaml")

        resultado = _invocar_update(creado.id, archivo)

        assert resultado.exit_code != 0, (campo, resultado.output)
        _campo_motivo(resultado.output, campo)
        assert _snapshot(db_path) == antes

    casos_anidados: list[tuple[str, Any]] = [
        ("escenarios.0.tipo", ("escenarios", 0, "tipo", "MEZCLA")),
        ("escenarios.0.tipo", ("escenarios", 0, "tipo", "mezcla")),
        ("escenarios.0.nombre", ("escenarios", 0, "nombre", 1)),
        ("escenarios.0.clientesConcurrentes", ("escenarios", 0, "clientesConcurrentes", "4")),
        ("mínimos.repeticiones", ("mínimos", None, "repeticiones", 4)),
        ("mínimos.motores", ("mínimos", None, "motores", 3)),
        ("mínimos.escenarios", ("mínimos", None, "escenarios", 2)),
        ("umbrales.umbralError", ("umbrales", None, "umbralError", 1.1)),
        ("limites.cpu", ("limites", None, "cpu", 0)),
        ("limites.ramBytes", ("limites", None, "ramBytes", -1)),
        ("limites.discoBytes", ("limites", None, "discoBytes", 1.5)),
    ]

    for numero, (campo, mutacion) in enumerate(casos_anidados):
        raiz, _indice, subcampo, valor = mutacion
        datos = _datos_actualizados()
        if raiz == "escenarios":
            datos["escenarios"][0][subcampo] = valor
        else:
            datos[raiz][subcampo] = valor
        archivo = _escribir_yaml(tmp_path, datos, f"invalido-anidado-{numero}.yaml")

        resultado = _invocar_update(creado.id, archivo)

        assert resultado.exit_code != 0, (campo, resultado.output)
        _campo_motivo(resultado.output, campo)
        assert _snapshot(db_path) == antes

    # Misma validación compartida que `validate` + `create`; rechazo corregible; no registra/no altera.
    datos_invalidos = _datos_actualizados()
    datos_invalidos["repeticiones"] = 4
    archivo_invalido = _escribir_yaml(tmp_path, datos_invalidos, "comparar-validacion.yaml")

    validacion = _invocar(["validate", str(archivo_invalido)])
    creacion = _invocar(["experiment", "create", str(archivo_invalido)])
    actualizacion = _invocar_update(creado.id, archivo_invalido)

    assert validacion.exit_code != 0
    assert creacion.exit_code != 0
    assert actualizacion.exit_code != 0
    assert _mensaje(actualizacion) == _mensaje(validacion) == _mensaje(creacion)
    assert _snapshot(db_path) == antes

    corregido = _datos_actualizados()
    archivo_corregido = _escribir_yaml(tmp_path, corregido, "corregido.yaml")
    reintentado = _invocar_update(creado.id, archivo_corregido)
    assert reintentado.exit_code == 0, reintentado.output


def test_experiment_update_id_en_yaml_rechazado_igual_que_create_original_intacto(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """`id` inmutable; YAML con `id` rechazado igual que en `create`; no se permite; original intacto."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path)
    antes = _snapshot(db_path)

    datos = _datos_actualizados()
    datos[CAMPO_ID] = 999
    archivo = _escribir_yaml(tmp_path, datos)

    resultado = _invocar_update(creado.id, archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, CAMPO_ID)
    assert f"{CAMPO_ID}: {MOTIVO_ID_NO_PERMITIDO}" in resultado.output
    assert _snapshot(db_path) == antes

    mostrado = _mostrar(creado.id)
    assert mostrado.exit_code == 0, mostrado.output
    assert json.loads(mostrado.output)["id"] == creado.id


def test_experiment_update_id_inexistente_falla_id_motivo_sin_cambios(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """`id` inexistente rechaza `id` + motivo; salida distinta de 0; no altera `Experimento`; no `Prueba`."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path)
    antes = _snapshot(db_path)
    archivo = _escribir_yaml(tmp_path, _datos_actualizados())
    id_inexistente = creado.id + 999

    resultado = _invocar_update(id_inexistente, archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, CAMPO_ID)
    assert str(id_inexistente) in resultado.output
    motivo = resultado.output.split("id: ", 1)[1].splitlines()[0].strip()
    assert motivo
    assert _snapshot(db_path) == antes


def test_experiment_update_yaml_invalido_o_malformado_original_intacto(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """YAML inválido o malformado; no original change; `campo + motivo`; no traceback; no `Prueba`."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path)
    antes = _snapshot(db_path)

    malformado = tmp_path / "malformado.yaml"
    malformado.write_text("nombre: [\n", encoding="utf-8")

    resultado = _invocar_update(creado.id, malformado)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, "experimento.yaml")
    assert _snapshot(db_path) == antes

    escalar = tmp_path / "escalar.yaml"
    escalar.write_text("42\n", encoding="utf-8")

    resultado_escalar = _invocar_update(creado.id, escalar)

    assert resultado_escalar.exit_code != 0
    _campo_motivo(resultado_escalar.output, "nombre")
    assert _snapshot(db_path) == antes


def test_experiment_update_rn09_prueba_vinculada_rechaza_sin_cambiar_experimento_ni_prueba(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """RN09: `Prueba` vinculada bloquea cualquier `update`; `Experimento`, `Prueba` idénticos; `campo + motivo`."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path)
    id_experimento = creado.id
    prueba_creada = _crear_prueba(db_path, id_experimento)
    assert prueba_creada.experimentoId == id_experimento

    antes = _snapshot(db_path)
    assert len(antes["experimentos"]) == 1
    assert len(antes["pruebas"]) == 1

    datos_update = _datos_actualizados()
    archivo = _escribir_yaml(tmp_path, datos_update)

    resultado = _invocar_update(id_experimento, archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, CAMPO_ID)
    assert "RN09" in resultado.output
    assert _snapshot(db_path) == antes

    mostrado = _mostrar(id_experimento)
    assert mostrado.exit_code == 0, mostrado.output
    assert json.loads(mostrado.output) == creado.model_dump(mode="json")

    conn = sqlite3.connect(str(db_path))
    try:
        prueba_leida = PruebaRepo(conn).get(prueba_creada.id)
    finally:
        conn.close()
    assert prueba_leida == prueba_creada


def test_experiment_update_sin_prueba_vinculada_permite_y_no_borra_pruebas_de_otros(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """RN09 condicional: sin `Prueba` en este `Experimento`, update permite; `Prueba` de otros no bloquea ni se borra."""
    db_path = _db(tmp_path, monkeypatch)
    creado = _crear_experimento(db_path, _datos_validos(nombre="Sin prueba"))
    otro = _crear_experimento(db_path, _datos_validos(nombre="Otro con Prueba vinculada"))
    prueba_otro = _crear_prueba(db_path, otro.id)
    pruebas_antes = _snapshot(db_path)["pruebas"]

    archivo = _escribir_yaml(tmp_path, _datos_actualizados())

    resultado = _invocar_update(creado.id, archivo)

    assert resultado.exit_code == 0, resultado.output
    despues = _snapshot(db_path)
    assert len(despues["pruebas"]) == len(pruebas_antes) == 1
    assert despues["pruebas"] == pruebas_antes
    assert prueba_otro.experimentoId == otro.id


def test_ejemplo_real_experiments_ejemplo_experimento_yaml_update(
    tmp_path: Path,
    monkeypatch: Any,
) -> None:
    """Archivo real `experiments/ejemplo-experimento.yaml`; `experiment update`; sin `id`; contenido revalidado."""
    db_path = _db(tmp_path, monkeypatch, "ejemplo-real-update.sqlite3")
    archivo_real = RAIZ / "experiments" / "ejemplo-experimento.yaml"
    original_archivo = archivo_real.read_text(encoding="utf-8")

    resultado_create = _invocar(["experiment", "create", str(archivo_real)])

    assert resultado_create.exit_code == 0, resultado_create.output
    match = re.search(r"(?m)^id: (\d+)$", resultado_create.output)
    assert match is not None, resultado_create.output
    id_experimento = int(match.group(1))

    resultado_update = _invocar_update(id_experimento, archivo_real)

    assert resultado_update.exit_code == 0, resultado_update.output
    mostrado_resultado = _mostrar(id_experimento)
    assert mostrado_resultado.exit_code == 0, mostrado_resultado.output
    mostrado = json.loads(mostrado_resultado.output)

    assert mostrado["id"] == id_experimento
    assert mostrado["nombre"] == "Comparación PostgreSQL JSONB vs MongoDB"
    assert mostrado["descripcion"].startswith("Experimento reproducible")
    assert mostrado["motores"] == [
        {"nombre": "PostgreSQL", "version": "17.4"},
        {"nombre": "MongoDB", "version": "8.0.4"},
    ]
    assert len(mostrado["escenarios"]) == 3
    assert {escenario["tipo"] for escenario in mostrado["escenarios"]} == {"INGESTA", "CONSULTA", "MIXTO"}
    assert mostrado["semilla"] == 42
    assert mostrado["repeticiones"] == 5
    assert mostrado["umbralError"] == 0.01
    assert mostrado["maxDescartes"] == 3
    assert mostrado["limites"] == {"cpu": 2.0, "ramBytes": 2_147_483_648, "discoBytes": 10_737_418_240}
    assert mostrado["mínimos"] == {"repeticiones": 5, "motores": 2, "escenarios": 1}
    assert mostrado["umbrales"] == {"umbralError": 0.01, "maxDescartes": 3, "intervaloMuestreo": 1}
    assert archivo_real.read_text(encoding="utf-8") == original_archivo
    _sin_traceback(resultado_update.output)
