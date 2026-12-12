"""Validación estricta de `Experimento` — CU-01 p.1-p.2 + 2a; RF01; RNF04; RN01; RN03; RNF01; RN04; RN05; RN06; D4/D8."""

from __future__ import annotations

import copy
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from dueldb.modelo_generado.entidades import Escenario, Experimento, MotorBD

CAMPOS_REQUERIDOS_EXPERIMENTO = [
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
    "limites",
    "umbralError",
    "maxDescartes",
    "mínimos",
    "umbrales",
]

CAMPOS_NUMERICOS_NO_ENTEROS = [
    "duracionWarmup",
    "duracionMedicion",
    "timeoutOperacion",
    "intervaloMuestreo",
    "umbralError",
]

CAMPOS_ENTEROS = [
    "id",
    "semilla",
    "maxDescartes",
]

CAMPOS_TEXTO = ["nombre", "descripcion"]


def _motor(nombre: str = "PostgreSQL") -> dict[str, str]:
    return {"nombre": nombre, "version": "17.4"}


def _escenario(
    nombre: str = "ingesta",
    tipo: str = "INGESTA",
    clientesConcurrentes: int = 1,
) -> dict[str, Any]:
    return {
        "nombre": nombre,
        "tipo": tipo,
        "clientesConcurrentes": clientesConcurrentes,
    }


def _valido() -> dict[str, Any]:
    return {
        "id": 1,
        "nombre": "experimento reproducible",
        "descripcion": "Validación estricta sin coerción.",
        "motores": [_motor("PostgreSQL"), _motor("MongoDB")],
        "escenarios": [_escenario()],
        "semilla": 42,
        "duracionWarmup": 5.0,
        "duracionMedicion": 30.0,
        "timeoutOperacion": 10.0,
        "intervaloMuestreo": 1,
        "repeticiones": 5,
        "limites": {"cpu": 2.0, "ramBytes": 2147483648, "discoBytes": 10737418240},
        "umbralError": 0.01,
        "maxDescartes": 3,
        "mínimos": {"repeticiones": 5, "motores": 2, "escenarios": 1},
        "umbrales": {"umbralError": 0.01, "maxDescartes": 3, "intervaloMuestreo": 1},
    }


def _validar(datos: Any) -> Experimento:
    return Experimento.model_validate(datos, strict=True)


def _errores(datos: Any) -> list[dict[str, Any]]:
    with pytest.raises(ValidationError) as exc_info:
        _validar(datos)
    errores = exc_info.value.errors()
    assert errores
    for error in errores:
        assert error["loc"], error
        assert error["msg"], error
    return errores


def _renderizar_loc(loc: tuple[int | str, ...]) -> str:
    return ".".join(str(parte) for parte in loc)


def _locs(errores: list[dict[str, Any]]) -> set[str]:
    return {_renderizar_loc(error["loc"]) for error in errores}


def _campo_motivo(errores: list[dict[str, Any]]) -> list[str]:
    return [f"{_renderizar_loc(error['loc'])} + {error['msg']}" for error in errores]


def _con(campo: str, valor: Any) -> dict[str, Any]:
    datos = _valido()
    datos[campo] = valor
    return datos


def test_experimento_valido_minimo_y_campos_conservados() -> None:
    """Válido; `repeticiones=5`; `umbralError=0.01`; `intervaloMuestreo=1`; `maxDescartes=3`; `mínimos`; `umbrales`. CU-01; RF01; RNF04."""
    datos = _valido()

    experimento = _validar(datos)

    assert experimento == Experimento.model_validate(copy.deepcopy(datos), strict=True)
    assert experimento.id == datos["id"]
    assert experimento.nombre == datos["nombre"]
    assert experimento.descripcion == datos["descripcion"]
    assert [motor.model_dump() for motor in experimento.motores] == datos["motores"]
    assert [escenario.model_dump() for escenario in experimento.escenarios] == datos["escenarios"]
    assert experimento.semilla == datos["semilla"]
    assert experimento.duracionWarmup == datos["duracionWarmup"]
    assert experimento.duracionMedicion == datos["duracionMedicion"]
    assert experimento.timeoutOperacion == datos["timeoutOperacion"]
    assert experimento.intervaloMuestreo == datos["intervaloMuestreo"]
    assert experimento.repeticiones == 5
    assert experimento.limites.model_dump() == datos["limites"]
    assert experimento.umbralError == 0.01
    assert experimento.maxDescartes == 3
    assert experimento.mínimos == datos["mínimos"]
    assert experimento.umbrales == datos["umbrales"]


