# configuracion-experimento Specification

## Purpose

Definir, validar, registrar y administrar experimentos reproducibles con CRUD básico; no inventar requisitos ni valores. [CU-01, RF01, RNF04]

## Requirements

### Requirement: Proyecto base con código generado
El sistema SHALL crear un solo paquete `dueldb`, por responsabilidad, con `tests/`, ejemplos, CLI. Un modelo declarativo SHALL generar entidades estrictas, esquema persistente y repositorios CRUD `Experimento`, `Prueba`. Regenerar sin cambios SHALL ser idéntico. [RF01, RNF04, RNF05; Feature A]

#### Scenario: Código generado reproducible
- **WHEN** se regenera con modelo inalterado
- **THEN** entidades, esquema, repositorios son idénticos; `Experimento`, `Prueba` tienen CRUD

### Requirement: Definir experimento declarativo
El sistema SHALL permitir `Experimento` con `id`, `nombre`, `descripcion`, `motores`, `escenarios`, `semilla`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `repeticiones`, `limites`, `umbralError`, `maxDescartes`, `mínimos`, `umbrales`. `Escenario`: `nombre`, `tipo`, `clientesConcurrentes`. `tipo` permite INGESTA, CONSULTA, MIXTO. `limites`: `cpu`, `ramBytes`, `discoBytes`. No se inventan valores. [CU-01 p.1, RF01, RNF04; RN03, RNF01; ADR-005]

#### Scenario: Experimento válido y `Escenario` reducido
- **WHEN** se proveen campos válidos
- **THEN** se conservan `nombre`, `tipo`, `clientesConcurrentes`; no se inventan valores ni campos no pedidos

### Requirement: Validación estricta con `campo + motivo`
El sistema SHALL validar tipo, estructura, `campo obligatorio ausente`, `mínimos`, `umbrales`, `rango`, `repeticiones`, `motores`, `escenarios`, `limites`, `semilla`, `nombre`, `tipo`, `clientesConcurrentes`, duraciones, `umbralError`, `maxDescartes`. No se coerciona ni inventan valores. Cada error indica **campo + motivo**; `loc` + `msg`; todos los errores se agregan. Rechazo + permitir corregir; no registrar si inválido. [CU-01 p.2 + 2a, RF01, RNF04]

#### Scenario: Rechazo corregible sin coerción
- **WHEN** hay tipo/rango inválido, `campo obligatorio ausente`, `tipo`, `mínimos`, `umbrales`, `repeticiones`, `motores`, `escenarios`, `limites`, `umbralError`, `maxDescartes`, `semilla`, `nombre`, `clientesConcurrentes`, duraciones no válidas
- **THEN** `campo + motivo`; no rellena, no transforma, no registra; corregir permite reintentar

### Requirement: Mínimos, rangos, umbrales y unidades
SHALL leer `mínimos`, `umbrales`, override válido; rechazar `repeticiones < min`, `motores < min`, `escenarios < min`, `limites <= 0`. `repeticiones=5`, `motores=2`, `escenarios=1`, `mínimo permitido repeticiones=5`, `límites positivos`. `repeticiones` por defecto `5`. [CU-01 p.2, RN01, RN04, RN05, RN06, D8]

Unidades `cpu` núcleos; `ramBytes`, `discoBytes` int bytes; duraciones s; `umbralError` 0-1; `umbralError=0.01`=1%. `duracionWarmup`, `duracionMedicion`, `timeoutOperacion` obligatorios.

#### Scenario: Mínimos, rangos, `umbralError`
- **WHEN** `motores`, `escenarios`, `repeticiones`, `limites`, `mínimos`, `umbrales`, `umbralError`, `cpu`, `ramBytes`, `discoBytes`, `intervaloMuestreo`, `maxDescartes`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `repeticiones` se prueban en límites
- **THEN** se acepta `motores==2`, `escenarios==1`, `repeticiones=5`, `umbralError=0.01`, `intervaloMuestreo=1`, `maxDescartes=3`, `motores` con 2, `escenarios` con 1; se rechaza `motores` con menos de dos, `escenarios` con 0, `repeticiones` por debajo del `mínimo permitido repeticiones`, `limites <= 0`, `umbralError=1%`, `umbralError=1.1`, `umbralError=-0.1`

### Requirement: CLI `dueldb validate`, `dueldb experiment` CRUD
El sistema SHALL exponer `dueldb validate <experimento.yaml>`. Valida y muestra el plan, sin persistir; `motores × escenarios × repeticiones`, conteo M×E×R; no ejecuta ni incluye descartadas. CLI `dueldb experiment create`, `list`, `show`, `update`, `delete`. `create`, `update` reciben `<experimento.yaml>`. `id` inexistente rechaza; `id` inmutable. `update` reemplaza + revalida; `delete` elimina. Invalidación no registra/no altera original. Errores `campo + motivo`. [CU-01, RF01, RNF04, RNF08]

#### Scenario: CLI `validate`, `experiment`
- **WHEN** `dueldb validate <experimento.yaml>`, `create`, `list`, `show`, `update`, `delete`, `dueldb experiment create`, `dueldb experiment list`, `dueldb experiment show`, `dueldb experiment update`, `dueldb experiment delete`
- **THEN** válido valida y muestra el plan, sin persistir; muestra, lista, actualiza o elimina; inválido rechaza `campo + motivo`; `id`, parámetros, `list`, `show` reflejan persistencia

### Requirement: RN09 experimentos con pruebas ejecutadas son inmutables
El sistema SHALL impedir `update`, `delete` de `Experimento` si existe al menos un `Prueba` ejecutada vinculada. No se modifica ningún campo ni se elimina; `Prueba`, `Experimento` permanecen. Error `campo + motivo`. `create`, `list`, `show` no bloqueados. Sin `Prueba`, `update`, `delete` permitidos. [RN09; CU-01; RNF04]

#### Scenario: `update` bloqueado
- **WHEN** `Experimento` tiene `Prueba` ejecutada y se solicita `update`
- **THEN** `Experimento`, `Prueba` permanecen idénticos

#### Scenario: `delete` bloqueado
- **WHEN** `Experimento` tiene `Prueba` ejecutada y se solicita `delete`
- **THEN** no se elimina `Experimento`, `Prueba`

#### Scenario: Sin pruebas ejecutadas
- **WHEN** `Experimento` no tiene `Prueba`
- **THEN** `update`, `delete` pueden realizarse

#### Scenario: Condición condicional Feature B
- **WHEN** Feature B crea `Prueba` ejecutada vinculada
- **THEN** RN09 bloquea `update`, `delete`; ejecución pertenece a Feature B
