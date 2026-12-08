# Design

## Context

Ver `proposal.md` (Why). Estado actual: repo sin `pyproject.toml`; `src/dueldb/` vacío; `test/` vacío (AGENTS dice `tests/`); sin CLI; sin `experiments/`. Entorno: Python 3.12+; disponibles PyYAML, `jsonschema`, `click`, `attrs`; no pydantic (verificado). Restricciones: RNF04 (YAML + CLI + error con campo inválido), RNF05 (motor/escenario vía interfaz sin tocar núcleo), RNF08 (credenciales por env, nunca en código/YAML), RN01/RNF02 (límites idénticos verificables; provisioning real en `gestor-entorno`), RN03/RNF01 (semilla; reproducibilidad), RN05 (mínimo 5 repeticiones, default 5, configurable; no constantes; pendiente ADR-003 5→10), RN04/RN06, no inventar requisitos, español. Specs en `specs/configuracion-experimento/spec.md`. Solo **diseño**; sin implementar.

## Goals / Non-Goals

**Goals:** esqueleto Python (`src/dueldb`, `pyproject.toml`, `pytest`); CLI única (nombre pendiente); **definir+validar** experimento YAML; **mínimos configurables** no constantes; **error con campo + motivo**; **registrar** experimento; **plan** motor×escenario×repetición; no acoplar a motores; no secretos; sin inventar requisitos.

**Non-Goals:** provisioning Docker/RN01/RN02 (`gestor-entorno`); almacén persistente/RN08 (`almacen-resultados`); dataset semilla+hash (`generador-datos`); ejecución warm-up/repetición/RN04/RN05/RN06 (`orquestador-...`); métricas RN07; estadística ADR-003; reportes; adaptadores PG/Mongo; `mezcla`/query-set/evento detalle (changes 4/5/8); no implementar ahora; no decidir pendientes (CLI name, capability-path, ADR-003, etc.).

## Decisions

**D1 Estructura.** `src/dueldb`, `pyproject.toml`, `pytest`, paquete único, CLI separada; reusar `src/dueldb/` ya creado; `experiments/` para YAML; no tocar `docs/`. *Por qué:* RNF04, RNF05, AGENTS stack/layout. *Alt:* layout plano; no. *Nota:* `test/` vs `tests/` pendiente (ver ADR propuesto / preguntas).

**D2 CLI framework.** `click` (8.1.6 presente) como CLI; punto de entrada único; **nombre de comando pendiente**; subcomandos pendientes. *Por qué:* RNF04; no reimplementar; menos código. *Alt:* `argparse` stdlib (sin dep); `Typer`. **Propongo ADR-007**, no lo decido en silencio ni escribo el ADR.

**D3 YAML.** `PyYAML` `safe_load`; YAML declarativo; no YAML tags; sin `eval`. *Por qué:* RNF04; seguridad. *Alt:* `ruamel.yaml`. 

**D4 Validación de esquema.** `jsonschema` para estructura + **reglas cruzadas** propias (mínimos, `tipo`, límites positivos, `semilla` entera, `motores≥min`, `escenarios≥min`, `repeticiones≥min`); **no coerción silenciosa**; **no inventar valores**; **agregar todos los errores**; error estructurado **campo + motivo** (+ mensaje); no registrar si inválido; permitir corregir (CU-01 2a). *Por qué:* RNF04; no inventar requisitos. *Alt:* pydantic (no instalado); validación manual; `jsonschema` draft pendiente. **Propongo ADR-008.** 

**D5 Modelo de configuración.** Objeto inmutable (dataclass) construido **después** de validar; `semilla` entero conservada; `tipo` enum; `limites` numéricos; `mezcla` como map sin inventar claves aún. *Por qué:* reproducibilidad RN03/RNF01; no silencio. *Alt:* dict crudo. 

**D6 Mínimos y umbrales.** Secciones `minimos` y `umbrales` con **valor por defecto** + **sobreescritura**; **mínimos del sistema leídos de configuración** (D8); piso permitido `repeticiones=5`, `escenarios=1`, `motores=2`, límites positivos; `umbralError=1%`, `maxDescartes=3`, `repeticiones=5` default; `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo=1s` (ADR-002) configurables; **nunca constantes fijas**. *Por qué:* RN04/RN05/RN06 + regla openspec + AGENTS. *Pendiente* ADR-003 default→10. 

