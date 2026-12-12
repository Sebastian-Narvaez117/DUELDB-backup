# DuelDB — Documento de Modelado para Análisis y Requisitos

> **Fuente de verdad del proyecto.** Todo código, prueba y especificación debe poder rastrearse a un ID de este documento (RN, RF, RNF, CU).

- **Proyecto:** DuelDB, sistema para bancos de pruebas automatizados para la evaluación de PostgreSQL con JSONB y MongoDB en la ingesta y consulta concurrente de eventos semiestructurados
- **Institución:** Universidad Nacional de Loja, Carrera de Computación (7mo "A")
- **Autor:** Sebastian Narvaez
- **Docente:** Wilman Patricio Chamba Zaragocín
- **Entrega original:** 30 de octubre de 2026

---

## 1. Formulación del problema y de la solución

### 1.1 Contexto y justificación

Los sistemas de información actuales generan grandes volúmenes de eventos y registros (logs) semiestructurados que deben almacenarse y consultarse con alta concurrencia. Tradicionalmente se eligen bases NoSQL como MongoDB bajo el supuesto de mejor desempeño con datos no estructurados, aunque PostgreSQL incorporó el tipo JSONB y los índices GIN [8], lo que cuestiona esa suposición.

Las comparaciones disponibles suelen ser pruebas sintéticas acotadas o benchmarks desactualizados, con configuraciones, recursos y garantías de durabilidad distintos, sin repeticiones ni datos reproducibles. Como consecuencia se adoptan arquitecturas con varios motores sin justificación cuantitativa, con mayor costo, duplicidad de datos y complejidad operativa. Medir cada motor a mano, con scripts sueltos, es lento, propenso a errores y no repetible; por eso se requiere una solución de software que automatice y estandarice el experimento.

### 1.2 Stakeholders

| Stakeholder | Tipo | Rol e interés |
|---|---|---|
| Investigador | Usuario final y administrador | Define y ejecuta los experimentos, administra el equipo anfitrión y analiza los resultados. |
| Revisor | Usuario final | Consulta los reportes y valida la metodología experimental. |
| Equipos de desarrollo y arquitectos | Beneficiarios | Usan la evidencia para elegir el motor de datos con criterios cuantitativos. |

### 1.3 Propuesta de valor

DuelDB realiza bancos de pruebas automatizados y reproducibles. Levanta una instancia de PostgreSQL con JSONB y una de MongoDB con recursos, durabilidad e índices equivalentes; genera un dataset sintético con semilla fija; ejecuta escenarios de ingesta, consulta y mixtos; mide throughput, latencias (p50, p95, p99), CPU, RAM, E/S de disco y almacenamiento; valida y repite las corridas; y consolida los resultados en reportes.

Beneficios esperados: comparaciones equitativas y repetibles, menor esfuerzo manual y evidencia cuantitativa para decidir la arquitectura de datos.

### 1.4 Alcance y estados AS-IS / TO-BE

- **Alcance (MVP):** una instancia por motor, de dos a tres escenarios, métricas de rendimiento, recursos y almacenamiento. (El validador acepta 1 o más escenarios; el MVP prevé 2-3.)
- **Fuera de alcance:** replicación, sharding, despliegue en la nube, optimización exhaustiva de cada motor.
- **TO-BE:** el investigador define el diseño experimental y DuelDB ejecuta, mide, valida y consolida de forma automática.

---

## 2. Especificación de requisitos

Basada en ISO/IEC/IEEE 29148 [4] y atributos de calidad de ISO/IEC 25010 [3]. Prioridad: Alta, Media o Baja según el aporte a las reglas de negocio y a la validez del experimento.

### 2.1 Reglas de negocio

| ID | Tipo | Regla (condición y consecuencia) | Excepción |
|---|---|---|---|
| RN01 | Restricción | Al aprovisionar un motor, ambos reciben límites idénticos de CPU, RAM y disco; solo uno está activo por corrida y se parte de un estado limpio. | Ninguna |
| RN02 | Restricción | Los motores se configuran con durabilidad e índices equivalentes; mapeo por query entre motores. Perfil estricto equivalente en [ADR-006](decisiones/ADR-006-durabilidad-equivalente.md). | Las diferencias no equiparables se documentan |
| RN03 | Integridad | El dataset se genera con semilla fija, con el mismo volumen y forma para ambos motores. | Ninguna |
| RN04 | Control | Antes de medir se ejecuta un calentamiento (warm-up) y sus métricas se descartan. | El arranque en frío queda fuera de alcance |
| RN05 | Cálculo | Cada combinación motor × escenario se repite un mínimo de 5 veces (valor por defecto 5; configurable por experimento; nunca menos de 5) y se reporta, por métrica, una lista unificada: media, mediana, desviación estándar muestral, IC95, mínimo, máximo y n; los percentiles p50/p95/p99 por prueba se consolidan igual entre repeticiones válidas. Ver [ADR-003](decisiones/ADR-003-estadisticos.md). | Las pruebas descartadas no cuentan |
| RN06 | Validación | Una prueba es válida si su tasa de error es menor al 1 % y no hubo fallos del entorno; si no, se descarta y se repite desde un estado limpio. | Tras 3 descartes de una configuración se detiene y el investigador revisa |
| RN07 | Integridad | En cada prueba se miden throughput, latencias p50/p95/p99, CPU, RAM, E/S de disco y tamaño de almacenamiento. | Ninguna |
| RN08 | Trazabilidad | Se registran versión del motor, configuración, semilla, parámetros y resultados crudos. | Si hay error, se registra hasta el fallo |

