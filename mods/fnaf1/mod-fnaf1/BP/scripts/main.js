// ─────────────────────────────────────────────────────────────
//  FNAF 1 — PIZZERÍA COMPLETA & OFICINA INTERACTIVA v4
//
//  Comandos:
//   /scriptevent fnaf1:construir -> Construye TODA la pizzería (55x8x54), spawnea puertas 2x3 + ventilador + cortina Pirate Cove
//   /scriptevent fnaf1:noche     -> Inicia la Noche 1 (12 AM -> 6 AM, niebla de terror, luces bajas, consumo 1-4, apagón a 0%)
//   /scriptevent fnaf1:dia       -> Quita la niebla de terror y enciende luces de exploración
//   /scriptevent fnaf1:cortina   -> Cambia la fase de la cortina animada de Pirate Cove (0 Cerrada -> 1 Asomando -> 2 Abierta -> 3 IT'S ME)
//   /scriptevent fnaf1:apagon    -> Prueba inmediata del apagón (0% energía + oscuridad total + cajita de Freddy)
//   /scriptevent fnaf1:items     -> Te entrega todos los bloques/props 3D de FNAF 1 + monitor portátil
//   /scriptevent fnaf1:subs <ms> -> Afina el desfase de los subtítulos del teléfono (por defecto 100 ms; más alto = texto más tarde)
//   /scriptevent fnaf1:subs_tam <x> -> Tamaño de las letras 3D de la voz (0.5 .. 2.5, por defecto 1)
//
//  Oficina v9 (tools/fnaf1_oficina_v9.py): muros de concreto con franja de cuadros, marcos de acero remachados,
//  escritorio metálico por piezas, pila CRT animada, techo con vigas/tuberías/charola, lámpara con cono de luz,
//  partículas propias (polvo, chispas, gotera) y sonidos ambientales originales posicionales.
// ─────────────────────────────────────────────────────────────

import {
  world,
  system,
  ItemStack,
  BlockPermutation,
  BlockVolume,
  MolangVariableMap,
  CommandPermissionLevel,
  CustomCommandParamType,
  CustomCommandStatus,
  HudVisibility,
  HudElement,
} from "@minecraft/server";
// Para clases opcionales (ListBlockVolume): si una versión del juego no la tiene, queda undefined sin romper la carga
import * as servidorMC from "@minecraft/server";
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
import { MAPA_FNAF1 } from "./mapa_coords.js";
import { GUIONES_TELEFONO } from "./telefono_guiones.js";
import { FUENTE_VOZ } from "./fuente_voz.js";
import { spawnearPuertasCubiculo } from "./banos.js";
import { spawnearPuertaEntrada, asegurarPuertaEntrada, actualizarLucesExterior } from "./exterior.js";
import { actualizarLucesEscenario } from "./escenario.js";
import { lanzarOnomatopeya, normalHaciaJugador, normalDeCardinal, COLOR_PELUCHE } from "./onomatopeyas.js";
import {
  spawnearAnimatronicos,
  reiniciarAnimatronicos,
  repararVidrios,
  cancelarEventosAnimatronicos,
  forzarCorridaFoxy,
  verificarSustoVentana,
  iniciarSecuenciaApagonFreddy,
  iniciarBucleAnimatronicos,
  aplicarNivelHora,
  notificarCerrarCamara,
  hayMovimientoEnCamara,
  hayDistorsionBloqueanteEnCamara,
  hayJumpscareActivo,
  setFreddyMirandoCamara,
  golpeVisibleEnLado,
  notificarLuzPasillo,
  detenerPasosLuzJugador,
  colocarAnimatronicoQA,
  auditarAnimatronicosEnVivo,
} from "./animatronicos_ia.js";
import {
  cargarEventoCRTGuardado,
  hayCinematicaActiva,
  esIntroYaVista,
  marcarIntroVista,
  cancelarCinematicaActiva,
  asegurarPilaMonitoresEntidad,
  actualizarMonitorCRTBrillante,
  tickParticulasCRT,
  tirarEventoCRTPorProbabilidadReal,
  forzarEventoCRT,
  CATALOGO_CRT,
  consumirEventoCRTAlUsarTelefono,
  manejarClicMonitorCRT,
  reproducirCinematicaIntro,
  reproducirTarjetaNoche,
  reproducirCinematica6AM,
  reproducirCinematicaFinal,
  reproducirCinematicaGameOver,
  dispararAlucinacion,
  activarPosterGoldenFreddy,
  spawnearGoldenFreddyOficina,
  limpiarGoldenFreddy,
  notificarSubirMonitor,
  notificarBajarMonitor,
  dispararCreepyEndGoldenFreddy,
  tickCinematicasYEventos,
  forzarCartelCamara,
  limpiarEasterEggsMundo,
} from "./cinematicas_eventos.js";
import {
  cargarEstadoCajonCustom,
  estaEnCuartoCustom,
  rescatarSiEnCuartoCustom,
  asegurarArchivadorEntidad,
  actualizarArchivadorCustom,
  activarCajonDoradoCustom,
  entrarACuartoCustom,
  sacarTodosDeCuartoCustom,
  limpiarJugadorCuartoCustom,
  manejarGolpeEntidadCustom,
  tickCuartoCustom,
} from "./cuarto_custom.js";

const PROP_ORIGEN = "fnaf1:origen_json";
const PROP_PROGRESO = "fnaf1:progreso_json";
const PROP_TURNO_ACTIVO = "fnaf1:turno_activo_json";

let turnoInterrumpidoNoche = null; // null | 1..7 cuando se cerró/salió de la partida en medio de una noche
let reconciliacionDiaPendiente = false;
let reconciliacionOficinaLista = false;
let reconciliacionAnimListos = false;
let reconciliacionTimerId = null;

const estado = {
  origen: null, // { x, y, z, dimId }
  puertas: { izq: false, der: false },
  luces:   { izq: false, der: false },
  nocheActiva: false,
  nocheNumero: 1,   // 1..5 oficiales + 6 (20/20/20/20)
  siguienteNoche: 1,
  ultimaCompletada: 0,
  apagon: false,
  modoLuz: "dia", // "dia" (pre-juego alegre) | "noche" (turno terror) | "apagon"
  faseCortina: 0,   // 0=cerrada, 1=asomando, 2=abierta, 3=vacia/IT'S ME
  energia: 100.0,
  hora: 0,
  ticksHora: 0,
  ventiladorOn: true,
};

const enCamaras = new Map();          // player.id -> sesión de cámaras
const ultimaCamPorJugador = new Map(); // player.id -> camIdx recordada como en FNAF 1!
const interferenciaCam = new Map();          // camIdx -> tick hasta el que dura interferencia visual
const interferenciaBloqueante = new Map();   // camIdx -> tick (solo Freddy/Bonnie/Chica; Foxy NO bloquea luz!)
const menuCamAbierto = new Set();            // player.id con ActionFormData de cámaras actualmente abierto en cliente
const formCamDescartado = new Set();         // player.id cuyo ActionFormData quedó abierto tras salida forzada (cinemática/ataque)
const ultimoInteract = new Map();
let ultimoClicTelefonoGlobal = -999;

// Estado de la linterna/foco dentro de las cámaras (por jugador para multiplayer sin interferirse)
const lucesCamaraActivas = new Map(); // player.id -> { camIdx, expiraTick }

// Controlador de animación 3ra persona (solo visible para OTROS jugadores al ver cámaras!)
const CTRL_ANIM_CAM_JUGADOR = "controller.animation.fnaf1_jugador_cam";

// Estado de la llamada del teléfono (audio .ogg + subtítulos flotantes 3D arriba del teléfono)
let llamadaActiva = null;   // { noche, tMs, ultimoMs, guion, frases, voz, derTexto, timbreProx, timbreIniciado, finLanzado }

const LUZ_POR_CAMARA = [
  [{ x: 23, y: 5, z: 5 }, { x: 27, y: 5, z: 5 }, { x: 31, y: 5, z: 5 }], // CAM 1A Show Stage
  [{ x: 22, y: 5, z: 19 }, { x: 27, y: 5, z: 22 }, { x: 33, y: 5, z: 19 }], // CAM 1B Gran Comedor
  [{ x: 13, y: 4, z: 20 }, { x: 10, y: 4, z: 20 }],              // CAM 1C Pirate Cove
  [{ x: 16, y: 4, z: 34 }, { x: 17, y: 4, z: 37 }],              // CAM 2A Pasillo Oeste
  [{ x: 17, y: 4, z: 49 }, { x: 16, y: 4, z: 50 }],              // CAM 2B Esquina Oeste
  [{ x: 11, y: 4, z: 37 }],                                      // CAM 3 Supply Closet
  [{ x: 38, y: 4, z: 34 }, { x: 37, y: 4, z: 37 }],              // CAM 4A Pasillo Este
  [{ x: 37, y: 4, z: 49 }, { x: 38, y: 4, z: 50 }],              // CAM 4B Esquina Este
  [{ x: 9, y: 4, z: 5 }, { x: 12, y: 4, z: 5 }],                 // CAM 5 Backstage
  [],                                                            // CAM 6 Cocina (SOLO AUDIO)
  [{ x: 52, y: 4, z: 11 }, { x: 50, y: 4, z: 12 }],              // CAM 7 Corredor de Baños
];
// Subtítulos flotando justo encima del teléfono (derivado de MAPA_FNAF1.telefono: si el teléfono se mueve, el texto lo sigue)
function posTextoTelefono() {
  const t = MAPA_FNAF1.telefono ?? { x: 29, y: 2, z: 43 };
  return { x: t.x + 0.5, y: t.y + 0.72, z: t.z + 0.5 };
}

function suscribir(nombres, fn) {
  for (const n of [].concat(nombres)) {
    const ev = world.afterEvents?.[n];
    if (ev?.subscribe) { ev.subscribe(fn); return n; }
  }
  return null;
}

function valida(ent) {
  if (!ent) return false;
  const v = ent.isValid;
  return typeof v === "function" ? v.call(ent) : Boolean(v);
}

function sonido(dim, id, pos, opts = {}) {
  try { dim.playSound(id, pos, opts); } catch {}
}

function sonidoJugador(jugador, id, opts = {}) {
  try { jugador.playSound(id, opts); } catch {}
}

function tocaNarizFreddy(ev) {
  const grande = ev.block.typeId === "fnaf1:poster_celebrate_grande";
  if (!grande && ev.block.permutation.getState("fnaf1:variante") !== 0) return false;
  const frente = ev.block.permutation.getState("minecraft:cardinal_direction");
  if (ev.face.toLowerCase() !== frente) return false;
  let punto = ev.faceLocation;
  if (punto && (punto.x < -0.05 || punto.x > 1.05 || punto.y < -0.05 || punto.y > 1.05 || punto.z < -0.05 || punto.z > 1.05)) {
    const bl = ev.block.location;
    punto = { x: punto.x - bl.x, y: punto.y - bl.y, z: punto.z - bl.z };
  }
  if (!punto || (Math.abs(punto.x) < 1e-4 && Math.abs(punto.y) < 1e-4 && Math.abs(punto.z) < 1e-4)) {
    const impacto = ev.player.getBlockFromViewDirection({ maxDistance: 8 });
    if (impacto?.face === ev.face) {
      const a = impacto.block.location, b = ev.block.location;
      if (a.x === b.x && a.y === b.y && a.z === b.z) {
        let p2 = impacto.faceLocation;
        if (p2 && (p2.x < -0.05 || p2.x > 1.05 || p2.y < -0.05 || p2.y > 1.05 || p2.z < -0.05 || p2.z > 1.05)) {
          p2 = { x: p2.x - b.x, y: p2.y - b.y, z: p2.z - b.z };
        }
        punto = p2;
      }
    }
  }
  if (!punto) return false;
  // Ambos modelos centran la ilustración. La nariz ocupa x=30..33, y=27..29 en el cartel de 64 px.
  const ancho = grande ? 24 : 15;
  const bordeSuperior = grande ? 17.6 : 15.5;
  const lateral = frente === "east" || frente === "west" ? punto.z : punto.x;
  const dx = Math.abs(lateral - 0.5) * 16 * 64 / ancho;
  const y = (bordeSuperior - punto.y * 16) * 64 / ancho;
  return dx <= 3 && y >= 26 && y <= 31;
}

function absPos(rel) {
  if (!estado.origen) return null;
  return {
    x: estado.origen.x + rel.x,
    y: estado.origen.y + rel.y,
    z: estado.origen.z + rel.z,
  };
}

function getDimOficina() {
  if (!estado.origen) return null;
  try { return world.getDimension(estado.origen.dimId ?? "overworld"); } catch { return null; }
}

function bloqueDisponible(dim, pos) {
  if (!dim || !pos) return null;
  try { return dim.getBlock(pos) ?? null; } catch { return null; }
}

function guardarTurnoActivo(activa, noche = estado.nocheNumero, interrumpida = false) {
  try {
    if (activa || interrumpida) {
      world.setDynamicProperty(PROP_TURNO_ACTIVO, JSON.stringify({
        activa: Boolean(activa),
        noche: Math.max(1, Math.min(7, Number(noche) || 1)),
        interrumpida: Boolean(interrumpida),
      }));
    } else {
      world.setDynamicProperty(PROP_TURNO_ACTIVO, "");
    }
  } catch {}
}

function cargarOrigenGuardado() {
  try {
    const raw = world.getDynamicProperty(PROP_ORIGEN);
    if (typeof raw === "string" && raw.startsWith("{")) {
      estado.origen = JSON.parse(raw);
    }
  } catch {}
  try {
    const d = world.getDynamicProperty(PROP_SUB_DESFASE);
    if (typeof d === "number" && Number.isFinite(d)) subDesfaseMs = Math.max(-500, Math.min(1500, d));
  } catch {}
  try {
    const e = world.getDynamicProperty(PROP_SUB_TAM);
    if (typeof e === "number" && Number.isFinite(e)) vozEscala = Math.max(0.5, Math.min(2.5, e));
  } catch {}
  try {
    const pr = world.getDynamicProperty(PROP_PROGRESO);
    if (typeof pr === "string" && pr.startsWith("{")) {
      const obj = JSON.parse(pr);
      if (obj.siguienteNoche >= 1 && obj.siguienteNoche <= 7) estado.siguienteNoche = obj.siguienteNoche;
      if (obj.ultimaCompletada >= 0 && obj.ultimaCompletada <= 7) estado.ultimaCompletada = obj.ultimaCompletada;
    }
  } catch {}
  try {
    const ta = world.getDynamicProperty(PROP_TURNO_ACTIVO);
    if (typeof ta === "string" && ta.startsWith("{")) {
      const obj = JSON.parse(ta);
      if (obj.activa || obj.interrumpida) {
        turnoInterrumpidoNoche = Math.max(1, Math.min(7, Number(obj.noche) || estado.siguienteNoche || 1));
      }
    }
  } catch {}
}

function guardarProgresoNoche() {
  try {
    world.setDynamicProperty(PROP_PROGRESO, JSON.stringify({
      siguienteNoche: estado.siguienteNoche,
      ultimaCompletada: estado.ultimaCompletada,
    }));
  } catch {}
}

function guardarOrigen(origen) {
  estado.origen = origen;
  try { world.setDynamicProperty(PROP_ORIGEN, JSON.stringify(origen)); } catch {}
}

function matchRel(loc, rel) {
  if (!estado.origen) return false;
  return (
    loc.x - estado.origen.x === rel.x &&
    loc.y - estado.origen.y === rel.y &&
    loc.z - estado.origen.z === rel.z
  );
}

function ladoDeBoton(loc, campo) {
  if (matchRel(loc, MAPA_FNAF1.puertas.izq[campo])) return "izq";
  if (matchRel(loc, MAPA_FNAF1.puertas.der[campo])) return "der";
  return null;
}

function setEstadoBoton(dim, loc, activo) {
  try {
    const b = dim.getBlock(loc);
    if (!b) return;
    if (b.typeId !== "fnaf1:boton_puerta" && b.typeId !== "fnaf1:boton_luz") return;
    const val = activo ? 1 : 0;
    if ((b.permutation.getState("fnaf1:activo") ?? 0) === val) return;
    b.setPermutation(b.permutation.withState("fnaf1:activo", val));
  } catch {}
}

// ── PUERTAS BLINDADAS GRANDES (2x3) + COLISIÓN SÓLIDA ────────
function buscarEntidadPuerta(dim, lado) {
  const pos = absPos(MAPA_FNAF1.puertas[lado].entidad);
  if (!pos) return null;
  try {
    const ents = dim.getEntities({ type: "fnaf1:puerta", location: pos, maxDistance: 2.5 });
    let principal = ents[0] ?? null;
    for (let i = 1; i < ents.length; i++) {
      if (valida(ents[i])) ents[i].remove();
    }
    return principal && valida(principal) ? principal : null;
  } catch {
    return null;
  }
}

function setPuerta(lado, cerrada, silencioso = false) {
  const dim = getDimOficina();
  if (!dim) return false;
  estado.puertas[lado] = cerrada;

  const cfg = MAPA_FNAF1.puertas[lado];
  const entPos = absPos(cfg.entidad);
  const chunkOk = Boolean(bloqueDisponible(dim, absPos(cfg.botonPuerta)));
  let completo = chunkOk;
  let ent = chunkOk ? buscarEntidadPuerta(dim, lado) : null;
  if (chunkOk && !ent) {
    try {
      ent = dim.spawnEntity("fnaf1:puerta", entPos);
      ent.setRotation({ x: 0, y: cfg.entidad.dir * 90 });
      ent.setProperty("fnaf1:dir", cfg.entidad.dir);
    } catch { completo = false; }
  }
  if (ent && valida(ent)) {
    try { ent.setProperty("fnaf1:cerrada", cerrada); } catch { completo = false; }
  } else {
    completo = false;
  }

  const bloqueAbierto = (estado.nocheActiva || estado.apagon) ? "fnaf1:tope_puerta" : "minecraft:air";
  for (const rel of cfg.colision) {
    const p = absPos(rel);
    try {
      const b = dim.getBlock(p);
      if (!b) { completo = false; continue; }
      b.setType(cerrada ? "fnaf1:puerta_colision" : bloqueAbierto);
    } catch { completo = false; }
  }

  setEstadoBoton(dim, absPos(cfg.botonPuerta), cerrada);

  // Si LIGHT está encendido en este lado: al cerrar corta la luz/velo de la puerta (para no delatar enemigos desde la ventana);
  // al abrir la puerta con LIGHT ya encendido, enciende el tramo de la puerta con parpadeo y dispara el susto si hay alguien!
  if (estado.luces[lado]) {
    actualizarVeloOscuridad(false, lado);
    if (estado.modoLuz !== "dia") {
      if (!cerrada) {
        const st = parpadeoLuz[lado];
        st.nivel = 15;
        st.paso = 0;
        st.proxCambio = 1;
        st.rafaga = 0;
        st.enBaja = false;
      }
      aplicarLuzPasillo(dim, lado, 12, !cerrada);
    }
    if (!cerrada) {
      verificarSustoVentana(getAnimCtx(), lado);
    }
  }

  if (!silencioso && entPos) {
    if (cerrada) {
      sonidoOficina(dim, "fnaf1.puerta_cerrar", entPos, { volume: 1.05, pitch: 0.96 + Math.random() * 0.08 });
    } else {
      sonido(dim, "tile.piston.in", entPos, { volume: 0.95, pitch: 0.78 });
    }
  }
  return completo;
}

// ── TOPES INVISIBLES SOLO EN LAS 2 PUERTAS ABIERTAS DURANTE LA NOCHE ──
// (Evita salir de la oficina en turno nocturno SIN rebotarte al pegarte a las paredes!)
function actualizarTopesPuertas() {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return false;
  let completo = true;
  const bloquear = estado.nocheActiva || estado.apagon;
  for (const lado of ["izq", "der"]) {
    if (estado.puertas[lado]) continue; // si la puerta blindada está cerrada, mantiene `puerta_colision`
    const targetId = bloquear ? "fnaf1:tope_puerta" : "minecraft:air";
    for (const rel of MAPA_FNAF1.puertas[lado].colision) {
      const p = absPos(rel);
      try {
        const b = dim.getBlock(p);
        if (!b) { completo = false; continue; }
        if (b.typeId === "minecraft:air" || b.typeId === "fnaf1:tope_puerta" || b.typeId === "fnaf1:puerta_colision") {
          if (b.typeId !== targetId) b.setType(targetId);
        }
      } catch { completo = false; }
    }
  }
  return completo;
}

// ── VELO DE OSCURIDAD GRADUAL EN PUERTAS Y VENTANAS EXTERIORES ──
// Control independiente por zona (`ventana` vs `puerta`): al cerrar la puerta y prender LIGHT,
// la ventana se aclara pero el hueco detrás de la puerta blindada sigue a oscuras!
const _ultimoNivelVelo = {
  izq: { ventana: -1, puerta: -1 },
  der: { ventana: -1, puerta: -1 },
};
let _veloPermsCache = null;
let _airPermCache = null;

function obtenerPermVelo(nivel) {
  if (!_veloPermsCache) {
    _veloPermsCache = {
      1: BlockPermutation.resolve("fnaf1:velo_oscuridad", { "fnaf1:opacidad": 1 }),
      2: BlockPermutation.resolve("fnaf1:velo_oscuridad", { "fnaf1:opacidad": 2 }),
      3: BlockPermutation.resolve("fnaf1:velo_oscuridad", { "fnaf1:opacidad": 3 }),
    };
  }
  return _veloPermsCache[nivel];
}

function obtenerPermAire() {
  if (!_airPermCache) _airPermCache = BlockPermutation.resolve("minecraft:air");
  return _airPermCache;
}

// 2 volúmenes separados por lado (`ventana` 1x2x3 y `puerta` 1x3x2) para `dim.fillBlocks` nativo en C++!
const VELO_VOLUMENES = {
  izq: {
    ventana: [{ x: 18, y: 2, z: 43 }, { x: 18, y: 3, z: 45 }],
    puerta:  [{ x: 18, y: 1, z: 48 }, { x: 18, y: 3, z: 49 }],
  },
  der: {
    ventana: [{ x: 36, y: 2, z: 43 }, { x: 36, y: 3, z: 45 }],
    puerta:  [{ x: 36, y: 1, z: 48 }, { x: 36, y: 3, z: 49 }],
  },
};

function aplicarVeloZona(dim, lado, zona, nivel) {
  const vol = VELO_VOLUMENES[lado]?.[zona];
  if (!dim || !vol) return false;
  const [a, bVol] = vol;
  const pA = absPos(a);
  const pB = absPos(bVol);
  if (!bloqueDisponible(dim, pA) || !bloqueDisponible(dim, pB)) return false;

  if (nivel <= 0) {
    if (typeof dim.fillBlocks === "function") {
      try {
        const air = obtenerPermAire();
        dim.fillBlocks(new BlockVolume(pA, pB), air, { blockFilter: { includeTypes: ["fnaf1:velo_oscuridad"] } });
        return true;
      } catch {}
    }
    let ok = true;
    for (let y = a.y; y <= bVol.y; y++) {
      for (let z = a.z; z <= bVol.z; z++) {
        try {
          const blk = dim.getBlock(absPos({ x: a.x, y, z }));
          if (!blk) { ok = false; continue; }
          if (blk.typeId === "fnaf1:velo_oscuridad") blk.setType("minecraft:air");
        } catch { ok = false; }
      }
    }
    return ok;
  }

  // Al poner/ajustar velo: usar `dim.fillBlocks` nativo en C++ (1 sola operación en vez de 12 escrituras -> CERO tirón al apagar luz!)
  let perm = null;
  try { perm = obtenerPermVelo(nivel); } catch { return false; }
  if (typeof dim.fillBlocks === "function") {
    try {
      dim.fillBlocks(new BlockVolume(pA, pB), perm, {
        blockFilter: { includeTypes: ["minecraft:air", "fnaf1:velo_oscuridad"] },
      });
      return true;
    } catch {}
  }
  let ok = true;
  for (let y = a.y; y <= bVol.y; y++) {
    for (let z = a.z; z <= bVol.z; z++) {
      try {
        const blk = dim.getBlock(absPos({ x: a.x, y, z }));
        if (!blk) { ok = false; continue; }
        if (blk.typeId === "fnaf1:velo_oscuridad") {
          if ((blk.permutation.getState("fnaf1:opacidad") ?? 3) === nivel) continue;
          blk.setPermutation(perm);
        } else if (blk.typeId === "minecraft:air" || blk.typeId.startsWith("minecraft:light_block")) {
          blk.setPermutation(perm);
        }
      } catch { ok = false; }
    }
  }
  return ok;
}

function hayJugadorEnOficina(excluirId = null) {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return false;
  for (const p of world.getPlayers()) {
    if (!valida(p) || p.id === excluirId) continue;
    if (p.dimension.id !== dim.id) continue;
    if (enCamaras.has(p.id) || estaEnCuartoCustom(p.id)) continue;
    const rx = p.location.x - estado.origen.x;
    const ry = p.location.y - estado.origen.y;
    const rz = p.location.z - estado.origen.z;
    if (rx >= 19.5 && rx <= 35.5 && rz >= 41.8 && rz <= 51.3 && ry >= -0.5 && ry <= 4.5) {
      return true;
    }
  }
  return false;
}

function alguienViendoCamarasLado(lado) {
  const cA = lado === "izq" ? 3 : 6;
  const cB = lado === "izq" ? 4 : 7;
  for (const ses of enCamaras.values()) {
    if (ses.camIdx === cA || ses.camIdx === cB) return true;
  }
  return false;
}

function desmontarDeAsientos(dim = getDimOficina()) {
  if (!dim || !estado.origen) return;
  const centro = absPos(MAPA_FNAF1.spawnJugador);
  if (!centro) return;
  try {
    for (const seat of dim.getEntities({ type: "fnaf1:asiento", location: centro, maxDistance: 75 })) {
      if (!valida(seat)) continue;
      try { seat.getComponent("minecraft:rideable")?.ejectRiders?.(); } catch {}
      try { seat.remove(); } catch {}
    }
  } catch {}
}

function posicionSpawnOficina(idx = 0) {
  const sp = absPos(MAPA_FNAF1.spawnJugador);
  if (!sp) return null;
  const offs = [0, -1.2, 1.2, -2.3, 2.3, -3.2, 3.2];
  const dx = offs[idx % offs.length] ?? 0;
  return { x: sp.x + dx, y: sp.y, z: sp.z };
}

function iniciarAnimCamaraJugador(jugador, soloPara = null) {
  if (!valida(jugador)) return;
  const ses = enCamaras.get(jugador.id);
  if (!ses) return;
  const lista = soloPara ?? world.getPlayers();
  const otros = lista.filter((pl) => valida(pl) && pl.id !== jugador.id);
  if (otros.length === 0) return;
  const animId = ses.enMesa
    ? "animation.fnaf1.jugador_cam_mesa"
    : "animation.fnaf1.jugador_cam_tablet";
  try {
    jugador.playAnimation(animId, {
      players: otros,
      controller: CTRL_ANIM_CAM_JUGADOR,
      blendOutTime: 0.2,
    });
    if (!ses.animVistoPor) ses.animVistoPor = new Set();
    for (const pl of otros) ses.animVistoPor.add(pl.id);
  } catch {}
}

function detenerAnimCamaraJugador(jugador) {
  if (!valida(jugador)) return;
  const otros = world.getPlayers().filter((pl) => valida(pl) && pl.id !== jugador.id);
  if (otros.length === 0) return;
  try {
    jugador.playAnimation("animation.fnaf1.jugador_cam_fin", {
      players: otros,
      controller: CTRL_ANIM_CAM_JUGADOR,
      stopExpression: "1",
      blendOutTime: 0.22,
    });
  } catch {}
}

function calcularNivelVeloZona(lado, zona) {
  if (estado.modoLuz === "dia") return 0;
  if (enCamaras.size > 0 && (alguienViendoCamarasLado(lado) || !hayJugadorEnOficina())) return 0;
  // v10: mientras un animatrónico termina de golpear el vidrio (o Freddy se aparece en apagón),
  // el velo no se pone: se le ve casi sin luz y con los ojos brillando hasta que se apaga del todo.
  if (golpeVisibleEnLado(lado)) return 0;

  if (estado.luces[lado]) {
    // Al encender LIGHT: la ventana siempre se aclara; la puerta SOLO se aclara si está ABIERTA!
    // Si la puerta blindada está cerrada, su lado exterior queda a oscuras para no espiar desde la ventana.
    if (zona === "ventana") return 0;
    if (!estado.puertas[lado]) return 0;
    return 3;
  }

  // Durante el turno nocturno / apagón: oscuridad total (3) SIEMPRE que LIGHT esté apagado!
  if (estado.nocheActiva || estado.apagon) return 3;
  if (!estado.origen) return 3;

  const dim = getDimOficina();
  const xPuerta = lado === "izq" ? 19.0 : 35.0;
  let minDistPuerta = 99;
  for (const p of world.getPlayers()) {
    if (dim && p.dimension.id !== dim.id) continue;
    if (enCamaras.has(p.id) || estaEnCuartoCustom(p.id)) continue;
    const rx = p.location.x - estado.origen.x;
    const ry = p.location.y - estado.origen.y;
    const rz = p.location.z - estado.origen.z;
    if (ry < -0.5 || ry > 4.5) continue;
    if (rx < -2 || rx > 57 || rz < -2 || rz > 56) continue;
    // Si ya saliste físicamente de la oficina -> 0 (completamente transparente!)
    if (rx < 19.3 || rx > 35.7 || rz < 41.6 || rz > 51.4) return 0;
    // SOLO desvanecer al acercarte al hueco abierto de la puerta (Z=47.4..50.2), JAMÁS al tocar botones o ventanas!
    if (rz >= 47.4 && rz <= 50.2) {
      const distX = Math.abs(rx - xPuerta);
      if (distX < minDistPuerta) minDistPuerta = distX;
    }
  }
  if (minDistPuerta < 1.25) return 0;
  if (minDistPuerta < 2.1) return 1;
  if (minDistPuerta < 2.9) return 2;
  return 3;
}

function actualizarVeloOscuridad(forzar = false, soloLado = null) {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return false;
  let completo = true;
  const lados = soloLado ? [soloLado] : ["izq", "der"];
  for (const lado of lados) {
    for (const zona of ["ventana", "puerta"]) {
      const nivel = calcularNivelVeloZona(lado, zona);
      if (forzar || nivel !== _ultimoNivelVelo[lado][zona]) {
        if (aplicarVeloZona(dim, lado, zona, nivel)) {
          _ultimoNivelVelo[lado][zona] = nivel;
        } else {
          completo = false;
        }
      }
    }
  }
  return completo;
}

// ── LUCES DE PASILLO CON PARPADEO FLUORESCENTE FNAF 1 (SIN LAG) ──
// Emula el foco fluorescente sucio e inestable del FNAF 1 original: arranque con corte instantáneo,
// caídas irregulares de voltaje y cortes rápidos sincronizados con el tubo del techo y el animatrónico!
const parpadeoLuz = {
  izq: { nivel: 0, paso: 0, proxCambio: 0, rafaga: 0, enBaja: false, corteFuerte: false, ultChispaMs: 0 },
  der: { nivel: 0, paso: 0, proxCambio: 0, rafaga: 0, enBaja: false, corteFuerte: false, ultChispaMs: 0 },
};

function getNivelLuzPasillo(lado) {
  return estado.luces[lado] ? (parpadeoLuz[lado]?.nivel ?? 14) : 0;
}

function setLamparaPuerta(dim, lado, encendida) {
  if (!dim || estado.modoLuz === "dia") return;
  const rel = MAPA_FNAF1.puertas[lado]?.lamparaPuerta;
  if (!rel) return;
  try {
    const bl = dim.getBlock(absPos(rel));
    const val = encendida ? 1 : 0;
    if (bl && bl.typeId === "fnaf1:lampara_tubo" && (bl.permutation.getState("fnaf1:encendida") ?? 0) !== val) {
      bl.setPermutation(bl.permutation.withState("fnaf1:encendida", val));
    }
  } catch {}
}

function setBloqueLuzPasillo(dim, rel, nivel) {
  if (!rel) return;
  const targetId = nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air";
  try {
    const b = dim.getBlock(absPos(rel));
    if (!b || b.typeId === targetId) return;
    if (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block")) {
      b.setType(targetId);
    }
  } catch {}
}

function aplicarLuzPasillo(dim, lado, nivelLuz, iluminarPuerta = !estado.puertas[lado]) {
  const cfg = MAPA_FNAF1.puertas[lado];
  // [0] = ventana; [3] = puerta (SOLO si la puerta está ABIERTA!). Los dos puntos se escriben en UNA sola operación
  // nativa (`escribirLuzCam`, igual que la luz de cámara): la mitad de recálculos de luz por cada paso del parpadeo.
  const escribir = (puntos) => {
    const porTipo = new Map();
    for (const [rel, nivel] of puntos) {
      const pos = rel ? absPos(rel) : null;
      if (!pos) continue;
      const blkId = nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air";
      if (!porTipo.has(blkId)) porTipo.set(blkId, []);
      porTipo.get(blkId).push(pos);
    }
    escribirLuzCam(dim, porTipo);
  };
  if (nivelLuz > 0) {
    // En modo día el pasillo ya tiene luz solar/ambiente; no pisar ni apagar lámparas diurnas.
    if (estado.modoLuz === "dia") return;
    escribir([[cfg.luzPasillo[0], nivelLuz], [cfg.luzPasillo[3], iluminarPuerta ? nivelLuz : 0]]);
    // La lámpara de tubo se apaga en las caídas fuertes del parpadeo (< 7), como antes del 28-nov.
    setLamparaPuerta(dim, lado, iluminarPuerta && nivelLuz >= 7);
    return;
  }
  // Al apagar LIGHT: limpia los 2 puntos activos ([0] y [3])
  escribir([[cfg.luzPasillo[0], 0], [cfg.luzPasillo[3], 0]]);
  setLamparaPuerta(dim, lado, false);
}

function tickParpadeoLuzPasillo(dim) {
  if (!dim || !estado.origen || estado.modoLuz === "dia" || estado.apagon) return;
  for (const lado of ["izq", "der"]) {
    if (!estado.luces[lado]) continue;
    const st = parpadeoLuz[lado];
    st.paso++;
    if (st.paso < st.proxCambio) continue;

    let nuevoNivel = st.nivel;
    if (st.paso === 1) {
      nuevoNivel = 3;
      st.enBaja = true;
      st.corteFuerte = true;
      st.proxCambio = 2;
    } else if (st.paso === 2) {
      nuevoNivel = 15;
      st.enBaja = false;
      st.corteFuerte = false;
      st.proxCambio = Math.random() < 0.55 ? 3 : (4 + Math.floor(Math.random() * 4));
    } else if (st.enBaja) {
      nuevoNivel = st.corteFuerte ? 15 : (Math.random() < 0.55 ? 14 : 13);
      st.enBaja = false;
      st.corteFuerte = false;
      if (st.rafaga > 0) {
        st.rafaga--;
        st.proxCambio = st.paso + 1;
      } else {
        st.proxCambio = st.paso + 2 + Math.floor(Math.random() * 6);
      }
    } else {
      const r = Math.random();
      if (r < 0.38) {
        nuevoNivel = Math.random() < 0.5 ? 2 : 3;
        st.corteFuerte = true;
      } else if (r < 0.75) {
        nuevoNivel = Math.random() < 0.5 ? 7 : 8;
        st.corteFuerte = false;
      } else {
        nuevoNivel = 3;
        st.corteFuerte = true;
        st.rafaga = Math.random() < 0.35 ? 2 : 1;
      }
      st.enBaja = true;
      st.proxCambio = st.paso + (st.corteFuerte && Math.random() < 0.2 ? 2 : 1);

      if (st.corteFuerte && relojAudioMs - st.ultChispaMs >= 650) {
        st.ultChispaMs = relojAudioMs;
        const posSfx = absPos(MAPA_FNAF1.puertas[lado].botonLuz);
        if (posSfx) {
          sonidoOficina(dim, "fnaf1.chispa", posSfx, { volume: 0.16, pitch: 1.55 + Math.random() * 0.35 });
        }
      }
    }

    // Parpadeo fluorescente real: la luz del pasillo y la lámpara de tubo siguen a `st.nivel`, como antes del 28-nov
    // (ese día se dejó la luz fija en 12 para quitar tirones y el pasillo dejó de parpadear). Los dos puntos de luz van
    // en una sola operación nativa; el animatrónico además parpadea en GPU con `fnaf1:luz_pasillo`.
    if (nuevoNivel !== st.nivel) {
      st.nivel = nuevoNivel;
      aplicarLuzPasillo(dim, lado, st.nivel, !estado.puertas[lado]);
    }
  }
}

