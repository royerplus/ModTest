// ─────────────────────────────────────────────────────────────
//  FNAF 1 — ARCHIVADOR SECRETO, LIBRO DE OBSIDIANA Y CUARTO NEGRO CUSTOM NIGHT
//
//  Flujo completo:
//   1. Al completar todas las noches (o con `/scriptevent fnaf1:cajon`), SOLO el cajón inferior
//      del archivador (`fnaf1:archivador_ent` en rel 23,1,50) brilla en dorado con chispitas.
//   2. Clic izquierdo en el archivador -> el cajón inferior se abre RÁPIDO con animación y sonido
//      (`fnaf1.cajon_abrir`), revelando el Libro de Obsidiana en 3D dentro de la bandeja.
//   3. Clic izquierdo en el libro 3D -> recoge el ítem `fnaf1:libro_custom` (Libro de Obsidiana).
//   4. Clic derecho con `fnaf1:libro_custom` en mano -> sonido de teletransporte oscuro + fundido negro
//      hacia el Cuarto Negro (`X=21..33, Y=22..30, Z=40..51`) con límites de movimiento, música lenta
//      (`fnaf1.custom_room_music`) que entra suavemente después del teletransporte, Panel Fijo
//      interactivo "Customize Night" a puro clic izquierdo (`<`, `>`, `READY >>`) y detrás el
//      Marco Indestructible con el Libro 3D (`fnaf1:marco_libro_retorno`) que por clic izquierdo te
//      regresa a tu lugar original de la pizzería SIN quitarte tu libro.
// ─────────────────────────────────────────────────────────────

import { world, system, ItemStack, BlockPermutation, BlockVolume } from "@minecraft/server";
import { MAPA_FNAF1 } from "./mapa_coords.js";

const PROP_CUSTOM_CAJON = "fnaf1:custom_cajon_json";

// Posición relativa exacta del archivador con cafetera en la Oficina del Guardia
const REL_ARCHIVADOR = { x: 23, y: 1, z: 50 };

// Geometría del Cuarto Negro Custom Night (encima de la oficina -> chunk siempre cargado!)
const SALA = {
  x0: 21, x1: 33,
  y0: 22, y1: 30,
  z0: 40, z1: 51,
  spawn:       { x: 27.5, y: 23.0, z: 45.2, yaw: 180, pitch: 2 },
  panelPos:    { x: 27.5, y: 23.15, z: 42.30 },
  retornoPos:  { x: 27.5, y: 23.55, z: 48.35 },
  limX0: 24, limX1: 30,
  limZ0: 44, limZ1: 47,
};

// Columnas del panel (5.4 x 3.0375 bloques) sincronizadas exactamente con `panel_custom_fondo.png`
const COLS = [
  { id: "freddy", nombre: "Freddy", x: 25.58 },
  { id: "bonnie", nombre: "Bonnie", x: 26.86 },
  { id: "chica",  nombre: "Chica",  x: 28.14 },
  { id: "foxy",   nombre: "Foxy",   x: 29.42 },
];
const ROW_NUM_Y = 23.78;
const ROW_BTN_Y = 23.82;
const READY_POS = { x: 29.24, y: 23.25, z: 42.42 };

const cajonState = {
  forzado: false,
  abierto: false,
  tieneLibro: true,
};

const customAI = {
  freddy: 0,
  bonnie: 0,
  chica: 0,
  foxy: 0,
};

// playerId -> { pos, rot, dimId, musicaTimer, loopTicks, enTransicion }
const enCuartoCustom = new Map();
const ultimoClickCustom = new Map();
let cuartoConstruidoOrigenKey = "";

function valida(ent) {
  if (!ent) return false;
  const v = ent.isValid;
  return typeof v === "function" ? v.call(ent) : Boolean(v);
}

export function cargarEstadoCajonCustom() {
  try {
    const raw = world.getDynamicProperty(PROP_CUSTOM_CAJON);
    if (typeof raw === "string" && raw.startsWith("{")) {
      const obj = JSON.parse(raw);
      cajonState.forzado = Boolean(obj.forzado);
      cajonState.abierto = Boolean(obj.abierto);
      cajonState.tieneLibro = obj.tieneLibro !== false;
    }
  } catch {}
}

function guardarEstadoCajonCustom() {
  try {
    world.setDynamicProperty(PROP_CUSTOM_CAJON, JSON.stringify(cajonState));
  } catch {}
}

export function estaEnCuartoCustom(playerId) {
  return enCuartoCustom.has(playerId);
}

export function customCajonDesbloqueado(ctx) {
  return cajonState.forzado || ctx.estado.siguienteNoche >= 7 || ctx.estado.ultimaCompletada >= 6;
}

