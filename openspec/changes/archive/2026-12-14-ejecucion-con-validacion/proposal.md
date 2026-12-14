# Proposal

## Why

Feature A `esqueleto-cli-config` ya define y administra el `Experimento`, pero ninguna prueba se ejecuta: falta el proceso de negocio que recorra el plan, valide cada intento y repita los inválidos. Este change es **Feature B `ejecucion-con-validacion`**: ejecución simulada con compuerta de validez (RN05, RN06), sin motores reales.

## What Changes

- Nuevo comando `dueldb experiment run <id> --tasas-error <t1,t2,...>`: recorre `motores × escenarios × repeticiones` del `Experimento` en el orden declarado.
- Un motor simulado tras una interfaz común de motores (RNF05) consume las tasas de error cíclicamente, una por intento. Sin PostgreSQL, MongoDB ni Docker.
- Compuerta RN06: intento válido si `tasaError < umbralError` del experimento; si no, se guarda como `DESCARTADA` y se repite el mismo objetivo. Solo las `VALIDA` completan repeticiones (RN05).
- Al llegar a `maxDescartes` de la combinación en curso se detiene toda la ejecución: salida distinta de 0 y mensaje `maxDescartes: <motivo>`. Lo ya guardado permanece.
- Cada intento se guarda como `Prueba` (`VALIDA` o `DESCARTADA`, `motivo`, `tasaError`) vinculada al experimento, reutilizando el modelo y los repositorios de Feature A; con cualquier `Prueba` vinculada, RN09 bloquea después `update` y `delete`.
- Errores sin ejecutar intentos: experimento inexistente → `id: <motivo>`; tasa ausente, no numérica o fuera de `[0, 1]` → `tasas-error: <motivo>`.

## Capabilities

### New Capabilities

- `ejecucion-experimento`: ejecutar un `Experimento` con motor simulado, validar cada intento contra `umbralError`, descartar y repetir (RN05, RN06), persistir cada intento como `Prueba` y activar RN09 (RF09, RF10; CU-02, CU-07, CU-08; RNF04, RNF05).

### Modified Capabilities

- Ninguna: `configuracion-experimento` ya prevé que Feature B crea la `Prueba` ejecutada que activa RN09; no cambia ningún requisito suyo.

## Impact

- Solo `openspec/` en este paso. En la implementación: paquete `src/dueldb` (módulos de motores y orquestación, comando `run` en la CLI) y `tests/` espejando `src/`. Sin cambios en el modelo generado, el esquema ni los repositorios de Feature A.
- Fuera de alcance: motores reales, aprovisionamiento, dataset, calentamiento, métricas (RN07), estadísticos y reportes (RN05/RF10 en su parte de consolidación, RF12), registro RN08 completo, reanudación tras una parada y re-ejecución idempotente de un experimento ya ejecutado.
- Sin conflicto que exija editar `docs/propuesta.md` ni los ADR: se usa el `maxDescartes` configurable del `Experimento` en vez del «3» literal de RN06/CU-02, que queda como valor histórico por defecto. La lectura de «esa combinación» se fija en la tabla siguiente para aprobación.

## Supuestos para aprobar de una vez

| Supuesto | Valor o implicación propuesta |
|---|---|
| Comando | `dueldb experiment run <id> --tasas-error <t1,t2,...>`; `--tasas-error` obligatorio, lista no vacía, tokens separados por comas (espacios alrededor se ignoran) |
| Orden del plan | Motores en el orden del `Experimento`, luego escenarios en su orden, luego repeticiones `1..repeticiones` |
| Ciclo de tasas | Una única secuencia cíclica compartida por toda la ejecución, en orden de intentos; envuelve al final y no se reinicia por motor, escenario ni repetición |
| Validez (RN06) | Válida si `tasaError < umbralError` (estricto; la igualdad descarta). El motor simulado no produce fallos de entorno: la única causa de descarte es la tasa |
| `maxDescartes` | Contador por combinación motor × escenario × repetición en curso: suma los intentos `DESCARTADA` de ese objetivo y se reinicia al completarlo con una válida o al pasar a la siguiente combinación; al alcanzarlo se detiene sin completar el plan |
| `Prueba` guardada | Modelo existente, sin campos nuevos: `estado` `VALIDA`/`DESCARTADA`, `numRepeticion` = repetición objetivo, y `parametros` con `motor`, `escenario`, `tasaError`, `motivo` (vacío si válida) |
| Persistencia | Cada intento se guarda al terminar, antes de decidir el siguiente; una parada por `maxDescartes` no deshace lo guardado (RNF06) |
| Éxito | Salida 0 solo al completar el plan: `motores × escenarios × repeticiones` pruebas `VALIDA`, más las `DESCARTADA` que hubo |
| Errores previos | `id` inexistente o `--tasas-error` inválido: no se ejecuta ningún intento ni se guarda ninguna `Prueba` |
| RN09 | Desde el primer intento guardado (aunque sea `DESCARTADA`), `update` y `delete` quedan bloqueados; sin cambios en Feature A |

## Preguntas abiertas

Ninguna sobre lo alcanzado por la tabla anterior. Si al aprobar se prefiere otra lectura de `maxDescartes` (por combinación motor × escenario acumulando entre repeticiones, o total del experimento), se ajustan specs, diseño y tareas antes de implementar.