function setLuzPasillo(lado, encendida, silencioso = false) {
  const dim = getDimOficina();
  if (!dim) return;

  const otroEstabaEncendido = Boolean(encendida && estado.luces[lado === "izq" ? "der" : "izq"]);
  if (encendida) {
    const otro = lado === "izq" ? "der" : "izq";
    if (estado.luces[otro]) setLuzPasillo(otro, false, true);
  }

  estado.luces[lado] = encendida;
  const st = parpadeoLuz[lado];
  if (encendida) {
    st.nivel = 15;
    st.paso = 0;
    st.proxCambio = 1;
    st.rafaga = 0;
    st.enBaja = false;
    st.corteFuerte = false;
    // Al prender LIGHT: primero limpia el velo correspondiente (ventana siempre; puerta solo si está abierta)
    // y arranca con destello 15 inmediato antes del parpadeo fluorescente!
    actualizarVeloOscuridad(false, lado);
    aplicarLuzPasillo(dim, lado, 15, !estado.puertas[lado]);
  } else {
    st.nivel = 0;
    st.paso = 0;
    st.proxCambio = 0;
    st.rafaga = 0;
    st.enBaja = false;
    st.corteFuerte = false;
    // Al apagar LIGHT: primero apaga los light_block y lámpara de tubo, después restaura el velo oscuro!
    aplicarLuzPasillo(dim, lado, 0, false);
    actualizarVeloOscuridad(false, lado);
  }

  const cfg = MAPA_FNAF1.puertas[lado];
  const btnPos = absPos(cfg.botonLuz);
  setEstadoBoton(dim, btnPos, encendida);

  // Susto clásico de FNAF 1 si hay un animatrónico visible afuera de la ventana o puerta abierta al encender LIGHT!
  if (encendida) {
    const animCtx = getAnimCtx();
    verificarSustoVentana(animCtx, lado);
    // Si acabamos de apagar la luz opuesta en este mismo tick (`stopsound`), difiere 1 tick el disparo del nuevo lado
    // para que el StopSoundPacket de Bedrock nunca pueda cancelar el PlaySoundPacket del otro pasillo.
    if (otroEstabaEncendido) {
      system.run(() => {
        if (estado.luces[lado]) notificarLuzPasillo(getAnimCtx(), lado, true);
      });
    } else {
      notificarLuzPasillo(animCtx, lado, true);
    }
    if (btnPos && !estado.apagon) {
      sonidoOficina(dim, "fnaf1.luz_zumbido", btnPos, { volume: 0.45, pitch: 0.98 + Math.random() * 0.04 });
      proxLuzZumbidoMs = relojAudioMs + 1950;
    }
  } else {
    notificarLuzPasillo(getAnimCtx(), lado, false);
    if (!estado.luces.izq && !estado.luces.der) {
      detenerSonidoGlobal("fnaf1.luz_zumbido");
      for (const p of world.getPlayers()) {
        if (enCamaras.has(p.id)) {
          try { p.runCommand("stopsound @s fnaf1.luz_zumbido_cam"); } catch {}
        }
      }
      proxLuzZumbidoMs = 0;
    }
  }

  if (!silencioso && btnPos) {
    sonido(dim, "random.click", btnPos, { volume: 0.95, pitch: encendida ? 1.45 : 0.85 });
  }
}

// ── RELOJ DIGITAL LED + MEDIDOR FÍSICO DE ENERGÍA + TELÉFONO BRILLANTE ──
let _ultimoHoraReloj = -1;
let _ultimoNivelPanel = -1;
let _ultimoTelBrillo = -1;
let _ultimoTagEsperaTel = "";

function actualizarRelojYPanelOficina(forzar = false) {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return false;
  let completo = true;

  const horaVal = estado.apagon ? 7 : Math.max(0, Math.min(6, estado.hora));
  if (forzar || horaVal !== _ultimoHoraReloj) {
    if (MAPA_FNAF1.relojHora) {
      try {
        const b = dim.getBlock(absPos(MAPA_FNAF1.relojHora));
        if (!b) {
          completo = false;
        } else {
          if (b.typeId === "fnaf1:reloj_hora") {
            b.setPermutation(b.permutation.withState("fnaf1:hora", horaVal));
          }
          _ultimoHoraReloj = horaVal;
        }
      } catch { completo = false; }
    } else {
      _ultimoHoraReloj = horaVal;
    }
  }

  const pct = Math.ceil(estado.energia);
  const lvl = (estado.apagon || pct <= 0) ? 0 : pct <= 24 ? 1 : pct <= 49 ? 2 : pct <= 74 ? 3 : 4;
  if (forzar || lvl !== _ultimoNivelPanel) {
    if (MAPA_FNAF1.panelEnergia) {
      try {
        const b = dim.getBlock(absPos(MAPA_FNAF1.panelEnergia));
        if (!b) {
          completo = false;
        } else {
          if (b.typeId === "fnaf1:panel_energia") {
            b.setPermutation(b.permutation.withState("fnaf1:nivel", lvl));
          }
          _ultimoNivelPanel = lvl;
        }
      } catch { completo = false; }
    } else {
      _ultimoNivelPanel = lvl;
    }
  }
  return completo;
}

function asegurarTelefonoEntidad() {
  const dim = getDimOficina();
  if (!dim || !estado.origen || !MAPA_FNAF1.telefono) return null;
  const rel = MAPA_FNAF1.telefono;
  const blkPos = absPos(rel);
  const entPos = { x: blkPos.x + 0.5, y: blkPos.y, z: blkPos.z + 0.5 };
  try {
    const b = dim.getBlock(blkPos);
    if (!b) return null;
    if (b.typeId === "fnaf1:telefono") {
      b.setType("minecraft:air");
    }
  } catch {
    return null;
  }
  try {
    const ents = dim.getEntities({ type: "fnaf1:telefono_ent", location: entPos, maxDistance: 1.5 });
    let ent = ents[0] ?? null;
    for (let i = 1; i < ents.length; i++) {
      if (valida(ents[i])) ents[i].remove();
    }
    if (ent && valida(ent)) return ent;
    ent = dim.spawnEntity("fnaf1:telefono_ent", entPos);
    ent.setRotation({ x: 0, y: 0 });
    ent.setProperty("fnaf1:yaw", 0);
    return ent;
  } catch {
    return null;
  }
}

function manejarClicTelefono(p) {
  if (!p || hayCinematicaActiva()) return;
  const tAhora = system.currentTick;
  if (tAhora - ultimoClicTelefonoGlobal < 16) return;
  ultimoClicTelefonoGlobal = tAhora;
  // EXCLUSIÓN MUTUA: al usar el teléfono se apaga inmediatamente el brillo dorado de la tele CRT!
  consumirEventoCRTAlUsarTelefono(getCineCtx());
  if (llamadaActiva) {
    textoColgarVoz();
    detenerLlamadaTelefono(false);
    const dim = getDimOficina();
    for (const pl of world.getPlayers()) {
      if (!valida(pl) || (dim && pl.dimension.id !== dim.id) || enCamaras.has(pl.id) || estaEnCuartoCustom(pl.id)) continue;
      pl.onScreenDisplay.setActionBar("§7[Teléfono] Llamada silenciada.");
    }
  } else if (estado.nocheActiva) {
    iniciarLlamadaTelefono(Math.min(6, estado.nocheNumero));
  } else if (estado.siguienteNoche >= 7) {
    abrirMenuCustomNight(p);
  } else {
    iniciarNoche(p, estado.siguienteNoche);
  }
}

function actualizarTelefonoBrillante(forzar = false) {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return false;
  const debeBrillar = !estado.nocheActiva && !estado.apagon && !llamadaActiva && !hayCinematicaActiva();
  const val = debeBrillar ? 1 : 0;

  // La entidad `fnaf1:telefono_ent` palpita en dorado suave a 60-144 FPS nativos en el cliente!
  // Si el chunk aún no carga, jamás cacheamos `_ultimoTelBrillo` para reintentar automáticamente.
  const entTel = asegurarTelefonoEntidad();
  if (!entTel || !valida(entTel)) return false;

  let desfasado = forzar || val !== _ultimoTelBrillo;
  if (!desfasado) {
    try {
      if (Boolean(entTel.getProperty("fnaf1:brillando")) !== debeBrillar) desfasado = true;
    } catch {
      desfasado = true;
    }
  }
  if (desfasado) {
    try {
      entTel.setProperty("fnaf1:brillando", debeBrillar);
      _ultimoTelBrillo = val;
    } catch {
      return false;
    }
    if (!debeBrillar && !llamadaActiva) {
      limpiarEntidadesTextoTelefono();
      _ultimoTagEsperaTel = "";
    }
  }

  // En Noche 1 (antes de completar ninguna noche) NO aparece texto flotante arriba del teléfono!
  // Solo después de terminar una noche muestra "Continuar Noche X" arriba del teléfono brillante.
  if (debeBrillar) {
    if (estado.ultimaCompletada <= 0) {
      if (_ultimoTagEsperaTel !== "") {
        limpiarEntidadesTextoTelefono();
        _ultimoTagEsperaTel = "";
      }
      return true;
    }

    const sig = estado.siguienteNoche;
    const tag = sig >= 7
      ? `§a★★ ¡Noche 6 Overtime Superada!\n§c§l☎ Noche 7: Custom Night\n§7(Clic en el teléfono para configurar IA)`
      : sig === 6
      ? `§a★ ¡Completaste las 5 Noches!\n§e§l☎ Continuar Noche 6 (Overtime)\n§7(Clic derecho en el teléfono)`
      : `§a★ ¡Noche ${estado.ultimaCompletada} Completada!\n§e§l☎ Continuar Noche ${sig}\n§7(Clic derecho en el teléfono)`;

    try {
      const pos = absPos(posTextoTelefono());
      const ents = dim.getEntities({ type: "fnaf1:texto_telefono", location: pos, maxDistance: 4 });
      let ent = ents[0] ?? null;
      for (let i = 1; i < ents.length; i++) {
        if (valida(ents[i])) ents[i].remove();
      }
      if (!ent || !valida(ent)) {
        ent = dim.spawnEntity("fnaf1:texto_telefono", pos);
        _ultimoTagEsperaTel = "";
      }
      if (tag !== _ultimoTagEsperaTel) {
        _ultimoTagEsperaTel = tag;
        ent.nameTag = tag;
      }
    } catch {}
  }
  return true;
}

// ── NIEBLA DE TERROR BEDROCK + ILUMINACIÓN COHERENTE ─────────
// Pila /fog oficial sin parpadeo: hace `push` de la nueva niebla ANTES de `remove` la anterior
// (alternando fnaf1_fog_a / fnaf1_fog_b) y omite comandos si el jugador ya tiene esa misma niebla!
const fogActualJugador = new Map(); // player.id -> { fogId, slot }

function limpiarFogJugador(jugador) {
  if (!valida(jugador)) return;
  fogActualJugador.delete(jugador.id);
  for (const slot of ["fnaf1_fog_a", "fnaf1_fog_b", "fnaf1_fog"]) {
    try { jugador.runCommand(`fog @s remove ${slot}`); } catch {}
  }
}

function setNieblaJugador(jugador, fogId, forzar = false) {
  const prev = fogActualJugador.get(jugador.id);
  if (!forzar && prev && prev.fogId === fogId) return;

  const nextSlot = prev?.slot === "fnaf1_fog_a" ? "fnaf1_fog_b" : "fnaf1_fog_a";
  if (fogId) {
    try { jugador.runCommand(`fog @s push ${fogId} ${nextSlot}`); } catch {}
  }
  if (prev?.slot) {
    if (prev.slot !== nextSlot || !fogId) {
      try { jugador.runCommand(`fog @s remove ${prev.slot}`); } catch {}
    }
  } else {
    // Si Bedrock conservó una niebla anterior al cerrar/reabrir el mundo, eliminar el slot opuesto y `fnaf1_fog` una sola vez!
    const otherSlot = nextSlot === "fnaf1_fog_a" ? "fnaf1_fog_b" : "fnaf1_fog_a";
    try { jugador.runCommand(`fog @s remove ${otherSlot}`); } catch {}
    try { jugador.runCommand("fog @s remove fnaf1_fog"); } catch {}
  }
  fogActualJugador.set(jugador.id, { fogId: fogId ?? null, slot: fogId ? nextSlot : null });
}

function actualizarNieblaJugador(jugador, forzar = false) {
  if (!valida(jugador)) return;
  if (estaEnCuartoCustom(jugador.id)) {
    setNieblaJugador(jugador, "fnaf1:custom_void_fog", forzar);
    try { jugador.removeEffect("darkness"); } catch {}
    return;
  }
  if (estado.apagon || estado.modoLuz === "apagon") {
    // Niebla oscura que deja ver a Freddy parpadeando en el marco de la puerta izquierda!
    setNieblaJugador(jugador, "fnaf1:apagon_fog", forzar);
    try { jugador.removeEffect("darkness"); } catch {}
    return;
  }
  try { jugador.removeEffect("darkness"); } catch {}
  if (enCamaras.has(jugador.id)) {
    const ses = enCamaras.get(jugador.id);
    const camAct = ses ? MAPA_FNAF1.camaras[ses.camIdx] : null;
    const luzOn = Boolean(ses && hayLuzActivaEnCamara(ses.camIdx));
    if (camAct?.audioOnly) {
      setNieblaJugador(jugador, "fnaf1:cam6_fog", forzar);
    } else if (estado.modoLuz === "dia") {
      setNieblaJugador(jugador, "fnaf1:dia_fog", forzar);
    } else if (ses && (ses.camIdx === 4 || ses.camIdx === 7)) {
      // CAM 2B y CAM 4B (las más cercanas a la oficina): fondo negro profundo (3.2..9.4b)
      // para que NO se vea a los animatrónicos en CAM 2A/4A hasta que emerjan desde la oscuridad!
      setNieblaJugador(jugador, luzOn ? "fnaf1:cam_esquina_luz_fog" : "fnaf1:cam_esquina_fog", forzar);
    } else if (ses && (ses.camIdx === 3 || ses.camIdx === 6)) {
      // CAM 2A y CAM 4A (pasillos al frente): profundidad oscura controlada
      setNieblaJugador(jugador, luzOn ? "fnaf1:cam_pasillo_luz_fog" : "fnaf1:cam_pasillo_fog", forzar);
    } else if (luzOn) {
      setNieblaJugador(jugador, "fnaf1:cam_luz_fog", forzar);
    } else {
      setNieblaJugador(jugador, "fnaf1:cam_fog", forzar);
    }
    return;
  }
  if (estado.modoLuz === "dia") {
    setNieblaJugador(jugador, "fnaf1:dia_fog", forzar);
    return;
  }
  // En la oficina de noche mantenemos `fnaf1:horror_fog` estable (7.5..18.0b) sin cambiar niebla al pulsar LIGHT!
  setNieblaJugador(jugador, "fnaf1:horror_fog", forzar);
}

function actualizarNieblaTodos(forzar = true) {
  for (const p of world.getPlayers()) {
    actualizarNieblaJugador(p, forzar);
  }
}

function limpiarLucesResidualesDia(dim = getDimOficina()) {
  if (!dim || !estado.origen) return false;
  let completo = true;
  const ambSet = new Set(
    (MAPA_FNAF1.lucesAmbiente ?? []).map((l) => `${l.x},${l.y},${l.z}`)
  );
  const puntos = [
    { x: 19, y: 3, z: 49 },
    { x: 20, y: 3, z: 48 },
  ];
  for (const lista of LUZ_POR_CAMARA) {
    for (const rel of lista) puntos.push(rel);
  }
  for (const lado of ["izq", "der"]) {
    for (const rel of MAPA_FNAF1.puertas[lado]?.luzPasillo ?? []) puntos.push(rel);
  }
  for (const rel of puntos) {
    if (ambSet.has(`${rel.x},${rel.y},${rel.z}`)) continue;
    try {
      const b = dim.getBlock(absPos(rel));
      if (!b) { completo = false; continue; }
      if (b.typeId.startsWith("minecraft:light_block")) b.setType("minecraft:air");
    } catch { completo = false; }
  }
  return completo;
}

function aplicarModoLuz(modo, forzarNiebla = true) {
  estado.modoLuz = modo;
  const dim = getDimOficina();
  let completo = Boolean(dim && estado.origen);
  if (dim && MAPA_FNAF1.lucesAmbiente) {
    for (const l of MAPA_FNAF1.lucesAmbiente) {
      const p = absPos(l);
      const nivel = modo === "apagon" ? 0 : (modo === "noche" ? l.noche : l.dia);
      const blkId = nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air";
      try {
        const b = dim.getBlock(p);
        if (!b) { completo = false; }
        else if (b.typeId !== blkId && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
          b.setType(blkId);
        }
      } catch { completo = false; }
      // v5: la lámpara de tubo del techo (un bloque arriba de su luz) se prende y apaga con ella
      if (l.lampara) {
        try {
          const bl = dim.getBlock({ x: p.x, y: p.y + 1, z: p.z });
          const enc = nivel > 0 ? 1 : 0;
          if (!bl) { completo = false; }
          else {
            const esLampara = bl.typeId === "fnaf1:lampara_tubo" || bl.typeId === "fnaf1:lampara_colgante";
            if (esLampara && (bl.permutation.getState("fnaf1:encendida") ?? 1) !== enc) {
              bl.setPermutation(bl.permutation.withState("fnaf1:encendida", enc));
            }
          }
        } catch { completo = false; }
      }
    }
    if (MAPA_FNAF1.lamparaOficina) {
      try {
        const bl = dim.getBlock(absPos(MAPA_FNAF1.lamparaOficina));
        const enc = modo === "apagon" ? 0 : 1;
        if (!bl) { completo = false; }
        else if (bl.typeId === "fnaf1:lampara_oficina" && (bl.permutation.getState("fnaf1:encendida") ?? 1) !== enc) {
          bl.setPermutation(bl.permutation.withState("fnaf1:encendida", enc));
        }
      } catch { completo = false; }
    }
    // Pila de monitores CRT (entidad 3D `fnaf1:pila_monitores_ent` o bloque respaldo): mueren en el apagón
    if (!actualizarMonitorCRTBrillante(getCineCtx(), true)) completo = false;
    if (MAPA_FNAF1.pilaMonitores) {
      try {
        const bm = dim.getBlock(absPos(MAPA_FNAF1.pilaMonitores));
        const enc = modo === "apagon" ? 0 : 1;
        if (!bm) { completo = false; }
        else if (bm.typeId === "fnaf1:pila_monitores" && (bm.permutation.getState("fnaf1:encendida") ?? 1) !== enc) {
          bm.setPermutation(bm.permutation.withState("fnaf1:encendida", enc));
        }
      } catch { completo = false; }
    }
    if (modo === "apagon" || modo === "dia") {
      detenerAmbienteOficinaTodos();
    }
    if (!actualizarLucesExterior(dim, absPos, modo)) completo = false;
    if (!actualizarLucesEscenario(dim, absPos, modo)) completo = false;
    if (modo === "dia") {
      detenerSonidoGlobal("fnaf1.night_eerie");
      detenerSonidoGlobal("fnaf1.night_eerie_cam");
      detenerSonidoGlobal("fnaf1.circo_lejano");
      detenerSonidoGlobal("fnaf1.circo_lejano_cam");
      detenerSonidoGlobal("fnaf1.toreador_musicbox");
      detenerSonidoGlobal("fnaf1.luz_zumbido");
      detenerSonidoGlobal("fnaf1.luz_zumbido_cam");
      try { dim.runCommand("time set 6000"); } catch {}
      try { dim.runCommand("gamerule doDaylightCycle false"); } catch {}
      try { dim.runCommand("gamerule doWeatherCycle false"); } catch {}
      try { dim.runCommand("weather clear"); } catch {}
    } else if (modo === "noche" || modo === "apagon") {
      detenerMusicaDiaTodos();
      try { dim.runCommand("time set midnight"); } catch {}
      try { dim.runCommand("gamerule doDaylightCycle false"); } catch {}
      try { dim.runCommand("gamerule doWeatherCycle false"); } catch {}
      try { dim.runCommand("weather clear"); } catch {}
    }
  }
  if (!actualizarVeloOscuridad(true)) completo = false;
  if (!actualizarRelojYPanelOficina(true)) completo = false;
  actualizarNieblaTodos(forzarNiebla);
  return completo;
}

// ── CORTINA ANIMADA DE PIRATE COVE (4 FASES PARA FOXY!) ──────
const NOMBRES_FASE_CORTINA = [
  "Fase 0 · Cerrada",
  "Fase 1 · Asomándose por la rendija",
  "Fase 2 · Medio abierta (listo para salir)",
  "Fase 3 · Abierta total — IT'S ME",
];

function setFaseCortina(fase, jugadorAviso = null, silencioso = false) {
  const dim = getDimOficina();
  if (!dim || !MAPA_FNAF1.cortinaPirate) return false;
  const f = ((fase % 4) + 4) % 4;
  estado.faseCortina = f;

  const cPos = absPos(MAPA_FNAF1.cortinaPirate);
  const blkRef = MAPA_FNAF1.cartelPirate ? absPos(MAPA_FNAF1.cartelPirate) : { x: Math.floor(cPos.x), y: Math.floor(cPos.y), z: Math.floor(cPos.z) };
  if (!bloqueDisponible(dim, blkRef)) return false;

  let ent = null;
  try {
    const ents = dim.getEntities({ type: "fnaf1:cortina_pirate", location: cPos, maxDistance: 3.0 });
    ent = ents[0] ?? null;
    for (let i = 1; i < ents.length; i++) {
      if (valida(ents[i])) ents[i].remove();
    }
  } catch {}
  if (!ent || !valida(ent)) {
    try {
      ent = dim.spawnEntity("fnaf1:cortina_pirate", cPos);
      ent.setRotation({ x: 0, y: MAPA_FNAF1.cortinaPirate.dir * 90 });
      ent.setProperty("fnaf1:dir", MAPA_FNAF1.cortinaPirate.dir);
    } catch { return false; }
  }
  if (ent && valida(ent)) {
    try { ent.setProperty("fnaf1:fase", f); } catch { return false; }
  }

  // En Fase 3 (vacía), el cartel cambia a "IT'S ME"!
  if (MAPA_FNAF1.cartelPirate) {
    try {
      const b = dim.getBlock(absPos(MAPA_FNAF1.cartelPirate));
      if (!b) return false;
      if (b.typeId === "fnaf1:cartel_pirate") {
        b.setPermutation(b.permutation.withState("fnaf1:itsme", f === 3 ? 1 : 0));
      }
    } catch { return false; }
  }

  if (!silencioso) {
    sonido(dim, "use.cloth", cPos, { volume: 1.0, pitch: 0.75 + f * 0.12 });
  }
  if (jugadorAviso) {
    jugadorAviso.onScreenDisplay.setActionBar(`§5[Pirate Cove] §f${NOMBRES_FASE_CORTINA[f]}`);
  }
  return true;
}

// ── SENTARSE EN CUALQUIER SILLA (FIESTA Y OFICINA) ───────────
const YAW_DE_CARDINAL = { south: 0, west: 90, north: 180, east: -90 };

function sentarEnSilla(jugador, bloque) {
  const dim = bloque.dimension;
  const pos = { x: bloque.location.x + 0.5, y: bloque.location.y, z: bloque.location.z + 0.5 };
  let yaw = 0;
  try {
    const c = String(bloque.permutation.getState("minecraft:cardinal_direction"));
    yaw = YAW_DE_CARDINAL[c] ?? 0;
  } catch {}

  system.run(() => {
    try {
      // No sacar a otro jugador si ya está sentado en esta silla!
      for (const e of dim.getEntities({ type: "fnaf1:asiento", location: pos, maxDistance: 0.7 })) {
        if (!valida(e)) continue;
        const riders = e.getComponent("minecraft:rideable")?.getRiders?.() ?? [];
        if (riders.some((r) => valida(r) && r.id !== jugador.id)) {
          sonidoJugador(jugador, "random.click", { volume: 0.4, pitch: 0.8 });
          return;
        }
        e.remove();
      }
      const seat = dim.spawnEntity("fnaf1:asiento", pos);
      seat.setRotation({ x: 0, y: yaw });
      const ride = seat.getComponent("minecraft:rideable");
      if (ride?.addRider) {
        ride.addRider(jugador);
      }
      sonido(dim, "use.cloth", pos, { volume: 0.6, pitch: 0.95 });
    } catch (e) {
      console.warn(`[FNAF 1] No pude sentar al jugador: ${e}`);
    }
  });
}

// Limpia asientos vacíos automáticamente cada 20 ticks (1s)
system.runInterval(() => {
  for (const p of world.getPlayers()) {
    try {
      for (const seat of p.dimension.getEntities({ type: "fnaf1:asiento", location: p.location, maxDistance: 32 })) {
        if (!valida(seat)) continue;
        const ride = seat.getComponent("minecraft:rideable");
        const riders = ride?.getRiders?.() ?? [];
        if (riders.length === 0) {
          seat.remove();
        }
      }
    } catch {}
  }
}, 20);

// ── MÚSICA Y AMBIENTE SONORO FNAF 1 (.ogg) ───────────────────
// Reloj de audio a prueba de PAUSA: acumula tiempo real solo mientras los ticks corren (si pausas el juego
// `dt > 450 ms`, NO suma el tiempo en pausa -> JAMÁS se duplican ni empalman los loops al despausar!).
let relojAudioMs = 0;
let ultimoWallAudioMs = Date.now();
function avanzarRelojAudio() {
  const ahora = Date.now();
  const dt = ahora - ultimoWallAudioMs;
  ultimoWallAudioMs = ahora;
  if (dt > 0 && dt <= 450) relojAudioMs += dt;
  else if (dt > 450) relojAudioMs += 100;
  return relojAudioMs;
}

// Música diurna nativa de Bedrock (`player.playMusic` con `loop: true` oficial de Mojang @minecraft/server 2.6.0):
//   • Loop 100% nativo en FMOD -> CERO retardo al repetir, CERO temporizador JS, IMPOSIBLE duplicar al pausar!
//   • 100% 2D (`is3D: false`) -> jamás se corta en cámaras ni al caminar por toda la pizzería.
const VOL_MUSICA_DIA = 0.56;
const musicaDiaActiva = new Set(); // player.id con `playMusic("fnaf1.day_lobby_music", { loop: true })` sonando

// Loops perpetuos nocturnos de la oficina por jugador usando la API oficial `SoundInstance` (@minecraft/server 2.11.0):
//   • `loopCount: -1` nativo en FMOD -> bucle circular sin cortes ni temporizadores JS!
//   • En oficina suena el canal 3D posicional (`min_distance: 9.5, max_distance: 56.0`) a 1.0 y el 2D `*_cam` en 0.0.
//   • Al entrar a cámaras conmuta en 0 ms con `setVolume()` (0 `stopsound`, 0 pausas, 0 colisión con la luz!):
//     el canal 3D pasa a 0.0 y el 2D UI `*_cam` (-11.7 dB físico = 50% volumen percibido fijo en las 11 cámaras!) sube al instante.
const FACTOR_VOL_CAMARA = 0.5;
const VOL_CAM_2D = 0.32; // -9.9 dB = 50% volumen percibido exacto para sonidos 2D UI (teléfono, eerie, circo)
const LOOPS_AMBIENTE_3D = ["fnaf1.ambience_office", "fnaf1.oficina_zumbido", "fnaf1.ventilacion_aire"];
const LOOPS_AMBIENTE_CAM = ["fnaf1.ambience_office_cam", "fnaf1.oficina_zumbido_cam", "fnaf1.ventilacion_aire_cam"];
const ATEN_OFICINA = {
  "fnaf1.ambience_office":  { min: 9.5, max: 56.0 },
  "fnaf1.oficina_zumbido":  { min: 9.5, max: 56.0 },
  "fnaf1.ventilacion_aire": { min: 9.5, max: 56.0 },
  "fnaf1.chispa":           { min: 1.0, max: 16.0 },
  "fnaf1.gota":             { min: 1.0, max: 12.0 },
  "fnaf1.tuberia":          { min: 2.0, max: 26.0 },
  "fnaf1.lampara_parpadeo": { min: 1.0, max: 16.0 },
  "fnaf1.luz_zumbido":      { min: 8.0, max: 24.0 },
  "fnaf1.puerta_cerrar":    { min: 8.0, max: 28.0 },
  "fnaf1.puerta_abrir":     { min: 8.0, max: 28.0 },
};
const ambienteOficinaPorJugador = new Map(); // player.id -> { enCam, fanOn, loops: Map<baseId, { baseId, inst3D, instCam }> }
const ambienteGlobalPorJugador = new Map();  // player.id -> { inst, baseVol, soundId }
let ambOficinaGen = 0;
let proxLuzZumbidoMs = 0;

function factorDistanciaCuerpo(p, pos, dMin, dMax) {
  let ojo = p.location;
  try { ojo = p.getHeadLocation(); } catch {}
  const dx = ojo.x - pos.x;
  const dy = ojo.y - pos.y;
  const dz = ojo.z - pos.z;
  const d = Math.hypot(dx, dy, dz);
  if (d > dMax) return 0;
  if (d <= dMin) return 1;
  return Math.max(dMin / dMax, dMin / d);
}

// Efectos de la oficina: fuera de cámaras suenan 3D posicional normal (varían por distancia a ese elemento);
// en cámaras suenan en 2D (`*_cam`, `is3D: false`, .ogg físico a -10.5 dB = 50% volumen percibido) escalados solo
// por tu distancia real en la oficina — JAMÁS varían según qué cámara estés mirando!
function sonidoOficina(dim, id, pos, opts = {}) {
  if (!dim || !pos) return;
  const vol = opts.volume ?? 1.0;
  const pitch = opts.pitch ?? 1.0;
  const aten = ATEN_OFICINA[id];
  const camId = aten ? `${id}_cam` : null;
  for (const p of world.getPlayers()) {
    if (!valida(p) || p.dimension.id !== dim.id || estaEnCuartoCustom(p.id)) continue;
    if (enCamaras.has(p.id)) {
      if (!camId) continue;
      const f = factorDistanciaCuerpo(p, pos, aten.min, aten.max);
      if (f <= 0) continue;
      // La reducción del 50% (-10.5/-12.4 dB) ya está grabada físicamente en `sounds/fnaf1/cam/*_cam.ogg` (`category: ui`, `is3D: false`)!
      // `p.playSound` sin `location` jamás sufre culling de 16 bloques cuando la cámara libre está en CAM 1A/1B/5/7!
      const volCam = Math.max(0.01, Math.min(1.0, vol * f));
      try {
        p.playSound(camId, { volume: volCam, pitch });
      } catch {}
    } else {
      try { p.playSound(id, { location: pos, volume: vol, pitch }); } catch {}
    }
  }
}

function detenerSonidoGlobal(soundId) {
  for (const p of world.getPlayers()) {
    try { if (typeof p.stopSound === "function") p.stopSound(soundId); } catch {}
    try { p.runCommand(`stopsound @s ${soundId}`); } catch {}
  }
}

function detenerParLoopOficina(par, p = null) {
  if (!par) return;
  let usoInst3D = false;
  let usoInstCam = false;
  if (typeof par.inst3D?.stop === "function") {
    try { par.inst3D.stop(); usoInst3D = true; } catch {}
  }
  if (typeof par.instCam?.stop === "function") {
    try { par.instCam.stop(); usoInstCam = true; } catch {}
  }
  par.inst3D = null;
  par.instCam = null;
  if (p && valida(p)) {
    if (!usoInst3D) {
      try { if (typeof p.stopSound === "function") p.stopSound(par.baseId); } catch {}
      try { p.runCommand(`stopsound @s ${par.baseId}`); } catch {}
    }
    if (!usoInstCam) {
      try { if (typeof p.stopSound === "function") p.stopSound(`${par.baseId}_cam`); } catch {}
      try { p.runCommand(`stopsound @s ${par.baseId}_cam`); } catch {}
    }
  }
}

function detenerAmbienteOficinaPorId(pid, p = null) {
  const st = ambienteOficinaPorJugador.get(pid);
  if (st?.loops) {
    for (const par of st.loops.values()) detenerParLoopOficina(par, p);
    st.loops.clear();
  }
  ambienteOficinaPorJugador.delete(pid);
  const g = ambienteGlobalPorJugador.get(pid);
  if (g) {
    try { g.inst?.stop?.(); } catch {}
    ambienteGlobalPorJugador.delete(pid);
  }
  if (p && valida(p)) {
    for (const id of [...LOOPS_AMBIENTE_3D, ...LOOPS_AMBIENTE_CAM]) {
      try { if (typeof p.stopSound === "function") p.stopSound(id); } catch {}
      try { p.runCommand(`stopsound @s ${id}`); } catch {}
    }
  }
}

function detenerAmbienteOficinaJugador(p) {
  if (!p) return;
  detenerAmbienteOficinaPorId(p.id, p);
}

function detenerAmbienteOficinaTodos() {
  ambOficinaGen++;
  for (const [pid, st] of ambienteOficinaPorJugador.entries()) {
    if (st?.loops) {
      for (const par of st.loops.values()) detenerParLoopOficina(par, null);
      st.loops.clear();
    }
  }
  ambienteOficinaPorJugador.clear();
  for (const g of ambienteGlobalPorJugador.values()) {
    try { g.inst?.stop?.(); } catch {}
  }
  ambienteGlobalPorJugador.clear();
  for (const id of [...LOOPS_AMBIENTE_3D, ...LOOPS_AMBIENTE_CAM]) {
    detenerSonidoGlobal(id);
  }
}

function crearParLoopOficina(p, baseId, centroOf, enCam) {
  const f = factorDistanciaCuerpo(p, centroOf, 9.5, 56.0);
  const vCam = Math.max(0.01, Math.min(1.0, f));
  let inst3D = null;
  let instCam = null;
  try {
    // 3D posicional en oficina con bucle infinito nativo (`loopCount: -1`); si arranca en cámaras se silencia al instante
    inst3D = p.playSound(baseId, { location: centroOf, volume: enCam ? 0.001 : 1.0, loopCount: -1 });
    if (enCam && typeof inst3D?.setVolume === "function") inst3D.setVolume(0.0);
  } catch {}
  try {
    // 2D UI (`category: "ui"`, `is3D: false`, -11.7 dB en *_cam.ogg) con bucle infinito nativo (`loopCount: -1`)
    instCam = p.playSound(`${baseId}_cam`, { volume: enCam ? vCam : 0.001, loopCount: -1 });
    if (!enCam && typeof instCam?.setVolume === "function") instCam.setVolume(0.0);
  } catch {}
  return { baseId, inst3D, instCam };
}

function aplicarModoParLoop(par, p, centroOf, enCam) {
  if (!par) return;
  const f = factorDistanciaCuerpo(p, centroOf, 9.5, 56.0);
  const vCam = Math.max(0.01, Math.min(1.0, f));
  if (enCam) {
    try { par.inst3D?.setVolume?.(0.0); } catch {}
    if (par.instCam && typeof par.instCam.setVolume === "function") {
      try { par.instCam.setVolume(f > 0.001 ? vCam : 0.0); } catch {}
    } else if (f > 0.001) {
      try { par.instCam = p.playSound(`${par.baseId}_cam`, { volume: vCam, loopCount: -1 }); } catch {}
    }
  } else {
    try { par.instCam?.setVolume?.(0.0); } catch {}
    if (par.inst3D && typeof par.inst3D.setVolume === "function") {
      try { par.inst3D.setVolume(1.0); } catch {}
    } else {
      try { par.inst3D = p.playSound(par.baseId, { location: centroOf, volume: 1.0, loopCount: -1 }); } catch {}
    }
  }
}

function actualizarAmbienteGlobalJugador(p) {
  if (!p) return;
  const g = ambienteGlobalPorJugador.get(p.id);
  if (!g?.inst || typeof g.inst.setVolume !== "function") return;
  const enCam = enCamaras.has(p.id);
  const vol = Math.max(0.01, Math.min(1.0, enCam ? g.baseVol * VOL_CAM_2D : g.baseVol));
  try { g.inst.setVolume(vol); } catch {}
}

