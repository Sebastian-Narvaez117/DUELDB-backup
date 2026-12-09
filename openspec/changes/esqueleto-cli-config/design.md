# Design

## Context

Ver `proposal.md` (Why). Estado actual: repo sin `pyproject.toml`; `src/dueldb/` vacío; `test/` vacío a eliminar; `tests/` por crear; `AGENTS.md` §estructura dice `tests/`; sin CLI; sin `experiments/`. **Confirmado:** **`click`** versiones `==` + **ADR-007**; comando **`dueldb validate`** (subcomando `validate`, arg `<experimento.yaml>`); **`pydantic` v2 modo estricto sin coerción + ADR-008**; errores **campo + motivo** (`loc` + `msg`); **`PyYAML` + `yaml.safe_load`** + `PyYAML==`; **`tests/`**. Versiones exactas `==`; Context7 + PyPI + entorno verificados; no inventar números. Entorno Python 3.12+; verificado harness `click` + `PyYAML`; `pydantic` pendiente install en proyecto. Restricciones: RNF04, RNF05, RNF08, RN01/RNF02, RN03/RNF01, RN05 (mínimo 5 repeticiones, default 5, configurable; no constantes; pendiente ADR-003 5→10), RN04/RN06, no inventar requisitos, español. Specs en `specs/configuracion-experimento/spec.md`. Solo **diseño**; sin implementar.

## Goals / Non-Goals

**Goals:** esqueleto Python (`src/dueldb`, `pyproject.toml`, `tests/`, `pytest`); **CLI `dueldb validate`**; **definir+validar** experimento YAML; **mínimos configurables** no constantes; **error con campo + motivo**; **registrar** experimento; **plan** motor×escenario×repetición; no acoplar a motores; no secretos; sin inventar requisitos.

**Non-Goals:** provisioning Docker/RN01/RN02 (`gestor-entorno`); almacén persistente/RN08 (`almacen-resultados`); dataset semilla+hash (`generador-datos`); ejecución warm-up/repetición/RN04/RN05/RN06 (`orquestador-...`); métricas RN07; estadística ADR-003; reportes; adaptadores PG/Mongo; `mezcla`/query-set/evento detalle (changes 4/5/8); no implementar ahora; no decidir pendientes (capability-path, ADR-003, etc.).

## Decisions

**D1 Estructura.** `src/dueldb`, `pyproject.toml`, `pytest`, paquete único, CLI separada; reusar `src/dueldb/` ya creado; `experiments/` para YAML; `tests/`; eliminar `test/` vacío; `AGENTS.md` verificado `tests/`; no tocar `docs/`. *Por qué:* RNF04, RNF05, AGENTS stack/layout. *Alt:* layout plano; no.

**D2 CLI framework.** **`click`** (versión **`==`** fijada + lockfile); punto de entrada **`dueldb`**; subcomando **`dueldb validate <experimento.yaml>`**. **ADR-007** (no se escribe aquí; tarea 1.1). *Por qué:* RNF04; no reimplementar; menos código. *Alt descartadas:* `argparse`; `Typer`. 

**D3 YAML.** `PyYAML` **`yaml.safe_load` siempre**; `PyYAML` versión **`==`**; YAML declarativo; no YAML tags; sin `eval`. *Por qué:* RNF04; seguridad. *Alt:* `ruamel.yaml`. 

**D4 Validación de esquema.** **`pydantic` v2 modo estricto**; `ConfigDict(strict=True)`; `model_validate(..., strict=True)`; `Field(strict=True)`; **sin coerción de tipos**; **no inventar valores**; **agregar todos los errores**; `ValidationError` → `errors()`; **campo + motivo**; **ruta de campo** `loc` + **motivo** `msg` (+ `type`, `input`); `mínimos`, `tipo`, límites positivos, `semilla` entera, `motores≥min`, `escenarios≥min`, `repeticiones≥min`; **reglas cruzadas propias** sin coerción; no registrar si inválido; permitir corregir (CU-01 2a). **ADR-008** (no se escribe aquí; tarea 1.1). *Por qué:* RNF04; no inventar requisitos. *Alt descartadas:* `jsonschema`, validación manual. 

**D5 Modelo de configuración.** `BaseModel` inmutable (`frozen=True`) construido **después** de validar; `semilla` entero conservada; `tipo` enum; `limites` numéricos; `mezcla` como map sin inventar claves aún. *Por qué:* reproducibilidad RN03/RNF01; no silencio. *Alt:* dict crudo. 

