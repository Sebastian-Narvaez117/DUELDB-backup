# Design

## Context

Repo sin ejecutable; un paquete `src/dueldb`. Feature A es CRUD verificable sin motores externos. Feature B separada usará `Prueba` ejecutadas. Fuentes: `docs/propuesta.md`, `docs/decisiones/`, `openspec/`. Conflictos con artifacts externos se reportan; aquí se aplica la decisión confirmada sin editar `docs/propuesta.md` ni ADRs.

## Goals / Non-Goals

**Goals:** esqueleto; modelo YAML + Jinja2; `Experimento`, `Prueba`, `Escenario`, `LimitesRecursos`, `MotorBD`; `Experimento` CRUD; `Prueba` repo; validación estricta; `dueldb validate`; `dueldb experiment create/list/show/update/delete`; RN09; tests; Feature B roadmap. **Non-Goals:** PostgreSQL/MongoDB, ejecución real, Feature B implementada, métricas, resultados RN08, resto tesis, reestructura multi-paquete.

## Decisions

1. **D1 Un solo paquete por responsabilidad.** `src/dueldb/` con `cli`, `configuracion`, `modelo`, `modelo_generado`, `almacen`, `orquestador`, `motores`, `generador_datos`, `recolector`, `analizador`, `reportes`, `gestor_entorno`, `generador_carga`. Feature A usa `cli`, `configuracion`, `modelo`, `modelo_generado`, `almacen`. `tests/` espeja `src/`. No `specs/NNN-nombre/`. Motivo RNF05. *Alt:* paquetes por feature, no.
2. **D2 Generación automática.** `modelo/domain.yaml` + `modelo/plantillas/entidades.py.j2`, `schema.sql.j2`, `repositorio.py.j2`. Jinja2 renderiza `modelo_generado/entidades.py`, `almacen/schema.sql`, `almacen/repositorio.py`. Salida determinista; regenerar sin diff. Genera repos `Experimento`, `Prueba`. *Alt:* escribir clases/schema/repo a mano, no.
3. **D3 `Escenario`.** `nombre`, `tipo`, `clientesConcurrentes`. `nombre` identifica escenario; `nombre`, `tipo`, `clientesConcurrentes` estrictos; no `id` nuevo. `tipo`: `Literal["INGESTA","CONSULTA","MIXTO"]`. *Motivo:* corrección confirmada. *Alt:* `Enum`, no; en `pydantic` strict rechaza raw string y no es apto para YAML textual; `Literal` acepta exactamente los tres valores.
4. **D4 Validación.** `pydantic` v2 `BaseModel`, `frozen=True`, `ConfigDict(strict=True)`, `model_validate(..., strict=True)`, `Field(strict=True)`; `PyYAML` + `yaml.safe_load`; no `eval`, no coerción; no secretos; `ValidationError.errors()`; `loc` + `msg`; `campo + motivo`. `loc` renderiza `a.b.0`, `msg` no se oculta; agregar todos los errores; nested preserved. `mínimos`, `umbrales`, `repeticiones`, `motores`, `escenarios`, `limites`, rangos y `mínimo permitido repeticiones`; `motores`, `escenarios` cantidades; `limites.cpu`, `limites.ramBytes`, `limites.discoBytes`. `repeticiones=5`, `motores=2`, `escenarios=1`, `mínimo permitido repeticiones=5`, `motores==2`, `escenarios==1`, `repeticiones` mínimo; `mínimo permitido repeticiones`. Rechazar `repeticiones < min`, `motores < min`, `escenarios < min`, `limites <= 0`, campos ausentes, tipos/rangos. `mínimos`, `umbrales` configurables; no constantes; `mínimos` releídos; no valores inventados.
5. **D5 Unidades.** `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`: número en segundos; rangos si hay valor; obligatoriedad/default sigue spec. `umbralError`: fracción `0-1`; `umbralError=0.01` = 1 %; no `umbralError=1%`. `cpu`: núcleos. `ramBytes`, `discoBytes`: enteros bytes. `ramBytes`, `discoBytes`, `semilla`, `repeticiones`, `clientesConcurrentes` sin coerción. `intervaloMuestreo=1`, `maxDescartes=3`, `repeticiones=5`, `umbralError=0.01`, `maxDescartes`, `mínimos`, `umbrales`, `umbralError`, `intervaloMuestreo`, `repeticiones`, `maxDescartes`. No se reescribe `docs/propuesta.md`; conflicto externo pendiente.
6. **D6 SQLite + repo.** SQLite local; FK `ON DELETE RESTRICT`; tablas `experimentos`, `pruebas`. `experimentos.id INTEGER PK`; `experimentos.datos` JSON validado sin `id`. `pruebas.id INTEGER PK`; `pruebas.experimento_id`; `pruebas.datos`. `Prueba` vinculada por `experimentoId`. `id` `Experimento` asignado; no cambia. `Prueba`. `CREATE`, `READ`, `UPDATE`, `DELETE` para `Experimento`; repo CRUD `Experimento`/`Prueba`.
7. **D7 RN09.** Condición `EXISTS prueba ejecutada vinculada`. Bloquea `update` y `delete`, no `create/list/show`. Si `EXISTS(pruebas.experimento_id = id)`, `campo + motivo`, no cambios. Si no `Prueba`, update full revalidado; delete permite borrar. `create` no relaciona `Prueba`. Checks + persistencia en transacción; triggers `BEFORE UPDATE` / `BEFORE DELETE` como defensa SQLite; app checks produce `campo + motivo`. Un `Prueba` persistido creado por Feature B activa. *Motivo:* RN09.
8. **D8 CLI.** `click`; `dueldb`. `validate` + `experiment`. `create <experimento.yaml>`, `list`, `show <id>`, `update <id> <experimento.yaml>`, `delete <id>`. `create`/`update` usan `yaml.safe_load`. `update` replacement completo. `list` estable por `id`. Errores no registra/persiste; no traceback; `stderr`/`stdout` consistente; `id` inexistente/RN09/inválido no-cero; `list` no registra. Secretos/credenciales por env si alguna capa los necesita; no en YAML/código. `dueldb validate` no requiere DB/Docker.
9. **D9 Orden.** `openspec/config.yaml`: A `esqueleto-cli-config`, B `ejecucion-con-validacion`; B motor simulado + Orquestador + RN05 + RN06. Resto `docs/propuesta` hoja de ruta; no renumerar IDs. `RN01-RN08` siguen; **RN09** nuevo confirmado.

## Risks / Trade-offs

- Conflictos con `docs/propuesta.md`/ADRs previos no editados → registrar conflicto; no resolver silenciosamente.
- Schema `Escenario` reducido → features futuras piden extensión, no se incluye.
- Unidades confirmadas `0-1`, segundos, bytes, núcleos → tests rechazan notación ambigua.
- JSON dentro SQLite reduce normalización pero mantiene modelo simple; FK + app checks RN09.
- Concurrencia → transacción; no se promete multi-usuario.
- `Prueba` mínima propuesta → requiere aprobación en `proposal.md`.

## Migration Plan

No migración. Implementación posterior empieza por tests en validación/CRUD; regenera modelo; `pytest`; `openspec validate esqueleto-cli-config --strict`. No commit.
