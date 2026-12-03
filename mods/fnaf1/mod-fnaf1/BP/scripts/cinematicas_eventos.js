// ─────────────────────────────────────────────────────────────
//  FNAF 1 — MOTOR DE CINEMÁTICAS, MONITOR CRT Y EVENTOS RAROS REALES
//
//  100% fiel a la fuente real de Five Nights at Freddy's 1 (Clickteam .mfa):
//   • Cinemáticas oficiales:
//       - Periódico "Help Wanted" (antes de Noche 1)
//       - Transición animada 5 AM -> 6 AM + campana + niños celebrando
//       - Game Over: estática TV + cámara fluida 3D en Backstage (traje de Freddy)
//       - Cheque Noche 5 ($120.00), Cheque Overtime Noche 6 ($120.50), Carta Despido Noche 7
//   • Monitor CRT del escritorio (`fnaf1:pila_monitores_ent`):
//       - NO abre cámaras de seguridad (solo la Tablet las abre)
//       - Solo brilla en dorado si salió un evento raro por probabilidad real de FNAF 1
//       - Exclusión mutua total con el Teléfono: si tocas el teléfono, la tele se apaga;
//         si tocas la tele, el teléfono se apaga mientras ves el evento y la tele se consume
//   • Probabilidades exactas de FNAF 1:
//       - Golden Freddy en CAM 2B: 1 / 32,768 por segundo (o 1-9-8-7 en Custom Night)
//       - Golden Freddy Creepy End post-muerte: 1 / 10,000
//       - Bonnie sin ojos Creepy Start: 1 / 1,000
//       - Alucinaciones IT'S ME en partida: 1 / 1,000 por segundo
//       - Easter eggs de cámara al bajar monitor (tirada 1..100):
//           CAM 4B 4 periódicos (97..100 = 4%), CAM 4A niños llorando/IT'S ME (99/100 = 1% c/u),
//           CAM 2B Freddy arrancándose la cabeza (1 = 1%), CAM 5 cabezas mirando (<=5 = 5%),
//           CAM 1C cartel IT'S ME (<=10 = 10%), CAM 1A Freddy mirando lente solo (<=10 = 10%)
// ─────────────────────────────────────────────────────────────

import { world, system } from "@minecraft/server";
import { MAPA_FNAF1 } from "./mapa_coords.js";

// Coordenadas de los bloques de easter eggs y de las cámaras de cinemática que dependen del plano.
// v5: salen de MAPA_FNAF1.eggs (las escribe tools/fnaf1_estructura_v5.py); los valores de respaldo son los del plano v4.
const EGGS_PLANO = MAPA_FNAF1.eggs ?? {};
const POS_POSTER_CAM2B = EGGS_PLANO.posterCam2B ?? { x: 16, y: 3, z: 46 }; // fnaf1:poster_celebrate
const POS_POSTER_CAM4A = EGGS_PLANO.posterCam4A ?? { x: 38, y: 3, z: 36 }; // fnaf1:poster_reglas
const POS_POSTER_CAM4B = EGGS_PLANO.posterCam4B ?? { x: 38, y: 3, z: 47 }; // fnaf1:poster_reglas
const POS_CABEZAS_CAM5 = EGGS_PLANO.cabezasCam5 ?? [
  { x: 6, y: 2, z: 6 },
  { x: 3, y: 3, z: 4 },
  { x: 3, y: 3, z: 7 },
  { x: 3, y: 3, z: 10 },
  { x: 10, y: 1, z: 10 },
];
const POS_LUZ_BACKSTAGE = EGGS_PLANO.luzBackstage ?? { x: 6, y: 3, z: 6 };
const CAM_GAMEOVER = EGGS_PLANO.gameOver ?? {
  inicio: { x: 9.8, y: 2.45, z: 8.4 }, final: { x: 7.4, y: 2.25, z: 6.9 }, objetivo: { x: 5.5, y: 2.15, z: 5.8 },
};
const CAM_VHS_PASILLO_ESTE = EGGS_PLANO.vhsPasilloEste ?? {
  p0: { x: 37.5, y: 2.6, z: 30.0 }, p1: { x: 37.5, y: 2.35, z: 43.0 },
};

// Estado interno
const PROP_CRT_EVENTO = "fnaf1:crt_evento";
let cinematicaActiva = false;
let cinematicaTipo = null;
let cinematicaSaltableDesdeTick = Infinity;
let cinematicaOnSkip = null;
let timersCine = [];
let eventoCRTDisponible = null; // null | "creepy_start" | "creepy_end" | "recorte_1..4" | "alucinacion_vhs"
let ultimoEstadoCRT = "";
let introVistaEnMundo = false;

function guardarEventoCRT() {
  try {
    world.setDynamicProperty(PROP_CRT_EVENTO, eventoCRTDisponible ?? "");
  } catch {}
}

export function cargarEventoCRTGuardado() {
  try {
    const raw = world.getDynamicProperty(PROP_CRT_EVENTO);
    if (typeof raw === "string" && raw.length > 0 && CATALOGO_CRT.some((c) => c.id === raw)) {
      eventoCRTDisponible = raw;
    } else {
      eventoCRTDisponible = null;
    }
  } catch {}
}

// Estado de Golden Freddy 3D
let goldenFreddyPendiente = false; // Póster de Golden Freddy apareció en CAM 2B -> aparecerá al bajar monitor!
let goldenFreddyActivo = false;
let goldenFreddyTicks = 0;

// Estado de alucinación instantánea en partida
let alucinacionActivaHasta = 0;

function valida(ent) {
  if (!ent) return false;
  const v = ent.isValid;
  return typeof v === "function" ? v.call(ent) : Boolean(v);
}

function agregarTimer(id) {
  timersCine.push(id);
  return id;
}

function limpiarTimersCine() {
  for (const id of timersCine) {
    try { system.clearRun(id); } catch {}
  }
  timersCine = [];
}

function jugadoresEnPizzeria(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return [];
  const centro = ctx.absPos(MAPA_FNAF1.spawnJugador);
  const res = [];
  for (const p of world.getPlayers()) {
    if (!valida(p) || p.dimension.id !== dim.id) continue;
    const dx = p.location.x - centro.x;
    const dz = p.location.z - centro.z;
    if (dx * dx + dz * dz <= 10000 || ctx.enCamaras.has(p.id) || ctx.estaEnCuartoCustom?.(p.id)) {
      res.push(p);
    }
  }
  return res;
}

// ── CAPAS PIXEL-ART EN `RP/ui/hud_screen.json` ──────────────
// Usa prefijos invisibles `§1§0§<c>` (1 char) y `§1§2§<c>` ("2<c>") ocultos por hud_title_text!
function tokenDeCodigo(c) {
  if (c.length === 2 && c[0] === "2") return `§1§2§${c[1]}`;
  return `§1§0§${c}`;
}

export function enviarCapasHUD(jugadores, codigos, stayTicks = 90) {
  const str = codigos.map(tokenDeCodigo).join("") + " ";
  for (const p of jugadores) {
    if (!valida(p)) continue;
    try { p.onScreenDisplay.setActionBar("§r"); } catch {}
    try {
      p.onScreenDisplay.setTitle(str, {
        subtitle: "",
        fadeInDuration: 0,
        stayDuration: stayTicks,
        fadeOutDuration: 0,
      });
    } catch {}
  }
}

export function limpiarCapasHUD(jugadores = world.getPlayers()) {
  for (const p of jugadores) {
    if (!valida(p)) continue;
    try {
      p.onScreenDisplay.setTitle("§1§0§0 ", {
        subtitle: "",
        fadeInDuration: 0,
        stayDuration: 1,
        fadeOutDuration: 0,
      });
    } catch {}
  }
}