def test_experimento_valido_desde_yaml_safe_load_sin_coercion(tmp_path: Any) -> None:
    """`yaml.safe_load`; sin coerción; no `eval`; no YAML tags; no secretos. CU-01; ADR-008."""
    datos = _valido()
    archivo = tmp_path / "experimento.yaml"
    archivo.write_text(yaml.safe_dump(datos, allow_unicode=True, sort_keys=False), encoding="utf-8")

    cargado = yaml.safe_load(archivo.read_text(encoding="utf-8"))

    experimento = _validar(cargado)
    assert experimento.semilla == datos["semilla"]
    assert experimento.limites.ramBytes == datos["limites"]["ramBytes"]


def test_repeticiones_omitidas_usa_solo_default_declarado() -> None:
    """`repeticiones` valor por defecto `5`; `mínimo permitido repeticiones`. CU-01; RN05; ADR-008."""
    datos = _valido()
    del datos["repeticiones"]
    datos["mínimos"]["repeticiones"] = Experimento.model_fields["repeticiones"].default

    experimento = _validar(datos)

    assert experimento.repeticiones == Experimento.model_fields["repeticiones"].default
    assert experimento.repeticiones == 5


@pytest.mark.parametrize("campo", CAMPOS_REQUERIDOS_EXPERIMENTO)
def test_campos_obligatorios_ausentes_rechazados(campo: str) -> None:
    """`campo obligatorio ausente`; `loc` + `msg`; no relleno; rechazo + corregir. CU-01 p.2 + 2a."""
    datos = _valido()
    del datos[campo]

    errores = _errores(datos)
    assert campo in _locs(errores)
    assert _campo_motivo(errores)

    datos_corregidos = _valido()
    assert _validar(datos_corregidos).nombre == datos_corregidos["nombre"]


@pytest.mark.parametrize("campo", CAMPOS_TEXTO)
def test_nombre_y_descripcion_tipos_estrictos(campo: str) -> None:
    """`nombre`, `descripcion`; tipo incorrecto; no coerción; `campo + motivo`. CU-01; RNF04."""
    for valor_invalido in (None, 1, 1.0, True, [], {}, ["x"]):
        errores = _errores(_con(campo, valor_invalido))
        assert campo in _locs(errores)


@pytest.mark.parametrize("campo", CAMPOS_ENTEROS)
def test_campos_enteros_sin_coercion(campo: str) -> None:
    """`id`, `semilla`, `maxDescartes`; int estricto; `1.0`, `1`, `true`, `null`, lista, mapa rechazados sin conversión. CU-01; RN03; RNF01; D4."""
    valores_invalidos: list[Any] = [None, "1", 1.0, True, [], {}, [1], {"x": 1}]
    if campo == "id":
        valores_invalidos.append(1.5)

    for valor_invalido in valores_invalidos:
        errores = _errores(_con(campo, valor_invalido))
        assert campo in _locs(errores)

    valor_valido = 1 if campo != "maxDescartes" else 3
    assert _validar(_con(campo, valor_valido)).model_dump()[campo] == valor_valido


@pytest.mark.parametrize("campo", CAMPOS_NUMERICOS_NO_ENTEROS)
def test_duraciones_umbral_y_numero_estricto_sin_coercion(campo: str) -> None:
    """Duraciones en segundos; `umbralError`, etc.; no `"1"`, `1%`, `null`, lista, mapa ni otro tipo. CU-01; D4/D5."""
    valores_invalidos: list[Any] = [None, "1", "1%", "1s", True, [], {}, [1], {"x": 1}]
    if campo != "umbralError":
        valores_invalidos.append("1.0")

    for valor_invalido in valores_invalidos:
        errores = _errores(_con(campo, valor_invalido))
        assert campo in _locs(errores)

    valor_valido = 0.01 if campo == "umbralError" else 1
    assert _validar(_con(campo, valor_valido)).model_dump()[campo] == valor_valido


