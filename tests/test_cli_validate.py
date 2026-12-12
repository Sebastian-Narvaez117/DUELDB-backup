"""Pruebas CLI `dueldb validate` — CU-01; RF01; RNF04; RNF08; Feature A 1.3."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from dueldb.almacen.repositorio import ExperimentoRepo, PruebaRepo
from dueldb.cli import cli

RAIZ = Path(__file__).resolve().parents[1]
EXPERIMENTO_VALIDO = RAIZ / "experiments" / "ejemplo-experimento.yaml"
EXPERIMENTO_INVALIDO = RAIZ / "experiments" / "ejemplo-experimento-invalido.yaml"

PLAN_M_E_R = "motores × escenarios × repeticiones"
MARCAS_TRACEBACK = (
    "Traceback (most recent call last)",
    "Traceback",
    "ValidationError",
    "ScannerError",
    "ConstructorError",
    "ComposerError",
)


def _invocar(argumentos: list[str]) -> Any:
    return CliRunner().invoke(cli, argumentos)


def _sin_traceback(salida: str) -> None:
    for marca in MARCAS_TRACEBACK:
        assert marca not in salida


def _campo_motivo(salida: str, campo: str) -> None:
    """Canonical `campo + motivo`; `loc` + `msg`; `loc` con puntos."""
    marcador = f"{campo}: "
    assert campo in salida
    assert marcador in salida
    motivo = salida.split(marcador, 1)[1].splitlines()[0].strip()
    assert motivo


def _contenido_valido() -> str:
    return EXPERIMENTO_VALIDO.read_text(encoding="utf-8")


def _archivo(tmp_path: Path, contenido: str, nombre: str = "experimento.yaml") -> Path:
    archivo = tmp_path / nombre
    archivo.write_text(contenido, encoding="utf-8")
    return archivo


def _variante_repeticiones(contenido: str, repeticiones: int) -> str:
    return contenido.replace("repeticiones: 5", f"repeticiones: {repeticiones}", 1)


def test_dueldb_help_lista_validate_sin_traceback() -> None:
    """`dueldb --help`; subcomando `validate`; no traceback. CU-01; RF01; RNF04."""
    resultado = _invocar(["--help"])

    assert resultado.exit_code == 0, resultado.output
    assert resultado.exception is None
    assert "DuelDB" in resultado.output
    assert "validate" in resultado.output
    _sin_traceback(resultado.output)


def test_dueldb_validate_help_muestra_experimento_yaml_sin_traceback() -> None:
    """`dueldb validate --help`; `dueldb validate <experimento.yaml>`; no comandos inventados."""
    resultado = _invocar(["validate", "--help"])

    assert resultado.exit_code == 0, resultado.output
    assert resultado.exception is None
    salida = resultado.output
    assert "validate" in salida
    assert "experimento.yaml" in salida
    assert "mezcla" not in salida
    assert "tamanioLote" not in salida
    _sin_traceback(salida)


def test_dueldb_validate_sin_argumento_rechaza_campo_motivo_sin_traceback() -> None:
    """`dueldb validate`; invocación sin `<experimento.yaml>`; error `campo + motivo`; no traceback."""
    resultado = _invocar(["validate"])

    assert resultado.exit_code != 0
    assert resultado.output.strip()
    assert ": " in resultado.output
    assert "experimento" in resultado.output.lower()
    _sin_traceback(resultado.output)


def test_dueldb_validate_experimento_valido_exit_0_plan_m_e_r() -> None:
    """Válido `exit 0`; plan `motores × escenarios × repeticiones`; conteo M×E×R; no ejecutar."""
    resultado = _invocar(["validate", str(EXPERIMENTO_VALIDO)])

    assert resultado.exit_code == 0, resultado.output
    assert resultado.exception is None
    salida = resultado.output
    assert PLAN_M_E_R in salida
    assert "motores" in salida
    assert "escenarios" in salida
    assert "repeticiones" in salida
    assert "2 × 3 × 5" in salida
    assert "30" in salida
    lineas_motor_escenario = [linea for linea in salida.splitlines() if linea.startswith("motor=")]
    assert len(lineas_motor_escenario) == 2 * 3
    assert "motor=PostgreSQL; escenario=ingesta-eventos; repeticiones=5" in lineas_motor_escenario
    assert "motor=PostgreSQL; escenario=consulta-json; repeticiones=5" in lineas_motor_escenario
    assert "motor=PostgreSQL; escenario=mixto-eventos; repeticiones=5" in lineas_motor_escenario
    assert "motor=MongoDB; escenario=ingesta-eventos; repeticiones=5" in lineas_motor_escenario
    assert "motor=MongoDB; escenario=consulta-json; repeticiones=5" in lineas_motor_escenario
    assert "motor=MongoDB; escenario=mixto-eventos; repeticiones=5" in lineas_motor_escenario
    assert "33" not in salida
    assert "24" not in salida
    assert "descartada" not in salida.lower()
    assert "DESCARTADA" not in salida
    assert "FALLIDA" not in salida
    assert "Prueba" not in salida
    _sin_traceback(salida)


def test_dueldb_validate_experimento_invalido_rechaza_campo_motivo_sin_traceback() -> None:
    """Inválido no-cero; `campo + motivo`; `loc` + `msg`; no plan; no registra; no traceback."""
    assert EXPERIMENTO_INVALIDO.exists()
    resultado = _invocar(["validate", str(EXPERIMENTO_INVALIDO)])

    assert resultado.exit_code != 0
    salida = resultado.output
    assert salida.strip()
    _campo_motivo(salida, "repeticiones")
    assert "repeticiones: no puede ser menor que mínimos.repeticiones" in salida
    assert "= 24" not in salida
    assert "24" not in salida
    assert "registrado" not in salida.lower()
    _sin_traceback(salida)


def test_dueldb_validate_yaml_malformado_distingue_error_yaml_sin_traceback(tmp_path: Path) -> None:
    """YAML malformado vs schema inválido; `campo + motivo`; no traceback; no registra."""
    archivo = _archivo(tmp_path, "id: [\n", "malformado.yaml")

    resultado = _invocar(["validate", str(archivo)])

    assert resultado.exit_code != 0
    assert resultado.output.strip()
    assert ": " in resultado.output
    assert "Input should be" not in resultado.output
    _sin_traceback(resultado.output)


def test_dueldb_validate_yaml_malformado_vs_schema_invalido(tmp_path: Path) -> None:
    """YAML `safe_load`; schema `pydantic`; malformed y inválido rechazan con motivo."""
    malformado = _archivo(tmp_path, "id: [\n", "malformado.yaml")
    invalido = _archivo(tmp_path, _variante_repeticiones(_contenido_valido(), 4), "invalido.yaml")

    resultado_malformado = _invocar(["validate", str(malformado)])
    resultado_invalido = _invocar(["validate", str(invalido)])

    assert resultado_malformado.exit_code != 0
    assert resultado_invalido.exit_code != 0
    assert resultado_malformado.output != resultado_invalido.output
    assert "repeticiones: no puede ser menor que mínimos.repeticiones" in resultado_invalido.output
    _sin_traceback(resultado_malformado.output)
    _sin_traceback(resultado_invalido.output)


def test_dueldb_validate_rechaza_yaml_tags_sin_traceback_ni_eval(tmp_path: Path) -> None:
    """No YAML tags; no `eval`; `yaml.safe_load`; no efectos ocultos; no registra."""
    contenido = _contenido_valido().replace(
        "nombre: Comparación PostgreSQL JSONB vs MongoDB",
        "nombre: !no-permitido Comparación PostgreSQL JSONB vs MongoDB",
        1,
    )
    archivo = _archivo(tmp_path, contenido, "tag.yaml")

    resultado = _invocar(["validate", str(archivo)])

    assert resultado.exit_code != 0
    assert ": " in resultado.output
    _sin_traceback(resultado.output)


def test_dueldb_validate_rechaza_id_campo_motivo_sin_traceback(tmp_path: Path) -> None:
    """YAML de `Experimento` nunca lleva `id`; `id` lo asigna el repositorio; `campo + motivo`."""
    contenido = "id: 1\n" + _contenido_valido()
    archivo = _archivo(tmp_path, contenido, "con-id.yaml")

    resultado = _invocar(["validate", str(archivo)])

    assert resultado.exit_code != 0
    assert "id: no se permite; lo asigna el repositorio" in resultado.output
    _sin_traceback(resultado.output)


def test_dueldb_validate_campo_obligatorio_ausente_loc_msg(tmp_path: Path) -> None:
    """`campo obligatorio ausente`; `loc` + `msg`; `msg`; `loc`; `campo + motivo`."""
    contenido = _contenido_valido().replace("nombre: Comparación PostgreSQL JSONB vs MongoDB\n", "", 1)
    archivo = _archivo(tmp_path, contenido)

    resultado = _invocar(["validate", str(archivo)])

    assert resultado.exit_code != 0
    assert "nombre: Field required" in resultado.output
    _sin_traceback(resultado.output)


def test_dueldb_validate_loc_dot_renderiza_rutas_nested_y_msg_no_se_oculta(tmp_path: Path) -> None:
    """`loc` renderiza `escenarios.0.tipo`; `msg`; `loc` + `msg`; nested preserved."""
    contenido = _contenido_valido().replace("tipo: INGESTA", "tipo: MEZCLA", 1)
    archivo = _archivo(tmp_path, contenido)

    resultado = _invocar(["validate", str(archivo)])

    assert resultado.exit_code != 0
    assert (
        "escenarios.0.tipo: Input should be 'INGESTA', 'CONSULTA' or 'MIXTO'"
        in resultado.output
    )
    _sin_traceback(resultado.output)


def test_dueldb_validate_agrega_todos_los_errores_con_loc_y_msg(tmp_path: Path) -> None:
    """Todos los errores; `ValidationError.errors()`; `loc` + `msg`; no se filtra `msg`."""
    contenido = _contenido_valido()
    contenido = contenido.replace("nombre: Comparación PostgreSQL JSONB vs MongoDB\n", "", 1)
    contenido = _variante_repeticiones(contenido, 4)
    contenido = contenido.replace("tipo: INGESTA", "tipo: MEZCLA", 1)
    contenido = contenido.replace("umbralError: 0.01", "umbralError: 1.1", 1)
    archivo = _archivo(tmp_path, contenido)

    resultado = _invocar(["validate", str(archivo)])

    assert resultado.exit_code != 0
    salida = resultado.output
    for campo in ("nombre", "repeticiones", "umbralError", "escenarios.0.tipo"):
        _campo_motivo(salida, campo)
    assert "nombre: Field required" in salida
    assert "repeticiones: no puede ser menor que mínimos.repeticiones" in salida
    assert "umbralError: Input should be less than or equal to 1" in salida
    assert "escenarios.0.tipo: Input should be 'INGESTA', 'CONSULTA' or 'MIXTO'" in salida
    _sin_traceback(salida)


@pytest.mark.parametrize("campo", ["motores", "escenarios", "repeticiones", "mínimos"])
def test_dueldb_validate_campos_minimos_motores_escenarios_repeticiones(campo: str, tmp_path: Path) -> None:
    """`motores`, `escenarios`, `repeticiones`, `mínimos`; `mínimos`; `repeticiones < min`; `motores < min`; `escenarios < min`."""
    contenido = _contenido_valido()

    if campo == "motores":
        contenido = contenido.replace('  - nombre: MongoDB\n    version: "8.0.4"\n', "", 1)
    elif campo == "escenarios":
        inicio = contenido.index("escenarios:\n")
        fin = contenido.index("semilla:", inicio)
        contenido = contenido[:inicio] + "escenarios: []\n" + contenido[fin:]
    elif campo == "repeticiones":
        contenido = _variante_repeticiones(contenido, 4)
    elif campo == "mínimos":
        inicio = contenido.index("mínimos:\n")
        fin = contenido.index("umbrales:", inicio)
        contenido = contenido[:inicio] + "mínimos:\n  repeticiones: 4\n" + contenido[fin:]

    archivo = _archivo(tmp_path, contenido, f"{campo}.yaml")
    resultado = _invocar(["validate", str(archivo)])

    assert resultado.exit_code != 0
    salida = resultado.output
    if campo == "motores":
        assert "motores: no puede ser menor que mínimos.motores" in salida
    elif campo == "escenarios":
        assert "escenarios: no puede ser menor que mínimos.escenarios" in salida
    elif campo == "repeticiones":
        assert "repeticiones: no puede ser menor que mínimos.repeticiones" in salida
    elif campo == "mínimos":
        assert "mínimos.repeticiones: mínimo permitido repeticiones" in salida
    _sin_traceback(salida)


def test_dueldb_validate_corregir_y_reintentar_sin_alterar_invalido_original(tmp_path: Path) -> None:
    """Rechazo + permitir corregir; reintentar; no registra inválido; original intacto si inválido."""
    archivo = _archivo(tmp_path, _variante_repeticiones(_contenido_valido(), 4), "corregible.yaml")
    original_invalido = archivo.read_text(encoding="utf-8")

    rechazado = _invocar(["validate", str(archivo)])

    assert rechazado.exit_code != 0
    _campo_motivo(rechazado.output, "repeticiones")
    assert archivo.read_text(encoding="utf-8") == original_invalido

    corregido = archivo.read_text(encoding="utf-8").replace("repeticiones: 4", "repeticiones: 5", 1)
    archivo.write_text(corregido, encoding="utf-8")
    reintentado = _invocar(["validate", str(archivo)])

    assert reintentado.exit_code == 0, reintentado.output
    assert PLAN_M_E_R in reintentado.output
    assert "2 × 3 × 5" in reintentado.output
    assert "30" in reintentado.output
    _sin_traceback(rechazado.output)
    _sin_traceback(reintentado.output)


def test_dueldb_validate_invalido_no_llama_repo_experimento_prueba(monkeypatch: pytest.MonkeyPatch) -> None:
    """No registrar si inválido; `Experimento` no registrado; `Prueba` no registrada; no mutación."""
    llamadas: list[str] = []

    def _crear_experimento(*args: Any, **kwargs: Any) -> Any:
        llamadas.append("Experimento")
        raise AssertionError("no debe registrar Experimento inválido")

    def _crear_prueba(*args: Any, **kwargs: Any) -> Any:
        llamadas.append("Prueba")
        raise AssertionError("no debe registrar Prueba")

    monkeypatch.setattr(ExperimentoRepo, "create", _crear_experimento)
    monkeypatch.setattr(PruebaRepo, "create", _crear_prueba)

    resultado = _invocar(["validate", str(EXPERIMENTO_INVALIDO)])

    assert resultado.exit_code != 0
    assert llamadas == []
    _campo_motivo(resultado.output, "repeticiones")
    _sin_traceback(resultado.output)


def test_dueldb_validate_no_crea_prueba_ni_descartadas(monkeypatch: pytest.MonkeyPatch) -> None:
    """No ejecutar; no incluir descartadas; `Prueba` no registrada; conteo M×E×R sin `maxDescartes`."""
    llamada = False

    def _crear_prueba(*args: Any, **kwargs: Any) -> Any:
        nonlocal llamada
        llamada = True
        raise AssertionError("no debe crear Prueba")

    monkeypatch.setattr(PruebaRepo, "create", _crear_prueba)

    resultado = _invocar(["validate", str(EXPERIMENTO_VALIDO)])

    assert resultado.exit_code == 0, resultado.output
    assert llamada is False
    salida = resultado.output
    assert "30" in salida
    assert "33" not in salida
    assert "descartada" not in salida.lower()
    assert "DESCARTADA" not in salida
    _sin_traceback(salida)


def test_ejemplos_valido_invalido_sin_secretos() -> None:
    """Ejemplo válido + inválido sin secretos; `experiments/`; no `mezcla`; no `tamanioLote`; no credenciales."""
    valido = _contenido_valido()
    invalido = EXPERIMENTO_INVALIDO.read_text(encoding="utf-8")

    assert EXPERIMENTO_VALIDO.parent == EXPERIMENTO_INVALIDO.parent
    for contenido in (valido, invalido):
        prohibido = {
            "password",
            "token",
            "apiKey",
            "secret",
            "mezcla",
            "tamanioLote",
        }
        assert prohibido.isdisjoint(set(contenido.replace("-", " ").split()))
        assert not any(clave in contenido for clave in ("password:", "token:", "apiKey:", "secret:", "credenciales:"))
    assert EXPERIMENTO_INVALIDO.name != EXPERIMENTO_VALIDO.name
