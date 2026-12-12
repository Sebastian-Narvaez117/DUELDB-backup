# Proposal

## Why

La Evaluación Sumativa 2 exige dos funcionalidades implementadas y evidencia de generación automática de código. El repo aún no tiene paquete ejecutable. Este change cubre **Feature A `esqueleto-cli-config`**, con CRUD básico completo; **Feature B `ejecucion-con-validacion`** queda como change separado.

## What Changes

- Esqueleto de un solo paquete `dueldb`, estructura por responsabilidad, `tests/`, ejemplos y CLI.
- Modelo de dominio en YAML + generador Jinja2 para entidades `pydantic` estrictas, esquema SQLite y repositorios CRUD de `Experimento` y `Prueba`.
- Validación sin coerción, `campo + motivo`, campos obligatorios, `tipo`, `mínimos`, `umbrales`, `rango`, valores no inventados; rechazar, permitir corregir, no registrar si inválido.
- `dueldb validate <experimento.yaml>`.
- `dueldb experiment create`, `list`, `show`, `update`, `delete`.
- `Escenario`: solo `nombre`, `tipo`, `clientesConcurrentes`; `tipo` en INGESTA/CONSULTA/MIXTO.
- `tipo` usa `Literal["INGESTA","CONSULTA","MIXTO"]`.
- Duraciones en segundos numéricos. `umbralError` fracción 0-1; `umbralError=0.01` equivale a 1 %. `cpu` en núcleos. `ramBytes`, `discoBytes` enteros en bytes.
- `Experimento`, `Prueba`, `Escenario`, `LimitesRecursos`, `MotorBD`, `motores`, `escenarios`, `semilla`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `repeticiones`, `limites`, `umbralError`, `maxDescartes`, `mínimos`, `umbrales`, `repeticiones=5`, `motores=2`, `escenarios=1`, `mínimo permitido repeticiones=5`, `límites positivos`.
- **RN09:** experimento con pruebas ejecutadas no se puede modificar ni eliminar. Cualquier `Prueba` persistida vinculada bloquea `update` y `delete`; sin pruebas sí son válidos. `update` revalida. No se modifica/elimina ningún campo si no se cumple RN09.

## Feature B reservada

`ejecucion-con-validacion`: motor simulado + Orquestador + proceso de negocio condicional. **RN05:** `motores × escenarios × repeticiones`, repeticiones válidas, mínimo permitido 5, `mínimos`, `umbrales`. **RN06:** prueba válida si `error < umbralError` y no hubo fallos de entorno; si no, descartar + repetir; tras `maxDescartes`, detener. `Prueba` ejecutada activa RN09. No se implementa en Feature A.

## Capabilities

### New Capabilities

- `configuracion-experimento`: definir, validar, registrar y administrar `Experimento`; repositorio `Prueba`; RN09; CRUD CLI.

### Modified Capabilities

- Ninguna en `openspec/specs/`.

## Impact

Cambios permitidos: `openspec/`, `AGENTS.md`. No código, no commit. No se edita `docs/propuesta.md`, `docs/decisiones/`, `src/`, `tests/` ni otros archivos. Fuera de alcance: ejecución real PostgreSQL/MongoDB, métricas, estadística, reportes, persistencia RN08, Feature B y resto de roadmap. Feature B no se confunde con `orquestador-repeticion-validacion`. Conflictos con artifacts externos no se resuelven silenciosamente.

## Supuestos para aprobar de una vez

| Supuesto | Valor o implicación propuesta |
|---|---|
| Features | A `esqueleto-cli-config` + B `ejecucion-con-validacion`; resto hoja de ruta. |
| `Prueba` ejecutada | `Prueba` persistida/vinculada bloquea cambios y borrado. |
| Campos `Prueba` | `id`, `experimentoId`, `numRepeticion`, `fechaInicio`, `fechaFin`, `estado`, `parametros`. |
| `create` | `dueldb experiment create <experimento.yaml>`; repo asigna `id`. |
| `update` | `dueldb experiment update <id> <experimento.yaml>`; reemplazo completo, no patch. |
| `show` / `delete` | `dueldb experiment show <id>` / `dueldb experiment delete <id>`. |
| `list` | Orden estable por `id`. |
| `Experimento` id | `id`, nombre, `descripcion`, resto declarado; `id` inmutable. |
| `repeticiones` | `repeticiones=5`, valor por defecto 5 si aplica; no bajar del mínimo permitido. |
| `intervaloMuestreo` | `intervaloMuestreo=1`, 1 segundo, si aplica. |
| `umbralError` | `umbralError=0.01`, 1 %, si aplica. |
| `maxDescartes` | `maxDescartes=3`, si aplica. |

## Preguntas abiertas

No se abren preguntas sobre decisiones confirmadas. Solicita aprobación de la tabla anterior; inconsistencias previas se tratan como conflictos externos pendientes de reconciliación fuera de este change.