function detenerSonidosCinematica(jugadores = world.getPlayers()) {
  const lista = [
    "fnaf1.tv_static",
    "fnaf1.gameover_drone",
    "fnaf1.creepy_start_hum",
    "fnaf1.golden_giggle",
    "fnaf1.golden_scream",
    "fnaf1.robot_voice",
    "fnaf1.kids_cheer",
    "fnaf1.ending_musicbox",
    "fnaf1.cine_newspaper",
    "fnaf1.chime_6am",
  ];
  for (const p of jugadores) {
    if (!valida(p)) continue;
    for (const s of lista) {
      try { p.runCommand(`stopsound @s ${s}`); } catch {}
    }
  }
}

function sonidoCine(jugadores, soundId, vol = 1.0, pitch = 1.0) {
  for (const p of jugadores) {
    if (!valida(p)) continue;
    try { p.runCommand(`playsound ${soundId} @s ~ ~ ~ ${vol} ${pitch} ${vol}`); } catch {}
  }
}

function bloquearMovimiento(jugadores, bloquear) {
  const modo = bloquear ? "disabled" : "enabled";
  for (const p of jugadores) {
    if (!valida(p)) continue;
    try { p.runCommand(`inputpermission set @s movement ${modo}`); } catch {}
  }
}

function restaurarCamarasYControl(jugadores) {
  limpiarCapasHUD(jugadores);
  bloquearMovimiento(jugadores, false);
  for (const p of jugadores) {
    if (!valida(p)) continue;
    try { p.removeEffect("invisibility"); } catch {}
    try { p.runCommand("camera @s clear"); } catch {}
  }
}

function animarEstatica(jugadores, duracionTicks, capaExtra = null) {
  const frames = ["a", "b", "c", "d"];
  for (let t = 0; t < duracionTicks; t += 2) {
    const f = frames[(t >> 1) % frames.length];
    agregarTimer(system.runTimeout(() => {
      if (!cinematicaActiva) return;
      const capas = capaExtra ? [capaExtra, f] : [f];
      enviarCapasHUD(jugadores, capas, 8);
    }, t));
  }
}

// ── CONSULTAS DE ESTADO EXPORTADAS ───────────────────────────
export function hayCinematicaActiva() {
  return cinematicaActiva;
}

export function getEventoCRTDisponible() {
  return eventoCRTDisponible;
}

export function esIntroYaVista() {
  return introVistaEnMundo;
}

export function marcarIntroVista(v = true) {
  introVistaEnMundo = v;
}

export function cancelarCinematicaActiva(ctx) {
  limpiarTimersCine();
  const jugs = ctx ? jugadoresEnPizzeria(ctx) : world.getPlayers();
  detenerSonidosCinematica(jugs);
  cinematicaActiva = false;
  cinematicaTipo = null;
  cinematicaSaltableDesdeTick = Infinity;
  cinematicaOnSkip = null;
  restaurarCamarasYControl(jugs);
  if (ctx) {
    restaurarLuzBackstage(ctx);
    ctx.actualizarTelefonoBrillante?.(true);
    actualizarMonitorCRTBrillante(ctx, true);
  }
}

// ── MONITOR CRT 3D DEL ESCRITORIO (`fnaf1:pila_monitores_ent`) ─
export function asegurarPilaMonitoresEntidad(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen || !MAPA_FNAF1.pilaMonitores) return null;
  const rel = MAPA_FNAF1.pilaMonitores;
  const blkPos = ctx.absPos(rel);
  const entPos = { x: blkPos.x + 0.5, y: blkPos.y, z: blkPos.z + 0.5 };
  try {
    const b = dim.getBlock(blkPos);
    if (!b) return null;
    if (b.typeId === "fnaf1:pila_monitores") {
      b.setType("minecraft:air");
    }
  } catch {
    return null;
  }
  try {
    const ents = dim.getEntities({ type: "fnaf1:pila_monitores_ent", location: entPos, maxDistance: 1.6 });
    let ent = ents[0] ?? null;
    for (let i = 1; i < ents.length; i++) {
      if (valida(ents[i])) ents[i].remove();
    }
    if (ent && valida(ent)) return ent;
    ent = dim.spawnEntity("fnaf1:pila_monitores_ent", entPos);
    ent.setRotation({ x: 0, y: 0 });
    ent.setProperty("fnaf1:yaw", 0);
    ent.setProperty("fnaf1:encendida", !ctx.estado.apagon);
    ent.setProperty("fnaf1:brillando", false);
    return ent;
  } catch {
    return null;
  }
}

export function actualizarMonitorCRTBrillante(ctx, forzar = false) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return false;
  const encendida = !ctx.estado.apagon;
  // La tele CRT SOLO brilla en dorado si salió un evento raro real Y no hay noche/apagón/cinemática activa!
  const brillando = Boolean(eventoCRTDisponible) && !ctx.estado.nocheActiva && !ctx.estado.apagon && !cinematicaActiva;
  const firma = `${encendida ? 1 : 0}_${brillando ? 1 : 0}`;

  const ent = asegurarPilaMonitoresEntidad(ctx);
  if (!ent || !valida(ent)) return false;

  let desfasado = forzar || firma !== ultimoEstadoCRT;
  if (!desfasado) {
    try {
      if (
        Boolean(ent.getProperty("fnaf1:encendida")) !== encendida ||
        Boolean(ent.getProperty("fnaf1:brillando")) !== brillando
      ) {
        desfasado = true;
      }
    } catch {
      desfasado = true;
    }
  }
  if (!desfasado) return true;

  try {
    ent.setProperty("fnaf1:encendida", encendida);
    ent.setProperty("fnaf1:brillando", brillando);
    ultimoEstadoCRT = firma;
    return true;
  } catch {
    return false;
  }
}

// Chispitas doradas ESTRICTAMENTE ENCIMA de la pila de monitores CRT (+1.58 > altura 1.50) cuando brilla!
export function tickParticulasCRT(ctx) {
  if (!eventoCRTDisponible || ctx.estado.nocheActiva || ctx.estado.apagon || cinematicaActiva) return;
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen || !MAPA_FNAF1.pilaMonitores) return;
  const mp = ctx.absPos(MAPA_FNAF1.pilaMonitores);
  try {
    dim.spawnParticle("fnaf1:brillo_oro", { x: mp.x + 0.5, y: mp.y + 1.58, z: mp.z + 0.5 });
  } catch {}
}

// ── PROBABILIDADES EXACTAS DE EVENTOS RAROS EN LA TELE CRT ───
// Jamás fuerza un evento si las probabilidades reales de FNAF 1 no salen!
export function tirarEventoCRTPorProbabilidadReal(ctx, origen = "muerte") {
  eventoCRTDisponible = null;

  if (origen === "muerte") {
    // 1. Creepy End (Golden Freddy post-Game Over): 1 / 10,000 exacto del código FNAF 1!
    if (Math.random() < 1 / 10000) {
      eventoCRTDisponible = "creepy_end";
    }
    // 2. Creepy Start (Bonnie sin ojos): 1 / 1,000 exacto del código FNAF 1!
    else if (Math.random() < 1 / 1000) {
      eventoCRTDisponible = "creepy_start";
    }
    // 3. Tirada 1..100 oficial de recortes CAM 4B (97..100 = 4%) y cinta corrupta IT'S ME (1 = 1%)
    else {
      const roll = Math.floor(Math.random() * 100) + 1;
      if (roll === 97) eventoCRTDisponible = "recorte_1";
      else if (roll === 98) eventoCRTDisponible = "recorte_2";
      else if (roll === 99) eventoCRTDisponible = "recorte_3";
      else if (roll === 100) eventoCRTDisponible = "recorte_4";
      else if (roll === 1) eventoCRTDisponible = "alucinacion_vhs";
    }
  } else if (origen === "victoria") {
    // Al volver a la oficina tras sobrevivir una noche: Creepy Start 1/1,000 o archivo 1..100
    if (Math.random() < 1 / 1000) {
      eventoCRTDisponible = "creepy_start";
    } else {
      const roll = Math.floor(Math.random() * 100) + 1;
      if (roll === 97) eventoCRTDisponible = "recorte_1";
      else if (roll === 98) eventoCRTDisponible = "recorte_2";
      else if (roll === 99) eventoCRTDisponible = "recorte_3";
      else if (roll === 100) eventoCRTDisponible = "recorte_4";
      else if (roll === 1) eventoCRTDisponible = "alucinacion_vhs";
    }
  } else if (origen === "inicio") {
    // Al iniciar/construir pizzería: solo 1/1,000 exacto de Creepy Start! (99.9% NO brilla)
    if (Math.random() < 1 / 1000) {
      eventoCRTDisponible = "creepy_start";
    }
  }

  guardarEventoCRT();
  actualizarMonitorCRTBrillante(ctx, true);
  return eventoCRTDisponible;
}

