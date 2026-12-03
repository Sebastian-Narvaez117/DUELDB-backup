# ADR-003: Estadísticos — lista unificada, IC95 t de Student sobre la media, percentiles con pooling, repeticiones mínimo 5

- **Estado:** Aceptada
- **Fecha:** 2026-12-02
- **Decisión:** D3
- **Relacionado:** RN05, RF07, RF10, CU-09, CU-10, CU-01, RNF01, sección 7 punto 3 de `docs/propuesta.md`

## Contexto

RN05 habla de "**mediana, percentiles e intervalo de confianza**"; RF10 de "**media, mediana, desviación e intervalo de confianza**"; CU-10 repite "media, mediana, desviación e intervalo de confianza". La sección 7 pide **unificar la lista y el método del intervalo** (p. ej. t de Student, bootstrap). Hay además ambigüedad no listada sobre **pooling** de percentiles (todas las muestras vs promedio de percentiles por cliente; promediar p99 por cliente es estadísticamente inválido), sobre el **método de percentil**, y sobre la relación entre RN05 "al menos 5" y la nota de §2.1 "umbrales configurables por experimento" + `AGENTS.md` "nunca constantes fijas" + CU-01 "al menos 5 repeticiones" hardcodeado. Latencias son de **cola pesada**; con **n=5** repeticiones el IC es débil.

## Decisión

**Lista estadística unificada (RN05 = RF10 = CU-10 = CU-09), por métrica, sobre repeticiones válidas (las descartadas/fallidas no cuentan):**

`media`, `mediana`, `desviación estándar muestral` (n-1), `IC95`, `mínimo`, `máximo`, `n`.

**IC95:** **t de Student sobre la media**. **Para la mediana se reportan mínimo y máximo, sin IC.** `nivelConfianza` = 0.95 (campo `ResultadoConsolidado.nivelConfianza`); `metrica` indica qué se consolida (campo `ResultadoConsolidado.metrica`, D9). Bootstrap semillado queda como alternativa registrada, no como método único.

**Percentiles (RF07, por prueba):** `p50/p95/p99` calculados sobre **todas las muestras de todos los clientes juntas (pooling)**, **nunca promediando percentiles por cliente**; **método: interpolación lineal (`numpy` por defecto, tipo-7)**; muestras crudas por operación guardadas (RN08) para recalcular. **La consolidación aplica la lista unificada a cada percentil entre repeticiones válidas** (p. ej. media/mediana/IC95 del p99 entre repeticiones), y también a `throughput`, `tamanioAlmacenamiento`, `cpuMedia`, `cpuMax`, `ramMax`, `ioLecturaTotal`, `ioEscrituraTotal`, etc.

**Repeticiones:** mínimo permitido **5**, valor por defecto **5**, configurable por experimento; RN05 "al menos 5" = "por defecto 5, configurable, nunca menos de 5". **PENDIENTE de validar con el director de tesis** si el valor por defecto sube a **10** (también recomendado por §6.2 "corridas piloto"). CU-01 valida contra mínimos configurables sin hardcodear (D8).

**Cualquier RNG del analizador** (p. ej. si se añade bootstrap) usa la **semilla del experimento** (RNF01).

## Alternativas descartadas

| Opción | Ventajas | Desventajas | Por qué se descarta |
|---|---|---|---|
| A. Lista + **IC95 t de Student** | Simple; estándar con n pequeño; pocas dependencias | Asume normalidad; débil con n=5; cola pesada; IC de mediana no sale | **Elegida** para la media; no para la mediana |
| B. Lista + **bootstrap** (10k, semilla) | Sin normalidad; media/mediana; reproducible con semilla | Con n=5 resampling grueso; IC de mediana n=5 frágil; más complejo | Registrada como alternativa; no método único |
| C. Ambos (t + bootstrap) | Robustez + comparabilidad | No es "método único" | Solo se reporta t; bootstrap documentado |
| Percentiles promediados por cliente | Simple | Estadísticamente inválido | Pooling |
| n=5 fijo | Simple | Viola configurabilidad RN05/AGENTS | mínimo 5 + default 5 configurable |

## Consecuencias

- RN05, RF10, CU-10 se reescriben con la lista unificada; se aclara "percentiles"; CU-01 se corrige (D8).
- `ResultadoConsolidado`: añadir `metrica`, `nivelConfianza`, `minimo`, `maximo`, `n`, mantener `media/mediana/desviacion/intervaloConfianza` (D9).
- Recomendación §6.2 (validar n con el director) se enlaza; **pendiente** confirmar default 5 vs 10.