function actualizarAmbienteOficina(forzarReinicio = false) {
  const debeSonar = Boolean(
    estado.origen &&
    estado.modoLuz !== "dia" &&
    !estado.apagon &&
    !hayCinematicaActiva()
  );
  if (!debeSonar) {
    if (ambienteOficinaPorJugador.size > 0) detenerAmbienteOficinaTodos();
    return;
  }

  const dim = getDimOficina();
  const centroOf = absPos({ x: 27.5, y: 2.2, z: 46.5 });
  if (!dim || !centroOf) return;

  if (forzarReinicio) {
    detenerAmbienteOficinaTodos();
    const genReinicio = ambOficinaGen;
    // Espera 6 ticks (300 ms) tras `stopsound` global: en Bedrock 1.26.65 1 tick no basta y `stopsound` alcanza a matar el `playSound` nuevo!
    system.runTimeout(() => {
      if (genReinicio === ambOficinaGen) actualizarAmbienteOficina(false);
    }, 6);
    return;
  }

  const fanOn = Boolean(estado.ventiladorOn);
  const activos = new Set();

  for (const p of world.getPlayers()) {
    activos.add(p.id);
    const enCustom = estaEnCuartoCustom(p.id);
    const enDim = p.dimension.id === dim.id;
    const enCam = enCamaras.has(p.id);
    const dx = p.location.x - centroOf.x;
    const dz = p.location.z - centroOf.z;
    const dist2 = dx * dx + dz * dz;
    const tenia = ambienteOficinaPorJugador.has(p.id);
    // Histéresis (entra <= 54b, sale > 60b; siempre dentro si está en cámaras)
    const dentro = enDim && !enCustom && (enCam || dist2 <= (tenia ? 3600 : 2916));

    if (!dentro) {
      if (tenia) detenerAmbienteOficinaJugador(p);
      continue;
    }

    let st = ambienteOficinaPorJugador.get(p.id);
    if (!st) {
      const loops = new Map();
      loops.set("fnaf1.oficina_zumbido", crearParLoopOficina(p, "fnaf1.oficina_zumbido", centroOf, enCam));
      if (fanOn) {
        loops.set("fnaf1.ambience_office", crearParLoopOficina(p, "fnaf1.ambience_office", centroOf, enCam));
        loops.set("fnaf1.ventilacion_aire", crearParLoopOficina(p, "fnaf1.ventilacion_aire", centroOf, enCam));
      }
      ambienteOficinaPorJugador.set(p.id, { enCam, fanOn, loops });
      actualizarAmbienteGlobalJugador(p);
      continue;
    }

    // Cambio INSTANTÁNEO (0 ms!) oficina <-> cámaras vía `SoundInstance.setVolume()` — cero `stopsound`, cero pausas!
    if (st.enCam !== enCam) {
      st.enCam = enCam;
      for (const par of st.loops.values()) {
        aplicarModoParLoop(par, p, centroOf, enCam);
      }
      actualizarAmbienteGlobalJugador(p);
    }

    if (st.fanOn !== fanOn) {
      st.fanOn = fanOn;
      if (!fanOn) {
        detenerParLoopOficina(st.loops.get("fnaf1.ambience_office"), p);
        detenerParLoopOficina(st.loops.get("fnaf1.ventilacion_aire"), p);
        st.loops.delete("fnaf1.ambience_office");
        st.loops.delete("fnaf1.ventilacion_aire");
      } else {
        if (!st.loops.has("fnaf1.ambience_office")) {
          st.loops.set("fnaf1.ambience_office", crearParLoopOficina(p, "fnaf1.ambience_office", centroOf, enCam));
        }
        if (!st.loops.has("fnaf1.ventilacion_aire")) {
          st.loops.set("fnaf1.ventilacion_aire", crearParLoopOficina(p, "fnaf1.ventilacion_aire", centroOf, enCam));
        }
      }
    }
  }

  for (const pid of [...ambienteOficinaPorJugador.keys()]) {
    if (!activos.has(pid)) detenerAmbienteOficinaPorId(pid, null);
  }
}

function reproducirSonidoGlobal(soundId, vol = 1.0, soloEnPizzeria = true) {
  const dim = getDimOficina();
  const centro = estado.origen ? absPos(MAPA_FNAF1.spawnJugador) : null;
  const esAmbiente2D = soundId === "fnaf1.night_eerie" || soundId === "fnaf1.circo_lejano";
  for (const p of world.getPlayers()) {
    if (!valida(p) || estaEnCuartoCustom(p.id)) continue;
    const enCam = enCamaras.has(p.id);
    if (soloEnPizzeria && centro) {
      if (dim && p.dimension.id !== dim.id) continue;
      const dx = p.location.x - centro.x;
      const dz = p.location.z - centro.z;
      if (dx * dx + dz * dz > 6400 && !enCam) continue;
    }
    const volNum = Math.max(0.01, Math.min(1.0, enCam ? vol * VOL_CAM_2D : vol));
    if (esAmbiente2D) {
      const prev = ambienteGlobalPorJugador.get(p.id);
      if (prev?.inst) { try { prev.inst.stop(); } catch {} }
      try {
        const inst = p.playSound(soundId, { volume: volNum });
        ambienteGlobalPorJugador.set(p.id, { inst, baseVol: vol, soundId });
      } catch {}
    } else {
      try { p.playSound(soundId, { volume: volNum }); } catch {}
    }
  }
}

function detenerMusicaDiaJugador(p) {
  musicaDiaActiva.delete(p.id);
  try { p.stopMusic(); } catch {}
  try { p.runCommand("stopsound @s fnaf1.day_lobby_music"); } catch {}
}

function detenerMusicaDiaTodos() {
  musicaDiaActiva.clear();
  for (const p of world.getPlayers()) {
    if (!estaEnCuartoCustom(p.id)) {
      try { p.stopMusic(); } catch {}
    }
    try { p.runCommand("stopsound @s fnaf1.day_lobby_music"); } catch {}
  }
}

function detenerMusicaFnaf(incluirAmbiente = true) {
  if (incluirAmbiente) detenerAmbienteOficinaTodos();
  detenerSonidoGlobal("fnaf1.night_eerie");
  detenerSonidoGlobal("fnaf1.night_eerie_cam");
  detenerSonidoGlobal("fnaf1.circo_lejano");
  detenerSonidoGlobal("fnaf1.circo_lejano_cam");
  detenerSonidoGlobal("fnaf1.toreador_musicbox");
  detenerSonidoGlobal("fnaf1.toreador_cocina");
  detenerSonidoGlobal("fnaf1.cocina_ollas");
  detenerSonidoGlobal("fnaf1.foxy_canto");
  detenerSonidoGlobal("fnaf1.foxy_corrida");
  detenerSonidoGlobal("fnaf1.luz_zumbido");
  detenerSonidoGlobal("fnaf1.luz_zumbido_cam");
  detenerSonidoGlobal("fnaf1.paso_luz");
  detenerSonidoGlobal("fnaf1.paso_luz_rapido");
  detenerMusicaDiaTodos();
}

function actualizarMusicaDia(forzarReinicio = false) {
  const debeSonar = Boolean(
    estado.origen &&
    estado.modoLuz === "dia" &&
    !estado.nocheActiva &&
    !estado.apagon &&
    !hayCinematicaActiva()
  );
  if (!debeSonar) {
    if (musicaDiaActiva.size > 0) detenerMusicaDiaTodos();
    return;
  }

  const dim = getDimOficina();
  const centro = absPos(MAPA_FNAF1.spawnJugador);
  if (!dim || !centro) return;

  const activos = new Set();

  for (const p of world.getPlayers()) {
    activos.add(p.id);
    const dx = p.location.x - centro.x;
    const dz = p.location.z - centro.z;
    const dist2 = dx * dx + dz * dz;
    const enCustom = estaEnCuartoCustom(p.id);
    const enDim = p.dimension.id === dim.id;
    const tenia = musicaDiaActiva.has(p.id);
    // Histéresis de radio (entra a <= 80b, sale a > 86b): cubre pizzería completa + estacionamiento exterior!
    const dentro = enDim && !enCustom && (enCamaras.has(p.id) || dist2 <= (tenia ? 7396 : 6400));

    if (!dentro) {
      if (tenia) {
        if (!enCustom) detenerMusicaDiaJugador(p);
        else musicaDiaActiva.delete(p.id);
      }
      continue;
    }

    // API nativa de Mojang (`Player.playMusic` con `loop: true`):
    // FMOD repite la pista en bucle continuo sin saltos ni duplicación al pausar!
    if (forzarReinicio || !tenia) {
      try {
        p.playMusic("fnaf1.day_lobby_music", {
          volume: VOL_MUSICA_DIA,
          fade: 0.25,
          loop: true,
        });
        musicaDiaActiva.add(p.id);
      } catch {}
    }
  }

  for (const pid of musicaDiaActiva) {
    if (!activos.has(pid)) musicaDiaActiva.delete(pid);
  }
}

function iniciarMusicaDia() {
  if (!estado.origen || estado.nocheActiva || estado.apagon || hayCinematicaActiva()) return;
  detenerAmbienteOficinaTodos();
  detenerSonidoGlobal("fnaf1.night_eerie");
  detenerSonidoGlobal("fnaf1.night_eerie_cam");
  detenerSonidoGlobal("fnaf1.circo_lejano");
  detenerSonidoGlobal("fnaf1.circo_lejano_cam");
  actualizarMusicaDia(true);
}

// ── VENTILADOR GIRATORIO ─────────────────────────────────────
function setVentilador(encendido) {
  estado.ventiladorOn = encendido;
  const dim = getDimOficina();
  let ok = false;
  if (dim && estado.origen) {
    const pos = absPos(MAPA_FNAF1.ventilador);
    if (bloqueDisponible(dim, { x: Math.floor(pos.x), y: Math.floor(pos.y), z: Math.floor(pos.z) })) {
      try {
        const fans = dim.getEntities({ type: "fnaf1:ventilador", location: pos, maxDistance: 2.5 });
        for (const f of fans) {
          if (valida(f)) f.setProperty("fnaf1:encendido", encendido);
        }
        ok = true;
      } catch {}
    }
  }
  actualizarAmbienteOficina(false);
  return ok;
}

// ── SISTEMA DE 11 CÁMARAS FLUIDO (EASE NATIVO 60+ FPS) + INTERFAZ VISUAL CCTV FNAF 1 ──
const CAM_TOKENS = [
  ["1a", "1A"], ["1b", "1B"], ["1c", "1C"],
  ["2a", "2A"], ["2b", "2B"], ["3",  "3"],
  ["4a", "4A"], ["4b", "4B"], ["5",  "5"],
  ["6",  "6"],  ["7",  "7"],
];

function bloqueoCamarasActivo() {
  return hayCinematicaActiva() || hayJumpscareActivo() || estado.apagon;
}

function iniciarPaneoSuave(jugador, cam, dir) {
  if (!estado.origen || cam.audioOnly || bloqueoCamarasActivo() || !enCamaras.has(jugador.id)) return;
  const ses = enCamaras.get(jugador.id);
  const pos = absPos(cam.pos);
  const targetYaw = cam.yaw + dir * cam.pan;
  if (ses) {
    ses.yawDesde = ses.yawHacia ?? (cam.yaw - cam.pan * 0.65);
    ses.yawHacia = targetYaw;
    ses.yawInicioTick = system.currentTick;
  }
  try {
    // Interpolación nativa en C++ de Bedrock (3.6s suave in_out_sine -> 60-144 FPS sin tirones!)
    jugador.runCommand(
      `camera @s set minecraft:free ease 3.6 in_out_sine pos ${pos.x.toFixed(2)} ${pos.y.toFixed(2)} ${pos.z.toFixed(2)} rot ${cam.pitch.toFixed(1)} ${targetYaw.toFixed(1)}`
    );
  } catch {}
}

function yawActualCamara(ses, cam) {
  if (!ses || ses.yawHacia === undefined) return cam.yaw;
  const y0 = ses.yawDesde ?? cam.yaw;
  const y1 = ses.yawHacia;
  const dt = Math.max(0, system.currentTick - (ses.yawInicioTick ?? system.currentTick));
  const u = Math.min(1, dt / 72); // 3.6s = 72 ticks ease in_out_sine
  const ease = 0.5 - 0.5 * Math.cos(Math.PI * u);
  return y0 + (y1 - y0) * ease;
}

// Partícula 3D de estática TV muy transparente (alpha 0.075, 18 FPS) colocada a 0.085b frente al lente:
// se ve EN VIVO dentro del mundo 3D aunque el ActionFormData siga abierto (sin depender de clics ni luz!).
const ultimoStaticLenteCam = new Map(); // camIdx -> último tick de spawn (evita doble opacidad en multiplayer o mismo tick)

function spawnStaticLenteCamara(dim, ses, cam, camIdx) {
  if (!dim || !estado.origen || !cam || cam.audioOnly) return;
  const ahora = system.currentTick;
  if (ahora - (ultimoStaticLenteCam.get(camIdx) ?? -99) < 4) return;
  ultimoStaticLenteCam.set(camIdx, ahora);
  const yawDeg = yawActualCamara(ses, cam);
  const yr = (yawDeg * Math.PI) / 180;
  const pr = (cam.pitch * Math.PI) / 180;
  const fx = -Math.sin(yr) * Math.cos(pr);
  const fy = -Math.sin(pr);
  const fz = Math.cos(yr) * Math.cos(pr);
  // 0.135b supera el near-clip plane de RenderDragon en celular (0.075..0.10b) sin chocar con techos (>=0.22b)!
  const dist = 0.135;
  const loc = absPos({
    x: cam.pos.x + fx * dist,
    y: cam.pos.y + fy * dist,
    z: cam.pos.z + fz * dist,
  });
  try { dim.spawnParticle("fnaf1:cam_static", loc); } catch {}
}

// Reproduce sonidos de cámara anclados al lente de la cámara activa (0 bloques del oyente libre):
// evita que sonidos 3D como `fnaf1.boton_error`, `random.click` o `random.fizz` se silencien en cámaras lejanas (>14 bloques)!
function sonidoEnCamara(jugador, id, opts = {}) {
  let finalOpts = opts;
  if (!opts.location && estado.origen) {
    const ses = enCamaras.get(jugador?.id);
    const cam = ses ? MAPA_FNAF1.camaras[ses.camIdx] : null;
    if (cam?.pos) {
      finalOpts = { ...opts, location: absPos(cam.pos) };
    }
  }
  try { jugador.playSound(id, finalOpts); } catch {}
}

const VOL_CIERRE_INTERFERENCIA = 1.0;

function iniciarSonidoInterferenciaCamara(jugador, sesion, volumenCierre = VOL_CIERRE_INTERFERENCIA) {
  if (!jugador || !valida(jugador) || !sesion) return;
  const cam = MAPA_FNAF1.camaras[sesion.camIdx];
  if (!cam || cam.audioOnly) return;
  if (sesion.camIdxInterferencia !== null && sesion.camIdxInterferencia !== sesion.camIdx) {
    detenerSonidoInterferenciaCamara(jugador, sesion);
  }
  if (sesion.volumenCierreInterferencia !== null) {
    if (volumenCierre > sesion.volumenCierreInterferencia) {
      sesion.volumenCierreInterferencia = volumenCierre;
    }
    return;
  }
  sesion.volumenCierreInterferencia = volumenCierre;
  sesion.camIdxInterferencia = sesion.camIdx;
  // Dispara la estática original (`fnaf1.cam_estatica_2`) UNA sola vez al arrancar la interferencia (anclada a `cam.pos`
  // para que suene igual en cámaras lejanas como CAM 1A/1B/5/7), dejando el espacio silencioso hasta el siseo final!
  const opts = { volume: 1.0 };
  if (cam?.pos && estado.origen) {
    opts.location = absPos(cam.pos);
  }
  try {
    const inst = jugador.playSound("fnaf1.cam_estatica_2", opts);
    sesion.instInterferenciaCam = inst && typeof inst.stop === "function" ? inst : null;
  } catch {
    sesion.instInterferenciaCam = null;
  }
}

function detenerSonidoInterferenciaCamara(jugador, sesion) {
  if (!sesion) return;
  const inst = sesion.instInterferenciaCam ?? null;
  const estabaActiva = sesion.volumenCierreInterferencia !== null || inst !== null;
  if (!estabaActiva) return;
  sesion.volumenCierreInterferencia = null;
  sesion.camIdxInterferencia = null;
  sesion.instInterferenciaCam = null;
  let usoInst = false;
  if (typeof inst?.stop === "function") {
    try { inst.stop(); usoInst = true; } catch {}
  }
  if (!usoInst && jugador && valida(jugador)) {
    try { if (typeof jugador.stopSound === "function") jugador.stopSound("fnaf1.cam_estatica_2"); } catch {}
    try { jugador.runCommand("stopsound @s fnaf1.cam_estatica_2"); } catch {}
  }
}

function reproducirCierreInterferenciaCamara(jugador, cam, volume = VOL_CIERRE_INTERFERENCIA) {
  if (!jugador || !valida(jugador)) return;
  const opts = { volume: Math.max(0.05, Math.min(1.0, volume)), pitch: 1.85 };
  // `random.fizz` es un sonido 3D vanilla (bloque): colocarlo en `cam.pos` (0 bloques del oyente de la cámara libre)
  // evita la atenuación de 20-35 bloques contra la oficina y hace que suene a volumen fuerte normal en TODAS las cámaras!
  if (cam?.pos && estado.origen) {
    opts.location = absPos(cam.pos);
  }
  sonidoEnCamara(jugador, "random.fizz", opts);
}

function notificarInterferenciaCamara(camIdx, esFoxy = false) {
  if (camIdx === undefined || camIdx === null) return;
  const dur = esFoxy ? 14 : 18; // ~0.7s..0.9s mínimo de pulso vivo (más todo lo que dure hayMovimientoEnCamara)
  const ahora = system.currentTick;
  const expira = ahora + dur;
  interferenciaCam.set(camIdx, Math.max(interferenciaCam.get(camIdx) ?? 0, expira));
  if (bloqueoCamarasActivo()) return;
  // Si alguien tenía encendida la luz de esta cámara, cortarla al instante al empezar la distorsión de movimiento!
  if (hayLuzActivaEnCamara(camIdx)) {
    apagarLuzCamaraEnCam(camIdx, false);
  }
  const cam = MAPA_FNAF1.camaras[camIdx];
  const dim = getDimOficina();
  let yaSpawneoLente = false;
  for (const p of world.getPlayers()) {
    const ses = enCamaras.get(p.id);
    if (!ses || ses.camIdx !== camIdx) continue;
    if (!cam?.audioOnly && (animAbriendoCam.has(p.id) || ses.cambiandoCam)) {
      ses.habiaInterferenciaAlCambiar = true;
    }
    if (!cam?.audioOnly && !animAbriendoCam.has(p.id) && !ses.cambiandoCam && ses.camEnPantalla === camIdx) {
      iniciarSonidoInterferenciaCamara(p, ses, VOL_CIERRE_INTERFERENCIA);
    }
    // Disparo inmediato de estática 3D frente al lente (0 ticks de retraso, 100% en vivo con menú abierto!)
    if (!cam?.audioOnly && !yaSpawneoLente && !animAbriendoCam.has(p.id) && !ses.cambiandoCam) {
      yaSpawneoLente = true;
      spawnStaticLenteCamara(dim, ses, cam, camIdx);
    }
  }
}

function aplicarVistaCamara(jugador, camIdx, conFade = true) {
  if (!estado.origen || bloqueoCamarasActivo()) return;
  const sesActual = enCamaras.get(jugador.id);
  if (!sesActual) return;
  const cam = MAPA_FNAF1.camaras[camIdx];
  if (!cam) return;

  if (cam.audioOnly) {
    // CAM 6 apunta dentro de una cabina negra sellada + niebla cam6_fog (0.0..0.25):
    // incluso si el jugador spamea el botón de CAM 6, JAMÁS se ve ni un microsegundo de la cocina!
    const pos = absPos(cam.pos);
    try { jugador.removeEffect("night_vision"); } catch {}
    actualizarNieblaJugador(jugador);
    try {
      jugador.runCommand(
        `camera @s set minecraft:free pos ${pos.x.toFixed(2)} ${pos.y.toFixed(2)} ${pos.z.toFixed(2)} rot 85.0 0.0`
      );
      sesActual.camEnPantalla = camIdx;
      sesActual.cambiandoCam = false;
    } catch {}
    return;
  }

  const pos = absPos(cam.pos);
  const startYaw = cam.yaw - cam.pan * 0.65;
  sesActual.yawDesde = startYaw;
  sesActual.yawHacia = startYaw;
  sesActual.yawInicioTick = system.currentTick;
  actualizarNieblaJugador(jugador);
  try {
    // SIN fade plano oscuro: la transición ahora la hace el destello real de estática TV en JSON UI!
    jugador.runCommand(
      `camera @s set minecraft:free pos ${pos.x.toFixed(2)} ${pos.y.toFixed(2)} ${pos.z.toFixed(2)} rot ${cam.pitch.toFixed(1)} ${startYaw.toFixed(1)}`
    );
    sesActual.camEnPantalla = camIdx;
    sesActual.cambiandoCam = false;
    const habiaAlCambiar = Boolean(sesActual.habiaInterferenciaAlCambiar);
    sesActual.habiaInterferenciaAlCambiar = false;
    if (hayInterferenciaEnCamara(camIdx)) {
      iniciarSonidoInterferenciaCamara(jugador, sesActual, VOL_CIERRE_INTERFERENCIA);
      if (hayLuzActivaEnCamara(camIdx)) apagarLuzCamaraEnCam(camIdx, false);
      spawnStaticLenteCamara(getDimOficina(), sesActual, cam, camIdx);
    } else if (habiaAlCambiar) {
      // Si la distorsión justo terminó durante los ~4 ticks del cambio de cámara, no perder el siseo final de cierre!
      reproducirCierreInterferenciaCamara(jugador, cam, VOL_CIERRE_INTERFERENCIA);
      try { jugador.runCommand("camera @s fade time 0.02 0.05 0.14 color 165 170 165"); } catch {}
    }
    system.runTimeout(() => {
      const ses = enCamaras.get(jugador.id);
      if (!bloqueoCamarasActivo() && valida(jugador) && ses === sesActual && ses.camIdx === camIdx) {
        iniciarPaneoSuave(jugador, cam, 1);
      }
    }, 1);
  } catch {}
}

// ── LINTERNA / FOCO REAL DENTRO DE LAS CÁMARAS (POR JUGADOR EN MULTIPLAYER) ──
function hayInterferenciaEnCamara(camIdx) {
  if (camIdx === undefined || camIdx === null) return false;
  const cam = MAPA_FNAF1.camaras[camIdx];
  if (!cam || cam.audioOnly) return false;
  return hayMovimientoEnCamara(camIdx) || (interferenciaCam.get(camIdx) ?? 0) > system.currentTick;
}

function hayLuzActivaEnCamara(camIdx) {
  const ahora = system.currentTick;
  for (const lz of lucesCamaraActivas.values()) {
    if (lz.camIdx === camIdx && lz.expiraTick > ahora) return true;
  }
  return false;
}

// Luz de cámara en UNA sola operación nativa (`dim.fillBlocks` + `ListBlockVolume`) en vez de 1-3 `setType` sueltos:
// cada bloque de luz escrito por separado hace que el cliente recalcule la luz y rehaga por separado la malla de los
// 2-6 trozos de 16x16x16 que alcanza (el tironcito al picarle a la luz de la cámara). Es el mismo cambio que ya le quitó
// el tirón al velo de oscuridad y lo que pide la guía oficial de rendimiento de Mojang ("Single Tick Spikes").
// Mismos bloques, mismo nivel, mismo tick: solo cambia CÓMO se escriben. Si algo falla, se escribe como antes.
const ListBlockVolumeNativo = servidorMC.ListBlockVolume;
const permsLuzCam = new Map(); // blkId -> BlockPermutation

function permLuzCam(blkId) {
  let perm = permsLuzCam.get(blkId);
  if (!perm) {
    perm = BlockPermutation.resolve(blkId);
    permsLuzCam.set(blkId, perm);
  }
  return perm;
}

// porTipo: Map<blkId, Vector3[]> con posiciones absolutas. Solo toca aire o bloques de luz (nunca lámparas ni muros).
function escribirLuzCam(dim, porTipo) {
  for (const [blkId, posiciones] of porTipo) {
    const pendientes = [];
    for (const p of posiciones) {
      if (!p) continue;
      try {
        const b = dim.getBlock(p);
        if (b && b.typeId !== blkId && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
          pendientes.push(p);
        }
      } catch {}
    }
    if (pendientes.length === 0) continue;
    if (ListBlockVolumeNativo && typeof dim.fillBlocks === "function") {
      try {
        dim.fillBlocks(new ListBlockVolumeNativo(pendientes), permLuzCam(blkId));
      } catch {}
    }
    // Respaldo: lo que no haya quedado (API distinta, chunk sin cargar...) se escribe bloque por bloque como antes
    for (const p of pendientes) {
      try {
        const b = dim.getBlock(p);
        if (b && b.typeId !== blkId && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
          b.setType(blkId);
        }
      } catch {}
    }
  }
}

function setBloquesLuzCam(camIdx, nivel) {
  const dim = getDimOficina();
  const puntos = LUZ_POR_CAMARA[camIdx] ?? [];
  if (!dim || puntos.length === 0) return;
  const blkId = nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air";
  escribirLuzCam(dim, new Map([[blkId, puntos.map((rel) => absPos(rel))]]));
}

function restaurarBloquesLuzCam(camIdx, silencioso = false) {
  if (hayLuzActivaEnCamara(camIdx)) return;
  // Un solo cambio por bloque directo a su nivel final (sin borrar a air y reescribir en el mismo tick),
  // y todos los puntos de la cámara juntos en una sola operación nativa por nivel final (ver `escribirLuzCam`)
  const dim = getDimOficina();
  const puntos = LUZ_POR_CAMARA[camIdx] ?? [];
  if (dim && puntos.length > 0) {
    const porTipo = new Map();
    for (const rel of puntos) {
      const amb = MAPA_FNAF1.lucesAmbiente?.find((l) => l.x === rel.x && l.y === rel.y && l.z === rel.z);
      const nivel = amb ? (estado.modoLuz === "apagon" ? 0 : (estado.modoLuz === "noche" ? amb.noche : amb.dia)) : 0;
      const blkId = nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air";
      if (!porTipo.has(blkId)) porTipo.set(blkId, []);
      porTipo.get(blkId).push(absPos(rel));
    }
    escribirLuzCam(dim, porTipo);
  }
  for (const p of world.getPlayers()) {
    const ses = enCamaras.get(p.id);
    if (ses && ses.camIdx === camIdx) {
      actualizarNieblaJugador(p);
      if (!silencioso) {
        sonidoEnCamara(p, "random.click", { volume: 0.45, pitch: 0.72 });
      }
    }
  }
}

function apagarLuzCamaraJugador(jugadorOId, silencioso = false) {
  const pid = typeof jugadorOId === "string" ? jugadorOId : jugadorOId?.id;
  if (!pid) return;
  const prev = lucesCamaraActivas.get(pid);
  if (!prev) return;
  lucesCamaraActivas.delete(pid);
  restaurarBloquesLuzCam(prev.camIdx, silencioso);
}

function apagarLuzCamaraEnCam(camIdx, silencioso = false) {
  let borro = false;
  for (const [pid, lz] of [...lucesCamaraActivas.entries()]) {
    if (lz.camIdx === camIdx) {
      lucesCamaraActivas.delete(pid);
      borro = true;
    }
  }
  if (borro) restaurarBloquesLuzCam(camIdx, silencioso);
}

function apagarLuzCamara(silencioso = false) {
  if (lucesCamaraActivas.size === 0) return;
  const cams = new Set();
  for (const lz of lucesCamaraActivas.values()) cams.add(lz.camIdx);
  lucesCamaraActivas.clear();
  for (const cIdx of cams) restaurarBloquesLuzCam(cIdx, silencioso);
}

function activarLuzCamara(jugador) {
  const ses = enCamaras.get(jugador.id);
  if (!ses || !estado.origen) return;
  const cam = MAPA_FNAF1.camaras[ses.camIdx];

  // Sin energía / apagón o en CAM 6 (deshabilitada): suena el error clásico de botón bloqueado!
  if (sinEnergiaOficina() || cam.audioOnly) {
    apagarLuzCamaraJugador(jugador, true);
    sonidoEnCamara(jugador, "fnaf1.boton_error", { volume: 1.0, pitch: 1.0 });
    system.run(() => {
      if (valida(jugador) && enCamaras.get(jugador.id) === ses) abrirMenuCamaras(jugador, null, 0, true);
    });
    return;
  }

  // Mientras haya distorsión de movimiento en esta cámara NO se puede alumbrar -> suena error de botón bloqueado!
  if (hayInterferenciaEnCamara(ses.camIdx)) {
    apagarLuzCamaraJugador(jugador, true);
    sonidoEnCamara(jugador, "fnaf1.boton_error", { volume: 1.0, pitch: 1.0 });
    system.run(() => {
      if (valida(jugador) && enCamaras.get(jugador.id) === ses) abrirMenuCamaras(jugador, null, 0, true);
    });
    return;
  }

  // Toggle ON / OFF de la luz real expansiva (`minecraft:light_block_15` + niebla de luz)
  const previa = lucesCamaraActivas.get(jugador.id);
  if (previa && previa.camIdx === ses.camIdx) {
    apagarLuzCamaraJugador(jugador, true);
    actualizarNieblaJugador(jugador);
    system.run(() => {
      if (valida(jugador) && enCamaras.get(jugador.id) === ses) abrirMenuCamaras(jugador, null, 0, true);
    });
    return;
  }

  // Apagar luz previa de este jugador si estaba en otra cámara
  if (previa && previa.camIdx !== ses.camIdx) {
    apagarLuzCamaraJugador(jugador, true);
  }

  // Se queda ENCENDIDA de forma continua hasta que vuelvas a hacer clic, haya distorsión, cambies cámara o bajes monitor!
  lucesCamaraActivas.set(jugador.id, { camIdx: ses.camIdx, expiraTick: Number.MAX_SAFE_INTEGER });
  setBloquesLuzCam(ses.camIdx, 15);
  for (const p of world.getPlayers()) {
    const s2 = enCamaras.get(p.id);
    if (s2 && s2.camIdx === ses.camIdx) actualizarNieblaJugador(p);
  }

  // Reabrir UI ligera en el siguiente tick sin estática (`sinFlash = true`) -> 0 UserBusy y 0 flash de Frame 0!
  system.run(() => {
    if (valida(jugador) && enCamaras.get(jugador.id) === ses) abrirMenuCamaras(jugador, null, 0, true);
  });
}

// ── TELÉFONO DE PHONE GUY (AUDIO .OGG + SUBTÍTULOS 3D DE LA VOZ QUE NACEN DEL AURICULAR) ──
// v9.1: cada palabra brota del teléfono JUSTO cuando se pronuncia (tiempos medidos sobre el .ogg con
// tools/fnaf1_subtitulos_sync.py): sus letras nacen invisibles en el auricular, crecen y suben en curva con un
// rebote leve hasta su lugar del renglón; al cerrar la frase todas caen en cascada (gravedad, giro y desvanecido).
// Cada letra es una partícula `fnaf1:letra_voz` (transparencia real, 60+ FPS en el cliente, siempre de frente a
// la cámara). El cartel del teléfono (timbre / fin de llamada / "Continuar Noche") se mantiene como antes.
// El tiempo se mide con el reloj real (Date.now) para que un bajón de TPS no desfase el texto de la voz.
const SUB_PREROLL = 3;       // ticks: la frase se maqueta un poco antes de la primera palabra
const SUB_SOSTEN = 9;        // ticks: la frase completa se sostiene 0.45 s tras la última sílaba antes de caer
const PROP_SUB_DESFASE = "fnaf1:sub_desfase_ms";
const PROP_SUB_TAM = "fnaf1:sub_tam";
let subDesfaseMs = 100;      // compensación del arranque del audio en streaming (/scriptevent fnaf1:subs <ms>)
let vozEscala = 1.0;         // tamaño de las letras (/scriptevent fnaf1:subs_tam <0.5..2.5>)

const VOZ_TEXEL = 0.0095;          // bloques por texel del atlas (mayúscula ≈ 0.13 bloques)
const VOZ_RENGLON = 0.24;          // separación entre renglones (bloques)
const VOZ_ALTURA = 0.34;           // renglón inferior justo encima del teléfono, con un margen corto (bloques)
const VOZ_COLS = 20;               // caracteres por renglón antes de partir la frase (hasta 3 renglones)
const VOZ_CORRIMIENTO = 0;         // el bloque queda centrado exactamente sobre el teléfono
const VOZ_CASCADA = 0.028;         // retraso entre letras de una misma palabra al nacer (s)
const VOZ_CASCADA_CAIDA = 0.012;   // retraso entre letras de la frase al caer (s)
const VOZ_PARED_Z = 42.2;          // las letras nunca se meten en la pared frontal (Z relativo)

// Corte en 1, 2 o 3 renglones EQUILIBRADOS (el renglón más largo queda lo más corto posible):
// así el bloque de texto nunca se sale del encuadre desde la silla del guardia.
function partirEnRenglones(tokens, maxCols = VOZ_COLS) {
  const largo = (a, b) => {
    let n = 0;
    for (let i = a; i < b; i++) n += tokens[i].length + (i > a ? 1 : 0);
    return n;
  };
  const n = tokens.length;
  if (n < 2 || largo(0, n) <= maxCols) return [[0, n]];
  let dos = [[0, 1], [1, n]];
  let m2 = Infinity;
  for (let k = 1; k < n; k++) {
    const m = Math.max(largo(0, k), largo(k, n));
    if (m < m2) {
      m2 = m;
      dos = [[0, k], [k, n]];
    }
  }
  if (m2 <= maxCols * 1.2 || n < 3) return dos;
  let tres = dos;
  let m3 = m2;
  for (let i = 1; i < n - 1; i++) {
    for (let j = i + 1; j < n; j++) {
      const m = Math.max(largo(0, i), largo(i, j), largo(j, n));
      if (m < m3) {
        m3 = m;
        tres = [[0, i], [i, j], [j, n]];
      }
    }
  }
  return tres;
}

function prepararFrasesLlamada(guion) {
  const frases = [];
  for (const l of guion.lineas) {
    if (l.esTimbre) continue;
    let pals = Array.isArray(l.palabras) && l.palabras.length > 0 ? l.palabras : null;
    if (!pals) {
      const ws = String(l.texto).split(" ");
      const span = Math.max(4, l.finTick - l.inicioTick - 5);
      pals = ws.map((w, i) => [l.inicioTick + (i / ws.length) * span, w]);
    }
    const tokens = pals.map((p) => String(p[1]));
    const ticks = pals.map((p) => Number(p[0]));
    frases.push({
      ini: Number(l.vozIni ?? ticks[0] ?? l.inicioTick),
      fin: Number(l.vozFin ?? Math.max(ticks[ticks.length - 1] + 4, l.finTick - 5)),
      ticks,
      tokens,
    });
  }
  return frases;
}

// Boca del auricular: de aquí nacen las letras
function bocaTelefono() {
  const t = MAPA_FNAF1.telefono ?? { x: 29, y: 2, z: 43 };
  return { x: t.x + 0.5, y: t.y + 0.32, z: t.z + 0.5 };
}

function anchoTextoVoz(txt) {
  let w = 0;
  for (const ch of txt) w += FUENTE_VOZ.glifos[ch]?.[1] ?? FUENTE_VOZ.espacio;
  return w;
}

const VOZ_MAX_LETRAS_ENT = 15;
const entidadesVozActivas = []; // { ent, muereMs, conservar }

function purgarEntidadesVozExpiradas() {
  const ahora = Date.now();
  for (let i = entidadesVozActivas.length - 1; i >= 0; i--) {
    const rec = entidadesVozActivas[i];
    if (!valida(rec.ent)) {
      entidadesVozActivas.splice(i, 1);
    } else if (ahora >= rec.muereMs) {
      try { rec.ent.remove(); } catch {}
      entidadesVozActivas.splice(i, 1);
    }
  }
}

function limpiarEntidadesVozTelefono(conservarFinales = false) {
  const dim = getDimOficina();
  const conservadas = new Set();
  for (let i = entidadesVozActivas.length - 1; i >= 0; i--) {
    const rec = entidadesVozActivas[i];
    if (conservarFinales && rec.conservar && valida(rec.ent)) {
      conservadas.add(rec.ent.id);
      continue;
    }
    try { if (valida(rec.ent)) rec.ent.remove(); } catch {}
    entidadesVozActivas.splice(i, 1);
  }
  if (!dim || !estado.origen) return;
  try {
    const boca = absPos(bocaTelefono());
    for (const e of dim.getEntities({ type: "fnaf1:voz_palabra", location: boca, maxDistance: 6 })) {
      if (valida(e) && !conservadas.has(e.id)) e.remove();
    }
  } catch {}
}

// Posición final de cada palabra de la frase (sobre el teléfono, 1 a 3 renglones equilibrados).
// Las entidades `fnaf1:voz_palabra` rotan EN VIVO a 60-144 FPS hacia la cámara (`q.rotation_to_camera(1)`),
// así que jamás se quedan congeladas en un ángulo viejo ni se aplastan al moverte por la oficina!
function maquetarFraseVoz(frase) {
  const renglones = partirEnRenglones(frase.tokens, VOZ_COLS);
  const n = renglones.length;
  const palabras = frase.tokens.map(() => null);
  let gi = 0;
  renglones.forEach(([a, b], r) => {
    let total = 0;
    for (let i = a; i < b; i++) total += anchoTextoVoz(frase.tokens[i]) + (i > a ? FUENTE_VOZ.espacio : 0);
    let cursor = -total / 2;
    const y = VOZ_ALTURA + (n - 1 - r) * VOZ_RENGLON * vozEscala;
    for (let i = a; i < b; i++) {
      if (i > a) cursor += FUENTE_VOZ.espacio;
      const lat0 = cursor;
      const gi0 = gi;
      const letras = [];
      for (const ch of frase.tokens[i]) {
        const g = FUENTE_VOZ.glifos[ch];
        const avance = g ? g[1] : FUENTE_VOZ.espacio;
        if (g) {
          letras.push({ idx: g[0], adv: avance, gi });
          gi++;
        }
        cursor += avance;
      }
      if (letras.length > 0) {
        palabras[i] = { lat0, y, gi0, letras };
      }
    }
  });
  return { palabras, letras: gi };
}

