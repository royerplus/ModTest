(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const names = {freddy: 'Freddy Fazbear', bonnie: 'Bonnie', chica: 'Chica', foxy: 'Foxy'};
  const versions = {actual: 'Actual', borrador: 'Borrador'};
  const bones = {
    head: 'Cabeza', jaw: 'Mandíbula', crest: 'Cresta', patch: 'Parche',
    ear_l: 'Oreja izquierda', ear_r: 'Oreja derecha',
    ear_tip_l: 'Punta de la oreja izquierda', ear_tip_r: 'Punta de la oreja derecha',
    eye_glint_l: 'Brillo del ojo izquierdo', eye_glint_r: 'Brillo del ojo derecho',
    brow_l: 'Ceja izquierda', brow_r: 'Ceja derecha', lid_l: 'Párpado izquierdo', lid_r: 'Párpado derecho'
  };
  const icons = {
    cube: 'M12 2 21 7v10l-9 5-9-5V7ZM3 7l9 5 9-5M12 12v10',
    compare: 'M3 5h18v14H3zM12 5v14',
    texture: 'M3 3h18v18H3zM3 9h18M3 15h18M9 3v18M15 3v18',
    hide: 'M3 3l18 18M10 6a12 12 0 0 1 11 6 15 15 0 0 1-3 4M6 7a16 16 0 0 0-4 5c4 6 10 8 15 5M10 10a3 3 0 0 0 4 4',
    chevron: 'm7 10 5 5 5-5', expand: 'M8 3H3v5M16 3h5v5M3 16v5h5M21 16v5h-5',
    orbit: 'M20 8c3 2 1 6-4 9s-11 3-13 0 1-7 6-9 9-3 11 0ZM12 3v3M12 18v3',
    minus: 'M5 12h14', plus: 'M5 12h14M12 5v14', reset: 'M4 5v5h5M5 9a8 8 0 1 1-1 6'
  };
  for (const holder of document.querySelectorAll('[data-icon]')) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    const path = document.createElementNS(svg.namespaceURI, 'path');
    path.setAttribute('d', icons[holder.dataset.icon]);
    svg.append(path);
    holder.append(svg);
  }

  const models = window.HEAD_MODELS;
  const status = byId('announcement');
  const picker = byId('piece-select');
  const characters = [...document.querySelectorAll('[data-character]')];
  const modes = [...document.querySelectorAll('[data-version]')];
  const panels = ['a', 'b'].map(id => ({
    element: byId('pane-' + id), canvas: byId('canvas-' + id),
    label: byId('label-' + id), error: byId('error-' + id),
    renderer: null, model: null, version: null
  }));
  const inspections = new Map();
  const number = new Intl.NumberFormat('es', {maximumFractionDigits: 2});
  let character = 'freddy', mode = 'actual', active = panels[0];
  let camera = null, clay = false, edges = false;

  function inspection(panel) {
    const key = character + '/' + panel.version;
    if (!inspections.has(key)) inspections.set(key, {selected: null, hidden: new Set()});
    return inspections.get(key);
  }
  function pieceName(cube) {
    return (bones[cube.bone] || cube.bone) + ' · Cubo ' + (cube.index + 1);
  }
  function applySurface(panel) {
    if (!panel.version) return;
    const {selected, hidden} = inspection(panel);
    panel.renderer?.setOptions({clay, edges, selected, hidden: [...hidden]});
  }
  function updateCounts() {
    for (const panel of panels) {
      if (!panel.version) continue;
      const count = panel.model.cubes.length - inspection(panel).hidden.size;
      const label = versions[panel.version] + ' · ' + count + (count === 1 ? ' cubo' : ' cubos');
      panel.label.textContent = label;
      if (mode !== 'comparar') byId('scene-meta').textContent = label;
    }
    if (mode === 'comparar') byId('scene-meta').textContent = 'Vistas sincronizadas';
  }
  function updateInspector(rebuild) {
    const {selected, hidden} = inspection(active);
    const cubes = active.model.cubes;
    if (rebuild) {
      picker.replaceChildren(new Option('Seleccionar cubo…', ''));
      const groups = new Map();
      cubes.forEach((cube, index) => {
        if (hidden.has(index)) return;
        if (!groups.has(cube.bone)) {
          const group = document.createElement('optgroup');
          group.label = bones[cube.bone] || cube.bone;
          groups.set(cube.bone, group);
          picker.append(group);
        }
        groups.get(cube.bone).append(new Option(pieceName(cube), String(index)));
      });
    }
    picker.value = selected === null ? '' : String(selected);
    byId('source-label').textContent = mode === 'comparar' ? versions[active.version] : '';
    byId('pick-hint').textContent = selected === null
      ? 'Toca un cubo de la cabeza o elígelo de la lista.' : 'Ancho × alto × fondo en unidades del modelo';
    const dimensions = byId('dimensions');
    dimensions.hidden = selected === null;
    dimensions.textContent = selected === null ? '' : cubes[selected].size.map(v => number.format(v)).join(' × ');
    byId('hide-cube').disabled = selected === null;
    const restore = byId('restore-cubes');
    restore.hidden = !hidden.size;
    restore.textContent = 'Restaurar (' + hidden.size + ')';
  }
  function activate(panel) {
    if (!panel.version || active === panel) return;
    active = panel;
    updateInspector(true);
  }
  function selectPiece(panel, index) {
    activate(panel);
    const state = inspection(panel);
    state.selected = Number.isInteger(index) && panel.model.cubes[index] && !state.hidden.has(index) ? index : null;
    applySurface(panel);
    updateInspector(false);
  }
  const angles = {three: [24, 9], front: [0, 0], side: [90, 0], back: [-180, 0]};
  function syncCamera(panel, next) {
    camera = next;
    for (const other of panels) if (other !== panel && other.version) other.renderer?.setCamera(next);
    byId('view').value = Object.keys(angles).find(key =>
      Math.abs(next.yaw - angles[key][0]) < 0.01 && Math.abs(next.pitch - angles[key][1]) < 0.01) || 'free';
  }
  function showError(panel, msg) {
    panel.error.textContent = msg;
    panel.error.hidden = false;
  }
  function loadPanel(panel, version) {
    panel.version = version;
    panel.element.hidden = !version;
    if (!version) return;
    panel.label.hidden = mode !== 'comparar';
    const model = models[version][character];
    const changed = panel.model !== model;
    panel.model = model;
    try {
      if (!panel.renderer) {
        panel.renderer = new window.HeadRenderer(panel.canvas, {
          onPick: index => selectPiece(panel, index),
          onCameraChange: next => syncCamera(panel, next),
          onError: message => showError(panel, message)
        });
      }
      if (changed || panel.renderer.model !== model) {
        panel.error.hidden = true;
        panel.renderer.setModel(model);
      }
      if (camera) panel.renderer.setCamera(camera);
      applySurface(panel);
    } catch (error) {
      showError(panel, 'No se pudo dibujar la cabeza en 3D. ' + error.message);
    }
  }
  function updateScene() {
    const split = mode === 'comparar';
    byId('viewports').classList.toggle('split', split);
    loadPanel(panels[0], split ? 'borrador' : mode);
    loadPanel(panels[1], split ? 'actual' : null);
    active = panels[split ? 1 : 0];
    byId('actor-title').textContent = names[character];
    characters.forEach(el => el.setAttribute('aria-pressed', el.dataset.character === character));
    modes.forEach(el => el.setAttribute('aria-pressed', el.dataset.version === mode));
    updateInspector(true);
    updateCounts();
  }
  for (const panel of panels) {
    panel.canvas.addEventListener('pointerdown', () => activate(panel), true);
    panel.canvas.addEventListener('focus', () => activate(panel));
  }
  if (!models || !window.HeadRenderer) {
    showError(panels[0], 'Faltan archivos del visor. Abre index.html desde su carpeta original.');
    return;
  }
  characters.forEach(el => el.onclick = () => {character = el.dataset.character; updateScene();});
  modes.forEach(el => el.onclick = () => {mode = el.dataset.version; updateScene();});
  function setSurface(solid) {
    clay = solid;
    byId('texture').setAttribute('aria-pressed', !solid);
    byId('clay').setAttribute('aria-pressed', solid);
    panels.forEach(applySurface);
  }
  byId('texture').onclick = () => setSurface(false);
  byId('clay').onclick = () => setSurface(true);
  byId('edges').onclick = () => {
    edges = !edges;
    byId('edges').setAttribute('aria-checked', edges);
    panels.forEach(applySurface);
  };
  picker.onchange = () => selectPiece(active, picker.value === '' ? null : Number(picker.value));
  byId('hide-cube').onclick = () => {
    const state = inspection(active);
    if (state.selected === null) return;
    const name = pieceName(active.model.cubes[state.selected]);
    state.hidden.add(state.selected);
    state.selected = null;
    applySurface(active);
    updateInspector(true);
    updateCounts();
    status.textContent = name + ' oculto en ' + versions[active.version] + '.';
  };
  byId('restore-cubes').onclick = () => {
    inspection(active).hidden.clear();
    applySurface(active);
    updateInspector(true);
    updateCounts();
    status.textContent = 'Todas las piezas de ' + versions[active.version] + ' están visibles.';
  };
  byId('view').onchange = event => active.renderer?.view(event.target.value);
  byId('zoom-in').onclick = () => active.renderer?.zoomBy(1.2);
  byId('zoom-out').onclick = () => active.renderer?.zoomBy(1 / 1.2);
  byId('reset').onclick = () => active.renderer?.reset();
  const fullscreen = byId('fullscreen');
  fullscreen.hidden = !document.fullscreenEnabled;
  fullscreen.onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch { status.textContent = 'El navegador no permite activar la pantalla completa.'; }
  };
  document.addEventListener('fullscreenchange', () => {
    fullscreen.title = document.fullscreenElement ? 'Salir de pantalla completa' : 'Pantalla completa';
    fullscreen.setAttribute('aria-label', fullscreen.title);
  });
  updateScene();
})();