// ── 1. ARCHIVADOR 3D ANIMADO EN LA OFICINA ───────────────────
function limpiarHitboxLibroCajon(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  const pos = ctx.absPos({ x: REL_ARCHIVADOR.x + 0.5, y: REL_ARCHIVADOR.y, z: REL_ARCHIVADOR.z - 0.64 });
  try {
    for (const e of dim.getEntities({ type: "fnaf1:libro_cajon_hit", location: pos, maxDistance: 2.0 })) {
      if (valida(e)) e.remove();
    }
  } catch {}
}

function asegurarHitboxLibroCajon(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  const pos = ctx.absPos({ x: REL_ARCHIVADOR.x + 0.5, y: REL_ARCHIVADOR.y + 0.04, z: REL_ARCHIVADOR.z - 0.64 });
  if (!cajonState.abierto || !cajonState.tieneLibro) {
    limpiarHitboxLibroCajon(ctx);
    return;
  }
  try {
    const ents = dim.getEntities({ type: "fnaf1:libro_cajon_hit", location: pos, maxDistance: 1.2 });
    if (ents.length > 0 && valida(ents[0])) {
      for (let i = 1; i < ents.length; i++) {
        if (valida(ents[i])) ents[i].remove();
      }
      return;
    }
    dim.spawnEntity("fnaf1:libro_cajon_hit", pos);
  } catch {}
}

export function asegurarArchivadorEntidad(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return null;
  const blkPos = ctx.absPos(REL_ARCHIVADOR);
  const entPos = { x: blkPos.x + 0.5, y: blkPos.y, z: blkPos.z + 0.5 };
  try {
    const b = dim.getBlock(blkPos);
    if (!b) return null;
    if (b.typeId === "fnaf1:archivador_oficina") {
      b.setType("minecraft:air");
    }
  } catch {
    return null;
  }
  try {
    const ents = dim.getEntities({ type: "fnaf1:archivador_ent", location: entPos, maxDistance: 1.5 });
    let ent = ents[0] ?? null;
    for (let i = 1; i < ents.length; i++) {
      if (valida(ents[i])) ents[i].remove();
    }
    if (!ent || !valida(ent)) {
      ent = dim.spawnEntity("fnaf1:archivador_ent", entPos);
      ent.setRotation({ x: 0, y: 180 });
      ent.setProperty("fnaf1:yaw", 180);
    }
    return ent;
  } catch {
    return null;
  }
}

let _ultimoEstadoArchivador = "";
export function actualizarArchivadorCustom(ctx, forzar = false) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return false;
  const desbloq = customCajonDesbloqueado(ctx);
  const brillando = desbloq && cajonState.tieneLibro && !ctx.estado.nocheActiva && !ctx.estado.apagon && !ctx.hayCinematicaActiva();
  const firma = `${brillando ? 1 : 0}_${cajonState.abierto ? 1 : 0}_${cajonState.tieneLibro ? 1 : 0}`;

  const ent = asegurarArchivadorEntidad(ctx);
  if (!ent || !valida(ent)) return false;

  let desfasado = forzar || firma !== _ultimoEstadoArchivador;
  if (!desfasado) {
    try {
      if (
        Boolean(ent.getProperty("fnaf1:brillando")) !== brillando ||
        Boolean(ent.getProperty("fnaf1:abierto")) !== cajonState.abierto ||
        Boolean(ent.getProperty("fnaf1:tiene_libro")) !== cajonState.tieneLibro
      ) {
        desfasado = true;
      }
    } catch {
      desfasado = true;
    }
  }
  if (!desfasado) return true;

  try {
    ent.setProperty("fnaf1:yaw", 180);
    ent.setProperty("fnaf1:brillando", brillando);
    ent.setProperty("fnaf1:abierto", cajonState.abierto);
    ent.setProperty("fnaf1:tiene_libro", cajonState.tieneLibro);
    _ultimoEstadoArchivador = firma;
  } catch {
    return false;
  }
  asegurarHitboxLibroCajon(ctx);
  return true;
}

// Comando de prueba / desbloqueo inmediato del cajón dorado con el libro 3D adentro
export function activarCajonDoradoCustom(ctx, jugador = null) {
  cajonState.forzado = true;
  cajonState.abierto = false;
  cajonState.tieneLibro = true;
  guardarEstadoCajonCustom();
  actualizarArchivadorCustom(ctx, true);
  if (jugador) {
    jugador.sendMessage("§6[Archivador] §e¡El cajón inferior se iluminó en dorado! §7Dale §fclic izquierdo §7para abrirlo y recoger el Libro de Obsidiana.");
  }
}

