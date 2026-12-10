/* DuelDB Carbon Scientific — prototipo local navegable. Sólo datos demo; no backend real. */
(function () {
  'use strict';

  const NAV = {
    inicio: 'index.html',
    'nuevo experimento': 'nuevo-experimento.html',
    'ejecución en curso': 'ejecucion.html',
    resultados: 'resultados.html',
    históricos: 'historicos.html',
    configuración: 'configuracion.html',
  };

  const NAV_ALIASES = {
    home: 'index.html',
    add_circle: 'nuevo-experimento.html',
    play_circle: 'ejecucion.html',
    bar_chart: 'resultados.html',
    history: 'historicos.html',
    settings: 'configuracion.html',
  };

  const POSITIVE_NUMBER_IDS = [
    'cpu-limit', 'ram-limit', 'disk-limit', 'ds-seed', 'ds-events', 'ds-size',
    'warmup', 'measure', 'timeout', 'sampling', 'max-discards',
  ];

  const STATE_EXPLANATIONS = {
    válida: 'Prueba válida: tasa de error < 1 %, sin fallos de entorno y repeticiones válidas; prototipo con datos demo.',
    valida: 'Prueba válida: tasa de error < 1 %, sin fallos de entorno y repeticiones válidas; prototipo con datos demo.',
    valid: 'Prueba válida: error < 1 % y sin fallos de entorno; prototipo con datos demo.',
    descartada: 'Prueba descartada: no cuenta; se repite desde estado limpio; máximo 3 descartes por configuración.',
    discarded: 'Prueba descartada: no cuenta; se repite desde estado limpio; máximo 3 descartes por configuración.',
    fallida: 'Prueba fallida: hay error registrado hasta el punto de fallo; no se oculta.',
    failed: 'Prueba fallida: hay error registrado hasta el punto de fallo; no se oculta.',
    'en curso': 'Prueba en curso; métricas parciales no son reporte consolidado.',
    running: 'Prueba en curso; métricas parciales no son reporte consolidado.',
    pendiente: 'Prueba pendiente; aún no tiene resultados.',
  };

  let toastTimer = null;

  function qs(selector, root) { return (root || document).querySelector(selector); }
  function qsa(selector, root) { return Array.from((root || document).querySelectorAll(selector)); }
  function textOf(el) { return (el && el.textContent ? el.textContent : '').replace(/\s+/g, ' ').trim(); }
  function norm(value) {
    return (value || '').toString().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim();
  }

  function keyFor(el) {
    if (!el) return '';
    const title = el.getAttribute('title') || '';
    const aria = el.getAttribute('aria-label') || '';
    const dataIcon = el.getAttribute('data-icon') || '';
    return norm([title, aria, textOf(el), dataIcon].join(' ')).replace(/\s+/g, ' ');
  }

  function includesAny(key, words) { return words.some((word) => key.includes(word)); }

  function showToast(message) {
    let toast = document.getElementById('dueldb-toast');
    if (!toast) {
      toast = document.createElement('div');
      toast.id = 'dueldb-toast';
      toast.className = 'dueldb-toast';
      toast.setAttribute('role', 'status');
      toast.setAttribute('aria-live', 'polite');
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.classList.add('is-visible');
    if (toastTimer) window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove('is-visible'), 4200);
  }
  window.dueldbToast = showToast;

  function go(file) { window.location.href = file; }

  function navTargetFor(el) {
    const explicit = el.getAttribute('data-nav');
    if (explicit) return explicit;
    const key = keyFor(el);

    if (el.tagName === 'A') {
      const href = el.getAttribute('href') || '';
      if (href && href !== '#' && !href.startsWith('#')) return null;
    }

    if (includesAny(key, ['nuevo experimento', 'add_circle'])) return NAV['nuevo experimento'];
    if (includesAny(key, ['ver resultados', 'analytics'])) return NAV.resultados;
    if (includesAny(key, ['consolidar resultados', 'ver todos'])) {
      return key.includes('ver todos') ? NAV.historicos : NAV.resultados;
    }
    if (includesAny(key, ['ejecucion en curso', 'play_circle'])) return NAV['ejecución en curso'];
    if (includesAny(key, ['historicos', 'history'])) return NAV.históricos;
    if (includesAny(key, ['resultados', 'bar_chart'])) return NAV.resultados;
    if (includesAny(key, ['configuracion', 'settings'])) return NAV.configuración;
    if (includesAny(key, ['inicio', 'home'])) return NAV.inicio;
    if (key.includes('repetir')) return NAV['ejecución en curso'];
    if (key.includes('ver pruebas crudas por combinacion')) return NAV.resultados;

    for (const [name, target] of Object.entries(NAV)) { if (key.includes(name)) return target; }
    for (const [name, target] of Object.entries(NAV_ALIASES)) { if (key.includes(name)) return target; }
    return null;
  }

  function markInvalid(input, message) {
    if (!input) return;
    input.setAttribute('aria-invalid', 'true');
    if (typeof input.setCustomValidity === 'function') input.setCustomValidity(message);
    if (typeof input.reportValidity === 'function') input.reportValidity();
  }

  function clearInvalid(input) {
    if (!input) return;
    input.removeAttribute('aria-invalid');
    if (typeof input.setCustomValidity === 'function') input.setCustomValidity('');
  }

  function numericValue(input) {
    if (!input || input.value === '') return NaN;
    const value = Number(input.value);
    return Number.isFinite(value) ? value : NaN;
  }

  function collectExperiment() {
    const data = {};
    qsa('input, textarea, select').forEach((field) => {
      if (!field.id || field.disabled || field.type === 'checkbox' || field.type === 'radio') return;
      data[field.id] = field.value;
    });
    data.scenarios = scenarioBlocks().map((block) => {
      const fields = qsa('input, select', block).filter((field) => !field.disabled);
      return fields.map((field) => field.value).join('|');
    });
    return data;
  }

  function validateExperiment(showMessage) {
    let ok = true;
    let firstInvalid = null;

    const name = document.getElementById('exp-name');
    if (name) {
      clearInvalid(name);
      if (!name.value.trim()) {
        markInvalid(name, 'Indica el nombre del experimento.');
        ok = false;
        firstInvalid = firstInvalid || name;
      }
    }

    const reps = document.getElementById('reps');
    if (reps) {
      clearInvalid(reps);
      reps.min = '5';
      const value = numericValue(reps);
      if (!Number.isFinite(value) || value < 5 || Math.floor(value) !== value) {
        markInvalid(reps, 'El mínimo permitido es 5 repeticiones.');
        ok = false;
        firstInvalid = firstInvalid || reps;
      }
    }

    POSITIVE_NUMBER_IDS.forEach((id) => {
      const input = document.getElementById(id);
      if (!input) return;
      clearInvalid(input);
      const value = numericValue(input);
      const strictlyPositive = ['cpu-limit', 'ram-limit', 'disk-limit'].includes(id);
      if (!Number.isFinite(value) || (strictlyPositive ? value <= 0 : value < 0)) {
        markInvalid(input, strictlyPositive ? 'Debe ser un número mayor que cero.' : 'Debe ser un número no negativo.');
        ok = false;
        firstInvalid = firstInvalid || input;
      }
    });

    const errorRate = document.getElementById('err-rate');
    if (errorRate) {
      clearInvalid(errorRate);
      const value = numericValue(errorRate);
      if (!Number.isFinite(value) || value < 0) {
        markInvalid(errorRate, 'Debe ser un porcentaje no negativo.');
        ok = false;
        firstInvalid = firstInvalid || errorRate;
      }
    }

    const scenarios = scenarioBlocks();
    if (scenarios.length < 1) {
      showToast('Añade al menos un escenario.');
      ok = false;
    }

    if (!ok && firstInvalid && typeof firstInvalid.focus === 'function') firstInvalid.focus();
    if (showMessage) {
      showToast(ok
        ? 'Campos validados en el prototipo; no se ejecuta DuelDB.'
        : 'Revisa los campos marcados. Repeticiones: mínimo 5; recursos positivos; nombre obligatorio.');
    }
    return ok;
  }

  function scenarioSection() {
    const heading = qsa('h2').find((h) => textOf(h).includes('4. Escenarios'));
    return heading ? heading.closest('section') : null;
  }

  function scenarioList() {
    const section = scenarioSection();
    if (!section) return null;
    return qsa(':scope > div', section).find((div) => div.className.includes('flex-col') && div.className.includes('gap-3'))
      || qsa('div', section).find((div) => qsa('input', div).length >= 4 && qsa('button', div).length >= 1);
  }

  function scenarioBlocks() {
    const list = scenarioList();
    if (!list) return [];
    return Array.from(list.children).filter((div) =>
      div.tagName === 'DIV' &&
      qsa('input, select', div).length >= 4 &&
      textOf(div).includes('clientesConcurrentes') &&
      qsa('button', div).some((button) => textOf(button).includes('Quitar'))
    );
  }

  function renameScenarios() {
    scenarioBlocks().forEach((block, index) => {
      const title = qsa('span', block).find((span) => /Escenario #\d+/.test(textOf(span)));
      if (title) title.textContent = `Escenario #${index + 1}`;
      const remove = qsa('button', block).find((button) => textOf(button).includes('Quitar'));
      if (remove) remove.disabled = scenarioBlocks().length <= 1;
    });
  }

  function addScenario() {
    const list = scenarioList();
    const blocks = scenarioBlocks();
    if (!list || blocks.length === 0) { showToast('No encontré el bloque de escenarios en este prototipo.'); return; }
    const clone = blocks[blocks.length - 1].cloneNode(true);
    clone.querySelectorAll('input, select').forEach((field) => {
      field.disabled = false;
      field.removeAttribute('disabled');
      field.removeAttribute('selected');
      if (field.type === 'number') field.value = field.getAttribute('value') || '1';
      if (field.tagName === 'SELECT') field.value = 'CONSULTA';
      if (field.type === 'text' || !field.type) field.value = '';
    });
    const name = qsa('input', clone).find((input) => input.type === 'text');
    if (name) name.value = `ESCENARIO_${blocks.length + 1}`;
    const mix = qsa('input', clone).find((input) => input.type === 'text' && !input.disabled);
    // Keep all text fields editable in the cloned scenario.
    if (mix) mix.disabled = false;
    list.appendChild(clone);
    renameScenarios();
    showToast('Escenario añadido en el prototipo.');
  }

  function removeScenario(button) {
    const blocks = scenarioBlocks();
    if (blocks.length <= 1) { showToast('Debe quedar al menos un escenario.'); return; }
    const block = button.closest('div.p-4') || blocks.find((candidate) => candidate.contains(button));
    if (block && block.remove) block.remove();
    renameScenarios();
    showToast('Escenario quitado en el prototipo.');
  }

  function applyPreset(preset) {
    const upper = preset.toUpperCase();
    const block = scenarioBlocks()[0];
    if (block) {
      const type = qsa('select', block)[0];
      if (type) type.value = upper;
      const name = qsa('input', block).find((input) => input.type === 'text');
      if (name) name.value = upper + '_DEMO';
      const inputs = qsa('input', block);
      const mix = inputs[inputs.length - 1];
      if (mix && mix.type === 'text') {
        mix.disabled = upper !== 'MIXTO';
        mix.value = upper === 'MIXTO' ? '70% lectura / 30% escritura' : 'N/A';
      }
    }
    showToast(`Plantilla ${upper} aplicada en el prototipo.`);
  }

  function createExperiment() {
    if (!validateExperiment(false)) {
      showToast('No se puede crear: revisa nombre, repeticiones mínimo 5, recursos y escenarios.');
      return;
    }
    try { window.localStorage.setItem('dueldb-demo-draft', JSON.stringify(collectExperiment())); } catch (_) { /* file:// privacy */ }
    showToast('Experimento validado; borrador demo guardado; abriendo ejecución.');
    go(NAV['ejecución en curso']);
  }

  function downloadText(filename, mime, content) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function downloadDemo(format) {
    const upper = (format || 'reporte').toUpperCase();
    if (upper === 'PDF') {
      showToast('Prototipo PDF: se abre impresión; no hay reporte científico.');
      window.print();
      return;
    }
    if (upper === 'CSV') {
      downloadText('dueldb-demo.csv', 'text/csv;charset=utf-8', 'tipo,mensaje\ndemo,no_results\nprototype,sin_metricas_reales\n');
      showToast('CSV demo descargado; no contiene resultados científicos.');
      return;
    }
    if (upper === 'HTML') {
      const title = document.title || 'DuelDB';
      const safeTitle = title.replace(/[&<>]/g, '');
      const html = `<!doctype html><html lang="es"><meta charset="utf-8"><title>${safeTitle}</title><h1>${safeTitle}</h1><p><strong>Prototipo DuelDB:</strong> sin resultados científicos; datos demo.</p><p>Pantalla origen: ${window.location.pathname}</p></html>`;
      downloadText('dueldb-demo.html', 'text/html;charset=utf-8', html);
      showToast('HTML demo descargado; no contiene resultados científicos.');
      return;
    }
    showToast('Exportación de prototipo; no se generó reporte científico.');
  }

  function showYamlPreview() {
    let dialog = document.getElementById('dueldb-yaml-dialog');
    if (!dialog) {
      dialog = document.createElement('dialog');
      dialog.id = 'dueldb-yaml-dialog';
      dialog.className = 'yaml-dialog';
      dialog.innerHTML = '<pre id="dueldb-yaml-preview"></pre><button type="button" id="dueldb-yaml-close">Cerrar</button>';
      document.body.appendChild(dialog);
      document.getElementById('dueldb-yaml-close').addEventListener('click', () => dialog.close());
    }
    const draft = collectExperiment();
    const lines = [
      '# DuelDB — borrador demo, sin credenciales',
      `nombre: ${JSON.stringify(draft['exp-name'] || 'experimento-demo')}`,
      `descripcion: ${JSON.stringify(draft['exp-desc'] || '')}`,
      `semilla: ${draft['ds-seed'] || 42}`,
      `repeticiones: ${draft.reps || 5}`,
      `duracionWarmup: ${draft.warmup || 30}`,
      `duracionMedicion: ${draft.measure || 120}`,
      `timeoutOperacion: ${draft.timeout || 5000}`,
      `intervaloMuestreo: ${draft.sampling || 1}`,
      'motores: [postgresql_jsonb, mongodb]',
      'recursos_identicos:',
      `  cpu: ${draft['cpu-limit'] || 4}`,
      `  ram: ${draft['ram-limit'] || 8}`,
      `  disco: ${draft['disk-limit'] || 50}`,
      'escenarios:',
      ...(draft.scenarios && draft.scenarios.length ? draft.scenarios.map((s) => `  - ${JSON.stringify(s)}`) : ['  - INGESTA']),
    ];
    document.getElementById('dueldb-yaml-preview').textContent = lines.join('\n');
    if (typeof dialog.showModal === 'function') dialog.showModal(); else dialog.setAttribute('open', '');
  }

  function filterCurrentTables(query) {
    const needle = norm(query);
    const rows = qsa('table tbody tr');
    rows.forEach((row) => { row.hidden = needle ? !norm(textOf(row)).includes(needle) : false; });
  }

  function handleClick(event) {
    const target = event.target;
    if (!(target instanceof Element)) return;
    const el = target.closest('a, button, [data-nav], [role="button"], .px-2, .px-2\\.5');
    if (!el) return;

    const key = keyFor(el);
    const plainKey = norm(textOf(el)).replace(/\s+/g, ' ');

    const dataNav = el.getAttribute('data-nav');
    if (dataNav) { event.preventDefault(); go(dataNav); return; }

    const haystack = ` ${plainKey} ${key} `;
    const explicitState = ['válida', 'valida', 'descartada', 'fallida', 'en curso', 'pendiente', 'discarded', 'failed', 'running']
      .find((state) => haystack.includes(` ${norm(state)} `));
    if (explicitState) { showToast(STATE_EXPLANATIONS[explicitState] || 'Estado de prueba en prototipo.'); return; }

    // Buttons/links already wired by Stitch-generated inline JS.
    if (key.includes('clear filters') || key.includes('limpiar filtros')) {
      event.preventDefault();
      event.stopPropagation();
      const textFilter = document.getElementById('filter-text');
      if (textFilter) textFilter.value = '';
      const resetSelects = { 'filter-date': '30d', 'filter-engine': 'all', 'filter-scenario': 'all', 'filter-status': 'all' };
      Object.entries(resetSelects).forEach(([id, value]) => { const select = document.getElementById(id); if (select) select.value = value; });
      filterCurrentTables('');
      return;
    }
    if (key.includes('toggle detail')) return;
    if (key.includes('close') || key.includes('cerrar')) return;

    if (includesAny(key, ['nuevo experimento', 'add_circle'])) { event.preventDefault(); go(NAV['nuevo experimento']); return; }

    if (el.tagName === 'A' || el.tagName === 'BUTTON') {
      const href = el.tagName === 'A' ? (el.getAttribute('href') || '') : '';
      if (el.tagName === 'A' && href && href !== '#' && !href.startsWith('#')) return; // regular local/anchor link

      if (key.includes('añadir escenario') || key.includes('anadir escenario')) { event.preventDefault(); addScenario(); return; }
      if (key.includes('quitar')) { event.preventDefault(); removeScenario(el); return; }

      if (plainKey.includes('ingesta') || key.includes('ingesta')) {
        if (!key.includes('ver') && !key.includes('resultados')) { event.preventDefault(); applyPreset('INGESTA'); return; }
      }
      if (plainKey.includes('consulta') || key.includes('consulta')) {
        if (!key.includes('ver') && !key.includes('resultados')) { event.preventDefault(); applyPreset('CONSULTA'); return; }
      }
      if (plainKey.includes('mixto') || key.includes('mixto')) {
        if (!key.includes('ver') && !key.includes('resultados')) { event.preventDefault(); applyPreset('MIXTO'); return; }
      }

      if (key.includes('crear experimento') || key.includes('rocket_launch')) { event.preventDefault(); createExperiment(); return; }
      if (key.includes('validar') || key.includes('fact_check')) { event.preventDefault(); validateExperiment(true); return; }

      if (key.includes('importar yaml')) { event.preventDefault(); showToast('Importar YAML es sólo demo; no se lee ni valida un archivo real.'); return; }
      if (key.includes('ver yaml') || key.includes('yaml generado') || key.includes('config yaml') || key.includes('exportar configuracion yaml')) {
        if (!key.includes('exportar configuracion yaml')) { event.preventDefault(); showYamlPreview(); return; }
      }

      if (key.includes('pausar')) { event.preventDefault(); showToast('Pausa demo; no hay ejecución real que pausar.'); return; }
      if (key.includes('detener')) { event.preventDefault(); showToast('Detener demo; no hay contenedores ni pruebas activas.'); return; }
      if (key.includes('reanudar')) { event.preventDefault(); showToast('Reanudar demo; RNF06 conserva resultados sin perderlos.'); return; }
      if (key.includes('ver parcial')) { event.preventDefault(); showToast('Resultados parciales demo + registro hasta el punto de fallo.'); return; }
      if (key.includes('repetir desde estado limpio')) { event.preventDefault(); showToast('Repetir desde estado limpio; no se reinicia ningún contenedor real.'); return; }
      if (key.includes('ver logs')) { event.preventDefault(); showToast('Logs completos demo; en DuelDB real se registra hasta el fallo (RF14).'); return; }

      if (key.includes('consolidar resultados')) { event.preventDefault(); go(NAV.resultados); return; }

      if (key.includes('pdf')) { event.preventDefault(); downloadDemo('PDF'); return; }
      if (key.includes('csv')) { event.preventDefault(); downloadDemo('CSV'); return; }
      if (key.includes('html')) { event.preventDefault(); downloadDemo('HTML'); return; }

      if (key.includes('re-exportar') || key.includes('reexportar')) { event.preventDefault(); downloadDemo('reporte'); return; }
      if (key.includes('exportar reporte') || key.includes('exportar') || key.includes('download') || key.includes('descargar')) {
        if (key.includes('yaml')) return;
        event.preventDefault(); downloadDemo('reporte'); return;
      }

      if (key.includes('repetir')) { event.preventDefault(); go(NAV['ejecución en curso']); return; }
      if (key.includes('comparar')) { event.preventDefault(); showToast('Comparar corridas: prototipo; se requiere seleccionar dos corridas comparables.'); return; }
      if (key.includes('ver pruebas')) { event.preventDefault(); showToast('Pruebas crudas / descartadas / fallos en prototipo; no hay almacén de resultados.'); return; }
      if (key.includes('verificar entorno')) { event.preventDefault(); showToast('Verificación de entorno demo; no se contacta Docker Engine.'); return; }
      if (key.includes('recrear')) { event.preventDefault(); showToast('Recrear contenedores demo; no se modifica Docker.'); return; }
      if (key.includes('notifications')) { event.preventDefault(); showToast('Notificaciones demo; no hay eventos reales.'); return; }
      if (key.includes('respuesta') || key.includes('preset') || key.includes('mixto')) return;

      if (el.getAttribute('role') === 'tab') {
        event.preventDefault();
        qsa('[role="tab"]', el.parentElement).forEach((tab) => tab.setAttribute('aria-selected', tab === el ? 'true' : 'false'));
        const selected = norm(textOf(el));
        if (selected.includes('por prueba')) showToast('Vista Por prueba en prototipo; datos por repetición demo.');
        else if (selected.includes('crudos')) showToast('Vista Crudos en prototipo; sin resultados reales.');
        else showToast('Vista Resumen consolidado; estadísticos RN05.');
        return;
      }

      const navTarget = navTargetFor(el);
      if (navTarget) { event.preventDefault(); go(navTarget); return; }

      // Basic clickable affordance for remaining buttons, without pretending real backend behavior.
      event.preventDefault();
      showToast(`${textOf(el).replace(/\s+/g, ' ').trim() || 'Acción'}: prototipo básico; no ejecuta backend.`);
    }
  }

  document.addEventListener('click', handleClick);

  document.addEventListener('submit', (event) => {
    event.preventDefault();
    createExperiment();
  });

  document.addEventListener('input', (event) => {
    if (!(event.target instanceof Element)) return;
    const field = event.target;
    if (field.matches('input, textarea, select')) clearInvalid(field);
    const searchSelectors = ['input[type="search"]', 'input[placeholder*="Buscar"]', 'input[placeholder*="buscar"]', '#search', '#search-input', '#buscar', '#filter-text'];
    if (searchSelectors.some((selector) => { try { return field.matches(selector); } catch (_) { return false; } })) {
      filterCurrentTables(field.value);
      // Let Stitch-generated filters also receive the event.
    }
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      const dialog = document.getElementById('dueldb-yaml-dialog');
      if (dialog && dialog.open) dialog.close();
    }
  });

  // Correct the initial generated invalid demo value for the form while keeping visible error text as guidance.
  const reps = document.getElementById('reps');
  if (reps) { reps.min = '5'; if (numericValue(reps) < 5) reps.value = '5'; clearInvalid(reps); }
  const repsError = reps && reps.parentElement ? qsa('.text-error', reps.parentElement).find((el) => el.tagName === 'SPAN') : null;
  if (repsError && numericValue(reps) >= 5) repsError.textContent = 'Mínimo permitido: 5 (RN05); default 5; nunca menos de 5.';
})();
