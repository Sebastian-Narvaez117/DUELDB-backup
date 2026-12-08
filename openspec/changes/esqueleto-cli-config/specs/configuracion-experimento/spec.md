# Spec Delta

## Purpose

Permite al investigador definir, validar y planificar un experimento reproducible de forma declarativa, sin inventar requisitos ni fijar umbrales como constantes (CU-01, RF01, RNF04).

## ADDED Requirements

### Requirement: Definir experimento declarativo
El sistema SHALL permitir definir un experimento en YAML con `escenarios`, `motores`, `semilla`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `repeticiones`, `limites` (cpu, ramBytes, discoBytes) y umbrales de validez; cada escenario tiene `tipo` INGESTA, CONSULTA o MIXTO, `clientesConcurrentes`, `mezcla` y `tamanioLote`. [CU-01 p.1, RF01, RNF04; modelo §4.1; ADR-005]

#### Scenario: Experimento válido se acepta
- **WHEN** el investigador provee YAML válido con todos los campos
- **THEN** el sistema crea el experimento con esos valores sin error

#### Scenario: Semilla registrada
- **WHEN** se define `semilla`
- **THEN** el sistema la exige como entero y la conserva como parámetro reproducible [RN03, RNF01]

### Requirement: Validación de estructura y rangos
El sistema SHALL validar estructura y rangos; ante configuración inválida indicar el **campo** y el **motivo**, no registrar el experimento y permitir corregir (flujo alternativo 2a). [CU-01 p.2 + 2a, RNF04]

#### Scenario: Campo inválido
- **WHEN** un campo tiene tipo o rango inválido
- **THEN** el error identifica el campo y el motivo [RNF04]

#### Scenario: Campo obligatorio ausente
- **WHEN** falta un campo obligatorio
- **THEN** el error indica el campo faltante y el motivo; no se registra

#### Scenario: Tipo de escenario inválido
- **WHEN** `tipo` no es INGESTA, CONSULTA ni MIXTO
- **THEN** se rechaza con campo y motivo [ADR-005]

### Requirement: Mínimos configurables
El sistema SHALL validar contra **mínimos configurables**; los mínimos del sistema son `repeticiones=5`, `escenarios=1`, `motores=2`, límites positivos; el **mínimo permitido de repeticiones es 5**; por defecto 5; los mínimos se re-leen de la configuración, no están fijados en el texto. [CU-01 p.2, RN05, D8; §2.1]

#### Scenario: Repeticiones por debajo del mínimo
- **WHEN** `repeticiones` < mínimo permitido (5)
- **THEN** se rechaza con campo y motivo

#### Scenario: Un solo escenario
- **WHEN** `escenarios` tiene 1 elemento
- **THEN** se acepta [CU-01 p.2]

#### Scenario: Menos de dos motores
- **WHEN** `motores` tiene menos de 2
- **THEN** se rechaza con campo y motivo [CU-01 p.2]

#### Scenario: Límites no positivos
- **WHEN** `limites` (cpu, ramBytes, discoBytes) son 0 o negativos
- **THEN** se rechaza con campo y motivo [RN01]

### Requirement: Umbrales como parámetros, no constantes
El sistema SHALL expresar todo umbral numérico (`repeticiones`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `umbralError`, `maxDescartes`, mínimos) como parámetro configurable con valor por defecto, nunca como constante fija; por defecto `umbralError=1%`, `maxDescartes=3`, `repeticiones=5`. [RN04, RN05, RN06, CU-01; regla openspec `specs`; AGENTS]

#### Scenario: Umbrales omitidos usan default
- **WHEN** el investigador omite un umbral
- **THEN** se aplica el valor por defecto declarado [RN04, RN05, RN06]

#### Scenario: Umbral sobreescrito
- **WHEN** el investigador fija un umbral válido
- **THEN** se usa el valor provisto, no una constante

### Requirement: Registrar experimento
El sistema SHALL registrar el experimento validado. [CU-01 p.3]

#### Scenario: Registro
- **WHEN** el experimento es válido
- **THEN** queda registrado; los parámetros declarados se conservan [RNF04; persistencia RN08 pertenece a `almacen-resultados`]

### Requirement: Plan de pruebas
El sistema SHALL generar un plan de pruebas motor × escenario × repetición. [CU-01 p.4, RN05]

#### Scenario: Número de pruebas
- **WHEN** hay M motores, E escenarios y R repeticiones
- **THEN** el plan tiene M×E×R pruebas

#### Scenario: Repeticiones no incluyen descartadas
- **WHEN** se construye el plan
- **THEN** las repeticiones listadas son válidas previstas; las descartadas no cuentan [RN05; ejecución/descarte RN06 pertenece a `orquestador-repeticion-validacion`]