function entregarLibroObsidiana(jugador, dim, loc) {
  try {
    const inv = jugador.getComponent("minecraft:inventory")?.container;
    const item = new ItemStack("fnaf1:libro_custom", 1);
    let entregado = false;
    if (inv) {
      const slot = jugador.selectedSlotIndex;
      if (!inv.getItem(slot)) {
        inv.setItem(slot, item);
        entregado = true;
      } else {
        for (let i = 0; i < inv.size; i++) {
          if (!inv.getItem(i)) {
            inv.setItem(i, item);
            entregado = true;
            break;
          }
        }
      }
    }
    if (!entregado) {
      try { dim.spawnItem(item, jugador.location); } catch {}
    }
    ctxSound(dim, "random.pop", loc, { volume: 0.95, pitch: 1.15 });
    ctxSound(dim, "chime.amethyst_block", loc, { volume: 0.85, pitch: 0.72 });
    try { dim.spawnParticle("fnaf1:brillo_obsidiana", { x: loc.x, y: loc.y + 0.35, z: loc.z }); } catch {}
    jugador.onScreenDisplay.setActionBar("§5[Libro de Obsidiana] §fRecogido §8— §7Clic derecho en mano para entrar al Cuarto Custom Night");
  } catch {}
}

function ctxSound(dim, id, pos, opts = {}) {
  try { dim.playSound(id, pos, opts); } catch {}
}

function recogerLibroDelCajon(ctx, jugador) {
  if (!cajonState.tieneLibro || !cajonState.abierto) return;
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  cajonState.tieneLibro = false;
  guardarEstadoCajonCustom();
  limpiarHitboxLibroCajon(ctx);
  actualizarArchivadorCustom(ctx, true);
  const loc = ctx.absPos({ x: REL_ARCHIVADOR.x + 0.5, y: REL_ARCHIVADOR.y + 0.25, z: REL_ARCHIVADOR.z - 0.6 });
  entregarLibroObsidiana(jugador, dim, loc);
}

// ── 2. CONSTRUCCIÓN AUTOMÁTICA DEL CUARTO NEGRO + PANEL 3D ──
function limpiarEntidadesCuartoCustom(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  const centro = ctx.absPos({ x: 27.5, y: 25.0, z: 45.5 });
  for (const tipo of [
    "fnaf1:panel_custom_fondo",
    "fnaf1:panel_custom_num",
    "fnaf1:panel_custom_btn",
    "fnaf1:panel_custom_ready",
    "fnaf1:marco_libro_retorno",
  ]) {
    try {
      for (const e of dim.getEntities({ type: tipo, location: centro, maxDistance: 14 })) {
        if (valida(e)) e.remove();
      }
    } catch {}
  }
}