// Catálogo numerado (1..7) de todas las cinemáticas/eventos raros de la tele CRT
export const CATALOGO_CRT = [
  { num: 1, id: "creepy_start",    nombre: "Bonnie sin ojos (Creepy Start)" },
  { num: 2, id: "creepy_end",      nombre: "Golden Freddy (Creepy End)" },
  { num: 3, id: "recorte_1",       nombre: "Recorte 1 · Niños desaparecidos" },
  { num: 4, id: "recorte_2",       nombre: "Recorte 2 · Sospechoso arrestado" },
  { num: 5, id: "recorte_3",       nombre: "Recorte 3 · Quejas de sanidad" },
  { num: 6, id: "recorte_4",       nombre: "Recorte 4 · Cierre de la pizzería" },
  { num: 7, id: "alucinacion_vhs", nombre: "Cinta VHS corrupta (IT'S ME)" },
];

// Para pruebas manuales con `/scriptevent fnaf1:tele <1..7>` o `/scriptevent fnaf1:evento_crt <tipo|1..7>`
export function forzarEventoCRT(ctx, entrada) {
  const txt = String(entrada ?? "").trim().toLowerCase();
  const num = /^\d+$/.test(txt) ? parseInt(txt, 10) : NaN;
  const item = Number.isFinite(num)
    ? CATALOGO_CRT.find((c) => c.num === num)
    : CATALOGO_CRT.find((c) => c.id === txt);
  if (!item) return null;
  eventoCRTDisponible = item.id;
  guardarEventoCRT();
  actualizarMonitorCRTBrillante(ctx, true);
  return item;
}

// EXCLUSIÓN MUTUA: Si el jugador hace clic en el TELÉFONO, la tele CRT apaga su brillo dorado y se descarta el evento!
export function consumirEventoCRTAlUsarTelefono(ctx) {
  if (eventoCRTDisponible !== null) {
    eventoCRTDisponible = null;
    guardarEventoCRT();
    actualizarMonitorCRTBrillante(ctx, true);
  }
}

// Clic en el monitor CRT (ya NO abre cámaras de seguridad!)
export function manejarClicMonitorCRT(ctx, jugador) {
  if (!jugador || cinematicaActiva) return;
  const dim = ctx.getDimOficina();
  const posCRT = ctx.absPos(MAPA_FNAF1.pilaMonitores ?? { x: 24, y: 2, z: 42 });

  if (ctx.estado.apagon) {
    if (dim && posCRT) ctx.sonido(dim, "random.click", posCRT, { volume: 0.65, pitch: 0.45 });
    jugador.onScreenDisplay.setActionBar("§c[Monitor CRT] Sin energía.");
    return;
  }

  // Si NO hay evento raro disponible (o estás en medio del turno nocturno):
  // JAMÁS abre las cámaras — solo hace chasquido analógico CRT!
  if (!eventoCRTDisponible || ctx.estado.nocheActiva) {
    if (dim && posCRT) ctx.sonido(dim, "fnaf1.tv_click", posCRT, { volume: 0.75, pitch: 0.95 + Math.random() * 0.1 });
    jugador.onScreenDisplay.setActionBar("§8[Monitor CRT] §7Solo señal de estática... §8(Usa la Tablet para las cámaras)");
    return;
  }

  // ¡Hay un evento raro real disponible en la tele CRT!
  // EXCLUSIÓN MUTUA: se consume el evento (apaga tele) y se apaga el brillo dorado del teléfono mientras dura!
  const tipo = eventoCRTDisponible;
  eventoCRTDisponible = null;
  guardarEventoCRT();
  reproducirEventoCRT(ctx, tipo);
}