Los umbrales (**mínimo 5 repeticiones, valor por defecto 5, mínimo permitido 5**; 1 % de error; 3 descartes) son valores por defecto del diseño experimental y **se configuran por experimento**; el mínimo permitido de repeticiones es 5 (D8; [ADR-003](decisiones/ADR-003-estadisticos.md)). **Pendiente:** validar con el director de tesis si el valor por defecto sube a 10 (recomendación §6.2; ADR-003).

### 2.2 Requisitos funcionales

| ID | Requisito funcional | Prioridad | Regla | Caso de uso |
|---|---|---|---|---|
| RF01 | Definir un experimento: escenarios, motores, carga, repeticiones, semilla y duración del calentamiento. | Alta | RN03, RN04, RN05 | CU-01 |
| RF02 | Aprovisionar cada motor con límites idénticos de CPU, RAM y disco, partiendo de un estado limpio. | Alta | RN01 | CU-03 |
| RF03 | Configurar durabilidad e índices equivalentes en ambos motores. | Alta | RN02 | CU-03 |
| RF04 | Generar y cargar un dataset sintético de eventos semiestructurados con semilla fija. | Alta | RN03 | CU-04 |
| RF05 | Ejecutar el calentamiento y descartar sus métricas. | Alta | RN04 | CU-02 |
| RF06 | Ejecutar carga concurrente de ingesta y consulta con un número configurable de clientes. | Alta | RN07 | CU-05 |
| RF07 | Medir throughput y latencias p50, p95 y p99. | Alta | RN07 | CU-05 |
| RF08 | Medir CPU, RAM, E/S de disco y tamaño de almacenamiento en paralelo a la carga. | Alta | RN07 | CU-06 |
| RF09 | Validar cada prueba y repetirla si resulta inválida. | Alta | RN06 | CU-07, CU-08 |
| RF10 | Repetir cada combinación un mínimo de 5 veces (por defecto; configurable; nunca menos de 5) y consolidar, por métrica, la lista unificada de RN05: media, mediana, desviación estándar muestral, IC95 (t de Student sobre la media), mínimo, máximo y n. Ver [ADR-003](decisiones/ADR-003-estadisticos.md). | Media | RN05 | CU-09 |
| RF11 | Registrar versión del motor, configuración, semilla y resultados crudos de cada prueba. | Alta | RN08 | CU-02 |
| RF12 | Generar un reporte comparativo exportable en PDF, CSV o HTML. | Media | RN05 | CU-10 |
| RF13 | Consultar reportes y pruebas anteriores. | Baja | RN08 | CU-11 |
| RF14 | Registrar los resultados parciales y el error hasta el punto de fallo. | Alta | RN08 | CU-02 |

### 2.3 Requisitos no funcionales

| ID | Categoría | Requisito | Prioridad | CU |
|---|---|---|---|---|
| RNF01 | Reproducibilidad | Con la misma configuración y semilla, el dataset generado es idéntico (mismo hash). | Alta | CU-01, CU-04, CU-02 |
| RNF02 | Rendimiento (equidad) | Ambos motores operan con límites de recursos idénticos, verificables en cada prueba. | Alta | CU-03, CU-06, CU-02 |
| RNF03 | Compatibilidad | Ejecución en Linux x86-64 con Docker Compose, levantando el entorno con un solo comando. Solo Linux x86-64 nativo con Docker Engine y cgroups v2 es soporte validado; WSL2 puede funcionar sin garantía. Ver [ADR-001](decisiones/ADR-001-sistema-operativo.md). | Alta | CU-01, CU-03 |
| RNF04 | Usabilidad | Configuración declarativa (YAML) y ejecución por línea de comandos; los errores indican el campo inválido. | Alta | CU-01 |
| RNF05 | Mantenibilidad | Agregar un motor o un escenario implementando una interfaz, sin modificar el núcleo. | Media | CU-03, CU-05 |
| RNF06 | Fiabilidad | Ante un fallo, la prueba se repite o se reanuda sin perder los resultados previos. | Media | CU-02, CU-08 |
| RNF07 | Rendimiento (medición) | La sobrecarga del monitoreo no supera el 5 % de CPU (valor de diseño). Se verifica midiendo el overhead del recolector contra un baseline sin monitoreo, con el mismo test. Ver [ADR-002](decisiones/ADR-002-metricas-recursos.md). | Media | CU-06 |
| RNF08 | Seguridad | Credenciales fuera del código (variables de entorno) y red de contenedores aislada. Excepción consciente: socket de Docker montado en el Orquestador, ver [ADR-004](decisiones/ADR-004-acceso-docker.md). | Media | CU-03, CU-01 |

---

## 3. Modelado de casos de uso

### 3.1 Catálogo de actores

| Actor | Tipo | Descripción y responsabilidades | Casos de uso |
|---|---|---|---|
| Investigador | Primario | Configura el experimento, ejecuta las pruebas, genera reportes y consulta resultados. Administra el equipo anfitrión. | CU-01, 02, 10, 11 |
| Revisor | Primario | Director de tesis o evaluador. Consulta los reportes comparativos y valida la metodología. | CU-11 |
| PostgreSQL | Secundario (sistema externo) | Motor evaluado. Recibe la ingesta y las consultas; actor pasivo. | CU-05 |
| MongoDB | Secundario (sistema externo) | Motor evaluado. Recibe la ingesta y las consultas; actor pasivo. | CU-05 |