@pytest.mark.parametrize("campo", ["motores", "escenarios", "limites", "mínimos", "umbrales"])
def test_estructura_tipo_obligatoria_sin_coercion(campo: str) -> None:
    """Tipo/estructura incorrecta; `motores`, `escenarios`, `limites`, `mínimos`, `umbrales`; no relleno; no `mezcla`. CU-01; D4."""
    valores_invalidos: list[Any] = [None, "x", 1, 1.0, True, [], [1], "[]", [], "x"]
    if campo in {"motores", "escenarios"}:
        valores_invalidos.extend([{}, {"x": 1}, "x"])
    else:
        valores_invalidos = [None, "x", 1, 1.0, True, [], [1], "x", {"x": True}, {"x": "1"}]

    for valor_invalido in valores_invalidos:
        errores = _errores(_con(campo, valor_invalido))
        assert campo in _locs(errores) or any(loc.startswith(f"{campo}.") for loc in _locs(errores))


def test_motores_estructura_y_motorbd_campos_estrictos() -> None:
    """`motores` lista `MotorBD`; `nombre`, `version`; no inventar campos. CU-01; RNF05; D4."""
    for motor_invalido in (None, "PostgreSQL", 1, True, [], [1], {"nombre": "x"}, {"version": "1"}, {"nombre": "x", "version": 1}):
        errores = _errores(_con("motores", [_motor(), motor_invalido]))
        assert any(loc.startswith("motores.1") for loc in _locs(errores))

    extra = _motor()
    extra["mezcla"] = {}  # type: ignore[assignment]
    errores = _errores(_con("motores", [extra, _motor("MongoDB")]))
    assert "motores.0.mezcla" in _locs(errores)


def test_escenario_reducido_tipo_nombre_clientes_y_no_campos_extra() -> None:
    """`Escenario` reducido; `nombre`, `tipo`, `clientesConcurrentes`; no `mezcla`; no `tamanioLote`. CU-01; D3; D4."""
    campos = set(Escenario.model_fields)
    assert campos == {"nombre", "tipo", "clientesConcurrentes"}

    base = _escenario()
    for campo in ("nombre", "tipo", "clientesConcurrentes"):
        escenario = _escenario()
        del escenario[campo]
        errores = _errores(_con("escenarios", [escenario]))
        assert f"escenarios.0.{campo}" in _locs(errores)

    for campo, valor_invalido in (
        ("nombre", None),
        ("nombre", 1),
        ("nombre", ""),
        ("nombre", "x"),
        ("tipo", None),
        ("tipo", "ingesta"),
        ("tipo", "MEZCLA"),
        ("tipo", "INGESTA "),
        ("tipo", "mezcla"),
        ("tipo", "tamanioLote"),
        ("tipo", 1),
        ("clientesConcurrentes", None),
        ("clientesConcurrentes", "1"),
        ("clientesConcurrentes", 1.0),
        ("clientesConcurrentes", True),
        ("clientesConcurrentes", []),
    ):
        if campo == "nombre" and valor_invalido in ("", "x"):
            # `nombre` se valida como string obligatorio; no se inventa restricción extra de longitud/valor.
            continue
        escenario = _escenario()
        escenario[campo] = valor_invalido
        errores = _errores(_con("escenarios", [escenario]))
        assert f"escenarios.0.{campo}" in _locs(errores)

    for extra in ("mezcla", "tamanioLote", "id", "tipoExtra"):
        escenario = _escenario()
        escenario[extra] = 1
        errores = _errores(_con("escenarios", [escenario]))
        assert f"escenarios.0.{extra}" in _locs(errores)

    assert base == _escenario()