// ── REPRODUCCIÓN DE EVENTOS RAROS EN LA TELE CRT ─────────────
export function reproducirEventoCRT(ctx, tipo) {
  if (cinematicaActiva) return;
  const jugs = jugadoresEnPizzeria(ctx);
  if (jugs.length === 0) return;

  cinematicaActiva = true;
  cinematicaTipo = `crt_${tipo}`;
  limpiarTimersCine();

  // Apagar brillo dorado de la tele Y del teléfono (exclusión mutua) + silenciar música diurna
  actualizarMonitorCRTBrillante(ctx, true);
  ctx.actualizarTelefonoBrillante?.(true);
  ctx.detenerMusicaFnaf?.(true);

  for (const p of jugs) {
    if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
  }
  bloquearMovimiento(jugs, true);

  // Acercamiento cinematográfico suave apuntando exactamente al centro de la pantalla CRT central!
  const tvPos = ctx.absPos(MAPA_FNAF1.pilaMonitores ?? { x: 24, y: 2, z: 42 });
  const camStart = { x: tvPos.x + 1.15, y: tvPos.y + 1.05, z: tvPos.z + 2.35 };
  const camClose = { x: tvPos.x + 0.50, y: tvPos.y + 0.86, z: tvPos.z + 1.18 };
  const lookAt = { x: tvPos.x + 0.50, y: tvPos.y + 0.84, z: tvPos.z + 0.55 };

  for (const p of jugs) {
    try {
      p.runCommand(`camera @s set minecraft:free pos ${camStart.x.toFixed(2)} ${camStart.y.toFixed(2)} ${camStart.z.toFixed(2)} facing ${lookAt.x.toFixed(2)} ${lookAt.y.toFixed(2)} ${lookAt.z.toFixed(2)}`);
    } catch {}
  }
  agregarTimer(system.runTimeout(() => {
    for (const p of jugs) {
      try {
        p.runCommand(`camera @s set minecraft:free ease 0.65 out_quad pos ${camClose.x.toFixed(2)} ${camClose.y.toFixed(2)} ${camClose.z.toFixed(2)} facing ${lookAt.x.toFixed(2)} ${lookAt.y.toFixed(2)} ${lookAt.z.toFixed(2)}`);
      } catch {}
    }
  }, 1));

  sonidoCine(jugs, "fnaf1.tv_click", 0.9, 0.9);

  const terminarEventoCRT = () => {
    limpiarTimersCine();
    detenerSonidosCinematica(jugs);
    cinematicaActiva = false;
    cinematicaTipo = null;
    cinematicaSaltableDesdeTick = Infinity;
    cinematicaOnSkip = null;
    restaurarCamarasYControl(jugs);
    ctx.actualizarNieblaTodos?.();
    ctx.actualizarTelefonoBrillante?.(true);
    actualizarMonitorCRTBrillante(ctx, true);
  };

  // Arranca el evento tras el acercamiento de 0.75s (15 ticks)
  agregarTimer(system.runTimeout(() => {
    if (!cinematicaActiva) return;

    if (tipo === "creepy_start") {
      // BONNIE SIN OJOS (`Creepy Start` — 9.5s cuencas negras + 0.5s pupilas blancas!)
      sonidoCine(jugs, "fnaf1.tv_static", 0.65, 1.0);
      animarEstatica(jugs, 10);
      agregarTimer(system.runTimeout(() => {
        if (!cinematicaActiva) return;
        detenerSonidosCinematica(jugs);
        sonidoCine(jugs, "fnaf1.creepy_start_hum", 0.95, 1.0);
        enviarCapasHUD(jugs, ["e"], 210); // Cuencas completamente negras durante 9.5s (190 ticks)
        // Refrescar título a los 4.5s para que nunca caduque
        agregarTimer(system.runTimeout(() => {
          if (cinematicaActiva) enviarCapasHUD(jugs, ["e"], 140);
        }, 90));
        // A los 9.5s (190 ticks): ¡destello repentino de pupilas blancas durante 0.5s (10 ticks)!
        agregarTimer(system.runTimeout(() => {
          if (cinematicaActiva) enviarCapasHUD(jugs, ["t"], 20);
        }, 190));
        // Corte brusco de estática y regreso a la oficina
        agregarTimer(system.runTimeout(() => {
          if (!cinematicaActiva) return;
          sonidoCine(jugs, "fnaf1.tv_static", 0.7, 1.15);
          animarEstatica(jugs, 10);
        }, 202));
        agregarTimer(system.runTimeout(terminarEventoCRT, 214));
      }, 10));
      return;
    }

    if (tipo === "creepy_end") {
      // GOLDEN FREDDY (`Creepy End` — grito distorsionado + primer plano tembloroso + corte a negro!)
      sonidoCine(jugs, "fnaf1.tv_static", 0.75, 1.0);
      animarEstatica(jugs, 10);
      agregarTimer(system.runTimeout(() => {
        if (!cinematicaActiva) return;
        detenerSonidosCinematica(jugs);
        sonidoCine(jugs, "fnaf1.jumpscare", 1.1, 1.0);
        for (let t = 0; t < 54; t += 2) {
          const glitch = (t % 4 === 0) || Math.random() < 0.45;
          agregarTimer(system.runTimeout(() => {
            if (!cinematicaActiva) return;
            enviarCapasHUD(jugs, [glitch ? "s" : "f"], 8);
          }, t));
        }
        agregarTimer(system.runTimeout(() => {
          if (!cinematicaActiva) return;
          for (const p of jugs) {
            try { p.runCommand("camera @s fade time 0.05 1.1 0.4 color 0 0 0"); } catch {}
          }
          limpiarCapasHUD(jugs);
        }, 56));
        agregarTimer(system.runTimeout(terminarEventoCRT, 78));
      }, 10));
      return;
    }

    if (tipo.startsWith("recorte_")) {
      // ARCHIVO MICROFILM DE PERIÓDICOS CAM 4B (recorte_1..4) — Shift para salir tras 1.5s!
      const mapaCodigo = { recorte_1: "k", recorte_2: "l", recorte_3: "m", recorte_4: "n" };
      const cod = mapaCodigo[tipo] ?? "k";
      sonidoCine(jugs, "fnaf1.tv_static", 0.55, 1.1);
      animarEstatica(jugs, 8);
      agregarTimer(system.runTimeout(() => {
        if (!cinematicaActiva) return;
        detenerSonidosCinematica(jugs);
        sonidoCine(jugs, "fnaf1.cine_newspaper", 0.88, 1.0);
        enviarCapasHUD(jugs, [cod, "v"], 190);
        cinematicaSaltableDesdeTick = system.currentTick + 30;
        cinematicaOnSkip = () => {
          sonidoCine(jugs, "fnaf1.tv_click", 0.75, 0.9);
          terminarEventoCRT();
        };
        agregarTimer(system.runTimeout(() => {
          if (cinematicaActiva) enviarCapasHUD(jugs, [cod, "v"], 120);
        }, 85));
        agregarTimer(system.runTimeout(() => {
          if (!cinematicaActiva) return;
          sonidoCine(jugs, "fnaf1.tv_static", 0.5, 1.15);
          animarEstatica(jugs, 8);
        }, 168));
        agregarTimer(system.runTimeout(terminarEventoCRT, 178));
      }, 8));
      return;
    }

    // `alucinacion_vhs`: CINTA DE SEGURIDAD CORRUPTA (cámara espectador por Pasillo Este + flashes IT'S ME!)
    sonidoCine(jugs, "fnaf1.tv_static", 0.7, 1.0);
    animarEstatica(jugs, 10);
    agregarTimer(system.runTimeout(() => {
      if (!cinematicaActiva) return;
      detenerSonidosCinematica(jugs);
      const p0 = ctx.absPos(CAM_VHS_PASILLO_ESTE.p0);
      const p1 = ctx.absPos(CAM_VHS_PASILLO_ESTE.p1);
      for (const p of jugs) {
        try {
          p.runCommand("fog @s remove fnaf1_fog");
          p.runCommand("fog @s push fnaf1:cam_esquina_fog fnaf1_fog");
          p.runCommand(`camera @s set minecraft:free pos ${p0.x.toFixed(2)} ${p0.y.toFixed(2)} ${p0.z.toFixed(2)} rot 6 0`);
        } catch {}
      }
      agregarTimer(system.runTimeout(() => {
        for (const p of jugs) {
          try {
            p.runCommand(`camera @s set minecraft:free ease 5.0 in_out_sine pos ${p1.x.toFixed(2)} ${p1.y.toFixed(2)} ${p1.z.toFixed(2)} rot 10 8`);
          } catch {}
        }
      }, 1));
      enviarCapasHUD(jugs, ["v"], 130);
      sonidoCine(jugs, "fnaf1.gameover_drone", 0.7, 1.08);
      // Ráfagas repentinas de alucinaciones pixel-art (IT'S ME, niños llorando, Bonnie, Freddy ojos humanos)
      const golpes = [
        [22, "w", true], [26, "z", false], [30, "v", false],
        [52, "x", true], [56, "w", false], [60, "y", false], [64, "v", false],
        [82, "z", true], [86, "w", false], [90, "a", false],
      ];
      for (const [dt, capa, conVoz] of golpes) {
        agregarTimer(system.runTimeout(() => {
          if (!cinematicaActiva) return;
          if (conVoz) sonidoCine(jugs, "fnaf1.robot_voice", 0.9, 0.95 + Math.random() * 0.12);
          enviarCapasHUD(jugs, capa === "v" ? ["v"] : [capa, "v"], 25);
        }, dt));
      }
      agregarTimer(system.runTimeout(() => {
        if (!cinematicaActiva) return;
        sonidoCine(jugs, "fnaf1.tv_static", 0.65, 1.0);
        animarEstatica(jugs, 10);
      }, 96));
      agregarTimer(system.runTimeout(terminarEventoCRT, 108));
    }, 10));
  }, 15));
}

