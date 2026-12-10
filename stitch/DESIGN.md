# DESIGN.md — DuelDB Carbon Scientific

Prototipo visual y navegable para **DuelDB**. Este documento es la fuente de verdad de estilo para **todas** las pantallas en `stitch/site/`. El proyecto original de Stitch es **“DuelDB — Panel web (propuesta)”** (`projects/6697364425847485713`, **DuelDB Academic**); este prototipo local aplica sobre sus pantallas el restyle **Carbon Scientific**. Los requisitos funcionales viven en `docs/propuesta.md`; no se añaden requisitos aquí.

## Objetivo

Interfaz web de escritorio, académica, sobria y de alta densidad para un investigador que define experimentos reproducibles, ejecuta pruebas y compara **PostgreSQL JSONB** vs **MongoDB** en escenarios `INGESTA`, `CONSULTA` y `MIXTO`. El prototipo solo tiene interacciones básicas con datos de ejemplo marcados **Demo**; no ejecuta Docker, PostgreSQL, MongoDB ni mide rendimiento real.

## Shell común

- **Idioma:** español.
- **Modo:** oscuro técnico; `html class="dark"`; tipografía **Inter**; iconos **Material Symbols Outlined**; acentos de datos en monospace sólo para IDs, YAML y números.
- **Sidebar izquierda** (`aside`): logo DuelDB, navegación, versión, estado Docker, figura SVG de bases de datos. Enlace activo con **Signal Yellow**, `bg-surface-container`, `border-primary`.
  - `Inicio` → `index.html`
  - `Nuevo experimento` → `nuevo-experimento.html`
  - `Ejecución en curso` → `ejecucion.html`
  - `Resultados` → `resultados.html`
  - `Históricos` → `historicos.html`
  - `Configuración` → `configuracion.html`
- **Top bar** (`header`): buscador, notificaciones, investigador. El buscador filtra filas visibles cuando hay una tabla.
- **Main** (`main`): contenido `max-w-[1440px]`, `p-6`, secciones `space-y-6`.
- **Actor:** Investigador; **Revisor** puede reutilizar Históricos/Resultados en lectura.
- **Mensajes:** `toast` temporal; no usar `alert`. Los estados `VÁLIDA`, `DESCARTADA`, `FALLIDA`, `EN CURSO`, `PENDIENTE` se muestran como chips.
- **Demo honesty:** todo dato, KPI, gráfica, resultado, credencial de ejemplo o estado de Docker es ficticio. No presentarlo como evidencia científica.

## Pantallas

| Pantalla | Archivo | Propósito | IDs DuelDB |
|---|---|---|---|
| Inicio - DuelDB | `index.html` | Panel, KPIs, comparación por escenario, experimentos recientes, descartados/fallidos. | CU-11, RF12, RN05-RN08 |
| Nuevo experimento - DuelDB | `nuevo-experimento.html` | Definir experimento, motores, recursos idénticos, dataset, escenarios, repeticiones, warm-up, umbrales; validar; ver plan; YAML. | CU-01, RF01-RF04, RN01-RN05, RNF04, ADR-005, ADR-006 |
| Ejecución en curso - DuelDB | `ejecucion.html` | Plan motor × escenario × repetición; fases; progreso; validación; descartes; métricas; parciales/fallo; trazabilidad. | CU-02, CU-03-CU-08, RF05-RF14, RN01-RN08, RNF01/RNF02/RNF06 |
| Resultados - DuelDB | `resultados.html` | Resultado por prueba; `ResultadoConsolidado`; gráficas; comparación; honestidad; reproducibilidad; exportar. | CU-09, CU-10, RF10, RF12, RN05, RN07, RN08, ADR-003/ADR-005/ADR-006 |
| Históricos - DuelDB | `historicos.html` | Buscar reportes/pruebas anteriores; filtrar; re-exportar; repetir; ver crudos; comparar corridas. | CU-11, RF11-RF14, RN08, RNF01/RNF06 |
| Configuración - DuelDB | `configuracion.html` | Docker; contenedores; recursos idénticos; versión+digest; durabilidad; índices; mapeo PG↔Mongo; variables de entorno. | CU-03, RF02, RF03, RN01, RN02, RNF02, RNF08, ADR-004/ADR-006 |

## Tokens

### Color

Tema activo **Carbon Scientific**. Paleta principal: **negro + amarillo + dos complementos**; neutros para paneles, texto y bordes.

