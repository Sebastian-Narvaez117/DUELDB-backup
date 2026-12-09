# Tasks

## 1. Preparación y decisiones (documentación)

- [ ] 1.1 **Objetivo.** Escribir `docs/decisiones/ADR-007-cli-framework.md`.
  **Objetivo.** Escribir `docs/decisiones/ADR-008-validacion-configuracion.md`.
  **IDs que cubre.** CU-01, RF01, RNF04, RNF05, RNF08; D4/D8; ADR-007/008.
  **Verificación.** `check_adr007_format`, `check_adr008_format`, `check_adr_ids`, `check_no_contradictions`, `openspec validate esqueleto-cli-config --strict`, `pytest`.
  **Criterio de hecho.** Es la primera tarea.
  **Criterio de hecho.** Solo documentación; formato ADR-001…006.
  **Criterio de hecho.** Secciones presentes: título, Estado, Fecha, Relacionado, Contexto, Decisión, Alternativas descartadas, Consecuencias.
  **Criterio de hecho.** ADR-007 registra `click`, versión `==`, `dueldb`, `dueldb validate`, `dueldb validate <experimento.yaml>`.
  **Criterio de hecho.** ADR-007 lista `argparse`, `Typer` como alternativas descartadas.
  **Criterio de hecho.** ADR-008 registra `pydantic` v2, modo estricto, sin coerción de tipos.
  **Criterio de hecho.** ADR-008 registra `ConfigDict(strict=True)`, `model_validate(..., strict=True)`, `Field(strict=True)`.
  **Criterio de hecho.** ADR-008 registra `ValidationError`, `errors()`, ruta de campo `loc`, motivo `msg`, `campo + motivo`.
  **Criterio de hecho.** ADR-008 registra rechazo, permitir corregir, no registrar si inválido, campo obligatorio ausente.
  **Criterio de hecho.** ADR-008 registra mínimos, rango, `repeticiones=5`, `escenarios=1`, `motores=2`, `mínimo permitido repeticiones=5`, límites positivos.
  **Criterio de hecho.** ADR-008 lista `jsonschema`, validación manual como alternativas descartadas.
  **Criterio de hecho.** ADR-008 registra cross-field checks propios sin coerción.
  **Criterio de hecho.** No se escribe código.
  **Criterio de hecho.** No se toca `docs/propuesta.md`.
  **Criterio de hecho.** No se modifican ADR-001…006.
  **Criterio de hecho.** `design.md`, `proposal.md`, `specs`, `tasks` no contradicen `click`, `pydantic`, `dueldb validate`, `tests/`, `safe_load`.
  **Criterio de hecho.** Proyecto compila + tests pasan si existen; `pytest` sigue pasando.

- [ ] 1.2 **Objetivo.** Usar `tests/` como carpeta de pruebas.
  **Objetivo.** Eliminar el directorio vacío `test/`.
  **IDs que cubre.** CU-01; RNF04; AGENTS; D1.
  **Verificación.** `check_test_dir_absent`, `check_tests_dir_present`, `check_agents_tests`, `tests/`, `pytest`.
  **Criterio de hecho.** `test/` se elimina solo si está vacío.
  **Criterio de hecho.** No se borra nada no vacío.
  **Criterio de hecho.** `tests/` existe.
  **Criterio de hecho.** `AGENTS.md` §estructura dice `tests/`.
  **Criterio de hecho.** `AGENTS.md` no queda con referencias a `test/`.
  **Criterio de hecho.** `AGENTS.md` se corrige solo si hay inconsistencia real.
  **Criterio de hecho.** No hace falta ADR.
  **Criterio de hecho.** Proyecto compila + `pytest` pasa.

