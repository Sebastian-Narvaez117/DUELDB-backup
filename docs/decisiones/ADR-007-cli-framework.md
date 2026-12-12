# ADR-007: Framework de CLI

## Estado

Aceptada

## Fecha

2026-12-09

## Relacionado

CU-01; RF01; RNF04; RNF05; RNF08; D4/D8; ADR-008.

## Contexto

CU-01 requiere definir un experimento, validarlo, registrarlo y mostrar el plan, con `campo + motivo` cuando hay errores y posibilidad de corregirlos. RF01 define el experimento; RNF04 pide configuración YAML y CLI; RNF05 pide extender motores o escenarios sin tocar el núcleo; RNF08 exige secretos fuera del código y del YAML versionado, con credenciales en variables de entorno.

El diseño D4/D8 separa la interfaz común de los motores de la validación de configuración. El paquete se llama `dueldb`. El proyecto usa Python 3.12+, `pyproject.toml`, `src/dueldb`, `tests/` y YAML declarativo; no se inventan requisitos ni credenciales.

## Decisión

Se usa **`click`** como framework de CLI. La dependencia, como las demás, se fija con versión exacta `==` en `pyproject.toml` más lockfile cuando el empaquetado lo permita; no se inventa un número de versión. Se registra el punto de entrada **`dueldb`** y el subcomando **`validate`**. La invocación con archivo es **`dueldb validate <experimento.yaml>`**; `dueldb validate` también nombra el subcomando. No se añaden comandos, opciones, aliases ni comportamientos no pedidos.

`click` se ocupa del parsing de la línea de comandos, ayuda, subcomandos, argumentos y salida. No convierte tipos por anotaciones ni reemplaza la validación estricta de ADR-008. `<experimento.yaml>` se lee con `PyYAML` + `yaml.safe_load`, sin `eval`, sin YAML tags ni secretos. No se acopla la CLI a PostgreSQL, MongoDB ni adaptadores concretos. Agregar un motor o escenario se hace implementando la interfaz común sin modificar el núcleo, no cambiando `click`.

Los errores de configuración se presentan como **`campo + motivo`**, con `loc` + `msg`, sin valores inventados ni traceback. `dueldb validate` valida y muestra el plan motor × escenario × repetición SIN persistir; el registro lo hace `dueldb experiment create`; uno inválido no se registra. El flujo CU-01 2a permite corregir y reintentar. La salida válida y los errores usan `stderr` / `stdout` de forma consistente. Validar no requiere DB ni Docker.

## Alternativas descartadas

| Opción | Motivo por el que se descarta |
|---|---|
| `argparse` | Obliga a más código manual y produce una composición de subcomandos, ayuda y errores más verbosa; `click` cubre el contrato sin reimplementar un parser. |
| `Typer` | Está construido sobre `click` y añade conversión por anotaciones de tipo, que choca con la validación sin coerción de ADR-008. |

## Consecuencias

Se añade `click`, pero la CLI permanece independiente de los motores evaluados. La reproducibilidad mejora con versiones exactas `==` y lockfile, sin relajar RNF01/RN03. Los mensajes de error siguen siendo verificables como `campo + motivo`. La implementación concreta, la selección de versión y el cableado con `configuracion`, `PyYAML`, `pydantic` y `tests/` no se deciden en este documento. No se modifica `docs/propuesta.md`, ADR-001…006 ni código.