### 3.2 Diagrama de casos de uso (Figura 1)

UML 2.5.1 [1]. CU-02 incluye aprovisionar el entorno, cargar el dataset, ejecutar la carga concurrente, recolectar métricas y validar la prueba; CU-10 incluye consolidar resultados; CU-08 (repetir prueba) extiende a CU-07 cuando la prueba es inválida.

```mermaid
flowchart LR
    INV([Investigador])
    REV([Revisor])
    PG([PostgreSQL])
    MG([MongoDB])

    INV --- CU01(CU-01 Configurar experimento)
    INV --- CU02(CU-02 Ejecutar prueba)
    INV --- CU10(CU-10 Generar reporte)
    INV --- CU11(CU-11 Consultar reportes)
    REV --- CU11

    CU02 -. include .-> CU03(CU-03 Aprovisionar entorno)
    CU02 -. include .-> CU04(CU-04 Cargar dataset)
    CU02 -. include .-> CU05(CU-05 Ejecutar carga concurrente)
    CU02 -. include .-> CU06(CU-06 Recolectar métricas de recursos)
    CU02 -. include .-> CU07(CU-07 Validar prueba)
    CU08(CU-08 Repetir prueba) -. "extend: prueba inválida" .-> CU07
    CU10 -. include .-> CU09(CU-09 Consolidar resultados)

    CU05 --- PG
    CU05 --- MG
```

### 3.3 Casos de uso clave

#### CU-01 Configurar experimento

| Campo | Contenido |
|---|---|
| Actor | Investigador |
| Precondición | Docker disponible en el equipo anfitrión. |
| Postcondición | Experimento definido y plan de pruebas generado. |
| Flujo básico | 1. El investigador define escenarios (tipo y clientes concurrentes), motores, semilla, duración del calentamiento, número de repeticiones y límites de recursos.<br>2. El sistema valida estructura y rangos contra los mínimos configurados (repeticiones, límites positivos, al menos un escenario y dos motores); los mínimos del sistema son repeticiones=5, escenarios=1 y motores=2 y se leen de la configuración, no están fijados en el texto.<br>3. El sistema registra el experimento.<br>4. El sistema muestra el plan de pruebas (motor × escenario × repetición). |
| Flujos alternativos | 2a. Configuración inválida: el sistema indica el campo y el motivo, y retorna al paso 1. |
| Reglas | RN03, RN04, RN05 |

#### CU-02 Ejecutar prueba

| Campo | Contenido |
|---|---|
| Actores | Investigador (principal); PostgreSQL y MongoDB (secundarios) |
| Precondición | Existe un experimento definido. |
| Postcondición | Cada prueba queda registrada como válida o descartada. |
| Flujo básico | 1. El investigador inicia la ejecución.<br>2. El sistema aprovisiona el entorno con recursos idénticos y estado limpio (CU-03).<br>3. El sistema genera y carga el dataset con la semilla definida (CU-04).<br>4. El sistema ejecuta el calentamiento y descarta sus métricas.<br>5. El sistema ejecuta la carga concurrente y recolecta las métricas de recursos en paralelo (CU-05, CU-06).<br>6. El sistema valida la prueba (CU-07).<br>7. El sistema registra resultados y parámetros.<br>8. Si quedan pruebas pendientes, retorna al paso 2; si no, consolida los resultados (CU-09) y finaliza. |
| Flujos alternativos | 6a. Prueba inválida (error ≥ 1 %): se descarta y se repite desde el paso 2 (CU-08); tras 3 descartes de la misma configuración, el sistema se detiene y notifica al investigador.<br>2a. Fallo de aprovisionamiento: el sistema notifica el error y detiene la ejecución. |
| Reglas | RN01, RN02, RN04, RN06, RN07, RN08 |

#### CU-10 Generar reporte

| Campo | Contenido |
|---|---|
| Actor | Investigador |
| Precondición | Existen pruebas válidas completas para cada combinación motor × escenario. |
| Postcondición | Reporte comparativo exportado. |
| Flujo básico | 1. El investigador solicita el reporte y elige el formato (PDF, CSV o HTML).<br>2. El sistema consolida los resultados (CU-09) con la lista unificada (RN05 / [ADR-003](decisiones/ADR-003-estadisticos.md)): media, mediana, desviación estándar muestral, IC95, mínimo, máximo y n.<br>3. El sistema genera tablas y gráficas comparativas de throughput, latencia, recursos y almacenamiento.<br>4. El sistema exporta y registra el reporte. |
| Flujos alternativos | 1a. Faltan repeticiones: el sistema indica cuáles y no genera el reporte.<br>4a. Error de exportación: el sistema informa y permite elegir otro formato. |
| Reglas | RN05, RN08 |

> Los casos de uso CU-03 a CU-09 y CU-11 aparecen en el diagrama y en la tabla de requisitos, pero **no tienen especificación detallada** en el documento original. **RESUELTO (D7; sección 7 punto 7):** se especifican durante la fase de *spec* de cada funcionalidad, **cada uno en su feature spec** (`openspec/changes/`, aprobado antes de implementar; ver orden MVP en `AGENTS.md`).

---

## 4. Modelo conceptual del dominio

### 4.1 Diagrama de clases conceptual (Figura 2)

