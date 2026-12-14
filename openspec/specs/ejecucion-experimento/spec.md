# ejecucion-experimento Specification

## Purpose

Ejecutar un `Experimento` existente con un motor simulado, validar cada intento contra `umbralError`, repetir los inválidos hasta completar las repeticiones válidas o alcanzar `maxDescartes`, y guardar cada intento como `Prueba` vinculada. [RF09, RF10, RN05, RN06, RN09; CU-02, CU-07, CU-08]

## Requirements

### Requirement: Comando `run` con validación previa de entradas

El sistema SHALL exponer `dueldb experiment run <id> --tasas-error <t1,t2,...>`. Antes de cualquier intento SHALL comprobar que el experimento existe y que la lista no está vacía y cada tasa es un número entre 0 y 1 inclusive; si no, SHALL rechazar con `campo: motivo` y salida distinta de 0, sin guardar ninguna `Prueba`. [RF09; CU-02; RNF04]

#### Scenario: Experimento inexistente

- **WHEN** se ejecuta `run <id>` con un `id` sin experimento asociado
- **THEN** la salida es distinta de 0, el mensaje comienza con `id: ` y no se guarda ninguna `Prueba`

#### Scenario: Tasa inválida o ausente

- **WHEN** falta `--tasas-error`, la lista está vacía o alguna tasa no es numérica o está fuera de `[0, 1]`
- **THEN** la salida es distinta de 0, el mensaje comienza con `tasas-error: ` y no se ejecuta ningún intento

### Requirement: Plan motor × escenario × repetición y ciclo de tasas

El sistema SHALL recorrer los motores y escenarios del `Experimento` en su orden declarado y, dentro de cada combinación, las repeticiones objetivo `1..repeticiones`. Un motor simulado, detrás de una interfaz común de motores, SHALL consumir una tasa por intento de una única secuencia cíclica compartida por toda la ejecución, que envuelve sin reiniciarse por combinación. [RN05; RF10; CU-02; RNF05]

#### Scenario: Orden del plan y envoltura del ciclo

- **WHEN** el plan es 2 motores × 1 escenario × 5 repeticiones, `umbralError=0.6` y `--tasas-error 0.1,0.2,0.5`
- **THEN** las 10 primeras `Prueba` guardadas recorren el primer motor (repeticiones 1 a 5) y luego el segundo, con `tasaError` 0.1, 0.2, 0.5, 0.1, 0.2, 0.5, 0.1, 0.2, 0.5, 0.1 en ese orden

### Requirement: Compuerta de validez RN06 y repetición

El sistema SHALL marcar el intento como válido solo si `tasaError < umbralError` del experimento; en caso contrario SHALL guardarlo como `DESCARTADA` y repetir el mismo objetivo. Solo las pruebas `VALIDA` SHALL contar para completar las repeticiones de cada combinación motor × escenario. [RN05, RN06; RF09; CU-07, CU-08]

#### Scenario: Descarte y repetición hasta válida

- **WHEN** `umbralError=0.01` y la primera tasa de un objetivo es 0.5 seguida de 0.001
- **THEN** se guarda una `DESCARTADA` con `tasaError=0.5` y a continuación la `VALIDA` de esa repetición; al terminar, cada combinación tiene exactamente `repeticiones` pruebas `VALIDA`

#### Scenario: Igualdad con el umbral descarta

- **WHEN** la tasa de un intento es igual a `umbralError`
- **THEN** el intento se guarda como `DESCARTADA`, no como `VALIDA`

### Requirement: Parada al alcanzar `maxDescartes`

El sistema SHALL contar las `DESCARTADA` de la combinación motor × escenario × repetición en curso, reiniciando la cuenta al completarse una válida o al pasar a la siguiente combinación. Al alcanzar `maxDescartes` SHALL detener la ejecución completa, con salida distinta de 0 y mensaje `maxDescartes: <motivo>` que identifique la combinación, sin ejecutar intentos posteriores y conservando lo ya guardado. [RN06; RF09; CU-08; RNF06]

#### Scenario: Parada tras `maxDescartes` descartes

- **WHEN** todas las tasas son 0.5, `umbralError=0.01` y `maxDescartes=3`
- **THEN** se guardan exactamente 3 `DESCARTADA` de la primera combinación, no se ejecuta ningún intento más, la salida es distinta de 0 y el mensaje comienza con `maxDescartes: `

#### Scenario: La cuenta se reinicia por objetivo completado

- **WHEN** cada repetición descarta una vez y luego valida, con `maxDescartes=2`
- **THEN** la ejecución completa el plan con salida 0, porque ningún objetivo en curso acumula 2 descartes

### Requirement: Registro de cada intento como `Prueba` y bloqueo RN09

El sistema SHALL guardar cada intento al terminar como `Prueba` vinculada al experimento, con `estado` `VALIDA` o `DESCARTADA`, `numRepeticion` igual al objetivo, y `parametros` con `motor`, `escenario`, `tasaError` y `motivo` (vacío si válida; si descartada, no vacío e indicando que la tasa no es menor que `umbralError`). Con cualquier `Prueba` vinculada, RN09 SHALL bloquear `update` y `delete` del experimento. [RN06, RN09; RF09; CU-02; RNF06]

#### Scenario: Intento registrado con su tasa y motivo

- **WHEN** un intento con tasa 0.5 y `umbralError=0.01` termina
- **THEN** existe una `Prueba` `DESCARTADA` vinculada al experimento con `parametros.tasaError=0.5`, `parametros.motor` y `parametros.escenario` de la combinación, y `parametros.motivo` no vacío

#### Scenario: RN09 bloquea tras ejecutar

- **WHEN** el experimento ya tiene alguna `Prueba` guardada por `run` y se solicita `update` o `delete`
- **THEN** la operación se rechaza sin cambios y el experimento permanece intacto
