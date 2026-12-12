# Código generado por `dueldb.modelo.generador`; no editar a mano.
# Regenerar: `python -m dueldb.modelo.generador`.
# Entidades: Experimento, Prueba, Escenario, LimitesRecursos, MotorBD.
# Feature A `esqueleto-cli-config`; CU-01; RF01; RNF04; RNF05.
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from pydantic_core import PydanticCustomError

TipoEscenario = Literal["INGESTA", "CONSULTA", "MIXTO"]
EstadoPrueba = Literal["VALIDA", "DESCARTADA", "FALLIDA"]


class _Base(BaseModel):
    """Base estricta inmutable; `ConfigDict(strict=True)`; no coerción."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")


def _error_campo(loc: tuple[int | str, ...], motivo: str, valor: Any = None) -> dict[str, Any]:
    """Error `campo + motivo`; `ValidationError.errors()`; `loc` + `msg`."""
    return {
        "type": PydanticCustomError("experimento_invalido", motivo),
        "loc": loc,
        "input": valor,
    }


def _es_entero(valor: Any) -> bool:
    return type(valor) is int


def _detalles_validacion(exc: ValidationError) -> list[dict[str, Any]]:
    """Conserva `loc` + `msg`; no oculta errores; no `stack`; no secretos."""
    errores: list[dict[str, Any]] = []
    for error in exc.errors(include_url=False):
        loc = tuple(error.get("loc", ()))
        # `int|float` emite subrutas `int`/`float`; `campo + motivo` usa `campo`.
        if len(loc) > 1 and loc[-1] in {"int", "float"}:
            loc = loc[:-1]
        detalle: dict[str, Any] = {
            "type": error["type"],
            "loc": loc,
            "input": error.get("input"),
        }
        if error.get("ctx") is not None:
            detalle["ctx"] = error["ctx"]
        errores.append(detalle)
    return errores


def _errores_semanticos_datos(cls: type[Any], datos: Any) -> list[dict[str, Any]]:
    """Cross-field checks propios sobre valores ya tipados; no pre-coerción."""
    errores: list[dict[str, Any]] = []
    if not isinstance(datos, dict):
        return errores

    mínimos = datos.get("mínimos")
    if not isinstance(mínimos, dict):
        return errores

    mínimo_permitido_repeticiones = cls.model_fields["repeticiones"].default
    if _es_entero(mínimo_permitido_repeticiones):
        clave = "repeticiones"
        if clave in mínimos:
            valor_minimo = mínimos[clave]
            if not _es_entero(valor_minimo):
                errores.append(
                    _error_campo(
                        ("mínimos", clave),
                        "debe ser un entero",
                        valor_minimo,
                    )
                )
            else:
                if valor_minimo < mínimo_permitido_repeticiones:
                    errores.append(
                        _error_campo(
                            ("mínimos", clave),
                            "mínimo permitido repeticiones",
                            valor_minimo,
                        )
                    )
                repeticiones = datos.get("repeticiones", mínimo_permitido_repeticiones)
                if _es_entero(repeticiones) and repeticiones < valor_minimo:
                    errores.append(
                        _error_campo(
                            ("repeticiones",),
                            "no puede ser menor que mínimos.repeticiones",
                            repeticiones,
                        )
                    )

    for clave, campo_lista in (("motores", "motores"), ("escenarios", "escenarios")):
        if clave not in mínimos:
            continue
        valor_minimo = mínimos[clave]
        if not _es_entero(valor_minimo):
            errores.append(_error_campo(("mínimos", clave), "debe ser un entero", valor_minimo))
            continue
        valores = datos.get(campo_lista)
        if isinstance(valores, list) and len(valores) < valor_minimo:
            errores.append(
                _error_campo(
                    (campo_lista,),
                    "no puede ser menor que mínimos." + clave,
                    valores,
                )
            )

    return errores


class LimitesRecursos(_Base):
    """Límites idénticos por motor; `cpu`; `ramBytes`,`discoBytes`; RN01; RNF02."""

    cpu: float = Field(strict=True, gt=0)
    ramBytes: int = Field(strict=True, gt=0)
    discoBytes: int = Field(strict=True, gt=0)


class MotorBD(_Base):
    """Motor evaluado; `nombre`,`version`."""

    nombre: str = Field(strict=True)
    version: str = Field(strict=True)


class Escenario(_Base):
    """`Escenario` reducido: `nombre`, `tipo`, `clientesConcurrentes`. CU-01; D3."""

    nombre: str = Field(strict=True)
    tipo: TipoEscenario = Field()  # `Literal` estricto por `ConfigDict(strict=True)`.
    clientesConcurrentes: int = Field(strict=True)


class Experimento(_Base):
    """`Experimento` declarativo; CU-01; RF01; RNF04; `mínimos`,`umbrales`."""

    id: int = Field(strict=True)
    nombre: str = Field(strict=True)
    descripcion: str = Field(strict=True)
    motores: list[MotorBD] = Field(strict=True)
    escenarios: list[Escenario] = Field(strict=True)
    semilla: int = Field(strict=True)
    duracionWarmup: float = Field(strict=True)
    duracionMedicion: float = Field(strict=True)
    timeoutOperacion: float = Field(strict=True)
    intervaloMuestreo: float = Field(strict=True)
    repeticiones: int = Field(strict=True, default=5)
    limites: LimitesRecursos = Field(strict=True)
    umbralError: float = Field(strict=True, ge=0, le=1)
    maxDescartes: int = Field(strict=True)
    mínimos: dict[str, int | float] = Field(strict=True)
    umbrales: dict[str, int | float] = Field(strict=True)

    @model_validator(mode="wrap")
    @classmethod
    def validar_experimento(cls, datos: Any, handler: Any) -> Any:
        """Validación estricta `model_validate(..., strict=True)`; `campo + motivo`; todos los errores."""
        errores_base: list[dict[str, Any]] = []
        try:
            instancia = handler(datos)
        except ValidationError as exc:
            errores_base = _detalles_validacion(exc)
            instancia = None

        errores = errores_base + _errores_semanticos_datos(cls, datos)
        if errores:
            raise ValidationError.from_exception_data(cls.__name__, errores)  # type: ignore[arg-type]
        return instancia


class Prueba(_Base):
    """`Prueba` persistida; RN09; `experimentoId`; `numRepeticion`."""

    id: int = Field(strict=True)
    experimentoId: int = Field(strict=True)
    numRepeticion: int = Field(strict=True)
    fechaInicio: datetime = Field(strict=True)
    fechaFin: datetime = Field(strict=True)
    estado: EstadoPrueba = Field()  # `Literal` estricto por `ConfigDict(strict=True)`.
    parametros: dict[str, Any] = Field(strict=True)


__all__ = [
    "Escenario",
    "Experimento",
    "LimitesRecursos",
    "MotorBD",
    "Prueba",
    "TipoEscenario",
    "EstadoPrueba",
]
