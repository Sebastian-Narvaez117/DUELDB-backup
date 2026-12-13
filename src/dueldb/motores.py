"""Interfaz común de motores y motor simulado cíclico — RN05; RNF05; CU-02; Feature B 1.1."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from dueldb.modelo_generado.entidades import Escenario, MotorBD


class InterfazMotor(Protocol):
    """Motor evaluable tras la interfaz común; RNF05."""

    def ejecutar_intento(self, motor: MotorBD, escenario: Escenario) -> float:
        """Ejecuta un intento y devuelve su `tasaError`."""
        ...


class MotorSimulado:
    """Motor simulado cíclico de índice compartido; una tasa por intento. RN05; CU-02."""

    def __init__(self, tasas: Sequence[float]) -> None:
        self._tasas: tuple[float, ...] = tuple(tasas)
        self._indice: int = 0

    def ejecutar_intento(self, motor: MotorBD, escenario: Escenario) -> float:
        """Devuelve la siguiente tasa del ciclo, que envuelve sin reiniciarse."""
        tasa = self._tasas[self._indice % len(self._tasas)]
        self._indice += 1
        return tasa


__all__ = ["InterfazMotor", "MotorSimulado"]
