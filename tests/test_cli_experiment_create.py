"""Pruebas CLI `dueldb experiment create` — CU-01; RF01; RNF04; RNF08; RN09; Feature A 1.4."""

from __future__ import annotations

import copy
import sqlite3
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml
from click.testing import CliRunner

import dueldb.cli as cli_module
from dueldb.cli import cli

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

CAMPOS_OBLIGATORIOS_ESCENARIO = ["nombre", "tipo", "clientesConcurrentes"]


def _datos_validos() -> dict[str, Any]:
    """`Experimento` válido sin `id`; `Escenario` reducido; sin `mezcla`; sin `tamanioLote`; no secretos."""
    return {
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


def _escribir_yaml(tmp_path: Path, datos: Any, nombre: str = "experimento.yaml") -> Path:
    archivo = tmp_path / nombre
    archivo.write_text(yaml.safe_dump(datos, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return archivo


def _invocar_create(archivo: Path | None) -> Any:
    argumentos = ["experiment", "create"]
    if archivo is not None:
        argumentos.append(str(archivo))
    return CliRunner().invoke(cli, argumentos)


def _sin_traceback(salida: str) -> None:
    for marca in MARCAS_TRACEBACK:
        assert marca not in salida


def _campo_motivo(salida: str, campo: str) -> None:
    """Canonical `campo + motivo`; `loc` + `msg`; `loc` con puntos."""
    marcador = f"{campo}: "
    assert campo in salida
    assert marcador in salida, salida
    motivo = salida.split(marcador, 1)[1].splitlines()[0].strip()
    assert motivo
    _sin_traceback(salida)


def _repo_falso(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """Repo `Experimento` falso; `id` lo asigna repo; no toca persistencia real."""
    creados: list[Any] = []

    class RepoFalso:
        def __init__(self, conn: Any) -> None:
            self.conn = conn

        def create(self, experimento: Any) -> Any:
            creados.append(experimento)
            return SimpleNamespace(id=123)

    monkeypatch.setattr(cli_module, "ExperimentoRepo", RepoFalso, raising=False)

    conectar_original = sqlite3.connect

    def conectar_memoria(*args: Any, **kwargs: Any) -> sqlite3.Connection:
        return conectar_original(":memory:")

    monkeypatch.setattr(sqlite3, "connect", conectar_memoria)
    return creados


def _invalido(mutar: Any) -> dict[str, Any]:
    datos = copy.deepcopy(_datos_validos())
    mutar(datos)
    return datos


def test_dueldb_experiment_create_help_muestra_experimento_yaml_sin_campos_no_pedidos() -> None:
    """`dueldb experiment create <experimento.yaml>`; `id` no entra; no `mezcla`; no `tamanioLote`."""
    resultado = CliRunner().invoke(cli, ["experiment", "create", "--help"])

    assert resultado.exit_code == 0, resultado.output
    salida = resultado.output
    assert "experimento.yaml" in salida
    assert "mezcla" not in salida
    assert "tamanioLote" not in salida
    _sin_traceback(salida)


def test_experiment_create_sin_argumento_rechaza_campo_motivo_sin_traceback() -> None:
    """`dueldb experiment create`; `experimento.yaml`; `campo + motivo`; no traceback; no registra."""
    resultado = _invocar_create(None)

    assert resultado.exit_code != 0
    assert resultado.output.strip()
    _campo_motivo(resultado.output, "experimento.yaml")


def test_experiment_create_valido_persiste_experimento_completo_y_id_asignado_por_repo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Create válido; `id` repo; `nombre`; `descripcion`; `motores`; `escenarios`; `Escenario`; parámetros preservados."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    archivo = _escribir_yaml(tmp_path, datos)
    original = archivo.read_text(encoding="utf-8")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code == 0, resultado.output
    assert resultado.exception is None
    assert "id: 123" in resultado.output
    _sin_traceback(resultado.output)
    assert archivo.read_text(encoding="utf-8") == original
    assert len(creados) == 1

    recibido = creados[0]
    assert recibido.model_dump(mode="json", exclude={"id"}) == datos

    assert recibido.nombre == datos["nombre"]
    assert recibido.descripcion == datos["descripcion"]
    assert [motor.model_dump() for motor in recibido.motores] == datos["motores"]
    assert [escenario.model_dump() for escenario in recibido.escenarios] == datos["escenarios"]
    escenario = recibido.escenarios[0]
    assert escenario.nombre == "ingesta-eventos"
    assert escenario.tipo == "INGESTA"
    assert escenario.clientesConcurrentes == 4
    assert recibido.semilla == datos["semilla"]
    assert recibido.duracionWarmup == datos["duracionWarmup"]
    assert recibido.duracionMedicion == datos["duracionMedicion"]
    assert recibido.timeoutOperacion == datos["timeoutOperacion"]
    assert recibido.intervaloMuestreo == datos["intervaloMuestreo"]
    assert recibido.repeticiones == datos["repeticiones"]
    assert recibido.limites.model_dump() == datos["limites"]
    assert recibido.umbralError == datos["umbralError"]
    assert recibido.maxDescartes == datos["maxDescartes"]
    assert recibido.mínimos == datos["mínimos"]
    assert recibido.umbrales == datos["umbrales"]


def test_experiment_create_id_en_yaml_rechazado_campo_desconocido_sin_registrar(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`id` lo asigna el repositorio; YAML con campo `id` se rechaza como campo desconocido; no registra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["id"] = 999
    archivo = _escribir_yaml(tmp_path, datos)

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, "id")
    assert "id: no se permite; lo asigna el repositorio" in resultado.output
    assert creados == []


@pytest.mark.parametrize("campo", CAMPOS_OBLIGATORIOS_EXPERIMENTO)
def test_experiment_create_campo_obligatorio_ausente_rechaza_campo_motivo_sin_registrar(
    campo: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Campo ausente; `campo obligatorio ausente`; `campo + motivo`; `loc` + `msg`; no registra; `Experimento`."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    del datos[campo]
    archivo = _escribir_yaml(tmp_path, datos, f"falta-{campo}.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, campo)
    assert creados == []


@pytest.mark.parametrize("campo", CAMPOS_OBLIGATORIOS_ESCENARIO)
def test_experiment_create_escenario_campo_obligatorio_ausente_rechaza_sin_registrar(
    campo: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`Escenario` `nombre`/`tipo`/`clientesConcurrentes`; campo ausente; `escenarios.0.<campo>`; no registra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    del datos["escenarios"][0][campo]
    archivo = _escribir_yaml(tmp_path, datos, f"falta-escenario-{campo}.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, f"escenarios.0.{campo}")
    assert creados == []


@pytest.mark.parametrize("campo_limite", ["cpu", "ramBytes", "discoBytes"])
def test_experiment_create_limites_campo_obligatorio_ausente_rechaza_sin_registrar(
    campo_limite: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`limites` `cpu`/`ramBytes`/`discoBytes`; campo ausente; `loc` + `msg`; no registra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    del datos["limites"][campo_limite]
    archivo = _escribir_yaml(tmp_path, datos, f"falta-limites-{campo_limite}.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, f"limites.{campo_limite}")
    assert creados == []


@pytest.mark.parametrize("tipo", ["INGESTA", "CONSULTA", "MIXTO"])
def test_experiment_create_acepta_los_tres_tipos_de_escenario(
    tipo: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`tipo` `Literal["INGESTA","CONSULTA","MIXTO"]`; `Escenario` sin campos extra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["escenarios"][0]["tipo"] = tipo
    archivo = _escribir_yaml(tmp_path, datos, f"tipo-{tipo}.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code == 0, resultado.output
    assert len(creados) == 1
    assert creados[0].escenarios[0].tipo == tipo


@pytest.mark.parametrize("tipo_invalido", ["MEZCLA", "mezcla", "ingesta", "INGESTA ", 1, None, True, "tamanioLote"])
def test_experiment_create_tipo_invalido_rechaza_campo_motivo_sin_registrar(
    tipo_invalido: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`tipo`; valores fuera de INGESTA/CONSULTA/MIXTO; no coerción; `escenarios.0.tipo`; no registra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["escenarios"][0]["tipo"] = tipo_invalido
    archivo = _escribir_yaml(tmp_path, datos, "tipo-invalido.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, "escenarios.0.tipo")
    assert creados == []


@pytest.mark.parametrize("campo_extra", ["mezcla", "tamanioLote", "id", "tipoExtra"])
def test_experiment_create_escenario_rechaza_campos_no_pedidos_sin_registrar(
    campo_extra: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No `mezcla`; no `tamanioLote`; `Escenario` reducido; extra `id` no añade campos; no registra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["escenarios"][0][campo_extra] = {} if campo_extra == "mezcla" else 1
    archivo = _escribir_yaml(tmp_path, datos, f"extra-escenario-{campo_extra}.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, f"escenarios.0.{campo_extra}")
    assert "Extra inputs are not permitted" in resultado.output
    assert creados == []


def test_experiment_create_repeticiones_omitida_usa_default_5(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`repeticiones=5`; valor por defecto `5`; `mínimo permitido repeticiones=5`; `mínimos`; `umbrales`."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    del datos["repeticiones"]
    archivo = _escribir_yaml(tmp_path, datos, "repeticiones-omitida.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code == 0, resultado.output
    assert len(creados) == 1
    assert creados[0].repeticiones == 5


@pytest.mark.parametrize(
    ("campo", "valor_invalido"),
    [
        ("nombre", 1),
        ("nombre", None),
        ("descripcion", 1),
        ("motores", []),
        ("motores", "PostgreSQL"),
        ("motores", [{"nombre": "PostgreSQL"}]),
        ("escenarios", []),
        ("escenarios", [{"nombre": "x", "tipo": "INGESTA", "clientesConcurrentes": "1"}]),
        ("semilla", "42"),
        ("semilla", 1.5),
        ("semilla", True),
        ("duracionWarmup", "5"),
        ("duracionWarmup", None),
        ("duracionWarmup", True),
        ("duracionMedicion", "30"),
        ("duracionMedicion", None),
        ("timeoutOperacion", "10"),
        ("timeoutOperacion", None),
        ("intervaloMuestreo", "1"),
        ("intervaloMuestreo", None),
        ("intervaloMuestreo", True),
        ("repeticiones", "5"),
        ("repeticiones", 1.5),
        ("repeticiones", True),
        ("repeticiones", None),
        ("umbralError", "1%"),
        ("umbralError", "0.01"),
        ("umbralError", None),
        ("umbralError", True),
        ("maxDescartes", "3"),
        ("maxDescartes", 1.5),
        ("maxDescartes", True),
    ],
)
def test_experiment_create_tipo_invalido_campo_motivo_sin_registrar(
    campo: str,
    valor_invalido: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Tipo/estructura inválida; sin coerción; `campo + motivo`; `loc` + `msg`; no registra; `motores`; `escenarios`."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos[campo] = valor_invalido
    archivo = _escribir_yaml(tmp_path, datos, "tipo-invalido.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    campo_error = campo
    if campo == "motores" and valor_invalido == [{"nombre": "PostgreSQL"}]:
        campo_error = "motores.0.version"
    elif campo == "escenarios" and isinstance(valor_invalido, list) and valor_invalido:
        campo_error = "escenarios.0.clientesConcurrentes"
    _campo_motivo(resultado.output, campo_error)
    assert creados == []


@pytest.mark.parametrize(
    ("campo_limite", "valor_invalido"),
    [
        ("cpu", 0),
        ("cpu", -1),
        ("cpu", -0.1),
        ("cpu", "1"),
        ("cpu", None),
        ("cpu", True),
        ("ramBytes", 0),
        ("ramBytes", -1),
        ("ramBytes", 1.0),
        ("ramBytes", "1"),
        ("ramBytes", None),
        ("ramBytes", True),
        ("discoBytes", 0),
        ("discoBytes", -1),
        ("discoBytes", 1.5),
        ("discoBytes", "1"),
        ("discoBytes", None),
        ("discoBytes", True),
    ],
)
def test_experiment_create_limites_invalidos_o_rango_rechaza_sin_registrar(
    campo_limite: str,
    valor_invalido: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`limites`; `cpu`; `ramBytes`; `discoBytes`; `limites <= 0`; `límites positivos`; sin coerción; no registra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["limites"][campo_limite] = valor_invalido
    archivo = _escribir_yaml(tmp_path, datos, f"limite-invalido-{campo_limite}.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, f"limites.{campo_limite}")
    assert creados == []


def test_experiment_create_repeticiones_minimo_configurable_rechaza_por_debajo_del_minimo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`repeticiones < min`; `repeticiones`; `mínimos`; `repeticiones=5`; `mínimo permitido repeticiones=5`; no registra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["repeticiones"] = 4
    archivo = _escribir_yaml(tmp_path, datos, "repeticiones-bajo-minimo.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, "repeticiones")
    assert "repeticiones: no puede ser menor que mínimos.repeticiones" in resultado.output
    assert creados == []


def test_experiment_create_minimos_repeticiones_no_permite_minimo_menor_de_5(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`mínimos.repeticiones`; `mínimo permitido repeticiones`; `mínimo permitido repeticiones=5`; `repeticiones`; no registra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["mínimos"]["repeticiones"] = 4
    archivo = _escribir_yaml(tmp_path, datos, "minimo-repeticiones-invalido.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, "mínimos.repeticiones")
    assert "mínimos.repeticiones: mínimo permitido repeticiones" in resultado.output
    assert creados == []


def test_experiment_create_motores_menor_que_minimo_rechaza_sin_registrar(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`motores < min`; `motores==2`; `mínimos.motores`; `motores` con menos de dos; no registra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["mínimos"]["motores"] = 3
    archivo = _escribir_yaml(tmp_path, datos, "motores-bajo-minimo.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, "motores")
    assert creados == []


def test_experiment_create_escenarios_menor_que_minimo_rechaza_sin_registrar(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`escenarios < min`; `escenarios==1`; `mínimos.escenarios`; `escenarios con 0`; no registra."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["mínimos"]["escenarios"] = 2
    archivo = _escribir_yaml(tmp_path, datos, "escenarios-bajo-minimo.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, "escenarios")
    assert creados == []


@pytest.mark.parametrize("valor_umbral", [1.1, -0.1, "1%", "1 %", "1.1", "-0.1", "1", -1])
def test_experiment_create_umbral_error_rango_y_porcentaje_rechaza_sin_registrar(
    valor_umbral: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`umbralError` fracción 0-1; `umbralError=0.01`; no `umbralError=1%`; `1 % = 0.01`; rechaza `1.1`, `-0.1`."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["umbralError"] = valor_umbral
    archivo = _escribir_yaml(tmp_path, datos, "umbral-error-invalido.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, "umbralError")
    assert creados == []


def test_experiment_create_umbral_error_cero_uno_y_umbrales_preservados(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`umbralError`; `umbrales`; `maxDescartes`; `intervaloMuestreo`; `mínimos`; `umbralError=0.01`; `maxDescartes=3`."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["umbralError"] = 0.01
    datos["maxDescartes"] = 3
    datos["intervaloMuestreo"] = 1
    datos["umbrales"] = {"umbralError": 0.01, "maxDescartes": 3, "intervaloMuestreo": 1}
    archivo = _escribir_yaml(tmp_path, datos, "umbrales-validos.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code == 0, resultado.output
    assert len(creados) == 1
    recibido = creados[0]
    assert recibido.umbralError == 0.01
    assert recibido.maxDescartes == 3
    assert recibido.intervaloMuestreo == 1
    assert recibido.umbrales == datos["umbrales"]
    assert recibido.mínimos == datos["mínimos"]


def test_experiment_create_yaml_malformado_rechaza_campo_motivo_sin_registrar(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """YAML malformado vs schema inválido; `yaml.safe_load`; `campo + motivo`; no traceback; no registra."""
    creados = _repo_falso(monkeypatch)
    archivo = tmp_path / "malformado.yaml"
    archivo.write_text("nombre: [\n", encoding="utf-8")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    _campo_motivo(resultado.output, "experimento.yaml")
    assert creados == []


def test_experiment_create_invalido_no_llama_experimento_ni_prueba_y_corregir_permite_create(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Rechazo + permitir corregir; no registra `Experimento`; no registra `Prueba`; corregir + create; original intacto."""
    creados = _repo_falso(monkeypatch)
    pruebas_creadas: list[Any] = []

    class PruebaRepoFalso:
        def __init__(self, conn: Any) -> None:
            self.conn = conn

        def create(self, prueba: Any) -> Any:
            pruebas_creadas.append(prueba)
            return prueba

    monkeypatch.setattr(cli_module, "PruebaRepo", PruebaRepoFalso, raising=False)

    datos_invalidos = _datos_validos()
    datos_invalidos["repeticiones"] = 4
    archivo = _escribir_yaml(tmp_path, datos_invalidos, "corregible.yaml")
    original_invalido = archivo.read_text(encoding="utf-8")

    rechazado = _invocar_create(archivo)

    assert rechazado.exit_code != 0
    _campo_motivo(rechazado.output, "repeticiones")
    assert archivo.read_text(encoding="utf-8") == original_invalido
    assert creados == []
    assert pruebas_creadas == []

    corregido = archivo.read_text(encoding="utf-8").replace("repeticiones: 4", "repeticiones: 5", 1)
    archivo.write_text(corregido, encoding="utf-8")
    reintentado = _invocar_create(archivo)

    assert reintentado.exit_code == 0, reintentado.output
    assert len(creados) == 1
    assert pruebas_creadas == []
    assert "id: 123" in reintentado.output
    _sin_traceback(rechazado.output)
    _sin_traceback(reintentado.output)


def test_experiment_create_no_acepta_mezcla_tamaniolimite_ni_campos_inventados_sin_registrar(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No `mezcla`. No `tamanioLote`. No campos inventados. No secretos. `Escenario` solo campos pedidos."""
    creados = _repo_falso(monkeypatch)
    datos = _datos_validos()
    datos["mezcla"] = {}
    datos["tamanioLote"] = 1
    datos["escenarios"][0]["mezcla"] = {}
    datos["escenarios"][0]["tamanioLote"] = 1
    archivo = _escribir_yaml(tmp_path, datos, "campos-no-pedidos.yaml")

    resultado = _invocar_create(archivo)

    assert resultado.exit_code != 0
    for campo in ("mezcla", "tamanioLote", "escenarios.0.mezcla", "escenarios.0.tamanioLote"):
        _campo_motivo(resultado.output, campo)
    assert creados == []


def test_ejemplo_real_valido_pasa_validate_y_create(monkeypatch: pytest.MonkeyPatch) -> None:
    """Archivo real `experiments/ejemplo-experimento.yaml`; sin `id`; `validate` + `create`; CU-01; RF01; RNF04."""
    creados = _repo_falso(monkeypatch)
    archivo = Path(__file__).resolve().parents[1] / "experiments" / "ejemplo-experimento.yaml"

    resultado_validate = CliRunner().invoke(cli, ["validate", str(archivo)])
    resultado_create = _invocar_create(archivo)

    assert resultado_validate.exit_code == 0, resultado_validate.output
    assert resultado_create.exit_code == 0, resultado_create.output
    assert len(creados) == 1
    assert "id: 123" in resultado_create.output
    _sin_traceback(resultado_validate.output)
    _sin_traceback(resultado_create.output)


def test_ejemplo_real_invalido_falla_validate_y_create_solo_por_repeticiones(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Archivo real invalido; sin `id`; `repeticiones`; `validate` + `create`; no registra; `campo + motivo`."""
    creados = _repo_falso(monkeypatch)
    archivo = Path(__file__).resolve().parents[1] / "experiments" / "ejemplo-experimento-invalido.yaml"
    motivo_esperado = "repeticiones: no puede ser menor que mínimos.repeticiones"

    resultado_validate = CliRunner().invoke(cli, ["validate", str(archivo)])
    resultado_create = _invocar_create(archivo)

    for resultado in (resultado_validate, resultado_create):
        assert resultado.exit_code != 0
        salida = resultado.output.strip()
        if salida.startswith("Error: "):
            salida = salida.removeprefix("Error: ")
        assert salida == motivo_esperado
        _sin_traceback(resultado.output)
    assert creados == []