**D6 Mínimos y umbrales.** Secciones `minimos` y `umbrales`; **sin constantes fijas**; **mínimos del sistema leídos de configuración** (D8); `repeticiones=5`, `escenarios=1`, `motores=2`, límites positivos; mínimo permitido `repeticiones=5`. **Defaults SOLO:** `repeticiones=5`, `umbralError=1%`, `maxDescartes=3`, `intervaloMuestreo=1s` (ADR-002). **Obligatorios sin default:** `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`; **se definirán en el change que los use**. `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `repeticiones`, `umbralError`, `maxDescartes`, `mínimos` con **sobreescritura** cuando hay valor. *Por qué:* RN04/RN05/RN06 + regla openspec + AGENTS. *Pendiente* ADR-003 default→10. 

**D7 Plan de pruebas.** Producto cartesiano `motores × escenarios × repeticiones`, sin ejecutar, sin incluir descartadas; conteo M×E×R. *Por qué:* CU-01 p.4, RN05. *Alt:* orden aleatorizado — **no** decidir aquí (fairness ordering es `orquestador`, ver análisis no aplicado). 

**D8 Desacople de motores.** No importar PG/Mongo aquí; `motores` lista; interfaz común reservada. *Por qué:* RNF05. 

**D9 Sin credenciales.** No secretos en YAML/código; credenciales por **variables de entorno**; validación no requiere DB/Docker. *Por qué:* RNF08. 

**D10 Sin decisiones silenciosas.** hueco/ambiguo → error explícito o **pregunta abierta**; no inventar requirement. *Por qué:* AGENTS. 

## Risks / Trade-offs

| Riesgo | Mitigación |
|---|---|
| Framework CLI o validación elegidos mal (**`click` + ADR-007**; **`pydantic` v2 + ADR-008**; descartados `argparse`,`Typer`,`jsonschema`,manual) | **ADR-007/008 confirmados**; pinnear versiones `==` + lockfile; tests; `tests/`; no decidir en silencio |
| Umbral como constante oculta / default inventado | defaults SOLO `repeticiones=5`,`umbralError=1%`,`maxDescartes=3`,`intervaloMuestreo=1s`; `duracionWarmup`,`duracionMedicion`,`timeoutOperacion` obligatorios; `repeticiones=5`,`escenarios=1`,`motores=2`; mínimos de config; no coerción; **no** decidir ADR-003 (5→10) |
| **Reproducibilidad**: `semilla` no registrada / no entera / aleatoriedad oculta | validar `semilla`; conservar; (persistencia completa RN08 en `almacen-resultados`; sin RNG aquí) |
| **Equidad RN01/RNF02**: `limites` distintos por motor | validar mismo conjunto para ambos; **aplicar/verificar idéntico en `gestor-entorno`**; no prometer aquí |
| **Equidad RN02**: diferencias no equiparables no documentadas | marcar/forward; no inventar equivalencia PG/Mongo aquí |
| **Sesgo de medición**: este change no mide | no crear sesgo; `umbralError`, `maxDescartes`, `duracionWarmup`, `intervaloMuestreo`, warm-up discard RN04; **coordinated omission ADR-005** + medición en `recolector`/`orquestador`, no aquí |
| `mezcla`, `tamanioLote`, `clientesConcurrentes`, `duracionMedicion` vs nº ops, shape `mezcla` no fijados | validar presencia/rango básica; **semántica diferida** (ADR-005; specs 5/8) sin inventar |
| `tests/`, `src/dueldb`, `pyproject` | verificar `AGENTS.md`; eliminar `test/` vacío; crear `tests/`; `tests/` espeja `src`; no renombrar no vacío en silencio |
| Dualidad OpenSpec vs `specs/NNN` + `.opencode/command` borrados + `openspec/config.yaml` warning | no tocar; surface; resolver aparte (proposal Q) |

## ADRs relacionados

- **ADR-007** [confirmado]: `click`, versión `==`, `dueldb`, `dueldb validate`; `argparse`/`Typer` descartados; **no escrito en este paso**; tarea `tasks.md` 1.1.
- **ADR-008** [confirmado]: `pydantic` v2 estricto sin coerción; `ConfigDict(strict=True)`; `campo+motivo`; `loc`+`msg`; agregación; `jsonschema` + manual **descartados**; **no escrito en este paso**; tarea `tasks.md` 1.1.
- (Pendiente externo: **ADR-003** default repeticiones 5→10 con el director.)

## Migration Plan

No aplica migración de datos ni ruptura (**sin BREAKING**, proyecto nuevo). Pasos de despliegue = crear `pyproject.toml`, `src/dueldb`, `tests/`, `experiments/`; eliminar `test/` vacío; no hay rollback de datos; revertir change = eliminar artefactos; no tocar `docs/propuesta.md`, ADR-001…006, `openspec/config.yaml`. Este artefacto solo planifica; implementación en `tasks` posterior tras aprobación.

## Open Questions

Responderlo **no cambia** specs ni tareas (si lo cambia, pedir antes): `<capability-path>` `configuracion-experimento` vs otro; pendientes no resueltos aquí (ADR-003 5→10; `mezcla` shape; `duracionMedicion` vs op-count ADR-005; `tamanioLote`/`clientesConcurrentes` rangos exactos; `umbralError`/`maxDescartes` naming; `mezcla` tipos; C4 `modo` **no** incluido); no decidir por defecto. **Resueltos por usuario:** CLI `dueldb validate` + `click` + **ADR-007**; `pydantic` v2 estricto + **ADR-008**; `tests/`; `duracionWarmup`, `duracionMedicion`, `timeoutOperacion` obligatorios sin default; `intervaloMuestreo=1s`.
