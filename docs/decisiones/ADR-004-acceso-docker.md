# ADR-004: Acceso a Docker desde el Orquestador — contenedor + socket montado, excepción documentada a RNF08

- **Estado:** Aceptada
- **Fecha:** 2026-12-02
- **Decisión:** D4
- **Relacionado:** RNF03, RNF08, RN01, RNF07, RNF02, sección 4.4/4.5, sección 7 punto 4 de `docs/propuesta.md`

## Contexto

§4.5/Figura 4 ponen el **Orquestador en un contenedor** y §4.4 le dan la responsabilidad de crear contenedores de los motores y leer métricas vía **Docker Engine**; RNF03 exige **un solo comando** (`docker compose up`); RNF08 exige **credenciales por variables de entorno**, **sin secretos en imagen/código** y **red de contenedores aislada**. Pero el Orquestador **en contenedor que crea contenedores** necesita acceso al **socket de Docker del host**, lo que tiene **implicaciones de seguridad** (acceso efectivo a root en el host) frente a RNF08. La sección 7 pide decidir.

## Decisión

- **Orquestador corre en contenedor** con el **socket de Docker del host montado** (`/var/run/docker.sock`) para **crear/arrancar/parar/reanudar/eliminar** contenedores de motores y **leer métricas** (Docker SDK). Se elige por **simplicidad**, compatible con Figura 4 + RNF03.
- **Excepción consciente y documentada a RNF08** (este ADR): el socket es la **única** desviación; el resto de RNF08 se mantiene.
- **Mitigaciones obligatorias:**
  - **Red de contenedores aislada** (red dedicada, sin exposición a Internet; solo los puertos necesarios).
  - **Usuario no root** dentro del contenedor; acceso al socket por grupo, mínimo privilegio.
  - **Sin secretos en la imagen** ni en YAML versionado; **credenciales por variables de entorno** (RNF08).
  - **Nada sensible** (claves, resultados, sockets) sale del equipo; almacén de resultados independiente.
- Orquestador + recolector **comparten el host** con el motor medido; **no** están dentro de los límites del motor (RN01 limita solo el contenedor del motor). Se mantiene **trabajo mínimo durante la ventana de medición**, se mide el **overhead** (RNF07/ADR-002) y se registra; es **simétrico** si se hace idéntico en ambos motores (equidad RN01), pero **no** se oculta (RN08).
- **RNF02** se verifica leyendo límites aplicados (cgroups + `docker inspect`); **un solo motor activo** por prueba (RN01).

## Alternativas descartadas

| Opción | Ventajas | Desventajas | Por qué se descarta |
|---|---|---|---|
| B. Orquestador en el **host** (no contenedor) | No expone socket a un contenedor; controla ciclo de vida | Desvía de Figura 4/§4.5; "un comando" requiere wrapper; orquestador comparte CPU/RAM del host igualmente; no mejora equidad | Se prefiere mantener arquitectura documentada + mitigaciones |
| C. **Docker API por TCP + TLS mutuo** o **socket-proxy** que acote la API | Sin socket montado; API restringida; puede quedar en contenedor | Certificados; complejidad; Docker remoto; tiempo | No exigido por la tesis; mitigación compatible futura (proxy) |
| socket-proxy (variante de C/A) | Reduce superficie del socket | Pieza extra | Recomendada como mitigación opcional, no obligatoria en MVP |

## Consecuencias

- Figura 4 (despliegue) se actualiza: **socket Docker API montado**; §4.5 menciona excepción ADR-004.
- RNF08 sigue válido con **excepción ADR-004**; se documenta.
- RNF07 overhead medible (orquestador+recolector contra baseline sin monitoreo, D10).
- Soporte Linux x86-64 + Docker Engine + cgroups v2 (ADR-001).
