# Tasks

## Feature A — `esqueleto-cli-config`

- [x] **1.1 Esqueleto + código generado.**
  **Objetivo.** Crear `src/dueldb`, `tests/`, ejemplos; `pyproject.toml`; CLI `dueldb`. Añadir `modelo/domain.yaml` + Jinja2; generar `Experimento`, `Prueba`, `Escenario`, `LimitesRecursos`, `MotorBD`, esquema SQLite y repos CRUD `Experimento`/`Prueba`. `Escenario`: `nombre`, `tipo`, `clientesConcurrentes`. Un solo paquete por responsabilidad.
  **IDs.** CU-01; RF01; RNF04; RNF05; Feature A.
  **Pruebas.** Importación; `dueldb --help`; regeneración determinista; schema/repo emitidos; SQLite vacía crea tablas; `pytest`; compilación. Sin código fuera de la tarea.

- [x] **1.2 Validación estricta de `Experimento`.**
  **Objetivo.** `pydantic` v2 `ConfigDict(strict=True)`, `model_validate(..., strict=True)`, `Field(strict=True)`; `yaml.safe_load`; sin coerción. Validar `id`, `nombre`, `descripcion`, `motores`, `escenarios`, `semilla`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `repeticiones`, `limites`, `umbralError`, `maxDescartes`, `mínimos`, `umbrales`. `tipo` `Literal["INGESTA","CONSULTA","MIXTO"]`. Unidades segundos; `umbralError` 0-1; `cpu` núcleos; `ramBytes`/`discoBytes` enteros bytes. `campo + motivo`; `ValidationError.errors()` `loc` + `msg`; `campo obligatorio ausente`; `mínimos`; `repeticiones=5`; `mínimo permitido repeticiones=5`; `motores=2`; `escenarios=1`; `mínimo permitido repeticiones`; `límites positivos`; `repeticiones < min`; `motores < min`; `escenarios < min`; `limites <= 0`; `motores==2`; `escenarios==1`; rechazo + corregir; no registrar.
  **IDs.** CU-01 p.1-p.2 + 2a; RF01; RNF04; RN01; RN03; RNF01; RN04; RN05; RN06; D4/D8.
  **Pruebas.** **TDD.** Pruebas primero. Válido; `Escenario` reducido; campos requeridos; `tipo`; `nombre`; `clientesConcurrentes`; `motores`; `escenarios`; `semilla`; `limites` `cpu`/`ramBytes`/`discoBytes`; `mínimos`; `umbrales`; `repeticiones`; `duracionWarmup`; `duracionMedicion`; `timeoutOperacion`; `intervaloMuestreo`; `umbralError`; `maxDescartes`; rango; `mínimos`, `umbrales`, `mínimo permitido repeticiones`, `repeticiones` mínimo; `umbralError=0.01`; `intervaloMuestreo=1`; `maxDescartes=3`; `repeticiones=5`; no `umbralError=1%`; `1 % = 0.01`; `ramBytes`, `discoBytes`, `cpu`, `ramBytes`, `discoBytes`, `cpu`, `ramBytes`, `discoBytes`. No `mezcla`. No `tamanioLote`. No secretos.

- [x] **1.3 CLI `dueldb validate`.**
  **Objetivo.** `dueldb validate <experimento.yaml>`; `click`; carga `safe_load`; valida y muestra el plan, sin persistir; salida `campo + motivo`; plan `motores × escenarios × repetición`, conteo M×E×R; no ejecutar; no incluir descartadas; no `eval`; no YAML tags; no traceback; salida `stderr`/`stdout`.
  **IDs.** CU-01; RF01; RNF04; RNF08; ADR-007; ADR-008.
  **Pruebas.** `dueldb validate`, `dueldb validate <experimento.yaml>`, `dueldb validate --help`, `dueldb --help`. Válido `exit 0`; inválido no-cero; YAML malformado vs schema; `campo + motivo`; `loc` + `msg`; `msg`; `loc`. Corregir + reintentar; no registrar inválido; `motores`, `escenarios`, `repeticiones`, `mínimos`; ejemplo válido + inválido sin secretos.