- [ ] 1.3 **Objetivo.** Crear esqueleto del proyecto + CLI `dueldb validate`.
  **Objetivo.** Preparar paquete Python reproducible con versiones exactas `==`.
  **IDs que cubre.** CU-01, RF01, RNF04, RNF05, RNF08; ADR-007/008; D1/D2/D3/D4; §1.
  **Verificación.** `test_dueldb_help`, `test_dueldb_validate_help`, `test_dueldb_validate_no_implementado`, `test_cli_entry_point`, `test_pyproject_exact_pins`, `check_pip_install`, `check_pip_check`, `pytest`, `check_compile`.
  **Criterio de hecho.** `pyproject.toml` usa Python 3.12+.
  **Criterio de hecho.** `pyproject.toml` incluye `src/dueldb`.
  **Criterio de hecho.** `pyproject.toml` incluye `pytest`.
  **Criterio de hecho.** `pyproject.toml` incluye `click` con versión exacta `==`.
  **Criterio de hecho.** `pyproject.toml` incluye `pydantic` v2 con versión exacta `==`.
  **Criterio de hecho.** `pyproject.toml` incluye `PyYAML` con versión exacta `==`.
  **Criterio de hecho.** `pyproject.toml` incluye `pytest` con versión exacta `==`.
  **Criterio de hecho.** Todas las dependencias declaradas usan `==`, no rangos, no `>=`, no `*`, no versiones mutables.
  **Criterio de hecho.** Hay lockfile si el empaquetado lo soporta.
  **Criterio de hecho.** Paquete `dueldb`, `src/dueldb`, `src/dueldb/cli.py`, `tests/`, `experiments/`.
  **Criterio de hecho.** Punto de entrada `dueldb`.
  **Criterio de hecho.** `dueldb` registra `validate`.
  **Criterio de hecho.** `dueldb validate <experimento.yaml>` queda registrado.
  **Criterio de hecho.** `dueldb validate` en esta tarea queda como comando que imprime `no implementado`.
  **Criterio de hecho.** `dueldb validate` sale con código distinto de cero.
  **Criterio de hecho.** `dueldb validate` NO conecta aún con el módulo `configuracion`; eso es tarea 3.1.
  **Criterio de hecho.** `dueldb validate` no usa `argparse`, `Typer`, `jsonschema`, validación manual, ni otra CLI.
  **Criterio de hecho.** Nada hardcodeado; no credenciales; no secretos en imagen, código ni YAML versionado.
  **Criterio de hecho.** `pip install -e .`, `pip check`, `dueldb --help`, `dueldb validate --help`, `pytest`, compilación pasan.

## 2. Modelo + validación de configuración (TDD)

- [ ] 2.1 **Objetivo.** Definir experimento declarativo válido.
  **Objetivo.** Conservar `semilla`, `motores`, `escenarios`, `límites`, `clientesConcurrentes`, umbrales sin inventar requisitos.
  **IDs que cubre.** Req Definir experimento; Req Semilla; CU-01 p.1, RF01, RNF04; RN03/RNF01; ADR-005; ADR-008.
  **Pruebas (nombres).** `test_definir_experimento_valido`, `test_campos_obligatorios`, `test_semilla_entera`, `test_semilla_conservada`, `test_motores`, `test_escenario_nombre`, `test_escenario_tipo`, `test_clientes_concurrentes`, `test_limites`, `test_parametros_conservados`.
  **Criterio de hecho.** Se escribe primero la prueba.
  **Criterio de hecho.** Modelo `BaseModel` inmutable `Experimento`/`Escenario`.
  **Criterio de hecho.** `tipo` es INGESTA, CONSULTA o MIXTO.
  **Criterio de hecho.** `Escenario` incluye `nombre`, `tipo`, `clientesConcurrentes`.
  **Criterio de hecho.** `motores`, `semilla`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `repeticiones`, `umbralError`, `maxDescartes`, `mínimos`, `umbrales` existen.
  **Criterio de hecho.** `limites` incluye `cpu`, `ramBytes`, `discoBytes`.
  **Criterio de hecho.** `semilla` es entero.
  **Criterio de hecho.** Campos con default opcionales y campos obligatorios sin default son verificados.
  **Criterio de hecho.** Prueba rojo→verde, `pytest`, proyecto compila + tests pasan.

