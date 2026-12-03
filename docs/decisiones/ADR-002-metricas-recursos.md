# ADR-002: Métricas de recursos en el modelo — `MuestraRecurso` + agregados en `Resultado`, tamaños int64 bytes

- **Estado:** Aceptada
- **Fecha:** 2026-12-02
- **Decisión:** D2
- **Relacionado:** RN07, RF08, RN08, RNF02, RNF07, sección 7 punto 2 de `docs/propuesta.md`

## Contexto

RN07/RF08 exigen medir, en cada prueba, **CPU, RAM, E/S de disco y tamaño de almacenamiento**, pero la clase `Resultado` (§4.1) solo modela `throughput`, `latenciaP50/95/99` y `tamanioAlmacenamiento`, y la sección 7 señala que **falta definir dónde se guardan** las métricas de recursos. Hay además inconsistencias concretas no listadas: `Resultado.tamanioAlmacenamiento` está tipado **`byte`** (1 byte) y `Dataset.tamanio` es `long` sin unidad. La separación declarada en §4.6 es "throughput/latencia medidos en el cliente; CPU/RAM/E/S en el contenedor" (monitoreo separado de la carga), pero el modelo no la refleja.

## Decisión

- **Nueva clase `MuestraRecurso`**, hija de `Prueba` por **composición** (`Prueba "1" *-- "*" MuestraRecurso`), con serie temporal de muestras; se conservan las muestras crudas (RN08).
  - Atributos: `id`, `instante` (**reloj monotónico, ns**), `cpuPct`, `ramBytes` (**working set, sin page cache**), `ioLecturaBytes`, `ioEscrituraBytes`.
  - Los **contadores se restan contra un baseline** tomado al iniciar la ventana de medición; se resta el ruido previo (warm-up, carga inicial).
  - **Intervalo de muestreo configurable por experimento**, por defecto **1 s**; sincronizado con la ventana de medición (BPMN P1/P2, §5.3).
- **`Resultado` guarda agregados**: `cpuMedia`, `cpuMax`, `ramMax`, `ioLecturaTotal`, `ioEscrituraTotal`, además de `throughput`, `latenciaP50/95/99`, `tamanioAlmacenamiento`, `n`.
- **`tamanioAlmacenamiento` pasa de `byte` a `int64` en bytes.** **Incluye datos e índices**; se mide **al final de la carga, tras checkpoint** (y, en PostgreSQL, tras el `ANALYZE`/`VACUUM` del procedimiento estándar; ver ADR-006). Semántica de lo no comparable se documenta (RN02).
- **`Dataset.tamanio` también en bytes (`int64`).**
- **CPU:** porcentaje (1 core = 100 %) vs total a documentar; se reporta además **throttling** si está disponible; no se lista como campo obligatorio por RN07 pero no se oculta. (No inventa requisitos nuevos: los campos obligatorios son los de D2.)
- **RAM:** working set sin page cache; no se confunde con usage total.
- **E/S:** bytes leídos/escritos acumulados (contador), restado contra baseline; IOPS no es campo obligatorio pero los bytes crudos lo permiten.
- **Semántica de métrica** (unidades, reset, cgroups v2, ADR-001) se documenta; `MuestraRecurso` es independiente del motor evaluado (RNF08; §4.6 almacén independiente).

## Alternativas descartadas

| Opción | Ventajas | Desventajas | Por qué se descarta |
|---|---|---|---|
| B. Añadir campos a `Resultado` (`cpuAvg`, `memMax`, `discoLectura`, `discoEscritura`, …) | Simple; una fila por prueba | Pierde serie temporal cruda (RN08); explosión de campos; peor reproducibilidad | Se elige entidad `MuestraRecurso` + agregados en `Resultado` |
| C. Artefacto externo por prueba (CSV/JSON) referenciado desde `Resultado` | Almacén ligero | Dos lugares; consultas difíciles; atomicidad | Entidad en el mismo almacén |
| (original `byte tamanioAlmacenamiento`) | — | 1 byte; unidades indefinidas | int64 bytes |
| Solo `Resultado` sin separar `throughput/latencia` | — | Rompe §4.6 monitoreo separado | `MuestraRecurso` separada |

## Consecuencias

- §4.1 diagrama de clases: añadir `MuestraRecurso`, `LimitesRecursos`, campos; `tamanioAlmacenamiento` int64; §4.2 tablas actualizadas; `ResultadoConsolidado` recibe `metrica`/`nivelConfianza` por ADR-003 + D9.
- RNF07 (overhead ≤5 % CPU) y RNF02 (límites verificables) quedan medibles porque hay serie temporal + verificación de cgroups.
- RN08 raw: `MuestraRecurso` + `Resultado` crudo por operación; el **almacén de resultados** (SQLite/CSV/DB separada, append-only) se decide en `002-almacen-resultados`, no por este ADR.
