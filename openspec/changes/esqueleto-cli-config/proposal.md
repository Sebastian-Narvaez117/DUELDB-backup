# Proposal

## Why

DuelDB no tiene aún esqueleto ejecutable ni contrato de configuración: no hay CLI, no hay validación declarativa, y los umbrales del diseño experimental (repeticiones, error, descartes, warm-up, límites) no tienen dónde declararse como parámetros sin riesgo de volverse constantes. Sin una base sólida y validada, los cambios siguientes (almacén, entorno, datos, medición) no tienen dónde apoyarse ni una forma reproducible de definir el experimento. Es el primer ítem del orden MVP (`esqueleto-cli-config`).

## What Changes

- Nuevo esqueleto Python (`src/dueldb`, `pyproject.toml`, `tests/`; dependencias `==`; `click`; `PyYAML` `safe_load`; `pydantic` v2 estricto; `pytest`; ADR-007/008) con **CLI `dueldb validate <experimento.yaml>`**.
- `dueldb validate` **define+valida** experimento **YAML**: escenarios (tipo INGESTA/CONSULTA/MIXTO + `clientesConcurrentes`, `mezcla`, `tamanioLote`), motores, `semilla`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `repeticiones`, `limites` (CPU/RAM/disco), `umbralError`, `maxDescartes`; sin constantes; error `campo+motivo`; sin coerción; `duracionWarmup`, `duracionMedicion`, `timeoutOperacion` **obligatorios sin default**; **defaults solo** `repeticiones=5`, `umbralError=1%`, `maxDescartes=3`, `intervaloMuestreo=1s`.
- Validación de **estructura y rangos contra mínimos configurables** (D8 / CU-01): `repeticiones=5`, `escenarios=1`, `motores=2`, límites positivos; **mínimo permitido de repeticiones 5**; por defecto 5 (pendiente ADR-003). Errores indican **campo inválido + motivo** (RNF04); flujo alternativo 2a; se re-leen mínimos de la configuración.
- Se **registra el experimento** y se muestra el **plan de pruebas** motor × escenario × repetición (CU-01 pasos 3-4).
- **Sin BREAKING** (proyecto nuevo).

**Cubre:** **CU-01, RF01, RNF04.** (CU-01/RF01 enlazan RN03/RN04/RN05; se **modelan y validan** sus parámetros, no se ejecutan.)

**Fuera de alcance:** provisioning Docker y RN01/RNF02 (#3), dataset semilla + hash RN03 (#4), ejecución de warm-up RN04 (#6), repetición y validación RN05/RN06 (#6/#9), métricas RN07 (#7), registro persistente RN08 (#2), adaptadores PostgreSQL/MongoDB, estadística, reportes; **no se escribe código en este artefacto**; no se modifica `docs/propuesta.md` ni ADRs.

## Capabilities

### New Capabilities

- `configuracion-experimento`: definir, validar y planificar un experimento reproducible (CU-01/RF01/RNF04); nombre **propuesto, pendiente de tu confirmación** (ver Preguntas abiertas).

### Modified Capabilities

- (vacío: `openspec/specs` está vacío; no hay requisitos existentes que cambien.)

## Impact

- Nuevo `src/dueldb` + `pyproject.toml` + `cli.py`; `tests/`; `experiments/` YAML; no toca `docs/propuesta.md` ni `docs/decisiones/`; sin credenciales hardcodeadas (RNF08); no requiere PostgreSQL, MongoDB ni Docker para validar configuración.

## Preguntas abiertas

1. **Nombre `<capability-path>`**: ¿confirmas `configuracion-experimento`, o prefieres otro nombre durable (p. ej. `experimento`)? No se crea `specs/<capability-path>/spec.md` sin tu OK.
2. **Convención**: `AGENTS.md` pide `specs/NNN-nombre/` + `/spec /plan /implement /verify`, pero OpenSpec usa `openspec/changes/<name>` + `openspec/specs/<capability>` + skills `openspec-*`, y `specs/` está vacío. ¿Manda OpenSpec? ¿Qué hacer con `.opencode/command/*.md` borrados sin commit y con `AGENTS.md`?
3. **CLI RESUELTO:** comando **`dueldb`**, subcomando **`dueldb validate <experimento.yaml>`**, framework **`click`** versiones `==`, **ADR-007**; validación **`pydantic` v2 estricto + ADR-008**; `PyYAML` `safe_load`.
4. **`openspec/config.yaml`**: aviso `Guidance for operation 'apply' must be an array of strings, ignoring this operation's guidance` pese a `operations.apply.guidance` lista de strings. ¿Corregir config en change aparte? No se toca en silencio.
5. **Repeticiones**: pendiente de tu decisión con el director, **default 5→10** (ADR-003). Mínimo permitido 5 (D8); no se resuelve aquí.
6. **Detalle de escenario/capa specs**: `mezcla`, `tamanioLote`, query set, evento sintético, etc. se cierran en specs de changes #4/#5/#8 (ADR-005); no se resuelven aquí.