- [ ] 2.2 **Objetivo.** Validar estructura + rangos con `campo + motivo`.
  **Objetivo.** Rechazar sin registrar y permitir corregir.
  **IDs que cubre.** Req Validación estructura/rango; Req Validación; CU-01 p.2 + 2a; RNF04; ADR-008.
  **Pruebas (nombres).** `test_campo_tipo_invalido`, `test_campo_rango_invalido`, `test_campo_obligatorio_ausente`, `test_error_indica_campo_y_motivo`, `test_no_registra_si_invalido`, `test_permitir_corregir`, `test_campo_motivo_anidado`, `test_agrega_todos_los_errores`, `test_no_coercion`, `test_no_valores_inventados`, `test_validation_error_mapeado`.
  **Criterio de hecho.** Se escribe primero la prueba.
  **Criterio de hecho.** `ValidationError` se convierte a errores `campo + motivo`.
  **Criterio de hecho.** `loc` se renderiza como ruta de campo.
  **Criterio de hecho.** `msg` se renderiza como motivo.
  **Criterio de hecho.** `type`, `input`, `ctx`, `url` pueden incluirse sin ocultar `loc` + `msg`.
  **Criterio de hecho.** Errores anidados conservan ruta punto.
  **Criterio de hecho.** Todos los errores válidos se agregan.
  **Criterio de hecho.** No registrar si inválido.
  **Criterio de hecho.** Flujo alternativo CU-01 2a.
  **Criterio de hecho.** Prueba rojo→verde + `pytest`.

- [ ] 2.3 **Objetivo.** Validar `tipo` de escenario.
  **Objetivo.** Rechazar tipos fuera de INGESTA, CONSULTA, MIXTO.
  **IDs que cubre.** Req Tipo de escenario; CU-01; ADR-005.
  **Pruebas (nombres).** `test_tipo_escenario_invalido`, `test_tipo_escenario_valido`, `test_tipo_escenario_error_campo_motivo`, `test_no_inventa_tipos`.
  **Criterio de hecho.** Se escribe primero la prueba.
  **Criterio de hecho.** `tipo` INGESTA se acepta.
  **Criterio de hecho.** `tipo` CONSULTA se acepta.
  **Criterio de hecho.** `tipo` MIXTO se acepta.
  **Criterio de hecho.** `tipo` inválido se rechaza con campo + motivo.
  **Criterio de hecho.** No se inventan tipos.
  **Criterio de hecho.** `pytest` pasa.

- [ ] 2.4 **Objetivo.** Validar mínimos configurables sin constantes ocultas.
  **Objetivo.** Rechazar `repeticiones<min`, `motores<min`, `escenarios<min`, `limites<=0`.
  **IDs que cubre.** Req Mínimos configurables; CU-01 p.2; RN05; RN01; D8; §2.1; openspec `specs`.
  **Pruebas (nombres).** `test_repeticiones_por_debajo_del_minimo`, `test_repeticiones_minimo_aceptado`, `test_un_solo_escenario`, `test_cero_escenarios`, `test_menos_de_dos_motores`, `test_dos_motores`, `test_limites_no_positivos`, `test_minimos_leidos_de_configuracion`, `test_minimo_permitido_repeticiones`, `test_minimos_no_son_constantes`, `test_limites_positivos`.
  **Criterio de hecho.** Se escribe primero la prueba.
  **Criterio de hecho.** `repeticiones=5`, `escenarios=1`, `motores=2`, límites positivos.
  **Criterio de hecho.** `mínimo permitido repeticiones=5`.
  **Criterio de hecho.** `por defecto 5`.
  **Criterio de hecho.** `mínimos` se re-leen de la configuración.
  **Criterio de hecho.** `mínimos` no están fijados en el texto.
  **Criterio de hecho.** `mínimos` + `umbrales` permiten sobreescritura.
  **Criterio de hecho.** `escenarios==1` se acepta.
  **Criterio de hecho.** `motores==2` se acepta.
  **Criterio de hecho.** Error contiene campo + motivo.
  **Criterio de hecho.** Prueba rojo→verde + `pytest` + `grep` sin constantes hardcodeadas.