```mermaid
classDiagram
    class Experimento {
        +int id
        +String nombre
        +String descripcion
        +Duration duracionWarmup
        +int semilla
        +int repeticiones
        +LimitesRecursos limites
        +Duration duracionMedicion
        +Duration timeoutOperacion
        +Duration intervaloMuestreo
    }
    class LimitesRecursos {
        +float cpu
        +long ramBytes
        +long discoBytes
    }
    class Escenario {
        +int id
        +String nombre
        +Tipo tipo
        +int clientesConcurrentes
        +map mezcla
        +int tamanioLote
    }
    class MotorBD {
        +String nombre
        +String version
    }
    class Dataset {
        +int id
        +int semilla
        +int numEventos
        +long tamanio
        +String hash
    }
    class Prueba {
        +int id
        +int numRepeticion
        +datetime fechaInicio
        +datetime fechaFin
        +Estado estado
        +map parametros
    }
    class MuestraRecurso {
        +int id
        +long instante
        +double cpuPct
        +long ramBytes
        +long ioLecturaBytes
        +long ioEscrituraBytes
    }
    class Resultado {
        +int id
        +float throughput
        +float latenciaP50
        +float latenciaP95
        +float latenciaP99
        +double cpuMedia
        +double cpuMax
        +long ramMax
        +long ioLecturaTotal
        +long ioEscrituraTotal
        +long tamanioAlmacenamiento
        +int n
    }
    class ResultadoConsolidado {
        +int id
        +String metrica
        +float media
        +float mediana
        +float desviacion
        +float intervaloConfianza
        +float nivelConfianza
        +float minimo
        +float maximo
        +int n
    }
    class Reporte {
        +int id
        +date fechaGeneracion
        +Formato formato
    }
    class Tipo {
        <<enumeration>>
        INGESTA
        CONSULTA
        MIXTO
    }
    class Estado {
        <<enumeration>>
        VALIDA
        DESCARTADA
        FALLIDA
    }
    class Formato {
        <<enumeration>>
        PDF
        CSV
        HTML
    }

    Experimento "1" --> "1..*" Escenario
    Experimento "1" --> "2..*" MotorBD
    Experimento "1" --> "1" Dataset
    Experimento "1" *-- "1..*" Prueba
    Experimento "1" --> "1" LimitesRecursos
    MotorBD "1" --> "*" Prueba
    Prueba "1" --> "1" Escenario
    Prueba "1" *-- "1" Resultado
    Prueba "1" *-- "*" MuestraRecurso
    Experimento "1" *-- "*" ResultadoConsolidado
    ResultadoConsolidado "1" o-- "1..*" Resultado
    Reporte "1" --> "1..*" ResultadoConsolidado
    Reporte "1" --> "1" Experimento
    Escenario ..> Tipo
    Prueba ..> Estado
    Reporte ..> Formato
```

### 4.2 Clases y atributos clave

| Clase | Descripción | Atributos clave |
|---|---|---|
| Experimento | Comparación entre motores; concentra los parámetros de validez. | id, nombre, descripcion, duracionWarmup, semilla, repeticiones, limites (LimitesRecursos), duracionMedicion, timeoutOperacion, intervaloMuestreo |
| LimitesRecursos | Límites idénticos por motor (RN01/RNF02). | cpu, ramBytes, discoBytes |
| Escenario | Tipo de carga aplicada. | id, nombre, tipo (Tipo), clientesConcurrentes, mezcla (fuera del MVP (se definen en el change de escenarios)), tamanioLote (fuera del MVP (se definen en el change de escenarios)) |
| MotorBD | Motor evaluado (PostgreSQL o MongoDB). | nombre, version |
| Dataset | Eventos semiestructurados con semilla fija. | id, semilla, numEventos, tamanio (bytes, int64), hash |
| Prueba | Ejecución individual de un escenario sobre un motor. | id, numRepeticion, fechaInicio, fechaFin, estado (Estado), parametros (JSON); relación con Escenario; relación con MotorBD |
| MuestraRecurso | Muestra temporal de recursos del contenedor del motor (RN07/RF08; ADR-002). | id, instante (reloj monotónico, ns; contadores restados contra baseline), cpuPct, ramBytes (working set, sin page cache), ioLecturaBytes, ioEscrituraBytes; intervalo de muestreo configurable (defecto 1 s) |
| Resultado | Métricas obtenidas en una prueba. | id, throughput, latenciaP50, latenciaP95, latenciaP99, cpuMedia, cpuMax, ramMax, ioLecturaTotal, ioEscrituraTotal, tamanioAlmacenamiento (int64 bytes; incluye datos e índices; tras checkpoint al final de la carga), n |
| ResultadoConsolidado | Estadísticos de varias pruebas válidas (lista unificada; ADR-003). | id, metrica, media, mediana, desviacion (muestral), intervaloConfianza (IC95, t de Student sobre la media; para la mediana sin IC, min/max), nivelConfianza, minimo, maximo, n |
| Reporte | Documento comparativo final. | id, fechaGeneracion, formato (Formato); relación con Experimento; relación con ResultadoConsolidado |

Enumeraciones: **Tipo** {INGESTA, CONSULTA, MIXTO}; **Estado** {VALIDA, DESCARTADA, FALLIDA}; **Formato** {PDF, CSV, HTML}.

### 4.3 Arquitectura de la solución

Arquitectura modular con un orquestador central, desplegada en contenedores sobre un único equipo [5]. Cada módulo tiene una responsabilidad única y los motores se acceden mediante una interfaz común.

### 4.4 Diagrama de componentes (Figura 3)