**D7 Plan de pruebas.** Producto cartesiano `motores × escenarios × repeticiones`, sin ejecutar, sin incluir descartadas; conteo M×E×R. *Por qué:* CU-01 p.4, RN05. *Alt:* orden aleatorizado — **no** decidir aquí (fairness ordering es `orquestador`, ver análisis no aplicado). 

**D8 Desacople de motores.** No importar PG/Mongo aquí; `motores` lista; interfaz común reservada. *Por qué:* RNF05. 

**D9 Sin credenciales.** No secretos en YAML/código; credenciales por **variables de entorno**; validación no requiere DB/Docker. *Por qué:* RNF08. 

**D10 Sin decisiones silenciosas.** hueco/ambiguo → error explícito o **pregunta abierta**; no inventar requirement. *Por qué:* AGENTS. 

## Risks / Trade-offs

| Riesgo | Mitigación |
|---|---|
| CLI/framework o librería elegida mal (click vs argparse/Typer; jsonschema vs pydantic) | **Proponer ADR-007/008**; pinnear versión; tests; no decidir en silencio |
| Umbral como constante oculta / default inventado | defaults explícitos + sobreescritura; mínimos de config; no coerción silenciosa; **no** decidir ADR-003 (5→10) |
| **Reproducibilidad**: `semilla` no registrada / no entera / aleatoriedad oculta | validar `semilla`; conservar; (persistencia completa RN08 en `almacen-resultados`; sin RNG aquí) |
| **Equidad RN01/RNF02**: `limites` distintos por motor | validar mismo conjunto para ambos; **aplicar/verificar idéntico en `gestor-entorno`**; no prometer aquí |
| **Equidad RN02**: diferencias no equiparables no documentadas | marcar/forward; no inventar equivalencia PG/Mongo aquí |
| **Sesgo de medición**: este change no mide | no crear sesgo; `umbralError`, `maxDescartes`, `duracionWarmup`, `intervaloMuestreo`, warm-up discard RN04; **coordinated omission ADR-005** + medición en `recolector`/`orquestador`, no aquí |
| `mezcla`, `tamanioLote`, `clientesConcurrentes`, `duracionMedicion` vs nº ops, shape `mezcla` no fijados | validar presencia/rango básica; **semántica diferida** (ADR-005; specs 5/8) sin inventar |
| `test` vs `tests`, `src` vs `tests/` | **proponer** alinear; no renombrar silencio |
| Dualidad OpenSpec vs `specs/NNN` + `.opencode/command` borrados + `openspec/config.yaml` warning | no tocar; surface; resolver aparte (proposal Q) |

## ADRs propuestos (no escritos aquí)

- **ADR-007**: framework CLI (click vs argparse vs Typer) + nombre de comando.
- **ADR-008**: librería/formato de validación de config (jsonschema vs pydantic/manual; draft; error `campo+motivo`; agregación; no coerción).
- **ADR-009** (opcional): `test/` vs `tests/`, alinear AGENTS.
- (Pendiente externo: **ADR-003** default repeticiones 5→10 con el director.)

## Migration Plan

No aplica migración de datos ni ruptura (**sin BREAKING**, proyecto nuevo). Pasos de despliegue = crear `pyproject.toml`, `src/dueldb`, `test`, `experiments/`; no hay rollback de datos; revertir change = eliminar artefactos; no tocar `docs/propuesta.md`, ADRs, `openspec/config.yaml`. Este artefacto solo planifica; implementación en `tasks` posterior tras aprobación.

## Open Questions

Responderlo **no cambia** specs ni tareas (si lo cambia, pedir antes): nombre de **CLI** + subcomandos; `<capability-path>` `configuracion-experimento` vs otro; `test` vs `tests`; pendientes no resueltos aquí (ADR-003 5→10; `mezcla` shape; `duracionMedicion` vs op-count ADR-005; `tamanioLote`/`clientesConcurrentes` rangos exactos; `intervaloMuestreo` default 1s ADR-002 ya fija; `umbralError`/`maxDescartes` naming; `mezcla` tipos); confirmar ADR-007/008; no decidir por defecto.