// ── CINEMÁTICA 1: PERIÓDICO INTRODUCTORIO "HELP WANTED" ──────
export function reproducirCinematicaIntro(ctx, alTerminar = null) {
  if (cinematicaActiva) {
    alTerminar?.();
    return;
  }
  const jugs = jugadoresEnPizzeria(ctx);
  if (jugs.length === 0) {
    alTerminar?.();
    return;
  }

  cinematicaActiva = true;
  cinematicaTipo = "intro";
  introVistaEnMundo = true;
  limpiarTimersCine();

  for (const p of jugs) {
    if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
    else ctx.limpiarAnimMonitor(p, false);
  }
  bloquearMovimiento(jugs, true);
  ctx.detenerMusicaFnaf?.(true);
  ctx.actualizarTelefonoBrillante?.(true);
  actualizarMonitorCRTBrillante(ctx, true);

  sonidoCine(jugs, "fnaf1.cine_newspaper", 0.9, 1.0);
  enviarCapasHUD(jugs, ["20", "h"], 120);

  let cerrandoIntro = false;
  const finalizar = () => {
    if (cerrandoIntro) return;
    cerrandoIntro = true;
    limpiarTimersCine();
    detenerSonidosCinematica(jugs);
    enviarCapasHUD(jugs, ["20"], 40);
    agregarTimer(system.runTimeout(() => {
      cinematicaActiva = false;
      cinematicaTipo = null;
      cinematicaSaltableDesdeTick = Infinity;
      cinematicaOnSkip = null;
      ctx.actualizarNieblaTodos?.();
      ctx.actualizarTelefonoBrillante?.(true);
      actualizarMonitorCRTBrillante(ctx, true);
      if (alTerminar) alTerminar();
      else restaurarCamarasYControl(jugs);
    }, 8));
  };

  // Shift para saltar después de 1.5s si ya lo leíste
  cinematicaSaltableDesdeTick = system.currentTick + 30;
  cinematicaOnSkip = finalizar;

  agregarTimer(system.runTimeout(() => {
    if (cinematicaActiva) enviarCapasHUD(jugs, ["20", "h"], 80);
  }, 60));
  agregarTimer(system.runTimeout(finalizar, 108)); // 5.4s de lectura cómoda
}

// ── TARJETA OFICIAL DE INICIO DE NOCHE (Clickteam `What Day`: 12:00 AM · Noche 1..7) ─
export function reproducirTarjetaNoche(ctx, numNoche, alTerminar = null) {
  if (cinematicaActiva) {
    alTerminar?.();
    return;
  }
  const jugs = jugadoresEnPizzeria(ctx);
  if (jugs.length === 0) {
    alTerminar?.();
    return;
  }

  cinematicaActiva = true;
  cinematicaTipo = `tarjeta_n${numNoche}`;
  limpiarTimersCine();

  for (const p of jugs) {
    if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
    else ctx.limpiarAnimMonitor(p, false);
  }
  bloquearMovimiento(jugs, true);
  ctx.detenerMusicaFnaf?.(true);
  ctx.actualizarTelefonoBrillante?.(true);
  actualizarMonitorCRTBrillante(ctx, true);

  const codigos = ["2a", "2b", "2c", "2d", "2e", "2f", "2g"];
  const cod = codigos[Math.max(0, Math.min(6, (numNoche || 1) - 1))];

  // Breve chasquido CRT (0.2s) -> tarjeta pixel-art centrada "12:00 AM · Noche X" (2.0s) -> fade a la oficina!
  sonidoCine(jugs, "fnaf1.tv_click", 0.72, 1.05);
  enviarCapasHUD(jugs, ["20", "a"], 12);
  agregarTimer(system.runTimeout(() => enviarCapasHUD(jugs, ["20", "b"], 12), 2));

  agregarTimer(system.runTimeout(() => {
    if (!cinematicaActiva) return;
    sonidoCine(jugs, "note.bell", 0.85, 0.82);
    enviarCapasHUD(jugs, ["20", cod], 60);
  }, 4));

  agregarTimer(system.runTimeout(() => {
    if (!cinematicaActiva) return;
    enviarCapasHUD(jugs, ["20"], 60);
    for (const p of jugs) {
      try { p.runCommand("camera @s clear"); } catch {}
    }
  }, 44));

  agregarTimer(system.runTimeout(() => {
    for (const p of jugs) {
      try { p.runCommand("camera @s fade time 0 0.5 0.55 color 0 0 0"); } catch {}
    }
  }, 52));
  agregarTimer(system.runTimeout(() => {
    limpiarTimersCine();
    cinematicaActiva = false;
    cinematicaTipo = null;
    alucinacionActivaHasta = system.currentTick + 20;
    // Preparar la oficina bajo ambas capas; el fundido de cámara sigue en negro al retirar el HUD.
    alTerminar?.();
    ctx.actualizarNieblaTodos?.();
    ctx.actualizarTelefonoBrillante?.(true);
    actualizarMonitorCRTBrillante(ctx, true);
    limpiarCapasHUD(jugs);
    bloquearMovimiento(jugs, false);
  }, 55));
}

// ── CINEMÁTICA 2: 5:59 AM -> 6:00 AM FLUIDA + CONFETI ANIMADO + CHEQUES / PINK SLIP ─
export function reproducirCinematica6AM(ctx, numNoche, alTerminar = null) {
  if (cinematicaActiva) {
    limpiarTimersCine();
  }
  const jugs = jugadoresEnPizzeria(ctx);
  if (jugs.length === 0) {
    alTerminar?.();
    return;
  }

  cinematicaActiva = true;
  cinematicaTipo = "6am";
  limpiarTimersCine();

  for (const p of jugs) {
    if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
  }
  bloquearMovimiento(jugs, true);
  ctx.detenerMusicaFnaf?.(true);
  ctx.detenerLlamadaTelefono?.(true);
  ctx.actualizarTelefonoBrillante?.(true);
  actualizarMonitorCRTBrillante(ctx, true);

  for (const p of jugs) {
    try { p.runCommand("camera @s fade time 0.2 0.25 0.2 color 0 0 0"); } catch {}
  }
  sonidoCine(jugs, "fnaf1.chime_6am", 1.0, 1.0);

  // Secuencia fluida 10 FPS del reloj (centrada al píxel):
  //   0..24t (1.2s): "5 AM"
  //   24..36t: giro mecánico suave de 6 pasos ("8", "9", "i", "j", "21", "22") cada 2 ticks!
  //   42..126t: confeti cayendo animado en bucle ("o", "23", "24", "25") cada 4 ticks + "Yaaay!!"
  enviarCapasHUD(jugs, ["7"], 36);
  const roll = [
    [24, "8"],
    [26, "9"],
    [28, "i"],
    [30, "j"],
    [32, "21"],
    [34, "22"],
  ];
  for (const [dt, cod] of roll) {
    agregarTimer(system.runTimeout(() => {
      if (cinematicaActiva) enviarCapasHUD(jugs, [cod], 14);
    }, dt));
  }

  // Arranque del festejo infantil y confeti animado cayendo (cuadros o -> 23 -> 24 -> 25 en bucle!)
  const confFrames = ["o", "23", "24", "25"];
  agregarTimer(system.runTimeout(() => {
    if (!cinematicaActiva) return;
    sonidoCine(jugs, "fnaf1.kids_cheer", 0.92, 1.0);
  }, 42));
  for (let t = 42, k = 0; t <= 122; t += 4, k++) {
    const cf = confFrames[k % confFrames.length];
    agregarTimer(system.runTimeout(() => {
      if (cinematicaActiva) enviarCapasHUD(jugs, [cf], 14);
    }, t));
  }

  // A los 6.4s (128 ticks): si es Noche 5, 6 o 7 -> encadena al cheque / carta de despido!
  agregarTimer(system.runTimeout(() => {
    if (!cinematicaActiva) return;
    if (numNoche === 5 || numNoche === 6 || numNoche >= 7) {
      reproducirCinematicaFinal(ctx, numNoche, alTerminar);
    } else {
      detenerSonidosCinematica(jugs);
      for (const p of jugs) {
        try { p.runCommand("camera @s fade time 0.2 0.35 0.45 color 0 0 0"); } catch {}
      }
      limpiarCapasHUD(jugs);
      agregarTimer(system.runTimeout(() => {
        cinematicaActiva = false;
        cinematicaTipo = null;
        restaurarCamarasYControl(jugs);
        ctx.actualizarNieblaTodos?.();
        ctx.actualizarTelefonoBrillante?.(true);
        actualizarMonitorCRTBrillante(ctx, true);
        alTerminar?.();
      }, 10));
    }
  }, 128));
}