function asegurarCuartoCustom(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return false;
  const oKey = `${ctx.estado.origen.x},${ctx.estado.origen.y},${ctx.estado.origen.z},${ctx.estado.origen.dimId}`;

  // 1. Construir caja completamente negra indestructible (`fnaf1:vacio_negro`) + tope invisible de movimiento
  if (cuartoConstruidoOrigenKey !== oKey) {
    try {
      const vacio = BlockPermutation.resolve("fnaf1:vacio_negro");
      const aire = BlockPermutation.resolve("minecraft:air");
      const tope = BlockPermutation.resolve("fnaf1:tope_puerta");

      // Caja sólida negra 13x9x12 -> luego vaciar el interior 11x7x10!
      dim.fillBlocks(new BlockVolume(ctx.absPos({ x: SALA.x0, y: SALA.y0, z: SALA.z0 }), ctx.absPos({ x: SALA.x1, y: SALA.y1, z: SALA.z1 })), vacio);
      dim.fillBlocks(new BlockVolume(ctx.absPos({ x: SALA.x0 + 1, y: SALA.y0 + 1, z: SALA.z0 + 1 }), ctx.absPos({ x: SALA.x1 - 1, y: SALA.y1 - 1, z: SALA.z1 - 1 })), aire);

      // Límites invisibles de movimiento alrededor de la zona jugable (X=24..30, Z=44..47)
      // Muros laterales en X=23 y X=31; frente en Z=43; fondo en Z=48 (Y=23..25)
      dim.fillBlocks(new BlockVolume(ctx.absPos({ x: SALA.limX0 - 1, y: 23, z: SALA.limZ0 - 1 }), ctx.absPos({ x: SALA.limX0 - 1, y: 25, z: SALA.limZ1 + 1 })), tope);
      dim.fillBlocks(new BlockVolume(ctx.absPos({ x: SALA.limX1 + 1, y: 23, z: SALA.limZ0 - 1 }), ctx.absPos({ x: SALA.limX1 + 1, y: 25, z: SALA.limZ1 + 1 })), tope);
      dim.fillBlocks(new BlockVolume(ctx.absPos({ x: SALA.limX0,     y: 23, z: SALA.limZ0 - 1 }), ctx.absPos({ x: SALA.limX1,     y: 25, z: SALA.limZ0 - 1 })), tope);
      dim.fillBlocks(new BlockVolume(ctx.absPos({ x: SALA.limX0,     y: 23, z: SALA.limZ1 + 1 }), ctx.absPos({ x: SALA.limX1,     y: 25, z: SALA.limZ1 + 1 })), tope);
      cuartoConstruidoOrigenKey = oKey;
    } catch {
      return false;
    }
  }

  // 2. Asegurar las entidades del panel fijo + botones + números + marco trasero indestructible
  const centro = ctx.absPos({ x: 27.5, y: 25.0, z: 45.5 });
  let fondos = [];
  try { fondos = dim.getEntities({ type: "fnaf1:panel_custom_fondo", location: centro, maxDistance: 12 }); } catch {}
  if (fondos.length === 1 && valida(fondos[0])) {
    sincronizarNumerosPanel(ctx);
    return true;
  }

  limpiarEntidadesCuartoCustom(ctx);
  try {
    // Panel principal fijo "Customize Night" mirando hacia el Sur (+Z, hacia el jugador!)
    const fondo = dim.spawnEntity("fnaf1:panel_custom_fondo", ctx.absPos(SALA.panelPos));
    fondo.setRotation({ x: 0, y: 0 });
    fondo.setProperty("fnaf1:yaw", 0);

    // 4 columnas: número 0..20 + botón '<' + botón '>' (clic izquierdo puro!)
    for (const col of COLS) {
      const num = dim.spawnEntity("fnaf1:panel_custom_num", ctx.absPos({ x: col.x, y: ROW_NUM_Y, z: 42.38 }));
      num.setRotation({ x: 0, y: 0 });
      num.setProperty("fnaf1:yaw", 0);
      num.setProperty("fnaf1:valor", customAI[col.id]);
      num.addTag(`fnaf1_cnum:${col.id}`);

      const bIzq = dim.spawnEntity("fnaf1:panel_custom_btn", ctx.absPos({ x: col.x - 0.39, y: ROW_BTN_Y, z: 42.42 }));
      bIzq.setRotation({ x: 0, y: 0 });
      bIzq.setProperty("fnaf1:yaw", 0);
      bIzq.setProperty("fnaf1:tipo", 0);
      bIzq.addTag(`fnaf1_cbtn:${col.id}:-1`);

      const bDer = dim.spawnEntity("fnaf1:panel_custom_btn", ctx.absPos({ x: col.x + 0.39, y: ROW_BTN_Y, z: 42.42 }));
      bDer.setRotation({ x: 0, y: 0 });
      bDer.setProperty("fnaf1:yaw", 0);
      bDer.setProperty("fnaf1:tipo", 1);
      bDer.addTag(`fnaf1_cbtn:${col.id}:1`);
    }

    // Botón READY >> abajo derecha
    const ready = dim.spawnEntity("fnaf1:panel_custom_ready", ctx.absPos(READY_POS));
    ready.setRotation({ x: 0, y: 0 });
    ready.setProperty("fnaf1:yaw", 0);
    ready.addTag("fnaf1_cready");

    // Marco indestructible con el Libro 3D detrás del jugador (mirando hacia el Norte, -Z!)
    const marco = dim.spawnEntity("fnaf1:marco_libro_retorno", ctx.absPos(SALA.retornoPos));
    marco.setRotation({ x: 0, y: 180 });
    marco.setProperty("fnaf1:yaw", 180);
    marco.addTag("fnaf1_cretorno");
    return true;
  } catch {
    return false;
  }
}

function sincronizarNumerosPanel(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  const centro = ctx.absPos(SALA.panelPos);
  try {
    for (const e of dim.getEntities({ type: "fnaf1:panel_custom_num", location: centro, maxDistance: 6 })) {
      if (!valida(e)) continue;
      for (const col of COLS) {
        if (e.hasTag(`fnaf1_cnum:${col.id}`)) {
          e.setProperty("fnaf1:valor", customAI[col.id]);
          break;
        }
      }
    }
  } catch {}
}

function destellarBoton(ent) {
  if (!ent || !valida(ent)) return;
  try { ent.setProperty("fnaf1:flash", true); } catch {}
  system.runTimeout(() => {
    if (valida(ent)) {
      try { ent.setProperty("fnaf1:flash", false); } catch {}
    }
  }, 4);
}