- [x] **1.4 `experiment create`.**
  **Objetivo.** `dueldb experiment create <experimento.yaml>`. Leer + validar `Experimento`, persistir `Experimento`, `id` repo, preservar parámetros; rechazar inválido sin insertar; `campo + motivo`.
  **IDs.** CU-01; RF01; RNF04; RNF08; RN09.
  **Pruebas.** **TDD.** Pruebas CRUD + validación primero. Create válido; `id`; `nombre`; `descripcion`; `motores`; `escenarios`; `Escenario` `nombre`/`tipo`/`clientesConcurrentes`; `semilla`; duraciones; `limites`; `umbralError`; `maxDescartes`; `mínimos`; `umbrales`. Campo ausente; `tipo`; `mínimos`; rango; no registra; corregir + create. Repo `Experimento`. No `mezcla`. No `tamanioLote`. No secretos.

- [x] **1.5 `experiment list/show`.**
  **Objetivo.** `dueldb experiment list`; `dueldb experiment show <id>`. Lista estable por `id`; `show` por `id`; `id` inexistente rechaza `campo + motivo`; no mutaciones.
  **IDs.** CU-01; RF01; RNF04; RNF08.
  **Pruebas.** **TDD.** Pruebas CRUD primero. Lista vacía; uno; varios; `id`, `nombre`, `descripcion`, `motores`, `escenarios`, `semilla`, `limites`, `mínimos`, `umbrales`, `repeticiones`, `umbralError`, `maxDescartes`, duraciones. `Escenario`. `show` existente; `show` inexistente; `list` no registra; `show` no altera.

- [x] **1.6 `experiment update` + RN09.**
  **Objetivo.** `dueldb experiment update <id> <experimento.yaml>`. Reemplazo completo; revalidación; `id` inmutable; original intacto si inválido; `id` inexistente rechaza. **RN09:** `Prueba` ejecutada vinculada bloquea cualquier `update`; sin `Prueba`, permite.
  **IDs.** CU-01; RF01; RNF04; RNF08; RN09.
  **Pruebas.** **TDD.** Pruebas CRUD + RN09 primero. Update válido; `nombre`; `descripcion`; `motores`; `escenarios`; `semilla`; `limites`; `mínimos`; `umbrales`; `repeticiones`; `umbralError`; `maxDescartes`; duraciones; `tipo`. Invalid type; rango; `mínimos`; `campo obligatorio ausente`; no original change. `Prueba` vinculada rechaza + `Experimento`, `Prueba` idénticos; sin `Prueba` permite. `id`, `Prueba`.

- [x] **1.7 `experiment delete` + RN09.**
  **Objetivo.** `dueldb experiment delete <id>`. Eliminar `Experimento`; `id` inexistente rechaza. **RN09:** `Prueba` ejecutada vinculada bloquea `delete`; sin `Prueba`, permite; no borrar `Prueba`; no borrar otros.
  **IDs.** CU-01; RF01; RNF04; RNF08; RN09.
  **Pruebas.** **TDD.** Pruebas CRUD + RN09 primero. Delete existente sin `Prueba`; `list`, `show`; `id` inexistente; no borrar `Experimento`, `Prueba` si RN09; sin `Prueba` permite; `Prueba` permanece; `Experimento`, `Prueba`, `Escenario`, `LimitesRecursos`, `MotorBD`, `nombre`, `tipo`, `clientesConcurrentes`. No commit.

- [x] **1.8 Verificación + entrega Feature A/Feature B.**
  **Objetivo.** Caso de uso completo `create`→`list`→`show`→`update`→`delete`; bloqueo RN09 con `Prueba`; regenerar; no contradicciones; `tests/`; no código fuera Feature A. Mostrar evidencia Feature A y handoff Feature B `ejecucion-con-validacion`.
  **IDs.** CU-01; RF01; RNF01; RNF04; RNF05; RNF08; RN09; Feature A; Feature B; RN05; RN06.
  **Pruebas.** `pytest`; `openspec validate esqueleto-cli-config --strict`; compilación; `dueldb`; `dueldb validate`; `dueldb experiment create/list/show/update/delete`; `dueldb experiment create`, `dueldb experiment list`, `dueldb experiment show`, `dueldb experiment update`, `dueldb experiment delete`. Diff solo `openspec/`, `AGENTS.md`, implementación permitida posteriormente. No `docs/propuesta.md`; no ADR modificados; no `specs/NNN-nombre/`. No commit.