// ── CINEMÁTICAS 4/5/6: FINALES OFICIALES (CHEQUE $120, OVERTIME $120.50, PINK SLIP) ─
export function reproducirCinematicaFinal(ctx, numNoche, alTerminar = null) {
  const jugs = jugadoresEnPizzeria(ctx);
  if (jugs.length === 0) {
    cinematicaActiva = false;
    alTerminar?.();
    return;
  }
  cinematicaActiva = true;
  cinematicaTipo = `final_n${numNoche}`;
  limpiarTimersCine();
  for (const p of jugs) {
    if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
    else ctx.limpiarAnimMonitor?.(p, false);
  }
  bloquearMovimiento(jugs, true);
  ctx.detenerMusicaFnaf?.(true);
  detenerSonidosCinematica(jugs);

  const cod = numNoche >= 7 ? "r" : (numNoche === 6 ? "q" : "p");
  sonidoCine(jugs, "fnaf1.ending_musicbox", 0.92, 1.0);
  enviarCapasHUD(jugs, [cod], 140);

  let cerrandoFinal = false;
  const salir = () => {
    if (cerrandoFinal) return;
    cerrandoFinal = true;
    limpiarTimersCine();
    detenerSonidosCinematica(jugs);
    for (const p of jugs) {
      try { p.runCommand("camera @s fade time 0.25 0.35 0.5 color 0 0 0"); } catch {}
    }
    limpiarCapasHUD(jugs);
    agregarTimer(system.runTimeout(() => {
      cinematicaActiva = false;
      cinematicaTipo = null;
      cinematicaSaltableDesdeTick = Infinity;
      cinematicaOnSkip = null;
      restaurarCamarasYControl(jugs);
      ctx.actualizarNieblaTodos?.();
      ctx.actualizarTelefonoBrillante?.(true);
      actualizarMonitorCRTBrillante(ctx, true);
      alTerminar?.();
    }, 10));
  };

  cinematicaSaltableDesdeTick = system.currentTick + 45;
  cinematicaOnSkip = salir;

  agregarTimer(system.runTimeout(() => {
    if (cinematicaActiva) enviarCapasHUD(jugs, [cod], 100);
  }, 95));
  agregarTimer(system.runTimeout(salir, 180)); // 9.0s disfrutando la cajita de música y el cheque/carta
}

// ── CINEMÁTICA 3: GAME OVER EN BACKSTAGE (METIDO EN TRAJE DE FREDDY!) ─
let luzBackstageGuardada = null;

function ponerLuzBackstage(ctx, nivel) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  const p = ctx.absPos(POS_LUZ_BACKSTAGE);
  try {
    const b = dim.getBlock(p);
    if (!b) return;
    if (luzBackstageGuardada === null) luzBackstageGuardada = b.typeId;
    if (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block")) {
      b.setType(nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air");
    }
  } catch {}
}

function restaurarLuzBackstage(ctx) {
  if (luzBackstageGuardada === null) return;
  const dim = ctx.getDimOficina();
  const prev = luzBackstageGuardada;
  luzBackstageGuardada = null;
  if (!dim || !ctx.estado.origen) return;
  try {
    const b = dim.getBlock(ctx.absPos(POS_LUZ_BACKSTAGE));
    if (b && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
      b.setType(prev);
    }
  } catch {}
}

export function reproducirCinematicaGameOver(ctx, asesinoId, alTerminar = null) {
  const jugs = jugadoresEnPizzeria(ctx);
  if (jugs.length === 0) {
    alTerminar?.();
    return;
  }

  cinematicaActiva = true;
  cinematicaTipo = "gameover";
  limpiarTimersCine();
  for (const p of jugs) {
    if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
    else ctx.limpiarAnimMonitor?.(p, false);
  }
  bloquearMovimiento(jugs, true);
  ctx.detenerMusicaFnaf?.(true);
  ctx.detenerLlamadaTelefono?.(true);
  ctx.actualizarTelefonoBrillante?.(true);
  actualizarMonitorCRTBrillante(ctx, true);

  // FASE 1 (0..48 ticks = 2.4s): Estática CRT intensa (frame `Died` de FNAF 1!)
  sonidoCine(jugs, "fnaf1.tv_static", 0.92, 1.0);
  animarEstatica(jugs, 48);

  // FASE 2 (48..178 ticks = 6.5s): Cámara espectador fluida en 3D dentro de BACKSTAGE (Parts & Service)
  // con las cabezas de repuesto mirándote, spotlight parpadeando y marco POV de máscara de Freddy + GAME OVER!
  agregarTimer(system.runTimeout(() => {
    if (!cinematicaActiva) return;
    detenerSonidosCinematica(jugs);
    sonidoCine(jugs, "fnaf1.gameover_drone", 0.88, 1.0);
    setCabezasBackstageMirando(ctx, true);
    ponerLuzBackstage(ctx, 6);

    // Trayectoria cinematográfica fluida mirando hacia la mesa con la cabeza del Endoesqueleto y cabezas de repuesto!
    const pInicio = ctx.absPos(CAM_GAMEOVER.inicio);
    const pFinal = ctx.absPos(CAM_GAMEOVER.final);
    const objetivo = ctx.absPos(CAM_GAMEOVER.objetivo);

    for (const p of jugs) {
      try {
        p.runCommand("fog @s remove fnaf1_fog");
        p.runCommand("fog @s push fnaf1:cam_fog fnaf1_fog");
        p.runCommand(`camera @s set minecraft:free pos ${pInicio.x.toFixed(2)} ${pInicio.y.toFixed(2)} ${pInicio.z.toFixed(2)} facing ${objetivo.x.toFixed(2)} ${objetivo.y.toFixed(2)} ${objetivo.z.toFixed(2)}`);
      } catch {}
    }
    agregarTimer(system.runTimeout(() => {
      for (const p of jugs) {
        try {
          p.runCommand(`camera @s set minecraft:free ease 5.6 in_out_sine pos ${pFinal.x.toFixed(2)} ${pFinal.y.toFixed(2)} ${pFinal.z.toFixed(2)} facing ${objetivo.x.toFixed(2)} ${objetivo.y.toFixed(2)} ${objetivo.z.toFixed(2)}`);
        } catch {}
      }
    }, 1));

    // Máscara translúcida de Freddy POV + viñeta CRT sobre Backstage 3D!
    enviarCapasHUD(jugs, ["g", "v"], 140);

    // Parpadeos de luz dramáticos en Backstage + flash breve del traje de Freddy con ojos humanos!
    const parpadeos = [
      [22, 4, false], [26, 7, false], [48, 3, false], [52, 6, false],
      [74, 2, true],  [98, 6, false], [112, 3, false],
    ];
    for (const [dt, lvl, flashTraje] of parpadeos) {
      agregarTimer(system.runTimeout(() => {
        if (!cinematicaActiva) return;
        ponerLuzBackstage(ctx, lvl);
        if (flashTraje) {
          // Mostrar 1.2s del clásico plano del traje de Freddy en la mesa con ojos humanos saliendo!
          enviarCapasHUD(jugs, ["u", "v"], 32);
        } else {
          enviarCapasHUD(jugs, ["g", "v"], 60);
        }
      }, dt));
    }
  }, 48));

  // FASE 3 (182 ticks = 9.1s): Cierre limpio -> volver a oficina + tirar probabilidad REAL de evento CRT!
  agregarTimer(system.runTimeout(() => {
    if (!cinematicaActiva) return;
    detenerSonidosCinematica(jugs);
    for (const p of jugs) {
      try { p.runCommand("camera @s fade time 0.15 0.35 0.45 color 0 0 0"); } catch {}
    }
    limpiarCapasHUD(jugs);
    restaurarLuzBackstage(ctx);
    setCabezasBackstageMirando(ctx, false);

    agregarTimer(system.runTimeout(() => {
      cinematicaActiva = false;
      cinematicaTipo = null;
      restaurarCamarasYControl(jugs);
      alTerminar?.();
      ctx.actualizarNieblaTodos?.();
      // Tirada REAL post-muerte (1/10,000 Creepy End, 1/1,000 Creepy Start, 4% periódicos, 1% cinta; ~94.9% NADA!)
      tirarEventoCRTPorProbabilidadReal(ctx, "muerte");
      ctx.actualizarTelefonoBrillante?.(true);
      actualizarMonitorCRTBrillante(ctx, true);
    }, 8));
  }, 182));
}