```text
Carbon Black    #08090B   fondo general
Carbon Panel    #111319   cards / sidebar
Carbon Raised   #1B202A   inputs / tablas
Carbon High     #242B38   hover / capas
Grid Steel      #303746   bordes / grilla
Text Primary    #F3F4F6   texto principal
Text Secondary  #A7B0C0   texto secundario
Signal Yellow   #F4C430   acción / énfasis        [amarillo]
Instrument Blue #4DA3FF   serie / información     [complemento 1]
Teal Signal     #2DD4BF   serie / validez         [complemento 2]
```

- **Figuras:** `stitch/site/assets/dueldb-db-figure.svg`; esquema scientific de cilindro PostgreSQL, JSONB, documento semiestructurado, conexiones, PostgreSQL/MongoDB en contexto de benchmark. Grilla sutil, acentos superiores, iconografía técnica; sin ornamentos infantiles ni stock.
- **Fondos:** `Carbon Black`; `body::before` añade grilla muy tenue, glow yellow/teal y grid azul; no reduce contraste.
- **Componentes:** cards `Carbon Panel`, bordes `Grid Steel`, botón primario `Signal Yellow` con texto `Carbon Black`, botones secundarios `Carbon Raised`, enlaces `Instrument Blue`, hover `Signal Yellow`.
- **Motores:** las series comparativas siempre muestran PostgreSQL vs MongoDB con nombre + leyenda + valores. `Instrument Blue` y `Teal Signal` son complementos del tema; **no sustituyen** exigencias de identidad ni trazabilidad. No codificar un motor sólo por color.
- **Estados semánticos reservados:** `VÁLIDA` teal; `DESCARTADA` Signal Yellow; `FALLIDA` rojo error; `EN CURSO` Instrument Blue; `PENDIENTE` neutro. Los colores extra sólo se usan para feedback de estado/error, nunca decoración.
- **Contraste:** texto/body, botón yellow + black, chips `VÁLIDA`, `DESCARTADA`, `FALLIDA`, `EN CURSO`, tablas y focus ring verificados en Firefox; objetivo WCAG AA. No verificar sólo con color.
- `prototype.css` aplica overrides `!important` sobre clases generadas por Stitch; remapea `.bg-secondary`, `.text-secondary`, `.border-secondary`, `.bg-primary-container`, `.bg-primary`, `.bg-on-surface`, `.bg-tertiary-fixed`, etc.; conserva la funcionalidad `app.js`.

### Tipografía

Inter exclusivamente. `font-variant-numeric: tabular-nums` en métricas, timestamps, tablas, semilla, IDs numéricos.

```text
headline-lg    36/44 600 -0.02em   (mobile headline-lg-mobile 28/36)
headline-md    24/32 600 -0.015em
headline-sm    18/26 600 -0.01em
title-lg       16/24 600
title-sm       14/20 600
body-lg        16/24 400
body-md        14/20 400
body-sm        12/18 400
label-lg       14/20 500
label-md       12/16 500 0.01em
label-sm       11/14 500 0.02em
```

### Layout / spacing

- Grid 12 columnas; gutter `1rem`; margin `1.5rem`.
- Escala `space-xs .25rem`, `space-sm .5rem`, `space-md 1rem`, `space-lg 1.5rem`, `space-xl 2rem`.
- Radius `sm .125`, `DEFAULT .25`, `md .375`, `lg .5`, `xl .75`, `full`.
- Cards: fondo `surface-container-lowest`, `1px solid outline-variant`, `rounded-xl`, `p-4`/`p-6`, sombra mínima.
- Tablas densas: filas 40-48 px, header `surface-container-low`, divisores `outline-variant`, hover, scroll horizontal.
- Breakpoints desktop `>=1024`, tablet `768-1023`, móvil `<768`. Las comparaciones lado a lado se apilan en pantallas pequeñas.

### Componentes

- Botón primario: fondo `on-surface`, texto blanco; hover `primary`; radius `.25rem`.
- Botón secundario: blanco, `1px solid outline-variant`, texto `on-surface`.
- Inputs: altura 36 px, `1px solid outline-variant`, focus `primary-container`, mensaje de error por campo.
- Chips: píldora compacta; estado no sólo color, siempre texto.
- KPI card: label, valor `headline-md`, contexto, chip Demo.
- Gráfica: barras agrupadas, eje 0, gridlines `outline-variant`, labels legibles; comparación PostgreSQL vs MongoDB; no gráfica si `n` insuficiente.
- Tabla cruda / consolidada; `n`, `mínimo`, `máximo`, `IC95`, `nivelConfianza`, `mediana`, `desviacion`, `media`; pruebas `DESCARTADA` no cuentan.
- Condiciones RN05/RN06: repeticiones mínimo/default **5**, nunca menos de 5; error **<1 %**; máx **3** descartes; si faltan repeticiones válidas no se genera reporte; tras 3 descartes se detiene.
- No inventar soporte replicación, sharding, cloud, open-loop, optimización exhaustiva ni resultados sin corridas válidas.