```mermaid
flowchart TB
    ORQ[Orquestador de experimentos]
    GEN[Gestor de entorno]
    DAT[Generador de datos]
    CAR[Generador de carga]
    REC[Recolector de métricas]
    ANA[Analizador estadístico]
    REP[Generador de reportes]
    ALM[(Almacén de resultados)]
    IFC{{Interfaz: Ingesta y consulta}}
    PG[PostgreSQL]
    MG[MongoDB]
    DOC[Docker Engine]

    ORQ -->|aprovisionar| GEN
    ORQ -->|generar dataset| DAT
    ORQ -->|ejecutar carga| CAR
    ORQ -->|iniciar monitoreo| REC
    GEN -->|crear contenedores| DOC
    CAR -->|usar dataset| DAT
    CAR --> IFC
    IFC --- PG
    IFC --- MG
    CAR -->|guardar throughput y latencias| ALM
    REC -->|guardar métricas| ALM
    REC -->|leer métricas| DOC
    ANA -->|leer y guardar| ALM
    REP -->|leer resultados| ALM
```

| Componente | Responsabilidad |
|---|---|
| Orquestador de experimentos | Coordina el flujo completo, lee y valida la configuración, controla las repeticiones y la validación de pruebas, y registra el estado de cada una. |
| Gestor de entorno | Aprovisiona los contenedores de cada motor con límites idénticos y estado limpio, mediante Docker Engine. |
| Generador de datos | Produce el dataset sintético con semilla fija. |
| Generador de carga | Ejecuta la ingesta y consulta concurrentes mediante la interfaz «Ingesta y consulta» y mide throughput y latencias. |
| Recolector de métricas | Obtiene CPU, RAM y E/S de los contenedores consultando a Docker Engine. |
| Analizador estadístico | Consolida los resultados: media, mediana, desviación e intervalo de confianza. |
| Generador de reportes | Genera los reportes comparativos en PDF, CSV o HTML. |
| Almacén de resultados | Guarda resultados crudos y consolidados; independiente de los motores evaluados. |
| PostgreSQL, MongoDB, Docker Engine | Componentes externos: los motores ofrecen la interfaz «Ingesta y consulta»; Docker Engine aprovisiona contenedores y entrega métricas. |

### 4.5 Diagrama de despliegue (Figura 4)

Todo el sistema se despliega en un único equipo Linux x86-64 nativo (**solo Linux x86-64 con Docker Engine y cgroups v2 es soporte validado; WSL2 puede funcionar sin garantía**; [ADR-001](decisiones/ADR-001-sistema-operativo.md)). Docker Engine aloja tres contenedores: el del Orquestador (que contiene los módulos de DuelDB) y uno por motor, con límites idénticos de CPU, RAM y disco (RN01; el Orquestador y el Recolector no están dentro de esos límites). El Orquestador se comunica con PostgreSQL por TCP 5432 y con MongoDB por TCP 27017, usa la **API de Docker** para crear contenedores y leer métricas, y escribe los resultados en un volumen independiente de los motores. **Acceso a Docker:** Orquestador en contenedor con el **socket de Docker del host montado**, red aislada, usuario no root, sin secretos en imagen, credenciales por variables de entorno; **excepción consciente a RNF08** documentada en [ADR-004](decisiones/ADR-004-acceso-docker.md). Docker Compose levanta el conjunto con un solo comando y solo un motor permanece activo durante cada prueba.

```mermaid
flowchart LR
    subgraph HOST[Equipo anfitrión Linux x86-64]
      subgraph DE[Docker Engine]
        subgraph ORQC[Contenedor Orquestador - Python]
            M1[Generador de datos: random/NumPy]
            M2[Generador de carga: psycopg + PyMongo + multiprocessing]
            M3[Recolector de métricas: SDK de Docker para Python]
            M4[Analizador estadístico: pandas + NumPy]
            M5[Generador de reportes: Jinja2 - HTML, PDF, CSV]
        end
        PGC[Contenedor PostgreSQL con JSONB]
        MGC[Contenedor MongoDB]
      end
      VOL[(Volumen de resultados)]
    end
    ORQC -- TCP 5432 --> PGC
    ORQC -- TCP 27017 --> MGC
    ORQC -- "API Docker (socket /var/run/docker.sock montado; excepción RNF08/ADR-004)" --> DE
    ORQC -- escritura de resultados --> VOL
```

### 4.6 Justificación arquitectónica

| Decisión de diseño | Justificación | Atributo / regla |
|---|---|---|
| Orquestador central | Concentra el control del flujo y permite repetir o descartar pruebas sin reiniciar todo. | Fiabilidad / RN05, RN06 |
| Módulos de responsabilidad única | Cada módulo puede probarse, modificarse o reemplazarse sin afectar a los demás. | Mantenibilidad |
| Interfaz común «Ingesta y consulta» | Ambos motores reciben la misma carga y se puede agregar otro motor sin cambiar el generador. | Equidad, extensibilidad / RN02 |
| Almacén independiente de los motores | Guardar resultados en un motor evaluado lo favorecería y contaminaría la medición. | Equidad, validez |
| Contenedores con límites idénticos | Garantizan recursos iguales y un estado limpio en cada prueba. | Reproducibilidad / RN01 |
| Generador de datos con semilla fija | Ambos motores reciben exactamente el mismo dataset y el experimento es repetible. | Reproducibilidad / RN03 |
| Monitoreo separado de la carga | Throughput y latencia se miden en el cliente; CPU, RAM y E/S, en el contenedor. | Precisión / RN07 |
| Un solo host con Docker Compose | Despliegue con un comando, sin infraestructura en la nube, acorde con el alcance. | Compatibilidad, usabilidad |
| Un solo motor activo por prueba | Evita que los motores compitan por CPU y disco en el mismo equipo. | Equidad / RN01 |
| Volumen de resultados independiente | Los datos sobreviven aunque se destruyan los contenedores entre pruebas. | Fiabilidad / RN08 |