// Empaqueta hasta 15 glifos en una entidad `fnaf1:voz_palabra` (rota en vivo a 60-144 FPS hacia el jugador).
// Si un bloque supera 15 caracteres, se divide automáticamente en fragmentos contiguos con el mismo pivote.
function spawnPalabraVozEnt(dim, bocaAbs, letras, lat0Texels, yBloques, o = {}) {
  if (!dim || !bocaAbs || !letras || letras.length === 0) return;
  const esc = Math.max(0.25, Math.min(3.0, Number(o.esc ?? vozEscala)));
  const yPx = Math.max(0, Math.min(64, yBloques * 16));
  const modo = Math.max(0, Math.min(3, Math.trunc(o.modo ?? 0)));
  const vida = Math.max(0.1, Math.min(30, Number(o.vida ?? 2.0)));
  const t0 = Math.max(0, Math.min(600, Number(o.t0 ?? 0)));
  const conservar = Boolean(o.conservar);
  let curLat = lat0Texels;
  let offsetIdx = 0;

  while (offsetIdx < letras.length) {
    const chunk = letras.slice(offsetIdx, offsetIdx + VOZ_MAX_LETRAS_ENT);
    const tcChunk = Math.max(0, Math.min(30, Number(o.tc ?? 1.0) + offsetIdx * VOZ_CASCADA_CAIDA));
    const baseG = FUENTE_VOZ.baseGlifo ?? 160;
    const gp = [0, 0, 0, 0, 0];
    const wp = [0, 0, 0];
    let anchoChunk = 0;
    for (let j = 0; j < chunk.length; j++) {
      const gIdx = Math.max(0, Math.min(baseG - 1, Math.trunc(chunk[j].idx)));
      const halfAdv = Math.max(0, Math.min(15, Math.round((chunk[j].adv ?? 12) / 2)));
      gp[Math.floor(j / 3)] += gIdx * Math.pow(baseG, j % 3);
      wp[Math.floor(j / 5)] += halfAdv * Math.pow(16, j % 5);
      anchoChunk += halfAdv * 2;
    }
    try {
      const ent = dim.spawnEntity("fnaf1:voz_palabra", bocaAbs);
      for (let i = 0; i < 5; i++) ent.setProperty(`fnaf1:g${i}`, gp[i]);
      for (let i = 0; i < 3; i++) ent.setProperty(`fnaf1:w${i}`, wp[i]);
      ent.setProperty("fnaf1:lat0", Math.max(-500, Math.min(500, curLat)));
      ent.setProperty("fnaf1:y", yPx);
      ent.setProperty("fnaf1:tc", tcChunk);
      ent.setProperty("fnaf1:esc", esc);
      ent.setProperty("fnaf1:modo", modo);
      ent.setProperty("fnaf1:vida", vida);
      ent.setProperty("fnaf1:t0", t0);
      ent.setProperty("fnaf1:seed", Math.random() * 360);
      // `fnaf1:n` al final: permanece 100% invisible hasta que todas las demás propiedades estén listas!
      ent.setProperty("fnaf1:n", chunk.length);
      entidadesVozActivas.push({ ent, muereMs: Date.now() + (vida + 0.35) * 1000, conservar });
    } catch {}
    curLat += anchoChunk;
    offsetIdx += chunk.length;
  }
}

// Lanza la palabra k como entidad 3D viva que brota del auricular y rota suavemente hacia el jugador a 60-144 FPS
function lanzarPalabraVoz(voz, k, tAhora) {
  const dim = getDimOficina();
  const pal = voz.palabras[k];
  if (!dim || !estado.origen || !pal) return;
  const boca = absPos(bocaTelefono());
  const minTc = FUENTE_VOZ.subida + 0.12 + Math.max(0, pal.letras.length - 1) * VOZ_CASCADA;
  const tc = Math.max(minTc, (voz.caida - tAhora) / 20 + pal.gi0 * VOZ_CASCADA_CAIDA);
  const vida = tc + Math.max(0, pal.letras.length - 1) * VOZ_CASCADA_CAIDA + FUENTE_VOZ.caida + 0.15;
  spawnPalabraVozEnt(dim, boca, pal.letras, pal.lat0, pal.y, {
    tc,
    vida,
    modo: 0,
  });
}

// Textos del teléfono (timbre / colgado / fin de llamada) con las MISMAS letras 3D vivas que rotan hacia ti a 60-144 FPS.
function lanzarTextoFijoVoz(texto, o) {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return;
  const bocaAbs = absPos(bocaTelefono());
  const y = o.y ?? VOZ_ALTURA;
  const tokens = String(texto).split(" ");
  let total = 0;
  for (let i = 0; i < tokens.length; i++) total += anchoTextoVoz(tokens[i]) + (i > 0 ? FUENTE_VOZ.espacio : 0);
  let cursor = -total / 2;
  const modo = o.modo ?? (o.pulso ? 1 : 3);
  const varMap = FUENTE_VOZ.variantes?.[String(modo)] ?? null;
  const vida = Math.max(0.2, Number(o.vida ?? 1.2));
  const salida = Number(o.salida ?? 0.35);
  const tc = Math.max(0, vida - salida);
  for (let i = 0; i < tokens.length; i++) {
    if (i > 0) cursor += FUENTE_VOZ.espacio;
    const lat0 = cursor;
    const letras = [];
    for (const ch of tokens[i]) {
      const g = FUENTE_VOZ.glifos[ch];
      const avance = g ? g[1] : FUENTE_VOZ.espacio;
      if (g) letras.push({ idx: varMap?.[ch] ?? g[0], adv: avance });
      cursor += avance;
    }
    if (letras.length > 0) {
      spawnPalabraVozEnt(dim, bocaAbs, letras, lat0, y, {
        tc,
        vida,
        modo,
        t0: o.t0 ?? 0,
        conservar: Boolean(o.conservar),
      });
    }
  }
}

// Altura justo encima del renglón más alto de la frase actual (para no encimar textos)
function alturaSobreFraseVoz() {
  let top = VOZ_ALTURA;
  for (const p of llamadaActiva?.voz?.palabras ?? []) if (p) top = Math.max(top, p.y);
  return top + VOZ_RENGLON * vozEscala;
}

// ¿Siguen palabras de la voz en el aire? (hasta que termina su caída en cascada)
function letrasVozEnElAire(t) {
  const voz = llamadaActiva?.voz;
  if (!voz) return false;
  return t < voz.caida + (FUENTE_VOZ.caida + voz.letras * VOZ_CASCADA_CAIDA) * 20;
}

// Al colgar tú: limpia al instante el timbre/frase anterior y muestra "☎ Llamada colgada" rotando vivo hacia ti!
function textoColgarVoz() {
  if (!llamadaActiva) return;
  limpiarEntidadesVozTelefono(false);
  lanzarTextoFijoVoz("☎ Llamada colgada", {
    vida: 1.3, salida: 0.45, modo: 2, conservar: true,
  });
}

function limpiarEntidadesTextoTelefono() {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return;
  try {
    const pos = absPos(posTextoTelefono());
    for (const e of dim.getEntities({ type: "fnaf1:texto_telefono", location: pos, maxDistance: 6 })) {
      if (valida(e)) e.remove();
    }
  } catch {}
}

let llamadaGen = 0;

function detenerInstanciaTelefono(p, st, fallbackId = null) {
  let usoInst = false;
  if (typeof st?.inst?.stop === "function") {
    try { st.inst.stop(); usoInst = true; } catch {}
  }
  if (st) st.inst = null;
  const snd = st?.soundId || fallbackId;
  if (!usoInst && p && valida(p) && snd) {
    try { if (typeof p.stopSound === "function") p.stopSound(snd); } catch {}
    try { p.runCommand(`stopsound @s ${snd}`); } catch {}
  }
}

// Control nativo de la llamada usando `SoundInstance` oficial de Mojang (@minecraft/server 2.11.0):
//   • Una sola pista continua `phone_n1..6` (`category: "ui"`, `is3D: false`, `stream: true`), 0 tramos cortados!
//   • Al subir o bajar cámaras cambia el volumen EN VIVO en 0 ms con `inst.setVolume(0.32 | 1.0)`:
//     cero reinicios, cero sílabas duplicadas, cero pausas y cero colisiones con `stopsound`!
function actualizarAudioTelefonoJugador(p, forzarInicio = false) {
  if (!llamadaActiva || !llamadaActiva.audioIniciado || !valida(p) || estaEnCuartoCustom(p.id)) return;
  const dOf = getDimOficina();
  if (dOf && p.dimension.id !== dOf.id) return;
  const enCam = enCamaras.has(p.id);
  const centroTel = estado.origen ? absPos({ x: 27.5, y: 2.2, z: 46.5 }) : null;
  if (centroTel && !enCam) {
    const dx = p.location.x - centroTel.x;
    const dz = p.location.z - centroTel.z;
    if (dx * dx + dz * dz > 6400) return;
  }

  const snd = llamadaActiva.guion.sonido;
  const tMs = Math.max(0, llamadaActiva.tMs);
  const mapAud = llamadaActiva.audioPorJugador;
  const st = mapAud.get(p.id);

  if (forzarInicio || !st) {
    if (st) detenerInstanciaTelefono(p, st, snd);
    const volIni = enCam ? VOL_CAM_2D : 1.0;
    let inst = null;
    try {
      inst = p.playSound(snd, { volume: volIni });
      if (!forzarInicio && tMs >= 250 && typeof inst?.seekTo === "function") {
        inst.seekTo(tMs / 1000);
      }
    } catch {}
    mapAud.set(p.id, { inst, enCam, soundId: snd });
    return;
  }

  if (st.enCam !== enCam) {
    st.enCam = enCam;
    if (st.inst && typeof st.inst.setVolume === "function") {
      try { st.inst.setVolume(enCam ? VOL_CAM_2D : 1.0); } catch {}
    }
  }
}

function sincronizarAudioTelefonoTick() {
  if (!llamadaActiva || !llamadaActiva.audioIniciado) return;
  for (const p of world.getPlayers()) {
    actualizarAudioTelefonoJugador(p, false);
  }
}

function detenerLlamadaTelefono(silencioso = false, conservarFinales = false) {
  llamadaGen++;
  const dim = getDimOficina();
  if (llamadaActiva) {
    const snd = llamadaActiva.guion?.sonido;
    const mapAud = llamadaActiva.audioPorJugador;
    for (const p of world.getPlayers()) {
      detenerInstanciaTelefono(p, mapAud?.get(p.id), snd);
    }
    if (mapAud) {
      for (const st of mapAud.values()) {
        try { st?.inst?.stop?.(); } catch {}
      }
      mapAud.clear();
    }
    llamadaActiva = null;
  }
  limpiarEntidadesTextoTelefono();
  limpiarEntidadesVozTelefono(!silencioso || conservarFinales);
  if (!silencioso && dim && estado.origen) {
    sonido(dim, "random.click", absPos(posTextoTelefono()), { volume: 0.85, pitch: 0.65 });
  }
}

function iniciarLlamadaTelefono(numNoche = 1) {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return;
  const clave = String(Math.max(1, Math.min(6, numNoche)));
  const guion = GUIONES_TELEFONO[clave];
  if (!guion) return;

  const mismoSonido = llamadaActiva?.guion?.sonido === guion.sonido;
  detenerLlamadaTelefono(true, false);
  const gen = ++llamadaGen;

  // Timbre, voz y fin se dibujan con letras 3D vivas (`fnaf1:voz_palabra`) que rotan a 60-144 FPS hacia el jugador!
  llamadaActiva = {
    gen,
    noche: Number(clave),
    tMs: 0,
    ultimoMs: Date.now(),
    guion,
    frases: prepararFrasesLlamada(guion),
    voz: null,
    timbreIniciado: false,
    finLanzado: false,
    audioIniciado: false,
    audioPorJugador: new Map(),
  };

  // Arranca una única instancia 2D (`SoundInstance`) continua y ajusta el volumen en vivo (0 ms) al subir/bajar cámaras!
  const lanzarAudio = () => {
    if (gen !== llamadaGen || !llamadaActiva) return;
    llamadaActiva.tMs = 0;
    llamadaActiva.ultimoMs = Date.now();
    llamadaActiva.audioIniciado = true;
    for (const p of world.getPlayers()) {
      actualizarAudioTelefonoJugador(p, true);
    }
  };
  if (mismoSonido) system.runTimeout(lanzarAudio, 6);
  else lanzarAudio();
}

// Tiempo transcurrido de la llamada en ticks (con decimales) medido con el reloj REAL:
// si el servidor va lento, el texto sigue pegado a la voz; si el juego estuvo en pausa (>1 s sin ticks), no salta.
function tiempoLlamadaTicks() {
  const ahora = Date.now();
  let dt = ahora - llamadaActiva.ultimoMs;
  llamadaActiva.ultimoMs = ahora;
  if (!(dt >= 0) || dt > 1000) dt = 50;
  llamadaActiva.tMs += dt;
  return (llamadaActiva.tMs - subDesfaseMs) / 50;
}

function actualizarSubtituloTelefono() {
  if (!llamadaActiva) return;
  const t = tiempoLlamadaTicks();
  if (t >= llamadaActiva.guion.duracionTicks) {
    detenerLlamadaTelefono(true, true);
    return;
  }
  sincronizarAudioTelefonoTick();

  const frases = llamadaActiva.frases;

  // Frase vigente = la última cuyo pre-roll ya empezó
  let idx = -1;
  for (let i = 0; i < frases.length; i++) {
    if (t >= frases[i].ini - SUB_PREROLL) idx = i;
    else break;
  }

  if (idx >= 0) {
    const f = frases[idx];
    let voz = llamadaActiva.voz;
    if (!voz || voz.idx !== idx) {
      // Nueva frase: se maqueta completa y se decide cuándo caerá (antes de que suba la siguiente)
      const sig = frases[idx + 1];
      let caida = f.fin + SUB_SOSTEN;
      if (sig) caida = Math.min(caida, sig.ini - 6);
      caida = Math.max(caida, f.ticks[f.ticks.length - 1] + 10);
      voz = { idx, caida, lanzadas: new Set(), ...maquetarFraseVoz(f) };
      llamadaActiva.voz = voz;
    }
    // Cada palabra brota del auricular exactamente cuando se pronuncia
    for (let k = 0; k < f.tokens.length; k++) {
      if (!voz.lanzadas.has(k) && f.ticks[k] <= t) {
        voz.lanzadas.add(k);
        lanzarPalabraVoz(voz, k, t);
      }
    }
  }

  // TIMBRE (antes de la voz): una sola emisión continua en dorado, latiendo, vibrando y rotando hacia ti a 60-144 FPS!
  // Al colgar se borra al instante sin necesidad de re-lanzar cada 0.5 s.
  const linTimbre = llamadaActiva.guion.lineas.find((l) => l.esTimbre);
  const finTimbre = Math.min(linTimbre ? linTimbre.finTick : 0, frases.length ? frases[0].ini - SUB_PREROLL : Infinity);
  if (idx < 0 && t < finTimbre && !llamadaActiva.timbreIniciado) {
    const vida = Math.max(0.25, (finTimbre - t) / 20);
    lanzarTextoFijoVoz("☎ ♪ Ring... Ring... ♪", {
      vida,
      salida: Math.min(0.22, vida * 0.4),
      modo: 1,
      t0: Math.max(0, t) / 20,
    });
    llamadaActiva.timbreIniciado = true;
  }

  // FIN DE LA LLAMADA: "Llamada finalizada..." en el mismo lugar, cuando ya cayeron las últimas palabras
  const remFin = llamadaActiva.guion.duracionTicks - t;
  if (!llamadaActiva.finLanzado && remFin <= 14 && (!letrasVozEnElAire(t) || remFin <= 3)) {
    llamadaActiva.finLanzado = true;
    lanzarTextoFijoVoz("☎ Llamada finalizada...", {
      vida: 1.0, salida: 0.35, modo: 3, conservar: true,
    });
  }
}

// alMostrar: callback que se ejecuta SOLO cuando el formulario realmente se abrió (estática ya en pantalla).
// sinFlash: si es true (al prender la luz de cámara), oculta el destello de estática!
function abrirMenuCamaras(jugador, alMostrar = null, intento = 0, sinFlash = false) {
  if (bloqueoCamarasActivo() || !enCamaras.has(jugador.id) || menuCamAbierto.has(jugador.id)) return;
  const ses = enCamaras.get(jugador.id);
  const cam = MAPA_FNAF1.camaras[ses.camIdx];
  menuCamAbierto.add(jugador.id);
  formCamDescartado.delete(jugador.id);
  ses.mostrandoMapa = true;
  jugador.onScreenDisplay.setActionBar("§r");

  const horaTxt = estado.hora === 0 ? "12 AM" : `${estado.hora} AM`;
  const pct = Math.ceil(estado.energia);
  const colE = pct > 40 ? "§a" : pct > 15 ? "§e" : "§c";
  const nocheLbl = estado.nocheNumero >= 7 ? "N7" : `N${estado.nocheNumero}`;
  // La estática visual de movimiento se dibuja 100% EN VIVO por `fnaf1:cam_static` frente al lente:
  // nunca se congela ni depende de reabrir el menú al hacer clic en la luz!
  const luzOn = hayLuzActivaEnCamara(ses.camIdx);

  // Marca positiva invisible '§w§r' SOLO cuando sinFlash=false (cambio de cámara / abrir monitor):
  // evita que `switch_static_flash` destelle en Frame 0 antes de hidratar `#form_text` al prender/apagar la luz!
  const tagFlash = sinFlash ? "" : "§w§r";
  const sufijoLuz = luzOn ? "\n§e☀ LUZ ON §8(clic izq: apagar)" : "";
  const sufijo = sufijoLuz;
  const cuerpo = (cam.audioOnly
    ? `§c§lCAM 6 · AUDIO ONLY\n§f${horaTxt} §7· ${nocheLbl} · ${colE}${pct}%`
    : `§l§f${cam.id} · ${cam.nombre.toUpperCase()}\n§f${horaTxt} §7· ${nocheLbl} · ${colE}${pct}%${sufijo}`) + tagFlash;

  // Título mágico 'fnaf1_cctv_ui' activa nuestra pantalla visual CCTV en RP/ui/server_form.json!
  const form = new ActionFormData()
    .title("fnaf1_cctv_ui")
    .body(cuerpo);

  // 11 botones posicionados sobre cada sala del mapa (ON = verde neón, OFF = gris oscuro)
  for (let i = 0; i < CAM_TOKENS.length; i++) {
    const [, label] = CAM_TOKENS[i];
    form.button(`FNAF_CAM_${label}_${i === ses.camIdx ? "ON" : "OFF"}`);
  }
  // Botón #11: barra ancha inferior "BAJAR MONITOR"
  form.button("FNAF_BAJAR");
  // Botón #12: área clicable de luz (EXCEPTO en CAM 6 deshabilitada -> ahí no se puede prender ni tocar nada!)
  if (!cam.audioOnly) {
    form.button("FNAF_LUZ_CAM");
  }

  // Cambio de cámara 3D programado 3 ticks (0.15s) después de abrir el form (garantiza que la estática 100% opaca de 0.20s
  // ya esté pintada en pantalla incluso en celulares lentos antes de teletransportar la cámara 3D!)
  let runCam = null;
  if (alMostrar) {
    runCam = system.runTimeout(() => {
      runCam = null;
      if (bloqueoCamarasActivo() || enCamaras.get(jugador.id) !== ses) return;
      alMostrar();
    }, 3);
  }

  form.show(jugador).then((res) => {
    menuCamAbierto.delete(jugador.id);
    const fueDescartado = formCamDescartado.delete(jugador.id);
    if (enCamaras.get(jugador.id) !== ses || bloqueoCamarasActivo() || fueDescartado) {
      if (runCam !== null) system.clearRun(runCam);
      // Si el form quedó abierto tras una cinemática/salida forzada y ya estamos libres en la oficina, re-sincronizar niebla
      if (valida(jugador) && !bloqueoCamarasActivo() && !enCamaras.has(jugador.id)) {
        actualizarNieblaJugador(jugador, true);
      }
      return;
    }
    if (!valida(jugador)) {
      if (runCam !== null) system.clearRun(runCam);
      return;
    }

    // UserBusy: el form NO se abrió -> cancelar el cambio de cámara pendiente y reintentar en 1 tick (50ms, ágil en celular!)
    if (res.canceled && res.cancelationReason === "UserBusy") {
      if (runCam !== null) { system.clearRun(runCam); runCam = null; }
      if (intento < 24) {
        system.runTimeout(() => {
          if (!bloqueoCamarasActivo() && valida(jugador) && enCamaras.get(jugador.id) === ses) {
            abrirMenuCamaras(jugador, alMostrar, intento + 1, sinFlash);
          }
        }, 1);
      } else {
        ses.mostrandoMapa = false;
        ses.cambiandoCam = false;
        if (!bloqueoCamarasActivo() && enCamaras.get(jugador.id) === ses) alMostrar?.();
      }
      return;
    }

    if (runCam !== null) {
      system.clearRun(runCam);
      runCam = null;
      // Solo aplicar la cámara pendiente si el jugador se queda en esta cámara (botón LUZ); si saltó a otra cámara, omitirla!
      if (
        alMostrar &&
        !res.canceled &&
        res.selection === CAM_TOKENS.length + 1 &&
        !bloqueoCamarasActivo() &&
        enCamaras.get(jugador.id) === ses
      ) {
        alMostrar();
      }
    }

    // Botón #12: Clic en pantalla de cámara o botón LUZ -> encender foco de cámara con sonido!
    if (!res.canceled && res.selection === CAM_TOKENS.length + 1) {
      activarLuzCamara(jugador);
      return;
    }

    // Clic en "BAJAR MONITOR" (#11) o tecla ESC -> bajar el monitor a la oficina!
    if (res.canceled || res.selection === undefined || res.selection === CAM_TOKENS.length) {
      salirDeCamaras(jugador);
      return;
    }

    seleccionarCamara(jugador, res.selection);
  }).catch(() => {
    menuCamAbierto.delete(jugador.id);
    formCamDescartado.delete(jugador.id);
    if (enCamaras.get(jugador.id) !== ses) return;
    ses.mostrandoMapa = false;
  });
}

function seleccionarCamara(jugador, nuevoIdx) {
  const sesion = enCamaras.get(jugador.id);
  if (!sesion) return;
  const total = MAPA_FNAF1.camaras.length;
  const idx = ((nuevoIdx % total) + total) % total;
  const cam = MAPA_FNAF1.camaras[idx];

  // Si vuelve a clickear CAM 6 estando ya en CAM 6 -> reabre overlay negro directo sin destellar (el botón nativo ya reproduce random.anvil_use a 0.75!)
  if (idx === sesion.camIdx && cam.audioOnly) {
    actualizarNieblaJugador(jugador);
    system.run(() => {
      if (valida(jugador) && enCamaras.get(jugador.id) === sesion) abrirMenuCamaras(jugador, null, 0, true);
    });
    return;
  }

  const prevIdx = sesion.camIdx;
  if (prevIdx !== idx) detenerSonidoInterferenciaCamara(jugador, sesion);
  apagarLuzCamaraJugador(jugador, true);
  if (prevIdx === 9 && idx !== 9) {
    try { jugador.runCommand("stopsound @s fnaf1.cocina_ollas"); } catch {}
    try { jugador.runCommand("stopsound @s fnaf1.toreador_cocina"); } catch {}
  }
  sesion.camIdx = idx;
  sesion.dir = 1;
  sesion.panTicks = 0;
  // Marca `cambiandoCam = true` para que la guardia de 2 ticks JAMÁS salte a la nueva cámara ANTES del flash de estática!
  sesion.cambiandoCam = !cam.audioOnly;
  sesion.habiaInterferenciaAlCambiar = !cam.audioOnly && hayInterferenciaEnCamara(idx);
  ultimaCamPorJugador.set(jugador.id, idx);

  // Actualizar velo oscuro SOLO si cambió desde/hacia una cámara de pasillo (2A=3, 2B=4, 4A=6, 4B=7)
  if (prevIdx === 3 || prevIdx === 4 || prevIdx === 6 || prevIdx === 7 || idx === 3 || idx === 4 || idx === 6 || idx === 7) {
    actualizarVeloOscuridad();
  }
  // Al entrar a CAM 6, activar niebla negra absoluta ANTES de mover la cámara!
  if (cam.audioOnly) {
    actualizarNieblaJugador(jugador);
    aplicarVistaCamara(jugador, idx, false);
  }

  // En cámaras normales: clic corto y seco; en CAM 6 el botón ya disparó `random.anvil_use` (vol 0.75) limpio!
  if (!cam.audioOnly) {
    sonidoEnCamara(jugador, "random.click", { volume: 0.55, pitch: 1.7 });
  }

  // Esperar 1 tick (`system.run`) antes de reabrir ActionFormData: en celular evita UserBusy y acelera muchísimo el cambio!
  // La cámara 3D + niebla cambian SOLO dentro del callback cuando la estática ya cubrió la pantalla!
  system.run(() => {
    const sNow = enCamaras.get(jugador.id);
    if (!valida(jugador) || sNow !== sesion || sNow.camIdx !== idx || bloqueoCamarasActivo()) return;
    abrirMenuCamaras(jugador, cam.audioOnly ? null : () => {
      const s = enCamaras.get(jugador.id);
      if (valida(jugador) && s && s.camIdx === idx) {
        aplicarVistaCamara(jugador, idx, false);
      }
    });
  });
}

const monitorAnimTimers = new Map(); // playerId -> number[]
const animAbriendoCam = new Set();   // playerId mientras sube el monitor

function limpiarAnimMonitor(jugador, borrarPantalla = true) {
  const pid = typeof jugador === "string" ? jugador : jugador?.id;
  if (!pid) return;
  const lista = monitorAnimTimers.get(pid);
  if (lista) {
    for (const id of lista) {
      try { system.clearRun(id); } catch {}
    }
    monitorAnimTimers.delete(pid);
  }
  animAbriendoCam.delete(pid);
  if (borrarPantalla && typeof jugador !== "string" && valida(jugador)) {
    try {
      jugador.onScreenDisplay.setTitle("§1§0§0 ", {
        subtitle: "",
        fadeInDuration: 0,
        stayDuration: 1,
        fadeOutDuration: 0,
      });
    } catch {}
  }
}

function reproducirAnimMonitor(jugador, subir, alLlegarArriba = null) {
  if (!valida(jugador)) return;
  limpiarAnimMonitor(jugador, false);
  // limpiarAnimMonitor borra la marca de "subiendo": se vuelve a poner aquí para que nadie enfoque la cámara
  // antes de que el monitor termine de subir (si no, a veces se veía la cámara un instante antes de la animación)
  if (subir) animAbriendoCam.add(jugador.id);

  try {
    jugador.runCommand(`playsound ${subir ? "fnaf1.monitor_up" : "fnaf1.monitor_down"} @s ~ ~ ~ 0.9 1.0 0.9`);
  } catch {}

  const cuadros = subir ? [1, 2, 3, 4, 5, 6] : [6, 5, 4, 3, 2, 1];
  const ids = [];

  const enviarCuadro = (f) => {
    if (!valida(jugador)) return;
    try {
      jugador.onScreenDisplay.setTitle(`§1§0§${f} `, {
        subtitle: "",
        fadeInDuration: 0,
        stayDuration: 5,
        fadeOutDuration: 0,
      });
    } catch {}
  };

  // Cuadro 0 inmediato en el tick actual!
  enviarCuadro(cuadros[0]);

  for (let i = 1; i < cuadros.length; i++) {
    const f = cuadros[i];
    const esUltimo = i === cuadros.length - 1;
    ids.push(system.runTimeout(() => {
      if (!valida(jugador)) return;
      enviarCuadro(f);
      if (esUltimo && alLlegarArriba) {
        animAbriendoCam.delete(jugador.id);
        alLlegarArriba();
      }
    }, i));
  }

  // Al tick siguiente (tick 6 = 0.30s): limpiar token invisible para ocultar los 6 cuadros 100%!
  ids.push(system.runTimeout(() => {
    monitorAnimTimers.delete(jugador.id);
    animAbriendoCam.delete(jugador.id);
    if (!valida(jugador)) return;
    try {
      jugador.onScreenDisplay.setTitle("§1§0§0 ", {
        subtitle: "",
        fadeInDuration: 0,
        stayDuration: 1,
        fadeOutDuration: 0,
      });
    } catch {}
  }, cuadros.length));

  monitorAnimTimers.set(jugador.id, ids);
}

// Oculta hotbar, vida, hambre, armadura, XP, mira y controles táctiles mientras el jugador está en cámaras
// (evita que parpadeen en el instante de prender/apagar la luz de cámara o cambiar de cámara sin afectar títulos HUD).
const HUD_ELEMENTOS_CAMARA = [
  HudElement?.Hotbar,
  HudElement?.Health,
  HudElement?.Hunger,
  HudElement?.Armor,
  HudElement?.AirBubbles,
  HudElement?.ProgressBar,
  HudElement?.Crosshair,
  HudElement?.ItemText,
  HudElement?.ToolTips,
  HudElement?.PaperDoll,
  HudElement?.StatusEffects,
  HudElement?.HorseHealth,
  HudElement?.TouchControls,
].filter((e) => e !== undefined);

function setHudCamaras(jugador, ocultar) {
  if (!valida(jugador)) return;
  try {
    jugador.onScreenDisplay.setHudVisibility(
      ocultar ? HudVisibility.Hide : HudVisibility.Reset,
      HUD_ELEMENTOS_CAMARA
    );
  } catch {
    try {
      jugador.runCommand(ocultar ? "hud @s hide all" : "hud @s reset all");
    } catch {}
  }
}

function entrarACamaras(jugador, enMesa = false, modoSinMenu = false) {
  if (hayCinematicaActiva() || hayJumpscareActivo()) return;
  if (!estado.origen) {
    jugador.sendMessage("§c[FNAF 1] §7Primero construye la pizzería con §f/scriptevent fnaf1:construir§7.");
    return;
  }
  if (estado.apagon || estado.modoLuz === "apagon") {
    sonidoJugador(jugador, "fnaf1.boton_error", { volume: 0.95, pitch: 1.0 });
    jugador.onScreenDisplay.setActionBar("§c[SIN ENERGÍA — MONITOR APAGADO]");
    return;
  }
  if (animAbriendoCam.has(jugador.id)) return;
  if (enCamaras.has(jugador.id)) {
    const s = enCamaras.get(jugador.id);
    if (s && !s.cambiandoCam && s.camEnPantalla !== s.camIdx) aplicarVistaCamara(jugador, s.camIdx, false);
    if (!modoSinMenu) abrirMenuCamaras(jugador, null, 0, true);
    return;
  }

  // Subir el monitor hace desaparecer a Golden Freddy de la oficina (mecánica oficial FNAF 1!)
  notificarSubirMonitor(getCineCtx());

  // Mantener intactas las luces de puerta/pasillo al abrir cámaras (evita conflictos en cooperativo;
  // al jugador que mira cámaras solo se le silencian los loops 3D locales de luz/pasos en la oficina).
  if (estado.luces.izq || estado.luces.der) {
    detenerPasosLuzJugador(jugador);
    try { jugador.runCommand("stopsound @s fnaf1.luz_zumbido"); } catch {}
  }

  // Recuerda tu última cámara vista como en el FNAF 1 original!
  const camInicial = ultimaCamPorJugador.get(jugador.id) ?? 0;
  const sesNueva = {
    camIdx: camInicial,
    dir: 1,
    panTicks: 0,
    mostrandoMapa: !modoSinMenu,
    camEnPantalla: null,
    volumenCierreInterferencia: null,
    camIdxInterferencia: null,
    instInterferenciaCam: null,
    habiaInterferenciaAlCambiar: hayInterferenciaEnCamara(camInicial),
    enMesa: Boolean(enMesa),
    animVistoPor: new Set(),
  };
  enCamaras.set(jugador.id, sesNueva);
  setHudCamaras(jugador, true);
  iniciarAnimCamaraJugador(jugador);
  actualizarAmbienteOficina(false); // Atenúa al instante (0 ms) abanico, balastro y aire al entrar a cámaras
  actualizarAudioTelefonoJugador(jugador, false); // Atenúa al instante (0 ms) la llamada al 50% sin reiniciar!
  jugador.onScreenDisplay.setActionBar("§r");
  animAbriendoCam.add(jugador.id);

  // Animación cuadro a cuadro 3D (6 cuadros = 0.25s) subiendo el monitor sobre la oficina!
  reproducirAnimMonitor(jugador, true, () => {
    const s = enCamaras.get(jugador.id);
    if (!valida(jugador) || s !== sesNueva || bloqueoCamarasActivo()) return;
    actualizarVeloOscuridad();
    if (modoSinMenu) {
      aplicarVistaCamara(jugador, s.camIdx, false);
      return;
    }
    const esCam6 = Boolean(MAPA_FNAF1.camaras[s.camIdx]?.audioOnly);
    if (esCam6) {
      actualizarNieblaJugador(jugador);
      aplicarVistaCamara(jugador, s.camIdx, false);
      abrirMenuCamaras(jugador, null, 0, false);
      system.runTimeout(() => {
        if (valida(jugador) && enCamaras.get(jugador.id)?.camIdx === s.camIdx) {
          sonidoEnCamara(jugador, "random.anvil_use", { volume: 0.60, pitch: 1.4 });
        }
      }, 1);
    } else {
      s.cambiandoCam = true;
      abrirMenuCamaras(jugador, () => {
        const cur = enCamaras.get(jugador.id);
        if (valida(jugador) && cur === sesNueva) {
          aplicarVistaCamara(jugador, cur.camIdx, false);
        }
      }, 0, false);
    }
  });
}

function salirDeCamaras(jugador, sinAnim = false) {
  limpiarAnimMonitor(jugador, sinAnim);
  const sesAnterior = enCamaras.get(jugador.id) ?? null;
  const estaba = Boolean(sesAnterior);
  if (sesAnterior) detenerSonidoInterferenciaCamara(jugador, sesAnterior);
  enCamaras.delete(jugador.id);
  if (menuCamAbierto.has(jugador.id)) {
    // Bedrock no expone closeForm(): marcamos el form vigente como descartado para ignorar su respuesta al cerrarse
    formCamDescartado.add(jugador.id);
  }
  if (!estaba) {
    setHudCamaras(jugador, false);
    return;
  }
  setHudCamaras(jugador, false);
  detenerAnimCamaraJugador(jugador);
  for (const s of ["fnaf1.paso_metal", "fnaf1.paso_metal_rapido", "fnaf1.cocina_ollas", "fnaf1.toreador_cocina", "fnaf1.cam_estatica", "fnaf1.cam_estatica_2", "fnaf1.luz_zumbido_cam"]) {
    try { jugador.runCommand(`stopsound @s ${s}`); } catch {}
  }
  apagarLuzCamaraJugador(jugador, true);
  notificarCerrarCamara(); // Bloqueo oficial de Foxy al bajar el monitor!
  try { jugador.removeEffect("night_vision"); } catch {}
  actualizarVeloOscuridad();
  actualizarNieblaJugador(jugador);
  // ¡CERO pantalla gris (`camera fade`)! Restaura PRIMERO la cámara/oyente 3D a la oficina y luego los loops 3D!
  try { jugador.runCommand("camera @s clear"); } catch {}
  actualizarAmbienteOficina(false);
  actualizarAudioTelefonoJugador(jugador, false); // Devuelve al instante (0 ms) la llamada al 100% sin reiniciar!
  if (!sinAnim) {
    reproducirAnimMonitor(jugador, false);
    // Al bajar el monitor manualmente: tirada real 1..100 de easter eggs + aparición de Golden Freddy si salió en CAM 2B!
    notificarBajarMonitor(getCineCtx());
  } else {
    sonidoJugador(jugador, "random.click", { volume: 0.85, pitch: 0.9 });
  }
}

