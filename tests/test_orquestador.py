"""Pruebas `Orquestador` RN05/RN06 — RF09; RF10; CU-02; CU-07; CU-08; RNF06; Feature B 1.2."""

from __future__ import annotations

import sqlite3

import pytest

from dueldb.almacen.repositorio import ExperimentoRepo, PruebaRepo, crear_esquema
from dueldb.modelo_generado.entidades import Experimento, Prueba
from dueldb.motores import MotorSimulado
from dueldb.orquestador import DescartesAgotados, Orquestador


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    crear_esquema(conn)
    return conn


def _datos(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "id": 0,
        "nombre": "Comparación JSONB vs MongoDB",
        "descripcion": "Experimento reproducible sin secretos.",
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
    base.update(overrides)
    if "mínimos" not in overrides:
        base["mínimos"] = {
            "repeticiones": 5,
            "motores": len(base["motores"]),  # type: ignore[arg-type]
            "escenarios": len(base["escenarios"]),  # type: ignore[arg-type]
        }
    return base


def _experimento(conn: sqlite3.Connection, **overrides: object) -> Experimento:
    creado = ExperimentoRepo(conn).create(
        Experimento.model_validate(_datos(**overrides), strict=True)
    )
    conn.commit()
    return creado


def _pruebas(conn: sqlite3.Connection, experimento_id: int) -> list[Prueba]:
    return PruebaRepo(conn).list_by_experimento(experimento_id)


def _ejecutar(conn: sqlite3.Connection, experimento: Experimento, tasas: list[float]):
    return Orquestador(conn, MotorSimulado(tasas)).ejecutar(experimento)


UN_MOTOR = [{"nombre": "PostgreSQL", "version": "17.4"}]


def test_solo_cuentan_las_validas_y_completa_el_plan_con_descartes_previos() -> None:
    """Descartes previos no cuentan: cada combinación termina con `repeticiones` VALIDA. RN05; RN06; CU-07."""
    conn = _conn()
    experimento = _experimento(conn)

    resumen = _ejecutar(conn, experimento, [0.5, 0.001])

    assert (resumen.validas, resumen.descartadas) == (10, 10)
    pruebas = _pruebas(conn, experimento.id)
    assert len(pruebas) == 20
    assert sum(p.estado == "VALIDA" for p in pruebas) == 10
    for motor in ("PostgreSQL", "MongoDB"):
        for repeticion in range(1, 6):
            del_objetivo = [
                p
                for p in pruebas
                if p.parametros["motor"] == motor and p.numRepeticion == repeticion
            ]
            assert sum(p.estado == "VALIDA" for p in del_objetivo) == 1
            assert sum(p.estado == "DESCARTADA" for p in del_objetivo) == 1


def test_orden_del_plan_y_ciclo_compartido_sin_reinicio_por_motor() -> None:
    """2×1×5 con 0.1, 0.2, 0.5: primer motor reps 1-5, luego el segundo, ciclo envuelve. RN05; CU-02."""
    conn = _conn()
    experimento = _experimento(conn, umbralError=0.6)

    resumen = _ejecutar(conn, experimento, [0.1, 0.2, 0.5])

    assert (resumen.validas, resumen.descartadas) == (10, 0)
    pruebas = _pruebas(conn, experimento.id)
    assert [p.parametros["tasaError"] for p in pruebas] == [
        0.1, 0.2, 0.5, 0.1, 0.2, 0.5, 0.1, 0.2, 0.5, 0.1,
    ]
    assert [p.parametros["motor"] for p in pruebas] == ["PostgreSQL"] * 5 + ["MongoDB"] * 5
    assert [p.numRepeticion for p in pruebas] == [1, 2, 3, 4, 5, 1, 2, 3, 4, 5]


def test_igualdad_con_umbral_descarta() -> None:
    """`tasaError == umbralError` es DESCARTADA, no VALIDA (comparación estricta). RN06; CU-08."""
    conn = _conn()
    experimento = _experimento(conn, motores=UN_MOTOR, umbralError=0.5)

    resumen = _ejecutar(conn, experimento, [0.5, 0.1])

    assert (resumen.validas, resumen.descartadas) == (5, 5)
    pruebas = _pruebas(conn, experimento.id)
    assert pruebas[0].estado == "DESCARTADA"
    assert pruebas[0].parametros["tasaError"] == 0.5
    assert pruebas[0].numRepeticion == 1
    assert pruebas[1].estado == "VALIDA"
    assert pruebas[1].parametros["tasaError"] == 0.1
    assert pruebas[1].numRepeticion == 1


def test_un_descarte_por_objetivo_con_maxdescartes_2_no_detiene() -> None:
    """La cuenta se reinicia por objetivo: 1 descarte por repetición con maxDescartes=2 completa. RN06; CU-08."""
    conn = _conn()
    experimento = _experimento(conn, motores=UN_MOTOR, maxDescartes=2)

    resumen = _ejecutar(conn, experimento, [0.5, 0.001])

    assert (resumen.validas, resumen.descartadas) == (5, 5)
    assert len(_pruebas(conn, experimento.id)) == 10


def test_cada_prueba_lleva_estado_numrepeticion_parametros_y_fechas() -> None:
    """Cada intento: `estado`, `numRepeticion` objetivo, `parametros` completos, `fechaFin >= fechaInicio`. RN06; RNF06."""
    conn = _conn()
    experimento = _experimento(conn, motores=UN_MOTOR)

    _ejecutar(conn, experimento, [0.5, 0.001])

    pruebas = _pruebas(conn, experimento.id)
    assert [p.numRepeticion for p in pruebas] == [1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    for prueba in pruebas:
        assert prueba.experimentoId == experimento.id
        assert prueba.estado in ("VALIDA", "DESCARTADA")
        assert set(prueba.parametros) == {"motor", "escenario", "tasaError", "motivo"}
        assert prueba.parametros["motor"] == "PostgreSQL"
        assert prueba.parametros["escenario"] == "ingesta-eventos"
        assert prueba.fechaFin >= prueba.fechaInicio

    descartada = pruebas[0]
    assert descartada.estado == "DESCARTADA"
    assert descartada.parametros == {
        "motor": "PostgreSQL",
        "escenario": "ingesta-eventos",
        "tasaError": 0.5,
        "motivo": "tasaError 0.5 no es menor que umbralError 0.01",
    }
    valida = pruebas[1]
    assert valida.estado == "VALIDA"
    assert valida.parametros["motivo"] == ""


def test_maxdescartes_3_siempre_invalido_guarda_exactamente_3_y_no_sigue() -> None:
    """Con maxDescartes=3 y tasas siempre inválidas: exactamente 3 DESCARTADA y ningún intento más. RN06; CU-08."""
    conn = _conn()
    experimento = _experimento(conn, maxDescartes=3)

    with pytest.raises(DescartesAgotados) as excinfo:
        _ejecutar(conn, experimento, [0.5])

    assert excinfo.value.motor == "PostgreSQL"
    assert excinfo.value.escenario == "ingesta-eventos"
    assert excinfo.value.repeticion == 1
    assert excinfo.value.descartes == 3

    pruebas = _pruebas(conn, experimento.id)
    assert len(pruebas) == 3
    assert all(p.estado == "DESCARTADA" for p in pruebas)
    assert all(p.numRepeticion == 1 for p in pruebas)


def test_tras_la_parada_lo_ya_guardado_permanece() -> None:
    """La parada conserva lo guardado: la VALIDA previa y los 3 DESCARTADA quedan en DB. RN06; RNF06."""
    conn = _conn()
    experimento = _experimento(conn, motores=UN_MOTOR, maxDescartes=3)

    with pytest.raises(DescartesAgotados) as excinfo:
        _ejecutar(conn, experimento, [0.001, 0.5, 0.5, 0.5])

    assert excinfo.value.repeticion == 2
    assert excinfo.value.descartes == 3

    pruebas = _pruebas(conn, experimento.id)
    assert [(p.estado, p.numRepeticion) for p in pruebas] == [
        ("VALIDA", 1),
        ("DESCARTADA", 2),
        ("DESCARTADA", 2),
        ("DESCARTADA", 2),
    ]