---

## 5. Proceso de negocio en BPMN 2.0

El proceso central que DuelDB automatiza es la ejecución reproducible del experimento comparativo (BPMN 2.0 [2]). Pools: el banco de pruebas y el motor bajo prueba, con flujos de mensaje. Lanes: Investigador y Orquestador. Dos compuertas exclusivas, dos paralelas y un almacén de datos para resultados.

### 5.1 Diagrama del proceso (Figura 5)

```mermaid
flowchart TD
    subgraph INV[Lane: Investigador]
        S((Diseño experimental definido)) --> A1[Definir escenarios, carga y repeticiones]
        FIN[Analizar y comparar resultados] --> E((Resultados comparativos documentados))
    end
    subgraph ORQ[Lane: Orquestador - automatizado]
        B1[Aprovisionar contenedores con recursos idénticos y estado limpio]
        B2[Generar dataset sintético con semilla fija]
        B3[Crear esquemas e índices equivalentes]
        B4[Ejecutar calentamiento - warm-up]
        P1{{Inicio de carga y monitoreo}}
        B5[Ejecutar carga concurrente de ingesta y consulta]
        B6[Recolectar métricas de CPU, RAM y E/S]
        P2{{Fin de carga y monitoreo}}
        B7[Registrar resultados de la corrida]
        DB[(Repositorio de resultados CSV/DB)]
        G1{¿Corrida válida?}
        G2{¿Quedan corridas pendientes?}
        B8[Consolidar resultados y calcular estadísticos]

        B1 --> B2 --> B3 --> B4 --> P1
        P1 --> B5 --> P2
        P1 --> B6 --> P2
        P2 --> B7 --> G1
        B7 -.-> DB
        G1 -- Sí --> G2
        G1 -- "No: descartar y repetir, máx. 3" --> B1
        G2 -- "Sí: siguiente corrida" --> B1
        G2 -- No --> B8
    end
    subgraph MOT[Pool: Motor bajo prueba - PostgreSQL / MongoDB]
        M1[Procesar ingesta y consultas concurrentes]
    end

    A1 --> B1
    B8 --> FIN
    B5 -. carga de trabajo .-> M1
    M1 -. resultados de la carga .-> B5
```

### 5.2 Descripción del proceso

| Elemento | Descripción |
|---|---|
| Nombre | Ejecución reproducible del banco de pruebas comparativo. |
| Evento de inicio | Diseño experimental definido por el investigador. |
| Evento de fin | Resultados comparativos documentados. |
| Actividades principales | Definir escenarios, carga y repeticiones; aprovisionar contenedores con recursos idénticos; generar el dataset con semilla fija; crear esquemas e índices equivalentes; ejecutar el calentamiento; ejecutar la carga concurrente y recolectar métricas en paralelo; registrar resultados; validar la prueba; consolidar estadísticos; analizar y comparar. |
| Responsables | Investigador, Orquestador (sistema) y motor bajo prueba (sistema externo). |

### 5.3 Condiciones de flujo e impacto en el sistema

| Compuerta | Camino | Qué hace el software | Impacto en el proceso |
|---|---|---|---|
| ¿Prueba válida? (RN06) | Sí | Marca la prueba como VÁLIDA y la registra con sus parámetros (RN08). | Los resultados pasan al análisis estadístico. |
| ¿Prueba válida? (RN06) | No | Marca la prueba como DESCARTADA, reaprovisiona el entorno limpio y la repite; tras 3 descartes se detiene. | Impide que pruebas defectuosas contaminen los resultados. |
| ¿Quedan pruebas pendientes? (RN05) | Sí | Selecciona la siguiente combinación motor × escenario × repetición. | Itera hasta completar las repeticiones exigidas. |
| ¿Quedan pruebas pendientes? (RN05) | No | Invoca la consolidación de estadísticos. | Habilita el análisis y el reporte final. |
| Compuertas paralelas (RN07) | Inicio y fin de carga | Ejecuta la carga y el monitoreo de recursos al mismo tiempo y los sincroniza al terminar. | Las métricas de rendimiento y de recursos corresponden a la misma ventana de medición. |

---

## 6. Conclusiones y recomendaciones

### 6.1 Conclusiones

- Las herramientas formales de modelado (StarUML para UML y bpmn.io para BPMN) permitieron representar el sistema con notaciones estándar, con diagramas consistentes, editables y exportables como evidencia técnica.
- La especificación de 13 requisitos funcionales y 8 no funcionales, vinculados a las reglas de negocio y a los casos de uso, definió qué debe hacer DuelDB y bajo qué atributos de calidad, asegurando la trazabilidad entre necesidad y modelo.
- El modelo conceptual (8 clases y 3 enumeraciones) identificó los conceptos clave y reflejó las reglas de negocio en su estructura.
- La arquitectura tentativa y el proceso BPMN definieron los módulos, su despliegue y el flujo de ejecución, incluida la condición ¿Corrida válida?, base para la implementación.

### 6.2 Recomendaciones

