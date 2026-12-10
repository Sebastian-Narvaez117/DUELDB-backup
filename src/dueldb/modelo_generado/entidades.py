# Código generado por `dueldb.modelo.generador`; no editar a mano.
# Regenerar: `python -m dueldb.modelo.generador`.
# Entidades: Experimento, Prueba, Escenario, LimitesRecursos, MotorBD.
# Feature A `esqueleto-cli-config`; CU-01; RF01; RNF04; RNF05.
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

TipoEscenario = Literal["INGESTA", "CONSULTA", "MIXTO"]
EstadoPrueba = Literal["VALIDA", "DESCARTADA", "FALLIDA"]


class _Base(BaseModel):
    """Base estricta inmutable; `ConfigDict(strict=True)`; no coerción."""

    model_config = ConfigDict(strict=True, frozen=True)


class LimitesRecursos(_Base):
    """Límites idénticos por motor; `cpu`; `ramBytes`,`discoBytes`; RN01; RNF02."""

    cpu: float = Field(strict=True)
    ramBytes: int = Field(strict=True)
    discoBytes: int = Field(strict=True)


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
    umbralError: float = Field(strict=True)
    maxDescartes: int = Field(strict=True)
    mínimos: dict[str, int | float] = Field(strict=True)
    umbrales: dict[str, int | float] = Field(strict=True)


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