// ── ALUCINACIÓN EN PARTIDA (1 / 1,000 POR SEGUNDO REAL DE FNAF 1!) ─
// Fiel al código fuente de FNAF 1: las alucinaciones aleatorias de oficina ("IT'S ME", caras parpadeantes)
// SOLO ocurren cuando el jugador está en la oficina (no mirando cámaras ni subiendo/bajando el monitor),
// así jamás estorban ni se cruzan con el visor de cámaras ni su animación de subida/bajada.
export function dispararAlucinacion(ctx, permitirEnCamaras = false) {
  if (cinematicaActiva) return;
  const todos = jugadoresEnPizzeria(ctx);
  const jugs = permitirEnCamaras
    ? todos
    : todos.filter((p) => !ctx.enCamaras.has(p.id) && !ctx.estaAbriendoCamaras?.(p.id));
  if (jugs.length === 0) return;
  const ahora = system.currentTick;
  if (ahora < alucinacionActivaHasta) return;
  alucinacionActivaHasta = ahora + 26;

  sonidoCine(jugs, "fnaf1.robot_voice", 0.85, 0.94 + Math.random() * 0.14);
  // Ráfaga rapidísima de 0.85s (igual que el original: alterna IT'S ME, Bonnie sin ojos, Freddy ojos humanos!)
  const secuencia = ["w", "x", "w", "y", "w", "x", "z", "w"];
  for (let i = 0; i < secuencia.length; i++) {
    const cod = secuencia[i];
    system.runTimeout(() => {
      if (cinematicaActiva) return;
      const visibles = jugs.filter((p) => valida(p) && !ctx.enCamaras.has(p.id) && !ctx.estaAbriendoCamaras?.(p.id));
      if (visibles.length > 0) enviarCapasHUD(visibles, [cod], 4);
    }, i * 2);
  }
  system.runTimeout(() => {
    if (cinematicaActiva) return;
    const visibles = jugs.filter((p) => valida(p) && !ctx.enCamaras.has(p.id) && !ctx.estaAbriendoCamaras?.(p.id));
    if (visibles.length > 0) limpiarCapasHUD(visibles);
  }, secuencia.length * 2 + 1);
}

// ── GOLDEN FREDDY 3D + MECÁNICA OFICIAL DE FNAF 1 ────────────
function setPosterVariante(ctx, rel, blockId, variante) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return false;
  try {
    const b = dim.getBlock(ctx.absPos(rel));
    if (!b) return false;
    if (b.typeId === blockId) {
      b.setPermutation(b.permutation.withState("fnaf1:variante", variante));
    }
    return true;
  } catch {
    return false;
  }
}

function setCabezasBackstageMirando(ctx, mirando) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return false;
  let completo = true;
  const v = mirando ? 1 : 0;
  for (const rel of POS_CABEZAS_CAM5) {
    try {
      const b = dim.getBlock(ctx.absPos(rel));
      if (!b) { completo = false; continue; }
      if (b.typeId === "fnaf1:cabeza_repuesto") {
        b.setPermutation(b.permutation.withState("fnaf1:mirando", v));
      }
    } catch { completo = false; }
  }
  return completo;
}

export function limpiarGoldenFreddy(ctx) {
  goldenFreddyPendiente = false;
  goldenFreddyActivo = false;
  goldenFreddyTicks = 0;
  setPosterVariante(ctx, POS_POSTER_CAM2B, "fnaf1:poster_celebrate", 0);
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  try {
    const centro = ctx.absPos(MAPA_FNAF1.spawnJugador);
    for (const e of dim.getEntities({ type: "fnaf1:golden_freddy", location: centro, maxDistance: 25 })) {
      if (valida(e)) e.remove();
    }
  } catch {}
}

export function activarPosterGoldenFreddy(ctx) {
  if (goldenFreddyPendiente || goldenFreddyActivo || cinematicaActiva) return;
  goldenFreddyPendiente = true;
  setPosterVariante(ctx, POS_POSTER_CAM2B, "fnaf1:poster_celebrate", 2);
  const jugs = jugadoresEnPizzeria(ctx);
  sonidoCine(jugs, "fnaf1.golden_giggle", 0.95, 1.0);
}

export function spawnearGoldenFreddyOficina(ctx) {
  if (goldenFreddyActivo || cinematicaActiva) return;
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;

  goldenFreddyPendiente = false;
  goldenFreddyActivo = true;
  goldenFreddyTicks = 0;

  // Desplomado justo enfrente del escritorio mirando directo al guardia (sin tocar la silla en Z=46)!
  const gfPos = ctx.absPos({ x: 27.5, y: 1.0, z: 44.85 });
  try {
    for (const e of dim.getEntities({ type: "fnaf1:golden_freddy", location: gfPos, maxDistance: 12 })) {
      if (valida(e)) e.remove();
    }
    const ent = dim.spawnEntity("fnaf1:golden_freddy", gfPos);
    ent.setRotation({ x: 0, y: 0 });
    ent.setProperty("fnaf1:yaw", 0);
    ent.setProperty("fnaf1:espasmo", false);
  } catch {}

  dispararAlucinacion(ctx);
}

// Llamar cuando el jugador SUBE el monitor: ¡si Golden Freddy estaba en la oficina, se desvanece (forma oficial de sobrevivir)!
export function notificarSubirMonitor(ctx) {
  if (goldenFreddyActivo) {
    limpiarGoldenFreddy(ctx);
  }
}

// Llamar cuando el jugador BAJA el monitor:
//   1. Si el póster de Golden Freddy había salido en CAM 2B -> ¡Golden Freddy aparece sentado en la oficina!
//   2. Tirada oficial 1..100 de FNAF 1 para todos los easter eggs raros de cámaras!
export function notificarBajarMonitor(ctx) {
  if (goldenFreddyPendiente && ctx.estado.nocheActiva && !ctx.estado.apagon) {
    spawnearGoldenFreddyOficina(ctx);
    return;
  }

  // Tirada oficial 1..100 de Scott Cawthon cada vez que bajas el monitor!
  const roll = Math.floor(Math.random() * 100) + 1;

  // CAM 2B: Freddy arrancándose la cabeza (<2% -> roll === 1)
  if (!goldenFreddyPendiente && !goldenFreddyActivo) {
    setPosterVariante(ctx, POS_POSTER_CAM2B, "fnaf1:poster_celebrate", roll === 1 ? 1 : 0);
  }

  // CAM 4B: 4 recortes de periódico del Incidente de los Niños Desaparecidos (97, 98, 99, 100 -> 4% total!)
  const var4B = roll >= 97 ? (roll - 96) : 0;
  setPosterVariante(ctx, POS_POSTER_CAM4B, "fnaf1:poster_reglas", var4B);

  // CAM 4A: Niños llorando (99 = 1%) o pared "IT'S ME" (100 = 1%)
  const var4A = roll === 99 ? 5 : (roll === 100 ? 6 : 0);
  setPosterVariante(ctx, POS_POSTER_CAM4A, "fnaf1:poster_reglas", var4A);

  // CAM 5 Backstage: Endoesqueleto y cabezas mirando directo a la cámara (<=5 = 5%!)
  setCabezasBackstageMirando(ctx, roll <= 5);

  // CAM 1C Pirate Cove: cartel "IT'S ME" cuando Foxy ya salió (<=10 = 10%!)
  if (ctx.estado.faseCortina === 3 && MAPA_FNAF1.cartelPirate) {
    const dim = ctx.getDimOficina();
    if (dim && ctx.estado.origen) {
      try {
        const b = dim.getBlock(ctx.absPos(MAPA_FNAF1.cartelPirate));
        if (b && b.typeId === "fnaf1:cartel_pirate") {
          b.setPermutation(b.permutation.withState("fnaf1:itsme", roll <= 10 ? 1 : 0));
        }
      } catch {}
    }
  }

  // CAM 1A Show Stage: Freddy mirando directo al lente cuando queda solo (<=10 = 10%!)
  ctx.setFreddyMirandoCamara?.(roll <= 10);
}

