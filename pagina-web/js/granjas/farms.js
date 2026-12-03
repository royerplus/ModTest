'use strict';

const Farms = (() => {
  const { farms, materials, packFile } = FarmPlans;
  const cards = farms.map((farm, index) => ({
    id: farm.id,
    index: String(index + 1).padStart(2, '0'),
    name: farm.name,
    glyph: farm.glyph,
    category: 'Granjas',
    version: 'Bedrock 1.21+',
    latestTag: farm.kind,
    summary: farm.summary,
    gallery: farm.gallery,
    farm
  }));
  let close = null;

  const cubeIcon = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="m12 2 9 5v10l-9 5-9-5V7l9-5Zm0 10v10m-9-15 9 5 9-5"/></svg>';
  const arrow = (direction) => `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="${direction === 'prev' ? 'm15 18-6-6 6-6' : 'm9 18 6-6-6-6'}"/></svg>`;
  const number = (value) => String(value).padStart(2, '0');

  function find(id) {
    return cards.find((card) => card.id === id);
  }

  function matches(card, query) {
    const normalize = (value) => value.toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu, '');
    return normalize([card.name, card.category, card.version, card.latestTag, card.summary].join(' '))
      .includes(normalize(query.trim()));
  }

  function countMaterials(blocks) {
    const quantities = new Map();
    for (const { material } of blocks) quantities.set(material, (quantities.get(material) || 0) + 1);
    return quantities;
  }

  function swatch(id) {
    return `<img class="farm-swatch" src="${FarmVisuals.materialIcon(id)}" width="24" height="24" alt="">`;
  }

  function totals(farm) {
    return Array.from(countMaterials(farm.blocks), ([id, count]) => `
      <li>${swatch(id)}<span>${materials[id].name}</span><strong>×${count}</strong></li>
    `).join('');
  }

  function construction(farm) {
    return `
      <section class="farm-construction" id="farm-construction" aria-labelledby="farm-construction-title" hidden>
        <header class="farm-panel-heading">
          <div>
            <span class="shead-eyebrow">GUÍA INTERACTIVA</span>
            <h2 id="farm-construction-title" class="farm-panel-title" tabindex="-1">Construcción paso a paso</h2>
          </div>
          <button type="button" class="btn-ghost" data-build-close>Cerrar visor</button>
        </header>
        <div class="farm-builder">
          <div class="farm-builder-left">
            <div class="farm-stage-bar">
              <span class="farm-view-label">${cubeIcon}<span data-view-label>Vista general</span></span>
              <div class="farm-view-controls" role="group" aria-label="Controles de la cámara">
                <button type="button" class="farm-view-reset farm-zoom" data-zoom-out aria-label="Alejar" title="Alejar">−</button>
                <button type="button" class="farm-view-reset farm-zoom" data-zoom-in aria-label="Acercar" title="Acercar">+</button>
                <button type="button" class="farm-view-reset" data-view-reset disabled>Restablecer</button>
              </div>
            </div>
            <div class="farm-stage">
              <canvas tabindex="0" aria-label="Modelo 3D de la granja" aria-describedby="farm-camera-help"></canvas>
            </div>
            <p class="farm-camera-help" id="farm-camera-help">Arrastra o usa las flechas para girar. Usa + y −, la rueda o un pellizco para el zoom.</p>
            <nav class="farm-step-nav" aria-label="Pasos de construcción">
              <button type="button" class="farm-step-arrow" data-step-prev aria-label="Paso anterior">${arrow('prev')}</button>
              <div class="farm-step-progress">
                <span class="farm-step-counter" data-step-counter></span>
                <div class="farm-step-dots">
                  ${farm.steps.map((step, index) => `<button type="button" data-build-step="${index}" aria-label="Paso ${index + 1}. ${step.title}"></button>`).join('')}
                </div>
              </div>
              <button type="button" class="farm-step-arrow" data-step-next aria-label="Paso siguiente">${arrow('next')}</button>
            </nav>
          </div>
          <aside class="farm-step-sidebar" aria-label="Instrucciones y materiales del paso">
            <div aria-live="polite" aria-atomic="true">
              <span class="farm-step-meta" data-step-meta></span>
              <h3 data-step-title></h3>
              <p data-step-description></p>
            </div>
            <div class="farm-step-materials">
              <h4>Materiales de este paso</h4>
              <div class="farm-material-buttons" data-step-materials></div>
            </div>
            <p class="farm-selection" data-selection aria-live="polite">Toca un material o un bloque resaltado para acercarte.</p>
          </aside>
        </div>
      </section>
    `;
  }

  function bindViewport(canvas, viewer, onPick, onMove) {
    const pointers = new Map();
    let tap = null;
    const position = (event) => ({ x: event.clientX, y: event.clientY });

    function pinch([first, second]) {
      return {
        x: (first.x + second.x) / 2,
        y: (first.y + second.y) / 2,
        distance: Math.hypot(first.x - second.x, first.y - second.y)
      };
    }

    function end(event) {
      if (!pointers.has(event.pointerId)) return;
      const picked = event.type === 'pointerup' && tap && tap.id === event.pointerId && tap.select && !tap.moved;
      pointers.delete(event.pointerId);
      if (tap?.id === event.pointerId) tap = null;
      if (!pointers.size) canvas.classList.remove('is-dragging');
      if (picked) onPick(viewer.pick(event.clientX, event.clientY));
    }

    canvas.addEventListener('pointerdown', (event) => {
      if (event.button > 2 || pointers.size >= 2) return;
      const point = position(event);
      pointers.set(event.pointerId, point);
      canvas.setPointerCapture(event.pointerId);
      tap = pointers.size === 1
        ? { id: event.pointerId, ...point, moved: false, select: event.button === 0 && !event.shiftKey }
        : null;
      if (!tap) canvas.classList.add('is-dragging');
    });
    canvas.addEventListener('pointermove', (event) => {
      const previous = pointers.get(event.pointerId);
      if (!previous) return;
      const point = position(event);
      const before = pointers.size === 2 ? pinch([...pointers.values()]) : null;
      pointers.set(event.pointerId, point);
      if (before) {
        const after = pinch([...pointers.values()]);
        viewer.pan(after.x - before.x, after.y - before.y);
        if (before.distance > 1) viewer.zoom(after.distance / before.distance, after.x, after.y);
      } else {
        let dx = point.x - previous.x;
        let dy = point.y - previous.y;
        if (tap && !tap.moved) {
          dx = point.x - tap.x;
          dy = point.y - tap.y;
          if (Math.hypot(dx, dy) < 5) return;
          tap.moved = true;
        }
        if (event.shiftKey || (event.buttons & 6)) viewer.pan(dx, dy);
        else viewer.rotate(-dx * 0.009, dy * 0.007);
      }
      canvas.classList.add('is-dragging');
      onMove();
    });
    for (const eventName of ['pointerup', 'pointercancel', 'lostpointercapture']) canvas.addEventListener(eventName, end);
    canvas.addEventListener('contextmenu', (event) => event.preventDefault());
    canvas.addEventListener('wheel', (event) => {
      event.preventDefault();
      const speed = event.deltaMode === 1 ? 0.045 : event.deltaMode === 2 ? 0.22 : 0.0022;
      const delta = Math.max(-0.5, Math.min(0.5, event.deltaY * speed));
      viewer.zoom(Math.exp(-delta), event.clientX, event.clientY);
      onMove();
    }, { passive: false });

    const turns = { ArrowLeft: [0.18, 0], ArrowRight: [-0.18, 0], ArrowUp: [0, 0.13], ArrowDown: [0, -0.13] };
    canvas.addEventListener('keydown', (event) => {
      if (turns[event.key]) {
        if (event.shiftKey) viewer.pan(...turns[event.key].map((amount) => amount * 110));
        else viewer.rotate(...turns[event.key]);
      } else if (event.key === '+' || event.key === '=') viewer.zoom(1.24);
      else if (event.key === '-') viewer.zoom(1 / 1.24);
      else return;
      event.preventDefault();
      event.stopPropagation();
      onMove();
    });
  }

  function bindConstruction(container, farm) {
    const canvas = container.querySelector('canvas');
    const viewer = FarmVisuals.viewer(canvas, farm);
    const buttons = [...container.querySelectorAll('[data-build-step]')];
    const previous = container.querySelector('[data-step-prev]');
    const next = container.querySelector('[data-step-next]');
    const title = container.querySelector('[data-step-title]');
    const description = container.querySelector('[data-step-description]');
    const counter = container.querySelector('[data-step-counter]');
    const meta = container.querySelector('[data-step-meta]');
    const list = container.querySelector('[data-step-materials]');
    const viewLabel = container.querySelector('[data-view-label]');
    const reset = container.querySelector('[data-view-reset]');
    const zoomIn = container.querySelector('[data-zoom-in]');
    const zoomOut = container.querySelector('[data-zoom-out]');
    const selectionText = container.querySelector('[data-selection]');
    let index = -1;
    let selected = null;

    function syncCameraControls() {
      const { moved, canZoomIn, canZoomOut } = viewer.cameraState();
      reset.disabled = !moved && !selected;
      zoomIn.disabled = !canZoomIn;
      zoomOut.disabled = !canZoomOut;
      viewLabel.textContent = selected ? 'Vista enfocada' : moved ? 'Vista libre' : 'Vista general';
    }

    function focus(target) {
      selected = target;
      viewer.focus(selected);
      syncCameraControls();
      list.querySelectorAll('[data-material]').forEach((button) => {
        button.setAttribute('aria-pressed', String(button.dataset.material === selected?.material));
      });
      if (selected?.key) {
        selectionText.textContent = `${materials[selected.material].name} · X ${selected.x + 1} · Y ${selected.y} · Z ${selected.z + 1}`;
      } else if (selected) {
        selectionText.textContent = `${materials[selected.material].name} · ${countMaterials(farm.steps[index].blocks).get(selected.material)} en este paso`;
      } else {
        selectionText.textContent = 'Toca un material o un bloque resaltado para acercarte.';
      }
    }

    function go(target) {
      if (target < 0 || target >= farm.steps.length || target === index) return;
      const hadPreviousFocus = document.activeElement === previous;
      const hadNextFocus = document.activeElement === next;
      index = target;
      const step = farm.steps[index];
      title.textContent = step.title;
      description.textContent = step.description;
      meta.textContent = `PASO ${number(index + 1)}`;
      counter.textContent = `${number(index + 1)} / ${number(farm.steps.length)}`;
      previous.disabled = index === 0;
      next.disabled = index === farm.steps.length - 1;
      buttons.forEach((button, dot) => {
        button.classList.toggle('is-completed', dot < index);
        if (dot === index) button.setAttribute('aria-current', 'step');
        else button.removeAttribute('aria-current');
      });
      if ((hadPreviousFocus && previous.disabled) || (hadNextFocus && next.disabled)) buttons[index].focus({ preventScroll: true });
      list.innerHTML = Array.from(countMaterials(step.blocks), ([id, count]) => `
        <button type="button" class="farm-material" data-material="${id}" aria-pressed="false">
          ${swatch(id)}<span>${materials[id].name}</span><strong>×${count}</strong>
        </button>
      `).join('');
      viewer.showStep(index);
      focus(null);
    }

    previous.addEventListener('click', () => go(index - 1));
    next.addEventListener('click', () => go(index + 1));
    buttons.forEach((button) => button.addEventListener('click', () => go(Number(button.dataset.buildStep))));
    list.addEventListener('click', (event) => {
      const button = event.target.closest('[data-material]');
      if (!button) return;
      const material = button.dataset.material;
      const toggledOff = selected?.material === material && !selected.key;
      focus(toggledOff ? null : { material });
    });
    bindViewport(canvas, viewer, (block) => {
      if (block) focus(selected?.key === block.key ? null : block);
    }, syncCameraControls);
    zoomIn.addEventListener('click', () => {
      viewer.zoom(1.24, undefined, undefined, true);
      syncCameraControls();
    });
    zoomOut.addEventListener('click', () => {
      viewer.zoom(1 / 1.24, undefined, undefined, true);
      syncCameraControls();
    });
    reset.addEventListener('click', () => {
      viewer.reset();
      focus(null);
      canvas.focus({ preventScroll: true });
    });
    container.addEventListener('keydown', (event) => {
      if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
        event.preventDefault();
        go(index + (event.key === 'ArrowLeft' ? -1 : 1));
      }
    });

    go(0);
    return viewer.destroy;
  }

  function reveal(section) {
    section.querySelector('[tabindex="-1"]').focus({ preventScroll: true });
    section.scrollIntoView({ block: 'start' });
  }

  async function copyCommand(input, result) {
    try {
      await navigator.clipboard.writeText(input.value);
    } catch {
      input.select();
      if (!document.execCommand('copy')) {
        result.textContent = 'Comando seleccionado. Cópialo con Ctrl+C o mantén presionado.';
        return;
      }
    }
    result.textContent = 'Comando copiado.';
  }

  function openView(id) {
    const card = find(id);
    if (!card) return false;
    const { farm } = card;
    const saved = isModSaved(farm.id);
    const command = `/function bedrock_archive/${farm.id}`;
    state.currentRouteModId = farm.id;
    dom.homeView.hidden = true;
    dom.detailView.hidden = false;
    dom.detailView.setAttribute('aria-label', 'Detalle de la granja');
    updateNavActiveState('granjas');

    dom.detailView.innerHTML = `
      <article class="container farm-detail" style="--farm-accent:${farm.accent}">
        <div class="detail-breadcrumb-bar">
          <div class="detail-back-group">
            <a href="#granjas" class="btn-secondary">${arrow('prev')} Ver todas las granjas</a>
            <span class="breadcrumb-path">Granjas / <strong>${farm.name}</strong></span>
          </div>
          <button type="button" class="btn-ghost ${saved ? 'is-saved' : ''}" id="detail-top-save">
            ${saved ? '★ Guardado' : '☆ Guardar granja'}
          </button>
        </div>
        <section class="detail-hero farm-hero">
          <button type="button" class="farm-cover" data-gallery-photo="0" aria-label="Ampliar vista de la granja"></button>
          <div class="detail-hero-info">
            <div class="farm-hero-heading">
              <div class="detail-badges">
                <span class="meta-chip">${card.version}</span>
                <span class="meta-chip farm-type">${farm.kind}</span>
              </div>
              <h1 class="detail-title">${farm.name}</h1>
              <p class="detail-tagline">${farm.summary}</p>
            </div>
            <div class="detail-stats-grid farm-stats">
              <div class="detail-stat-card"><span class="detail-stat-label">Tamaño</span><strong class="detail-stat-value">${farm.width} × ${farm.depth} bloques</strong></div>
              <div class="detail-stat-card"><span class="detail-stat-label">Construcción</span><strong class="detail-stat-value">${farm.steps.length} pasos</strong></div>
            </div>
            <div class="detail-cta-row">
              <button type="button" class="btn-primary farm-build-cta" data-build-open aria-controls="farm-construction" aria-expanded="false">${cubeIcon} Previsualizar construcción</button>
              <button type="button" class="btn-secondary" data-install-open>Ver comando</button>
            </div>
          </div>
        </section>

        ${construction(farm)}

        <section class="detail-theater farm-gallery" aria-labelledby="farm-gallery-title">
          <header class="farm-panel-heading">
            <h2 class="farm-panel-title" id="farm-gallery-title">Galería de la granja</h2>
          </header>
          <div class="farm-gallery-grid">
            ${farm.gallery.map((slide, index) => `
              <button type="button" class="farm-photo" data-gallery-photo="${index}">
                <span class="farm-photo-art"></span>
                <span class="farm-photo-caption"><strong>${slide.label}</strong><span>${slide.caption}</span></span>
              </button>
            `).join('')}
          </div>
        </section>

        <div class="farm-detail-grid">
          <section class="detail-panel farm-info" aria-labelledby="farm-operation">
            <h2 class="farm-panel-title" id="farm-operation">Cómo funciona</h2>
            <p>${farm.operation}</p>
            <h3>Materiales totales</h3>
            <ul class="farm-total-list">${totals(farm)}</ul>
          </section>
          <section class="detail-panel farm-info" id="farm-install" aria-labelledby="farm-install-title">
            <h2 class="farm-panel-title" id="farm-install-title" tabindex="-1">Colócala en tu mundo</h2>
            <ol class="farm-install-steps">
              <li>Descarga y abre el paquete con Minecraft Bedrock.</li>
              <li>Activa <strong>Granjas Bedrock Archive</strong> en Paquetes de comportamiento y habilita los trucos.</li>
              <li>Párate sobre terreno plano y ejecuta el comando en el chat. La granja empieza dos bloques al este y dos al sur de tu posición.</li>
            </ol>
            <div class="farm-command">
              <input type="text" value="${command}" aria-label="Comando de Minecraft" spellcheck="false" readonly>
              <button type="button" class="btn-secondary" data-copy-command>Copiar</button>
            </div>
            <p class="farm-copy-result" aria-live="polite"></p>
            <a class="btn-primary" href="${packFile}" download>Descargar paquete .mcpack</a>
            <p class="farm-install-note">Puedes usarlo en un mundo plano o en un área despejada de tu mundo. El comando reemplaza los bloques que ocupa la granja.</p>
          </section>
        </div>
      </article>
    `;

    const view = dom.detailView;
    const build = view.querySelector('#farm-construction');
    const preview = view.querySelector('[data-build-open]');
    let destroyViewer;
    preview.addEventListener('click', () => {
      build.hidden = false;
      preview.setAttribute('aria-expanded', 'true');
      if (!destroyViewer) destroyViewer = bindConstruction(build, farm);
      reveal(build);
    });
    view.querySelector('[data-build-close]').addEventListener('click', () => {
      build.hidden = true;
      preview.setAttribute('aria-expanded', 'false');
      preview.focus();
    });
    view.querySelector('[data-install-open]').addEventListener('click', () => reveal(view.querySelector('#farm-install')));
    view.querySelector('#detail-top-save').addEventListener('click', () => toggleSaveMod(farm.id));
    view.querySelector('[data-copy-command]').addEventListener('click', () => {
      copyCommand(view.querySelector('.farm-command input'), view.querySelector('.farm-copy-result'));
    });

    view.querySelectorAll('[data-gallery-photo]').forEach((button) => {
      const index = Number(button.dataset.galleryPhoto);
      const image = FarmVisuals.artwork(farm, farm.gallery[index]);
      (button.querySelector('.farm-photo-art') || button).append(image);
      button.addEventListener('click', () => openLightbox(farm.id, index));
    });

    close = () => {
      if (destroyViewer) destroyViewer();
      view.replaceChildren();
    };
    window.scrollTo({ top: 0, behavior: 'instant' });
    view.querySelector('h1').setAttribute('tabindex', '-1');
    view.querySelector('h1').focus({ preventScroll: true });
    return true;
  }

  function closeView() {
    if (close) close();
    close = null;
  }

  return { cards, find, matches, openView, closeView };
})();