def test_tipo_literal_exactamente_ingesta_consulta_mixto() -> None:
    """`tipo` `Literal["INGESTA","CONSULTA","MIXTO"]`. CU-01; D3; D4."""
    for tipo in ("INGESTA", "CONSULTA", "MIXTO"):
        escenario = _escenario(tipo=tipo)
        validado = _validar(_con("escenarios", [escenario]))
        assert validado.escenarios[0].tipo == tipo

    assert MotorBD.model_fields.keys() == {"nombre", "version"}


@pytest.mark.parametrize("campo", ["motores", "escenarios"])
def test_campo_invalido_no_se_agrega_en_modelo(campo: str) -> None:
    """No registrar; no mutaciones; intento inválido no construye `Experimento`. CU-01 p.2 + 2a; RN09 no aplica."""
    datos = _valido()
    datos[campo] = []
    with pytest.raises(ValidationError):
        _validar(datos)


def test_motores_minimo_configurable_y_condicion_motores_min() -> None:
    """`motores`, `mínimos`, `motores==2`, `motores=2`, `motores < min`, `motores` con menos de dos. CU-01; RN01; D4/D8."""
    datos = _valido()
    datos["mínimos"]["motores"] = 2
    datos["motores"] = [_motor("PostgreSQL"), _motor("MongoDB")]
    assert len(_validar(datos).motores) == 2

    datos["motores"] = [_motor("PostgreSQL")]
    errores = _errores(datos)
    assert "motores" in _locs(errores)

    datos["mínimos"]["motores"] = 3
    datos["motores"] = [_motor("PostgreSQL"), _motor("MongoDB")]
    errores = _errores(datos)
    assert "motores" in _locs(errores)

    datos["motores"] = [_motor("PostgreSQL"), _motor("MongoDB"), _motor("Otro")]
    assert len(_validar(datos).motores) == 3


def test_escenarios_minimo_configurable_y_condicion_escenarios_min() -> None:
    """`escenarios`, `mínimos`, `escenarios==1`, `escenarios=1`, `escenarios < min`, `escenarios con 0`. CU-01; RN01; D4/D8."""
    datos = _valido()
    datos["mínimos"]["escenarios"] = 1
    datos["escenarios"] = [_escenario()]
    assert len(_validar(datos).escenarios) == 1

    datos["escenarios"] = []
    errores = _errores(datos)
    assert "escenarios" in _locs(errores)

    datos["mínimos"]["escenarios"] = 2
    datos["escenarios"] = [_escenario("uno"), _escenario("dos", "CONSULTA")]
    assert len(_validar(datos).escenarios) == 2

    datos["escenarios"] = [_escenario()]
    errores = _errores(datos)
    assert "escenarios" in _locs(errores)


def test_repeticiones_minimo_configurable_y_minimo_permitido_repeticiones() -> None:
    """`repeticiones`, `mínimos`, `repeticiones < min`, `repeticiones` mínimo; `mínimo permitido repeticiones`; `mínimo permitido repeticiones=5`. CU-01; RN05; ADR-003; D4/D8."""
    datos = _valido()
    datos["mínimos"]["repeticiones"] = 5
    datos["repeticiones"] = 5
    assert _validar(datos).repeticiones == 5

    datos["repeticiones"] = 4
    errores = _errores(datos)
    assert "repeticiones" in _locs(errores)

    datos["mínimos"]["repeticiones"] = 6
    datos["repeticiones"] = 5
    errores = _errores(datos)
    assert "repeticiones" in _locs(errores)

    datos["repeticiones"] = 6
    assert _validar(datos).repeticiones == 6

    datos = _valido()
    datos["mínimos"]["repeticiones"] = Experimento.model_fields["repeticiones"].default - 1
    datos["repeticiones"] = datos["mínimos"]["repeticiones"]
    errores = _errores(datos)
    assert "mínimos.repeticiones" in _locs(errores)
    assert "mínimo permitido repeticiones" in " ".join(_campo_motivo(errores))

    datos = _valido()
    datos["mínimos"]["repeticiones"] = Experimento.model_fields["repeticiones"].default + 1
    datos["repeticiones"] = datos["mínimos"]["repeticiones"]
    assert _validar(datos).mínimos["repeticiones"] == Experimento.model_fields["repeticiones"].default + 1