// Ataque `Creepy End` de Golden Freddy (por mirarlo >4s en la oficina O código secreto 1-9-8-7 en Custom Night!)
export function dispararCreepyEndGoldenFreddy(ctx, razon = "oficina") {
  if (cinematicaActiva) return;
  const jugs = jugadoresEnPizzeria(ctx);
  if (jugs.length === 0) return;

  cinematicaActiva = true;
  cinematicaTipo = "golden_creepy_end";
  ctx.estado.nocheActiva = false;
  limpiarTimersCine();

  for (const p of jugs) {
    if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
  }
  bloquearMovimiento(jugs, true);
  ctx.detenerMusicaFnaf?.(true);
  ctx.detenerLlamadaTelefono?.(true);

  // Espasmo breve en la entidad 3D antes del primer plano
  const dim = ctx.getDimOficina();
  if (dim && ctx.estado.origen) {
    try {
      const gfPos = ctx.absPos({ x: 27.5, y: 1.0, z: 45.0 });
      for (const e of dim.getEntities({ type: "fnaf1:golden_freddy", location: gfPos, maxDistance: 10 })) {
        if (valida(e)) e.setProperty("fnaf1:espasmo", true);
      }
    } catch {}
  }

  sonidoCine(jugs, "fnaf1.jumpscare", 1.1, 1.0);
  for (let t = 0; t < 56; t += 2) {
    const glitch = (t % 4 === 0) || Math.random() < 0.5;
    agregarTimer(system.runTimeout(() => {
      if (!cinematicaActiva) return;
      enviarCapasHUD(jugs, [glitch ? "s" : "f"], 8);
    }, t));
  }

  agregarTimer(system.runTimeout(() => {
    if (!cinematicaActiva) return;
    for (const p of jugs) {
      try { p.runCommand("camera @s fade time 0.06 1.4 0.5 color 0 0 0"); } catch {}
    }
    limpiarCapasHUD(jugs);
    limpiarGoldenFreddy(ctx);
  }, 58));

  agregarTimer(system.runTimeout(() => {
    detenerSonidosCinematica(jugs);
    cinematicaActiva = false;
    cinematicaTipo = null;
    restaurarCamarasYControl(jugs);
    if (razon === "1987") {
      for (const p of jugs) {
        p.sendMessage("§e[FNAF 1] §c1-9-8-7... §7IT'S ME.");
      }
    }
    ctx.reiniciarTrasMuerte?.();
  }, 86));
}

// ── BUCLE DE EVENTOS RAROS Y SALTO POR SHIFT (LLAMADO CADA 2 TICKS DESDE `main.js`) ─
let ticksSegundo = 0;

export function tickCinematicasYEventos(ctx) {
  // 1. Permitir salir con Shift en lecturas de periódico / cheques una vez pasado el mínimo
  if (cinematicaActiva && cinematicaOnSkip && system.currentTick >= cinematicaSaltableDesdeTick) {
    for (const p of jugadoresEnPizzeria(ctx)) {
      if (p.isSneaking) {
        const fn = cinematicaOnSkip;
        cinematicaOnSkip = null;
        fn();
        return;
      }
    }
  }

  // 2. Si Golden Freddy está sentado en la oficina: ~4.0s (80 ticks) para levantar el monitor o te mata!
  if (goldenFreddyActivo && !cinematicaActiva) {
    goldenFreddyTicks += 2;
    if (goldenFreddyTicks === 36) {
      dispararAlucinacion(ctx);
    }
    if (goldenFreddyTicks >= 80) {
      dispararCreepyEndGoldenFreddy(ctx, "oficina");
      return;
    }
  }

  // 3. Chequeo cada 1.0 segundo (20 ticks) durante el turno nocturno:
  ticksSegundo += 2;
  if (ticksSegundo < 20) return;
  ticksSegundo = 0;

  if (!ctx.estado.nocheActiva || ctx.estado.apagon || cinematicaActiva) return;

  // A. Alucinación en partida: 1 / 1,000 exacto por segundo!
  if (Math.random() < 1 / 1000) {
    dispararAlucinacion(ctx);
  }

  // B. Golden Freddy en CAM 2B (camIdx === 4): 1 / 32,768 exacto por segundo (Clickteam 16-bit RNG!)
  if (!goldenFreddyPendiente && !goldenFreddyActivo) {
    let viendoCam2B = false;
    for (const ses of ctx.enCamaras.values()) {
      if (ses.camIdx === 4) {
        viendoCam2B = true;
        break;
      }
    }
    if (viendoCam2B && Math.random() < 1 / 32768) {
      activarPosterGoldenFreddy(ctx);
    }
  }
}

export function forzarCartelCamara(ctx, cam, varIdx) {
  const c = String(cam ?? "").trim().toLowerCase();
  const v = parseInt(String(varIdx ?? ""), 10);
  if (c === "2b" && Number.isFinite(v) && v >= 0 && v <= 2) {
    setPosterVariante(ctx, POS_POSTER_CAM2B, "fnaf1:poster_celebrate", v);
    const nombres = ["Freddy 'LET'S PARTY!' (normal)", "Freddy arrancándose la cabeza", "Golden Freddy (primer plano)"];
    return { cam: "CAM 2B", v, nombre: nombres[v] };
  }
  if (c === "4b" && Number.isFinite(v) && v >= 0 && v <= 4) {
    setPosterVariante(ctx, POS_POSTER_CAM4B, "fnaf1:poster_reglas", v);
    const nombres = [
      "RULES FOR SAFETY (normal)",
      "Periódico 1 · Kids Vanish",
      "Periódico 2 · Five Children Missing",
      "Periódico 3 · Shutdown Threat",
      "Periódico 4 · Local Pizzeria to Close",
    ];
    return { cam: "CAM 4B", v, nombre: nombres[v] };
  }
  return null;
}

export function limpiarEasterEggsMundo(ctx) {
  limpiarGoldenFreddy(ctx);
  restaurarLuzBackstage(ctx);
  let ok = true;
  if (!setPosterVariante(ctx, POS_POSTER_CAM2B, "fnaf1:poster_celebrate", 0)) ok = false;
  if (!setPosterVariante(ctx, POS_POSTER_CAM4A, "fnaf1:poster_reglas", 0)) ok = false;
  if (!setPosterVariante(ctx, POS_POSTER_CAM4B, "fnaf1:poster_reglas", 0)) ok = false;
  if (!setCabezasBackstageMirando(ctx, false)) ok = false;
  const dim = ctx.getDimOficina();
  if (dim && ctx.estado.origen) {
    try {
      const b = dim.getBlock(ctx.absPos(POS_LUZ_BACKSTAGE));
      if (!b) ok = false;
      else if (b.typeId.startsWith("minecraft:light_block")) b.setType("minecraft:air");
    } catch { ok = false; }
  } else {
    ok = false;
  }
  return ok;
}
