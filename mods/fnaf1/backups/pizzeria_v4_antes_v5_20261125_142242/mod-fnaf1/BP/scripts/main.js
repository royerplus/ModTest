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

import { world, system, ItemStack, BlockPermutation, BlockVolume, MolangVariableMap } from "@minecraft/server";
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
import { MAPA_FNAF1 } from "./mapa_coords.js";
import { GUIONES_TELEFONO } from "./telefono_guiones.js";
import { FUENTE_VOZ } from "./fuente_voz.js";
import {
  spawnearAnimatronicos,
  reiniciarAnimatronicos,
  forzarCorridaFoxy,
  verificarSustoVentana,
  iniciarSecuenciaApagonFreddy,
  iniciarBucleAnimatronicos,
  aplicarNivelHora,
  notificarCerrarCamara,
  hayMovimientoEnCamara,
  hayDistorsionBloqueanteEnCamara,
  setFreddyMirandoCamara,
  golpeVisibleEnLado,
} from "./animatronicos_ia.js";
import {
  hayCinematicaActiva,
  esIntroYaVista,
  marcarIntroVista,
  cancelarCinematicaActiva,
  asegurarPilaMonitoresEntidad,
  actualizarMonitorCRTBrillante,
  tickParticulasCRT,
  tirarEventoCRTPorProbabilidadReal,
  forzarEventoCRT,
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
  limpiarEasterEggsMundo,
} from "./cinematicas_eventos.js";

const PROP_ORIGEN = "fnaf1:origen_json";
const PROP_PROGRESO = "fnaf1:progreso_json";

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

const enCamaras = new Map();          // player.id -> { camIdx, dir, panTicks }
const ultimaCamPorJugador = new Map(); // player.id -> camIdx recordada como en FNAF 1!
const interferenciaCam = new Map();          // camIdx -> tick hasta el que dura interferencia visual
const interferenciaBloqueante = new Map();   // camIdx -> tick (solo Freddy/Bonnie/Chica; Foxy NO bloquea luz!)
const menuCamAbierto = new Set();
const ultimoInteract = new Map();

// Estado de la linterna/foco dentro de las cámaras (temporal ~2.4s)
let luzCamaraActiva = null; // { camIdx, expiraTick }

// Estado de la llamada del teléfono (audio .ogg + subtítulos flotantes 3D arriba del teléfono)
let llamadaActiva = null;   // { noche, tMs, ultimoMs, guion, frases, voz, derTexto, timbreProx, timbreIniciado, finLanzado }

