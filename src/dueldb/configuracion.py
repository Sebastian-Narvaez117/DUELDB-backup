"""Carga y renderiza `Experimento`; CU-01; RF01; RNF04; ADR-008; Feature A."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from dueldb.modelo_generado.entidades import Experimento

CAMPO_ARCHIVO = "experimento.yaml"
CAMPO_EXPERIMENTO = "experimento"
CAMPO_ID = "id"
MOTIVO_ID_NO_PERMITIDO = "no se permite; lo asigna el repositorio"
PLAN_M_E_R = "motores × escenarios × repeticiones"
SEPARADOR_CAMPO_MOTIVO = ": "


class ValidacionCreacionExperimento(ValueError):
    """Errores `campo + motivo`; no persiste; `validate` + `create`."""

    def __init__(self, errores: list[str]) -> None:
        self.errores = errores
        super().__init__("\n".join(errores))


def cargar_experimento_desde_yaml(archivo: Path) -> Experimento:
    """Carga + valida `Experimento` sin `id`; `id` interno; `yaml.safe_load`; strict; `validate` + `create`."""
    contenido = archivo.read_text(encoding="utf-8")
    datos = yaml.safe_load(contenido)
    errores: list[str] = []
    datos_validar = datos

    if isinstance(datos, dict):
        if CAMPO_ID in datos:
            errores.append(
                f"{CAMPO_ID}{SEPARADOR_CAMPO_MOTIVO}{MOTIVO_ID_NO_PERMITIDO}"
            )
        datos_validar = dict(datos)
        datos_validar.pop(CAMPO_ID, None)
        datos_validar[CAMPO_ID] = 0  # `id` interno; repo lo reemplaza; no se persiste del YAML.

    experimento: Experimento | None = None
    try:
        experimento = Experimento.model_validate(datos_validar, strict=True)
    except ValidationError as exc:
        errores.extend(renderizar_errores_validacion(exc))

    if errores:
        raise ValidacionCreacionExperimento(errores) from None
    if experimento is None:  # pragma: no cover - `ValidationError` cubre este caso
        raise ValidacionCreacionExperimento([f"{CAMPO_EXPERIMENTO}{SEPARADOR_CAMPO_MOTIVO}error"])
    return experimento


def renderizar_loc(loc: Any) -> str:
    """Renderiza `loc` como `a.b.0`; `campo: motivo`; no oculta `msg`."""
    if loc is None:
        return CAMPO_EXPERIMENTO
    if isinstance(loc, str):
        return loc or CAMPO_EXPERIMENTO
    if isinstance(loc, (list, tuple)):
        partes = [str(parte) for parte in loc if parte is not None]
        return ".".join(partes) if partes else CAMPO_EXPERIMENTO
    return str(loc)


def renderizar_errores_validacion(exc: ValidationError) -> list[str]:
    """Convierte `ValidationError.errors()` en líneas `campo: motivo`; agrega todos los errores."""
    errores = exc.errors(include_url=False)
    if not errores:
        return [f"{CAMPO_EXPERIMENTO}{SEPARADOR_CAMPO_MOTIVO}error de validación sin detalle"]

    lineas: list[str] = []
    for error in errores:
        campo = renderizar_loc(error.get("loc", ()))
        motivo = str(error.get("msg") or error.get("message") or "motivo no especificado")
        lineas.append(f"{campo}{SEPARADOR_CAMPO_MOTIVO}{motivo}")
    return lineas


def renderizar_error_yaml(exc: yaml.YAMLError) -> str:
    """Renderiza YAML malformado `campo: motivo`; no incluye snippets ni secretos."""
    problema = getattr(exc, "problem", None) or getattr(exc, "context", None)
    if problema:
        motivo = " ".join(str(problema).splitlines()).strip()
    else:
        motivo = exc.__class__.__name__
    return f"{CAMPO_ARCHIVO}{SEPARADOR_CAMPO_MOTIVO}YAML malformado: {motivo}"


def renderizar_error_archivo(exc: OSError) -> str:
    """Renderiza error de lectura `campo: motivo`; no traceback."""
    motivo = exc.strerror or exc.__class__.__name__
    return f"{CAMPO_ARCHIVO}{SEPARADOR_CAMPO_MOTIVO}no se puede leer: {motivo}"


def renderizar_error_codificacion(_exc: UnicodeDecodeError) -> str:
    """Renderiza `campo: motivo` para codificación no UTF-8; no secretos."""
    return f"{CAMPO_ARCHIVO}{SEPARADOR_CAMPO_MOTIVO}codificación UTF-8 inválida"


def renderizar_plan(experimento: Experimento) -> str:
    """Plan `motores × escenarios × repeticiones`; conteo M×E×R; no ejecuta; no descartadas."""
    numero_motores = len(experimento.motores)
    numero_escenarios = len(experimento.escenarios)
    repeticiones = experimento.repeticiones
    total = numero_motores * numero_escenarios * repeticiones

    lineas = [
        f"{PLAN_M_E_R} (M×E×R): "
        f"{numero_motores} × {numero_escenarios} × {repeticiones} = {total}"
    ]
    for motor in experimento.motores:
        for escenario in experimento.escenarios:
            lineas.append(
                f"motor={motor.nombre}; escenario={escenario.nombre}; repeticiones={repeticiones}"
            )
    return "\n".join(lineas)


__all__ = [
    "CAMPO_ARCHIVO",
    "CAMPO_ID",
    "MOTIVO_ID_NO_PERMITIDO",
    "PLAN_M_E_R",
    "ValidacionCreacionExperimento",
    "cargar_experimento_desde_yaml",
    "renderizar_errores_validacion",
    "renderizar_error_archivo",
    "renderizar_error_codificacion",
    "renderizar_error_yaml",
    "renderizar_loc",
    "renderizar_plan",
]