- [ ] 2.5 **Objetivo.** Expresar todo umbral numérico como parámetro configurable.
  **Objetivo.** No usar constantes fijas para repeticiones, error, descartes, timing, mínimos.
  **IDs que cubre.** Req Umbrales como parámetros; RN04, RN05, RN06, CU-01; ADR-002; ADR-003 pendiente; openspec.
  **Pruebas (nombres).** `test_umbrales_con_default_omitidos_usan_default`, `test_umbrales_omitidos_usan_default`, `test_campo_obligatorio_sin_default_ausente`, `test_campos_obligatorios_sin_default`, `test_duracion_warmup_obligatoria`, `test_duracion_medicion_obligatoria`, `test_timeout_operacion_obligatorio`, `test_repeticiones_default_5`, `test_umbral_error_default_1`, `test_max_descartes_default_3`, `test_intervalo_muestreo_default_1s`, `test_umbral_sobreescrito`, `test_ningun_umbral_fijo`, `test_defaults_documentados`, `test_duracion_warmup_validada`, `test_duracion_medicion_validada`, `test_timeout_operacion_validado`, `test_intervalo_muestreo_validado`.
  **Criterio de hecho.** Se escribe primero la prueba.
  **Criterio de hecho.** Defaults SOLO `repeticiones=5`, `umbralError=1%`, `maxDescartes=3`, `intervaloMuestreo=1s`.
  **Criterio de hecho.** `repeticiones`, `umbralError`, `maxDescartes`, `intervaloMuestreo`, `mínimos`, `duracionWarmup`, `duracionMedicion`, `timeoutOperacion` no son constantes fijas.
  **Criterio de hecho.** `duracionWarmup`, `duracionMedicion`, `timeoutOperacion` son OBLIGATORIOS.
  **Criterio de hecho.** `duracionWarmup`, `duracionMedicion`, `timeoutOperacion` no tienen valor por defecto.
  **Criterio de hecho.** `duracionWarmup`, `duracionMedicion`, `timeoutOperacion` omitidos → error `campo + motivo`, no default.
  **Criterio de hecho.** `duracionWarmup`, `duracionMedicion`, `timeoutOperacion` se definirán en el change que los use.
  **Criterio de hecho.** Campos con default omitidos usan `repeticiones=5`, `umbralError=1%`, `maxDescartes=3`, `intervaloMuestreo=1s`.
  **Criterio de hecho.** Campos con default + valor válido usan valor provisto.
  **Criterio de hecho.** `intervaloMuestreo=1s`, `umbralError=1%`, `maxDescartes=3`, `repeticiones=5` quedan documentados.
  **Criterio de hecho.** `duracionWarmup`, `duracionMedicion`, `timeoutOperacion`, `intervaloMuestreo`, `repeticiones`, `umbralError`, `maxDescartes`, `mínimos` se validan rango si tienen valor.
  **Criterio de hecho.** Pendiente ADR-003 5→10 no se aplica.
  **Criterio de hecho.** `pytest` pasa.

- [ ] 2.6 **Objetivo.** Registrar experimento válido.
  **Objetivo.** Conservar parámetros declarados sin registrar pruebas incompletas.
  **IDs que cubre.** Req Registrar experimento; CU-01 p.3; RNF04; RNF08; persistencia RN08 diferida.
  **Pruebas (nombres).** `test_registra_experimento`, `test_parametros_conservados`, `test_no_registra_si_invalido`, `test_no_secretos`, `test_no_credenciales`, `test_registro_no_persistente`.
  **Criterio de hecho.** Se escribe primero la prueba.
  **Criterio de hecho.** Experimento válido queda registrado.
  **Criterio de hecho.** Parámetros declarados se conservan.
  **Criterio de hecho.** No registrar si inválido.
  **Criterio de hecho.** No secretos.
  **Criterio de hecho.** Credenciales solo por variables de entorno si alguna capa las necesita.
  **Criterio de hecho.** Persistencia completa RN08 pertenece a `almacen-resultados`.
  **Criterio de hecho.** `pytest` pasa.

