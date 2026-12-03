# ADR-006: Durabilidad equivalente (RN02) — perfil estricto, versiones por digest de imagen

- **Estado:** Aceptada
- **Fecha:** 2026-12-02
- **Decisión:** D6
- **Relacionado:** RN02, RNF01, RNF02, RN08, RF03, B3 (BPMN), sección 7 punto 6 de `docs/propuesta.md`

## Contexto

RN02 exige motores con **durabilidad e índices equivalentes**; "las diferencias no equiparables se documentan". La sección 7 pide fijar **parámetros exactos**. El ejemplo de RN02 "GIN/B-tree frente a multikey" es **impreciso** (no son equivalentes 1:1 por query; PG tiene `jsonb_ops` vs `jsonb_path_ops`, B-tree sobre expresión, parciales; Mongo tiene multikey, sparse, etc.). Hay riesgos no listados: **read concern/write concern**, **aislamiento**, **caché interna** (PG `shared_buffers` + page cache vs Mongo WiredTiger ~50 %), **compresión** (PG TOAST pglz vs WiredTiger snappy/zstd), **autovacuum/checkpoint**, **collation**, **null vs missing**, **numérico**, **shm/memory-swap**, **storage driver/FS**, **batch atomicity**. Fijar versiones (RN08) requiere **pinnear imagen**.

## Decisión (perfil estricto equivalente, MVP)

**PostgreSQL:**
- `fsync=on`, `synchronous_commit=on`, `full_page_writes=on`. (No se relaja durabilidad.)

**MongoDB:**
- **Journaling activo**; **writeConcern `{w:1, j:true}`**; `syncPeriodSecs` por defecto; standalone (sin réplica/sharding; fuera de alcance §1.4).

**Versiones:** **pinnear versiones exactas + digest de imagen** (no tag mutable); registrar versión + digest + config completa (RN08/RNF01).

**Corregir RN02:** no decir "GIN/B-tree frente a multikey" como equivalencia; **mapeo por query** y **no equiparables documentados**.

**Mapeo PG↔Mongo (mínimo):** `synchronous_commit`/`fsync` ↔ `j` + journaling; PG `w=1`-equivalente local ↔ `writeConcern.w=1`; `full_page_writes` ↔ N/A documentado; `read committed` ↔ `readConcern=local` + `readPreference=primary` (ajustar/pinnear en spec 008); `shared_buffers`/`effective_cache_size` ↔ `wiredTigerCacheSizeGB`; PG TOAST ↔ `compressor`; `ANALYZE`/`VACUUM`/autovacuum ↔ N/A + procedimiento idéntico; `shm_size`/`memory-swap` idénticos; collation `C`/`UTF-8` ↔ `simple` (o pinnear ICU ambos) documentado.

**Aplazado explícitamente (no resuelto aquí; documentar en ADR posterior durante spec `003-gestor-entorno`, RN02):** mapeo detallado de índices por query; tamaño de caché concreto; compresión concreta; read concern para MIXTO; batch atomicity; autovacuum; checkpoint; collation concreta; todo lo **no equiparable**. Este ADR fija el **perfil**; el ADR posterior fija **números + tabla de índices + lo no equiparable**.

**Knobs configurables**; perfil relajado "por defecto del motor" se **documenta**, no se elige. **C (dos perfiles estricto+relajado) trabajo futuro.** Equidad adicional (orden de motores, page cache del host, caché interna, etc.) documentada; no se promete bit-a-bit (RNF01 reproducible dataset+config+CI, no schedule idéntico).

## Alternativas descartadas

| Opción | Ventajas | Desventajas | Por qué se descarta |
|---|---|---|---|
| B. "Por defecto del motor" + documentar | Realista | Defaults difieren por motor/versión; RN02 exige **equivalente**; pinnear igual | Se elige A; B documentado |
| C. Dos perfiles (estricto vs relajado) medidos | Muestra sensibilidad | 2× tiempo; fuera de MVP | Futuro |
| "GIN/B-tree frente a multikey" como equivalencia | Simple | No 1:1 por query | Mapeo por query |
| tag mutable (`postgres:16`) | Simple | No reproducible | digest de imagen |
| (aislamiento/consistencia/caché no pinneados) | — | Inequidad no visible | perfil + ADR posterior + documentar |

## Consecuencias

- RF03/RN02 + BPMN B3 (crear esquemas e índices equivalentes) operativos; §7 punto 6 RESUELTO → este ADR + ADR posterior spec 003.
- RN08 registra config completa + digest + versiones.
- Fairness y limitaciones adicionales (no pinneado total, page cache, etc.) documentadas; no se ocultan.
