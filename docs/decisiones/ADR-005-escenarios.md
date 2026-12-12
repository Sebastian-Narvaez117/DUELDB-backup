# ADR-005: Escenarios — presets INGESTA/CONSULTA/MIXTO configurables en YAML, carga closed-loop en el MVP

- **Estado:** Aceptada
- **Fecha:** 2026-12-02
- **Decisión:** D5
- **Relacionado:** RF01, RF06, RNF05, Tipo {INGESTA, CONSULTA, MIXTO}, CU-01, CU-05, sección 1.4, sección 7 punto 5 de `docs/propuesta.md`

## Contexto

La sección 7 señala que falta detallar el **mix de operaciones**, **tamaño de lote**, **tipos de consulta** (por campo, por rango, por contenido JSON) y **esquema del evento sintético**. El enum `Tipo` {INGESTA, CONSULTA, MIXTO} existe pero no hay detalle. §1.4 MVP dice **2-3 escenarios**; CU-01 valida al menos 1. Tampoco se fija si la carga es **closed-loop** (N clientes que esperan respuesta antes de reenviar; `multiprocessing` + psycopg + PyMongo) u **open-loop** a tasa fija, ni duración vs nº de operaciones. Hay riesgo de **coordinated omission**. RNF05 exige agregar escenario sin tocar núcleo.

## Decisión

- **Presets configurables en YAML** (RNF05): **INGESTA**, **CONSULTA**, **MIXTO**. No se adopta YCSB tal cual; se toma como referencia [7]. MVP: **2-3 escenarios** (§1.4); el **validador acepta 1 o más** (D8).
- **Escenario** (modelo §4.1, D9) del MVP tiene solo `nombre`, `tipo` y `clientesConcurrentes`; `mezcla` y `tamanioLote` se difieren al change de escenarios. El resto (query set, batch, evento, etc.) se **cierra en las specs** (`spec.md` aprobado; AGENTS.md) — este ADR no inventa esos detalles.
- **Carga closed-loop en el MVP**: N clientes concurrentes (número configurable, RF06); cada cliente envía la siguiente operación al recibir la respuesta de la anterior; `multiprocessing` (psycopg + PyMongo).
- **Limitación declarada: closed-loop NO corrige coordinated omission.** Si el motor se atasca, el cliente deja de enviar y la latencia se **subestima**; throughput baja a la vez; no se disimula. Esto es **asimétrico** entre motores posibles. Se reporta **achieved rate** + latencia; **open-loop a tasa fija queda como trabajo futuro** y se nota. No se afirma que el MVP mida "latencia bajo carga ofrecida constante".
- **Detalles diferidos explícitamente** (no se resuelven aquí):
  - **spec 004 (`004-generador-datos`):** esquema del evento sintético; campos fijos + payload JSON; claves extra; sparse/null; tipos; tamaño; anidamiento; orden; PRNG; timestamps sintéticos; hash; verificación de carga.
  - **spec 005 (`005-interfaz-motores-ingesta`):** modelo de concurrencia; conexión por cliente vs pool; persistencia; psycopg sync/async vs PyMongo sync; ¿conexión dentro de ventana?; **timeout por operación**; **duración de medición vs nº de ops**; **qué se mide en INGESTA**; retry; atomicidad de batch.
  - **spec 008 (`008-escenarios-consulta-mixto`):** **query set** (igualdad sobre campo indexado; rango numérico/temporal; contención/match en JSON; orden; limit); **mix** para MIXTO; **equivalencia de resultados**; read/write concerns; collation; null vs missing; numérico; índices por query (ADR-006).

## Alternativas descartadas

| Opción | Ventajas | Desventajas | Por qué se descarta |
|---|---|---|---|
| A. Conjunto canónico fijo (sin config) | Comparable; simple | Números arbitrarios; no cubre caso | Se elige B con presets A |
| B. Descriptores configurables + presets | RNF05; flexible; reproducible RN08 | Más trabajo; validar escenario | **Elegida** |
| C. YCSB A–F tal cual | Estándar externo | Semántica no 1:1 con evento JSON; dependencia | Referencia, no adopción |
| Open-loop a tasa fija (MVP) | Sin coordinated omission; latencia vs ofrecida | Complejidad; requiere scheduling; no pedido | Declarar limitación; futuro |
| Hardcodear 2-3 escenarios / rechazar 1 | — | Rompe validador D8 + §1.4 | 1+ acepta; MVP 2-3 |

## Consecuencias

- §1.4 aclara 2-3 MVP + validador ≥1; §4.1 `Escenario` añade campos; §7 punto 5 RESUELTO → este ADR + specs 004/005/008.
- Se documenta **coordinated omission** como limitación del MVP (no se corrige silenciosamente; RNF01/RN08 honestidad).
- RN02 equivalencia por query se detalla en ADR-006 + spec 008.