// ── 3. TELETRANSPORTE AL CUARTO NEGRO Y RETORNO ──────────────
function detenerMusicaCuartoCustom(jugador) {
  const ses = enCuartoCustom.get(jugador.id);
  if (ses?.musicaTimer != null) {
    try { system.clearRun(ses.musicaTimer); } catch {}
    ses.musicaTimer = null;
  }
  try { jugador.stopMusic(); } catch {}
  try { jugador.runCommand("stopsound @s fnaf1.custom_room_music"); } catch {}
}

export function entrarACuartoCustom(ctx, jugador) {
  if (!valida(jugador)) return;
  if (!ctx.estado.origen) {
    jugador.sendMessage("§c[FNAF 1] §7Primero construye la pizzería con §f/scriptevent fnaf1:construir§7.");
    return;
  }
  if (ctx.estado.nocheActiva || ctx.estado.apagon || ctx.hayCinematicaActiva()) {
    ctx.sonidoJugador(jugador, "fnaf1.boton_error", { volume: 0.95, pitch: 1.0 });
    jugador.onScreenDisplay.setActionBar("§c[Libro de Obsidiana] §7No puedes usarlo durante el turno nocturno.");
    return;
  }
  if (ctx.enCamaras.has(jugador.id)) {
    ctx.salirDeCamaras(jugador, true);
  }
  if (enCuartoCustom.has(jugador.id)) {
    // Si ya está adentro y vuelve a dar clic derecho al libro -> regresa a la pizzería!
    salirDeCuartoCustom(ctx, jugador, false);
    return;
  }

  const dim = ctx.getDimOficina();
  if (!dim || !asegurarCuartoCustom(ctx)) return;

  const ses = {
    pos: { x: jugador.location.x, y: jugador.location.y, z: jugador.location.z },
    rot: { ...jugador.getRotation() },
    dimId: jugador.dimension.id,
    musicaTimer: null,
    loopTicks: 0,
    enTransicion: true,
  };
  enCuartoCustom.set(jugador.id, ses);

  // En multiplayer, SOLO detener la música diurna del jugador que entra (sin silenciar a los demás en la pizzería!)
  if (ctx.detenerMusicaDiaJugador) ctx.detenerMusicaDiaJugador(jugador);
  else ctx.detenerMusicaFnaf(true);
  ctx.sonidoJugador(jugador, "fnaf1.teletransporte_custom", { volume: 0.98, pitch: 1.0 });
  try {
    jugador.dimension.spawnParticle("fnaf1:brillo_obsidiana", {
      x: jugador.location.x,
      y: jugador.location.y + 1.0,
      z: jugador.location.z,
    });
  } catch {}
  try { jugador.runCommand("camera @s fade time 0.16 0.36 0.45 color 0 0 0"); } catch {}

  const idxCustom = Math.max(0, enCuartoCustom.size - 1);
  const offXCustom = [0, -0.9, 0.9, -1.7, 1.7][idxCustom % 5] ?? 0;

  // Teletransporte justo en el pico negro del fundido (tick 6 = 0.30s)
  system.runTimeout(() => {
    if (!valida(jugador) || enCuartoCustom.get(jugador.id) !== ses) return;
    const dst = ctx.absPos({ x: SALA.spawn.x + offXCustom, y: SALA.spawn.y, z: SALA.spawn.z });
    try {
      jugador.teleport(dst, {
        dimension: dim,
        rotation: { x: SALA.spawn.pitch, y: SALA.spawn.yaw },
      });
    } catch {}
    ses.enTransicion = false;
    ctx.actualizarNieblaJugador(jugador, true);
    sincronizarNumerosPanel(ctx);
    try {
      const mPos = ctx.absPos(SALA.retornoPos);
      dim.spawnParticle("fnaf1:brillo_obsidiana", { x: mPos.x, y: mPos.y + 0.6, z: mPos.z });
    } catch {}
    jugador.onScreenDisplay.setActionBar("§fCustomize Night  §8|  §7Clic izq en §e< > §7y §eREADY  §8|  §5Atrás: Marco para volver");
  }, 6);

  // La música oscura del cuarto negro ENTRA LENTAMENTE en bucle nativo (`playMusic` + `loop: true`, cero saltos al pausar!)
  ses.musicaTimer = system.runTimeout(() => {
    ses.musicaTimer = null;
    if (!valida(jugador) || enCuartoCustom.get(jugador.id) !== ses) return;
    try {
      jugador.playMusic("fnaf1.custom_room_music", { volume: 0.82, fade: 0.5, loop: true });
    } catch {}
  }, 25);
}