- Validar con el director de tesis los parámetros del diseño experimental (repeticiones, umbral de error, duración del calentamiento) mediante corridas piloto.
- Implementar el MVP de forma incremental: primero Orquestador, Gestor de entorno y un escenario de ingesta; luego consulta, métricas y reportes.
- Mantener sincronizados los modelos y el código, actualizando la matriz de trazabilidad.
- Evaluar en trabajos futuros la replicación, el sharding y el despliegue en la nube, que quedaron fuera del alcance.

---

## 7. Puntos abiertos detectados al convertir el documento

Inconsistencias o vacíos que conviene resolver **antes** de que el agente implemente. Cada uno debe cerrarse como decisión (ADR en `docs/decisiones/`).

1. **Sistema operativo.** RNF03 exige Linux x86-64, pero la Figura 4 original rotulaba el host como "Linux Windows". Decidir si Windows (vía WSL2) es soportado o solo Linux. **RESUELTO** → [ADR-001](decisiones/ADR-001-sistema-operativo.md) (solo Linux x86-64 nativo, Docker Engine, cgroups v2; WSL2 sin soporte validado; diagrama corregido).
2. **Métricas de recursos en el modelo.** RN07/RF08 exigen CPU, RAM y E/S, pero la clase `Resultado` solo modela throughput, latencias y almacenamiento. Falta definir dónde se guardan. **RESUELTO** → [ADR-002](decisiones/ADR-002-metricas-recursos.md) (nueva clase `MuestraRecurso` hija de `Prueba` + agregados en `Resultado`; `tamanioAlmacenamiento` int64 bytes tras checkpoint; `Dataset.tamanio` int64 bytes; muestreo 1 s configurable; baseline; campos D2; modelo §4.1/§4.2 actualizado).
3. **Estadísticos.** RN05 habla de "mediana, percentiles e intervalo de confianza"; RF10 de "media, mediana, desviación e intervalo de confianza". Unificar la lista y el método del intervalo (p. ej., t de Student, bootstrap). **RESUELTO** → [ADR-003](decisiones/ADR-003-estadisticos.md) (lista unificada media/mediana/desv.estándar muestral/IC95/min/max/n; IC95 t de Student sobre la media; sin IC para mediana; percentiles pooling + interpolación lineal; consolidación por percentil; mínimo 5 default 5; pendiente default→10 con el director; RN05/RF10/CU-10/CU-01 actualizados).
4. **Acceso a Docker desde el Orquestador.** El Orquestador corre en contenedor pero crea contenedores de los motores: requiere acceso al socket de Docker del host (implicaciones de seguridad frente a RNF08). **RESUELTO** → [ADR-004](decisiones/ADR-004-acceso-docker.md) (Orquestador en contenedor + socket montado; excepción consciente a RNF08; mitigaciones: red aislada, usuario no root, sin secretos en imagen, credenciales por variables de entorno; Figura 4/§4.5 actualizados).
5. **Definición concreta de escenarios.** Falta detallar el mix de operaciones, tamaño de lote, tipos de consulta (por campo, por rango, por contenido JSON) y esquema del evento sintético. **RESUELTO** → [ADR-005](decisiones/ADR-005-escenarios.md) (presets INGESTA/CONSULTA/MIXTO configurables en YAML; `Escenario` añade clientesConcurrentes/mezcla/tamanioLote; closed-loop MVP; **coordinated omission declarada**; MVP 2-3 + validador ≥1; detalles diferidos a specs `004`, `005`, `008`).
6. **Equivalencia de durabilidad (RN02).** Falta fijar los parámetros exactos (p. ej., `fsync`/`synchronous_commit` en PostgreSQL frente a *write concern* y *journal* en MongoDB). **RESUELTO** → [ADR-006](decisiones/ADR-006-durabilidad-equivalente.md) (perfil estricto equivalente: PG `fsync=on`+`synchronous_commit=on`+`full_page_writes=on`; Mongo journaling + `{w:1, j:true}`; versiones pinneadas por **digest de imagen**; mapeo por query + no equiparables; **ADR posterior durante spec `003-gestor-entorno`** para índices/caché/compresión/read-concern; RN02 corregido).
7. **CU-03 a CU-09 y CU-11** sin especificación detallada. **RESUELTO (D7)** → no requiere ADR propio; se cierra especificando **cada CU en su feature spec** (`openspec/changes/`, aprobado antes de implementar; ver orden MVP en `AGENTS.md` y nota §3.3). Los ADR-001 a ADR-006 cubren 7.1–7.6; los enlaces a las specs se completarán al crear `specs/`.

---

## Referencias

- [1] Object Management Group, *Unified Modeling Language (UML), Version 2.5.1*, formal/17-12-05, Dec. 2017.
- [2] Object Management Group, *Business Process Model and Notation (BPMN), Version 2.0*, formal/2011-01-03, Jan. 2011.
- [3] ISO/IEC 25010:2011, *Systems and software engineering — SQuaRE — System and software quality models*, 2011.
- [4] ISO/IEC/IEEE 29148:2018, *Systems and software engineering — Life cycle processes — Requirements engineering*, 2018.
- [5] L. Bass, P. Clements, and R. Kazman, *Software Architecture in Practice*, 4th ed. Boston, MA, USA: Addison-Wesley, 2021.
- [6] A. Cockburn, *Writing Effective Use Cases*. Boston, MA, USA: Addison-Wesley, 2001.
- [7] B. F. Cooper, A. Silberstein, E. Tam, R. Ramakrishnan, and R. Sears, "Benchmarking cloud serving systems with YCSB," in *Proc. 1st ACM Symp. Cloud Comput. (SoCC)*, Indianapolis, IN, USA, 2010, pp. 143–154.
- [8] PostgreSQL Global Development Group, "JSON types," *PostgreSQL Documentation*. https://www.postgresql.org/docs/current/datatype-json.html
- [9] MongoDB, Inc., "MongoDB Manual." https://www.mongodb.com/docs/manual/