- [ ] 2.7 **Objetivo.** Generar plan de pruebas `motores × escenarios × repeticiones`.
  **Objetivo.** No ejecutar pruebas ni incluir descartadas.
  **IDs que cubre.** Req Plan de pruebas; CU-01 p.4; RN05; RN06 diferida; RNF01.
  **Pruebas (nombres).** `test_plan_motor_escenario_repeticion`, `test_conteo_m_e_r`, `test_sin_ejecucion`, `test_repeticiones_válidas_previstas`, `test_plan_orden_estable`.
  **Criterio de hecho.** Se escribe primero la prueba.
  **Criterio de hecho.** Producto cartesiano `motores × escenarios × repeticiones`.
  **Criterio de hecho.** Conteo M×E×R.
  **Criterio de hecho.** `repeticiones` listadas son válidas previstas.
  **Criterio de hecho.** No se ejecuta ningún escenario.
  **Criterio de hecho.** Ordering y coordinated omission pertenecen a `orquestador-repeticion-validacion`.
  **Criterio de hecho.** RN06 pertenece a `orquestador-repeticion-validacion`.
  **Criterio de hecho.** `pytest` pasa.

## 3. CLI `dueldb validate`

- [ ] 3.1 **Objetivo.** Ejecutar `dueldb validate <experimento.yaml>` con experimento válido.
  **Objetivo.** Leer YAML con `yaml.safe_load`, registrar + mostrar plan.
  **IDs que cubre.** CU-01, RF01, RNF04; ADR-007/008; Req Definir; Req Registrar; Req Plan.
  **Pruebas (nombres).** `test_validate_yaml_valido`, `test_validate_registra`, `test_validate_muestra_plan`, `test_validate_lee_safe_load`, `test_validate_no_tags`, `test_validate_no_eval`, `test_exit_0`, `test_cli_help`, `test_dueldb_validate_command`, `test_output_mensajes_claros`, `test_ejemplo_valido`.
  **Criterio de hecho.** Se escribe primero la prueba.
  **Criterio de hecho.** `dueldb validate <experimento.yaml>`.
  **Criterio de hecho.** Siempre `yaml.safe_load`.
  **Criterio de hecho.** No `eval`.
  **Criterio de hecho.** No YAML tags.
  **Criterio de hecho.** Output registra experimento.
  **Criterio de hecho.** Output muestra plan `motores × escenarios × repeticiones`.
  **Criterio de hecho.** Salida stderr/stdout consistente.
  **Criterio de hecho.** No registro persistente.
  **Criterio de hecho.** No DB/Docker.
  **Criterio de hecho.** No secretos.
  **Criterio de hecho.** `--help`, `pytest`, comando real con ejemplo válido pasan.
  **Criterio de hecho.** Prueba rojo→verde.

- [ ] 3.2 **Objetivo.** Rechazar YAML inválido con `campo + motivo` + corrección.
  **Objetivo.** Cubrir errores schema + YAML malformado + tipo + mínimos.
  **IDs que cubre.** CU-01 p.2 + 2a; RNF04; ADR-008; Req Validación; Req Mínimos; Req Tipo escenario.
  **Pruebas (nombres).** `test_validate_yaml_invalido`, `test_cli_campo_motivo`, `test_cli_campo_obligatorio`, `test_cli_tipo_invalido`, `test_cli_minimos`, `test_exit_nonzero`, `test_no_registra`, `test_yaml_malformado_campo`, `test_cli_permitir_corregir`, `test_cli_errores_json_o_texto`, `test_cli_sin_traceback`, `test_cli_sin_coercion`, `test_cli_corregir_reintentar`, `test_ejemplo_invalido`.
  **Criterio de hecho.** Se escribe primero la prueba.
  **Criterio de hecho.** Salida error con `campo + motivo`.
  **Criterio de hecho.** `loc` + `msg`.
  **Criterio de hecho.** Ruta de campo + motivo.
  **Criterio de hecho.** No `stack`, no `traceback`.
  **Criterio de hecho.** No coerción.
  **Criterio de hecho.** No valores inventados.
  **Criterio de hecho.** Salida `stderr`/`stdout` consistente.
  **Criterio de hecho.** Exit code no-cero.
  **Criterio de hecho.** No registra prueba inválida.
  **Criterio de hecho.** Re-run con corregido → éxito.
  **Criterio de hecho.** Flujo CU-01 2a.
  **Criterio de hecho.** YAML malformado vs schema inválido informan `campo + motivo`.
  **Criterio de hecho.** Campo obligatorio ausente se reporta.
  **Criterio de hecho.** `dueldb validate --help`, `pytest`, comando real fallo + corrección pasan.

