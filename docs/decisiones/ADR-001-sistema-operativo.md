# ADR-001: Sistema operativo — solo Linux x86-64 nativo con Docker Engine y cgroups v2

- **Estado:** Aceptada
- **Fecha:** 2026-12-02
- **Decisión:** D1
- **Relacionado:** RNF03 (compatibilidad), RNF02 (límites verificables), RNF08 (aislamiento), sección 7 punto 1 de `docs/propuesta.md`

## Contexto

RNF03 exige ejecución en **Linux x86-64 con Docker Compose, levantando el entorno con un solo comando**. La versión original de la Figura 4 rotulaba el host como "Linux Windows", y la sección 7 pedía decidir si **Windows (vía WSL2)** es soportado o solo Linux. La equidad del experimento (RN01, RNF02) depende de que los límites de CPU/RAM/disco se apliquen y verifiquen de forma idéntica en ambos motores; la semántica de **cgroups** y del **storage driver** de Docker varía entre entornos. El documento actual ya dice "Equipo anfitrión Linux"; lo que restaba era cerrar la decisión.

## Decisión

- Soporte validado únicamente en **Linux x86-64 nativo** con **Docker Engine** (no Docker Desktop) y **cgroups v2**.
- **WSL2 puede funcionar**, pero **no es soporte validado**: no se incluye en la matriz de pruebas ni se garantiza equidad de límites en ese entorno.
- Un único equipo anfitrión Linux; **Docker Compose** levanta el conjunto con un comando; red de contenedores aislada (RNF08).
- Los límites idénticos (RN01) se aplican y se **re-leen/verifican** contra cgroups v2 y `docker inspect` en cada prueba (RNF02).

## Alternativas descartadas

| Opción | Ventajas | Desventajas | Por qué se descarta |
|---|---|---|---|
| B. Linux + Windows vía WSL2 | Más usuarios; WSL2 es kernel Linux | Hay que validar 2 entornos; Docker Desktop vs Docker Engine; semántica de límites dentro de la VM de WSL2; rompe "un solo comando" reproducible; contradice RNF03 | Carga de pruebas y riesgo de no equiparar límites sin beneficio para la tesis |
| C. Linux + Windows nativo + WSL2 | Máxima cobertura | Carga de pruebas enorme; contradice RNF03; no equiparable | Incompatible con la validez del experimento |
| (original Figura 4 "Linux Windows") | — | Etiqueta inconsistente con RNF03 | Se corrige el diagrama |

## Consecuencias

- Positivas: reproducibilidad (RNF01), límites idénticos verificables (RN01/RNF02), una sola matriz de CI, alineado con RNF03 y con `AGENTS.md`.
- Negativas: quien use Windows debe usar WSL2 o una VM Linux **sin soporte validado**; no se promete paridad.
- RNF03 se reescribe explícitamente; se corrige la etiqueta de la Figura 4; se nota el alcance en §1.4.
