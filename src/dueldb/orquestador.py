"""Orquestador del plan con compuerta RN06 — RN05; RN06; RF09; RF10; CU-02; CU-07; CU-08; RNF06; Feature B 1.2."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime

from dueldb.almacen.repositorio import PruebaRepo
from dueldb.modelo_generado.entidades import Experimento, Prueba
from dueldb.motores import InterfazMotor


@dataclass(frozen=True)
class Resumen:
    """Conteos de la ejecución completa; solo las `VALIDA` completan repeticiones. RN05."""

    validas: int
    descartadas: int


class DescartesAgotados(Exception):
    """Parada al alcanzar `maxDescartes` en el objetivo en curso. RN06; CU-08."""

    def __init__(self, motor: str, escenario: str, repeticion: int, descartes: int) -> None:
        self.motor = motor
        self.escenario = escenario
        self.repeticion = repeticion
        self.descartes = descartes
        super().__init__(
            f"maxDescartes: motor={motor} escenario={escenario} "
            f"repeticion={repeticion} descartes={descartes}"
        )


class Orquestador:
    """Recorre `motores × escenarios × repeticiones` y guarda cada intento como `Prueba`. RN05; RN06."""

    def __init__(self, conn: sqlite3.Connection, motor: InterfazMotor) -> None:
        self._conn = conn
        self._motor = motor

    def ejecutar(self, experimento: Experimento) -> Resumen:
        """Ejecuta el plan; descarta y repite el objetivo hasta válida o `maxDescartes`. RN05; RN06; RNF06."""
        repo = PruebaRepo(self._conn)
        validas = 0
        descartadas = 0

        for motor_bd in experimento.motores:
            for escenario in experimento.escenarios:
                for repeticion in range(1, experimento.repeticiones + 1):
                    descartes_objetivo = 0
                    while True:
                        fecha_inicio = datetime.now(UTC)
                        tasa = self._motor.ejecutar_intento(motor_bd, escenario)
                        fecha_fin = datetime.now(UTC)

                        valida = tasa < experimento.umbralError
                        prueba = Prueba(
                            id=0,
                            experimentoId=experimento.id,
                            numRepeticion=repeticion,
                            fechaInicio=fecha_inicio,
                            fechaFin=fecha_fin,
                            estado="VALIDA" if valida else "DESCARTADA",
                            parametros={
                                "motor": motor_bd.nombre,
                                "escenario": escenario.nombre,
                                "tasaError": tasa,
                                "motivo": ""
                                if valida
                                else (
                                    f"tasaError {tasa} no es menor que "
                                    f"umbralError {experimento.umbralError}"
                                ),
                            },
                        )
                        repo.create(prueba)
                        self._conn.commit()

                        if valida:
                            validas += 1
                            break

                        descartadas += 1
                        descartes_objetivo += 1
                        if descartes_objetivo >= experimento.maxDescartes:
                            raise DescartesAgotados(
                                motor_bd.nombre,
                                escenario.nombre,
                                repeticion,
                                descartes_objetivo,
                            )

        return Resumen(validas=validas, descartadas=descartadas)


__all__ = ["DescartesAgotados", "Orquestador", "Resumen"]