function esPosicionEnCuartoCustom(ctx, jugador) {
  const dim = ctx?.getDimOficina?.();
  if (!dim || !ctx?.estado?.origen || !valida(jugador) || jugador.dimension.id !== dim.id) return false;
  const rx = jugador.location.x - ctx.estado.origen.x;
  const ry = jugador.location.y - ctx.estado.origen.y;
  const rz = jugador.location.z - ctx.estado.origen.z;
  return (
    rx >= SALA.x0 - 0.5 && rx <= SALA.x1 + 0.5 &&
    ry >= SALA.y0 - 0.5 && ry <= SALA.y1 + 0.5 &&
    rz >= SALA.z0 - 0.5 && rz <= SALA.z1 + 0.5
  );
}

// Si el jugador cerró el juego dentro del Cuarto Negro Custom Night y vuelve a entrar,
// regresarlo limpiamente a la oficina para que jamás quede encerrado sin sesión activa.
export function rescatarSiEnCuartoCustom(ctx, jugador) {
  if (!valida(jugador) || enCuartoCustom.has(jugador.id)) return false;
  if (!esPosicionEnCuartoCustom(ctx, jugador)) return false;
  const dimOfi = ctx?.getDimOficina?.();
  const sp = ctx?.posicionSpawnOficina?.(0) ?? ctx?.absPos?.(MAPA_FNAF1.spawnJugador);
  if (!dimOfi || !sp) return false;
  try { jugador.stopMusic(); } catch {}
  try { jugador.runCommand("stopsound @s fnaf1.custom_room_music"); } catch {}
  try {
    jugador.teleport(sp, {
      dimension: dimOfi,
      rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw },
    });
  } catch {}
  ctx?.actualizarNieblaJugador?.(jugador, true);
  return true;
}

export function salirDeCuartoCustom(ctx, jugador, irAOficina = false, alLlegar = null) {
  if (!valida(jugador)) return;
  const ses = enCuartoCustom.get(jugador.id);
  if (!ses) {
    if (rescatarSiEnCuartoCustom(ctx, jugador)) {
      if (alLlegar) alLlegar();
      else {
        if (ctx.actualizarMusicaDia) ctx.actualizarMusicaDia(false);
        else ctx.iniciarMusicaDia?.();
        jugador.onScreenDisplay.setActionBar("§5[Libro de Obsidiana] §fRegresaste a la pizzería.");
      }
    }
    return;
  }
  if (ses.enTransicion) return;
  ses.enTransicion = true;

  detenerMusicaCuartoCustom(jugador);
  ctx.sonidoJugador(jugador, "fnaf1.teletransporte_custom", { volume: 0.95, pitch: 1.08 });
  try { jugador.runCommand("camera @s fade time 0.14 0.32 0.40 color 0 0 0"); } catch {}

  system.runTimeout(() => {
    enCuartoCustom.delete(jugador.id);
    if (!valida(jugador)) return;
    const dimOfi = ctx.getDimOficina();
    try {
      if (irAOficina && dimOfi && ctx.estado.origen) {
        const sp = ctx.absPos(MAPA_FNAF1.spawnJugador);
        jugador.teleport(sp, {
          dimension: dimOfi,
          rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw },
        });
      } else {
        const backDim = world.getDimension(ses.dimId ?? "overworld");
        jugador.teleport(ses.pos, {
          dimension: backDim,
          rotation: { x: ses.rot.x ?? 0, y: ses.rot.y ?? 180 },
        });
      }
    } catch {}

    ctx.actualizarNieblaJugador(jugador, true);
    if (alLlegar) {
      alLlegar();
    } else {
      if (ctx.actualizarMusicaDia) ctx.actualizarMusicaDia(false);
      else ctx.iniciarMusicaDia?.();
      jugador.onScreenDisplay.setActionBar("§5[Libro de Obsidiana] §fRegresaste a la pizzería.");
    }
  }, 6);
}

