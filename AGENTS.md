# DuelDB — Instrucciones para el agente

## Qué es este proyecto
DuelDB es un banco de pruebas automatizado y reproducible que compara PostgreSQL (JSONB) y MongoDB en ingesta y consulta concurrente de eventos semiestructurados. Es el proyecto de tesis de Sebastian (UNL, Computación). El rigor experimental importa más que la velocidad de desarrollo.

## Fuente de verdad
- `docs/propuesta.md`: requisitos (RF, RNF), reglas de negocio (RN), casos de uso (CU), modelo, arquitectura y BPMN. **Léelo antes de proponer cualquier cambio.**
- `docs/decisiones/`: ADRs con decisiones tomadas. Si contradicen la propuesta, gana el ADR más reciente.
- `specs/NNN-nombre/`: una carpeta por funcionalidad con `spec.md`, `plan.md` y `tasks.md`.

## Metodología: Spec-Driven Development
Orden obligatorio por funcionalidad:
1. **Spec**: qué y por qué, con criterios de aceptación verificables, enlazada a IDs (RF/RN/CU).
2. **Plan**: cómo (módulos, interfaces, decisiones técnicas, riesgos).
3. **Tasks**: lista pequeña y ordenada; cada tarea cabe en un commit.
4. **Implement**: una tarea a la vez; primero la prueba (TDD) cuando haya lógica verificable.
5. **Verify**: ejecutar pruebas y revisar contra los criterios de aceptación de la spec.

No escribas código de una funcionalidad si su `spec.md` no está aprobada por Sebastian.

## Reglas
- No inventes requisitos. Si algo es ambiguo o falta, pregunta o anótalo como punto abierto; no lo resuelvas en silencio.
- Cada módulo, función pública y prueba referencia el ID que implementa (p. ej. `# RN06`, `# RF09`).
- Las reglas de negocio (RN01–RN08) son restricciones del experimento, no sugerencias. Los umbrales (5 repeticiones, 1 % de error, 3 descartes) son configurables por experimento, nunca constantes fijas.
- Equidad entre motores: cualquier diferencia de configuración entre PostgreSQL y MongoDB se documenta (RN02).
- Reproducibilidad: toda aleatoriedad usa la semilla del experimento (RN03, RNF01).
- Credenciales solo por variables de entorno (RNF08). Nunca en código ni en YAML versionado.
- Agregar un motor o escenario se hace implementando una interfaz, sin tocar el núcleo (RNF05).
- Cambios pequeños y revisables. Después de cada tarea: resumen breve, qué pruebas corriste y qué falta.

## Stack (según el diagrama de despliegue)
- Python 3.12+, empaquetado con `pyproject.toml`
- Datos: `random` / NumPy · Carga: `psycopg`, `PyMongo`, `multiprocessing`
- Métricas: SDK de Docker para Python · Estadística: pandas, NumPy
- Reportes: Jinja2 (HTML, PDF, CSV) · Config: YAML · CLI
- Entorno: Docker Compose sobre Linux x86-64
- Pruebas: pytest

## Estructura del repositorio
```
src/dueldb/
  orquestador/   gestor_entorno/   generador_datos/   generador_carga/
  recolector/    analizador/       reportes/          almacen/
  motores/       (interfaz común "Ingesta y consulta" + postgres.py + mongo.py)
  cli.py
tests/           (espeja src/; unitarias primero, integración con Docker después)
experiments/     (YAML de experimentos)
results/         (salida de corridas; ignorada por git)
docker/          (compose y Dockerfiles)
```

## Orden de construcción del MVP
1. Esqueleto del proyecto, CLI y validación de configuración YAML (CU-01, RF01, RNF04)
2. Gestor de entorno con límites idénticos (RF02, RF03)
3. Generador de datos con semilla y hash (RF04, RNF01)
4. Interfaz de motores + un escenario de ingesta (RF06, RF07)
5. Orquestador con warm-up, validación y repetición (RF05, RF09, RF11)
6. Recolector de métricas (RF08)
7. Escenarios de consulta y mixto
8. Analizador estadístico y reportes (RF10, RF12)
9. Consulta de históricos (RF13)

## Definición de hecho
Una tarea está hecha cuando: cumple los criterios de la spec, tiene pruebas que pasan, referencia sus IDs, y no rompe reglas RN ni RNF.

## Comandos
- `/spec <nombre>` redacta la especificación · `/plan <nombre>` el plan y las tareas
- `/implement <nombre>` ejecuta la siguiente tarea · `/verify <nombre>` revisa contra la spec
