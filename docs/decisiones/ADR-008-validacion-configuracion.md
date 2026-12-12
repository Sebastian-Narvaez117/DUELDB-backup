# ADR-008: Validación de configuración

## Estado

Aceptada

## Fecha

2026-12-09

## Relacionado

CU-01; RF01; RNF04; RNF05; RNF08; D4/D8; ADR-005; ADR-007.

## Contexto

CU-01 pide definir `escenarios`, `motores`, `semilla`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `repeticiones`, `limites`, umbrales y por escenario `nombre`, `tipo`, `clientesConcurrentes`. `tipo` es INGESTA, CONSULTA o MIXTO. `limites` incluye `cpu`, `ramBytes`, `discoBytes`. El paso 2 valida estructura y rango contra `mínimos`; ante configuración inválida se informa `campo + motivo`, no se registra y se permite corregir; ante configuración válida `dueldb validate` valida y muestra el plan motor × escenario × repetición SIN persistir; el registro lo hace `dueldb experiment create`. No se inventan valores.

RF01 define el experimento; RNF04 exige YAML, CLI y `campo + motivo`; RNF05 preserva extensibilidad sin modificar el núcleo; RNF08 prohíbe secretos y exige credenciales por variables de entorno. RN03/RNF01 requieren `semilla` reproducible; `semilla` es entero. RN01 relaciona `limites` con recursos positivos e idénticos. RN05 requiere repeticiones válidas; pendiente ADR-003 5→10 no se aplica.

D4 confirma `pydantic` v2 estricto sin coerción; D8 confirma mínimos configurables sin constantes ocultas. ADR-007 fija `click`, `dueldb`, `dueldb validate`, `dueldb validate <experimento.yaml>`. `<experimento.yaml>` se lee con `yaml.safe_load`; `safe_load` no reemplaza validación. No se toca `docs/propuesta.md`, ADR-001…006 ni código.

## Decisión