## Interacciones del prototipo

Archivo `app.js`, cargado al final de `<body>`, después del JS generado por Stitch.

1. **Navegación global.** Sidebar y enlaces `href` apuntan a archivos locales. `href="#"` no se usa. Botones/enlaces con `data-nav`, texto `Nuevo experimento`, `Ver resultados`, `Ver todos`, `Consolidar resultados`, `Históricos`, `Resultados`, `Configuración`, `Inicio`, `Repetir`, `Repetir con misma configuración+semilla`, etc. navegan.
2. **Botón Nuevo experimento.** En Inicio abre `nuevo-experimento.html`.
3. **Formulario Nuevo experimento.** Botón `Crear experimento` + `submit` si hay `<form>`: `preventDefault`; validación propia; `reportValidity()` por campo; nombre obligatorio; recursos positivos; `reps` (`repeticiones`) número entero mínimo **5**; al menos un escenario; guardar borrador en `localStorage` si es posible; mensaje; navegar a `ejecucion.html`. No enviar datos reales.
4. **Botón Crear experimento.** Ejecuta la misma validación; sólo navega si pasa.
5. **Botón Validar.** No navega; muestra errores por campo + toast `Campos validados…`.
6. **Importar YAML / Ver YAML generado.** En prototipo muestran un `<pre id="yaml-preview">` con YAML demo o mensaje; no leer ni escribir archivos del servidor. Botones generados por Stitch con `exportYaml` ya pueden exportar configuración sin credenciales; no duplicar.
7. **Buscador.** `input[type=search]`, `input[placeholder*="Buscar"]`, `input[placeholder*="buscar"]`, `#search`, `#search-input`, `#buscar` filtra `tbody tr` por texto. Si no hay tabla, no hace nada.
8. **Filtros / selects.** `select` generados por Stitch conservan su JS. `app.js` no sobrescribir `metric-select`. Botones/tabs sin JS propio reciben feedback `toast`, no funcionalidad científica.
9. **Botones con `data-demo`.** Siempre muestran explicación de prototipo.
10. **Exportar / re-exportar / descargar.**
   - `PDF` → `window.print()`; el usuario puede “Guardar como PDF”. No genera reporte científico.
   - `CSV` → descarga `dueldb-demo.csv` con aviso `demo,no_results`, sólo si no hay exporter Stitch propio.
   - `HTML` → descarga `dueldb-demo.html` con contenido actual y aviso de prototipo.
   - `PDF`, `CSV`, `HTML`, `Exportar`, `Re-exportar`, `Descargar…` nunca inventan métricas ni reportes válidos.
11. **Estados.** Click en chips `VÁLIDA`, `DESCARTADA`, `FALLIDA`, `EN CURSO`, `PENDIENTE`, `VALID`, `DISCARDED`, `FAILED`, `RUNNING` muestra explicación.
12. **Toast.** `window.dueldbToast(message)` disponible; auto-oculta.

## Assets

```text
stitch/
  DESIGN.md
  site/
    index.html
    nuevo-experimento.html
    ejecucion.html
    resultados.html
    historicos.html
    configuracion.html
    app.js
    prototype.css
    assets/       (opcional; imágenes locales; preferir iconos Material Symbols)
```

Pantallas Stitch conservan CSS CDN Tailwind + fuentes; `prototype.css` se carga después. No introducir framework ni build si no se pide. No usar credenciales en HTML/JS; ejemplos de configuración sólo nombres de variables de entorno.

## Run local

```bash
python3 -m http.server 8000 --directory stitch/site
```

Abrir `http://localhost:8000`. No se necesita backend. Datos son demo; DuelDB real usa CLI + YAML + resultados/Jinja2 según `docs/propuesta.md`; esta carpeta no cambia el núcleo.

## Fuente y evolución

Mantener este DESIGN.md al día si cambian colores, componentes, navegación o interacciones. Cualquier funcionalidad real (ejecutar experimentos, persistir resultados, exportar PDF/CSV/HTML científico, leer `results/`, llamar a Docker, comparar métricas) requiere spec aprobada + plan + tasks por la metodología Spec-Driven Development del repo; no se implementa sólo en este prototipo.
