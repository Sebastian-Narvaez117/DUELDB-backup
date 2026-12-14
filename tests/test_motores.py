"""Pruebas `MotorSimulado` cíclico e `InterfazMotor` — RN05; RNF05; CU-02; Feature B 1.1."""

from __future__ import annotations

from dueldb.modelo_generado.entidades import Escenario, MotorBD
from dueldb.motores import MotorSimulado

MOTOR_1 = MotorBD(nombre="PostgreSQL", version="17.4")
MOTOR_2 = MotorBD(nombre="MongoDB", version="8.0.4")
ESCENARIO_1 = Escenario(nombre="ingesta-eventos", tipo="INGESTA", clientesConcurrentes=4)
ESCENARIO_2 = Escenario(nombre="consulta-json", tipo="CONSULTA", clientesConcurrentes=4)


def test_ciclo_de_tasas_envuelve_sin_detener() -> None:
    """Siete llamadas con 0.1, 0.2, 0.5 envuelven: 0.1, 0.2, 0.5, 0.1, 0.2, 0.5, 0.1. RN05; RNF05; CU-02."""
    motor = MotorSimulado([0.1, 0.2, 0.5])

    resultados = [motor.ejecutar_intento(MOTOR_1, ESCENARIO_1) for _ in range(7)]

    assert resultados == [0.1, 0.2, 0.5, 0.1, 0.2, 0.5, 0.1]


def test_lista_de_un_valor_repite_siempre_ese_valor() -> None:
    """Una sola tasa se devuelve en cada intento. RN05; RNF05; CU-02."""
    motor = MotorSimulado([0.5])

    resultados = [motor.ejecutar_intento(MOTOR_1, ESCENARIO_1) for _ in range(4)]

    assert resultados == [0.5, 0.5, 0.5, 0.5]


def test_el_ciclo_no_se_reinicia_al_cambiar_motor_o_escenario() -> None:
    """Índice compartido: cambiar motor/escenario no reinicia la secuencia. RN05; CU-02."""
    motor = MotorSimulado([0.1, 0.2, 0.5])

    resultados = [
        motor.ejecutar_intento(MOTOR_1, ESCENARIO_1),
        motor.ejecutar_intento(MOTOR_1, ESCENARIO_1),
        motor.ejecutar_intento(MOTOR_2, ESCENARIO_1),
        motor.ejecutar_intento(MOTOR_2, ESCENARIO_2),
        motor.ejecutar_intento(MOTOR_1, ESCENARIO_2),
    ]

    assert resultados == [0.1, 0.2, 0.5, 0.1, 0.2]
