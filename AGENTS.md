# DuelDB

## Qué es el proyecto

DuelDB es un banco de pruebas automatizado y reproducible que compara PostgreSQL (JSONB) y MongoDB en ingesta y consulta concurrente de eventos semiestructurados. Feature A `esqueleto-cli-config`, Feature B `ejecucion-con-validacion`, resto hoja de ruta. No se inventan requisitos.

## Fuente de verdad

- `docs/propuesta.md`: requisitos, reglas, casos de uso, modelo, arquitectura y BPMN. Léelo antes de cambiar.
- `docs/decisiones/`: ADRs. Si contradicen la propuesta, gana el ADR más reciente.
- `openspec/`: changes, specs, design, tasks, contexto, reglas y decisiones vigentes.
- `RN09`: experimento con pruebas ejecutadas no se puede modificar ni eliminar.
- `Escenario`: `nombre`, `tipo`, `clientesConcurrentes`. `tipo`: INGESTA, CONSULTA, MIXTO. No `mezcla`. No `tamanioLote`.

## Estructura

- **Un solo paquete `src/dueldb`.** Módulos por responsabilidad; no multi-paquete ni `feature1`/`feature2`. Módulos Feature A; Feature B reservada.
- `tests/`, espejando `src/`. No usar `test/`. Código y tests referencian IDs. `experiments/`, `results/`, `docker/`, `docs/`, `openspec/`.
- Escenario `tipo` `Literal["INGESTA","CONSULTA","MIXTO"]`. Duraciones en segundos. `umbralError` fracción 0-1. `cpu` núcleos. `ramBytes`, `discoBytes` enteros bytes.
- Sin secretos ni credenciales en código/YAML; credenciales por variables de entorno.

## Flujo

Sigue el flujo de OpenSpec: proposal → specs → design → tasks → implement → verify; change por funcionalidad; tareas pequeñas; verificar contra spec. **No usar `specs/NNN-nombre/`.** Crear/editar artefactos OpenSpec, no archivos `spec.md`/`plan.md` fuera de `openspec/`. No crear archivos salvo autorización.

Artefactos breves, máximo una página; español; supuestos en tabla; `proposal`, `design`, `spec`, `tasks`. No contradice `openspec/config.yaml`. **No tocar `docs/propuesta.md`, `docs/decisiones/`, `src/`, `tests/`, `test/`, `docs/`, ni `specs/`,** excepto alcance explícito. Sin commit salvo petición. No renumerar IDs. No implementar sin spec aprobada. No `mezcla`, no `tamanioLote`.

Cambios pequeños; tests + validación. `openspec validate <change> --strict`. `pytest`. Tras tarea: resumen breve, pruebas, pendientes.

Feature order `openspec/config.yaml`; no contradice `docs/propuesta` en silencio; conflicto se reporta y se pide aprobación si cambia requirement. No usar herramientas/skills obsoletas. No usar `stitch`.