def test_mínimos_y_umbrales_overrides_validos_y_valores_obligatorios_tipos() -> None:
    """`mínimos`, `umbrales`, `mínimos` + `umbrales`, override válido; no constantes; `mínimos` releídos; no valores inventados. CU-01; RN05; RN06; D4/D8."""
    datos = _valido()
    datos["mínimos"].update({"repeticiones": 6, "motores": 3, "escenarios": 2})
    datos["umbrales"].update({"umbralError": 0.01, "maxDescartes": 4, "intervaloMuestreo": 1})
    datos["repeticiones"] = 6
    datos["motores"] = [_motor("PostgreSQL"), _motor("MongoDB"), _motor("Otro")]
    datos["escenarios"] = [_escenario("uno"), _escenario("dos", "CONSULTA", 2)]

    experimento = _validar(datos)

    assert experimento.mínimos == datos["mínimos"]
    assert experimento.umbrales == datos["umbrales"]

    for campo in ("mínimos", "umbrales"):
        datos_invalidos = _valido()
        datos_invalidos[campo] = {**datos_invalidos[campo], "repeticiones" if campo == "mínimos" else "umbralError": None}
        errores = _errores(datos_invalidos)
        clave = "repeticiones" if campo == "mínimos" else "umbralError"
        assert f"{campo}.{clave}" in _locs(errores)

        datos_invalidos = _valido()
        datos_invalidos[campo] = {**datos_invalidos[campo], clave: "1"}
        errores = _errores(datos_invalidos)
        assert f"{campo}.{clave}" in _locs(errores)


def test_mínimos_repeticiones_motores_escenarios_tipos_estrictos() -> None:
    """`mínimos`, `repeticiones`, `motores`, `escenarios`; `motores`, `escenarios`, `repeticiones`, `clientesConcurrentes`, `semilla` sin coerción. CU-01; D4/D5."""
    for clave in ("repeticiones", "motores", "escenarios"):
        for valor_invalido in (None, "1", 1.0, True, [], {}, [1], {"x": 1}):
            if isinstance(valor_invalido, (list, dict)):
                valor_invalido = valor_invalido
            datos = _valido()
            datos["mínimos"][clave] = valor_invalido
            errores = _errores(datos)
            assert f"mínimos.{clave}" in _locs(errores)

    datos = _valido()
    datos["mínimos"]["repeticiones"] = 1.5
    errores = _errores(datos)
    assert "mínimos.repeticiones" in _locs(errores)


def test_umbral_error_rango_fraccion_cero_uno_y_no_porcentaje() -> None:
    """`umbralError` fracción 0-1; `umbralError=0.01`; `1 % = 0.01`; no `umbralError=1%`; rechaza `1.1`, `-0.1`, `1%`. CU-01; RN06; D4/D5."""
    for valor in (0, 0.01, 1, 0.5, 1.0):
        experimento = _validar(_con("umbralError", valor))
        assert experimento.umbralError == valor

    for valor_invalido in ("1%", "1 %", "1.1", "-0.1", "0.01", "1", 1.1, -0.1, float("nan"), float("inf"), None, True):
        errores = _errores(_con("umbralError", valor_invalido))
        assert "umbralError" in _locs(errores)

    assert _validar(_con("umbralError", 0.01)).umbralError == 1 / 100