// ── EVENTO DE APAGÓN (0% ENERGÍA) ────────────────────────────
function activarApagon() {
  if (estado.apagon) return;
  cancelarReconciliacionDia();
  estado.apagon = true;
  estado.energia = 0;
  guardarTurnoActivo(true, estado.nocheNumero, false);

  const dim = getDimOficina();
  sacarTodosDeCuartoCustom(getCustomCtx(), true);
  for (const p of world.getPlayers()) {
    if (!valida(p)) continue;
    if (enCamaras.has(p.id)) salirDeCamaras(p, true);
    if (dim && p.dimension.id !== dim.id) continue;
    sonidoJugador(p, "beacon.deactivate", { volume: 1.0, pitch: 0.55 });
    p.onScreenDisplay.setTitle("§4§l0% ENERGÍA", {
      subtitle: "§8Las puertas se abren en la oscuridad...",
      fadeInDuration: 5,
      stayDuration: 55,
      fadeOutDuration: 15,
    });
  }

  limpiarGoldenFreddy(getCineCtx());
  setPuerta("izq", false, false);
  setPuerta("der", false, false);
  setLuzPasillo("izq", false, true);
  setLuzPasillo("der", false, true);
  setVentilador(false);
  detenerMusicaFnaf(true);
  detenerLlamadaTelefono(true);
  apagarLuzCamara(true);
  aplicarModoLuz("apagon");
  actualizarTelefonoBrillante(true);
  actualizarMonitorCRTBrillante(getCineCtx(), true);
  actualizarArchivadorCustom(getCustomCtx(), true);
  actualizarRelojYPanelOficina(true);
  iniciarSecuenciaApagonFreddy(getAnimCtx());
}

// ── MENÚ CUSTOM NIGHT (NOCHE 7 + SECRETO OFICIAL 1-9-8-7!) ──
function abrirMenuCustomNight(jugador) {
  if (!jugador || hayCinematicaActiva()) return;
  if (!estado.origen) {
    jugador.sendMessage("§c[FNAF 1] §7Construye la pizzería primero con §f/scriptevent fnaf1:construir§7.");
    return;
  }
  const form = new ModalFormData()
    .title("§c§lFNAF 1 · CUSTOM NIGHT (NOCHE 7)")
    .slider("§6Freddy Fazbear (IA 0–20)", 0, 20, { valueStep: 1, defaultValue: 20 })
    .slider("§5Bonnie el Conejo (IA 0–20)", 0, 20, { valueStep: 1, defaultValue: 20 })
    .slider("§eChica (IA 0–20)", 0, 20, { valueStep: 1, defaultValue: 20 })
    .slider("§cFoxy el Pirata (IA 0–20)", 0, 20, { valueStep: 1, defaultValue: 20 });

  form.show(jugador).then((res) => {
    if (res.canceled || !res.formValues) return;
    if (estado.nocheActiva || estado.apagon || hayCinematicaActiva()) return;
    const [fr, bo, ch, fo] = res.formValues.map((v) => Math.max(0, Math.min(20, Math.round(Number(v) || 0))));
    // ¡SECRETO OFICIAL FNAF 1: 1-9-8-7 -> Golden Freddy Creepy End instantáneo!
    if (fr === 1 && bo === 9 && ch === 8 && fo === 7) {
      consumirEventoCRTAlUsarTelefono(getCineCtx());
      dispararCreepyEndGoldenFreddy(getCineCtx(), "1987");
      return;
    }
    iniciarNoche(jugador, 7, { freddy: fr, bonnie: bo, chica: ch, foxy: fo }, true);
  }).catch(() => {});
}

// ── INICIAR NOCHE (1..5 OFICIALES, 6 = OVERTIME, 7 = CUSTOM NIGHT) ─
function iniciarNoche(jugador, numNoche = 1, aiPersonalizada = null, saltarIntro = false, saltarTarjeta = false) {
  if (!estado.origen) {
    jugador?.sendMessage("§c[FNAF 1] §7Construye la pizzería primero con §f/scriptevent fnaf1:construir§7.");
    return;
  }
  if (hayCinematicaActiva()) return;
  cancelarReconciliacionDia();
  turnoInterrumpidoNoche = null;
  guardarTurnoActivo(true, numNoche, false);

  // Sacar primero a cualquiera que esté en el Cuarto Negro Custom Night para que vea la intro/tarjeta junto con todos!
  sacarTodosDeCuartoCustom(getCustomCtx(), false);

  // EXCLUSIÓN MUTUA: al iniciar turno se apaga inmediatamente el brillo dorado de la tele CRT!
  consumirEventoCRTAlUsarTelefono(getCineCtx());

  // 1. Cinemática introductoria oficial "HELP WANTED" antes de arrancar la Noche 1 por primera vez!
  if (numNoche === 1 && !saltarIntro && !esIntroYaVista()) {
    reproducirCinematicaIntro(getCineCtx(), () => {
      iniciarNoche(jugador, 1, aiPersonalizada, true, false);
    });
    return;
  }

  // 2. Tarjeta oficial pixel-art "12:00 AM · Xta Noche" (Clickteam `What Day`) antes de entrar a la oficina!
  if (!saltarTarjeta) {
    reproducirTarjetaNoche(getCineCtx(), numNoche, () => {
      iniciarNoche(jugador, numNoche, aiPersonalizada, true, true);
    });
    return;
  }

  estado.nocheActiva = true;
  estado.nocheNumero = numNoche;
  estado.apagon = false;
  estado.energia = 100.0;
  estado.hora = 0;
  estado.ticksHora = 0;

  // ¡OSCURIDAD NOCTURNA COHERENTE + NIEBLA DE TERROR + IA OFICIAL DE FNAF 1!
  limpiarEasterEggsMundo(getCineCtx());
  aplicarModoLuz("noche");
  setPuerta("izq", false, true);
  setPuerta("der", false, true);
  setLuzPasillo("izq", false, true);
  setLuzPasillo("der", false, true);
  detenerMusicaFnaf(true);
  setVentilador(true);
  actualizarAmbienteOficina(true);
  migrarTabletBloqueAEntidad();
  asegurarPilaMonitoresEntidad(getCineCtx());
  reiniciarAnimatronicos(getAnimCtx(), numNoche, aiPersonalizada);

  // Desmontar sillas (evita que un jugador sentado falle el teleport) y traer a todos los que estén fuera de la oficina!
  const dimOf = getDimOficina();
  desmontarDeAsientos(dimOf);
  let tpIdx = 0;
  for (const p of world.getPlayers()) {
    if (!valida(p)) continue;
    if (enCamaras.has(p.id)) salirDeCamaras(p, true);
    const rx = p.location.x - estado.origen.x;
    const ry = p.location.y - estado.origen.y;
    const rz = p.location.z - estado.origen.z;
    const fueraOficina =
      (dimOf && p.dimension.id !== dimOf.id) ||
      rx < 20.2 || rx > 34.8 ||
      rz < 42.2 || rz > 50.8 ||
      ry < -0.5 || ry > 4.5;
    if (fueraOficina) {
      const dst = posicionSpawnOficina(tpIdx++);
      if (dst) {
        try {
          p.teleport(dst, {
            dimension: dimOf ?? p.dimension,
            rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw },
          });
        } catch {}
      }
    }
  }

  detenerLlamadaTelefono(true);
  apagarLuzCamara(true);
  actualizarTelefonoBrillante(true);
  actualizarMonitorCRTBrillante(getCineCtx(), true);
  actualizarArchivadorCustom(getCustomCtx(), true);
  actualizarRelojYPanelOficina(true);
  if (numNoche >= 1 && numNoche <= 6) {
    system.runTimeout(() => {
      if (estado.nocheActiva && !estado.apagon && !hayCinematicaActiva()) {
        iniciarLlamadaTelefono(Math.min(6, numNoche));
      }
    }, 25);
  }
}

// Tras construir, si algún chunk del lote todavía no estaba cargado (la tickingarea recién creada tarda unos ticks),
// las luces de día de esa parte no se ponían y la pizzería nueva salía con luces apagadas. Se reintenta cada segundo
// (máx. 30 s) mientras siga de día y nadie haya vuelto a construir.
let generacionConstruccion = 0;
function reintentarLucesConstruccion(dim, gen, intento) {
  if (intento >= 30) return;
  system.runTimeout(() => {
    if (gen !== generacionConstruccion || !estado.origen || estado.nocheActiva || estado.apagon || estado.modoLuz !== "dia") return;
    const ok = aplicarModoLuz("dia", false);
    try { asegurarPuertaEntrada(dim, absPos); } catch {}
    if (!ok) reintentarLucesConstruccion(dim, gen, intento + 1);
  }, 20);
}

// ── CONSTRUIR LA PIZZERÍA v5 (edificio + acera + estacionamiento, en piezas de <=64 bloques) ────────────
function construirPizzeria(jugador) {
  const dim = jugador.dimension;
  const ox = Math.floor(jugador.location.x) - 27;
  const oy = Math.floor(jugador.location.y) - 1;
  const oz = Math.floor(jugador.location.z) - 47;
  const lote = MAPA_FNAF1.lote ?? { x0: 0, y0: 0, z0: 0, x1: 54, y1: 7, z1: 53 };
  const piezas = MAPA_FNAF1.estructuras ?? [{ id: "fnaf1:pizzeria", dx: 0, dy: 0, dz: 0 }];

  // Mantener todo el lote cargado (evita LocationInUnloadedChunkError y que la carga quede a medias)
  try { dim.runCommand("tickingarea remove fnaf1_pizzeria"); } catch {}
  try {
    dim.runCommand(`tickingarea add ${ox + lote.x0} 0 ${oz + lote.z0} ${ox + lote.x1} 0 ${oz + lote.z1} fnaf1_pizzeria true`);
  } catch {}

  try {
    for (const p of piezas) {
      const r = dim.runCommand(`structure load ${p.id} ${ox + p.dx} ${oy + p.dy} ${oz + p.dz}`);
      if (r && r.successCount === 0) throw new Error(`${p.id} no se pudo colocar (¿zona sin cargar?)`);
    }
  } catch (e) {
    jugador.sendMessage(`§c[FNAF 1] Error cargando estructura: ${e}`);
    return;
  }

  guardarOrigen({ x: ox, y: oy, z: oz, dimId: dim.id });
  cancelarReconciliacionDia();
  turnoInterrumpidoNoche = null;
  guardarTurnoActivo(false);
  cancelarEventosAnimatronicos(getAnimCtx());
  estado.puertas = { izq: false, der: false };
  estado.luces   = { izq: false, der: false };
  estado.apagon  = false;
  estado.faseCortina = 0;

  cancelarCinematicaActiva(getCineCtx());
  detenerLlamadaTelefono(true);
  apagarLuzCamara(true);
  const centro = absPos(MAPA_FNAF1.spawnJugador);
  for (const tipo of ["fnaf1:puerta", "fnaf1:ventilador", "fnaf1:tablet_ent", "fnaf1:telefono_ent", "fnaf1:pila_monitores_ent", "fnaf1:golden_freddy", "fnaf1:cortina_pirate", "fnaf1:asiento", "fnaf1:texto_telefono", "fnaf1:puerta_cubiculo", "fnaf1:puerta_entrada", "fnaf1:peluches_estante_ent"]) {
    try {
      for (const e of dim.getEntities({ type: tipo, location: centro, maxDistance: 65 })) {
        if (valida(e)) e.remove();
      }
    } catch {}
  }

  system.runTimeout(() => {
    for (const lado of ["izq", "der"]) {
      const cfg = MAPA_FNAF1.puertas[lado].entidad;
      try {
        const puerta = dim.spawnEntity("fnaf1:puerta", absPos(cfg));
        puerta.setRotation({ x: 0, y: cfg.dir * 90 });
        puerta.setProperty("fnaf1:dir", cfg.dir);
        puerta.setProperty("fnaf1:cerrada", false);
      } catch {}
    }

    const vCfg = MAPA_FNAF1.ventilador;
    try {
      const fan = dim.spawnEntity("fnaf1:ventilador", absPos(vCfg));
      fan.setRotation({ x: 0, y: 0 });
      fan.setProperty("fnaf1:dir", vCfg.dir);
      fan.setProperty("fnaf1:encendido", true);
    } catch {}

    // Spawnear la Tablet 3D invulnerable sobre el escritorio mirando hacia el guardia!
    if (MAPA_FNAF1.tabletMesa) {
      const tCfg = MAPA_FNAF1.tabletMesa;
      try {
        const tab = dim.spawnEntity("fnaf1:tablet_ent", absPos(tCfg));
        tab.setRotation({ x: 0, y: tCfg.yaw ?? 0 });
        tab.setProperty("fnaf1:yaw", tCfg.yaw ?? 0);
      } catch {}
    }

    // Spawnear cortina 3D animada de Pirate Cove (cerrada fase 0)
    if (MAPA_FNAF1.cortinaPirate) {
      const cCfg = MAPA_FNAF1.cortinaPirate;
      try {
        const cortina = dim.spawnEntity("fnaf1:cortina_pirate", absPos(cCfg));
        cortina.setRotation({ x: 0, y: cCfg.dir * 90 });
        cortina.setProperty("fnaf1:dir", cCfg.dir);
        cortina.setProperty("fnaf1:fase", 0);
      } catch {}
    }

    // Spawnear a Freddy, Bonnie y Chica en el Show Stage + Foxy en Pirate Cove!
    spawnearAnimatronicos(getAnimCtx());

    // v5: puertas animadas de los cubículos de los baños (con su tope invisible cuando están cerradas)
    spawnearPuertasCubiculo(dim, absPos);
    // v5: puerta doble comercial animada de la entrada principal (con topes invisibles)
    spawnearPuertaEntrada(dim, absPos);
    // Peluches 60–144 FPS permanentes dentro de los 12 estantes del vestíbulo (0 parpadeo, 100% spameables!)
    peluchesLobbyListos = false;
    asegurarPeluchesPizzeria();

    // Antes de empezar el turno nocturno: pizzería luminosa, alegre, bien iluminada y con musiquita tranquila!
    estado.nocheActiva = false;
    estado.hora = 0;
    estado.energia = 100.0;
    estado.siguienteNoche = 1;
    estado.ultimaCompletada = 0;
    marcarIntroVista(false);
    guardarProgresoNoche();
    asegurarPilaMonitoresEntidad(getCineCtx());
    asegurarArchivadorEntidad(getCustomCtx());
    tirarEventoCRTPorProbabilidadReal(getCineCtx(), "inicio");
    const genConstruccion = ++generacionConstruccion;
    if (!aplicarModoLuz("dia")) reintentarLucesConstruccion(dim, genConstruccion, 0);
    actualizarVeloOscuridad(true);
    actualizarRelojYPanelOficina(true);
    actualizarTelefonoBrillante(true);
    actualizarArchivadorCustom(getCustomCtx(), true);
    actualizarMonitorCRTBrillante(getCineCtx(), true);
    detenerMusicaFnaf(true);
    iniciarMusicaDia();
    // Desactivar clima y mobs vanilla para que nunca rompan el silencio/atmósfera de la pizzería
    try { dim.runCommand("gamerule doWeatherCycle false"); } catch {}
    try { dim.runCommand("weather clear"); } catch {}
    try { dim.runCommand("gamerule doMobSpawning false"); } catch {}
    try { dim.runCommand("gamerule doDaylightCycle false"); } catch {}

    let tpIdxBuild = 0;
    const spBase = absPos(MAPA_FNAF1.spawnJugador);
    for (const pl of world.getPlayers()) {
      if (!valida(pl) || pl.dimension.id !== dim.id) continue;
      const esConstructor = pl.id === jugador.id;
      const dx = pl.location.x - spBase.x;
      const dz = pl.location.z - spBase.z;
      if (!esConstructor && dx * dx + dz * dz > 6400) continue;
      const dst = posicionSpawnOficina(tpIdxBuild++);
      if (!dst) continue;
      try {
        pl.teleport(dst, {
          rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw },
        });
      } catch {}
    }

    jugador.sendMessage("§a[FNAF 1] §f¡Pizzería completa construida (55x8x54 + 11 cámaras) en modo día alegre!");
    jugador.sendMessage("§7• §eHaz clic en el Teléfono dorado §7para comenzar la Noche 1 (apaga luces y activa modo terror)");
    jugador.sendMessage("§7• Tablet en el escritorio: §eClic izq §7= recoger/dejar  |  §eClic der §7= abrir cámaras");
    jugador.sendMessage("§7• Botón §cDOOR §7= Puerta 2x3  |  Botón §bLIGHT §7= Luz de pasillo  |  §f/scriptevent fnaf1:oscuro §7= vista nocturna");
  }, 8);
}

// ── CUSTOM BLOCK COMPONENTS (1 CLIC DERECHO SIN SHIFT) ───────
function sinEnergiaOficina() {
  return estado.apagon || estado.modoLuz === "apagon" || (estado.nocheActiva && estado.energia <= 0);
}

if (system.beforeEvents?.startup?.subscribe) {
  system.beforeEvents.startup.subscribe(({ blockComponentRegistry, customCommandRegistry }) => {
    // 1. Botón PUERTA dedicado (DOOR)
    blockComponentRegistry.registerCustomComponent("fnaf1:boton_puerta_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p || hayCinematicaActiva()) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 6) return;
        ultimoInteract.set(p.id, t);

        if (sinEnergiaOficina()) {
          sonido(b.dimension, "fnaf1.boton_error", b.location, { volume: 1.0, pitch: 1.0 });
          p.onScreenDisplay.setActionBar("§c[SIN ENERGÍA]");
          return;
        }
        const lado = ladoDeBoton(b.location, "botonPuerta");
        if (lado) {
          setPuerta(lado, !estado.puertas[lado]);
        } else {
          const cur = b.permutation.getState("fnaf1:activo") ?? 0;
          setEstadoBoton(b.dimension, b.location, !cur);
          sonido(b.dimension, "random.click", b.location, { volume: 0.9, pitch: 1.1 });
        }
      },
    });

    // 2. Botón LUZ dedicado (LIGHT)
    blockComponentRegistry.registerCustomComponent("fnaf1:boton_luz_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p || hayCinematicaActiva() || enCamaras.has(p.id) || animAbriendoCam.has(p.id)) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 6) return;
        ultimoInteract.set(p.id, t);

        if (sinEnergiaOficina()) {
          sonido(b.dimension, "fnaf1.boton_error", b.location, { volume: 1.0, pitch: 1.0 });
          p.onScreenDisplay.setActionBar("§c[SIN ENERGÍA]");
          return;
        }
        const lado = ladoDeBoton(b.location, "botonLuz");
        if (lado) {
          setLuzPasillo(lado, !estado.luces[lado]);
        } else {
          const cur = b.permutation.getState("fnaf1:activo") ?? 0;
          setEstadoBoton(b.dimension, b.location, !cur);
          sonido(b.dimension, "random.click", b.location, { volume: 0.9, pitch: 1.4 });
        }
      },
    });

    // 3. Compatibilidad con panel_botones v1 si se coloca manualmente
    blockComponentRegistry.registerCustomComponent("fnaf1:panel_botones_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p) return;
        const curP = b.permutation.getState("fnaf1:puerta") ?? 0;
        const curL = b.permutation.getState("fnaf1:luz") ?? 0;
        try {
          let perm = b.permutation;
          perm = perm.withState("fnaf1:puerta", p.isSneaking ? curP : (curP ? 0 : 1));
          perm = perm.withState("fnaf1:luz", p.isSneaking ? (curL ? 0 : 1) : curL);
          b.setPermutation(perm);
          sonido(b.dimension, "random.click", b.location, { volume: 0.9, pitch: 1.2 });
        } catch {}
      },
    });

    // 4. Monitor CRT en mesa -> YA NO abre cámaras de seguridad (solo la Tablet las abre; delega al motor de eventos CRT!)
    blockComponentRegistry.registerCustomComponent("fnaf1:monitor_cc", {
      onPlayerInteract(ev) {
        const p = ev.player;
        if (!p || p.isSneaking || hayCinematicaActiva()) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 6) return;
        ultimoInteract.set(p.id, t);
        manejarClicMonitorCRT(getCineCtx(), p);
      },
    });

    // 5. Póster CELEBRATE! -> solo el sonidito clásico al picar la nariz de Freddy (sin texto ni subtítulo)
    blockComponentRegistry.registerCustomComponent("fnaf1:poster_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p || !tocaNarizFreddy(ev)) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 4) return;
        ultimoInteract.set(p.id, t);
        sonido(b.dimension, "fnaf1.nariz_freddy", b.location, { volume: 0.8 });
      },
    });

    // 6. Carl el Cupcake -> enciende su velita ~2.4 s con arranque rápido ease-out (alta velocidad inicial que desacelera
    // suavemente hasta una llama proporcional a la vela de 1.6 px, sin inflarse de más!) y apagado suave con humito.
    // `fnaf1:llama_vela` interpola `esc -> esc2` y `0 -> dy` a 60-144 FPS en el cliente entre cada tick del servidor!
    const CUPCAKE_TICKS_LLAMA = 48; // 2.40 s totales (2.35 s de llama + 1 tick limpio antes del humito)
    const CUPCAKE_TICKS_FIN_VACIO = 1;
    const CUPCAKE_DUR_LLAMA_S = (CUPCAKE_TICKS_LLAMA - CUPCAKE_TICKS_FIN_VACIO) * 0.05; // 2.35 s
    const CUPCAKE_MECHA_Y = 0.788;      // tope exacto de la vela en fnaf1_cupcake.geo.json (12.6 / 16 = 0.7875)
    const CUPCAKE_HALF_ALTO_VIS = 0.054; // media altura visible de la llama -> la base siempre queda pegada a la mecha!
    const curvaLlamaCupcake = (s) => {
      if (s <= 0) return 0.16;
      if (s >= CUPCAKE_DUR_LLAMA_S) return 0.01;
      // Fase 1 (0.00..0.26 s): ease-out cúbico rápido (máxima velocidad al encender, frenando suave hacia 0.98 sin pasarse)
      const tEnt = 0.26;
      const escBase = 0.98;
      if (s < tEnt) {
        const u = s / tEnt;
        const inv = 1 - u;
        return 0.16 + (escBase - 0.16) * (1 - inv * inv * inv);
      }
      const pulso = (t) => escBase + 0.04 * Math.sin((t - tEnt) * 13.5) + 0.025 * Math.sin((t - tEnt) * 23.0);
      // Fase 3 (1.85..2.35 s): apagado natural continuo desde el tamaño actual con leve último parpadeo sobre la mecha
      const tSalIni = CUPCAKE_DUR_LLAMA_S - 0.50;
      if (s >= tSalIni) {
        const u = Math.min(1, (s - tSalIni) / 0.50);
        const env = pulso(tSalIni) * Math.pow(1 - u, 1.35);
        const chispa = 0.055 * Math.exp(-Math.pow((u - 0.28) / 0.085, 2));
        return Math.max(0.01, env + chispa * (1 - u));
      }
      // Fase 2 (0.26..1.85 s): llama estable y delicada con leve respiración de velita de cumpleaños
      return pulso(s);
    };
    const cupcakesEncendidos = new Map(); // clave -> { dim, loc, hasta, desde, ultimoGrandeHasta, ultimoTickSpawn }
    const ultimoClicCupcake = new Map();  // player.id -> tick (espera propia de 1 tick: se puede spamear como los peluches)
    const soltarLlamaCupcake = (c, t) => {
      const edad = t - c.desde;
      if (edad < 0) return;
      const maxEdad = CUPCAKE_TICKS_LLAMA - CUPCAKE_TICKS_FIN_VACIO;
      if (edad >= maxEdad) return;
      const s0 = edad * 0.05;
      const s1 = Math.min(CUPCAKE_DUR_LLAMA_S, (edad + 1) * 0.05);
      const esc = curvaLlamaCupcake(s0);
      const esc2 = curvaLlamaCupcake(s1);
      const y0 = CUPCAKE_MECHA_Y + CUPCAKE_HALF_ALTO_VIS * esc;
      const y1 = CUPCAKE_MECHA_Y + CUPCAKE_HALF_ALTO_VIS * esc2;
      const vida = 0.068; // 1.36 ticks -> empalme limpio sin parpadeo y reinicio casi instantáneo al spamear clic
      c.ultimoTickSpawn = t;
      if (esc > 0.25) {
        c.ultimoGrandeHasta = Math.max(c.ultimoGrandeHasta ?? 0, t + 1);
      }
      const llamaPos = { x: c.loc.x + 0.5, y: c.loc.y + y0, z: c.loc.z + 0.5 };
      try {
        const mv = new MolangVariableMap();
        mv.setFloat("variable.esc", esc);
        mv.setFloat("variable.esc2", esc2);
        mv.setFloat("variable.dy", y1 - y0);
        mv.setFloat("variable.vida", vida);
        c.dim.spawnParticle("fnaf1:llama_vela", llamaPos, mv);
      } catch {}
    };
    system.runInterval(() => {
      if (cupcakesEncendidos.size === 0) return;
      const t = system.currentTick;
      for (const [k, c] of cupcakesEncendidos) {
        if (t >= c.hasta) {
          const llamaPos = { x: c.loc.x + 0.5, y: c.loc.y + 0.805, z: c.loc.z + 0.5 };
          try { c.dim.spawnParticle("minecraft:basic_smoke_particle", llamaPos); } catch {}
          cupcakesEncendidos.delete(k);
          continue;
        }
        if (t >= c.desde && t > c.ultimoTickSpawn && t < c.hasta - CUPCAKE_TICKS_FIN_VACIO) {
          soltarLlamaCupcake(c, t);
        }
      }
    }, 1);

    blockComponentRegistry.registerCustomComponent("fnaf1:cupcake_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p) return;
        const t = system.currentTick;
        if (t - (ultimoClicCupcake.get(p.id) ?? -99) < 1) return;
        ultimoClicCupcake.set(p.id, t);
        const dim = b.dimension;
        const loc = { x: b.location.x, y: b.location.y, z: b.location.z };
        const llamaPos = { x: loc.x + 0.5, y: loc.y + 0.835, z: loc.z + 0.5 };
        sonido(dim, "fire.ignite", llamaPos, { volume: 0.55, pitch: 1.25 });
        sonido(dim, "note.bell", loc, { volume: 0.75, pitch: 1.7 });
        try { dim.spawnParticle("fnaf1:brillo_oro", llamaPos); } catch {}
        const k = `${dim.id}|${loc.x}|${loc.y}|${loc.z}`;
        const prev = cupcakesEncendidos.get(k);
        // Si ya había una llama viva, espera 1 tick (0.05 s) a que muera la partícula anterior antes de reiniciar desde la mecha!
        const grandeHasta = prev?.ultimoGrandeHasta ?? 0;
        const desde = grandeHasta > t ? Math.min(grandeHasta, t + 1) : t;
        const c = {
          dim,
          loc,
          desde,
          hasta: desde + CUPCAKE_TICKS_LLAMA,
          ultimoGrandeHasta: grandeHasta,
          ultimoTickSpawn: -1,
        };
        cupcakesEncendidos.set(k, c);
        if (desde === t) soltarLlamaCupcake(c, t);
      },
    });

    // 7. Teléfono -> Si está sonando: silenciar llamada; si noche activa: repetir voz; si no: ¡Iniciar / Continuar siguiente noche!
    blockComponentRegistry.registerCustomComponent("fnaf1:telefono_cc", {
      onPlayerInteract(ev) {
        const p = ev.player;
        if (!p) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 10) return;
        ultimoInteract.set(p.id, t);
        manejarClicTelefono(p);
      },
    });

    // 8. Sillas sentables (silla_fiesta + silla_oficina) -> clic derecho para sentarse!
    blockComponentRegistry.registerCustomComponent("fnaf1:silla_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p || p.isSneaking) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 6) return;
        ultimoInteract.set(p.id, t);
        sentarEnSilla(p, b);
      },
    });

    // 9. Pizza comestible en 4 rebanadas (fnaf1:pizza_mesa) -> clic derecho come una rebanada!
    blockComponentRegistry.registerCustomComponent("fnaf1:pizza_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 6) return;
        ultimoInteract.set(p.id, t);

        let porciones = 0;
        try { porciones = b.permutation.getState("fnaf1:porciones") ?? 0; } catch {}

        if (porciones >= 4) {
          if (p.isSneaking) {
            try { b.setPermutation(b.permutation.withState("fnaf1:porciones", 0)); } catch {}
            sonido(b.dimension, "random.pop", b.location, { volume: 0.9, pitch: 1.15 });
            p.onScreenDisplay.setActionBar("§a¡Pizza recién salida del horno! §7(4/4 rebanadas)");
          } else {
            sonido(b.dimension, "random.click", b.location, { volume: 0.5, pitch: 0.8 });
            p.onScreenDisplay.setActionBar("§7Bandeja vacía... §8(Shift + clic derecho para servir otra)");
          }
          return;
        }

        const nueva = porciones + 1;
        const quedan = 4 - nueva;
        try { b.setPermutation(b.permutation.withState("fnaf1:porciones", nueva)); } catch {}
        sonido(b.dimension, "random.eat", b.location, { volume: 0.95, pitch: 0.95 + Math.random() * 0.2 });
        // El disco de la pizza no está al centro del bloque: en el modelo va 1.5 px hacia -X (del otro lado van el vaso y
        // el salero). Bedrock espejea la X del modelo (Blockbench la niega al exportar), igual que con los peluches.
        let dirPizza = "north";
        try { dirPizza = b.permutation.getState("minecraft:cardinal_direction") ?? "north"; } catch {}
        const radPizza = ((({ north: 0, east: 270, south: 180, west: 90 })[dirPizza] ?? 0) * Math.PI) / 180;
        const onoPos = {
          x: b.location.x + 0.5 + (1.5 * Math.cos(radPizza)) / 16,
          y: b.location.y + 0.32,
          z: b.location.z + 0.5 - (1.5 * Math.sin(radPizza)) / 16,
        };
        const nrmP = normalHaciaJugador(onoPos, p);
        const onoTxt = (nueva % 2 === 1) ? "*ñam*" : "*crunch*";
        lanzarOnomatopeya(b.dimension, onoPos, onoTxt, {
          ...nrmP,
          color: [1.0, 0.74, 0.24],
          escala: 0.60,
          altura: 0.15,
          sub_t: 0.20,
          sostener: 0.45,
          dc: 0.28,
          sinCaida: false,
          vibra: 0.45,
          subeExtra: 0.12,
          empuje: 0.08,
        });
        if (quedan === 0) {
          system.runTimeout(() => sonidoJugador(p, "random.burp", { volume: 0.65, pitch: 1.0 }), 6);
        }
        try { p.addEffect("saturation", 15, { amplifier: 1, showParticles: false }); } catch {}

        if (quedan > 0) {
          p.onScreenDisplay.setActionBar(`§6¡Mmm! Pizza de pepperoni §7(quedan ${quedan}/4 rebanadas)`);
        } else {
          p.onScreenDisplay.setActionBar("§e¡Te acabaste la pizza! §8(Shift + clic para servir otra)");
        }
      },
    });

    // 10. Cartel de Pirate Cove -> clic derecho anima las 4 fases de la cortina de Foxy!
    blockComponentRegistry.registerCustomComponent("fnaf1:cartel_pirate_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 8) return;
        ultimoInteract.set(p.id, t);
        setFaseCortina(estado.faseCortina + 1, p);
      },
    });

    // 11. Estante de Peluches -> entidad permanente `fnaf1:peluches_estante_ent` (1 por estante = 12 en toda la pizzería):
    // 60–144 FPS nativos en Molang, CERO parpadeo, CERO cambio de textura/luz, 100% spameable y los 4 rebotan a la vez!
    const ROT_BLOQUE = { north: 0, east: 270, south: 180, west: 90 };
    const YAW_PELUCHE = { south: 0, west: 90, north: 180, east: -90 };
    const SLOTS_PELUCHE = [
      [
        { k: "freddy", x: -3.7, y: 1.0, z: 2.6 },
        { k: "bonnie", x:  3.5, y: 1.0, z: 2.8 },
        { k: "chica",  x: -3.7, y: 8.5, z: 2.8 },
        { k: "foxy",   x:  3.5, y: 8.5, z: 2.6 },
      ],
      [
        { k: "foxy",   x: -3.7, y: 1.0, z: 2.6 },
        { k: "chica",  x:  3.5, y: 1.0, z: 2.8 },
        { k: "bonnie", x: -3.7, y: 8.5, z: 2.8 },
        { k: "freddy", x:  3.5, y: 8.5, z: 2.6 },
      ],
    ];
    const ultimoClicPeluche = new Map();
    const ultimoFaceLocPeluche = new Map(); // player.id -> { tick, x, y, z, fl }

    function normalizarFaceLocPeluche(raw, loc) {
      if (!raw || typeof raw.x !== "number" || typeof raw.y !== "number" || typeof raw.z !== "number") return null;
      if (!Number.isFinite(raw.x) || !Number.isFinite(raw.y) || !Number.isFinite(raw.z)) return null;
      let fx = raw.x, fy = raw.y, fz = raw.z;
      // Si Bedrock devolvió coordenadas absolutas del mundo en vez de 0..1 relativas al bloque (MCPE-223452), normalizar!
      if (fx < -0.05 || fx > 1.05 || fy < -0.05 || fy > 1.05 || fz < -0.05 || fz > 1.05) {
        fx -= loc.x;
        fy -= loc.y;
        fz -= loc.z;
      }
      if (fx < -0.05 || fx > 1.05 || fy < -0.05 || fy > 1.05 || fz < -0.05 || fz > 1.05) return null;
      // En controles táctiles móviles Bedrock a veces manda (0,0,0) al fallar el raycast de sub-bloque
      if (Math.abs(fx) < 1e-4 && Math.abs(fy) < 1e-4 && Math.abs(fz) < 1e-4) return null;
      return { x: fx, y: fy, z: fz };
    }

    globalThis.__registrarFaceLocPeluche = (player, block, faceLocation) => {
      if (!player || !block || block.typeId !== "fnaf1:estante_peluches") return;
      const fl = normalizarFaceLocPeluche(faceLocation, block.location);
      if (!fl) return;
      ultimoFaceLocPeluche.set(player.id, {
        tick: system.currentTick,
        x: block.location.x,
        y: block.location.y,
        z: block.location.z,
        fl,
      });
    };

    function asegurarEntidadEstantePeluches(b) {
      if (!b || b.typeId !== "fnaf1:estante_peluches") return null;
      const dim = b.dimension;
      const loc = { x: b.location.x, y: b.location.y, z: b.location.z };
      const pos = { x: loc.x + 0.5, y: loc.y, z: loc.z + 0.5 };
      let dir = "south";
      let vr = 0;
      let ap = 0;
      try { dir = String(b.permutation.getState("minecraft:cardinal_direction") ?? "south"); } catch {}
      try { vr = Number(b.permutation.getState("fnaf1:var") ?? 0) & 1; } catch {}
      try { ap = Number(b.permutation.getState("fnaf1:aplastado") ?? 0); } catch {}
      const yaw = YAW_PELUCHE[dir] ?? 0;

      let ent = null;
      try {
        const existentes = dim.getEntities({ type: "fnaf1:peluches_estante_ent", location: pos, maxDistance: 0.45 });
        if (existentes.length > 0 && valida(existentes[0])) {
          ent = existentes[0];
          for (let i = 1; i < existentes.length; i++) {
            try { if (valida(existentes[i])) existentes[i].remove(); } catch {}
          }
          // Resincronizar var/yaw/rotación si el estante se recolocó o el chunk la desfasó
          try {
            if (Number(ent.getProperty("fnaf1:var") ?? -1) !== vr) ent.setProperty("fnaf1:var", vr);
            if (Number(ent.getProperty("fnaf1:yaw") ?? -999) !== yaw) {
              ent.setProperty("fnaf1:yaw", yaw);
              ent.setRotation({ x: 0, y: yaw });
            }
          } catch {}
        }
      } catch {}

      let recienCreada = false;
      if (!ent) {
        try {
          try {
            ent = dim.spawnEntity("fnaf1:peluches_estante_ent", pos, {
              initialRotation: yaw,
              spawnEvent: vr ? "fnaf1:v1" : "fnaf1:v0",
            });
          } catch {
            ent = dim.spawnEntity("fnaf1:peluches_estante_ent", pos);
          }
          ent.setRotation({ x: 0, y: yaw });
          ent.setProperty("fnaf1:yaw", yaw);
          ent.setProperty("fnaf1:var", vr);
          recienCreada = true;
        } catch {
          return null;
        }
      }
      if (ap !== 1) {
        try { b.setPermutation(b.permutation.withState("fnaf1:aplastado", 1)); } catch {}
      }
      return { ent, recienCreada, dir, vr, loc };
    }

    function limpiarEntidadEstantePeluches(dim, loc) {
      try {
        const pos = { x: loc.x + 0.5, y: loc.y, z: loc.z + 0.5 };
        for (const e of dim.getEntities({ type: "fnaf1:peluches_estante_ent", location: pos, maxDistance: 0.55 })) {
          if (valida(e)) e.remove();
        }
      } catch {}
    }

    // Convierte los 12 estantes del vestíbulo una sola vez al cargar el chunk (sin necesidad de reconstruir!)
    globalThis.__asegurarPeluchesPizzeria = () => {
      const dim = getDimOficina();
      if (!dim || !estado.origen) return false;
      let listos = 0;
      for (let rx = 49; rx <= 54; rx++) {
        for (let ry = 1; ry <= 2; ry++) {
          const p = absPos({ x: rx, y: ry, z: 15 });
          try {
            const b = dim.getBlock(p);
            if (!b) continue;
            if (b.typeId === "fnaf1:estante_peluches") {
              if (asegurarEntidadEstantePeluches(b)) listos++;
            }
          } catch {}
        }
      }
      return listos >= 12;
    };

    blockComponentRegistry.registerCustomComponent("fnaf1:peluche_cc", {
      onPlace(ev) {
        if (ev.block) asegurarEntidadEstantePeluches(ev.block);
      },
      onPlayerBreak(ev) {
        if (ev.block) limpiarEntidadEstantePeluches(ev.block.dimension, ev.block.location);
      },
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p) return;
        const t = system.currentTick;
        // 1 tick mínimo -> 100% spameable hasta 20 clics/seg (los 4 peluches pueden rebotar a la vez!)
        if (t - (ultimoClicPeluche.get(p.id) ?? -99) < 1) return;
        ultimoClicPeluche.set(p.id, t);

        const res = asegurarEntidadEstantePeluches(b);
        if (!res || !valida(res.ent)) return;
        const { ent, recienCreada, dir, vr, loc } = res;
        const dim = b.dimension;

        // Determinar cuál de los 4 peluches del bloque tocó el jugador usando faceLocation exacto:
        // 1) ev.faceLocation validado (normalizando posibles coords absolutas y descartando (0,0,0) táctil)
        // 2) respaldo de beforeEvents.playerInteractWithBlock del mismo tick y bloque (en celular suele traer el toque real)
        // 3) getBlockFromViewDirection SOLO si realmente apunta al MISMO bloque `b` (jamás robar coords del estante de al lado!)
        let fl = normalizarFaceLocPeluche(ev.faceLocation, loc);
        if (!fl) {
          const cached = ultimoFaceLocPeluche.get(p.id);
          if (cached && Math.abs(t - cached.tick) <= 1 && cached.x === loc.x && cached.y === loc.y && cached.z === loc.z) {
            fl = cached.fl;
          }
        }
        if (!fl) {
          try {
            const hit = p.getBlockFromViewDirection({ maxDistance: 6 });
            const hl = hit?.block?.location;
            if (hl && hl.x === loc.x && hl.y === loc.y && hl.z === loc.z) {
              fl = normalizarFaceLocPeluche(hit.faceLocation, loc);
            }
          } catch {}
        }
        const rad = ((ROT_BLOQUE[dir] ?? 180) * Math.PI) / 180;
        const cR = Math.cos(rad), sR = Math.sin(rad);
        let slotIdx = 0;
        if (fl) {
          const wx = (fl.x - 0.5) * 16;
          const wz = (fl.z - 0.5) * 16;
          const lx = -wx * cR + wz * sR;
          const colIzq = lx < 0;
          const filaSup = fl.y >= 0.5;
          slotIdx = (filaSup ? 2 : 0) + (colIzq ? 0 : 1);
        } else {
          // Último respaldo táctil si Bedrock no entregó ningún faceLocation ni la mira tocó `b`:
          // proyectar el rayo de vista del jugador al plano del estante y elegir el peluche más cercano dentro de `b`
          try {
            const eye = p.getHeadLocation();
            const vd = p.getViewDirection();
            let hitX = loc.x + 0.5, hitY = loc.y + 0.5, hitZ = loc.z + 0.5;
            if (dir === "south" || dir === "north") {
              const planeZ = loc.z + (dir === "south" ? 7 / 16 : 9 / 16);
              if (Math.abs(vd.z) > 1e-4) {
                const k = (planeZ - eye.z) / vd.z;
                if (k > 0 && k < 8) {
                  hitX = eye.x + vd.x * k;
                  hitY = eye.y + vd.y * k;
                  hitZ = planeZ;
                }
              }
            } else {
              const planeX = loc.x + (dir === "east" ? 7 / 16 : 9 / 16);
              if (Math.abs(vd.x) > 1e-4) {
                const k = (planeX - eye.x) / vd.x;
                if (k > 0 && k < 8) {
                  hitX = planeX;
                  hitY = eye.y + vd.y * k;
                  hitZ = eye.z + vd.z * k;
                }
              }
            }
            const clX = Math.max(0, Math.min(1, hitX - loc.x));
            const clY = Math.max(0, Math.min(1, hitY - loc.y));
            const clZ = Math.max(0, Math.min(1, hitZ - loc.z));
            const wx = (clX - 0.5) * 16;
            const wz = (clZ - 0.5) * 16;
            const lx = -wx * cR + wz * sR;
            slotIdx = (clY >= 0.5 ? 2 : 0) + (lx < 0 ? 0 : 1);
          } catch {}
        }
        const slot = SLOTS_PELUCHE[vr][slotIdx];

        // Incrementar el contador `fnaf1:c0..c3` -> el cliente dispara física elástica 60–144 FPS al instante (0 parpadeo!)
        const prop = `fnaf1:c${slotIdx}`;
        const dispararRebote = () => {
          try {
            if (!valida(ent)) return;
            const cur = Number(ent.getProperty(prop) ?? 0);
            ent.setProperty(prop, (cur + 1) & 15);
          } catch {}
        };
        if (recienCreada) system.runTimeout(dispararRebote, 1);
        else dispararRebote();

        // Posición exacta en el mundo del peluchito (para sonido y onomatopeya *plaf)
        const lxM = -slot.x;
        const lzM = slot.z + 1.6;
        const pxW = loc.x + 0.5 + (lxM * cR + lzM * sR) / 16;
        const pyW = loc.y + slot.y / 16;
        const pzW = loc.z + 0.5 + (-lxM * sR + lzM * cR) / 16;

        sonido(dim, `fnaf1.peluche_${slot.k}`, { x: pxW, y: pyW + 0.25, z: pzW }, {
          volume: 0.9,
          pitch: 0.95 + Math.random() * 0.10,
        });
        const nrm = normalDeCardinal(dir);
        lanzarOnomatopeya(dim, { x: pxW, y: pyW + 0.24, z: pzW }, "*plaf", {
          ...nrm,
          color: COLOR_PELUCHE[slot.k] ?? [1, 0.92, 0.72],
          escala: 0.50,
          altura: 0.06,
          sub_t: 0.18,
          sostener: 0.44,
          dc: 0.26,
          sinCaida: true,
          flota: 0.005,
          subeExtra: 0.06,
          empuje: 0.16,
        });
      },
    });

    // 12. Maquinitas Arcade -> clic activa animación rápida en la pantalla + palanca/botones + sonido 8-bit (SIN onomatopeya!)
    const maquinitasActivas = new Map(); // claveBase -> runId

    blockComponentRegistry.registerCustomComponent("fnaf1:maquinita_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 8) return;
        ultimoInteract.set(p.id, t);

        const dim = b.dimension;
        let pieza = 0, vr = 0;
        try { pieza = Number(b.permutation.getState("fnaf1:pieza") ?? 0); } catch {}
        try { vr = Number(b.permutation.getState("fnaf1:var") ?? 0) % 3; } catch {}
        const baseLoc = { x: b.location.x, y: pieza === 1 ? b.location.y - 1 : b.location.y, z: b.location.z };
        const topLoc  = { x: baseLoc.x, y: baseLoc.y + 1, z: baseLoc.z };
        const key = `${dim.id}|${baseLoc.x}|${baseLoc.y}|${baseLoc.z}`;

        const prevId = maquinitasActivas.get(key);
        if (prevId !== undefined) {
          try { system.clearRun(prevId); } catch {}
        }

        const setJug = (val) => {
          for (const lp of [baseLoc, topLoc]) {
            try {
              const blk = dim.getBlock(lp);
              if (blk?.typeId === "fnaf1:maquinita") {
                blk.setPermutation(blk.permutation.withState("fnaf1:jugando", val));
              }
            } catch {}
          }
        };
        setJug(1);
        const screenPos = { x: topLoc.x + 0.5, y: topLoc.y + 0.44, z: topLoc.z + 0.5 };
        sonido(dim, `fnaf1.arcade_jugar_${vr}`, screenPos, {
          volume: 0.78,
          pitch: 0.98 + Math.random() * 0.04,
        });
        // Onomatopeya retro 8-bit pegadita a la pantalla de la maquinita (perspectiva fija)
        let dirArc = "north";
        try { dirArc = String(b.permutation.getState("minecraft:cardinal_direction") ?? "north"); } catch {}
        const ARC_ONO = [
          { txt: (t % 2 === 0 ? "*pew!*" : "*zium!*"),  col: [0.35, 0.96, 1.0] },
          { txt: (t % 2 === 0 ? "*bling!*" : "*boop!*"), col: [1.0,  0.86, 0.28] },
          { txt: (t % 2 === 0 ? "*ding!*" : "*plink!*"), col: [1.0,  0.56, 0.96] },
        ][vr];
        lanzarOnomatopeya(dim, screenPos, ARC_ONO.txt, {
          ...normalDeCardinal(dirArc),
          color: ARC_ONO.col,
          escala: 0.54,
          altura: 0.08,
          sub_t: 0.18,
          sostener: 0.48,
          dc: 0.26,
          sinCaida: true,
          vibra: 0.55,
          subeExtra: 0.09,
          empuje: 0.24,
        });

        const rid = system.runTimeout(() => {
          setJug(0);
          maquinitasActivas.delete(key);
        }, 56);
        maquinitasActivas.set(key, rid);
      },
    });

    // ── COMANDOS NATIVOS CORTOS EN ESPAÑOL CON AUTOCOMPLETADO (/fnaf:...) ──
    if (customCommandRegistry?.registerCommand) {
      try {
        const perm = CommandPermissionLevel?.Any ?? 0;
        const ok = () => (CustomCommandStatus ? { status: CustomCommandStatus.Success } : undefined);
        const fail = (message) => (CustomCommandStatus ? { status: CustomCommandStatus.Failure, message } : undefined);
        const reg = (def, fn) => {
          customCommandRegistry.registerCommand({ permissionLevel: perm, ...def }, (origin, ...args) => {
            const p = origin?.sourceEntity;
            if (!p || p.typeId !== "minecraft:player") return fail("Solo un jugador puede usar este comando.");
            system.run(() => fn(p, ...args));
            return ok();
          });
        };

        try { customCommandRegistry.registerEnum("fnaf:cam_cartel", ["2b", "4b"]); } catch {}
        try { customCommandRegistry.registerEnum("fnaf:tipo_video", ["intro", "noche", "6am", "muerte", "n5", "n6", "n7"]); } catch {}

        reg({ name: "fnaf:ayuda", description: "Muestra todos los comandos cortos de FNAF 1" },
          (p) => mostrarAyudaComandos(p));
        reg({ name: "fnaf:pizzeria", description: "Construye o reconstruye la pizzeria completa" },
          (p) => ejecutarComandoFnaf(p, "pizzeria"));
        reg({
          name: "fnaf:noche",
          description: "Inicia una noche (1 a 6) o abre Noche 7 (sin numero = Noche 1)",
          optionalParameters: [{ name: "numero", type: CustomCommandParamType.Integer }],
        }, (p, numero) => ejecutarComandoFnaf(p, "noche", numero));
        reg({ name: "fnaf:caja", description: "Activa el cajon dorado / libro de Noche 7" },
          (p) => ejecutarComandoFnaf(p, "caja"));
        reg({ name: "fnaf:modo20", description: "Inicia directo la noche 4/20 al maximo" },
          (p) => ejecutarComandoFnaf(p, "modo20"));
        reg({ name: "fnaf:dia", description: "Activa el modo dia alegre con luces calidas" },
          (p) => ejecutarComandoFnaf(p, "dia"));
        reg({ name: "fnaf:oscuro", description: "Activa la vista nocturna de terror" },
          (p) => ejecutarComandoFnaf(p, "oscuro"));
        reg({ name: "fnaf:reiniciar", description: "Devuelve animatronicos al escenario y pone dia" },
          (p) => ejecutarComandoFnaf(p, "reiniciar"));
        reg({ name: "fnaf:apagon", description: "Prueba el apagon (0% energia y Freddy)" },
          (p) => ejecutarComandoFnaf(p, "apagon"));
        reg({ name: "fnaf:afuera", description: "Te lleva afuera frente a la pizzeria" },
          (p) => ejecutarComandoFnaf(p, "afuera"));
        reg({ name: "fnaf:foxy", description: "Hace correr a Foxy hacia tu oficina" },
          (p) => ejecutarComandoFnaf(p, "foxy"));
        reg({ name: "fnaf:golden", description: "Hace aparecer a Golden Freddy" },
          (p) => ejecutarComandoFnaf(p, "golden"));
        reg({ name: "fnaf:alucinacion", description: "Lanza una alucinacion IT'S ME" },
          (p) => ejecutarComandoFnaf(p, "alucinacion"));
        reg({
          name: "fnaf:tele",
          description: "Carga una cinematica en la tele CRT (sin numero = lista)",
          optionalParameters: [{ name: "numero", type: CustomCommandParamType.Integer }],
        }, (p, numero) => ejecutarComandoFnaf(p, "tele", numero));
        reg({
          name: "fnaf:cartel",
          description: "Cambia el cartel o periodico de CAM 2B o 4B",
          mandatoryParameters: [
            { name: "fnaf:cam_cartel", type: CustomCommandParamType.Enum },
            { name: "numero", type: CustomCommandParamType.Integer },
          ],
        }, (p, camara, numero) => ejecutarComandoFnaf(p, "cartel", camara, numero));
        reg({
          name: "fnaf:video",
          description: "Reproduce una cinematica (intro, noche, 6am, muerte, n5-n7)",
          optionalParameters: [{ name: "fnaf:tipo_video", type: CustomCommandParamType.Enum }],
        }, (p, tipo) => ejecutarComandoFnaf(p, "video", tipo));
        reg({ name: "fnaf:cortina", description: "Cambia la fase de la cortina de Pirate Cove" },
          (p) => ejecutarComandoFnaf(p, "cortina"));
        reg({
          name: "fnaf:llamar",
          description: "Reproduce la llamada del telefono (noche 1 a 6)",
          optionalParameters: [{ name: "noche", type: CustomCommandParamType.Integer }],
        }, (p, noche) => ejecutarComandoFnaf(p, "llamar", noche));
        reg({ name: "fnaf:objetos", description: "Te entrega todos los bloques y objetos de FNAF 1" },
          (p) => ejecutarComandoFnaf(p, "objetos"));
        reg({
          name: "fnaf:subtitulos",
          description: "Ajusta el tiempo de los subtitulos del telefono (ms)",
          optionalParameters: [{ name: "ms", type: CustomCommandParamType.Integer }],
        }, (p, ms) => ejecutarComandoFnaf(p, "subtitulos", ms));
        reg({
          name: "fnaf:letra",
          description: "Ajusta el tamano de las letras del telefono (0.5 a 2.5)",
          optionalParameters: [{ name: "escala", type: CustomCommandParamType.Float }],
        }, (p, escala) => ejecutarComandoFnaf(p, "letra", escala));
      } catch (e) {
        console.warn(`[FNAF 1] No pude registrar comandos /fnaf:*: ${e}`);
      }
    }
  });
}