const LUZ_POR_CAMARA = [
  [{ x: 27, y: 4, z: 5 },  { x: 23, y: 4, z: 5 },  { x: 31, y: 4, z: 5 }],  // 0: CAM 1A Show Stage
  [{ x: 27, y: 4, z: 16 }, { x: 22, y: 4, z: 18 }, { x: 32, y: 4, z: 18 }], // 1: CAM 1B Comedor
  [{ x: 13, y: 4, z: 18 }, { x: 10, y: 4, z: 18 }],                         // 2: CAM 1C Pirate Cove
  [{ x: 17, y: 4, z: 33 }, { x: 17, y: 4, z: 37 }],                         // 3: CAM 2A Pasillo Oeste (sin derramar luz a 2B)
  [{ x: 17, y: 3, z: 46 }, { x: 17, y: 3, z: 48 }],                         // 4: CAM 2B Esquina Oeste (enfocada en la esquina!)
  [{ x: 12, y: 3, z: 38 }],                                                  // 5: CAM 3 Supply Closet
  [{ x: 37, y: 4, z: 33 }, { x: 37, y: 4, z: 37 }],                         // 6: CAM 4A Pasillo Este (sin derramar luz a 4B)
  [{ x: 37, y: 3, z: 46 }, { x: 37, y: 3, z: 48 }],                         // 7: CAM 4B Esquina Este (enfocada en la esquina!)
  [{ x: 7,  y: 3, z: 7 },  { x: 5,  y: 3, z: 7 }],                          // 8: CAM 5 Backstage
  [],                                                                        // 9: CAM 6 Cocina (solo audio)
  [{ x: 45, y: 3, z: 9 },  { x: 45, y: 3, z: 13 }],                         // 10: CAM 7 Baños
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
  if (!punto) {
    const impacto = ev.player.getBlockFromViewDirection({ maxDistance: 8 });
    if (impacto?.face === ev.face) {
      const a = impacto.block.location, b = ev.block.location;
      if (a.x === b.x && a.y === b.y && a.z === b.z) punto = impacto.faceLocation;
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
    return ents[0] ?? null;
  } catch {
    return null;
  }
}

function setPuerta(lado, cerrada, silencioso = false) {
  const dim = getDimOficina();
  if (!dim) return;
  estado.puertas[lado] = cerrada;

  const cfg = MAPA_FNAF1.puertas[lado];
  const entPos = absPos(cfg.entidad);
  let ent = buscarEntidadPuerta(dim, lado);
  if (!ent) {
    try {
      ent = dim.spawnEntity("fnaf1:puerta", entPos);
      ent.setRotation({ x: 0, y: cfg.entidad.dir * 90 });
      ent.setProperty("fnaf1:dir", cfg.entidad.dir);
    } catch {}
  }
  if (ent && valida(ent)) {
    try { ent.setProperty("fnaf1:cerrada", cerrada); } catch {}
  }

  const bloqueAbierto = (estado.nocheActiva || estado.apagon) ? "fnaf1:tope_puerta" : "minecraft:air";
  for (const rel of cfg.colision) {
    const p = absPos(rel);
    try {
      const b = dim.getBlock(p);
      if (b) b.setType(cerrada ? "fnaf1:puerta_colision" : bloqueAbierto);
    } catch {}
  }

  setEstadoBoton(dim, absPos(cfg.botonPuerta), cerrada);

  if (!silencioso && entPos) {
    if (cerrada) {
      sonido(dim, "tile.piston.out", entPos, { volume: 1.0, pitch: 0.62 });
      system.runTimeout(() => {
        sonido(dim, "random.anvil_land", entPos, { volume: 0.85, pitch: 0.52 });
      }, 3);
    } else {
      sonido(dim, "tile.piston.in", entPos, { volume: 0.95, pitch: 0.78 });
    }
  }
}

// ── TOPES INVISIBLES SOLO EN LAS 2 PUERTAS ABIERTAS DURANTE LA NOCHE ──
// (Evita salir de la oficina en turno nocturno SIN rebotarte al pegarte a las paredes!)
function actualizarTopesPuertas() {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return;
  const bloquear = estado.nocheActiva || estado.apagon;
  for (const lado of ["izq", "der"]) {
    if (estado.puertas[lado]) continue; // si la puerta blindada está cerrada, mantiene `puerta_colision`
    const targetId = bloquear ? "fnaf1:tope_puerta" : "minecraft:air";
    for (const rel of MAPA_FNAF1.puertas[lado].colision) {
      const p = absPos(rel);
      try {
        const b = dim.getBlock(p);
        if (b && (b.typeId === "minecraft:air" || b.typeId === "fnaf1:tope_puerta" || b.typeId === "fnaf1:puerta_colision")) {
          b.setType(targetId);
        }
      } catch {}
    }
  }
}

// ── VELO DE OSCURIDAD GRADUAL EN PUERTAS Y VENTANAS EXTERIORES ──
const _ultimoNivelVelo = { izq: -1, der: -1 };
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

// 2 volúmenes contiguos por lado (ventana 1x2x3 + puerta 1x3x2) para usar `dim.fillBlocks` nativo en C++!
const VELO_VOLUMENES = {
  izq: [
    [{ x: 18, y: 2, z: 43 }, { x: 18, y: 3, z: 45 }],
    [{ x: 18, y: 1, z: 48 }, { x: 18, y: 3, z: 49 }],
  ],
  der: [
    [{ x: 36, y: 2, z: 43 }, { x: 36, y: 3, z: 45 }],
    [{ x: 36, y: 1, z: 48 }, { x: 36, y: 3, z: 49 }],
  ],
};

function aplicarVeloLado(dim, lado, nivel) {
  const pts = MAPA_FNAF1.veloOscuridad?.[lado];
  if (!dim || !pts) return;

  // Al apagar el velo (nivel === 0, ej. al prender LIGHT): limpiar en lote nativo C++ (`fillBlocks`)!
  if (nivel <= 0) {
    const vols = VELO_VOLUMENES[lado];
    if (vols && typeof dim.fillBlocks === "function") {
      try {
        const air = obtenerPermAire();
        const opts = { blockFilter: { includeTypes: ["fnaf1:velo_oscuridad"] } };
        for (const [a, b] of vols) {
          dim.fillBlocks(new BlockVolume(absPos(a), absPos(b)), air, opts);
        }
        return;
      } catch {}
    }
    for (const rel of pts) {
      const p = absPos(rel);
      try {
        const b = dim.getBlock(p);
        if (b && b.typeId === "fnaf1:velo_oscuridad") b.setType("minecraft:air");
      } catch {}
    }
    return;
  }

  // Al poner/ajustar velo: omitir bloques que YA tienen la opacidad exacta (cero escrituras redundantes!)
  let perm = null;
  try { perm = obtenerPermVelo(nivel); } catch { return; }
  for (const rel of pts) {
    const p = absPos(rel);
    try {
      const b = dim.getBlock(p);
      if (!b) continue;
      if (b.typeId === "fnaf1:velo_oscuridad") {
        if ((b.permutation.getState("fnaf1:opacidad") ?? 3) === nivel) continue;
        b.setPermutation(perm);
      } else if (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block")) {
        b.setPermutation(perm);
      }
    } catch {}
  }
}

function calcularNivelVeloLado(lado) {
  if (estado.modoLuz === "dia" || estado.luces[lado] || enCamaras.size > 0) return 0;
  // v10: mientras un animatrónico termina de golpear el vidrio (o se desvanece a oscuras tras apagar LIGHT),
  // el velo no se pone: se le ve casi sin luz y con los ojos brillando hasta que se apaga del todo.
  if (golpeVisibleEnLado(lado)) return 0;
  // Durante el turno nocturno / apagón: oscuridad total (3) SIEMPRE que LIGHT esté apagado!
  if (estado.nocheActiva || estado.apagon) return 3;
  if (!estado.origen) return 3;

  const dim = getDimOficina();
  const xPuerta = lado === "izq" ? 19.0 : 35.0;
  let minDistPuerta = 99;
  for (const p of world.getPlayers()) {
    if (dim && p.dimension.id !== dim.id) continue;
    if (enCamaras.has(p.id)) continue;
    const rx = p.location.x - estado.origen.x;
    const rz = p.location.z - estado.origen.z;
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
  if (!dim || !estado.origen) return;
  const lados = soloLado ? [soloLado] : ["izq", "der"];
  for (const lado of lados) {
    const nivel = calcularNivelVeloLado(lado);
    if (forzar || nivel !== _ultimoNivelVelo[lado]) {
      _ultimoNivelVelo[lado] = nivel;
      aplicarVeloLado(dim, lado, nivel);
    }
  }
}

// ── LUCES DE PASILLO LIMPIAS SIN TIRONES (PC Y CELULAR) ──────
// Solo coloca 2 puntos óptimos de luz (centro de ventana + puerta) y JAMÁS reescribe bloques iguales ni
// remalla el chunk cada 2 ticks: elimina por completo el tirón al prender LIGHT y los bugs en celular!
function aplicarLuzPasillo(dim, lado, nivelLuz) {
  const cfg = MAPA_FNAF1.puertas[lado];
  const blockId = nivelLuz > 0 ? `minecraft:light_block_${nivelLuz}` : "minecraft:air";
  if (nivelLuz > 0) {
    // 2 emisores a nivel 15 (ventana [0] y puerta [3]) cubren todo el pasillo a nivel 13-15 con la mitad de carga!
    const activos = cfg.luzPasillo.length >= 4 ? [cfg.luzPasillo[0], cfg.luzPasillo[3]] : cfg.luzPasillo;
    for (const rel of activos) {
      const p = absPos(rel);
      try {
        const b = dim.getBlock(p);
        if (!b || b.typeId === blockId) continue;
        if (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block")) {
          b.setType(blockId);
        }
      } catch {}
    }
    return;
  }
  // Al apagar LIGHT: limpia cualquier light_block de los 4 puntos (¡jamás toca un velo_oscuridad!)
  for (const rel of cfg.luzPasillo) {
    const p = absPos(rel);
    try {
      const b = dim.getBlock(p);
      if (b && b.typeId.startsWith("minecraft:light_block")) {
        b.setType("minecraft:air");
      }
    } catch {}
  }
}

function setLuzPasillo(lado, encendida, silencioso = false) {
  const dim = getDimOficina();
  if (!dim) return;

  if (encendida) {
    const otro = lado === "izq" ? "der" : "izq";
    if (estado.luces[otro]) setLuzPasillo(otro, false, true);
  }

  estado.luces[lado] = encendida;
  if (encendida) {
    // Al prender LIGHT: primero limpia SOLO el velo oscuro de ese lado y luego coloca 2 light_block_15 fijos!
    actualizarVeloOscuridad(false, lado);
    aplicarLuzPasillo(dim, lado, 15);
  } else {
    // Al apagar LIGHT: primero apaga los light_block y después restaura SOLO el velo oscuro de ese lado!
    aplicarLuzPasillo(dim, lado, 0);
    actualizarVeloOscuridad(false, lado);
  }

  const cfg = MAPA_FNAF1.puertas[lado];
  const btnPos = absPos(cfg.botonLuz);
  setEstadoBoton(dim, btnPos, encendida);

  // Susto clásico de FNAF 1 si hay un animatrónico afuera de la ventana al encender LIGHT!
  if (encendida) {
    verificarSustoVentana(getAnimCtx(), lado);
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
  if (!dim || !estado.origen) return;

  const horaVal = estado.apagon ? 7 : Math.max(0, Math.min(6, estado.hora));
  if (forzar || horaVal !== _ultimoHoraReloj) {
    _ultimoHoraReloj = horaVal;
    if (MAPA_FNAF1.relojHora) {
      try {
        const b = dim.getBlock(absPos(MAPA_FNAF1.relojHora));
        if (b && b.typeId === "fnaf1:reloj_hora") {
          b.setPermutation(b.permutation.withState("fnaf1:hora", horaVal));
        }
      } catch {}
    }
  }

  const pct = Math.ceil(estado.energia);
  const lvl = (estado.apagon || pct <= 0) ? 0 : pct <= 24 ? 1 : pct <= 49 ? 2 : pct <= 74 ? 3 : 4;
  if (forzar || lvl !== _ultimoNivelPanel) {
    _ultimoNivelPanel = lvl;
    if (MAPA_FNAF1.panelEnergia) {
      try {
        const b = dim.getBlock(absPos(MAPA_FNAF1.panelEnergia));
        if (b && b.typeId === "fnaf1:panel_energia") {
          b.setPermutation(b.permutation.withState("fnaf1:nivel", lvl));
        }
      } catch {}
    }
  }
}

function asegurarTelefonoEntidad() {
  const dim = getDimOficina();
  if (!dim || !estado.origen || !MAPA_FNAF1.telefono) return null;
  const rel = MAPA_FNAF1.telefono;
  const blkPos = absPos(rel);
  const entPos = { x: blkPos.x + 0.5, y: blkPos.y, z: blkPos.z + 0.5 };
  try {
    const b = dim.getBlock(blkPos);
    if (b && b.typeId === "fnaf1:telefono") {
      b.setType("minecraft:air");
    }
  } catch {}
  try {
    const ents = dim.getEntities({ type: "fnaf1:telefono_ent", location: entPos, maxDistance: 1.5 });
    if (ents[0] && valida(ents[0])) return ents[0];
    const ent = dim.spawnEntity("fnaf1:telefono_ent", entPos);
    ent.setRotation({ x: 0, y: 0 });
    ent.setProperty("fnaf1:yaw", 0);
    return ent;
  } catch {
    return null;
  }
}

function manejarClicTelefono(p) {
  if (!p || hayCinematicaActiva()) return;
  // EXCLUSIÓN MUTUA: al usar el teléfono se apaga inmediatamente el brillo dorado de la tele CRT!
  consumirEventoCRTAlUsarTelefono(getCineCtx());
  if (llamadaActiva) {
    textoColgarVoz();
    detenerLlamadaTelefono(false);
    p.onScreenDisplay.setActionBar("§7[Teléfono] Llamada silenciada.");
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
  if (!dim || !estado.origen) return;
  const debeBrillar = !estado.nocheActiva && !estado.apagon && !llamadaActiva && !hayCinematicaActiva();
  const val = debeBrillar ? 1 : 0;

  if (forzar || val !== _ultimoTelBrillo) {
    _ultimoTelBrillo = val;
    // La entidad `fnaf1:telefono_ent` palpita en dorado suave a 60-144 FPS nativos en el cliente!
    const entTel = asegurarTelefonoEntidad();
    if (entTel && valida(entTel)) {
      try { entTel.setProperty("fnaf1:brillando", debeBrillar); } catch {}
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
      return;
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
}

// ── NIEBLA DE TERROR BEDROCK + ILUMINACIÓN COHERENTE ─────────
// Pila /fog oficial sin parpadeo: hace `push` de la nueva niebla ANTES de `remove` la anterior
// (alternando fnaf1_fog_a / fnaf1_fog_b) y omite comandos si el jugador ya tiene esa misma niebla!
const fogActualJugador = new Map(); // player.id -> { fogId, slot }

function setNieblaJugador(jugador, fogId, forzar = false) {
  const prev = fogActualJugador.get(jugador.id);
  if (!forzar && prev && prev.fogId === fogId) return;

  const nextSlot = prev?.slot === "fnaf1_fog_a" ? "fnaf1_fog_b" : "fnaf1_fog_a";
  if (fogId) {
    try { jugador.runCommand(`fog @s push ${fogId} ${nextSlot}`); } catch {}
  }
  if (prev?.slot && prev.slot !== nextSlot) {
    try { jugador.runCommand(`fog @s remove ${prev.slot}`); } catch {}
  }
  if (!fogId && prev?.slot) {
    try { jugador.runCommand(`fog @s remove ${prev.slot}`); } catch {}
  }
  // Limpiar también cualquier niebla heredada puesta por cinemáticas (`fnaf1_fog`)
  try { jugador.runCommand("fog @s remove fnaf1_fog"); } catch {}
  fogActualJugador.set(jugador.id, { fogId: fogId ?? null, slot: fogId ? nextSlot : null });
}

function actualizarNieblaJugador(jugador, forzar = false) {
  if (!valida(jugador)) return;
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
    const luzOn = luzCamaraActiva && ses && luzCamaraActiva.camIdx === ses.camIdx && luzCamaraActiva.expiraTick > system.currentTick;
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

function aplicarModoLuz(modo) {
  estado.modoLuz = modo;
  const dim = getDimOficina();
  if (dim && MAPA_FNAF1.lucesAmbiente) {
    for (const l of MAPA_FNAF1.lucesAmbiente) {
      const p = absPos(l);
      const nivel = modo === "apagon" ? 0 : (modo === "noche" ? l.noche : l.dia);
      const blkId = nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air";
      try {
        const b = dim.getBlock(p);
        if (b && b.typeId !== blkId && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
          b.setType(blkId);
        }
      } catch {}
    }
    if (MAPA_FNAF1.lamparaOficina) {
      try {
        const bl = dim.getBlock(absPos(MAPA_FNAF1.lamparaOficina));
        const enc = modo === "apagon" ? 0 : 1;
        if (bl && bl.typeId === "fnaf1:lampara_oficina" && (bl.permutation.getState("fnaf1:encendida") ?? 1) !== enc) {
          bl.setPermutation(bl.permutation.withState("fnaf1:encendida", enc));
        }
      } catch {}
    }
    // Pila de monitores CRT (entidad 3D `fnaf1:pila_monitores_ent` o bloque respaldo): mueren en el apagón
    actualizarMonitorCRTBrillante(getCineCtx(), true);
    if (MAPA_FNAF1.pilaMonitores) {
      try {
        const bm = dim.getBlock(absPos(MAPA_FNAF1.pilaMonitores));
        const enc = modo === "apagon" ? 0 : 1;
        if (bm && bm.typeId === "fnaf1:pila_monitores" && (bm.permutation.getState("fnaf1:encendida") ?? 1) !== enc) {
          bm.setPermutation(bm.permutation.withState("fnaf1:encendida", enc));
        }
      } catch {}
    }
    if (modo === "apagon" || modo === "dia") {
      detenerSonidoGlobal("fnaf1.oficina_zumbido");
      detenerSonidoGlobal("fnaf1.ventilacion_aire");
    }
    if (modo === "dia") {
      detenerSonidoGlobal("fnaf1.ambience_office");
      detenerSonidoGlobal("fnaf1.night_eerie");
      detenerSonidoGlobal("fnaf1.toreador_musicbox");
      try { dim.runCommand("time set 6000"); } catch {}
      try { dim.runCommand("gamerule doDaylightCycle false"); } catch {}
    } else if (modo === "noche" || modo === "apagon") {
      detenerSonidoGlobal("fnaf1.day_lobby_music");
      try { dim.runCommand("time set midnight"); } catch {}
      try { dim.runCommand("gamerule doDaylightCycle false"); } catch {}
    }
  }
  actualizarVeloOscuridad(true);
  actualizarRelojYPanelOficina(true);
  actualizarNieblaTodos();
}

// ── CORTINA ANIMADA DE PIRATE COVE (4 FASES PARA FOXY!) ──────
const NOMBRES_FASE_CORTINA = [
  "Fase 0 · Cerrada",
  "Fase 1 · Asomándose por la rendija",
  "Fase 2 · Medio abierta (listo para salir)",
  "Fase 3 · Abierta total — IT'S ME",
];

function setFaseCortina(fase, jugadorAviso = null) {
  const dim = getDimOficina();
  if (!dim || !MAPA_FNAF1.cortinaPirate) return;
  const f = ((fase % 4) + 4) % 4;
  estado.faseCortina = f;

  const cPos = absPos(MAPA_FNAF1.cortinaPirate);
  let ent = null;
  try {
    ent = dim.getEntities({ type: "fnaf1:cortina_pirate", location: cPos, maxDistance: 3.0 })[0] ?? null;
  } catch {}
  if (!ent) {
    try {
      ent = dim.spawnEntity("fnaf1:cortina_pirate", cPos);
      ent.setRotation({ x: 0, y: MAPA_FNAF1.cortinaPirate.dir * 90 });
      ent.setProperty("fnaf1:dir", MAPA_FNAF1.cortinaPirate.dir);
    } catch {}
  }
  if (ent && valida(ent)) {
    try { ent.setProperty("fnaf1:fase", f); } catch {}
  }

  // En Fase 3 (vacía), el cartel cambia a "IT'S ME"!
  if (MAPA_FNAF1.cartelPirate) {
    try {
      const b = dim.getBlock(absPos(MAPA_FNAF1.cartelPirate));
      if (b && b.typeId === "fnaf1:cartel_pirate") {
        b.setPermutation(b.permutation.withState("fnaf1:itsme", f === 3 ? 1 : 0));
      }
    } catch {}
  }

  sonido(dim, "use.cloth", cPos, { volume: 1.0, pitch: 0.75 + f * 0.12 });
  if (jugadorAviso) {
    jugadorAviso.onScreenDisplay.setActionBar(`§5[Pirate Cove] §f${NOMBRES_FASE_CORTINA[f]}`);
  }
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
      // Limpiar si ya había un asiento viejo en esta silla
      for (const e of dim.getEntities({ type: "fnaf1:asiento", location: pos, maxDistance: 0.7 })) {
        if (valida(e)) e.remove();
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
let ticksAmbienteOficina = 260;
let ticksMusicaDia = 570;

function detenerSonidoGlobal(soundId) {
  for (const p of world.getPlayers()) {
    try { p.runCommand(`stopsound @s ${soundId}`); } catch {}
  }
}

function reproducirSonidoGlobal(soundId, vol = 1.0, soloEnPizzeria = true) {
  const dim = getDimOficina();
  const centro = estado.origen ? absPos(MAPA_FNAF1.spawnJugador) : null;
  for (const p of world.getPlayers()) {
    if (soloEnPizzeria && centro) {
      if (dim && p.dimension.id !== dim.id) continue;
      const dx = p.location.x - centro.x;
      const dz = p.location.z - centro.z;
      if (dx * dx + dz * dz > 2025 && !enCamaras.has(p.id)) continue;
    }
    try { p.runCommand(`playsound ${soundId} @s ~ ~ ~ ${vol} 1.0 ${vol}`); } catch {}
  }
}

function detenerMusicaFnaf(incluirAmbiente = true) {
  if (incluirAmbiente) detenerSonidoGlobal("fnaf1.ambience_office");
  detenerSonidoGlobal("fnaf1.night_eerie");
  detenerSonidoGlobal("fnaf1.toreador_musicbox");
  detenerSonidoGlobal("fnaf1.day_lobby_music");
  ticksMusicaDia = 570;
}

function iniciarMusicaDia() {
  if (!estado.origen || estado.nocheActiva || estado.apagon || hayCinematicaActiva()) return;
  detenerSonidoGlobal("fnaf1.ambience_office");
  detenerSonidoGlobal("fnaf1.night_eerie");
  detenerSonidoGlobal("fnaf1.day_lobby_music");
  reproducirSonidoGlobal("fnaf1.day_lobby_music", 0.36, true);
  ticksMusicaDia = 0;
}

// ── VENTILADOR GIRATORIO ─────────────────────────────────────
function setVentilador(encendido) {
  const cambio = estado.ventiladorOn !== encendido;
  estado.ventiladorOn = encendido;
  const dim = getDimOficina();
  if (dim && estado.origen) {
    const pos = absPos(MAPA_FNAF1.ventilador);
    try {
      const fans = dim.getEntities({ type: "fnaf1:ventilador", location: pos, maxDistance: 2.5 });
      for (const f of fans) f.setProperty("fnaf1:encendido", encendido);
    } catch {}
  }
  if (!encendido) {
    detenerSonidoGlobal("fnaf1.ambience_office");
    ticksAmbienteOficina = 0;
  } else if (cambio && !estado.apagon && estado.origen && estado.modoLuz !== "dia") {
    detenerSonidoGlobal("fnaf1.ambience_office");
    reproducirSonidoGlobal("fnaf1.ambience_office", 0.42, true);
    ticksAmbienteOficina = 0;
  }
}

// ── SISTEMA DE 11 CÁMARAS FLUIDO (EASE NATIVO 60+ FPS) + INTERFAZ VISUAL CCTV FNAF 1 ──
const CAM_TOKENS = [
  ["1a", "1A"], ["1b", "1B"], ["1c", "1C"],
  ["2a", "2A"], ["2b", "2B"], ["3",  "3"],
  ["4a", "4A"], ["4b", "4B"], ["5",  "5"],
  ["6",  "6"],  ["7",  "7"],
];

function iniciarPaneoSuave(jugador, cam, dir) {
  if (!estado.origen || cam.audioOnly) return;
  const pos = absPos(cam.pos);
  const targetYaw = cam.yaw + dir * cam.pan;
  try {
    // Interpolación nativa en C++ de Bedrock (3.6s suave in_out_sine -> 60-144 FPS sin tirones!)
    jugador.runCommand(
      `camera @s set minecraft:free ease 3.6 in_out_sine pos ${pos.x.toFixed(2)} ${pos.y.toFixed(2)} ${pos.z.toFixed(2)} rot ${cam.pitch.toFixed(1)} ${targetYaw.toFixed(1)}`
    );
  } catch {}
}

function sonidoEnCamara(jugador, id, opts = {}) {
  const ses = enCamaras.get(jugador.id);
  const loc = (ses && estado.origen) ? absPos(MAPA_FNAF1.camaras[ses.camIdx].pos) : undefined;
  try { jugador.playSound(id, loc ? { ...opts, location: loc } : opts); } catch {}
}

function notificarInterferenciaCamara(camIdx, esFoxy = false) {
  if (camIdx === undefined || camIdx === null) return;
  interferenciaCam.set(camIdx, system.currentTick + 55); // ~2.7s de señal inestable en esa cámara
  if (!esFoxy) {
    // Bloqueo de luz durante distorsión (solo para Freddy/Bonnie/Chica; con Foxy SÍ se puede iluminar!)
    interferenciaBloqueante.set(camIdx, system.currentTick + 55);
    if (luzCamaraActiva && luzCamaraActiva.camIdx === camIdx) {
      apagarLuzCamara(true);
    }
  }
  for (const p of world.getPlayers()) {
    const ses = enCamaras.get(p.id);
    if (!ses || ses.camIdx !== camIdx) continue;
    // Sonido eléctrico de estática en la posición exacta del lente (audible aunque tu cuerpo esté lejos en la oficina!)
    sonidoEnCamara(p, "random.fizz", { volume: 0.45, pitch: 1.85 });
    sonidoEnCamara(p, "block.furnace.lit", { volume: 0.55, pitch: 1.6 });
    try {
      p.runCommand("camera @s fade time 0.02 0.05 0.14 color 165 170 165");
    } catch {}
  }
}

function aplicarVistaCamara(jugador, camIdx, conFade = true) {
  if (!estado.origen) return;
  const cam = MAPA_FNAF1.camaras[camIdx];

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
      enCamaras.get(jugador.id).camEnPantalla = camIdx;
    } catch {}
    return;
  }

  const pos = absPos(cam.pos);
  const startYaw = cam.yaw - cam.pan * 0.65;
  actualizarNieblaJugador(jugador);
  try {
    // SIN fade plano oscuro: la transición ahora la hace el destello real de estática TV (0.32s) en JSON UI!
    jugador.runCommand(
      `camera @s set minecraft:free pos ${pos.x.toFixed(2)} ${pos.y.toFixed(2)} ${pos.z.toFixed(2)} rot ${cam.pitch.toFixed(1)} ${startYaw.toFixed(1)}`
    );
    enCamaras.get(jugador.id).camEnPantalla = camIdx;
    system.runTimeout(() => {
      const ses = enCamaras.get(jugador.id);
      if (valida(jugador) && ses && ses.camIdx === camIdx) {
        iniciarPaneoSuave(jugador, cam, 1);
      }
    }, 1);
  } catch {}
}

// ── LINTERNA / FOCO DENTRO DE LAS CÁMARAS (CLIC EN PANTALLA O BOTÓN LUZ) ──
function setBloquesLuzCam(camIdx, nivel) {
  const dim = getDimOficina();
  const puntos = LUZ_POR_CAMARA[camIdx] ?? [];
  if (!dim || puntos.length === 0) return;
  const blkId = nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air";
  for (const rel of puntos) {
    const p = absPos(rel);
    try {
      const b = dim.getBlock(p);
      if (b && b.typeId !== blkId && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
        b.setType(blkId);
      }
    } catch {}
  }
}

function apagarLuzCamara(silencioso = false) {
  if (!luzCamaraActiva) return;
  const prevIdx = luzCamaraActiva.camIdx;
  luzCamaraActiva = null;
  setBloquesLuzCam(prevIdx, 0);
  // Restaurar solo la luz ambiental de puntos que coincidan con esa cámara (sin reescribir toda la pizzería!)
  const dim = getDimOficina();
  const puntos = LUZ_POR_CAMARA[prevIdx] ?? [];
  if (dim && MAPA_FNAF1.lucesAmbiente && puntos.length > 0) {
    for (const rel of puntos) {
      const amb = MAPA_FNAF1.lucesAmbiente.find((l) => l.x === rel.x && l.y === rel.y && l.z === rel.z);
      if (!amb) continue;
      const nivel = estado.modoLuz === "apagon" ? 0 : (estado.modoLuz === "noche" ? amb.noche : amb.dia);
      const blkId = nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air";
      try {
        const b = dim.getBlock(absPos(rel));
        if (b && b.typeId !== blkId && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
          b.setType(blkId);
        }
      } catch {}
    }
  }
  if (!silencioso) {
    for (const p of world.getPlayers()) {
      const ses = enCamaras.get(p.id);
      if (ses && ses.camIdx === prevIdx) {
        actualizarNieblaJugador(p);
        sonidoEnCamara(p, "random.click", { volume: 0.45, pitch: 0.72 });
      }
    }
  }
}

function activarLuzCamara(jugador) {
  const ses = enCamaras.get(jugador.id);
  if (!ses || !estado.origen) return;
  const cam = MAPA_FNAF1.camaras[ses.camIdx];

  // En CAM 6 (deshabilitada) suena el error clásico de FNAF 1
  if (cam.audioOnly) {
    sonidoEnCamara(jugador, "fnaf1.boton_error", { volume: 0.95, pitch: 1.0 });
    abrirMenuCamaras(jugador, null, 0, true);
    return;
  }

  // Si hay distorsión de Freddy/Bonnie/Chica en esta cámara, NO se puede encender la luz (¡con Foxy SÍ!)
  const conDistorsionBloq =
    hayDistorsionBloqueanteEnCamara(ses.camIdx) ||
    (interferenciaBloqueante.get(ses.camIdx) ?? 0) > system.currentTick;
  if (conDistorsionBloq) {
    if (luzCamaraActiva && luzCamaraActiva.camIdx === ses.camIdx) apagarLuzCamara(true);
    sonidoEnCamara(jugador, "fnaf1.boton_error", { volume: 0.95, pitch: 1.0 });
    jugador.onScreenDisplay.setActionBar("§c[⚡ INTERFERENCIA] §7Luz bloqueada por distorsión de señal.");
    abrirMenuCamaras(jugador, null, 0, true);
    return;
  }

  // Toggle instantáneo ON / OFF: si ya estaba encendida en esta cámara, la apaga!
  if (luzCamaraActiva && luzCamaraActiva.camIdx === ses.camIdx) {
    apagarLuzCamara(true);
    actualizarNieblaJugador(jugador);
    abrirMenuCamaras(jugador, null, 0, true);
    return;
  }

  // Apagar luz previa si estaba en otra cámara
  if (luzCamaraActiva && luzCamaraActiva.camIdx !== ses.camIdx) {
    setBloquesLuzCam(luzCamaraActiva.camIdx, 0);
  }

  // Se queda ENCENDIDA de forma continua hasta que vuelvas a hacer clic, cambies cámara o bajes monitor!
  luzCamaraActiva = { camIdx: ses.camIdx, expiraTick: Number.MAX_SAFE_INTEGER };
  setBloquesLuzCam(ses.camIdx, 15);
  actualizarNieblaJugador(jugador);

  // Reabrir UI sin estática (`sinFlash = true`) para ver la habitación iluminada AL INSTANTE!
  abrirMenuCamaras(jugador, null, 0, true);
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

// Dirección de los renglones para el jugador más cercano (fuera de cámaras): si el teléfono está dentro de su vista,
// los renglones quedan PARALELOS A SU PANTALLA (se leen rectos); si mira hacia otro lado, perpendiculares al teléfono.
function vectorDerechaVoz() {
  const dim = getDimOficina();
  const boca = absPos(bocaTelefono());
  let mejor = null;
  let dmin = Infinity;
  for (const p of world.getPlayers()) {
    if (dim && p.dimension.id !== dim.id) continue;
    if (enCamaras.has(p.id)) continue;
    const dx = p.location.x - boca.x;
    const dz = p.location.z - boca.z;
    const d = dx * dx + dz * dz;
    if (d > 0.04 && d < dmin) {
      dmin = d;
      mejor = { p, dx, dz };
    }
  }
  if (!mejor) return { x: 1, z: 0 };
  const n = Math.hypot(mejor.dx, mejor.dz);
  let mx = -mejor.dx / n;   // mirada hacia el teléfono
  let mz = -mejor.dz / n;
  try {
    const vd = mejor.p.getViewDirection();
    const nv = Math.hypot(vd.x, vd.z);
    if (nv > 0.2 && (vd.x / nv) * mx + (vd.z / nv) * mz > 0.5) {   // teléfono a menos de ~60° de su mirada
      mx = vd.x / nv;
      mz = vd.z / nv;
    }
  } catch {}
  // derecha = (-mirada.z, mirada.x)
  return { x: -mz, z: mx };
}

// Posición final de cada letra de la frase (sobre el teléfono, 1 a 3 renglones equilibrados)
function maquetarFraseVoz(frase) {
  const der = vectorDerechaVoz();
  const renglones = partirEnRenglones(frase.tokens, VOZ_COLS);
  const n = renglones.length;
  const palabras = frase.tokens.map(() => []);
  let gi = 0;
  renglones.forEach(([a, b], r) => {
    let total = 0;
    for (let i = a; i < b; i++) total += anchoTextoVoz(frase.tokens[i]) + (i > a ? FUENTE_VOZ.espacio : 0);
    let cursor = -total / 2;
    const y = VOZ_ALTURA + (n - 1 - r) * VOZ_RENGLON * vozEscala;
    for (let i = a; i < b; i++) {
      if (i > a) cursor += FUENTE_VOZ.espacio;
      let k = 0;
      for (const ch of frase.tokens[i]) {
        const g = FUENTE_VOZ.glifos[ch];
        const avance = g ? g[1] : FUENTE_VOZ.espacio;
        if (g) {
          palabras[i].push({ idx: g[0], lat: (cursor + avance / 2) * VOZ_TEXEL * vozEscala + VOZ_CORRIMIENTO, y, k, gi });
          k++;
          gi++;
        }
        cursor += avance;
      }
    }
  });
  // Si el renglón quedara de lado (jugador muy a un costado), empujarlo hacia la oficina para no tocar la pared
  const boca = bocaTelefono();
  let zmin = Infinity;
  for (const ls of palabras) for (const l of ls) zmin = Math.min(zmin, boca.z + der.z * l.lat);
  const empuje = zmin < VOZ_PARED_Z ? VOZ_PARED_Z - zmin : 0;
  return { der, palabras, empuje, letras: gi };
}

// Una letra = una partícula `fnaf1:letra_voz`. Se definen SIEMPRE todas sus variables (las no definidas valen 0).
function spawnLetraVoz(dim, bocaAbs, l, v) {
  const cel = FUENTE_VOZ.celda;
  const datos = {
    gu: (l.idx % FUENTE_VOZ.cols) * cel,
    gv: Math.floor(l.idx / FUENTE_VOZ.cols) * cel,
    esc: (cel / 2) * VOZ_TEXEL * vozEscala,
    ret: 0, tc: 1, vida: 1.5, fase: Math.random() * 360,
    fijo: 0, sin_caida: 0, ent_t: 0.42, dc: FUENTE_VOZ.caida,
    cr: 1.0, cg: 0.96, cb: 0.88, pulso: 0, vibra: 0, t0: 0,
    ...v,
  };
  try {
    const mv = new MolangVariableMap();
    for (const [k, x] of Object.entries(datos)) mv.setFloat(`variable.${k}`, x);
    dim.spawnParticle("fnaf1:letra_voz", bocaAbs, mv);
  } catch {}
}

// Lanza las letras de la palabra k como partículas que nacen en el auricular (cálculo de movimiento en el cliente)
function lanzarPalabraVoz(voz, k, tAhora) {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return;
  const boca = absPos(bocaTelefono());
  for (const l of voz.palabras[k]) {
    const ret = l.k * VOZ_CASCADA;
    const tc = Math.max(ret + FUENTE_VOZ.subida + 0.12, (voz.caida - tAhora) / 20 + l.gi * VOZ_CASCADA_CAIDA);
    spawnLetraVoz(dim, boca, l, {
      sx: voz.der.x * l.lat, sy: l.y, sz: voz.der.z * l.lat + voz.empuje,
      rx: voz.der.x, rz: voz.der.z,
      ret, tc, vida: tc + FUENTE_VOZ.caida + 0.15,
    });
  }
}

// Textos del teléfono (timbre / fin de llamada) con las MISMAS letras 3D, en el centro exacto de la zona de la voz.
// Nunca coinciden en el tiempo con las palabras, así que no se estorban.
function lanzarTextoFijoVoz(texto, o) {
  const dim = getDimOficina();
  if (!dim || !estado.origen || !llamadaActiva) return;
  const der = llamadaActiva.derTexto ?? { x: 1, z: 0 };
  const boca = bocaTelefono();
  const letras = [];
  let cursor = -anchoTextoVoz(texto) / 2;
  for (const ch of texto) {
    const g = FUENTE_VOZ.glifos[ch];
    const avance = g ? g[1] : FUENTE_VOZ.espacio;
    if (g) letras.push({ idx: g[0], lat: (cursor + avance / 2) * VOZ_TEXEL * vozEscala + VOZ_CORRIMIENTO });
    cursor += avance;
  }
  let zmin = Infinity;
  for (const l of letras) zmin = Math.min(zmin, boca.z + der.z * l.lat);
  const empuje = zmin < VOZ_PARED_Z ? VOZ_PARED_Z - zmin : 0;
  const y = o.y ?? VOZ_ALTURA;
  const bocaAbs = absPos(boca);
  for (const l of letras) {
    spawnLetraVoz(dim, bocaAbs, l, {
      sx: der.x * l.lat, sy: y, sz: der.z * l.lat + empuje, rx: der.x, rz: der.z,
      ret: 0, tc: Math.max(0, o.vida - o.salida), vida: o.vida, fase: 0,
      fijo: 1, sin_caida: 1, ent_t: o.entrada, dc: o.salida,
      cr: o.color[0], cg: o.color[1], cb: o.color[2],
      pulso: o.pulso ? 1 : 0, vibra: o.vibra ? 1 : 0, t0: o.t0 ?? 0,
    });
  }
}

// Altura justo encima del renglón más alto de la frase actual (para no encimar textos)
function alturaSobreFraseVoz() {
  let top = VOZ_ALTURA;
  for (const ls of llamadaActiva?.voz?.palabras ?? []) for (const l of ls) top = Math.max(top, l.y);
  return top + VOZ_RENGLON * vozEscala;
}

// ¿Siguen palabras de la voz en el aire? (hasta que termina su caída en cascada)
function letrasVozEnElAire(t) {
  const voz = llamadaActiva?.voz;
  if (!voz) return false;
  return t < voz.caida + (FUENTE_VOZ.caida + voz.letras * VOZ_CASCADA_CAIDA) * 20;
}

// Al colgar tú: "☎ Llamada colgada" en la zona de la voz (un poco más abajo si aún hay palabras flotando)
function textoColgarVoz() {
  if (!llamadaActiva) return;
  const t = (llamadaActiva.tMs - subDesfaseMs) / 50;
  lanzarTextoFijoVoz("☎ Llamada colgada", {
    vida: 1.3, entrada: 0.1, salida: 0.45, color: [0.95, 0.5, 0.44],
    y: letrasVozEnElAire(t) ? alturaSobreFraseVoz() : undefined,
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

function detenerLlamadaTelefono(silencioso = false) {
  const dim = getDimOficina();
  if (llamadaActiva) {
    const snd = llamadaActiva.guion?.sonido;
    if (snd) {
      for (const p of world.getPlayers()) {
        try { p.runCommand(`stopsound @s ${snd}`); } catch {}
      }
    }
    llamadaActiva = null;
  }
  limpiarEntidadesTextoTelefono();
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

  detenerLlamadaTelefono(true);

  // Reproducir el audio .ogg real con minimumVolume=1.0 para oírlo claro incluso al ver cámaras lejanas!
  for (const p of world.getPlayers()) {
    try {
      p.runCommand(`playsound ${guion.sonido} @s ~ ~ ~ 1.0 1.0 1.0`);
    } catch {}
  }

  // Timbre, voz y fin se dibujan con letras 3D en la misma zona (sin carteles de nombre durante la llamada)
  llamadaActiva = {
    noche: Number(clave),
    tMs: 0,
    ultimoMs: Date.now(),
    guion,
    frases: prepararFrasesLlamada(guion),
    voz: null,
    derTexto: vectorDerechaVoz(),
    timbreProx: -Infinity,
    timbreIniciado: false,
    finLanzado: false,
  };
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
    detenerLlamadaTelefono(true);
    return;
  }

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

  // TIMBRE (antes de la voz): mismo texto de siempre, dorado, latiendo y vibrando con cada timbrazo del audio.
  // Se lanza en tramos de 0.5 s para que al colgar desaparezca enseguida.
  const linTimbre = llamadaActiva.guion.lineas.find((l) => l.esTimbre);
  const finTimbre = Math.min(linTimbre ? linTimbre.finTick : 0, frases.length ? frases[0].ini - SUB_PREROLL : Infinity);
  if (idx < 0 && t < finTimbre && t >= llamadaActiva.timbreProx) {
    const tramo = 10;
    const ultimo = t + tramo >= finTimbre;
    const vida = ultimo ? Math.max(0.1, (finTimbre - t) / 20) : tramo / 20 + 0.06;
    lanzarTextoFijoVoz("☎ ♪ Ring... Ring... ♪", {
      vida,
      entrada: llamadaActiva.timbreIniciado ? 0.01 : 0.18,
      salida: ultimo ? Math.min(0.25, vida) : 0.02,
      color: [1.0, 0.8, 0.28],
      pulso: true,
      vibra: true,
      t0: Math.max(0, t) / 20,
    });
    llamadaActiva.timbreIniciado = true;
    llamadaActiva.timbreProx = t + tramo;
  }

  // FIN DE LA LLAMADA: "Llamada finalizada..." en el mismo lugar, cuando ya cayeron las últimas palabras
  const remFin = llamadaActiva.guion.duracionTicks - t;
  if (!llamadaActiva.finLanzado && remFin <= 14 && (!letrasVozEnElAire(t) || remFin <= 3)) {
    llamadaActiva.finLanzado = true;
    lanzarTextoFijoVoz("☎ Llamada finalizada...", {
      vida: 1.0, entrada: 0.15, salida: 0.35, color: [0.74, 0.74, 0.76],
    });
  }
}

// alMostrar: callback que se ejecuta SOLO cuando el formulario realmente se abrió (estática ya en pantalla).
// sinFlash: si es true (al prender la luz de cámara), oculta el destello de estática!
function abrirMenuCamaras(jugador, alMostrar = null, intento = 0, sinFlash = false) {
  if (!enCamaras.has(jugador.id) || menuCamAbierto.has(jugador.id)) return;
  const ses = enCamaras.get(jugador.id);
  const cam = MAPA_FNAF1.camaras[ses.camIdx];
  menuCamAbierto.add(jugador.id);
  ses.mostrandoMapa = true;
  jugador.onScreenDisplay.setActionBar("");

  const horaTxt = estado.hora === 0 ? "12 AM" : `${estado.hora} AM`;
  const pct = Math.ceil(estado.energia);
  const colE = pct > 40 ? "§a" : pct > 15 ? "§e" : "§c";
  const nocheLbl = estado.nocheNumero >= 7 ? "N7" : `N${estado.nocheNumero}`;
  const conInterf =
    hayMovimientoEnCamara(ses.camIdx) ||
    (interferenciaCam.get(ses.camIdx) ?? 0) > system.currentTick;
  const conInterfBloq =
    hayDistorsionBloqueanteEnCamara(ses.camIdx) ||
    (interferenciaBloqueante.get(ses.camIdx) ?? 0) > system.currentTick;
  const luzOn = luzCamaraActiva && luzCamaraActiva.camIdx === ses.camIdx;

  // Marca 100% invisible '§u§r' cuando sinFlash=true evita el destello de estática sin mostrar texto raro!
  const tagNoFlash = sinFlash ? "§u§r" : "";
  const sufijo = luzOn
    ? "\n§e☀ LUZ ON §8(clic izq: apagar)"
    : (conInterfBloq ? "\n§c⚡ INTERFERENCIA §8(sin luz)" : (conInterf ? "\n§e⚡ INTERFERENCIA" : ""));
  const cuerpo = (cam.audioOnly
    ? `§c§lCAM 6 · AUDIO ONLY\n§f${horaTxt} §7· ${nocheLbl} · ${colE}${pct}%`
    : `§l§f${cam.id} · ${cam.nombre.toUpperCase()}\n§f${horaTxt} §7· ${nocheLbl} · ${colE}${pct}%${sufijo}`) + tagNoFlash;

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

  // Cambio de cámara 3D programado 3 ticks (0.15s) después de abrir el form (en pleno centro del hold de 0.25s!)
  let runCam = null;
  if (alMostrar) {
    runCam = system.runTimeout(() => {
      runCam = null;
      alMostrar();
    }, 3);
  }

  form.show(jugador).then((res) => {
    if (enCamaras.get(jugador.id) !== ses) {
      if (runCam !== null) system.clearRun(runCam);
      return;
    }
    menuCamAbierto.delete(jugador.id);
    if (!valida(jugador)) {
      if (runCam !== null) system.clearRun(runCam);
      return;
    }

    // UserBusy: el form NO se abrió -> cancelar el cambio de cámara pendiente y reintentar todo junto
    if (res.canceled && res.cancelationReason === "UserBusy") {
      if (runCam !== null) { system.clearRun(runCam); runCam = null; }
      if (intento < 20) {
        system.runTimeout(() => {
          if (valida(jugador) && enCamaras.get(jugador.id) === ses) abrirMenuCamaras(jugador, alMostrar, intento + 1, sinFlash);
        }, 2);
      } else {
        ses.mostrandoMapa = false;
        alMostrar?.();
      }
      return;
    }

    if (runCam !== null) { system.clearRun(runCam); runCam = null; if (alMostrar) alMostrar(); }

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
    if (enCamaras.get(jugador.id) !== ses) return;
    ses.mostrandoMapa = false;
    menuCamAbierto.delete(jugador.id);
  });
}

function seleccionarCamara(jugador, nuevoIdx) {
  const sesion = enCamaras.get(jugador.id);
  if (!sesion) return;
  const total = MAPA_FNAF1.camaras.length;
  const idx = ((nuevoIdx % total) + total) % total;
  const cam = MAPA_FNAF1.camaras[idx];

  // Si spamea CAM 6 estando ya en CAM 6 -> reabrir overlay negro directo sin mover cámara ni destellar!
  if (idx === sesion.camIdx && cam.audioOnly) {
    actualizarNieblaJugador(jugador);
    abrirMenuCamaras(jugador, null, 0, true);
    return;
  }

  apagarLuzCamara(true);
  const camAnteriorPos = estado.origen ? absPos(MAPA_FNAF1.camaras[sesion.camIdx].pos) : undefined;
  sesion.camIdx = idx;
  sesion.dir = 1;
  sesion.panTicks = 0;
  ultimaCamPorJugador.set(jugador.id, idx);

  // Al entrar a CAM 6, activar niebla negra absoluta ANTES de mover la cámara!
  actualizarNieblaJugador(jugador);
  if (cam.audioOnly) {
    aplicarVistaCamara(jugador, idx, false);
  }

  // Clic corto y seco en la posición de la cámara (el blip principal ya lo da el botón 2D a pitch 2.0 = mitad de duración!)
  sonidoJugador(jugador, "random.click", camAnteriorPos ? { volume: 0.55, pitch: 1.7, location: camAnteriorPos } : { volume: 0.55, pitch: 1.7 });

  // Abre el form con estática; la cámara 3D cambia SOLO cuando el form realmente se abrió (callback)
  abrirMenuCamaras(jugador, cam.audioOnly ? null : () => {
    const s = enCamaras.get(jugador.id);
    if (valida(jugador) && s && s.camIdx === idx) {
      aplicarVistaCamara(jugador, idx, false);
    }
  });

  if (cam.audioOnly) {
    sonidoEnCamara(jugador, "random.anvil_use", { volume: 0.5, pitch: 1.4 });
  }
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

function entrarACamaras(jugador) {
  if (hayCinematicaActiva()) return;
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
    abrirMenuCamaras(jugador);
    return;
  }

  // Subir el monitor hace desaparecer a Golden Freddy de la oficina (mecánica oficial FNAF 1!)
  notificarSubirMonitor(getCineCtx());

  if (estado.luces.izq) setLuzPasillo("izq", false, true);
  if (estado.luces.der) setLuzPasillo("der", false, true);

  // Recuerda tu última cámara vista como en el FNAF 1 original!
  const camInicial = ultimaCamPorJugador.get(jugador.id) ?? 0;
  enCamaras.set(jugador.id, { camIdx: camInicial, dir: 1, panTicks: 0, mostrandoMapa: true });
  jugador.onScreenDisplay.setActionBar("");
  animAbriendoCam.add(jugador.id);

  // Animación cuadro a cuadro 3D (6 cuadros = 0.25s) subiendo el monitor sobre la oficina!
  reproducirAnimMonitor(jugador, true, () => {
    const s = enCamaras.get(jugador.id);
    if (!valida(jugador) || !s || estado.apagon) return;
    actualizarVeloOscuridad();
    actualizarNieblaJugador(jugador);
    aplicarVistaCamara(jugador, s.camIdx, false);
    abrirMenuCamaras(jugador, null, 0, false);
  });
}

function salirDeCamaras(jugador, sinAnim = false) {
  limpiarAnimMonitor(jugador, sinAnim);
  if (!enCamaras.has(jugador.id)) return;
  enCamaras.delete(jugador.id);
  menuCamAbierto.delete(jugador.id);
  for (const paso of ["fnaf1.paso_metal", "fnaf1.paso_metal_rapido"]) {
    try { jugador.runCommand(`stopsound @s ${paso}`); } catch {}
  }
  apagarLuzCamara(true);
  notificarCerrarCamara(); // Bloqueo oficial de Foxy al bajar el monitor!
  try { jugador.removeEffect("night_vision"); } catch {}
  actualizarVeloOscuridad();
  actualizarNieblaJugador(jugador);
  // ¡CERO pantalla gris (`camera fade`)! Restaura la oficina al instante y baja el monitor animado!
  try { jugador.runCommand("camera @s clear"); } catch {}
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
  estado.apagon = true;
  estado.energia = 0;

  for (const p of world.getPlayers()) {
    if (enCamaras.has(p.id)) salirDeCamaras(p, true);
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
  reproducirSonidoGlobal("fnaf1.ambience_office", 0.42, true);
  ticksAmbienteOficina = 0;
  migrarTabletBloqueAEntidad();
  asegurarPilaMonitoresEntidad(getCineCtx());
  reiniciarAnimatronicos(getAnimCtx(), numNoche, aiPersonalizada);

  // Si estabas paseando fuera de la oficina al iniciar la noche, te devuelve a tu puesto!
  const spOf = absPos(MAPA_FNAF1.spawnJugador);
  for (const p of world.getPlayers()) {
    const rx = p.location.x - estado.origen.x;
    const rz = p.location.z - estado.origen.z;
    if (rx < 20.2 || rx > 34.8 || rz < 42.2 || rz > 50.8) {
      try {
        p.teleport(
          { x: spOf.x, y: spOf.y, z: spOf.z },
          { rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw } }
        );
      } catch {}
    }
  }

  detenerLlamadaTelefono(true);
  apagarLuzCamara(true);
  actualizarTelefonoBrillante(true);
  actualizarMonitorCRTBrillante(getCineCtx(), true);
  actualizarRelojYPanelOficina(true);
  if (numNoche >= 1 && numNoche <= 6) {
    system.runTimeout(() => {
      if (estado.nocheActiva && !estado.apagon && !hayCinematicaActiva()) {
        iniciarLlamadaTelefono(Math.min(6, numNoche));
      }
    }, 25);
  }
}

// ── CONSTRUIR TODA LA PIZZERÍA COMPLETA (55x8x54) ────────────
function construirPizzeria(jugador) {
  const dim = jugador.dimension;
  const ox = Math.floor(jugador.location.x) - 27;
  const oy = Math.floor(jugador.location.y) - 1;
  const oz = Math.floor(jugador.location.z) - 47;

  try {
    dim.runCommand(`structure load fnaf1:pizzeria ${ox} ${oy} ${oz}`);
  } catch (e) {
    jugador.sendMessage(`§c[FNAF 1] Error cargando estructura: ${e}`);
    return;
  }

  guardarOrigen({ x: ox, y: oy, z: oz, dimId: dim.id });
  // Mantener todos los chunks de la pizzería 55x54 siempre cargados (evita LocationInUnloadedChunkError!)
  try { dim.runCommand("tickingarea remove fnaf1_pizzeria"); } catch {}
  try { dim.runCommand(`tickingarea add ${ox} 0 ${oz} ${ox + 55} 0 ${oz + 54} fnaf1_pizzeria true`); } catch {}
  estado.puertas = { izq: false, der: false };
  estado.luces   = { izq: false, der: false };
  estado.apagon  = false;
  estado.faseCortina = 0;

  cancelarCinematicaActiva(getCineCtx());
  detenerLlamadaTelefono(true);
  apagarLuzCamara(true);
  const centro = absPos(MAPA_FNAF1.spawnJugador);
  for (const tipo of ["fnaf1:puerta", "fnaf1:ventilador", "fnaf1:tablet_ent", "fnaf1:telefono_ent", "fnaf1:pila_monitores_ent", "fnaf1:golden_freddy", "fnaf1:cortina_pirate", "fnaf1:asiento", "fnaf1:texto_telefono"]) {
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

    // Antes de empezar el turno nocturno: pizzería luminosa, alegre, bien iluminada y con musiquita tranquila!
    estado.nocheActiva = false;
    estado.hora = 0;
    estado.energia = 100.0;
    estado.siguienteNoche = 1;
    estado.ultimaCompletada = 0;
    marcarIntroVista(false);
    guardarProgresoNoche();
    asegurarPilaMonitoresEntidad(getCineCtx());
    tirarEventoCRTPorProbabilidadReal(getCineCtx(), "inicio");
    aplicarModoLuz("dia");
    actualizarVeloOscuridad(true);
    actualizarRelojYPanelOficina(true);
    actualizarTelefonoBrillante(true);
    actualizarMonitorCRTBrillante(getCineCtx(), true);
    detenerMusicaFnaf(true);
    iniciarMusicaDia();
    ticksAmbienteOficina = 0;

    const sp = absPos(MAPA_FNAF1.spawnJugador);
    try {
      jugador.teleport(
        { x: sp.x, y: sp.y, z: sp.z },
        { rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw } }
      );
    } catch {}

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
  system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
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
        if (!b || !p || hayCinematicaActiva()) return;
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

    // 5. Póster CELEBRATE! -> *Boop!*
    blockComponentRegistry.registerCustomComponent("fnaf1:poster_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p || !tocaNarizFreddy(ev)) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 4) return;
        ultimoInteract.set(p.id, t);
        sonido(b.dimension, "fnaf1.nariz_freddy", b.location, { volume: 0.8 });
        p.onScreenDisplay.setActionBar("§e*Boop!*");
      },
    });

    // 6. Carl el Cupcake
    blockComponentRegistry.registerCustomComponent("fnaf1:cupcake_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 6) return;
        ultimoInteract.set(p.id, t);
        sonido(b.dimension, "note.bell", b.location, { volume: 0.8, pitch: 1.7 });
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
        if (quedan === 0) {
          system.runTimeout(() => sonidoJugador(p, "random.burp", { volume: 0.65, pitch: 1.0 }), 6);
        }
        try { p.addEffect("saturation", 15, { amplifier: 1, showParticles: false }); } catch {}
        try {
          b.dimension.spawnParticle("minecraft:villager_happy", {
            x: b.location.x + 0.5, y: b.location.y + 0.35, z: b.location.z + 0.5,
          });
        } catch {}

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
// También soporta clic izquierdo en `fnaf1:telefono_ent` y `fnaf1:pila_monitores_ent` como respaldo de clic derecho!
suscribir("entityHitEntity", (ev) => {
  const p = ev.damagingEntity;
  const target = ev.hitEntity;
  if (!p || p.typeId !== "minecraft:player" || !target || hayCinematicaActiva()) return;
  if (target.matches({ families: ["fnaf1_animatronic"] })) {
    sonido(target.dimension, "fnaf1.golpe_chasis", target.location, { volume: 0.35 });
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
    ultimoInteract.set(p.id, t);
    abrirMenuCamaras(p);
    return;
  }
  if (ev.itemStack?.typeId === "fnaf1:tablet_camaras") {
    ultimoInteract.set(p.id, t);
    entrarACamaras(p);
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
    system.run(() => entrarACamaras(p));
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

// Subtítulos animados suaves letra por letra a 20 FPS (solo corre si hay llamada activa!)
system.runInterval(() => {
  if (llamadaActiva) actualizarSubtituloTelefono();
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
  sonido(dim, "fnaf1.chispa", p, { volume: 0.55, pitch: 0.9 + Math.random() * 0.25 });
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
      const puntosLuzDia = [
        { x: 27.5, y: 3.05, z: 45.1 }, // Oficina cálida bajo la lámpara
        { x: 27.5, y: 3.6,  z: 17.0 }, // Centro del Gran Comedor
        { x: 21.5, y: 3.4,  z: 15.0 }, // Mesas de fiesta oeste
        { x: 33.5, y: 3.4,  z: 15.0 }, // Mesas de fiesta este
        { x: 12.5, y: 3.3,  z: 18.0 }, // Pirate Cove luminosa
      ];
      for (const rel of puntosLuzDia) {
        try { dim.spawnParticle("fnaf1:luz_alegre", absPos(rel)); } catch {}
      }
      // Destellos suaves festivos en el Show Stage y frente al escenario!
      try { dim.spawnParticle("fnaf1:destello_escenario", absPos({ x: 27.5, y: 4.1, z: 5.5 })); } catch {}
      try { dim.spawnParticle("fnaf1:destello_escenario", absPos({ x: 27.5, y: 4.0, z: 13.5 })); } catch {}
    }
    return;
  }

  // MODO NOCHE / APAGÓN: ambiente industrial tenebroso original de la Oficina v9
  // Motas de polvo flotando en el haz de la lámpara (emisor de 3.2 s renovado cada 3 s)
  if (conEnergia && t >= ambienteOficina.proxPolvo) {
    ambienteOficina.proxPolvo = t + 60;
    try { dim.spawnParticle("fnaf1:polvo_luz", absPos(fx.polvo)); } catch {}
  }
  // Zumbido eléctrico de la lámpara/balastro (muestra de 6.5 s re-disparada cada 6 s, con fundidos)
  if (conEnergia && t >= ambienteOficina.proxZumbido) {
    ambienteOficina.proxZumbido = t + 120;
    sonido(dim, "fnaf1.oficina_zumbido", absPos(fx.zumbido), { volume: 0.3 });
  }
  // Aire de la rejilla de ventilación
  if (conEnergia && estado.ventiladorOn && t >= ambienteOficina.proxAire) {
    ambienteOficina.proxAire = t + 152;
    sonido(dim, "fnaf1.ventilacion_aire", absPos(fx.ventilacion), { volume: 0.22 });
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
      sonido(d2, "fnaf1.gota", suelo, { volume: 0.5, pitch: 0.9 + Math.random() * 0.25 });
    }, caida);
  }
  // Golpes, crujidos y tic-tac de dilatación en la tubería del techo (cada 25..60 s)
  if (t >= ambienteOficina.proxTuberia) {
    const primera = ambienteOficina.proxTuberia === 0;
    ambienteOficina.proxTuberia = t + 500 + Math.floor(Math.random() * 700);
    if (!primera) {
      const p = fx.tuberias[Math.floor(Math.random() * fx.tuberias.length)];
      sonido(dim, "fnaf1.tuberia", absPos(p), { volume: estado.apagon ? 0.7 : 0.5, pitch: 0.85 + Math.random() * 0.25 });
    }
  }
}

// ── BUCLE PRINCIPAL ──────────────────────────────────────────
let tickGlobal = 0;

system.runInterval(() => {
  tickGlobal += 2;

  for (const p of world.getPlayers()) {
    const sesion = enCamaras.get(p.id);
    if (!sesion) continue;
    if (p.isSneaking) {
      salirDeCamaras(p);
      continue;
    }
    const cam = MAPA_FNAF1.camaras[sesion.camIdx];
    if (cam.audioOnly) {
      // Sonido ocasional de ollas en CAM 6 (Cocina)
      if (tickGlobal % 36 === 0 && Math.random() < 0.55) {
        sonidoJugador(p, "random.anvil_use", { volume: 0.28, pitch: 1.2 + Math.random() * 0.5 });
      }
    } else {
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
    } else if (enCamaras.size === 0) {
      if (tickGlobal % 60 === 0) {
        // Autoreparación silenciosa (omite bloques ya iguales -> 0 escrituras si está intacto)
        actualizarVeloOscuridad(true);
      } else if (tickGlobal % 4 === 0) {
        // Restaura al instante cuando termina el desvanecimiento del golpe en ventana (0 llamadas si no cambió)
        actualizarVeloOscuridad(false);
      }
    }
  }

  // Actualizar brillo de espera del teléfono, tele CRT y luz de cámara!
  if (!llamadaActiva && tickGlobal % 20 === 0) {
    actualizarTelefonoBrillante(false);
    actualizarMonitorCRTBrillante(getCineCtx(), false);
  }
  // Eventos raros reales en partida (alucinaciones 1/1000/s, Golden Freddy CAM 2B 1/32768/s, salto Shift en lecturas)
  if (estado.origen) {
    tickCinematicasYEventos(getCineCtx());
  }
  if (luzCamaraActiva) {
    const bloqAhora =
      hayDistorsionBloqueanteEnCamara(luzCamaraActiva.camIdx) ||
      (interferenciaBloqueante.get(luzCamaraActiva.camIdx) ?? 0) > system.currentTick;
    if (system.currentTick >= luzCamaraActiva.expiraTick || estado.apagon || bloqAhora) {
      apagarLuzCamara(false);
    }
  }

  // Zumbido fluorescente suave en luces de pasillo (sin remallar light_blocks cada 2 ticks!) + efectos de oficina
  const dim = getDimOficina();
  if (dim && !estado.apagon) {
    for (const lado of ["izq", "der"]) {
      if (!estado.luces[lado]) continue;
      if (tickGlobal % 10 === 0) {
        sonido(dim, "block.furnace.lit", absPos(MAPA_FNAF1.puertas[lado].botonLuz), { volume: 0.22, pitch: 1.6 });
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
              sonido(dim, "fnaf1.lampara_parpadeo", absPos(MAPA_FNAF1.efectosOficina.zumbido), { volume: 0.45, pitch: 0.9 + Math.random() * 0.2 });
            }
          }
        }
      } catch {}
    }
  }

  // 5. Ambiente vivo de la oficina v9 (polvo en el haz, zumbido, aire, goteo, tuberías)
  efectosVivosOficina();

  // Loop de música tranquila y alegre pre-juego (cuando NO es de noche ni hay cinemática activa!)
  if (estado.origen && estado.modoLuz === "dia" && !estado.nocheActiva && !estado.apagon && !hayCinematicaActiva()) {
    ticksMusicaDia += 2;
    if (ticksMusicaDia >= 572) {
      ticksMusicaDia = 0;
      reproducirSonidoGlobal("fnaf1.day_lobby_music", 0.36, true);
    }
  }

  // Loop continuo de ambiente de oficina (zumbido del ventilador + drone eléctrico FNAF 1, solo de noche!)
  if (estado.origen && estado.ventiladorOn && !estado.apagon && estado.modoLuz !== "dia" && !hayCinematicaActiva()) {
    ticksAmbienteOficina += 2;
    if (ticksAmbienteOficina >= 270) {
      ticksAmbienteOficina = 0;
      reproducirSonidoGlobal("fnaf1.ambience_office", 0.42, true);
    }
  }

  // Música tenebrosa ambiental ocasional durante el turno nocturno (si no habla el Tipo del Teléfono)
  if (estado.nocheActiva && !estado.apagon && !llamadaActiva && tickGlobal % 960 === 0 && Math.random() < 0.48) {
    reproducirSonidoGlobal("fnaf1.night_eerie", 0.55, true);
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
      // Balance preciso y justo de energía (80s/hora = 8 min/noche):
      //   1 barra: 0.072%/s (~34.6% pasivo total -> te deja 65.4% para jugar con puertas, luces y cámaras!)
      //   2 barras: 0.145%/s (1% cada 6.9s) | 3 barras: 0.240%/s (4.2s) | 4 barras: 0.365%/s (2.7s)
      //   Luz de cámara: solo +0.035%/s extra (no cobra una barra completa de puerta!)
      //   Escala gradual FNAF 1 en Noches 2..6
      const GASTO_POR_MEDIO_SEG = [0.036, 0.0725, 0.120, 0.1825];
      const extraCamLuz = luzCamaraActiva ? 0.0175 : 0.0;
      const extraNoche =
        estado.nocheNumero >= 6 ? 0.015 :
        estado.nocheNumero === 5 ? 0.012 :
        estado.nocheNumero === 4 ? 0.009 :
        estado.nocheNumero === 3 ? 0.006 :
        estado.nocheNumero === 2 ? 0.003 : 0.0;
      const gasto = (GASTO_POR_MEDIO_SEG[uso - 1] ?? 0.036) + extraCamLuz + extraNoche;
      estado.energia = Math.max(0, estado.energia - gasto);
      if (estado.energia <= 0) {
        activarApagon();
      } else {
        estado.ticksHora += 10;
        // 80 segundos por hora = 1,600 ticks (8 min por noche -> ritmo tenso y balanceado!)
        if (estado.ticksHora >= 1600) {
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
            limpiarEasterEggsMundo(getCineCtx());
            detenerMusicaFnaf(true);
            detenerLlamadaTelefono(true);
            apagarLuzCamara(true);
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
              aplicarModoLuz("dia");
              actualizarTopesPuertas();
              actualizarRelojYPanelOficina(true);
              reiniciarAnimatronicos(getAnimCtx(), estado.siguienteNoche);
              // Tirada REAL de evento raro en la tele CRT tras terminar el turno (~94.9% NO brilla!)
              tirarEventoCRTPorProbabilidadReal(getCineCtx(), "victoria");
              actualizarTelefonoBrillante(true);
              actualizarMonitorCRTBrillante(getCineCtx(), true);
              iniciarMusicaDia();
              for (const p of world.getPlayers()) {
                p.sendMessage(`§a[FNAF 1] §f¡Noche ${nocheSuperada} superada! ${sigTxt}`);
              }
            });
          } else {
            for (const p of world.getPlayers()) sonidoJugador(p, "note.bell", { volume: 0.7, pitch: 1.0 });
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

suscribir("playerLeave", (ev) => {
  if (ev?.playerId) {
    limpiarAnimMonitor(ev.playerId, false);
    enCamaras.delete(ev.playerId);
    menuCamAbierto.delete(ev.playerId);
    ultimaCamPorJugador.delete(ev.playerId);
    ultimoInteract.delete(ev.playerId);
    ultimoTabletAccion.delete(ev.playerId);
    proteccionEscritorioHasta.delete(ev.playerId);
    fogActualJugador.delete(ev.playerId);
    if (world.getPlayers().length === 0 && hayCinematicaActiva()) {
      cancelarCinematicaActiva(getCineCtx());
    }
  }
});

suscribir("playerSpawn", (ev) => {
  if (ev?.player && ev.initialSpawn) {
    fogActualJugador.delete(ev.player.id);
    if (estado.origen) {
      system.runTimeout(() => {
        if (valida(ev.player)) actualizarNieblaJugador(ev.player, true);
      }, 10);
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
      aplicarModoLuz,
      actualizarTopesPuertas,
      setVentilador,
      setFaseCortina,
      notificarInterferenciaCamara,
      hayCinematicaActiva,
      iniciarCinematicaGameOver: (cid, alTerminar) => reproducirCinematicaGameOver(getCineCtx(), cid, alTerminar),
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
        aplicarModoLuz("dia");
        actualizarTopesPuertas();
        setVentilador(true);
        actualizarRelojYPanelOficina(true);
        reiniciarAnimatronicos(getAnimCtx(), estado.nocheNumero);
        tirarEventoCRTPorProbabilidadReal(getCineCtx(), "muerte");
        actualizarTelefonoBrillante(true);
        actualizarMonitorCRTBrillante(getCineCtx(), true);
        iniciarMusicaDia();
      },
    };
  }
  return _cineCtx;
}

// ── COMANDOS /scriptevent ────────────────────────────────────
system.afterEvents?.scriptEventReceive?.subscribe((ev) => {
  const player = ev.sourceEntity;
  if (!player || player.typeId !== "minecraft:player") return;

  if (ev.id === "fnaf1:construir") {
    system.run(() => construirPizzeria(player));
  } else if (ev.id === "fnaf1:noche" || ev.id === "fnaf1:noche1") {
    system.run(() => iniciarNoche(player, 1));
  } else if (ev.id === "fnaf1:noche2") {
    system.run(() => iniciarNoche(player, 2));
  } else if (ev.id === "fnaf1:noche3") {
    system.run(() => iniciarNoche(player, 3));
  } else if (ev.id === "fnaf1:noche4") {
    system.run(() => iniciarNoche(player, 4));
  } else if (ev.id === "fnaf1:noche5") {
    system.run(() => iniciarNoche(player, 5));
  } else if (ev.id === "fnaf1:noche6" || ev.id === "fnaf1:overtime") {
    system.run(() => iniciarNoche(player, 6));
  } else if (ev.id === "fnaf1:custom" || ev.id === "fnaf1:noche7") {
    system.run(() => abrirMenuCustomNight(player));
  } else if (ev.id === "fnaf1:agresivo" || ev.id === "fnaf1:20") {
    system.run(() => iniciarNoche(player, 7, { freddy: 20, bonnie: 20, chica: 20, foxy: 20 }, true));
  } else if (ev.id === "fnaf1:golden_freddy") {
    system.run(() => {
      activarPosterGoldenFreddy(getCineCtx());
      if (!enCamaras.has(player.id)) {
        spawnearGoldenFreddyOficina(getCineCtx());
        player.sendMessage("§e[FNAF 1] §6¡Golden Freddy apareció en tu oficina! §7Levanta la Tablet en <4s o te atrapará.");
      } else {
        player.sendMessage("§e[FNAF 1] §6Póster de Golden Freddy activado en CAM 2B. §7Baja el monitor para verlo en la oficina.");
      }
    });
  } else if (ev.id === "fnaf1:alucinacion") {
    system.run(() => dispararAlucinacion(getCineCtx()));
  } else if (ev.id === "fnaf1:evento_crt") {
    system.run(() => {
      const arg = (ev.message?.trim() || "creepy_start").toLowerCase();
      if (forzarEventoCRT(getCineCtx(), arg)) {
        player.sendMessage(`§6[Monitor CRT] §fEvento raro §e${arg} §factivado en la tele dorada (haz clic en la tele para verlo, o en el teléfono para descartarlo).`);
      } else {
        player.sendMessage("§c[Monitor CRT] §7Tipos válidos: §fcreepy_start, creepy_end, recorte_1..4, alucinacion_vhs");
      }
    });
  } else if (ev.id === "fnaf1:cinematica") {
    system.run(() => {
      const arg = (ev.message?.trim() || "intro").toLowerCase();
      if (arg === "intro") reproducirCinematicaIntro(getCineCtx());
      else if (arg === "noche") reproducirTarjetaNoche(getCineCtx(), estado.nocheNumero || 1);
      else if (arg === "6am") reproducirCinematica6AM(getCineCtx(), 1);
      else if (arg === "gameover") reproducirCinematicaGameOver(getCineCtx(), "freddy");
      else if (arg === "n5") reproducirCinematicaFinal(getCineCtx(), 5);
      else if (arg === "n6") reproducirCinematicaFinal(getCineCtx(), 6);
      else if (arg === "n7") reproducirCinematicaFinal(getCineCtx(), 7);
      else player.sendMessage("§c[FNAF 1] §7Cinemáticas: §fintro, noche, 6am, gameover, n5, n6, n7");
    });
  } else if (ev.id === "fnaf1:foxy") {
    system.run(() => forzarCorridaFoxy(getAnimCtx(), player));
  } else if (ev.id === "fnaf1:llamar") {
    system.run(() => {
      const n = Math.max(1, Math.min(6, parseInt(ev.message?.trim() || "", 10) || estado.nocheNumero || 1));
      iniciarLlamadaTelefono(n);
    });
  } else if (ev.id === "fnaf1:subs") {
    system.run(() => {
      const v = parseInt(ev.message?.trim() || "", 10);
      if (Number.isFinite(v)) {
        subDesfaseMs = Math.max(-500, Math.min(1500, v));
        try { world.setDynamicProperty(PROP_SUB_DESFASE, subDesfaseMs); } catch {}
      }
      player.sendMessage(`§a[FNAF 1] §fDesfase de subtítulos del teléfono: §e${subDesfaseMs} ms §7(más alto = el texto sale más tarde; ej. /scriptevent fnaf1:subs 150)`);
    });
  } else if (ev.id === "fnaf1:subs_tam") {
    system.run(() => {
      const v = parseFloat(ev.message?.trim() || "");
      if (Number.isFinite(v)) {
        vozEscala = Math.max(0.5, Math.min(2.5, v));
        try { world.setDynamicProperty(PROP_SUB_TAM, vozEscala); } catch {}
      }
      player.sendMessage(`§a[FNAF 1] §fTamaño de las letras de la voz: §e${vozEscala.toFixed(2)}x §7(ej. /scriptevent fnaf1:subs_tam 1.3)`);
    });
  } else if (ev.id === "fnaf1:reset") {
    system.run(() => {
      cancelarCinematicaActiva(getCineCtx());
      limpiarEasterEggsMundo(getCineCtx());
      estado.nocheActiva = false;
      estado.apagon = false;
      estado.energia = 100.0;
      estado.hora = 0;
      detenerMusicaFnaf(true);
      detenerLlamadaTelefono(true);
      apagarLuzCamara(true);
      setPuerta("izq", false, true);
      setPuerta("der", false, true);
      setLuzPasillo("izq", false, true);
      setLuzPasillo("der", false, true);
      setVentilador(true);
      aplicarModoLuz("dia");
      actualizarRelojYPanelOficina(true);
      actualizarTelefonoBrillante(true);
      actualizarMonitorCRTBrillante(getCineCtx(), true);
      iniciarMusicaDia();
      ticksAmbienteOficina = 0;
      reiniciarAnimatronicos(getAnimCtx(), estado.siguienteNoche);
      player.sendMessage("§a[FNAF 1] §fAnimatrónicos devueltos al Show Stage / Pirate Cove y pizzería en modo día alegre.");
    });
  } else if (ev.id === "fnaf1:dia") {
    system.run(() => {
      estado.nocheActiva = false;
      estado.apagon = false;
      detenerMusicaFnaf(true);
      aplicarModoLuz("dia");
      actualizarTopesPuertas();
      setVentilador(true);
      iniciarMusicaDia();
      player.sendMessage("§a[FNAF 1] §fModo día alegre activado (luces cálidas, efectos de luz y música tranquila).");
    });
  } else if (ev.id === "fnaf1:oscuro") {
    system.run(() => {
      detenerMusicaFnaf(true);
      aplicarModoLuz("noche");
      setVentilador(true);
      reproducirSonidoGlobal("fnaf1.ambience_office", 0.42, true);
      ticksAmbienteOficina = 0;
      player.sendMessage("§8[FNAF 1] §7Vista nocturna de terror activada.");
    });
  } else if (ev.id === "fnaf1:cortina") {
    system.run(() => setFaseCortina(estado.faseCortina + 1, player));
  } else if (ev.id === "fnaf1:apagon") {
    system.run(() => activarApagon());
  } else if (ev.id === "fnaf1:items") {
    system.run(() => {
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
      player.sendMessage("§a[FNAF 1] §f¡Recibiste todos los bloques y props 3D de Freddy Fazbear's Pizza!");
    });
  }
});

system.run(() => {
  cargarOrigenGuardado();
  system.runTimeout(() => {
    migrarTabletBloqueAEntidad();
    asegurarPilaMonitoresEntidad(getCineCtx());
    if (!estado.nocheActiva && !estado.apagon) {
      aplicarModoLuz("dia");
      iniciarMusicaDia();
    } else {
      actualizarVeloOscuridad(true);
      actualizarRelojYPanelOficina(true);
    }
    actualizarTelefonoBrillante(true);
    actualizarMonitorCRTBrillante(getCineCtx(), true);
  }, 20);
  iniciarBucleAnimatronicos(getAnimCtx());
  console.warn("[FNAF 1 v11] Modo día alegre pre-juego + cámaras cercanas en oscuridad profunda + velos blindados listos.");
});
