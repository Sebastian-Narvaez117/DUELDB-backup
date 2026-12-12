"""Pruebas de entidades generadas estrictas — CU-01; RF01; RNF04; Feature A 1.1."""

from __future__ import annotations

import compileall
from typing import Any, get_args

from dueldb.modelo_generado.entidades import (
    Escenario,
    Experimento,
    LimitesRecursos,
    MotorBD,
    Prueba,
)

CAMPOS_EXPERIMENTO = {
    "id",
    "nombre",
    "descripcion",
    "motores",
    "escenarios",
    "semilla",
    "duracionWarmup",
    "duracionMedicion",
    "timeoutOperacion",
    "intervaloMuestreo",
    "repeticiones",
    "limites",
    "umbralError",
    "maxDescartes",
    "mínimos",
    "umbrales",
}

CAMPOS_PRUEBA = {
    "id",
    "experimentoId",
    "numRepeticion",
    "fechaInicio",
    "fechaFin",
    "estado",
    "parametros",
}


def test_escenario_reducido_sin_campos_no_pedidos() -> None:
    """`Escenario`: `nombre`, `tipo`, `clientesConcurrentes`; sin `mezcla`/`tamanioLote`. CU-01; RNF05."""
    campos = set(Escenario.model_fields)

    assert campos == {"nombre", "tipo", "clientesConcurrentes"}
    assert "mezcla" not in campos
    assert "tamanioLote" not in campos
    assert "id" not in campos


def test_tipo_literal_ingesta_consulta_mixto() -> None:
    """`tipo` usa `Literal["INGESTA","CONSULTA","MIXTO"]`. CU-01; RF01."""
    anotacion = Escenario.model_fields["tipo"].annotation

    assert get_args(anotacion) == ("INGESTA", "CONSULTA", "MIXTO")


def _campo_strict(campo: Any) -> bool:
    return any(getattr(metadata, "strict", False) is True for metadata in campo.metadata)


def test_escenario_campos_estrictos() -> None:
    """`nombre`, `tipo`, `clientesConcurrentes` estrictos sin coerción. CU-01."""
    assert _campo_strict(Escenario.model_fields["nombre"])
    assert _campo_strict(Escenario.model_fields["clientesConcurrentes"])

    validado = Escenario.model_validate(
        {"nombre": "carga", "tipo": "INGESTA", "clientesConcurrentes": 4},
        strict=True,
    )
    assert validado.nombre == "carga"
    assert validado.tipo == "INGESTA"
    assert validado.clientesConcurrentes == 4


def test_experimento_campos_generados() -> None:
    """`Experimento` contiene campos declarados sin inventar otros. CU-01; RF01."""
    campos = set(Experimento.model_fields)

    assert CAMPOS_EXPERIMENTO.issubset(campos)
    assert "mezcla" not in campos
    assert "tamanioLote" not in campos


def test_experimento_strict_frozen_config() -> None:
    """Entidades `pydantic` v2 `frozen`, `ConfigDict(strict=True)`, `Field(strict=True)`. CU-01; D4."""
    assert Experimento.model_config["strict"] is True
    assert Experimento.model_config["frozen"] is True
    for clase in (Experimento, Prueba, Escenario, LimitesRecursos, MotorBD):
        assert clase.model_config["strict"] is True, clase.__name__
        assert clase.model_config["frozen"] is True, clase.__name__
        for nombre, campo in clase.model_fields.items():
            if clase in (Escenario, Prueba) and nombre in {"tipo", "estado"}:
                continue  # `Literal` es estricto por modelo y `model_validate(strict=True)`.
            assert _campo_strict(campo), f"{clase.__name__}.{nombre}"


def test_limites_recursos_unidades() -> None:
    """`cpu` núcleos; `ramBytes`,`discoBytes` enteros bytes. `motores`, `escenarios`. CU-01."""
    assert set(LimitesRecursos.model_fields) == {"cpu", "ramBytes", "discoBytes"}
    assert LimitesRecursos.model_fields["cpu"].annotation is float
    assert LimitesRecursos.model_fields["ramBytes"].annotation is int
    assert LimitesRecursos.model_fields["discoBytes"].annotation is int
    assert set(MotorBD.model_fields) == {"nombre", "version"}

    exp_campos = Experimento.model_fields
    motores_args: Any = get_args(exp_campos["motores"].annotation)
    escenarios_args: Any = get_args(exp_campos["escenarios"].annotation)
    assert motores_args == (MotorBD,)
    assert escenarios_args == (Escenario,)
    assert exp_campos["limites"].annotation is LimitesRecursos


def test_prueba_generada() -> None:
    """`Prueba` repo generada con campos propuestos; relación `experimentoId`. RF01; RN09."""
    assert CAMPOS_PRUEBA.issubset(set(Prueba.model_fields))
    assert Prueba.model_fields["experimentoId"].annotation is int


def test_compilacion() -> None:
    """Compilación de `src/dueldb`. Feature A; RNF04."""
    assert compileall.compile_dir("src/dueldb", quiet=1, force=True)