---

## Registro de cambios

### 2026-12-02

Aplicación de decisiones D1–D10 (sección 7 puntos 1–7 + correcciones D8–D10). **No se renumeran IDs existentes.** Cada punto abierto de §7 queda **RESUELTO** con enlace a su ADR. No se escribe código ni specs; no se hace commit.

**ADRs creados (`docs/decisiones/`):**

- `ADR-001-sistema-operativo.md` — D1: solo Linux x86-64 nativo + Docker Engine + cgroups v2; WSL2 sin soporte validado; RNF03.
- `ADR-002-metricas-recursos.md` — D2: `MuestraRecurso` (hija de `Prueba`; id, instante monotónico ns, cpuPct, ramBytes working set sin page cache, ioLecturaBytes, ioEscrituraBytes; baseline; muestreo 1 s configurable); agregados `cpuMedia/cpuMax/ramMax/ioLecturaTotal/ioEscrituraTotal` en `Resultado`; `tamanioAlmacenamiento` `byte`→int64 bytes (datos+índices, tras checkpoint); `Dataset.tamanio` int64 bytes.
- `ADR-003-estadisticos.md` — D3: lista unificada (media, mediana, desv.estándar muestral, IC95, mín, máx, n); IC95 t de Student sobre la media; sin IC para mediana; percentiles p50/p95/p99 por prueba con **pooling** + interpolación lineal; consolidación por percentil; mínimo 5 / default 5 configurable; **pendiente** default→10 con el director; RN05+RF10+CU-10+CU-09+CU-01.
- `ADR-004-acceso-docker.md` — D4: Orquestador en contenedor + socket Docker montado; **excepción consciente a RNF08**; mitigaciones (red aislada, no-root, sin secretos en imagen, env vars); RNF07 overhead vs baseline.
- `ADR-005-escenarios.md` — D5: presets INGESTA/CONSULTA/MIXTO configurables en YAML; `clientesConcurrentes`, `mezcla`, `tamanioLote`; **closed-loop MVP**; **coordinated omission declarada**; MVP 2-3 + validador ≥1; detalles → specs 004/005/008.
- `ADR-006-durabilidad-equivalente.md` — D6: perfil estricto equivalente PG `fsync=on`+`synchronous_commit=on`+`full_page_writes=on` vs Mongo journaling+`{w:1,j:true}`; versiones pinneadas por **digest**; mapeo/no equiparables; ADR posterior spec 003; RN02 corregido.

**Propuesta (`docs/propuesta.md`):**

- **D8** CU-01: validación contra **mínimos configurables** (repeticiones=5, escenarios=1, motores=2, límites positivos); sin "al menos 5"/"dos motores" fijos. MVP 2-3 escenarios; validador acepta 1+. RN05 reescrita ("mínimo 5/por defecto 5/configurable/nunca menos de 5"; lista unificada); nota de §2.1 actualizada + pendiente default→10.
- **D3** RF10 reescrita; CU-10 paso 2 actualizado; nueva lista unificada (RN05=RF10=CU-10=CU-09).
- **D8/D10** **RF14 nuevo** "Registrar los resultados parciales y el error hasta el punto de fallo" (RN08, CU-02); IDs no renumerados.
- **D10** tabla **RNF** con **columna CU**; RNF07 con **método de verificación** (overhead vs baseline sin monitoreo); RNF03 +ADR-001; RNF08 +excepción ADR-004.
- **D9** modelo §4.1/§4.2 + diagrama Mermaid de clases:
  - `Experimento`: +semilla, +repeticiones, +limites (`LimitesRecursos` cpu/ramBytes/discoBytes), +duracionMedicion, +timeoutOperacion, +intervaloMuestreo.
  - `Escenario`: +clientesConcurrentes, +mezcla, +tamanioLote.
  - `Prueba`: +relación `Escenario`, +parametros (JSON); `Estado` +FALLIDA.
  - `ResultadoConsolidado`: +metrica, +nivelConfianza, +minimo, +maximo, +n.
  - `Dataset`: +hash; `tamanio` int64 bytes.
  - `Reporte`: +relación `Experimento`.
  - **`MuestraRecurso`** nueva (ADR-002).
- **Diagramas:** Figura 4 despliegue — Linux x86-64, límites idénticos CPU/RAM/disco, **socket Docker montado** + excepción ADR-004; §4.5 actualizado. Figura 1 (casos de uso) sin cambios sustantivos; Figura 2 actualizada; Figura 3 sin cambios; BPMN Figura 5 sin cambios.
- **D7** nota §3.3 + §7 punto 7: CU-03…CU-09 y CU-11 se especifican cada uno en su feature spec.
- **§7** puntos 1–7 marcados **RESUELTO** con enlace a ADR (1–6) / D7 (7); punto 3 mantiene referencia ADR-003; **§1.4** nota validador; §4.4/§4.6 sin cambios de fondo.
- **Sin** código, **sin** specs, **sin** commit. Pendientes explícitos: default repeticiones 5→10 (ADR-003), ADR posterior RN02 (índices/caché/compresión/read-concern) en spec 003, almacén de resultados en `002-almacen-resultados`, hallazgos adicionales no incluidos en D1–D10 (no aplicados aquí).