// ── RECOGER Y COLOCAR LA TABLET DE CÁMARAS EN EL ESCRITORIO (ENTIDAD 3D INVULNERABLE!) ──
const ultimoTabletAccion = new Map();
const proteccionEscritorioHasta = new Map();
const bloqueTabletEntregado = new Map();

function esSuperficieEscritorio(bloque) {
  if (!bloque) return false;
  const id = bloque.typeId;
  return (
    id === "fnaf1:escritorio_oficina" ||
    id === "minecraft:dark_oak_slab" ||
    id === "minecraft:dark_oak_planks" ||
    id === "fnaf1:mesa_fiesta"
  );
}

function itemEnMano(jugador) {
  try {
    const inv = jugador.getComponent("minecraft:inventory")?.container;
    if (!inv) return null;
    return inv.getItem(jugador.selectedSlotIndex) ?? null;
  } catch {
    return null;
  }
}

function yawTabletHaciaJugador(jugador) {
  try {
    const raw = (jugador.getRotation().y ?? 180) + 180;
    return (((raw + 180) % 360) + 360) % 360 - 180;
  } catch {
    return 0;
  }
}

function entregarTabletSeguro(jugador, dim, loc) {
  try {
    const inv = jugador.getComponent("minecraft:inventory")?.container;
    const item = new ItemStack("fnaf1:tablet_camaras", 1);
    let entregada = false;
    if (inv) {
      const slot = jugador.selectedSlotIndex;
      if (!inv.getItem(slot)) {
        inv.setItem(slot, item);
        entregada = true;
      } else {
        for (let i = 0; i < inv.size; i++) {
          if (!inv.getItem(i)) {
            inv.setItem(i, item);
            entregada = true;
            break;
          }
        }
      }
    }
    if (!entregada) {
      try { dim.spawnItem(item, jugador.location); } catch {}
    }
    sonido(dim, "random.pop", loc, { volume: 0.9, pitch: 1.25 });
    sonido(dim, "armor.equip_iron", loc, { volume: 0.85, pitch: 1.45 });
    jugador.onScreenDisplay.setActionBar("§a[Monitor] §fRecogiste la Tablet §8(clic izq en el escritorio para dejarla)");
  } catch {}
}

function recogerTabletEntidad(jugador, ent) {
  if (!ent || !valida(ent)) return;
  const t = system.currentTick;
  if (t - (ultimoTabletAccion.get(jugador.id) ?? -99) < 8) return;
  ultimoTabletAccion.set(jugador.id, t);

  const dim = ent.dimension;
  const loc = { x: ent.location.x, y: ent.location.y, z: ent.location.z };
  try {
    ent.remove();
    entregarTabletSeguro(jugador, dim, loc);
  } catch {}
}

function colocarTabletEnMesa(jugador, bloqueMesa) {
  const t = system.currentTick;
  if (t - (ultimoTabletAccion.get(jugador.id) ?? -99) < 8) return;

  const dim = bloqueMesa.dimension;
  const aboveLoc = { x: bloqueMesa.location.x, y: bloqueMesa.location.y + 1, z: bloqueMesa.location.z };
  const spawnLoc = { x: bloqueMesa.location.x + 0.5, y: bloqueMesa.location.y + 1.0, z: bloqueMesa.location.z + 0.5 };
  try {
    const above = dim.getBlock(aboveLoc);
    if (!above || (above.typeId !== "minecraft:air" && !above.typeId.startsWith("minecraft:light_block"))) return;

    // No encimar sobre otra tablet o sobre el ventilador!
    const cercaTab = dim.getEntities({ type: "fnaf1:tablet_ent", location: spawnLoc, maxDistance: 0.65 });
    const cercaFan = dim.getEntities({ type: "fnaf1:ventilador", location: spawnLoc, maxDistance: 0.65 });
    if (cercaTab.length > 0 || cercaFan.length > 0) return;

    const inv = jugador.getComponent("minecraft:inventory")?.container;
    if (!inv) return;
    const slot = jugador.selectedSlotIndex;
    const held = inv.getItem(slot);
    if (!held || held.typeId !== "fnaf1:tablet_camaras") return;

    // 1. Spawnear PRIMERO la entidad invulnerable mirando hacia ti
    const yaw = yawTabletHaciaJugador(jugador);
    const ent = dim.spawnEntity("fnaf1:tablet_ent", spawnLoc);
    if (!ent) return;
    ent.setRotation({ x: 0, y: yaw });
    ent.setProperty("fnaf1:yaw", yaw);

    // 2. Solo si apareció con éxito, quitar el ítem de tu mano y blindar el escritorio 0.7s!
    ultimoTabletAccion.set(jugador.id, t);
    proteccionEscritorioHasta.set(jugador.id, t + 14);
    if (held.amount > 1) {
      held.amount -= 1;
      inv.setItem(slot, held);
    } else {
      inv.setItem(slot, undefined);
    }

    sonido(dim, "armor.equip_iron", spawnLoc, { volume: 0.85, pitch: 0.85 });
    sonido(dim, "random.click", spawnLoc, { volume: 0.75, pitch: 0.9 });
    jugador.onScreenDisplay.setActionBar("§7[Monitor] §fDejaste la Tablet en el escritorio §8(clic izq para recogerla)");
  } catch {}
}

function migrarTabletBloqueAEntidad() {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return;
  try {
    for (let dx = 24; dx <= 30; dx++) {
      for (let dz = 42; dz <= 43; dz++) {
        const p = absPos({ x: dx, y: 2, z: dz });
        const b = dim.getBlock(p);
        if (b && b.typeId === "fnaf1:tablet_mesa") {
          let yaw = 0;
          try {
            const c = String(b.permutation.getState("minecraft:cardinal_direction"));
            yaw = c === "north" ? 180 : c === "east" ? -90 : c === "west" ? 90 : 0;
          } catch {}
          b.setType("minecraft:air");
          const ent = dim.spawnEntity("fnaf1:tablet_ent", { x: p.x + 0.5, y: p.y, z: p.z + 0.5 });
          ent.setRotation({ x: 0, y: yaw });
          ent.setProperty("fnaf1:yaw", yaw);
        }
      }
    }
  } catch {}
}

// Rescate 100% seguro si un mundo viejo aún tenía el bloque `fnaf1:tablet_mesa` antes de reconstruir:
function rescatarBloqueTabletViejo(jugador, bloque, yaRoto) {
  const key = `${bloque.location.x},${bloque.location.y},${bloque.location.z}`;
  const t = system.currentTick;
  if (t - (bloqueTabletEntregado.get(key) ?? -99) < 6) return;
  bloqueTabletEntregado.set(key, t);
  ultimoTabletAccion.set(jugador.id, t);

  const dim = bloque.dimension;
  const loc = { x: bloque.location.x, y: bloque.location.y, z: bloque.location.z };
  try {
    if (!yaRoto) {
      const bNow = dim.getBlock(loc);
      if (bNow && bNow.typeId === "fnaf1:tablet_mesa") bNow.setType("minecraft:air");
    }
    entregarTabletSeguro(jugador, dim, loc);
  } catch {}
}

// v5: el lote ahora tiene entrada y estacionamiento a oscuras. Ningún monstruo vanilla aparece dentro
// (ni en la pizzería ni en el estacionamiento): se borra al nacer. Los animatrónicos fnaf1:* no se tocan.
if (world.afterEvents?.entitySpawn?.subscribe) {
  world.afterEvents.entitySpawn.subscribe((ev) => {
    const e = ev.entity;
    try {
      if (!estado.origen || !valida(e) || e.typeId.startsWith("fnaf1:")) return;
      if (e.dimension.id !== estado.origen.dimId) return;
      if (!e.getComponent("minecraft:type_family")?.hasTypeFamily("monster")) return;
      const l = MAPA_FNAF1.lote;
      if (!l) return;
      const rx = e.location.x - estado.origen.x;
      const ry = e.location.y - estado.origen.y;
      const rz = e.location.z - estado.origen.z;
      // hasta y=32 relativo: también cubre el Cuarto Negro de la Custom Night (y 22..30, encima de la oficina)
      if (rx >= l.x0 - 2 && rx <= l.x1 + 3 && rz >= l.z0 - 2 && rz <= l.z1 + 3 && ry >= l.y0 - 4 && ry <= 32) {
        e.remove();
      }
    } catch {}
  });
}

// Evita romper el escritorio en Creativo si dejas presionado clic izq 2 ticks extra al soltar la tablet!
if (world.beforeEvents?.playerBreakBlock?.subscribe) {
  world.beforeEvents.playerBreakBlock.subscribe((ev) => {
    const p = ev.player, b = ev.block;
    if (!p || !b) return;
    if (system.currentTick <= (proteccionEscritorioHasta.get(p.id) ?? -1) && esSuperficieEscritorio(b)) {
      ev.cancel = true;
    }
  });
}

// Cachear `faceLocation` de `beforeEvents.playerInteractWithBlock` para los estantes de peluches (respaldo táctil en celular)
if (world.beforeEvents?.playerInteractWithBlock?.subscribe) {
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    try {
      if (ev.block?.typeId === "fnaf1:estante_peluches" && ev.player && ev.faceLocation) {
        globalThis.__registrarFaceLocPeluche?.(ev.player, ev.block, ev.faceLocation);
      }
    } catch {}
  });
}

// Shift + clic derecho sobre el escritorio con la tablet -> también la deja en la mesa!
if (world.beforeEvents?.itemUseOn?.subscribe) {
  world.beforeEvents.itemUseOn.subscribe((ev) => {
    const p = ev.source, b = ev.block;
    if (!p || !b || !p.isSneaking) return;
    if (ev.itemStack?.typeId === "fnaf1:tablet_camaras" && esSuperficieEscritorio(b)) {
      ev.cancel = true;
      system.run(() => colocarTabletEnMesa(p, b));
    }
  });
}

// Clic izquierdo sobre la entidad 3D `fnaf1:tablet_ent` -> la recoge SIN partículas, SIN romperse y SIN parpadeo!
// También soporta clic izquierdo en `fnaf1:telefono_ent`, `fnaf1:pila_monitores_ent`, archivador secreto y panel Custom Night!
suscribir("entityHitEntity", (ev) => {
  const p = ev.damagingEntity;
  const target = ev.hitEntity;
  if (!p || p.typeId !== "minecraft:player" || !target || hayCinematicaActiva()) return;
  if (manejarGolpeEntidadCustom(getCustomCtx(), p, target)) return;
  if (target.matches({ families: ["fnaf1_animatronic"] })) {
    sonido(target.dimension, "fnaf1.golpe_chasis", target.location, { volume: 0.3675 });
    const hitPos = { x: target.location.x, y: target.location.y + 1.62, z: target.location.z };
    const nrm = normalHaciaJugador(hitPos, p);
    const textosGolpe = ["*CLANG!*", "*BONK!*", "*KLANK!*"];
    const txt = textosGolpe[system.currentTick % textosGolpe.length];
    lanzarOnomatopeya(target.dimension, hitPos, txt, {
      ...nrm,
      color: [1.0, 0.84, 0.36],
      escala: 0.72,
      altura: 0.20,
      sub_t: 0.16,
      sostener: 0.42,
      dc: 0.26,
      sinCaida: false,
      vibra: 1.0,
      subeExtra: 0.10,
      empuje: 0.42,
    });
    return;
  }
  if (target.typeId === "fnaf1:tablet_ent") {
    recogerTabletEntidad(p, target);
    return;
  }
  if (target.typeId === "fnaf1:telefono_ent") {
    const t = system.currentTick;
    if (t - (ultimoInteract.get(p.id) ?? -99) < 10) return;
    ultimoInteract.set(p.id, t);
    manejarClicTelefono(p);
    return;
  }
  if (target.typeId === "fnaf1:pila_monitores_ent") {
    const t = system.currentTick;
    if (t - (ultimoInteract.get(p.id) ?? -99) < 10) return;
    ultimoInteract.set(p.id, t);
    manejarClicMonitorCRT(getCineCtx(), p);
    return;
  }
  if (target.typeId === "fnaf1:ventilador") {
    if (estado.apagon) return;
    const t = system.currentTick;
    if (t - (ultimoInteract.get(p.id) ?? -99) < 6) return;
    ultimoInteract.set(p.id, t);
    setVentilador(!estado.ventiladorOn);
    sonido(target.dimension, "random.click", target.location, { volume: 0.85, pitch: estado.ventiladorOn ? 1.2 : 0.8 });
  }
});

// Respaldo garantizado si existía un bloque viejo `fnaf1:tablet_mesa` y se rompió: SIEMPRE te entrega la tablet!
suscribir("playerBreakBlock", (ev) => {
  const p = ev.player;
  if (!p) return;
  const brokenId = ev.brokenBlockPermutation?.type?.id;
  if (brokenId === "fnaf1:tablet_mesa") {
    rescatarBloqueTabletViejo(p, ev.block, true);
  }
});

// Clic izquierdo sobre el escritorio con la tablet en mano -> la coloca como entidad 3D invulnerable!
suscribir("entityHitBlock", (ev) => {
  const p = ev.damagingEntity;
  const b = ev.hitBlock;
  if (!p || p.typeId !== "minecraft:player" || !b) return;
  if (b.typeId === "fnaf1:tablet_mesa") {
    rescatarBloqueTabletViejo(p, b, false);
    return;
  }
  if (esSuperficieEscritorio(b) && itemEnMano(p)?.typeId === "fnaf1:tablet_camaras") {
    colocarTabletEnMesa(p, b);
  }
});

// ── TABLET PORTÁTIL, CAMBIO DE CÁMARA Y VENTILADOR ───────────
suscribir("itemUse", (ev) => {
  const p = ev.source ?? ev.player;
  if (!p) return;
  const t = system.currentTick;
  if (t - (ultimoInteract.get(p.id) ?? -99) < 6) return;

  if (enCamaras.has(p.id)) {
    if (bloqueoCamarasActivo()) {
      salirDeCamaras(p, true);
      return;
    }
    if (animAbriendoCam.has(p.id)) return;   // el monitor todavía va subiendo: la cámara se enfoca al llegar arriba
    ultimoInteract.set(p.id, t);
    const s = enCamaras.get(p.id);
    if (s && s.camEnPantalla !== s.camIdx) aplicarVistaCamara(p, s.camIdx, false);
    abrirMenuCamaras(p);
    return;
  }
  if (ev.itemStack?.typeId === "fnaf1:tablet_camaras") {
    ultimoInteract.set(p.id, t);
    entrarACamaras(p, false);
    return;
  }
  if (ev.itemStack?.typeId === "fnaf1:libro_custom") {
    ultimoInteract.set(p.id, t);
    entrarACuartoCustom(getCustomCtx(), p);
  }
});

suscribir("playerInteractWithEntity", (ev) => {
  const tid = ev.target?.typeId;
  if (
    tid !== "fnaf1:ventilador" &&
    tid !== "fnaf1:cortina_pirate" &&
    tid !== "fnaf1:tablet_ent" &&
    tid !== "fnaf1:telefono_ent" &&
    tid !== "fnaf1:pila_monitores_ent"
  ) return;
  if (hayCinematicaActiva()) return;
  const p = ev.player;
  const t = system.currentTick;
  if (t - (ultimoInteract.get(p.id) ?? -99) < 6) return;
  ultimoInteract.set(p.id, t);
  if (tid === "fnaf1:telefono_ent") {
    system.run(() => manejarClicTelefono(p));
    return;
  }
  if (tid === "fnaf1:pila_monitores_ent") {
    system.run(() => manejarClicMonitorCRT(getCineCtx(), p));
    return;
  }
  if (tid === "fnaf1:tablet_ent") {
    system.run(() => entrarACamaras(p, true));
    return;
  }
  if (tid === "fnaf1:cortina_pirate") {
    system.run(() => setFaseCortina(estado.faseCortina + 1, p));
    return;
  }
  if (estado.apagon) return;
  system.run(() => {
    setVentilador(!estado.ventiladorOn);
    sonido(ev.target.dimension, "random.click", ev.target.location, { volume: 0.85, pitch: estado.ventiladorOn ? 1.2 : 0.8 });
  });
});

// Subtítulos 3D vivos (rotan a 60-144 FPS hacia la cámara en el cliente; purga automática al expirar!)
system.runInterval(() => {
  if (llamadaActiva) actualizarSubtituloTelefono();
  if (entidadesVozActivas.length > 0) purgarEntidadesVozExpiradas();
}, 1);

// ── AMBIENTE VIVO DE LA OFICINA v9 (partículas fnaf1:* + sonidos fnaf1.* posicionales) ──
// Anclas en MAPA_FNAF1.efectosOficina (generadas por tools/fnaf1_estructura_v2.py).
const ambienteOficina = { proxPolvo: 0, proxZumbido: 0, proxAire: 0, proxGota: 0, proxTuberia: 0 };

function jugadorCercaOficina(radio = 26) {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return false;
  const c = absPos(MAPA_FNAF1.spawnJugador);
  for (const p of world.getPlayers()) {
    if (p.dimension.id !== dim.id) continue;
    if (enCamaras.has(p.id)) return true;
    const dx = p.location.x - c.x;
    const dz = p.location.z - c.z;
    if (dx * dx + dz * dz <= radio * radio) return true;
  }
  return false;
}

function setEstadoLampara(dim, encendida) {
  if (!dim || !estado.origen || !MAPA_FNAF1.lamparaOficina) return;
  try {
    const bl = dim.getBlock(absPos(MAPA_FNAF1.lamparaOficina));
    if (bl && bl.typeId === "fnaf1:lampara_oficina") {
      bl.setPermutation(bl.permutation.withState("fnaf1:encendida", encendida ? 1 : 0));
    }
  } catch {}
}

function chispazoOficina(dim, rel) {
  if (!dim || !rel) return;
  const p = absPos(rel);
  try { dim.spawnParticle("fnaf1:chispa", p); } catch {}
  try { dim.spawnParticle("fnaf1:destello", p); } catch {}
  sonidoOficina(dim, "fnaf1.chispa", p, { volume: 0.55, pitch: 0.9 + Math.random() * 0.25 });
}

function efectosVivosOficina() {
  const fx = MAPA_FNAF1.efectosOficina;
  const dim = getDimOficina();
  if (!fx || !dim || !estado.origen) return;
  if (!jugadorCercaOficina(36)) return;
  const t = system.currentTick;
  const conEnergia = !estado.apagon;

  // MODO DÍA ALEGRE (antes de empezar el juego): efectos luminosos cálidos y festivos, SIN ruidos tenebrosos!
  if (estado.modoLuz === "dia" && !estado.nocheActiva && !estado.apagon && !hayCinematicaActiva()) {
    if (t >= ambienteOficina.proxPolvo) {
      ambienteOficina.proxPolvo = t + 44;
      // v5: oficina, centro del comedor, mesas oeste/este y cueva pirata (posiciones del plano en mapa_coords.js)
      const puntosLuzDia = MAPA_FNAF1.efectosDia?.particulas ?? [
        { x: 27.5, y: 3.05, z: 45.1 }, { x: 27.5, y: 3.6, z: 17.0 }, { x: 21.5, y: 3.4, z: 15.0 },
        { x: 33.5, y: 3.4, z: 15.0 }, { x: 12.5, y: 3.3, z: 18.0 },
      ];
      for (const rel of puntosLuzDia) {
        try { dim.spawnParticle("fnaf1:luz_alegre", absPos(rel)); } catch {}
      }
      // Destellos suaves festivos en el Show Stage y frente al escenario!
      const destellos = MAPA_FNAF1.efectosDia?.destellos ?? [{ x: 27.5, y: 4.1, z: 5.5 }, { x: 27.5, y: 4.0, z: 13.5 }];
      for (const rel of destellos) {
        try { dim.spawnParticle("fnaf1:destello_escenario", absPos(rel)); } catch {}
      }
    }
    return;
  }

  // MODO NOCHE / APAGÓN: ambiente industrial tenebroso original de la Oficina v9
  // (El zumbido de balastro, el abanico y el aire de ventilación los lleva `actualizarAmbienteOficina` en reloj real!)
  // Motas de polvo flotando en el haz de la lámpara (emisor de 3.2 s renovado cada 3 s)
  if (conEnergia && t >= ambienteOficina.proxPolvo) {
    ambienteOficina.proxPolvo = t + 60;
    try { dim.spawnParticle("fnaf1:polvo_luz", absPos(fx.polvo)); } catch {}
  }
  // Gotera: la gota cae, salpica en la coladera y suena (sigue goteando aun en el apagón)
  if (t >= ambienteOficina.proxGota) {
    ambienteOficina.proxGota = t + 140 + Math.floor(Math.random() * 180);
    const g = fx.goteo;
    try { dim.spawnParticle("fnaf1:gota", absPos(g)); } catch {}
    const caida = Math.max(4, Math.round(Math.sqrt((2 * (g.y - g.suelo)) / 13.0) * 20));
    system.runTimeout(() => {
      const d2 = getDimOficina();
      if (!d2 || !estado.origen) return;
      const suelo = absPos({ x: g.x, y: g.suelo, z: g.z });
      try { d2.spawnParticle("fnaf1:salpicadura", suelo); } catch {}
      sonidoOficina(d2, "fnaf1.gota", suelo, { volume: 0.5, pitch: 0.9 + Math.random() * 0.25 });
    }, caida);
  }
  // Golpes, crujidos y tic-tac de dilatación en la tubería del techo (cada 25..60 s)
  if (t >= ambienteOficina.proxTuberia) {
    const primera = ambienteOficina.proxTuberia === 0;
    ambienteOficina.proxTuberia = t + 500 + Math.floor(Math.random() * 700);
    if (!primera) {
      const p = fx.tuberias[Math.floor(Math.random() * fx.tuberias.length)];
      sonidoOficina(dim, "fnaf1.tuberia", absPos(p), { volume: estado.apagon ? 0.7 : 0.5, pitch: 0.85 + Math.random() * 0.25 });
    }
  }
}

// ── BUCLE PRINCIPAL ──────────────────────────────────────────
let tickGlobal = 0;