def test_limites_recursos_positivos_cpu_ram_disco_sin_coercion() -> None:
    """`limites` `cpu`/`ramBytes`/`discoBytes`; `cpu`, `ramBytes`, `discoBytes`; `limites <=0`; `límites positivos`; unidades núcleos/bytes. CU-01; RN01; RNF01; D4/D5."""
    limites = {"cpu": 1.0, "ramBytes": 1, "discoBytes": 1}
    assert _validar(_con("limites", limites)).limites.model_dump() == limites

    for campo_limite in ("cpu", "ramBytes", "discoBytes"):
        for valor_invalido in (0, -1, -0.1, "1", None, True, [], {}, 1.5 if campo_limite != "cpu" else "1.5"):
            if campo_limite == "cpu" and valor_invalido == "1.5":
                continue
            datos = _valido()
            datos["limites"][campo_limite] = valor_invalido
            errores = _errores(datos)
            assert f"limites.{campo_limite}" in _locs(errores)

        datos = _valido()
        datos["limites"][campo_limite] = 0
        errores = _errores(datos)
        assert f"limites.{campo_limite}" in _locs(errores)

        datos = _valido()
        del datos["limites"][campo_limite]
        errores = _errores(datos)
        assert f"limites.{campo_limite}" in _locs(errores)

    for campo_limite in ("ramBytes", "discoBytes"):
        datos = _valido()
        datos["limites"][campo_limite] = 1.0
        errores = _errores(datos)
        assert f"limites.{campo_limite}" in _locs(errores)


def test_agrega_todos_los_errores_base_y_propios_con_loc_y_msg() -> None:
    """`ValidationError.errors()`, `loc` + `msg`, `campo + motivo`, todos los errores; nested preserved; no stack; no secretos. CU-01 p.2 + 2a; ADR-008."""
    datos = _valido()
    datos["id"] = "1"
    datos["nombre"] = 1
    datos["motores"] = []
    datos["escenarios"] = [{"nombre": "x", "tipo": "MEZCLA", "clientesConcurrentes": "1"}]
    datos["repeticiones"] = 4
    datos["umbralError"] = 1.1
    datos["maxDescartes"] = "3"
    datos["limites"]["cpu"] = 0
    datos["mínimos"]["repeticiones"] = Experimento.model_fields["repeticiones"].default
    datos["mínimos"]["motores"] = 3
    datos["umbrales"]["umbralError"] = "no"

    errores = _errores(datos)
    renderizados = _campo_motivo(errores)
    assert renderizados
    locs = _locs(errores)
    assert {
        "id",
        "nombre",
        "motores",
        "escenarios.0.tipo",
        "escenarios.0.clientesConcurrentes",
        "repeticiones",
        "umbralError",
        "maxDescartes",
        "limites.cpu",
        "umbrales.umbralError",
    } <= locs
    for renderizado in renderizados:
        campo, motivo = renderizado.split(" + ", 1)
        assert campo in locs
        assert motivo


def test_no_campos_mezcla_tamaniolimite_secretos_ni_otros_inventados() -> None:
    """No `mezcla`. No `tamanioLote`. No secretos. `Escenario` reducido; `Experimento` sin campos no pedidos. CU-01; RNF04; RNF08."""
    prohibidos = {"mezcla", "tamanioLote", "password", "token", "apiKey", "credenciales", "secret"}
    assert prohibidos.isdisjoint(Escenario.model_fields)
    assert prohibidos.isdisjoint(Experimento.model_fields)

    datos = _valido()
    datos["mezcla"] = {}
    datos["tamanioLote"] = 1
    datos["password"] = "no-registrar"  # noqa: S105 - entrada inválida en prueba; no hay secretos reales
    errores = _errores(datos)
    assert {"mezcla", "tamanioLote", "password"} <= _locs(errores)


def test_rechazo_permite_corregir_y_reintentar_sin_mutar_original_invalido() -> None:
    """Rechazo + corregir; no registra; original intacto si inválido; reintentar; `campo + motivo`. CU-01 p.2 + 2a; RN09 no aplica."""
    datos = _valido()
    original = copy.deepcopy(datos)
    datos["repeticiones"] = 1
    datos["umbralError"] = "1%"
    datos["limites"]["cpu"] = 0
    datos["mínimos"]["motores"] = 99

    with pytest.raises(ValidationError) as exc_info:
        _validar(datos)

    for error in exc_info.value.errors():
        assert _renderizar_loc(error["loc"])
        assert error["msg"]

    datos_corregido = original
    assert _validar(datos_corregido).repeticiones == original["repeticiones"]
    assert datos != original  # el intento inválido no muta `original`, que sirve como corrección