1. **Validación con `pydantic` v2.** `Experimento` / `Escenario` son `BaseModel` inmutables/frozen, construidos solo si la validación pasa. Se habilita **`ConfigDict(strict=True)`**, se usa **`model_validate(..., strict=True)`** y se declara **`Field(strict=True)`** en campos que requieren estrictez por campo. La entrada proveniente de `yaml.safe_load` se valida sin valores inventados. No se rebaja con `Field(strict=False)`.
2. **Sin coerción de tipos.** No se convierte `"1"`, `1.0`, `true`, `null`, lista, mapa ni otro tipo al tipo esperado. No se aplica `int`, `float`, `str`, `bool`, `list`, `dict`, `eval`, normalización silenciosa ni relleno. Tipo incorrecto, estructura incorrecta, rango incorrecto, `tipo` inválido, campo inválido o **campo obligatorio ausente** produce `ValidationError` o error `campo + motivo`. `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `repeticiones`, `umbralError`, `maxDescartes`, `mínimos`, `umbrales`, `motores`, `escenarios`, `limites`, `semilla`, `nombre`, `tipo`, `clientesConcurrentes` se validan sin coerción.
3. **`ValidationError`, `errors()`, `loc`, `msg`.** Se captura `ValidationError` y se usa `errors()`; **se agregan todos los errores**. Cada error contiene `loc` + `msg`. `loc` es ruta de campo; `msg` es motivo. `loc` se renderiza como `campo`, `campo.subcampo`, `escenarios.0.tipo`, `limites.cpu`, etc.; `msg` no se oculta. La salida canónica es **`campo + motivo`**. `type`, `input`, `ctx`, `url`, `title` pueden incluirse, pero no reemplazan `loc` + `msg`. Errores anidados conservan ruta punto. No hay `stack`; no hay traceback; no se filtran secretos.
4. **Rechazo, permitir corregir, no registrar si inválido.** Configuración inválida: **rechazo** + `campo + motivo`. **No registrar si inválido**; no experimento parcial; no prueba incompleta. **Permitir corregir** el YAML y reintentar. CU-01 2a vuelve al paso 1. `dueldb validate <experimento.yaml>` con YAML corregido y válido valida y muestra el plan SIN persistir; el registro lo hace `dueldb experiment create`; parámetros declarados se conservan. Persistencia RN08 pertenece a `almacen-resultados`. YAML malformado vs schema inválido informa `campo + motivo`. Salida `stderr` / `stdout` consistente; exit code no-cero.
5. **Mínimos + rango.** `mínimos`, `umbrales`, `mínimos` + `umbrales` permiten sobreescritura válida; los mínimos se re-leen de la configuración; no son constantes fijas; no se hardcodea ningún número umbral. Valores registrados por CU-01/D8: `repeticiones=5`, `escenarios=1`, `motores=2`, `motores==2`, `escenarios==1`, `mínimo permitido repeticiones=5`, `mínimo permitido repeticiones`, **límites positivos**; `repeticiones` valor por defecto `repeticiones=5`. `mínimo permitido repeticiones` no se confunde con `repeticiones`. Rechazar `repeticiones < min`, `motores < min`, `escenarios < min`, `limites <= 0`, `repeticiones` por debajo del mínimo, `motores` con menos de dos, `escenarios` con 0. `cpu`, `ramBytes`, `discoBytes` son positivos; `cpu`, `ramBytes`, `discoBytes` no son 0 ni negativos; `limites.cpu`, `limites.ramBytes`, `limites.discoBytes` se rechazan si son `<= 0`. `tipo` debe ser INGESTA, CONSULTA o MIXTO. `mínimo permitido repeticiones=5`, `repeticiones=5`, `escenarios=1`, `motores=2`, `límites positivos`.
6. **Campos obligatorios y defaults.** `duracionWarmup`, `duracionMedicion`, `timeoutOperacion` son obligatorios sin valor por defecto. Todos los campos obligatorios de CU-01 deben estar presentes. **Campos con default omitidos** usan solo defaults ya declarados; **campos con default + valor válido** usan valor provisto; campos obligatorios sin default omitidos no usan default. Defaults registrados si aplican por la spec: `repeticiones=5`, `umbralError=0.01 (1 %)`, `maxDescartes=3`, `intervaloMuestreo=1s`. No se añaden defaults nuevos; las unidades propuestas abajo se aplicarían solo tras confirmación.
7. **Cross-field checks propios sin coerción.** Reglas cruzadas propias corren sobre valores ya validados; no se pre-coerciona input; no `int`, `float`, `str`, truncamiento, redondeo, normalización silenciosa ni relleno. Si `pydantic` no expresa una relación entre `repeticiones`, `motores`, `escenarios`, `mínimos`, `umbrales`, `limites`, `mínimo permitido repeticiones`, `tipo`, `semilla`, `nombre`, `clientesConcurrentes`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `umbralError`, `maxDescartes`, se añade `model_validator` propio o check explícito después de `model_validate(..., strict=True)`. Cada check emite `ValidationError` o `campo + motivo`, incluye `loc` + `msg`, agrega errores, rechaza sin registrar, permite corregir y no inventa.
8. **`tipo` con `Literal`.** Verificado con documentación de `pydantic` v2 en modo estricto: un campo `Enum` rechaza el texto del YAML porque requiere una instancia del `Enum`. Por eso `tipo` se valida con `Literal["INGESTA", "CONSULTA", "MIXTO"]`, que en modo estricto acepta exactamente esas cadenas y rechaza otras sin coerción. No se convierte silenciosamente texto a `Enum`; no se inventan tipos.

**Unidades propuestas, pendientes de confirmación.** `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo` son números en segundos. `umbralError` es fracción 0-1; 1 % = 0.01. `umbralError=0.01 (1 %)` correspondería a `umbralError=0.01`, e `intervaloMuestreo=1s` a `intervaloMuestreo=1`. `cpu` se expresa en núcleos. `ramBytes`, `discoBytes` son enteros en bytes. No se cambia la propuesta silenciosamente; esta nota no añade otros requisitos.

**CLI `dueldb validate`, salida y separación.** `dueldb`, `dueldb validate`, `dueldb validate <experimento.yaml>`. Siempre `yaml.safe_load`; no `eval`; no YAML tags. No `jsonschema`; no validación manual; no `argparse`; no `Typer`; no otra CLI. No se registra si inválido; no secretos; credenciales por variables de entorno; no DB/Docker; no persistencia; no efectos ocultos. Validación no importa PostgreSQL/MongoDB; agregar motor o escenario implementa interfaz común sin modificar núcleo. No se escribe código en este ADR.

## Alternativas descartadas

| Opción | Motivo por el que se descarta |
|---|---|
| `jsonschema` | Valida forma pero no sustituye modelos `pydantic`, validación estricta, `ValidationError.errors()`, `loc` + `msg`, `campo + motivo`, checks cruzados; duplicaría schemas y conversiones. |
| Validación manual | Reimplementa tipos, campos obligatorios, `ValidationError`, `errors()`, `loc`, `msg`, agregación, mínimos, rango, checks cruzados y ronda el riesgo de coerción silenciosa. |
| `pydantic` v2 en modo laxo | Permite conversión de tipos y valores rescatados; viola `sin coerción`, `ConfigDict(strict=True)`, `model_validate(..., strict=True)`, `Field(strict=True)` y reproducibilidad. |

## Consecuencias

El formato uniforme `campo + motivo`, con `ValidationError.errors()` y `loc` + `msg`, facilita diagnosticar y corregir errores sin registrar configuración incompleta. Los mínimos y rangos siguen siendo configurables, las reglas cruzadas se validan sin coerción y el modelo permanece independiente de los motores evaluados. Se requiere `pydantic` v2 con validación estricta y checks propios, pero no se implementa nada en este documento. Queda pendiente confirmar las unidades propuestas, elegir la versión concreta, integrar la CLI y la validación, y resolver asuntos externos como el pendiente ADR-003 `5→10`. No se modifican `docs/propuesta.md`, ADR-001…006 ni otros artefactos, y no se renumera ni renombra ningún ID.