// Saca limpiamente a todos los jugadores que estén en el Cuarto Negro Custom Night (p. ej. al iniciar noche o READY en multiplayer)
export function sacarTodosDeCuartoCustom(ctx, irAOficina = true, excluirId = null) {
  if (enCuartoCustom.size === 0) return;
  const dimOfi = ctx?.getDimOficina?.();
  let idxTp = 1;
  for (const [pid, ses] of [...enCuartoCustom.entries()]) {
    if (pid === excluirId) continue;
    if (ses?.musicaTimer != null) {
      try { system.clearRun(ses.musicaTimer); } catch {}
    }
    enCuartoCustom.delete(pid);
    const pl = world.getPlayers().find((x) => x.id === pid);
    if (!pl || !valida(pl)) continue;
    try { pl.stopMusic(); } catch {}
    try { pl.runCommand("stopsound @s fnaf1.custom_room_music"); } catch {}
    if (irAOficina && dimOfi && ctx?.estado?.origen) {
      const dst = ctx.posicionSpawnOficina?.(idxTp++) ?? ctx.absPos(MAPA_FNAF1.spawnJugador);
      try {
        pl.teleport(dst, {
          dimension: dimOfi,
          rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw },
        });
      } catch {}
    }
    ctx?.actualizarNieblaJugador?.(pl, true);
  }
}

export function limpiarJugadorCuartoCustom(playerId) {
  const ses = enCuartoCustom.get(playerId);
  if (ses?.musicaTimer != null) {
    try { system.clearRun(ses.musicaTimer); } catch {}
  }
  enCuartoCustom.delete(playerId);
  ultimoClickCustom.delete(playerId);
}

// ── 4. MANEJADOR DE CLIC IZQUIERDO (`entityHitEntity`) ───────
export function manejarGolpeEntidadCustom(ctx, jugador, target) {
  if (!jugador || !target) return false;
  const tid = target.typeId;
  if (
    tid !== "fnaf1:archivador_ent" &&
    tid !== "fnaf1:libro_cajon_hit" &&
    tid !== "fnaf1:panel_custom_btn" &&
    tid !== "fnaf1:panel_custom_ready" &&
    tid !== "fnaf1:marco_libro_retorno"
  ) {
    return false;
  }

  const t = system.currentTick;
  if (t - (ultimoClickCustom.get(jugador.id) ?? -99) < 4) return true;
  ultimoClickCustom.set(jugador.id, t);

  // A) Clic izquierdo sobre el libro 3D dentro del cajón -> recoger Libro de Obsidiana!
  if (tid === "fnaf1:libro_cajon_hit") {
    recogerLibroDelCajon(ctx, jugador);
    return true;
  }

  // B) Clic izquierdo sobre el archivador -> abrir cajón inferior RÁPIDO con animación y sonido!
  if (tid === "fnaf1:archivador_ent") {
    const dim = ctx.getDimOficina();
    const pos = target.location;
    if (!customCajonDesbloqueado(ctx)) {
      if (dim) ctxSound(dim, "random.click", pos, { volume: 0.7, pitch: 0.55 });
      jugador.onScreenDisplay.setActionBar("§8[Archivador] §7El cajón inferior está cerrado... §8(Completa todas las noches)");
      return true;
    }
    if (!cajonState.abierto) {
      cajonState.abierto = true;
      guardarEstadoCajonCustom();
      actualizarArchivadorCustom(ctx, true);
      if (dim) ctxSound(dim, "fnaf1.cajon_abrir", pos, { volume: 1.0, pitch: 1.02 });
      if (cajonState.tieneLibro) {
        jugador.onScreenDisplay.setActionBar("§5[Cajón Secreto] §f¡Un Libro de Obsidiana! §7(Clic izquierdo en el libro para recogerlo)");
      }
      return true;
    }
    // Si ya está abierto y todavía tiene el libro -> también permite recogerlo si el golpe pegó en el borde del cajón
    if (cajonState.tieneLibro) {
      recogerLibroDelCajon(ctx, jugador);
      return true;
    }
    // Si ya recogió el libro -> cierra/abre el cajón libremente
    cajonState.abierto = false;
    guardarEstadoCajonCustom();
    actualizarArchivadorCustom(ctx, true);
    if (dim) ctxSound(dim, "fnaf1.cajon_abrir", pos, { volume: 0.85, pitch: 0.82 });
    return true;
  }

  // C) Clic izquierdo en botón '<' o '>' del panel interactivo
  if (tid === "fnaf1:panel_custom_btn") {
    const tags = target.getTags?.() ?? [];
    const tag = tags.find((s) => s.startsWith("fnaf1_cbtn:"));
    if (!tag) return true;
    const [, charId, deltaStr] = tag.split(":");
    const baseDelta = parseInt(deltaStr, 10) || 0;
    const paso = jugador.isSneaking ? baseDelta * 5 : baseDelta;
    const cur = customAI[charId] ?? 0;
    const nxt = Math.max(0, Math.min(20, cur + paso));
    destellarBoton(target);
    if (nxt === cur) {
      ctx.sonidoJugador(jugador, "fnaf1.boton_error", { volume: 0.75, pitch: 1.0 });
    } else {
      customAI[charId] = nxt;
      ctx.sonidoJugador(jugador, "fnaf1.panel_blip", { volume: 0.9, pitch: baseDelta > 0 ? 1.08 : 0.90 });
      sincronizarNumerosPanel(ctx);
    }
    const txtAI = `§fFreddy: §e${customAI.freddy}  §8|  §fBonnie: §e${customAI.bonnie}  §8|  §fChica: §e${customAI.chica}  §8|  §fFoxy: §e${customAI.foxy}`;
    for (const pl of world.getPlayers()) {
      if (valida(pl) && (pl.id === jugador.id || enCuartoCustom.has(pl.id))) {
        pl.onScreenDisplay.setActionBar(txtAI);
      }
    }
    return true;
  }

  // D) Clic izquierdo en botón READY >> -> iniciar Noche 7 (o secreto 1-9-8-7!) para TODOS
  if (tid === "fnaf1:panel_custom_ready") {
    if (ctx.estado.nocheActiva || ctx.estado.apagon || ctx.hayCinematicaActiva()) return true;
    destellarBoton(target);
    ctx.sonidoJugador(jugador, "fnaf1.panel_blip", { volume: 0.95, pitch: 1.35 });
    const aiCopia = { ...customAI };
    const es1987 = aiCopia.freddy === 1 && aiCopia.bonnie === 9 && aiCopia.chica === 8 && aiCopia.foxy === 7;
    sacarTodosDeCuartoCustom(ctx, true, jugador.id);
    salirDeCuartoCustom(ctx, jugador, true, () => {
      if (es1987) {
        ctx.disparar1987?.();
      } else {
        ctx.iniciarNocheCustom?.(jugador, aiCopia);
      }
    });
    return true;
  }

  // E) Clic izquierdo en el Marco Indestructible trasero con el Libro 3D -> volver a la pizzería SIN quitar libro!
  if (tid === "fnaf1:marco_libro_retorno") {
    salirDeCuartoCustom(ctx, jugador, false);
    return true;
  }

  return false;
}