- [ ] 3.3 **Objetivo.** Mantener reglas transversales sin silencios.
  **Objetivo.** Verificar no constantes, no secretos, no credenciales hardcodeadas.
  **IDs que cubre.** CU-01; RF01; RNF04; RNF01; RNF08; RN03; RN05; RN06; AGENTS; openspec `apply`.
  **Pruebas (nombres).** `test_no_constantes`, `test_no_secretos_en_yaml`, `test_entorno_credenciales`, `test_umbrales_configurables`, `test_ejemplos_sin_secretos`, `test_defaults_en_un_solo_modulo`.
  **Criterio de hecho.** Se escribe primero la prueba.
  **Criterio de hecho.** Todo número umbral es configurable.
  **Criterio de hecho.** Los únicos defaults son los declarados.
  **Criterio de hecho.** Credenciales por variables de entorno.
  **Criterio de hecho.** No credenciales en código.
  **Criterio de hecho.** No secretos en YAML versionado.
  **Criterio de hecho.** No secretos en imagen.
  **Criterio de hecho.** No efectos ocultos.
  **Criterio de hecho.** `test_defaults_en_un_solo_modulo`: los valores por defecto se definen en un único módulo y los tests los importan de ahí.
  **Criterio de hecho.** Docstrings + pruebas referencian IDs `RF/RN/RNF/CU`.
  **Criterio de hecho.** Artefactos en español.
  **Criterio de hecho.** `experiments/` puede incluir `.yaml` válido + inválido sin secretos.
  **Criterio de hecho.** `pytest` + `grep` checks pasan.

## 4. Integración

- [ ] 4.1 **Objetivo.** Verificar `openspec validate`, suite completa, compilación, CLI real contra spec.
  **Objetivo.** Confirmar trazabilidad + no contradicciones + pendientes explícitos.
  **IDs que cubre.** CU-01, RF01, RNF04; §4.4; AGENTS Definición de hecho; openspec `apply`/`archive`; RN01-RN08 + RNF01-RNF08 transversales.
  **Verificación.** `pytest`, `openspec validate esqueleto-cli-config --strict`, `check_compile`, `test_dueldb_validate`, `check_each_requirement`, `check_each_scenario`, `check_no_contradictions`, `check_git_status`.
  **Criterio de hecho.** `pytest` pasa.
  **Criterio de hecho.** `openspec validate esqueleto-cli-config --strict` pasa.
  **Criterio de hecho.** `dueldb validate` funciona.
  **Criterio de hecho.** Proyecto compila.
  **Criterio de hecho.** Cada `Requirement` de `specs/configuracion-experimento/spec.md` tiene evidencia.
  **Criterio de hecho.** Cada `Scenario` de `specs/configuracion-experimento/spec.md` tiene test o verificación.
  **Criterio de hecho.** No renumerar IDs.
  **Criterio de hecho.** No renombrar `RF01`, `RNF04`, `CU-01`, `RN*`, `RNF*`, `CU-*`.
  **Criterio de hecho.** No `docs/propuesta.md`.
  **Criterio de hecho.** No ADR-001…006 modificados.
  **Criterio de hecho.** ADR-007 + ADR-008 creados por tarea 1.1.
  **Criterio de hecho.** `test/` eliminado + `tests/`.
  **Criterio de hecho.** `AGENTS` `tests/`.
  **Criterio de hecho.** Click + pydantic + `dueldb validate` + `tests/` + `safe_load` reconciliados en `design`, `proposal`, `specs`, `tasks`.
  **Criterio de hecho.** `jsonschema`, `argparse` no son decisiones vigentes.
  **Criterio de hecho.** Pendientes abiertos reportados.

## Workflow follow-up

- Aplicar una sola tarea a la vez con `openspec-apply-change` tras aprobación de spec.
- Ejecutar `openspec-verify-change` antes de `openspec-archive-change`.
- Archivar solo cuando cada requisito tenga evidencia y reportar puntos abiertos pendientes.

Cada tarea = 1 commit, ≤2 h; tras cada una el proyecto compila y pytest pasa.
