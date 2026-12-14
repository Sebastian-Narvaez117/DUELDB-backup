# Design

## Context

Feature A dejó `Experimento` y `Prueba` generados, repositorios CRUD y la CLI `experiment create/list/show/update/delete`, con RN09 ya activo ante cualquier `Prueba` vinculada. Ver `proposal.md` (Why) y `specs/ejecucion-experimento/spec.md` (comportamiento). Este diseño no toca el modelo generado, el esquema ni los repositorios.

## Goals / Non-Goals

**Goals:** interfaz común de motores con un motor simulado cíclico; orquestador del plan con compuerta RN06; persistencia de cada intento como `Prueba`; comando `run` con errores `campo: motivo`. **Non-Goals:** motores reales, métricas, estadísticos, reportes, reanudación tras parada, control de re-ejecuciones.

## Decisions

1. **D1 Interfaz común y motor simulado (`motores.py`, nuevo).** `typing.Protocol InterfazMotor` con `ejecutar_intento(motor: MotorBD, escenario: Escenario) -> float` (devuelve la `tasaError`). `MotorSimulado(tasas)` guarda la secuencia y un índice; cada llamada devuelve `tasas[indice % len(tasas)]` e incrementa. Una sola instancia por ejecución, compartida por todos los motores del experimento: el ciclo no se reinicia por combinación. Cumple RNF05 (otro motor implementa la interfaz sin tocar el núcleo). *Alt:* reiniciar el ciclo por motor, no; la lista es entrada única de la ejecución.
2. **D2 Orquestador (`orquestador.py`, nuevo).** `Orquestador(conn, motor)` con `ejecutar(experimento) -> Resumen(validas, descartadas)`. Recorre `motores × escenarios × 1..repeticiones` en orden; por objetivo: `descartes_objetivo=0` y bucle hasta válida o hasta `descartes_objetivo >= experimento.maxDescartes`, caso en el que persiste el último intento y lanza `DescartesAgotados` con motor, escenario, repetición y cuenta. La comparación es estricta: `tasa < experimento.umbralError` (RN06); nada de `repeticiones`, `umbralError` ni `maxDescartes` hardcodeado: todo sale del `Experimento` (RN05).
3. **D3 Persistencia por intento.** Cada intento se construye como `Prueba` del modelo existente (`id=0` provisional, que el repo sustituye; `experimentoId`; `numRepeticion` = objetivo; `fechaInicio`/`fechaFin` = `datetime.now(UTC)` antes/después de `ejecutar_intento`, con `fin >= inicio`; `estado` `VALIDA`/`DESCARTADA`) y se guarda con `PruebaRepo.create` + `commit` inmediato de la conexión SQLite. `parametros` exacto: `{"motor": motor.nombre, "escenario": escenario.nombre, "tasaError": tasa, "motivo": ""}` si válida, o `"motivo": "tasaError {tasa} no es menor que umbralError {umbral}"` si descartada. Ese `commit` antes de continuar garantiza que la parada por `maxDescartes` conserva lo guardado (RNF06) y activa RN09 ya existente (`exists_by_experimento` en `update`/`delete`, sin cambios).
4. **D4 CLI `run`.** En `cli.py`, comando `experiment run` con argumento `<id>` entero y opción `--tasas-error` leída como texto (`required=False`) para controlar el mensaje: se trocea por comas, se ignoran espacios y el primer token vacío, no numérico (`float()`), no finito (`math.isfinite`) o fuera de `[0, 1]` produce `ClickException("tasas-error: <motivo>")` antes de abrir la base. Después se carga el `Experimento`; si no existe, `id: no existe un Experimento con id=<id>` (mismo patrón `CAMPO_ID` de Feature A), sin guardar nada. `DescartesAgotados` se traduce a `ClickException("maxDescartes: motor=<m> escenario=<e> repeticion=<r> descartes=<n>")`; en éxito imprime `id: <id>`, `validas: <n>`, `descartadas: <m>` y sale 0. Sin traceback en ningún error.
5. **D5 Sin dependencias ni generación nueva.** Solo stdlib (`typing`, `math`, `datetime`) + `click` y los repositorios existentes; no se regenera el modelo ni se añaden campos a `Prueba`: la trazabilidad mínima de esta feature vive en `parametros` (RN08 completo queda fuera). Una decisión de alcance de `maxDescartes` tocaría la interpretación señalada en `proposal.md`; no se edita `docs/propuesta.md`, los ADR ni `openspec/config.yaml`, y si hiciera falta ADR se propondrá sin crearlo aquí.

## Risks / Trade-offs

- Lectura de `maxDescartes` por objetivo en curso (vs. acumulada por combinación o total): es la fijada en la proposal para aprobación; si se cambia, cambia D2 y sus pruebas.
- `maxDescartes <= 0` en experimentos ya guardados (la entidad de Feature A no lo acota): rige el primer `DESCARTADA` y se detiene; una primera válida no detiene nada. No se añade validación nueva al `Experimento` en este change.
- Comparación en coma flotante directa (`tasa < umbralError`, sin épsilon): la igualdad exacta descarta (RN06); las pruebas deben usar valores inequívocos salvo el caso deliberado de igualdad.
- Una parada deja válidas parciales y RN09 impide corregir el `Experimento`: la salida es re-ejecutar con otras `--tasas-error`, lo que añade `Prueba` nuevas sin control de versión de ejecución (fuera de alcance).
- `commit` por intento: coste irrelevante con motor simulado; a cambio, ningún intento queda en una transacción abierta ante una parada.

## Migration Plan

Sin migración de esquema ni de datos. Implementación posterior: primero las pruebas de `MotorSimulado`, orquestador y CLI `run`; después `pytest` completo y `openspec validate ejecucion-con-validacion --strict`. Rollback: retirar `motores.py`, `orquestador.py` y el comando `run`; las `Prueba` ya guardadas seguirían bloqueando RN09, igual que en Feature A.