system.runInterval(() => {
  tickGlobal += 2;
  avanzarRelojAudio();

  const bloqCam = bloqueoCamarasActivo();
  const todosJugadores = world.getPlayers();
  for (const p of todosJugadores) {
    const sesion = enCamaras.get(p.id);
    if (!sesion) continue;
    if (bloqCam) {
      salirDeCamaras(p, true);
      continue;
    }
    if (p.isSneaking) {
      salirDeCamaras(p);
      continue;
    }
    // Sincronizar la animación 3ra persona si entró un jugador nuevo mientras este seguía viendo cámaras
    const nuevosObservadores = todosJugadores.filter(
      (pl) => valida(pl) && pl.id !== p.id && !sesion.animVistoPor?.has(pl.id)
    );
    if (nuevosObservadores.length > 0) {
      iniciarAnimCamaraJugador(p, nuevosObservadores);
    }
    // Guardia de enfoque 3D: SOLO si terminó de abrir el monitor y NO está esperando el flash de cambio de cámara!
    if (!animAbriendoCam.has(p.id) && !sesion.cambiandoCam && sesion.camEnPantalla !== sesion.camIdx) {
      aplicarVistaCamara(p, sesion.camIdx, false);
    }
    const cam = MAPA_FNAF1.camaras[sesion.camIdx];
    if (!cam.audioOnly) {
      // Estática TV 3D EN VIVO frente al lente (alpha 0.085, 18 FPS): aparece al instante SOLO cuando
      // un animatrónico se mueve desde/hacia esta cámara, sin depender de clics ni de prender la luz!
      const vistaActiva =
        !animAbriendoCam.has(p.id) &&
        !sesion.cambiandoCam &&
        sesion.camEnPantalla === sesion.camIdx;
      if (vistaActiva) {
        if (hayInterferenciaEnCamara(sesion.camIdx)) {
          iniciarSonidoInterferenciaCamara(p, sesion, VOL_CIERRE_INTERFERENCIA);
          // Cortar la luz de cámara automáticamente si la distorsión está activa
          if (hayLuzActivaEnCamara(sesion.camIdx)) {
            apagarLuzCamaraEnCam(sesion.camIdx, false);
          }
          spawnStaticLenteCamara(getDimOficina(), sesion, cam, sesion.camIdx);
        } else if (sesion.volumenCierreInterferencia !== null) {
          const volume = sesion.volumenCierreInterferencia;
          detenerSonidoInterferenciaCamara(p, sesion);
          reproducirCierreInterferenciaCamara(p, cam, volume);
          try { p.runCommand("camera @s fade time 0.02 0.05 0.14 color 165 170 165"); } catch {}
        }
      }
      // Barrido ultra fluido nativo: 3.6s ease suave + 1.2s pausa en cada extremo (96 ticks = 4.8s)!
      sesion.panTicks = (sesion.panTicks ?? 0) + 2;
      if (sesion.panTicks >= 96) {
        sesion.panTicks = 0;
        sesion.dir = -(sesion.dir ?? 1);
        iniciarPaneoSuave(p, cam, sesion.dir);
      }
    }
  }

  // Transición suave gradual del velo oscuro en modo noche libre + detección rápida sin escrituras redundantes!
  if (estado.origen && estado.modoLuz !== "dia") {
    if (!estado.nocheActiva && !estado.apagon) {
      actualizarVeloOscuridad(false);
    } else if (enCamaras.size === 0 || hayJugadorEnOficina()) {
      if (tickGlobal % 60 === 0) {
        // Autoreparación silenciosa (omite bloques ya iguales -> 0 escrituras si está intacto)
        actualizarVeloOscuridad(true);
      } else if (tickGlobal % 4 === 0) {
        // Restaura al instante cuando termina el desvanecimiento del golpe en ventana (0 llamadas si no cambió)
        actualizarVeloOscuridad(false);
      }
    }
  }

  // Actualizar brillo de espera del teléfono, tele CRT, archivador secreto y luz de cámara!
  if (!llamadaActiva && tickGlobal % 20 === 0) {
    actualizarTelefonoBrillante(false);
    actualizarMonitorCRTBrillante(getCineCtx(), false);
    actualizarArchivadorCustom(getCustomCtx(), false);
  }
  // Eventos raros reales en partida + efectos del cajón secreto y Cuarto Negro Custom Night
  if (estado.origen) {
    tickCinematicasYEventos(getCineCtx());
    tickCuartoCustom(getCustomCtx(), tickGlobal);
  }
  if (lucesCamaraActivas.size > 0) {
    if (estado.apagon) {
      apagarLuzCamara(false);
    } else {
      for (const [pid, lz] of [...lucesCamaraActivas.entries()]) {
        if (system.currentTick >= lz.expiraTick || !enCamaras.has(pid)) {
          apagarLuzCamaraJugador(pid, false);
        }
      }
    }
  }

  // Zumbido fluorescente y parpadeo auténtico FNAF 1 en luces de pasillo (reloj real -> sin cortes!)
  const dim = getDimOficina();
  if (dim && !estado.apagon) {
    tickParpadeoLuzPasillo(dim);
    const ladoLuzOn = estado.luces.izq ? "izq" : (estado.luces.der ? "der" : null);
    if (ladoLuzOn) {
      if (relojAudioMs >= proxLuzZumbidoMs) {
        proxLuzZumbidoMs = relojAudioMs + 1950;
        sonidoOficina(dim, "fnaf1.luz_zumbido", absPos(MAPA_FNAF1.puertas[ladoLuzOn].botonLuz), { volume: 0.44, pitch: 0.98 + Math.random() * 0.04 });
      }
    }

    // 2. Chispitas doradas puras en disco ESTRICTAMENTE ENCIMA del auricular (+0.38 -> jamás atraviesan el teléfono!)
    if (estado.origen && !estado.nocheActiva && !llamadaActiva && !hayCinematicaActiva() && MAPA_FNAF1.telefono && tickGlobal % 4 === 0) {
      const tp = absPos(MAPA_FNAF1.telefono);
      try { dim.spawnParticle("fnaf1:brillo_oro", { x: tp.x + 0.5, y: tp.y + 0.38, z: tp.z + 0.5 }); } catch {}
    }
    // 2b. Chispitas doradas sobre la tele CRT (+1.58 > altura 1.50) SOLO si salió evento raro real!
    if (estado.origen && tickGlobal % 4 === 0) {
      tickParticulasCRT(getCineCtx());
    }

    // 3. Chispazos eléctricos (solo en modo noche/turno, jamás en modo día alegre!)
    const fx = MAPA_FNAF1.efectosOficina;
    if (estado.origen && estado.modoLuz !== "dia" && fx && (estado.energia < 35 || estado.puertas.izq || estado.puertas.der) && tickGlobal % 34 === 0 && Math.random() < 0.45) {
      const n = estado.energia < 20 ? fx.chispas.length : Math.min(2, fx.chispas.length);
      chispazoOficina(dim, fx.chispas[Math.floor(Math.random() * n)]);
    }

    // 4. Parpadeo tenso de la luz superior de la oficina cuando la batería cae <= 15% (con zumbido de arco)
    if (estado.origen && estado.nocheActiva && estado.energia <= 15 && MAPA_FNAF1.luzOficina && tickGlobal % 6 === 0) {
      try {
        const lp = dim.getBlock(absPos(MAPA_FNAF1.luzOficina));
        if (lp && (lp.typeId === "minecraft:air" || lp.typeId.startsWith("minecraft:light_block"))) {
          const cae = Math.random() < 0.25;
          const targetLp = cae ? "minecraft:light_block_6" : "minecraft:light_block_10";
          if (lp.typeId !== targetLp) lp.setType(targetLp);
          if (cae) {
            // La lámpara colgante (emite 13 por sí sola) también parpadea: foco, cono de luz y luz se cortan 2-4 ticks
            setEstadoLampara(dim, false);
            system.runTimeout(() => {
              if (!estado.apagon) setEstadoLampara(getDimOficina(), true);
            }, 2 + Math.floor(Math.random() * 3));
            if (MAPA_FNAF1.efectosOficina && Math.random() < 0.6) {
              sonidoOficina(dim, "fnaf1.lampara_parpadeo", absPos(MAPA_FNAF1.efectosOficina.zumbido), { volume: 0.45, pitch: 0.9 + Math.random() * 0.2 });
            }
          }
        }
      } catch {}
    }
  }

  // 5. Ambiente vivo de la oficina v9 (polvo en el haz, zumbido, aire, goteo, tuberías)
  efectosVivosOficina();

  // Loop continuo por jugador de música alegre diurna (reloj real -> nunca se corta ni espera 28s en silencio!)
  actualizarMusicaDia(false);

  // Loops perpetuos por jugador de oficina nocturna (abanico + balastro + aire, atenuados automáticamente en cámaras!)
  actualizarAmbienteOficina(false);

  // Música tenebrosa ambiental ocasional (y raro carrusel/circo lejano de FNAF 1 en noches 2+) durante el turno nocturno
  if (estado.nocheActiva && !estado.apagon && !llamadaActiva && tickGlobal % 960 === 0) {
    const rAmb = Math.random();
    if (estado.nocheNumero >= 2 && rAmb < 0.08) {
      reproducirSonidoGlobal("fnaf1.circo_lejano", 0.34, true);
    } else if (rAmb < 0.48) {
      reproducirSonidoGlobal("fnaf1.night_eerie", 0.55, true);
    }
  }

  // Energía, reloj físico LED, medidor de batería y HUD cada 10 ticks (0.5 s)
  if (tickGlobal % 10 === 0 && estado.origen) {
    let uso = 1;
    if (estado.puertas.izq) uso++;
    if (estado.puertas.der) uso++;
    if (estado.luces.izq || estado.luces.der) uso++;
    if (enCamaras.size > 0) uso++;
    uso = Math.min(4, uso);

    if (estado.nocheActiva && !estado.apagon) {
      // Economía de energía fiel a FNAF 1 (duración exacta: 12 AM = 90 s, 1–5 AM = 89 s -> 8m 55s):
      //   Barras de uso (1..4): escala lineal tipo FNAF 1 (0.09% / 0.18% / 0.27% / 0.36% por segundo;
      //   10% de margen justo sobre el 0.1%/barra de PC por los clics de UI en Bedrock).
      //   En multiplayer el consumo es IDÉNTICO al de 1 jugador (aunque ambos vean cámaras o luz a la vez!).
      //   Drenaje pasivo oculto por noche (EXACTO al código de FNAF 1):
      //     N1: 0 | N2: 0.1%/6s | N3: 0.1%/5s | N4: 0.1%/4s | N5, N6 y N7 Custom: 0.1%/3s
      const GASTO_POR_MEDIO_SEG = [0.045, 0.090, 0.135, 0.180];
      const extraCamLuz = lucesCamaraActivas.size > 0 ? 0.0175 : 0.0;
      const extraNoche =
        estado.nocheNumero >= 5 ? (0.1 / 6) :
        estado.nocheNumero === 4 ? (0.1 / 8) :
        estado.nocheNumero === 3 ? (0.1 / 10) :
        estado.nocheNumero === 2 ? (0.1 / 12) : 0.0;
      const gasto = (GASTO_POR_MEDIO_SEG[uso - 1] ?? 0.045) + extraCamLuz + extraNoche;
      estado.energia = Math.max(0, estado.energia - gasto);
      if (estado.energia <= 0) {
        activarApagon();
      } else {
        estado.ticksHora += 10;
        // Duración exacta oficial de FNAF 1: 12 AM = 90s (1800t), 1..5 AM = 89s (1780t) -> 8m 55s por noche!
        const durHoraTicks = estado.hora === 0 ? 1800 : 1780;
        if (estado.ticksHora >= durHoraTicks) {
          estado.ticksHora = 0;
          estado.hora++;
          aplicarNivelHora(estado.hora);
          actualizarRelojYPanelOficina(true);
          if (estado.hora >= 6) {
            const nocheSuperada = estado.nocheNumero;
            estado.nocheActiva = false;
            estado.ultimaCompletada = Math.max(estado.ultimaCompletada, nocheSuperada);
            estado.siguienteNoche = nocheSuperada >= 7 ? 1 : nocheSuperada + 1;
            guardarProgresoNoche();
            guardarTurnoActivo(false);
            limpiarEasterEggsMundo(getCineCtx());
            detenerMusicaFnaf(true);
            detenerLlamadaTelefono(true);
            apagarLuzCamara(true);
            desmontarDeAsientos(dim);
            for (const p of world.getPlayers()) {
              if (enCamaras.has(p.id)) salirDeCamaras(p, true);
            }
            const sigTxt =
              estado.siguienteNoche >= 7
                ? "§c¡Desbloqueaste la Noche 7 (Custom Night)! Usa el teléfono brillante."
                : estado.siguienteNoche === 6
                ? "§6¡Desbloqueaste la Noche 6 (Tiempo Extra / Overtime)! Usa el teléfono brillante."
                : `§eEl teléfono brilla para continuar la Noche ${estado.siguienteNoche}!`;

            // Cinemática oficial 5 AM -> 6 AM + campana + niños + Cheques N5/N6 o Carta Despido N7!
            reproducirCinematica6AM(getCineCtx(), nocheSuperada, () => {
              setPuerta("izq", false, true);
              setPuerta("der", false, true);
              setLuzPasillo("izq", false, true);
              setLuzPasillo("der", false, true);
              aplicarModoLuz("dia");
              actualizarTopesPuertas();
              actualizarRelojYPanelOficina(true);
              reiniciarAnimatronicos(getAnimCtx(), estado.siguienteNoche);
              // Tirada REAL de evento raro en la tele CRT tras terminar el turno (~94.9% NO brilla!)
              tirarEventoCRTPorProbabilidadReal(getCineCtx(), "victoria");
              actualizarTelefonoBrillante(true);
              actualizarMonitorCRTBrillante(getCineCtx(), true);
              actualizarArchivadorCustom(getCustomCtx(), true);
              iniciarMusicaDia();
              for (const p of world.getPlayers()) {
                if (!valida(p) || (dim && p.dimension.id !== dim.id)) continue;
                p.sendMessage(`§a[FNAF 1] §f¡Noche ${nocheSuperada} superada! ${sigTxt}`);
              }
            });
          } else {
            const cBell = absPos(MAPA_FNAF1.spawnJugador);
            for (const p of world.getPlayers()) {
              if (!valida(p) || (dim && p.dimension.id !== dim.id) || estaEnCuartoCustom(p.id)) continue;
              const dx = p.location.x - cBell.x;
              const dz = p.location.z - cBell.z;
              if (dx * dx + dz * dz > 10000 && !enCamaras.has(p.id)) continue;
              sonidoJugador(p, "note.bell", { volume: 0.7, pitch: 1.0 });
            }
            if ((estado.hora === 2 || estado.hora === 4) && !llamadaActiva) {
              reproducirSonidoGlobal("fnaf1.night_eerie", 0.62, true);
            }
          }
        }
      }
      actualizarRelojYPanelOficina(false);
    }

    if (!hayCinematicaActiva()) {
      const centro = absPos(MAPA_FNAF1.spawnJugador);
      const horaTxt = estado.hora === 0 ? "12 AM" : `${estado.hora} AM`;
      const barrasCol = uso === 1 ? "§a█§8███" : uso === 2 ? "§a██§8██" : uso === 3 ? "§e███§8█" : "§c████";
      const pct = Math.ceil(estado.energia);
      const colE = pct > 40 ? "§a" : pct > 15 ? "§e" : "§c";

      for (const p of world.getPlayers()) {
        if (p.dimension.id !== dim?.id) continue;
        const dx = p.location.x - centro.x;
        const dz = p.location.z - centro.z;
        if (dx * dx + dz * dz > 1600 && !enCamaras.has(p.id)) continue;

        const ses = enCamaras.get(p.id);
        if (ses?.mostrandoMapa) continue;
        if (ses) {
          const cam = MAPA_FNAF1.camaras[ses.camIdx];
          p.onScreenDisplay.setActionBar(
            `§c● ${cam.id} §7(${cam.nombre})  §8|  §f${horaTxt}  §8|  §7Energía: ${colE}${pct}%  ${barrasCol}  §8|  §eClic der: Mapa  §bShift: Salir`
          );
        } else if (estado.nocheActiva || estado.apagon) {
          const nLbl = estado.nocheNumero >= 7 ? "Custom" : estado.nocheNumero === 6 ? "6 (OT)" : String(estado.nocheNumero);
          p.onScreenDisplay.setActionBar(
            `§7Noche ${nLbl}  §8|  §f${horaTxt}  §8|  §7Energía: ${colE}${pct}%  §7Uso: ${barrasCol}`
          );
        }
      }
    }
  }
}, 2);

// ── RECUPERACIÓN OFICIAL AL CERRAR / SALIR DE LA PARTIDA EN MEDIO DE UNA NOCHE ──
// (NO afecta jamás a la PAUSA en un jugador: al pausar el runtime JS sigue intacto y `playerLeave` NO se dispara.)
function cancelarReconciliacionDia() {
  reconciliacionDiaPendiente = false;
  reconciliacionOficinaLista = false;
  reconciliacionAnimListos = false;
  if (reconciliacionTimerId !== null) {
    try { system.clearRun(reconciliacionTimerId); } catch {}
    reconciliacionTimerId = null;
  }
}

function asegurarTickingAreaPizzeria() {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return;
  const lote = MAPA_FNAF1.lote ?? { x0: 0, y0: 0, z0: 0, x1: 54, y1: 7, z1: 53 };
  try {
    dim.runCommand(
      `tickingarea add ${estado.origen.x + lote.x0} 0 ${estado.origen.z + lote.z0} ${estado.origen.x + lote.x1} 0 ${estado.origen.z + lote.z1} fnaf1_pizzeria true`
    );
  } catch {}
}

function refrescarPropsDoradosOficina() {
  const okTel = actualizarTelefonoBrillante(true);
  const okCrt = actualizarMonitorCRTBrillante(getCineCtx(), true);
  const okArch = actualizarArchivadorCustom(getCustomCtx(), true);
  return okTel && okCrt && okArch;
}

function limpiarEstadoJugadorAlEntrar(jugador) {
  if (!valida(jugador)) return;
  setHudCamaras(jugador, false);
  if (!hayCinematicaActiva() && !hayJumpscareActivo()) {
    limpiarAnimMonitor(jugador, true);
    try { jugador.runCommand("camera @s clear"); } catch {}
    try { jugador.runCommand("inputpermission set @s movement enabled"); } catch {}
    try { jugador.removeEffect("invisibility"); } catch {}
    try { jugador.removeEffect("darkness"); } catch {}
    try { jugador.removeEffect("night_vision"); } catch {}
  }
  limpiarFogJugador(jugador);
  musicaDiaActiva.delete(jugador.id);
  detenerAmbienteOficinaJugador(jugador);
  if (estado.origen) {
    rescatarSiEnCuartoCustom(getCustomCtx(), jugador);
  }
}

function intentarReconciliarInicioDia() {
  if (!reconciliacionDiaPendiente || !estado.origen) {
    cancelarReconciliacionDia();
    return true;
  }
  if (estado.nocheActiva || estado.apagon || hayCinematicaActiva() || hayJumpscareActivo()) {
    cancelarReconciliacionDia();
    return false;
  }
  const dim = getDimOficina();
  if (!dim) return false;

  const oficinaCargada = Boolean(
    bloqueDisponible(dim, absPos(MAPA_FNAF1.spawnJugador)) &&
    bloqueDisponible(dim, absPos(MAPA_FNAF1.puertas.izq.botonPuerta)) &&
    bloqueDisponible(dim, absPos(MAPA_FNAF1.puertas.der.botonPuerta))
  );
  if (!oficinaCargada) return false;

  // Paso A: restaurar INMEDIATAMENTE la oficina (puertas abiertas, sin bloques invisibles, sin velo negro, luces ON, brillos dorados!)
  if (!reconciliacionOficinaLista) {
    migrarTabletBloqueAEntidad();
    desmontarDeAsientos(dim);
    limpiarEntidadesTextoTelefono();
    limpiarEntidadesVozTelefono(false);
    const okP1 = setPuerta("izq", false, true);
    const okP2 = setPuerta("der", false, true);
    const okTopes = actualizarTopesPuertas();
    setLuzPasillo("izq", false, true);
    setLuzPasillo("der", false, true);
    const okFan = setVentilador(true);
    const okVelo = actualizarVeloOscuridad(true);
    const okVidrio = repararVidrios(getAnimCtx());
    const okReloj = actualizarRelojYPanelOficina(true);
    const okDorados = refrescarPropsDoradosOficina();
    limpiarGoldenFreddy(getCineCtx());
    if (okP1 && okP2 && okTopes && okFan && okVelo && okVidrio && okReloj && okDorados) {
      reconciliacionOficinaLista = true;
    }
  }

  // Paso B: devolver los 4 animatrónicos a su pose diurna en cuanto carguen Show Stage y Pirate Cove
  // (sin depender de que el borde lejano del estacionamiento exterior esté cargado todavía!)
  const okCortina = setFaseCortina(0, null, true);
  if (!reconciliacionAnimListos && okCortina && bloqueDisponible(dim, absPos({ x: 27, y: 4, z: 5 }))) {
    reiniciarAnimatronicos(getAnimCtx(), estado.siguienteNoche);
    reconciliacionAnimListos = true;
  }

  // Paso C: restaurar toda la pizzería (luces residuales de cámaras/pasillos, luces de día, escenario, exterior, easter eggs)
  const okRes = limpiarLucesResidualesDia(dim);
  const okLuz = aplicarModoLuz("dia", false);
  const okEggs = limpiarEasterEggsMundo(getCineCtx());
  asegurarPuertaEntrada(dim, absPos);
  asegurarPeluchesPizzeria();

  if (reconciliacionOficinaLista && reconciliacionAnimListos && okRes && okLuz && okEggs && okCortina) {
    actualizarTopesPuertas();
    actualizarVeloOscuridad(true);
    refrescarPropsDoradosOficina();
    detenerAmbienteOficinaTodos();
    actualizarMusicaDia(false);
    cancelarReconciliacionDia();
    if (turnoInterrumpidoNoche === null) {
      guardarTurnoActivo(false);
    }
    return true;
  }
  return false;
}

function programarReconciliacionDia() {
  if (!estado.origen) return;
  reconciliacionDiaPendiente = true;
  reconciliacionOficinaLista = false;
  reconciliacionAnimListos = false;
  asegurarTickingAreaPizzeria();
  if (reconciliacionTimerId !== null) {
    try { system.clearRun(reconciliacionTimerId); } catch {}
    reconciliacionTimerId = null;
  }
  if (intentarReconciliarInicioDia()) return;
  let intentos = 0;
  reconciliacionTimerId = system.runInterval(() => {
    intentos++;
    // Tras 20 intentos rápidos (10s), espaciar a cada 3s si el jugador está lejos de la pizzería
    if (intentos > 20 && intentos % 6 !== 0) return;
    intentarReconciliarInicioDia();
  }, 10);
}

// Cancelación oficial cuando TODOS los jugadores salen de la partida en medio de una noche/apagón/cinemática
// (p. ej. servidor persistente/Realm o justo antes de cerrar mundo). Jamás se ejecuta al pausar en un jugador!
function cancelarNochePorAbandono() {
  const nocheAbandonada = estado.nocheNumero || estado.siguienteNoche || 1;
  cancelarEventosAnimatronicos(getAnimCtx());
  if (hayCinematicaActiva()) cancelarCinematicaActiva(getCineCtx());
  estado.nocheActiva = false;
  estado.apagon = false;
  estado.energia = 100.0;
  estado.hora = 0;
  estado.ticksHora = 0;
  estado.modoLuz = "dia";
  detenerMusicaFnaf(true);
  detenerLlamadaTelefono(true);
  apagarLuzCamara(true);
  turnoInterrumpidoNoche = nocheAbandonada;
  guardarTurnoActivo(false, nocheAbandonada, true);
  programarReconciliacionDia();
}

function notificarSiTurnoInterrumpido(jugador) {
  if (turnoInterrumpidoNoche === null || !valida(jugador)) return;
  const n = turnoInterrumpidoNoche;
  turnoInterrumpidoNoche = null;
  if (!reconciliacionDiaPendiente) guardarTurnoActivo(false);
  const nLbl = n >= 7 ? "Custom Night" : n === 6 ? "Noche 6 (Overtime)" : `Noche ${n}`;
  try {
    jugador.sendMessage(
      `§e[FNAF 1] §fSaliste antes de terminar la §e${nLbl}§f. La pizzería volvió a §amodo día §fpara intentarla de nuevo desde el teléfono.`
    );
  } catch {}
}

suscribir("playerLeave", (ev) => {
  if (ev?.playerId) {
    limpiarAnimMonitor(ev.playerId, false);
    apagarLuzCamaraJugador(ev.playerId, true);
    const sesLeave = enCamaras.get(ev.playerId);
    if (sesLeave?.instInterferenciaCam) {
      try { sesLeave.instInterferenciaCam.stop(); } catch {}
      sesLeave.instInterferenciaCam = null;
    }
    enCamaras.delete(ev.playerId);
    menuCamAbierto.delete(ev.playerId);
    formCamDescartado.delete(ev.playerId);
    ultimaCamPorJugador.delete(ev.playerId);
    ultimoInteract.delete(ev.playerId);
    ultimoTabletAccion.delete(ev.playerId);
    proteccionEscritorioHasta.delete(ev.playerId);
    fogActualJugador.delete(ev.playerId);
    musicaDiaActiva.delete(ev.playerId);
    detenerAmbienteOficinaPorId(ev.playerId, null);
    limpiarJugadorCuartoCustom(ev.playerId);
    const restantes = world.getPlayers().filter((p) => valida(p) && p.id !== ev.playerId);
    if (restantes.length === 0) {
      if (estado.nocheActiva || estado.apagon || hayCinematicaActiva() || hayJumpscareActivo()) {
        cancelarNochePorAbandono();
      }
    }
  }
});

suscribir("playerSpawn", (ev) => {
  if (ev?.player && ev.initialSpawn) {
    const pSpawn = ev.player;
    const pid = pSpawn.id;
    limpiarEstadoJugadorAlEntrar(pSpawn);
    if (estado.origen) {
      const enDiaLibre = !estado.nocheActiva && !estado.apagon && !hayCinematicaActiva() && !hayJumpscareActivo();
      if (enDiaLibre) {
        for (const snd of [
          "fnaf1.ambience_office", "fnaf1.oficina_zumbido", "fnaf1.ventilacion_aire",
          "fnaf1.ambience_office_cam", "fnaf1.oficina_zumbido_cam", "fnaf1.ventilacion_aire_cam",
          "fnaf1.night_eerie", "fnaf1.night_eerie_cam", "fnaf1.circo_lejano", "fnaf1.circo_lejano_cam", "fnaf1.toreador_musicbox",
          "fnaf1.luz_zumbido", "fnaf1.luz_zumbido_cam", "fnaf1.paso_luz", "fnaf1.paso_luz_rapido", "fnaf1.custom_room_music",
        ]) {
          try { pSpawn.runCommand(`stopsound @s ${snd}`); } catch {}
        }
        if (reconciliacionDiaPendiente) intentarReconciliarInicioDia();
      } else if (estado.nocheActiva && !hayCinematicaActiva() && !hayJumpscareActivo()) {
        // Multiplayer: si un compañero reconecta a mitad de una noche activa estando fuera de la oficina, traerlo dentro
        const dimOf = getDimOficina();
        if (dimOf && pSpawn.dimension.id === dimOf.id) {
          const rx = pSpawn.location.x - estado.origen.x;
          const ry = pSpawn.location.y - estado.origen.y;
          const rz = pSpawn.location.z - estado.origen.z;
          const cercaPiz = rx >= -4 && rx <= 85 && rz >= -6 && rz <= 60;
          const fueraOf = rx < 20.2 || rx > 34.8 || rz < 42.2 || rz > 50.8 || ry < -0.5 || ry > 4.5;
          if (cercaPiz && fueraOf) {
            const dst = posicionSpawnOficina(1);
            if (dst) {
              try {
                pSpawn.teleport(dst, {
                  dimension: dimOf,
                  rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw },
                });
              } catch {}
            }
          }
        }
      }

      system.runTimeout(() => {
        const pl = world.getPlayers().find((x) => x.id === pid);
        if (!pl || !valida(pl)) return;
        if (reconciliacionDiaPendiente) intentarReconciliarInicioDia();
        actualizarNieblaJugador(pl, true);
      }, 10);

      // Tras cargar completamente el cliente al entrar al mundo, asegurar niebla, brillos dorados y música limpios
      system.runTimeout(() => {
        if (!estado.origen || estado.apagon || hayCinematicaActiva()) return;
        const pl = world.getPlayers().find((x) => x.id === pid);
        if (!pl || !valida(pl) || estaEnCuartoCustom(pid)) return;
        if (estado.modoLuz === "dia" && !estado.nocheActiva) {
          if (reconciliacionDiaPendiente) intentarReconciliarInicioDia();
          refrescarPropsDoradosOficina();
          actualizarNieblaJugador(pl, true);
          musicaDiaActiva.delete(pid);
          actualizarMusicaDia(false);
          notificarSiTurnoInterrumpido(pl);
        } else if (estado.modoLuz !== "dia") {
          actualizarNieblaJugador(pl, true);
          detenerAmbienteOficinaJugador(pl);
          system.runTimeout(() => actualizarAmbienteOficina(false), 2);
        }
      }, 25);
    }
  }
});

// ── CONTEXTOS COMPARTIDOS CON ANIMATRÓNICOS Y CINEMÁTICAS ────
let _animCtx = null;
function getAnimCtx() {
  if (!_animCtx) {
    _animCtx = {
      estado,
      enCamaras,
      absPos,
      getDimOficina,
      sonido,
      sonidoJugador,
      salirDeCamaras,
      limpiarAnimMonitor,
      detenerLlamadaTelefono,
      desmontarDeAsientos,
      estaEnCuartoCustom,
      sacarTodosDeCuartoCustom: () => sacarTodosDeCuartoCustom(getCustomCtx(), false),
      aplicarModoLuz,
      actualizarVeloOscuridad,
      actualizarTopesPuertas,
      getNivelLuzPasillo,
      setVentilador,
      setFaseCortina,
      notificarInterferenciaCamara,
      hayCinematicaActiva,
      iniciarCinematicaGameOver: (cid, alTerminar) => reproducirCinematicaGameOver(getCineCtx(), cid, alTerminar),
      onFinMuerteADia: (nocheNum) => {
        estado.nocheActiva = false;
        estado.apagon = false;
        estado.energia = 100.0;
        estado.hora = 0;
        estado.ticksHora = 0;
        setPuerta("izq", false, true);
        setPuerta("der", false, true);
        setLuzPasillo("izq", false, true);
        setLuzPasillo("der", false, true);
        aplicarModoLuz("dia");
        actualizarTopesPuertas();
        setVentilador(true);
        actualizarRelojYPanelOficina(true);
        reiniciarAnimatronicos(getAnimCtx(), nocheNum ?? estado.nocheNumero);
        actualizarTelefonoBrillante(true);
        actualizarMonitorCRTBrillante(getCineCtx(), true);
        actualizarArchivadorCustom(getCustomCtx(), true);
        guardarTurnoActivo(false);
        iniciarMusicaDia();
      },
    };
  }
  return _animCtx;
}

let _cineCtx = null;
function getCineCtx() {
  if (!_cineCtx) {
    _cineCtx = {
      estado,
      enCamaras,
      absPos,
      getDimOficina,
      sonido,
      sonidoJugador,
      salirDeCamaras,
      estaAbriendoCamaras: (pid) => animAbriendoCam.has(pid),
      estaEnCuartoCustom,
      detenerMusicaFnaf,
      limpiarAnimMonitor,
      detenerLlamadaTelefono,
      actualizarTelefonoBrillante,
      actualizarNieblaTodos,
      setFreddyMirandoCamara,
      reiniciarTrasMuerte: () => {
        estado.nocheActiva = false;
        estado.apagon = false;
        estado.energia = 100.0;
        estado.hora = 0;
        estado.ticksHora = 0;
        setPuerta("izq", false, true);
        setPuerta("der", false, true);
        setLuzPasillo("izq", false, true);
        setLuzPasillo("der", false, true);
        aplicarModoLuz("dia");
        actualizarTopesPuertas();
        setVentilador(true);
        actualizarRelojYPanelOficina(true);
        reiniciarAnimatronicos(getAnimCtx(), estado.nocheNumero);
        tirarEventoCRTPorProbabilidadReal(getCineCtx(), "muerte");
        actualizarTelefonoBrillante(true);
        actualizarMonitorCRTBrillante(getCineCtx(), true);
        actualizarArchivadorCustom(getCustomCtx(), true);
        guardarTurnoActivo(false);
        iniciarMusicaDia();
      },
    };
  }
  return _cineCtx;
}

let _customCtx = null;
function getCustomCtx() {
  if (!_customCtx) {
    _customCtx = {
      estado,
      enCamaras,
      absPos,
      getDimOficina,
      sonido,
      sonidoJugador,
      salirDeCamaras,
      estaAbriendoCamaras: (pid) => animAbriendoCam.has(pid),
      detenerMusicaFnaf,
      detenerMusicaDiaJugador,
      actualizarMusicaDia,
      detenerLlamadaTelefono,
      iniciarMusicaDia,
      actualizarNieblaJugador,
      posicionSpawnOficina,
      hayCinematicaActiva,
      disparar1987: () => {
        consumirEventoCRTAlUsarTelefono(getCineCtx());
        dispararCreepyEndGoldenFreddy(getCineCtx(), "1987");
      },
      iniciarNocheCustom: (jugador, ai) => {
        iniciarNoche(jugador, 7, ai, true);
      },
    };
  }
  return _customCtx;
}

// ── DESPACHADOR UNIFICADO DE COMANDOS (/fnaf:... Y /scriptevent) ──
function mostrarAyudaComandos(player) {
  player.sendMessage("§6═════ §eComandos rápidos FNAF 1 §6═════");
  player.sendMessage("  §e/fnaf:pizzeria §7— Construye o reconstruye la pizzería");
  player.sendMessage("  §e/fnaf:noche [1-7] §7— Inicia Noche 1..6 o abre Noche 7");
  player.sendMessage("  §e/fnaf:caja §7— Activa el cajón dorado / libro (Noche 7)");
  player.sendMessage("  §e/fnaf:modo20 §7— Lanza directo Noche 4/20 al máximo");
  player.sendMessage("  §e/fnaf:dia §8| §e/fnaf:oscuro §8| §e/fnaf:reiniciar §7— Luz y reinicio");
  player.sendMessage("  §e/fnaf:afuera §8| §e/fnaf:apagon §8| §e/fnaf:cortina §7— Atajos");
  player.sendMessage("  §e/fnaf:foxy §8| §e/fnaf:golden §8| §e/fnaf:alucinacion §7— Eventos");
  player.sendMessage("  §e/fnaf:tele [1-N] §8| §e/fnaf:cartel <2b|4b> <n> §8| §e/fnaf:video [tipo]");
  player.sendMessage("  §e/fnaf:llamar [1-6] §8| §e/fnaf:objetos §8| §e/fnaf:subtitulos §8| §e/fnaf:letra");
}

