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
// ─────────────────────────────────────────────────────────────

import { world, system, ItemStack, BlockPermutation } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { MAPA_FNAF1 } from "./mapa_coords.js";
import { GUIONES_TELEFONO } from "./telefono_guiones.js";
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
} from "./animatronicos_ia.js";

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
  modoLuz: "noche", // "noche" | "dia" | "apagon"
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
let llamadaActiva = null;   // { noche, tickInicio, guion, ultimoTexto }

const LUZ_POR_CAMARA = [
  [{ x: 27, y: 4, z: 5 },  { x: 23, y: 4, z: 5 },  { x: 31, y: 4, z: 5 }],  // 0: CAM 1A Show Stage
  [{ x: 27, y: 4, z: 16 }, { x: 22, y: 4, z: 18 }, { x: 32, y: 4, z: 18 }], // 1: CAM 1B Comedor
  [{ x: 13, y: 4, z: 18 }, { x: 10, y: 4, z: 18 }],                         // 2: CAM 1C Pirate Cove
  [{ x: 17, y: 4, z: 33 }, { x: 17, y: 4, z: 38 }],                         // 3: CAM 2A Pasillo Oeste
  [{ x: 17, y: 4, z: 46 }, { x: 17, y: 4, z: 48 }],                         // 4: CAM 2B Esquina Oeste
  [{ x: 12, y: 3, z: 38 }],                                                  // 5: CAM 3 Supply Closet
  [{ x: 37, y: 4, z: 33 }, { x: 37, y: 4, z: 38 }],                         // 6: CAM 4A Pasillo Este
  [{ x: 37, y: 4, z: 46 }, { x: 37, y: 4, z: 48 }],                         // 7: CAM 4B Esquina Este
  [{ x: 7,  y: 3, z: 7 },  { x: 5,  y: 3, z: 7 }],                          // 8: CAM 5 Backstage
  [],                                                                        // 9: CAM 6 Cocina (solo audio)
  [{ x: 45, y: 3, z: 9 },  { x: 45, y: 3, z: 13 }],                         // 10: CAM 7 Baños
];
const POS_TEXTO_TELEFONO = { x: 29.5, y: 2.72, z: 43.5 };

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
    const pr = world.getDynamicProperty(PROP_PROGRESO);
    if (typeof pr === "string" && pr.startsWith("{")) {
      const obj = JSON.parse(pr);
      if (obj.siguienteNoche >= 1 && obj.siguienteNoche <= 6) estado.siguienteNoche = obj.siguienteNoche;
      if (obj.ultimaCompletada >= 0 && obj.ultimaCompletada <= 6) estado.ultimaCompletada = obj.ultimaCompletada;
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
    b.setPermutation(b.permutation.withState("fnaf1:activo", activo ? 1 : 0));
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

function aplicarVeloLado(dim, lado, nivel) {
  const pts = MAPA_FNAF1.veloOscuridad?.[lado];
  if (!dim || !pts) return;
  for (const rel of pts) {
    const p = absPos(rel);
    try {
      const b = dim.getBlock(p);
      if (!b) continue;
      if (nivel > 0) {
        if (b.typeId === "minecraft:air" || b.typeId === "fnaf1:velo_oscuridad" || b.typeId.startsWith("minecraft:light_block")) {
          const perm = BlockPermutation.resolve("fnaf1:velo_oscuridad", { "fnaf1:opacidad": nivel });
          b.setPermutation(perm);
        }
      } else if (b.typeId === "fnaf1:velo_oscuridad") {
        b.setType("minecraft:air");
      }
    } catch {}
  }
}

function calcularNivelVeloLado(lado) {
  if (estado.modoLuz === "dia" || estado.luces[lado] || enCamaras.size > 0) return 0;
  // Durante el turno nocturno / apagón: oscuridad total (3) siempre que LIGHT esté apagado!
  if (estado.nocheActiva || estado.apagon) return 3;
  if (!estado.origen) return 3;

  const dim = getDimOficina();
  const xPuerta = lado === "izq" ? 19.0 : 35.0;
  let minDist = 99;
  for (const p of world.getPlayers()) {
    if (dim && p.dimension.id !== dim.id) continue;
    if (enCamaras.has(p.id)) continue;
    const rx = p.location.x - estado.origen.x;
    const rz = p.location.z - estado.origen.z;
    if (rx < -2 || rx > 57 || rz < -2 || rz > 56) continue;
    // Si ya saliste de la oficina -> 0 (completamente transparente!)
    if (rx < 19.6 || rx > 35.4 || rz < 41.6 || rz > 51.4) return 0;
    const distX = Math.abs(rx - xPuerta);
    if (distX < minDist) minDist = distX;
  }
  // Transición suave gradual al acercarte a la puerta (3 -> 2 -> 1 -> 0 antes de cruzar!)
  if (minDist < 1.8) return 0;
  if (minDist < 2.8) return 1;
  if (minDist < 3.8) return 2;
  return 3;
}

function actualizarVeloOscuridad(forzar = false) {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return;
  for (const lado of ["izq", "der"]) {
    const nivel = calcularNivelVeloLado(lado);
    if (forzar || nivel !== _ultimoNivelVelo[lado]) {
      _ultimoNivelVelo[lado] = nivel;
      aplicarVeloLado(dim, lado, nivel);
    }
  }
}

// ── LUCES DE PASILLO BRILLANTES CON PARPADEO FLUORESCENTE ────
function aplicarLuzPasillo(dim, lado, nivelLuz) {
  const cfg = MAPA_FNAF1.puertas[lado];
  const blockId = nivelLuz > 0 ? `minecraft:light_block_${nivelLuz}` : "minecraft:air";
  for (const rel of cfg.luzPasillo) {
    const p = absPos(rel);
    try {
      const b = dim.getBlock(p);
      if (b && (b.typeId === "minecraft:air" || b.typeId === "fnaf1:velo_oscuridad" || b.typeId.startsWith("minecraft:light_block"))) {
        b.setType(blockId);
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
  // Al prender LIGHT, primero quita el velo oscuro exterior y luego inunda con light_block_15!
  actualizarVeloOscuridad();
  aplicarLuzPasillo(dim, lado, encendida ? 15 : 0);
  if (!encendida) actualizarVeloOscuridad();

  const cfg = MAPA_FNAF1.puertas[lado];
  const btnPos = absPos(cfg.botonLuz);
  setEstadoBoton(dim, btnPos, encendida);

  // Actualizar niebla para que al prender LIGHT el pasillo se ilumine con gran contraste!
  actualizarNieblaTodos();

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
  if (!p) return;
  if (llamadaActiva) {
    detenerLlamadaTelefono(false);
    p.onScreenDisplay.setActionBar("§7[Teléfono] Llamada silenciada.");
  } else if (estado.nocheActiva) {
    iniciarLlamadaTelefono(Math.min(6, estado.nocheNumero));
  } else {
    iniciarNoche(p, estado.siguienteNoche);
  }
}

function actualizarTelefonoBrillante(forzar = false) {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return;
  const debeBrillar = !estado.nocheActiva && !estado.apagon && !llamadaActiva;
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
    const tag = sig >= 6
      ? `§a★ ¡Completaste las 5 Noches!\n§c§l☎ Continuar Noche 6 (20/20/20/20)\n§7(Clic derecho en el teléfono)`
      : `§a★ ¡Noche ${estado.ultimaCompletada} Completada!\n§e§l☎ Continuar Noche ${sig}\n§7(Clic derecho en el teléfono)`;

    try {
      const pos = absPos(POS_TEXTO_TELEFONO);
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
function setNieblaJugador(jugador, fogId) {
  try { jugador.runCommand("fog @s remove fnaf1_fog"); } catch {}
  if (fogId) {
    try { jugador.runCommand(`fog @s push ${fogId} fnaf1_fog`); } catch {}
  }
}

function actualizarNieblaJugador(jugador) {
  if (!valida(jugador)) return;
  if (estado.modoLuz === "dia") {
    setNieblaJugador(jugador, null);
    try { jugador.removeEffect("darkness"); } catch {}
    return;
  }
  if (estado.apagon || estado.modoLuz === "apagon") {
    // Niebla oscura que deja ver a Freddy parpadeando en el marco de la puerta izquierda!
    setNieblaJugador(jugador, "fnaf1:apagon_fog");
    try { jugador.removeEffect("darkness"); } catch {}
    return;
  }
  try { jugador.removeEffect("darkness"); } catch {}
  if (enCamaras.has(jugador.id)) {
    const ses = enCamaras.get(jugador.id);
    const camAct = ses ? MAPA_FNAF1.camaras[ses.camIdx] : null;
    if (camAct?.audioOnly) {
      setNieblaJugador(jugador, "fnaf1:cam6_fog");
    } else if (luzCamaraActiva && ses && luzCamaraActiva.camIdx === ses.camIdx && luzCamaraActiva.expiraTick > system.currentTick) {
      setNieblaJugador(jugador, "fnaf1:cam_luz_fog");
    } else {
      setNieblaJugador(jugador, "fnaf1:cam_fog");
    }
  } else if (estado.luces.izq || estado.luces.der) {
    setNieblaJugador(jugador, "fnaf1:luz_fog");
  } else {
    setNieblaJugador(jugador, "fnaf1:horror_fog");
  }
}

function actualizarNieblaTodos() {
  for (const p of world.getPlayers()) {
    actualizarNieblaJugador(p);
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
        if (b && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
          b.setType(blkId);
        }
      } catch {}
    }
    if (MAPA_FNAF1.lamparaOficina) {
      try {
        const bl = dim.getBlock(absPos(MAPA_FNAF1.lamparaOficina));
        if (bl && bl.typeId === "fnaf1:lampara_oficina") {
          bl.setPermutation(bl.permutation.withState("fnaf1:encendida", modo === "apagon" ? 0 : 1));
        }
      } catch {}
    }
    if (modo === "noche" || modo === "apagon") {
      try { dim.runCommand("time set midnight"); } catch {}
      try { dim.runCommand("gamerule doDaylightCycle false"); } catch {}
    }
  }
  actualizarVeloOscuridad();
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
  } else if (cambio && !estado.apagon && estado.origen) {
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
    } catch {}
    return;
  }

  const pos = absPos(cam.pos);
  const startYaw = cam.yaw - cam.pan * 0.65;
  try {
    // SIN fade plano oscuro: la transición ahora la hace el destello real de estática TV (0.32s) en JSON UI!
    jugador.runCommand(
      `camera @s set minecraft:free pos ${pos.x.toFixed(2)} ${pos.y.toFixed(2)} ${pos.z.toFixed(2)} rot ${cam.pitch.toFixed(1)} ${startYaw.toFixed(1)}`
    );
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
      if (b && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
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
  // Restaurar luz ambiental exacta de esa habitación si había light_block propio
  aplicarModoLuz(estado.modoLuz);
  if (!silencioso) {
    for (const p of world.getPlayers()) {
      const ses = enCamaras.get(p.id);
      if (ses && ses.camIdx === prevIdx) {
        sonidoEnCamara(p, "random.click", { volume: 0.45, pitch: 0.72 });
      }
    }
  }
}

function activarLuzCamara(jugador) {
  const ses = enCamaras.get(jugador.id);
  if (!ses || !estado.origen) return;
  const cam = MAPA_FNAF1.camaras[ses.camIdx];

  // En CAM 6 (deshabilitada) solo suena clic apagado de error
  if (cam.audioOnly) {
    sonidoEnCamara(jugador, "random.click", { volume: 0.7, pitch: 0.45 });
    abrirMenuCamaras(jugador, null, 0, true);
    return;
  }

  // Si hay distorsión de Freddy/Bonnie/Chica en esta cámara, NO se puede encender la luz (¡con Foxy SÍ!)
  const conDistorsionBloq =
    hayDistorsionBloqueanteEnCamara(ses.camIdx) ||
    (interferenciaBloqueante.get(ses.camIdx) ?? 0) > system.currentTick;
  if (conDistorsionBloq) {
    if (luzCamaraActiva && luzCamaraActiva.camIdx === ses.camIdx) apagarLuzCamara(true);
    sonidoEnCamara(jugador, "random.fizz", { volume: 0.5, pitch: 1.8 });
    sonidoEnCamara(jugador, "random.click", { volume: 0.65, pitch: 0.45 });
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

// ── TELÉFONO DE PHONE GUY (AUDIO .OGG + SUBTÍTULOS 3D ANIMADOS SOBRE EL TELÉFONO) ──
function envolverDosLineas(texto, maxCols = 30, col = "§f") {
  if (texto.length <= maxCols) return texto;
  const palabras = texto.split(" ");
  const lineas = [];
  let actual = "";
  for (const w of palabras) {
    if (!actual) {
      actual = w;
    } else if ((actual + " " + w).length <= maxCols) {
      actual += " " + w;
    } else {
      lineas.push(actual);
      actual = w;
    }
  }
  if (actual) lineas.push(actual);
  return lineas.join(`\n${col}`);
}

function limpiarEntidadesTextoTelefono() {
  const dim = getDimOficina();
  if (!dim || !estado.origen) return;
  try {
    const pos = absPos(POS_TEXTO_TELEFONO);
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
    sonido(dim, "random.click", absPos(POS_TEXTO_TELEFONO), { volume: 0.85, pitch: 0.65 });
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

  // Spawnear entidad invisible flotante justo arriba del teléfono del escritorio!
  let ent = null;
  try {
    ent = dim.spawnEntity("fnaf1:texto_telefono", absPos(POS_TEXTO_TELEFONO));
    ent.nameTag = "§6☎ §e♪ Ring... Ring... ♪";
  } catch {}

  llamadaActiva = {
    noche: Number(clave),
    tickInicio: system.currentTick,
    guion,
    ent,
    ultimoTag: "",
  };
}

function actualizarSubtituloTelefono() {
  if (!llamadaActiva) return;
  const elapsed = system.currentTick - llamadaActiva.tickInicio;
  if (elapsed >= llamadaActiva.guion.duracionTicks) {
    detenerLlamadaTelefono(true);
    return;
  }

  let ent = llamadaActiva.ent;
  if (!ent || !valida(ent)) {
    const dim = getDimOficina();
    if (dim && estado.origen) {
      try {
        ent = dim.spawnEntity("fnaf1:texto_telefono", absPos(POS_TEXTO_TELEFONO));
        llamadaActiva.ent = ent;
      } catch { return; }
    } else return;
  }

  // Buscar la línea activa según el timestamp exacto sincronizado con el .ogg
  let activa = null;
  for (const l of llamadaActiva.guion.lineas) {
    if (elapsed >= l.inicioTick && elapsed <= l.finTick) {
      activa = l;
      break;
    }
  }

  let tag = "";
  if (activa) {
    if (activa.esTimbre) {
      const pulso = Math.floor(elapsed / 6) % 2 === 0;
      tag = pulso ? "§6☎ §e§l♪ Ring... Ring... ♪" : "§e☎ §7♪ Ring... Ring... ♪";
    } else if (Array.isArray(activa.palabras) && activa.palabras.length > 0) {
      // Animación SUAVE LETRA POR LETRA (20 FPS) anclada a cada palabra + desvanecimiento suave al terminar!
      const pals = activa.palabras;
      let idxActual = 0;
      for (let i = 0; i < pals.length; i++) {
        if (elapsed >= pals[i][0]) idxActual = i;
      }
      const previas = pals.slice(0, idxActual).map((p) => p[1]);
      const [wIni, wTxt] = pals[idxActual];
      const wFin = idxActual + 1 < pals.length
        ? Math.max(wIni + 2, pals[idxActual + 1][0])
        : Math.max(wIni + 4, activa.finTick - 7);
      const frac = Math.max(0, Math.min(1, (elapsed - wIni) / Math.max(2, wFin - wIni)));
      const letras = Math.max(1, Math.ceil(wTxt.length * frac));
      const palabraParcial = wTxt.slice(0, letras);
      const parcial = previas.length > 0 ? `${previas.join(" ")} ${palabraParcial}` : palabraParcial;
      const terminado = idxActual === pals.length - 1 && letras >= wTxt.length;
      const rem = activa.finTick - elapsed;

      // Desvanecimiento suave al terminar el párrafo (blanco §f -> gris claro §7 -> gris oscuro §8 + recogido gradual!)
      let colTxt = "§f";
      let colHdr = "§e";
      let textoMostrar = parcial;
      if (terminado && rem <= 6) {
        if (rem >= 5) {
          colTxt = "§7";
          colHdr = "§e";
        } else if (rem >= 3) {
          colTxt = "§8";
          colHdr = "§7";
        } else {
          colTxt = "§8";
          colHdr = "§8";
          // Recorte suave final desde los bordes para que se disuelva sin corte seco
          const keep = Math.max(4, Math.floor(parcial.length * (rem / 3)));
          textoMostrar = `${parcial.slice(0, keep)}...`;
        }
      }
      const formateado = envolverDosLineas(textoMostrar, 30, colTxt);
      const cierre = terminado ? (rem <= 2 ? "" : '"') : "§7▌";
      tag = `${colHdr}☎ Teléfono · Noche ${llamadaActiva.noche} §8(clic: colgar)\n${colTxt}"${formateado}${cierre}§r`;
    } else {
      const durLinea = Math.max(10, activa.finTick - activa.inicioTick);
      const prog = Math.min(1, (elapsed - activa.inicioTick) / Math.max(8, durLinea * 0.90));
      const chars = Math.max(1, Math.ceil(activa.texto.length * prog));
      const parcial = activa.texto.slice(0, chars);
      const formateado = envolverDosLineas(parcial, 30, "§f");
      tag = `§e☎ Teléfono · Noche ${llamadaActiva.noche} §8(clic: colgar)\n§f"${formateado}${prog < 1 ? "§7▌" : '"'}§r`;
    }
  } else {
    const remFin = llamadaActiva.guion.duracionTicks - elapsed;
    tag = remFin <= 14
      ? (remFin <= 6 ? "§8☎ ..." : "§7☎ Llamada finalizada...")
      : `§7☎ Teléfono · Noche ${llamadaActiva.noche} §8...`;
  }

  if (tag !== llamadaActiva.ultimoTag) {
    llamadaActiva.ultimoTag = tag;
    try { ent.nameTag = tag; } catch {}
  }
}

// alMostrar: callback que se ejecuta SOLO cuando el formulario realmente se abrió (estática ya en pantalla).
// sinFlash: si es true (al prender la luz de cámara), oculta el destello de estática!
function abrirMenuCamaras(jugador, alMostrar = null, intento = 0, sinFlash = false) {
  if (!enCamaras.has(jugador.id) || menuCamAbierto.has(jugador.id)) return;
  const ses = enCamaras.get(jugador.id);
  const cam = MAPA_FNAF1.camaras[ses.camIdx];
  menuCamAbierto.add(jugador.id);

  const horaTxt = estado.hora === 0 ? "12 AM" : `${estado.hora} AM`;
  const pct = Math.ceil(estado.energia);
  const colE = pct > 40 ? "§a" : pct > 15 ? "§e" : "§c";
  const nocheLbl = estado.nocheNumero >= 6 ? "4/20" : `N${estado.nocheNumero}`;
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
    menuCamAbierto.delete(jugador.id);
    if (!valida(jugador) || !enCamaras.has(jugador.id)) {
      if (runCam !== null) system.clearRun(runCam);
      return;
    }

    // UserBusy: el form NO se abrió -> cancelar el cambio de cámara pendiente y reintentar todo junto
    if (res.canceled && res.cancelationReason === "UserBusy") {
      if (runCam !== null) { system.clearRun(runCam); runCam = null; }
      if (intento < 20) {
        system.runTimeout(() => {
          if (valida(jugador) && enCamaras.has(jugador.id)) abrirMenuCamaras(jugador, alMostrar, intento + 1, sinFlash);
        }, 2);
      } else if (alMostrar) {
        alMostrar();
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
  if (!estado.origen) {
    jugador.sendMessage("§c[FNAF 1] §7Primero construye la pizzería con §f/scriptevent fnaf1:construir§7.");
    return;
  }
  if (estado.apagon) {
    sonidoJugador(jugador, "random.click", { volume: 0.7, pitch: 0.5 });
    jugador.onScreenDisplay.setActionBar("§c[SIN ENERGÍA — MONITOR APAGADO]");
    return;
  }
  if (animAbriendoCam.has(jugador.id)) return;
  if (enCamaras.has(jugador.id)) {
    abrirMenuCamaras(jugador);
    return;
  }

  if (estado.luces.izq) setLuzPasillo("izq", false, true);
  if (estado.luces.der) setLuzPasillo("der", false, true);

  // Recuerda tu última cámara vista como en el FNAF 1 original!
  const camInicial = ultimaCamPorJugador.get(jugador.id) ?? 0;
  enCamaras.set(jugador.id, { camIdx: camInicial, dir: 1, panTicks: 0 });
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
  apagarLuzCamara(true);
  notificarCerrarCamara(); // Bloqueo oficial de Foxy al bajar el monitor!
  try { jugador.removeEffect("night_vision"); } catch {}
  actualizarVeloOscuridad();
  actualizarNieblaJugador(jugador);
  // ¡CERO pantalla gris (`camera fade`)! Restaura la oficina al instante y baja el monitor animado!
  try { jugador.runCommand("camera @s clear"); } catch {}
  if (!sinAnim) {
    reproducirAnimMonitor(jugador, false);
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
  actualizarRelojYPanelOficina(true);
  iniciarSecuenciaApagonFreddy(getAnimCtx());
}

// ── INICIAR NOCHE (1..5 OFICIALES DE FNAF 1 O 6 = CUSTOM 4/20) ─
function iniciarNoche(jugador, numNoche = 1) {
  if (!estado.origen) {
    jugador?.sendMessage("§c[FNAF 1] §7Construye la pizzería primero con §f/scriptevent fnaf1:construir§7.");
    return;
  }
  estado.nocheActiva = true;
  estado.nocheNumero = numNoche;
  estado.apagon = false;
  estado.energia = 100.0;
  estado.hora = 0;
  estado.ticksHora = 0;

  // ¡OSCURIDAD NOCTURNA COHERENTE + NIEBLA DE TERROR + IA OFICIAL DE FNAF 1!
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
  reiniciarAnimatronicos(getAnimCtx(), numNoche);

  const subtitulo = numNoche >= 6
    ? "§4Custom Night 20/20/20/20  —  Freddy Fazbear's Pizza"
    : `§7Noche ${numNoche}  —  Freddy Fazbear's Pizza`;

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
    p.onScreenDisplay.setTitle("§f§l12:00 AM", {
      subtitle: subtitulo,
      fadeInDuration: 6,
      stayDuration: 45,
      fadeOutDuration: 12,
    });
    sonidoJugador(p, "note.bell", { volume: 0.9, pitch: 0.85 });
  }

  detenerLlamadaTelefono(true);
  apagarLuzCamara(true);
  actualizarTelefonoBrillante(true);
  actualizarRelojYPanelOficina(true);
  if (numNoche >= 1 && numNoche <= 6) {
    system.runTimeout(() => {
      if (estado.nocheActiva && !estado.apagon) {
        iniciarLlamadaTelefono(numNoche);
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

  detenerLlamadaTelefono(true);
  apagarLuzCamara(true);
  const centro = absPos(MAPA_FNAF1.spawnJugador);
  for (const tipo of ["fnaf1:puerta", "fnaf1:ventilador", "fnaf1:tablet_ent", "fnaf1:telefono_ent", "fnaf1:cortina_pirate", "fnaf1:asiento", "fnaf1:texto_telefono"]) {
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

    // Activar desde ya la atmósfera tenebrosa + niebla de terror + velo oscuro exterior + teléfono brillante!
    estado.nocheActiva = false;
    estado.hora = 0;
    estado.energia = 100.0;
    estado.siguienteNoche = 1;
    estado.ultimaCompletada = 0;
    guardarProgresoNoche();
    aplicarModoLuz("noche");
    actualizarVeloOscuridad();
    actualizarRelojYPanelOficina(true);
    actualizarTelefonoBrillante(true);
    detenerMusicaFnaf(true);
    reproducirSonidoGlobal("fnaf1.ambience_office", 0.42, true);
    ticksAmbienteOficina = 0;

    const sp = absPos(MAPA_FNAF1.spawnJugador);
    try {
      jugador.teleport(
        { x: sp.x, y: sp.y, z: sp.z },
        { rotation: { x: MAPA_FNAF1.spawnJugador.pitch, y: MAPA_FNAF1.spawnJugador.yaw } }
      );
    } catch {}

    jugador.sendMessage("§a[FNAF 1] §f¡Pizzería completa construida en modo tenebroso (55x8x54 + 11 cámaras)!");
    jugador.sendMessage("§7• Tablet en el escritorio: §eClic izq §7= recoger/dejar en la mesa  |  §eClic der §7= abrir cámaras");
    jugador.sendMessage("§7• Botón §cDOOR §7= Puerta 2x3  |  Botón §bLIGHT §7= Luz de pasillo  |  Teléfono = Iniciar/Silenciar llamada");
    jugador.sendMessage("§7• Sillas = Clic para sentarte  |  Pizzas = Clic para comer  |  §f/scriptevent fnaf1:dia §7= luz clara");
  }, 8);
}

// ── CUSTOM BLOCK COMPONENTS (1 CLIC DERECHO SIN SHIFT) ───────
if (system.beforeEvents?.startup?.subscribe) {
  system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
    // 1. Botón PUERTA dedicado (DOOR)
    blockComponentRegistry.registerCustomComponent("fnaf1:boton_puerta_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 4) return;
        ultimoInteract.set(p.id, t);

        if (estado.apagon) {
          sonido(b.dimension, "random.click", b.location, { volume: 0.6, pitch: 0.45 });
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
        if (!b || !p) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 4) return;
        ultimoInteract.set(p.id, t);

        if (estado.apagon) {
          sonido(b.dimension, "random.click", b.location, { volume: 0.6, pitch: 0.45 });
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

    // 4. Monitor CRT en mesa -> Cámaras
    blockComponentRegistry.registerCustomComponent("fnaf1:monitor_cc", {
      onPlayerInteract(ev) {
        const p = ev.player;
        if (!p || p.isSneaking) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 5) return;
        ultimoInteract.set(p.id, t);
        entrarACamaras(p);
      },
    });

    // 5. Póster CELEBRATE! -> *Boop!*
    blockComponentRegistry.registerCustomComponent("fnaf1:poster_cc", {
      onPlayerInteract(ev) {
        const b = ev.block, p = ev.player;
        if (!b || !p) return;
        const t = system.currentTick;
        if (t - (ultimoInteract.get(p.id) ?? -99) < 4) return;
        ultimoInteract.set(p.id, t);
        sonido(b.dimension, "mob.fox.screech", b.location, { volume: 0.35, pitch: 2.0 });
        sonido(b.dimension, "note.pling", b.location, { volume: 0.9, pitch: 1.95 });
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
        try {
          b.dimension.spawnParticle("minecraft:basic_flame_particle", {
            x: b.location.x + 0.5, y: b.location.y + 0.82, z: b.location.z + 0.5,
          });
        } catch {}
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
// También soporta clic izquierdo en `fnaf1:telefono_ent` como respaldo directo de clic derecho!
suscribir("entityHitEntity", (ev) => {
  const p = ev.damagingEntity;
  const target = ev.hitEntity;
  if (!p || p.typeId !== "minecraft:player" || !target) return;
  if (target.typeId === "fnaf1:tablet_ent") {
    recogerTabletEntidad(p, target);
    return;
  }
  if (target.typeId === "fnaf1:telefono_ent") {
    const t = system.currentTick;
    if (t - (ultimoInteract.get(p.id) ?? -99) < 10) return;
    ultimoInteract.set(p.id, t);
    manejarClicTelefono(p);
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
  if (t - (ultimoInteract.get(p.id) ?? -99) < 5) return;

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
  if (tid !== "fnaf1:ventilador" && tid !== "fnaf1:cortina_pirate" && tid !== "fnaf1:tablet_ent" && tid !== "fnaf1:telefono_ent") return;
  const p = ev.player;
  const t = system.currentTick;
  if (t - (ultimoInteract.get(p.id) ?? -99) < 6) return;
  ultimoInteract.set(p.id, t);
  if (tid === "fnaf1:telefono_ent") {
    system.run(() => manejarClicTelefono(p));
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

  // Transición suave gradual del velo oscuro al caminar hacia/fuera de las puertas (cuando no hay noche activa!)
  if (estado.origen && !estado.nocheActiva && !estado.apagon) {
    actualizarVeloOscuridad(false);
  }

  // Actualizar brillo de espera del teléfono y luz de cámara!
  if (!llamadaActiva && tickGlobal % 20 === 0) {
    actualizarTelefonoBrillante(false);
  }
  if (luzCamaraActiva) {
    const bloqAhora =
      hayDistorsionBloqueanteEnCamara(luzCamaraActiva.camIdx) ||
      (interferenciaBloqueante.get(luzCamaraActiva.camIdx) ?? 0) > system.currentTick;
    if (system.currentTick >= luzCamaraActiva.expiraTick || estado.apagon || bloqAhora) {
      apagarLuzCamara(false);
    } else {
      const flk = Math.random() < 0.16 ? 11 : 15;
      setBloquesLuzCam(luzCamaraActiva.camIdx, flk);
    }
  }

  // Parpadeo eléctrico realista en luces de pasillo + efectos visuales vivos dentro de la oficina!
  const dim = getDimOficina();
  if (dim && !estado.apagon) {
    for (const lado of ["izq", "der"]) {
      if (!estado.luces[lado]) continue;
      const nivel = Math.random() < 0.14 ? (Math.random() < 0.45 ? 7 : 11) : 15;
      aplicarLuzPasillo(dim, lado, nivel);
      if (tickGlobal % 10 === 0) {
        sonido(dim, "block.furnace.lit", absPos(MAPA_FNAF1.puertas[lado].botonLuz), { volume: 0.22, pitch: 1.6 });
      }
    }

    // 1. Llamita viva sutil en la vela de Carl el Cupcake
    if (estado.origen && MAPA_FNAF1.cupcake && tickGlobal % 22 === 0) {
      const cp = absPos(MAPA_FNAF1.cupcake);
      try { dim.spawnParticle("minecraft:basic_flame_particle", { x: cp.x + 0.5, y: cp.y + 0.84, z: cp.z + 0.5 }); } catch {}
    }

    // 2. Chispitas doradas puras en disco ESTRICTAMENTE ENCIMA del auricular (+0.38 -> jamás atraviesan el teléfono!)
    if (estado.origen && !estado.nocheActiva && !llamadaActiva && MAPA_FNAF1.telefono && tickGlobal % 4 === 0) {
      const tp = absPos(MAPA_FNAF1.telefono);
      try { dim.spawnParticle("fnaf1:brillo_oro", { x: tp.x + 0.5, y: tp.y + 0.38, z: tp.z + 0.5 }); } catch {}
    }

    // 3. Chispas eléctricas ocasionales en cables del techo cuando hay carga alta o batería baja (<35%)
    if (estado.origen && (estado.energia < 35 || estado.puertas.izq || estado.puertas.der) && tickGlobal % 34 === 0 && Math.random() < 0.45) {
      const cables = [{ x: 21.5, y: 5.1, z: 43.5 }, { x: 33.5, y: 5.1, z: 43.5 }, { x: 22.5, y: 5.1, z: 49.5 }, { x: 32.5, y: 5.1, z: 49.5 }];
      const cPos = absPos(cables[Math.floor(Math.random() * cables.length)]);
      try { dim.spawnParticle("minecraft:electric_spark_particle", cPos); } catch {}
    }

    // 4. Parpadeo tenso de la luz superior de la oficina cuando la batería cae <= 15%!
    if (estado.origen && estado.nocheActiva && estado.energia <= 15 && MAPA_FNAF1.luzOficina && tickGlobal % 6 === 0) {
      try {
        const lp = dim.getBlock(absPos(MAPA_FNAF1.luzOficina));
        if (lp && (lp.typeId === "minecraft:air" || lp.typeId.startsWith("minecraft:light_block"))) {
          lp.setType(Math.random() < 0.25 ? "minecraft:light_block_6" : "minecraft:light_block_10");
        }
      } catch {}
    }
  }

  // Loop continuo de ambiente de oficina (zumbido del ventilador + drone eléctrico FNAF 1)
  if (estado.origen && estado.ventiladorOn && !estado.apagon && estado.modoLuz !== "dia") {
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
            estado.nocheActiva = false;
            estado.ultimaCompletada = estado.nocheNumero;
            estado.siguienteNoche = estado.nocheNumero >= 6 ? 1 : estado.nocheNumero + 1;
            guardarProgresoNoche();
            detenerMusicaFnaf(true);
            detenerLlamadaTelefono(true);
            apagarLuzCamara(true);
            aplicarModoLuz("dia");
            actualizarTopesPuertas();
            actualizarRelojYPanelOficina(true);
            actualizarTelefonoBrillante(true);
            reiniciarAnimatronicos(getAnimCtx(), estado.siguienteNoche);
            const sigTxt = estado.siguienteNoche >= 6
              ? "§c¡Desbloqueaste la Noche 6 (20/20/20/20)! Revisa el teléfono brillante."
              : `§eEl teléfono brilla para continuar la Noche ${estado.siguienteNoche}!`;
            for (const p of world.getPlayers()) {
              if (enCamaras.has(p.id)) salirDeCamaras(p, true);
              p.onScreenDisplay.setTitle("§a§l6:00 AM", {
                subtitle: `§f¡Sobreviviste a la Noche ${estado.nocheNumero}!`,
                fadeInDuration: 6,
                stayDuration: 70,
                fadeOutDuration: 15,
              });
              p.sendMessage(`§a[FNAF 1] §f¡Noche ${estado.nocheNumero} superada! ${sigTxt}`);
              try { p.runCommand("playsound fnaf1.chime_6am @s ~ ~ ~ 1.0 1.0 1.0"); } catch {}
            }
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
      if (ses) {
        const cam = MAPA_FNAF1.camaras[ses.camIdx];
        p.onScreenDisplay.setActionBar(
          `§c● ${cam.id} §7(${cam.nombre})  §8|  §f${horaTxt}  §8|  §7Energía: ${colE}${pct}%  ${barrasCol}  §8|  §eClic der: Mapa  §bShift: Salir`
        );
      } else if (estado.nocheActiva || estado.apagon) {
        p.onScreenDisplay.setActionBar(
          `§7Noche ${estado.nocheNumero >= 6 ? "4/20" : estado.nocheNumero}  §8|  §f${horaTxt}  §8|  §7Energía: ${colE}${pct}%  §7Uso: ${barrasCol}`
        );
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
  }
});

// ── CONTEXTO COMPARTIDO CON EL MOTOR DE ANIMATRÓNICOS ────────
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
    };
  }
  return _animCtx;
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
  } else if (ev.id === "fnaf1:agresivo" || ev.id === "fnaf1:20") {
    system.run(() => iniciarNoche(player, 6));
  } else if (ev.id === "fnaf1:foxy") {
    system.run(() => forzarCorridaFoxy(getAnimCtx(), player));
  } else if (ev.id === "fnaf1:llamar") {
    system.run(() => {
      const n = Math.max(1, Math.min(6, parseInt(ev.message?.trim() || "", 10) || estado.nocheNumero || 1));
      iniciarLlamadaTelefono(n);
    });
  } else if (ev.id === "fnaf1:reset") {
    system.run(() => {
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
      aplicarModoLuz("noche");
      actualizarRelojYPanelOficina(true);
      actualizarTelefonoBrillante(true);
      reproducirSonidoGlobal("fnaf1.ambience_office", 0.42, true);
      ticksAmbienteOficina = 0;
      reiniciarAnimatronicos(getAnimCtx(), estado.siguienteNoche);
      player.sendMessage("§a[FNAF 1] §fAnimatrónicos devueltos al Show Stage / Pirate Cove y oficina reiniciada.");
    });
  } else if (ev.id === "fnaf1:dia") {
    system.run(() => {
      estado.nocheActiva = false;
      estado.apagon = false;
      detenerMusicaFnaf(true);
      aplicarModoLuz("dia");
      actualizarTopesPuertas();
      setVentilador(true);
      player.sendMessage("§a[FNAF 1] §fNiebla desactivada y luces de exploración encendidas.");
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
    actualizarVeloOscuridad();
    actualizarRelojYPanelOficina(true);
    actualizarTelefonoBrillante(true);
  }, 20);
  iniciarBucleAnimatronicos(getAnimCtx());
  console.warn("[FNAF 1 v7] Pizzeria completa + oscuridad real + reloj/energia LED + 6 noches con voz listos.");
});