// ── 5. BUCLE DE EFECTOS (CADA 2 TICKS DESDE `main.js`) ───────
export function tickCuartoCustom(ctx, tickGlobal) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;

  // Chispitas doradas EXCLUSIVAMENTE frente al cajón inferior cuando está iluminado!
  if (
    tickGlobal % 6 === 0 &&
    customCajonDesbloqueado(ctx) &&
    cajonState.tieneLibro &&
    !ctx.estado.nocheActiva &&
    !ctx.estado.apagon &&
    !ctx.hayCinematicaActiva()
  ) {
    const zOff = cajonState.abierto ? -0.62 : -0.10;
    const p = ctx.absPos({ x: REL_ARCHIVADOR.x + 0.5, y: REL_ARCHIVADOR.y + 0.32, z: REL_ARCHIVADOR.z + zOff });
    try { dim.spawnParticle("fnaf1:brillo_oro", p); } catch {}
  }

  // Partículas sutiles en el marco trasero + loop suave de música + límites suaves de movimiento en el Cuarto Negro
  if (enCuartoCustom.size === 0) return;

  if (tickGlobal % 16 === 0) {
    const mp = ctx.absPos(SALA.retornoPos);
    try { dim.spawnParticle("fnaf1:brillo_obsidiana", { x: mp.x, y: mp.y + 0.65, z: mp.z }); } catch {}
  }

  for (const [pid, ses] of enCuartoCustom.entries()) {
    if (ses.enTransicion) continue;
    const p = world.getPlayers().find((pl) => pl.id === pid);
    if (!p || !valida(p)) {
      limpiarJugadorCuartoCustom(pid);
      continue;
    }

    // Loop nativo ya gestionado por `p.playMusic("fnaf1.custom_room_music", { loop: true })` (sin temporizador JS!)
    // Respaldo de límites de movimiento (por si vuela en Creativo fuera de la zona acotada)
    const rx = p.location.x - ctx.estado.origen.x;
    const ry = p.location.y - ctx.estado.origen.y;
    const rz = p.location.z - ctx.estado.origen.z;
    const cx = Math.max(SALA.limX0 + 0.35, Math.min(SALA.limX1 + 0.65, rx));
    const cy = Math.max(23.0, Math.min(25.2, ry));
    const cz = Math.max(SALA.limZ0 + 0.35, Math.min(SALA.limZ1 + 0.65, rz));
    if (Math.abs(cx - rx) > 0.25 || Math.abs(cz - rz) > 0.25 || ry < 22.6 || ry > 26.2) {
      try {
        p.teleport(ctx.absPos({ x: cx, y: cy, z: cz }), { rotation: p.getRotation() });
      } catch {}
    }
  }
}