function darObjetosFnaf(player) {
  const inv = player.getComponent("minecraft:inventory")?.container;
  if (!inv) return;
  const lista = [
    ["fnaf1:tablet_camaras", 1],
    ["fnaf1:tablet_mesa", 2],
    ["fnaf1:cortina_estrellas", 16],
    ["fnaf1:mesa_fiesta", 8],
    ["fnaf1:pizza_mesa", 8],
    ["fnaf1:cajas_pizza", 8],
    ["fnaf1:silla_fiesta", 8],
    ["fnaf1:silla_oficina", 2],
    ["fnaf1:cabeza_repuesto", 4],
    ["fnaf1:cubeta_trapeador", 4],
    ["fnaf1:caja_electrica", 4],
    ["fnaf1:cables_techo", 8],
    ["fnaf1:letrero_banos", 4],
    ["fnaf1:boton_puerta", 4],
    ["fnaf1:boton_luz", 4],
    ["fnaf1:monitor", 2],
    ["fnaf1:pila_monitores", 2],
    ["fnaf1:poster_celebrate", 4],
    ["fnaf1:poster_reglas", 4],
    ["fnaf1:dibujos_ninos", 4],
    ["fnaf1:cartel_pirate", 2],
    ["fnaf1:cupcake", 2],
    ["fnaf1:telefono", 2],
    ["fnaf1:lampara_oficina", 4],
    ["fnaf1:vaso_papeles", 4],
    ["fnaf1:basura_oficina", 4],
    ["fnaf1:altavoz_pared", 4],
    ["fnaf1:estante_oficina", 4],
    ["fnaf1:archivador_oficina", 4],
    ["fnaf1:ducto_ventilacion", 4],
    ["fnaf1:tapete_oficina", 16],
    ["fnaf1:cables_pared", 8],
    ["fnaf1:reloj_pared", 4],
    ["fnaf1:reloj_hora", 4],
    ["fnaf1:panel_energia", 4],
    ["fnaf1:vidrio_oficina", 16],
    ["fnaf1:escritorio_oficina", 8],
    ["fnaf1:piso_oficina", 32],
    ["fnaf1:pared_oficina", 32],
    ["fnaf1:franja_oficina", 16],
    ["fnaf1:zocalo_oficina", 16],
    ["fnaf1:techo_oficina", 16],
    ["fnaf1:marco_acero", 16],
    ["fnaf1:poster_celebrate_grande", 2],
    ["fnaf1:dibujos_pared", 4],
    ["fnaf1:papeles_suelo", 8],
    ["fnaf1:notas_pared", 8],
    ["fnaf1:estrellas_esquina", 8],
    ["fnaf1:cables_colgantes", 8],
    ["fnaf1:tablero_corcho", 2],
    ["fnaf1:extintor", 2],
    ["fnaf1:teclado_mesa", 2],
    ["fnaf1:papeles_mesa", 2],
    ["fnaf1:viga_techo", 8],
    ["fnaf1:tuberia_techo", 8],
    ["fnaf1:bandeja_cables", 8],
    ["fnaf1:columna_esquina", 8],
    ["fnaf1:motor_puerta", 4],
    ["fnaf1:repisa_ventana", 4],
    ["fnaf1:dintel_ventana", 4],
    ["fnaf1:camara_techo", 8],
    ["fnaf1:banderines", 8],
    ["fnaf1:estrella_techo", 8],
    ["fnaf1:piso_ajedrez", 32],
    ["fnaf1:pared_pizzeria", 32],
    ["fnaf1:pared_oscura", 32],
  ];
  for (const [id, n] of lista) {
    try { inv.addItem(new ItemStack(id, n)); } catch {}
  }
  player.sendMessage("§a[FNAF 1] §f¡Recibiste todos los bloques y objetos 3D de Freddy Fazbear's Pizza!");
}

function ejecutarComandoFnaf(player, cmd, arg1, arg2) {
  switch (cmd) {
    case "ayuda":
      mostrarAyudaComandos(player);
      return;
    case "pizzeria":
    case "construir":
      construirPizzeria(player);
      return;
    case "noche": {
      const n = Number.isFinite(Number(arg1)) ? parseInt(arg1, 10) : 1;
      if (n >= 7) abrirMenuCustomNight(player);
      else iniciarNoche(player, Math.max(1, Math.min(6, n || 1)));
      return;
    }
    case "noche1": iniciarNoche(player, 1); return;
    case "noche2": iniciarNoche(player, 2); return;
    case "noche3": iniciarNoche(player, 3); return;
    case "noche4": iniciarNoche(player, 4); return;
    case "noche5": iniciarNoche(player, 5); return;
    case "noche6":
    case "overtime": iniciarNoche(player, 6); return;
    case "custom":
    case "noche7": abrirMenuCustomNight(player); return;
    case "caja":
    case "cajon":
    case "libro":
      activarCajonDoradoCustom(getCustomCtx(), player);
      return;
    case "modo20":
    case "agresivo":
    case "20":
      iniciarNoche(player, 7, { freddy: 20, bonnie: 20, chica: 20, foxy: 20 }, true);
      return;
    case "golden":
    case "golden_freddy":
      activarPosterGoldenFreddy(getCineCtx());
      if (!enCamaras.has(player.id)) {
        spawnearGoldenFreddyOficina(getCineCtx());
        player.sendMessage("§e[FNAF 1] §6¡Golden Freddy apareció en tu oficina! §7Levanta la Tablet en <4s o te atrapará.");
      } else {
        player.sendMessage("§e[FNAF 1] §6Póster de Golden Freddy activado en CAM 2B. §7Baja el monitor para verlo en la oficina.");
      }
      return;
    case "alucinacion":
      dispararAlucinacion(getCineCtx());
      return;
    case "tele":
    case "evento_crt": {
      const raw = (arg1 !== undefined && arg1 !== null) ? String(arg1).trim().toLowerCase() : "";
      if (!raw) {
        player.sendMessage(`§6[Tele CRT] §fHay §e${CATALOGO_CRT.length} §fcinemáticas. Usa §e/fnaf:tele <1-${CATALOGO_CRT.length}>§f:`);
        for (const c of CATALOGO_CRT) {
          player.sendMessage(`  §e${c.num} §8· §f${c.nombre}`);
        }
        return;
      }
      const item = forzarEventoCRT(getCineCtx(), raw);
      if (item) {
        if (estado.nocheActiva || estado.apagon) {
          player.sendMessage(`§6[Tele CRT ${item.num}/${CATALOGO_CRT.length}] §f${item.nombre} §7cargada (termina la noche o usa §f/fnaf:dia §7para que brille la tele).`);
        } else {
          player.sendMessage(`§6[Tele CRT ${item.num}/${CATALOGO_CRT.length}] §f${item.nombre} §a¡Tele iluminada! §7Haz clic en la tele para verla.`);
        }
      } else {
        player.sendMessage(`§c[Tele CRT] §7Usa un número del §f1 §7al §f${CATALOGO_CRT.length}§7: §e/fnaf:tele 1`);
      }
      return;
    }
    case "cartel":
    case "posters": {
      let cam = arg1 !== undefined ? String(arg1).trim() : "";
      let varStr = arg2 !== undefined ? String(arg2).trim() : "";
      if (!varStr && cam.includes(" ")) {
        const partes = cam.split(/\s+/).filter(Boolean);
        cam = partes[0] ?? "";
        varStr = partes[1] ?? "";
      }
      if (!cam || !varStr) {
        player.sendMessage("§6[Carteles CAM 2B / 4B] §fUsa §e/fnaf:cartel <2b|4b> <numero>§f:");
        player.sendMessage("  §e2b 0 §8· §fFreddy normal  §8| §e2b 1 §8· §fHead Rip  §8| §e2b 2 §8· §fGolden Freddy");
        player.sendMessage("  §e4b 0 §8· §fRules for Safety  §8| §e4b 1..4 §8· §fPeriódicos #1-#4");
        return;
      }
      const res = forzarCartelCamara(getCineCtx(), cam, varStr);
      if (res) player.sendMessage(`§6[${res.cam}] §aCartel cambiado -> §f${res.nombre}`);
      else player.sendMessage("§c[Carteles] §7Usa §e2b 0..2 §7o §e4b 0..4");
      return;
    }
    case "video":
    case "cinematica": {
      const arg = (arg1 ? String(arg1).trim() : "intro").toLowerCase();
      if (arg === "intro") reproducirCinematicaIntro(getCineCtx());
      else if (arg === "noche") reproducirTarjetaNoche(getCineCtx(), estado.nocheNumero || 1);
      else if (arg === "6am") reproducirCinematica6AM(getCineCtx(), 1);
      else if (arg === "muerte" || arg === "gameover") reproducirCinematicaGameOver(getCineCtx(), "freddy");
      else if (arg === "n5") reproducirCinematicaFinal(getCineCtx(), 5);
      else if (arg === "n6") reproducirCinematicaFinal(getCineCtx(), 6);
      else if (arg === "n7") reproducirCinematicaFinal(getCineCtx(), 7);
      else player.sendMessage("§c[FNAF 1] §7Videos: §fintro, noche, 6am, muerte, n5, n6, n7");
      return;
    }
    case "foxy":
      forzarCorridaFoxy(getAnimCtx(), player);
      return;
    case "llamar": {
      const n = Math.max(1, Math.min(6, parseInt(String(arg1 ?? ""), 10) || estado.nocheNumero || 1));
      iniciarLlamadaTelefono(n);
      return;
    }
    case "subtitulos":
    case "subs": {
      const v = parseInt(String(arg1 ?? ""), 10);
      if (Number.isFinite(v)) {
        subDesfaseMs = Math.max(-500, Math.min(1500, v));
        try { world.setDynamicProperty(PROP_SUB_DESFASE, subDesfaseMs); } catch {}
      }
      player.sendMessage(`§a[FNAF 1] §fDesfase de subtítulos del teléfono: §e${subDesfaseMs} ms §7(ej. /fnaf:subtitulos 150)`);
      return;
    }
    case "letra":
    case "subs_tam": {
      const v = parseFloat(String(arg1 ?? ""));
      if (Number.isFinite(v)) {
        vozEscala = Math.max(0.5, Math.min(2.5, v));
        try { world.setDynamicProperty(PROP_SUB_TAM, vozEscala); } catch {}
      }
      player.sendMessage(`§a[FNAF 1] §fTamaño de las letras de la voz: §e${vozEscala.toFixed(2)}x §7(ej. /fnaf:letra 1.3)`);
      return;
    }
    case "reiniciar":
    case "reset":
      cancelarReconciliacionDia();
      turnoInterrumpidoNoche = null;
      guardarTurnoActivo(false);
      cancelarEventosAnimatronicos(getAnimCtx());
      cancelarCinematicaActiva(getCineCtx());
      limpiarEasterEggsMundo(getCineCtx());
      estado.nocheActiva = false;
      estado.apagon = false;
      estado.energia = 100.0;
      estado.hora = 0;
      estado.ticksHora = 0;
      detenerMusicaFnaf(true);
      detenerLlamadaTelefono(true);
      apagarLuzCamara(true);
      setPuerta("izq", false, true);
      setPuerta("der", false, true);
      setLuzPasillo("izq", false, true);
      setLuzPasillo("der", false, true);
      actualizarTopesPuertas();
      limpiarLucesResidualesDia();
      setVentilador(true);
      aplicarModoLuz("dia");
      actualizarRelojYPanelOficina(true);
      actualizarTelefonoBrillante(true);
      actualizarMonitorCRTBrillante(getCineCtx(), true);
      actualizarArchivadorCustom(getCustomCtx(), true);
      iniciarMusicaDia();
      reiniciarAnimatronicos(getAnimCtx(), estado.siguienteNoche);
      player.sendMessage("§a[FNAF 1] §fAnimatrónicos devueltos al Show Stage / Pirate Cove y pizzería en modo día alegre.");
      return;
    case "dia":
      cancelarReconciliacionDia();
      turnoInterrumpidoNoche = null;
      guardarTurnoActivo(false);
      cancelarEventosAnimatronicos(getAnimCtx());
      estado.nocheActiva = false;
      estado.apagon = false;
      detenerMusicaFnaf(true);
      detenerLlamadaTelefono(true);
      apagarLuzCamara(true);
      setPuerta("izq", false, true);
      setPuerta("der", false, true);
      setLuzPasillo("izq", false, true);
      setLuzPasillo("der", false, true);
      limpiarLucesResidualesDia();
      aplicarModoLuz("dia");
      actualizarTopesPuertas();
      setVentilador(true);
      refrescarPropsDoradosOficina();
      iniciarMusicaDia();
      player.sendMessage("§a[FNAF 1] §fModo día alegre activado (luces cálidas, efectos de luz y música tranquila).");
      return;
    case "oscuro":
      detenerMusicaFnaf(true);
      aplicarModoLuz("noche");
      setVentilador(true);
      actualizarAmbienteOficina(true);
      player.sendMessage("§8[FNAF 1] §7Vista nocturna de terror activada.");
      return;
    case "cortina":
      setFaseCortina(estado.faseCortina + 1, player);
      return;
    case "afuera":
    case "exterior": {
      if (!estado.origen) {
        player.sendMessage("§c[FNAF 1] §7Primero construye la pizzería con §e/fnaf:pizzeria§7.");
        return;
      }
      const pPos = absPos({ x: 73.5, y: 1.0, z: 27.5 });
      try {
        player.teleport(pPos, { rotation: { x: -4, y: 68 } });
        player.sendMessage("§a[FNAF 1] §f¡Teletransportado al estacionamiento frente a la fachada de Freddy Fazbear's Pizza!");
      } catch {}
      return;
    }
    case "apagon":
      activarApagon();
      return;
    case "objetos":
    case "items":
      darObjetosFnaf(player);
      return;
    case "debug_ping":
      console.warn(`[FNAF1_QA] PONG tick=${system.currentTick} player=${player.name} token=${arg1 ?? ""}`);
      return;
    case "debug_status":
      ejecutarDebugStatus(player);
      return;
    case "debug_audio":
      ejecutarDebugAudioQA(player);
      return;
    case "debug_cam":
      ejecutarDebugCamQA(player, arg1);
      return;
    case "debug_escena":
      ejecutarDebugEscenaQA(player, arg1);
      return;
    case "debug_ia":
      auditarAnimatronicosEnVivo(getAnimCtx());
      return;
    case "debug_bonnie_snaps":
      ejecutarDebugBonnieSnapsQA(player);
      return;
    case "debug_estatica":
      ejecutarDebugEstaticaQA(player);
      return;
    case "debug_stop":
      cancelarDebugAudioQA(player);
      return;
  }
}

// ── MODO DEBUG QA AUTOMATIZADO (100% OPT-IN, CERO IMPACTO EN PARTIDA NORMAL) ──
// Uso en Minecraft:
//   /scriptevent fnaf1:debug_ping [tok] -> responde [FNAF1_QA] PONG en ContentLog (verifica foco/pausa)
//   /scriptevent fnaf1:debug_status     -> imprime handles SoundInstance y estado vivo en chat + ContentLog
//   /scriptevent fnaf1:debug_audio      -> secuencia automática (28s) sin tocar botones para medición WASAPI + ContentLog
//   /scriptevent fnaf1:debug_cam <0..10|1a..7|off> -> fija cámara 3D sin menú modal para capturas automáticas
//   /scriptevent fnaf1:debug_escena <dia|noche|luz_izq|luz_der|puertas|apagon> -> prepara escena para QA visual/audio
//   /scriptevent fnaf1:debug_stop       -> detiene cualquier secuencia QA en curso
let debugQAGen = 0;
let debugQATimers = [];

function cancelarDebugAudioQA(player = null) {
  debugQAGen++;
  for (const id of debugQATimers) {
    try { system.clearRun(id); } catch {}
  }
  debugQATimers = [];
  if (player && valida(player)) {
    if (enCamaras.has(player.id)) salirDeCamaras(player, true);
    player.sendMessage("§e[FNAF1 QA] §7Secuencia debug cancelada.");
    console.warn("[FNAF1_QA] ABORT manual");
  }
}

function resumenDebugAudioJugador(player) {
  const tieneSI = typeof servidorMC.SoundInstance !== "undefined";
  const ses = enCamaras.get(player.id);
  const amb = ambienteOficinaPorJugador.get(player.id);
  const loopsInfo = [];
  if (amb?.loops) {
    for (const [k, par] of amb.loops.entries()) {
      const ok3 = typeof par?.inst3D?.setVolume === "function";
      const okC = typeof par?.instCam?.setVolume === "function";
      loopsInfo.push(`${k.replace("fnaf1.", "")}(3D:${ok3 ? "OK" : "NO"},cam:${okC ? "OK" : "NO"})`);
    }
  }
  const telSt = llamadaActiva?.audioPorJugador?.get(player.id);
  const telOk = typeof telSt?.inst?.setVolume === "function";
  const telSeek = typeof telSt?.inst?.seekTo === "function";
  const glob = ambienteGlobalPorJugador.get(player.id);
  const globOk = typeof glob?.inst?.setVolume === "function";
  return {
    tieneSI,
    modoLuz: estado.modoLuz,
    fanOn: Boolean(estado.ventiladorOn),
    luces: `${estado.luces.izq ? "L" : "-"}${estado.luces.der ? "R" : "-"}`,
    enCam: Boolean(ses),
    camIdx: ses ? ses.camIdx : -1,
    loopsTxt: loopsInfo.length ? loopsInfo.join(",") : "ninguno",
    telTxt: llamadaActiva
      ? `n${llamadaActiva.noche}@${Math.round(llamadaActiva.tMs)}ms(setVol:${telOk ? "OK" : "NO"},seek:${telSeek ? "OK" : "NO"},enCam:${telSt?.enCam ? 1 : 0})`
      : "inactiva",
    globTxt: glob ? `${glob.soundId}(setVol:${globOk ? "OK" : "NO"})` : "ninguno",
  };
}

function ejecutarDebugStatus(player) {
  if (!player || !valida(player)) return;
  const r = resumenDebugAudioJugador(player);
  const linea = `SI=${r.tieneSI ? "OK" : "NO"} modo=${r.modoLuz} fan=${r.fanOn ? 1 : 0} luces=${r.luces} cam=${r.enCam ? r.camIdx : "OFF"} loops=[${r.loopsTxt}] tel=${r.telTxt} glob=${r.globTxt}`;
  console.warn(`[FNAF1_QA] STATUS ${linea}`);
  player.sendMessage(`§b[FNAF1 QA] §f${linea}`);
}

function cambiarCamaraSinMenuQA(player, idx) {
  const ses = enCamaras.get(player.id);
  if (!ses || !valida(player)) return;
  const prevIdx = ses.camIdx;
  if (prevIdx !== idx) detenerSonidoInterferenciaCamara(player, ses);
  apagarLuzCamaraJugador(player, true);
  ses.camIdx = idx;
  ses.dir = 1;
  ses.panTicks = 0;
  ses.cambiandoCam = false;
  ultimaCamPorJugador.set(player.id, idx);
  if (prevIdx === 3 || prevIdx === 4 || prevIdx === 6 || prevIdx === 7 || idx === 3 || idx === 4 || idx === 6 || idx === 7) {
    actualizarVeloOscuridad();
  }
  aplicarVistaCamara(player, idx, false);
}

function ejecutarDebugAudioQA(player) {
  if (!player || !valida(player)) return;
  if (!estado.origen) {
    player.sendMessage("§c[FNAF1 QA] §7Primero construye la pizzería con §e/scriptevent fnaf1:construir§7.");
    return;
  }
  cancelarDebugAudioQA(null);
  const gen = ++debugQAGen;
  const timers = [];
  debugQATimers = timers;

  const programar = (ticks, fn) => {
    const id = system.runTimeout(() => {
      if (gen !== debugQAGen || !valida(player)) return;
      fn();
    }, ticks);
    timers.push(id);
  };

  // Preparar escenario limpio en la oficina (modo noche, ventilador ON, sin luces, llamada Noche 1)
  if (enCamaras.has(player.id)) salirDeCamaras(player, true);
  estado.apagon = false;
  detenerMusicaFnaf(true);
  setPuerta("izq", false, true);
  setPuerta("der", false, true);
  setLuzPasillo("izq", false, true);
  setLuzPasillo("der", false, true);
  if (estado.modoLuz !== "noche") aplicarModoLuz("noche");

  const dimOf = getDimOficina();
  const rx = player.location.x - estado.origen.x;
  const rz = player.location.z - estado.origen.z;
  const fuera = (dimOf && player.dimension.id !== dimOf.id) || rx < 20.5 || rx > 34.5 || rz < 42.5 || rz > 50.5;
  if (fuera) {
    const dst = posicionSpawnOficina(0);
    if (dst) {
      try {
        player.teleport(dst, {
          dimension: dimOf ?? player.dimension,
          rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw },
        });
      } catch {}
    }
  }

  setVentilador(true);
  actualizarAmbienteOficina(true);
  // Diferir la llamada 6 ticks (300 ms) tras limpiar música/ambiente para evitar cualquier carrera con `stopsound`
  programar(6, () => {
    iniciarLlamadaTelefono(1);
  });

  const tieneSI = typeof servidorMC.SoundInstance !== "undefined";
  console.warn(`[FNAF1_QA] START SoundInstance=${tieneSI ? "OK" : "NO"} player=${player.name}`);
  player.sendMessage(`§b[FNAF1 QA] §fPrueba automática de audio iniciada (28s, no hace falta tocar nada). §7SoundInstance=${tieneSI ? "OK" : "NO"}`);

  // t=5.0s (100t): ya pasó el timbre inicial (0..2.4s) y Phone Guy habla de corrido -> base 100% en oficina
  programar(100, () => {
    const r = resumenDebugAudioJugador(player);
    console.warn(`[FNAF1_QA] OFFICE_BASE loops=[${r.loopsTxt}] tel=${r.telTxt}`);
    player.onScreenDisplay.setActionBar("§e[QA 1/7] §fOficina 100% (voz + abanico + zumbido)");
  });

  // t=8.4s (168t): encender luz pasillo IZQ justo antes de subir monitor (prueba bug luz + cámara!)
  programar(168, () => {
    setLuzPasillo("izq", true, true);
  });

  // t=8.6s (172t): subir monitor con luz encendida directo a CAM 2B (cerca, 12.2b)
  programar(172, () => {
    ultimaCamPorJugador.set(player.id, 4);
    entrarACamaras(player, false, true);
    console.warn("[FNAF1_QA] LIGHT_TO_CAM_2B dist=12.2b luzPrev=ON");
    player.onScreenDisplay.setActionBar("§e[QA 2/7] §fLuz IZQ -> CAM 2B (12.2b, reducido 50%)");
  });

  // t=12.0s (240t): cambiar a CAM 1A (media, 29.5b)
  programar(240, () => {
    cambiarCamaraSinMenuQA(player, 0);
    console.warn("[FNAF1_QA] CAM_1A dist=29.5b");
    player.onScreenDisplay.setActionBar("§e[QA 3/7] §fCAM 1A (29.5b, mismo 50%)");
  });

  // t=15.4s (308t): cambiar a CAM 7 (la más lejana, 47.2b)
  programar(308, () => {
    cambiarCamaraSinMenuQA(player, 10);
    console.warn("[FNAF1_QA] CAM_7 dist=47.2b");
    player.onScreenDisplay.setActionBar("§e[QA 4/7] §fCAM 7 (47.2b, mismo 50%)");
  });

  // t=18.8s (376t): bajar monitor -> regreso instantáneo (0 ms) a oficina 100%
  programar(376, () => {
    salirDeCamaras(player, false);
    console.warn("[FNAF1_QA] EXIT_TO_OFFICE");
    player.onScreenDisplay.setActionBar("§e[QA 5/7] §fRegreso a oficina 100% (0 ms)");
  });

  // t=22.2s (444t): subir y bajar rápido (0.8s) para comprobar cero duplicación/cortes
  programar(444, () => {
    ultimaCamPorJugador.set(player.id, 4);
    entrarACamaras(player, false, true);
    console.warn("[FNAF1_QA] RAPID_TOGGLE up");
    player.onScreenDisplay.setActionBar("§e[QA 6/7] §fSubir/bajar rápido...");
  });
  programar(460, () => {
    salirDeCamaras(player, false);
  });

  // t=24.4s (488t): apagar ventilador y volver a encenderlo
  programar(488, () => {
    setVentilador(false);
    console.warn("[FNAF1_QA] FAN_OFF");
    player.onScreenDisplay.setActionBar("§e[QA 7/7] §fVentilador OFF");
  });
  programar(528, () => {
    setVentilador(true);
    console.warn("[FNAF1_QA] FAN_ON");
    player.onScreenDisplay.setActionBar("§e[QA 7/7] §fVentilador ON");
  });

  // t=28.4s (568t): cierre + reporte de handles vivos
  programar(568, () => {
    const r = resumenDebugAudioJugador(player);
    console.warn(`[FNAF1_QA] DONE SI=${r.tieneSI ? "OK" : "NO"} loops=[${r.loopsTxt}] tel=${r.telTxt} glob=${r.globTxt}`);
    player.onScreenDisplay.setActionBar("§a[FNAF1 QA] §fPrueba completa.");
    player.sendMessage(`§a[FNAF1 QA] §fSecuencia terminada. §7SI=${r.tieneSI ? "OK" : "NO"} | loops=[${r.loopsTxt}] | tel=${r.telTxt}`);
    debugQATimers = [];
  });
}

function ejecutarDebugCamQA(player, arg) {
  if (!player || !valida(player) || !estado.origen) return;
  const val = String(arg ?? "").trim().toLowerCase();
  if (!val || val === "off" || val === "salir" || val === "oficina") {
    if (enCamaras.has(player.id)) salirDeCamaras(player, true);
    console.warn("[FNAF1_QA] CAM_SET OFF");
    return;
  }
  let idx = Number.isFinite(Number(val)) && val !== "" ? Math.round(Number(val)) : -1;
  if (idx < 0 || idx >= MAPA_FNAF1.camaras.length) {
    idx = CAM_TOKENS.findIndex(([tok]) => tok === val);
  }
  if (idx < 0 || idx >= MAPA_FNAF1.camaras.length) {
    console.warn(`[FNAF1_QA] CAM_SET INVALID arg=${val}`);
    return;
  }
  if (!enCamaras.has(player.id)) {
    ultimaCamPorJugador.set(player.id, idx);
    entrarACamaras(player, false, true);
  } else {
    cambiarCamaraSinMenuQA(player, idx);
  }
  console.warn(`[FNAF1_QA] CAM_SET ${idx} (${CAM_TOKENS[idx]?.[1] ?? idx})`);
}

function ejecutarDebugEscenaQA(player, arg) {
  if (!player || !valida(player) || !estado.origen) return;
  const modo = String(arg ?? "noche").trim().toLowerCase();
  if (enCamaras.has(player.id)) salirDeCamaras(player, true);
  const dst = posicionSpawnOficina(0);
  if (dst) {
    try {
      player.teleport(dst, {
        dimension: getDimOficina() ?? player.dimension,
        rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw },
      });
    } catch {}
  }
  if (modo === "dia" || modo === "oficina_dia") {
    ejecutarComandoFnaf(player, "dia");
  } else if (modo === "apagon") {
    activarApagon();
  } else {
    estado.apagon = false;
    detenerMusicaFnaf(true);
    aplicarModoLuz("noche");
    setPuerta("izq", modo === "puertas", true);
    setPuerta("der", modo === "puertas", true);
    setLuzPasillo("izq", modo === "luz_izq", true);
    setLuzPasillo("der", modo === "luz_der", true);
    setVentilador(true);
    actualizarAmbienteOficina(true);
  }
  console.warn(`[FNAF1_QA] ESCENA ${modo}`);
}

function ejecutarDebugBonnieSnapsQA(player) {
  if (!player || !valida(player) || !estado.origen) return;
  cancelarDebugAudioQA(null);
  const gen = ++debugQAGen;
  const timers = [];
  debugQATimers = timers;
  const programar = (ticks, fn) => {
    timers.push(system.runTimeout(() => {
      if (gen !== debugQAGen || !valida(player)) return;
      fn();
    }, ticks));
  };

  // Preparar noche tranquila sin IA activa para posar a Bonnie en cada punto exacto
  estado.nocheActiva = false;
  estado.apagon = false;
  detenerMusicaFnaf(true);
  detenerLlamadaTelefono(true);
  apagarLuzCamara(true);
  setPuerta("izq", false, true);
  setPuerta("der", false, true);
  setLuzPasillo("izq", false, true);
  setLuzPasillo("der", false, true);
  aplicarModoLuz("noche");
  setVentilador(true);

  const ctx = getAnimCtx();
  // Colocar a Bonnie en dining_w_mid (27.1b de CAM 1B), Chica en dining_e_mid (8.5b) y Freddy en dining_c_mid (16.1b) para comparar
  colocarAnimatronicoQA(ctx, "bonnie", "dining_w_mid");
  colocarAnimatronicoQA(ctx, "chica", "dining_e_mid");
  colocarAnimatronicoQA(ctx, "freddy", "dining_c_mid");

  // Entrar a CAM 1B sin menú modal
  if (enCamaras.has(player.id)) salirDeCamaras(player, true);
  ultimaCamPorJugador.set(player.id, 1);
  entrarACamaras(player, false, true);
  console.warn("[FNAF1_QA] SNAP_START bonnie_audit");

  // 1) CAM 1B SIN linterna, esperando 3.8s a que el paneo termine apuntando hacia el lado oeste (yaw=68)
  programar(84, () => {
    apagarLuzCamaraJugador(player, true);
    actualizarNieblaJugador(player, true);
    player.onScreenDisplay.setActionBar("§e[SNAP 1/5] §fCAM 1B SIN luz (Bonnie en dining_w_mid 27.1b)");
    console.warn("[FNAF1_QA] SNAP 01_cam1b_bonnie_sin_luz");
  });

  // 2) CAM 1B CON linterna encendida (mismo ángulo yaw=68, Bonnie en dining_w_mid)
  programar(114, () => {
    lucesCamaraActivas.set(player.id, { camIdx: 1, expiraTick: Number.MAX_SAFE_INTEGER });
    setBloquesLuzCam(1, 15);
    actualizarNieblaJugador(player, true);
    player.onScreenDisplay.setActionBar("§e[SNAP 2/5] §fCAM 1B CON luz (Bonnie en dining_w_mid 27.1b)");
  });
  programar(130, () => {
    console.warn("[FNAF1_QA] SNAP 02_cam1b_bonnie_con_luz");
  });

  // 3) CAM 1B CON linterna encendida, Bonnie en dining_nw (26.0b, esquina noroeste)
  programar(150, () => {
    colocarAnimatronicoQA(ctx, "bonnie", "dining_nw");
    player.onScreenDisplay.setActionBar("§e[SNAP 3/5] §fCAM 1B CON luz (Bonnie en dining_nw 26.0b)");
  });
  programar(166, () => {
    console.warn("[FNAF1_QA] SNAP 03_cam1b_bonnie_nw_con_luz");
  });

  // 4) CAM 2A SIN linterna, Bonnie en west_2a (4.9b)
  programar(186, () => {
    apagarLuzCamaraJugador(player, true);
    colocarAnimatronicoQA(ctx, "bonnie", "west_2a");
    cambiarCamaraSinMenuQA(player, 3);
    player.onScreenDisplay.setActionBar("§e[SNAP 4/5] §fCAM 2A SIN luz (Bonnie en west_2a 4.9b)");
  });
  programar(216, () => {
    console.warn("[FNAF1_QA] SNAP 04_cam2a_bonnie_sin_luz");
  });

  // 5) Oficina con LUZ IZQ prendida mirando hacia la ventana izquierda, Bonnie en west_window
  programar(236, () => {
    apagarLuzCamaraJugador(player, true);
    salirDeCamaras(player, true);
    const dst = absPos({ x: 25.0, y: 1.0, z: 46.0 });
    try {
      player.teleport(dst, {
        dimension: getDimOficina() ?? player.dimension,
        rotation: { x: -4, y: 105 }, // mirando hacia ventana izquierda (X=19, Z=44.5)
      });
    } catch {}
    colocarAnimatronicoQA(ctx, "bonnie", "west_window");
    setLuzPasillo("izq", true, true);
    player.onScreenDisplay.setActionBar("§e[SNAP 5/5] §fOficina LUZ IZQ (Bonnie en west_window)");
  });
  programar(258, () => {
    console.warn("[FNAF1_QA] SNAP 05_oficina_ventana_luz");
  });

  // Cierre limpio
  programar(276, () => {
    setLuzPasillo("izq", false, true);
    console.warn("[FNAF1_QA] SNAP_DONE");
    player.onScreenDisplay.setActionBar("§a[FNAF1 QA] §fCapturas de Bonnie terminadas.");
    debugQATimers = [];
  });
}

function ejecutarDebugEstaticaQA(player) {
  if (!player || !valida(player)) return;
  if (!estado.origen) {
    console.warn("[FNAF1_QA] ESTATICA_ERR sin origen");
    return;
  }
  cancelarDebugAudioQA(null);
  const gen = ++debugQAGen;
  const timers = [];
  debugQATimers = timers;
  const programar = (ticks, fn) => {
    const id = system.runTimeout(() => {
      if (gen !== debugQAGen || !valida(player)) return;
      fn();
    }, ticks);
    timers.push(id);
  };

  if (estado.modoLuz === "dia") {
    detenerMusicaFnaf(true);
    aplicarModoLuz("noche");
    setVentilador(true);
    actualizarAmbienteOficina(true);
  }
  if (enCamaras.has(player.id)) salirDeCamaras(player, true);
  interferenciaCam.clear();
  ultimaCamPorJugador.set(player.id, 0); // CAM 1A (33+ bloques desde la oficina!)
  entrarACamaras(player, false, true);
  console.warn("[FNAF1_QA] ESTATICA_START");

  // 1) CAM 1A limpia sin estática (baseline)
  programar(20, () => {
    console.warn("[FNAF1_QA] ESTATICA_PHASE CAM1A_IDLE");
  });

  // 2) CAM 1A CON estática de 3.5s (70 ticks) -> debe sonar en bucle continuo mucho más allá de 0.865s!
  programar(60, () => {
    const expira = system.currentTick + 70;
    interferenciaCam.set(0, expira);
    const ses = enCamaras.get(player.id);
    if (ses) iniciarSonidoInterferenciaCamara(player, ses, VOL_CIERRE_INTERFERENCIA);
    console.warn("[FNAF1_QA] ESTATICA_PHASE CAM1A_STATIC_ON");
  });

  // 3) Al expirar los 70 ticks (~tick 130), el bucle de 2 ticks detiene la estática y dispara random.fizz fuerte
  programar(130, () => {
    console.warn("[FNAF1_QA] ESTATICA_PHASE CAM1A_STATIC_END_FIZZ");
  });

  // 4) Post-cierre en CAM 1A (silencio de estática de vuelta al baseline)
  programar(160, () => {
    console.warn("[FNAF1_QA] ESTATICA_PHASE CAM1A_POST_IDLE");
  });

  // 5) Cambiar a CAM 1B CON estática (80 ticks) y luego cambiar a mitad a CAM 1A SIN estática
  programar(185, () => {
    interferenciaCam.set(1, system.currentTick + 80);
    cambiarCamaraSinMenuQA(player, 1);
    console.warn("[FNAF1_QA] ESTATICA_PHASE CAM1B_STATIC_ON");
  });
  programar(220, () => {
    interferenciaCam.delete(0);
    cambiarCamaraSinMenuQA(player, 0);
    console.warn("[FNAF1_QA] ESTATICA_PHASE CAM1A_SWITCH_CLEAN");
  });

  // 6) Cierre limpio
  programar(255, () => {
    interferenciaCam.clear();
    if (enCamaras.has(player.id)) salirDeCamaras(player, true);
    console.warn("[FNAF1_QA] ESTATICA_DONE");
    debugQATimers = [];
  });
}

// ── COMPATIBILIDAD TOTAL CON /scriptevent fnaf:... y fnaf1:... ──
system.afterEvents?.scriptEventReceive?.subscribe((ev) => {
  const id = String(ev.id || "").toLowerCase();
  let cmd = null;
  if (id.startsWith("fnaf1:")) cmd = id.slice(6);
  else if (id.startsWith("fnaf:")) cmd = id.slice(5);
  if (!cmd) return;
  let player = ev.sourceEntity;
  if ((!player || player.typeId !== "minecraft:player") && cmd === "debug_ia") {
    system.run(() => auditarAnimatronicosEnVivo(getAnimCtx()));
    return;
  }
  if ((!player || player.typeId !== "minecraft:player") && cmd.startsWith("debug_")) {
    player = world.getPlayers()[0] ?? null;
  }
  if (!player || player.typeId !== "minecraft:player") return;
  const msg = ev.message?.trim() ?? "";
  system.run(() => ejecutarComandoFnaf(player, cmd, msg || undefined));
});

let peluchesLobbyListos = false;
function asegurarPeluchesPizzeria() {
  if (typeof globalThis.__asegurarPeluchesPizzeria === "function") {
    if (globalThis.__asegurarPeluchesPizzeria()) peluchesLobbyListos = true;
  }
}

system.run(() => {
  cargarOrigenGuardado();
  cargarEstadoCajonCustom();
  cargarEventoCRTGuardado();
  // Si el mundo se cerró en medio de una noche (o al recargar cualquier partida),
  // esperar a que los chunks carguen realmente y reconciliar puertas, topes invisibles, luces de día,
  // velos oscuros, animatrónicos y pulsos dorados (jamás se dispara al pausar el juego!).
  if (estado.origen && !estado.nocheActiva && !estado.apagon) {
    programarReconciliacionDia();
  }
  system.runTimeout(() => {
    if (!estado.origen) return;
    // Si el vestíbulo estaba lejos al entrar al mundo, esperar a que cargue ese chunk y activar los 12 estantes una sola vez
    const ridPel = system.runInterval(() => {
      if (peluchesLobbyListos) {
        try { system.clearRun(ridPel); } catch {}
        return;
      }
      asegurarPeluchesPizzeria();
    }, 40);
    if (!estado.nocheActiva && !estado.apagon) {
      intentarReconciliarInicioDia();
    } else {
      actualizarVeloOscuridad(true);
      actualizarRelojYPanelOficina(true);
    }
  }, 20);
  iniciarBucleAnimatronicos(getAnimCtx());
  const tieneSoundInst = typeof servidorMC.SoundInstance !== "undefined";
  console.warn(`[FNAF 1 v11] Modo día alegre pre-juego + recuperación oficial al salir de partida + velos blindados + SoundInstance=${tieneSoundInst ? "OK" : "NO"} listos.`);
});
