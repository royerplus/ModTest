// ─────────────────────────────────────────────────────────────
//  FNAF 1 — MOTOR DE ANIMATRÓNICOS ROBÓTICOS (CAMINATA FLUIDA SIN TP)
//  Freddy, Bonnie, Chica y Foxy con:
//   • Navegación por grafo de pasillos 100% libre de colisiones (BFS)
//   • Caminata robótica pesada con pisadas metálicas sincronizadas al paso
//   • Mirada directa a cada cámara (cuerpo + cabeza apuntando al lente!)
//   • Mecánica oficial de Foxy (4 fases en cortina de Pirate Cove + corrida brutal por CAM 2A + golpes a puerta!)
//   • Freddy se congela al mirarlo en cámara y tiene una secuencia musical durante el apagón.
//   • Sustos de ventana al prender LIGHT + Jumpscare 3D animado con cámara bloqueada!
// ─────────────────────────────────────────────────────────────

import { world, system } from "@minecraft/server";
import { MAPA_FNAF1 } from "./mapa_coords.js";
import { MARCHA, GOLPE, DESPERTAR, ACERCON, ENTRADA, APAGON_MUSICA } from "./animatronicos_marcha.js";

// Grafo de nodos caminables de la pizzería v5 (lo escribe tools/fnaf1_estructura_v5.py)
export const NODOS = {
  stage_bonnie:     { x: 22.5, y: 2.0, z: 4.5, camIdx: 0, lookYaw: 0 },
  stage_freddy:     { x: 27.5, y: 2.0, z: 4.5, camIdx: 0, lookYaw: 0 },
  stage_chica:      { x: 32.5, y: 2.0, z: 4.5, camIdx: 0, lookYaw: 0 },
  stage_step_w:     { x: 22.5, y: 1.5, z: 8.5 },
  stage_step_c:     { x: 27.5, y: 1.5, z: 8.5 },
  stage_step_e:     { x: 32.5, y: 1.5, z: 8.5 },
  stage_front_w:    { x: 22.5, y: 1.0, z: 11.0, camIdx: 0 },
  stage_front_c:    { x: 27.5, y: 1.0, z: 11.0, camIdx: 0 },
  stage_front_e:    { x: 32.5, y: 1.0, z: 11.0, camIdx: 0 },
  dining_nw:        { x: 15.5, y: 1.0, z: 11.5, camIdx: 1 },
  dining_w_mid:     { x: 15.5, y: 1.0, z: 18.0, camIdx: 1 },
  dining_sw:        { x: 16.5, y: 1.0, z: 26.5, camIdx: 1 },
  dining_c_mid:     { x: 27.5, y: 1.0, z: 18.0, camIdx: 1 },
  dining_c_south:   { x: 27.5, y: 1.0, z: 26.5, camIdx: 1 },
  dining_ne:        { x: 39.0, y: 1.0, z: 12.5, camIdx: 1 },
  dining_e_mid:     { x: 39.5, y: 1.0, z: 18.0, camIdx: 1 },
  dining_se:        { x: 38.5, y: 1.0, z: 26.5, camIdx: 1 },
  backstage_door:   { x: 15.0, y: 1.0, z: 7.6 },
  backstage_cam:    { x: 10.5, y: 1.0, z: 5.5, camIdx: 8 },
  pirate_hide:      { x: 9.0, y: 2.0, z: 20.0, camIdx: 2, lookYaw: -90 },
  pirate_peek1:     { x: 11.1, y: 2.0, z: 20.0, camIdx: 2 },
  pirate_peek2:     { x: 11.7, y: 2.0, z: 20.0, camIdx: 2 },
  pirate_exit:      { x: 14.5, y: 1.0, z: 20.0, camIdx: 2 },
  restrooms_door:   { x: 43.6, y: 1.0, z: 12.0 },
  restrooms_cam:    { x: 52.5, y: 1.0, z: 12.0, camIdx: 10 },
  west_entry:       { x: 16.6, y: 1.0, z: 30.5, camIdx: 3 },
  west_closet_j:    { x: 16.6, y: 1.0, z: 35.5, camIdx: 3 },
  west_2a:          { x: 16.6, y: 1.0, z: 37.0, camIdx: 3 },
  supply_closet:    { x: 10.5, y: 1.0, z: 36.5, camIdx: 5 },
  west_window:      { x: 17.7, y: 1.0, z: 44.5, camIdx: 4, windowSide: "izq", lookYaw: -90 },
  west_door:        { x: 17.9, y: 1.0, z: 49.0, camIdx: 4, doorSide: "izq", lookYaw: -90 },
  west_2b:          { x: 16.9, y: 1.0, z: 50.7, camIdx: 4 },
  east_entry:       { x: 38.4, y: 1.0, z: 30.5, camIdx: 6 },
  east_kitchen_j:   { x: 38.4, y: 1.0, z: 34.0, camIdx: 6 },
  kitchen_cam:      { x: 31.5, y: 1.0, z: 34.0, camIdx: 9, isKitchen: true },
  east_4a:          { x: 38.4, y: 1.0, z: 37.0, camIdx: 6 },
  east_window:      { x: 37.3, y: 1.0, z: 44.5, camIdx: 7, windowSide: "der", lookYaw: 90 },
  east_door:        { x: 37.1, y: 1.0, z: 49.0, camIdx: 7, doorSide: "der", lookYaw: 90 },
  east_4b:          { x: 38.1, y: 1.0, z: 50.7, camIdx: 7 },
};

const ARISTAS = [
  ["stage_bonnie", "stage_step_w"],
  ["stage_step_w", "stage_front_w"],
  ["stage_freddy", "stage_step_c"],
  ["stage_step_c", "stage_front_c"],
  ["stage_chica", "stage_step_e"],
  ["stage_step_e", "stage_front_e"],
  ["stage_front_w", "stage_front_c"],
  ["stage_front_c", "stage_front_e"],
  ["stage_front_w", "dining_nw"],
  ["stage_front_c", "dining_c_mid"],
  ["stage_front_e", "dining_ne"],
  ["dining_nw", "backstage_door"],
  ["backstage_door", "backstage_cam"],
  ["dining_nw", "dining_w_mid"],
  ["dining_w_mid", "dining_sw"],
  ["dining_w_mid", "pirate_exit"],
  ["pirate_exit", "pirate_peek2"],
  ["pirate_peek2", "pirate_peek1"],
  ["pirate_peek1", "pirate_hide"],
  ["dining_c_mid", "dining_c_south"],
  ["dining_sw", "dining_c_south"],
  ["dining_c_south", "dining_se"],
  ["dining_ne", "restrooms_door"],
  ["restrooms_door", "restrooms_cam"],
  ["dining_ne", "dining_e_mid"],
  ["dining_e_mid", "dining_se"],
  ["dining_sw", "west_entry"],
  ["west_entry", "west_closet_j"],
  ["west_closet_j", "supply_closet"],
  ["west_closet_j", "west_2a"],
  ["west_2a", "west_window"],
  ["west_window", "west_door"],
  ["west_door", "west_2b"],
  ["dining_se", "east_entry"],
  ["east_entry", "east_kitchen_j"],
  ["east_kitchen_j", "kitchen_cam"],
  ["east_kitchen_j", "east_4a"],
  ["east_4a", "east_window"],
  ["east_window", "east_door"],
  ["east_door", "east_4b"],
];

const ADY = {};
for (const k of Object.keys(NODOS)) ADY[k] = [];
for (const [a, b] of ARISTAS) {
  ADY[a].push(b);
  ADY[b].push(a);
}

function rutaBFS(inicio, fin) {
  if (inicio === fin) return [];
  const visit = new Set([inicio]);
  const cola = [[inicio]];
  while (cola.length > 0) {
    const camino = cola.shift();
    const ult = camino[camino.length - 1];
    for (const vec of ADY[ult] ?? []) {
      if (visit.has(vec)) continue;
      const nuevo = [...camino, vec];
      if (vec === fin) return nuevo.slice(1);
      visit.add(vec);
      cola.push(nuevo);
    }
  }
  return [];
}

function esNodoOficina(nid) {
  return nid === "west_window" || nid === "west_door" || nid === "east_window" || nid === "east_door";
}

// Asigna una ruta BFS, fija las cámaras origen/destino para pisadas y notifica interferencia en ambas cámaras.
function iniciarRuta(b, dest, ctx = null) {
  // Si empieza una nueva aproximación desde fuera de los puntos ciegos, habilita de nuevo el susto al alumbrar!
  // Si solo pasa de ventana -> puerta en la misma visita, conserva si ya fue alumbrado en la ventana!
  if (!esNodoOficina(b.nodoActual)) {
    b.sustoVentanaDado = false;
    b.gemidoPuertaDado = false;
  }
  const ruta = rutaBFS(b.nodoActual, dest);
  b.colaNodos = ruta;
  if (ruta.length > 0) {
    let orig = NODOS[b.nodoActual]?.camIdx ?? null;
    if (orig === null) {
      for (const nid of ruta) {
        if (NODOS[nid]?.camIdx !== undefined) { orig = NODOS[nid].camIdx; break; }
      }
    }
    let fin = NODOS[dest]?.camIdx ?? null;
    if (fin === null) {
      for (let i = ruta.length - 1; i >= 0; i--) {
        if (NODOS[ruta[i]]?.camIdx !== undefined) { fin = NODOS[ruta[i]].camIdx; break; }
      }
    }
    b.camOrigen = orig;
    b.camDestino = fin;
    if (ctx) {
      const esFoxy = b.id === "foxy";
      // Estática inmediata tanto en la cámara de donde sale ("de donde viene") como hacia donde se dirige ("hacia donde va")
      if (orig !== null) ctx.notificarInterferenciaCamara?.(orig, esFoxy);
      if (fin !== null && fin !== orig) ctx.notificarInterferenciaCamara?.(fin, esFoxy);
    }
  } else {
    b.camOrigen = null;
    b.camDestino = null;
  }
  return ruta;
}

function normAngle(deg) {
  let a = ((deg + 180) % 360 + 360) % 360 - 180;
  return a;
}

function lerpAngle(actual, objetivo, maxStep) {
  const diff = normAngle(objetivo - actual);
  if (Math.abs(diff) <= maxStep) return normAngle(objetivo);
  return normAngle(actual + Math.sign(diff) * maxStep);
}

function yawHacia(desde, hacia) {
  const dx = hacia.x - desde.x;
  const dz = hacia.z - desde.z;
  if (dx * dx + dz * dz < 1e-5) return 0;
  return normAngle((Math.atan2(-dx, dz) * 180) / Math.PI);
}

function valida(ent) {
  if (!ent) return false;
  const v = ent.isValid;
  return typeof v === "function" ? v.call(ent) : Boolean(v);
}

// Estado interno de los 4 animatrónicos + Niveles de IA oficiales de FNAF 1 (escala 0..20)
const ANIM_IDS = ["freddy", "bonnie", "chica", "foxy"];
const bots = {};
let jumpscareActivo = false;
let blackoutBossActivo = false;
let nocheNumero = 1; // 1..5 = Noches oficiales, 6 = Overtime (Noche 6 real), 7 = Custom Night
let customAI = { freddy: 20, bonnie: 20, chica: 20, foxy: 20 };
let freddyMirandoCamStage = false; // Easter egg 10% en CAM 1A cuando Freddy queda solo en el escenario!
let aiActual = { freddy: 0, bonnie: 0, chica: 0, foxy: 0 };
let foxyLockoutTicks = 0; // Bloqueo oficial de Foxy al cerrar el monitor (0.85..16.65s, fiel al 0.83..16.67s de FNAF 1)
let foxyGolpes = 0;       // Escala progresiva oficial de drenaje cuando Foxy golpea la puerta (-1%, -6%, -11%, -16%...)
let tickBot = 0;

export function hayJumpscareActivo() {
  return jumpscareActivo;
}

// Niveles base de IA al inicio de cada noche (12 AM) fieles al FNAF 1 original!
const AI_BASE_NOCHE = {
  1: { freddy: 0,  bonnie: 0,  chica: 0,  foxy: 0  }, // Noche 1: 0/0/0/0 hasta 2 AM (B+1), 3 AM (B/C/F+1), 4 AM (B/C/F+1)
  2: { freddy: 0,  bonnie: 3,  chica: 1,  foxy: 1  }, // Noche 2 oficial
  3: { freddy: 1,  bonnie: 0,  chica: 5,  foxy: 2  }, // Noche 3 oficial
  4: { freddy: 2,  bonnie: 2,  chica: 4,  foxy: 6  }, // Noche 4 oficial
  5: { freddy: 3,  bonnie: 5,  chica: 7,  foxy: 5  }, // Noche 5 oficial
  6: { freddy: 4,  bonnie: 10, chica: 12, foxy: 16 }, // Noche 6 oficial (Overtime!)
  7: { freddy: 20, bonnie: 20, chica: 20, foxy: 20 }, // Noche 7 (Custom Night — sobrescrito por customAI)
};

export function setFreddyMirandoCamara(activo) {
  freddyMirandoCamStage = Boolean(activo);
}

// Intervalos oficiales de "Movement Opportunity" de Scott Cawthon (en ticks de 20Hz):
// Freddy: 3.02s (60t), Bonnie: 4.97s (99t), Chica: 4.98s (100t), Foxy: 5.01s (100t)
const INTERVALO_OPORTUNIDAD = {
  freddy: 60,
  bonnie: 99,
  chica:  100,
  foxy:   100,
};

let freddyNoche4Base = 1; // En FNAF 1 original, Freddy en Noche 4 tiene 50/50 de empezar en 1 o 2

export function aplicarNivelHora(hora) {
  const base = nocheNumero >= 7 ? customAI : (AI_BASE_NOCHE[nocheNumero] ?? AI_BASE_NOCHE[1]);
  const ai = { ...base };
  if (nocheNumero === 4) {
    ai.freddy = freddyNoche4Base;
  }
  if (nocheNumero <= 6) {
    // Escala horaria basada en FNAF 1 (2 AM Bonnie +1, 3 AM y 4 AM Bonnie/Chica/Foxy +1; Freddy no sube por hora).
    // En Noche 1 mantenemos a Foxy estrictamente en 0 toda la noche (solo Bonnie y Chica activos en la primera noche).
    if (hora >= 2) ai.bonnie += 1;
    if (hora >= 3) { ai.bonnie += 1; ai.chica += 1; if (nocheNumero >= 2) ai.foxy += 1; }
    if (hora >= 4) { ai.bonnie += 1; ai.chica += 1; if (nocheNumero >= 2) ai.foxy += 1; }
  }
  for (const k of ANIM_IDS) {
    aiActual[k] = Math.min(20, Math.max(0, ai[k]));
  }
}

export function notificarCerrarCamara() {
  // Bloqueo oficial de Foxy al cerrar el monitor (0.85s a 16.65s, fiel al 0.83s..16.67s de FNAF 1!)
  foxyLockoutTicks = 17 + Math.floor(Math.random() * 317);
}

export function hayMovimientoEnCamara(camIdx) {
  for (const cid of ANIM_IDS) {
    const b = bots[cid];
    if (!b) continue;
    const nodoAct = NODOS[b.nodoActual];
    const nodoSig = b.colaNodos.length > 0 ? NODOS[b.colaNodos[0]] : null;
    if (
      b.colaNodos.length > 0 &&
      (nodoAct?.camIdx === camIdx || nodoSig?.camIdx === camIdx || b.camOrigen === camIdx || b.camDestino === camIdx)
    ) {
      return true;
    }
    if (camIdx === 9 && nodoAct?.isKitchen) {
      return true;
    }
  }
  return false;
}

// Distorsión que BLOQUEA la luz de la cámara: aplica a Freddy, Bonnie y Chica, PERO CON FOXY SÍ SE PUEDE ILUMINAR!
export function hayDistorsionBloqueanteEnCamara(camIdx) {
  for (const cid of ANIM_IDS) {
    if (cid === "foxy") continue;
    const b = bots[cid];
    if (!b) continue;
    const nodoAct = NODOS[b.nodoActual];
    const nodoSig = b.colaNodos.length > 0 ? NODOS[b.colaNodos[0]] : null;
    if (
      b.colaNodos.length > 0 &&
      (nodoAct?.camIdx === camIdx || nodoSig?.camIdx === camIdx || b.camOrigen === camIdx || b.camDestino === camIdx)
    ) {
      return true;
    }
    if (camIdx === 9 && nodoAct?.isKitchen) {
      return true;
    }
  }
  return false;
}

// Rutas con ramificaciones reales del FNAF 1 original!
// (Backstage, Closet, Baños y Cocina son desvíos opcionales para Bonnie/Chica,
//  así no tardan 6 turnos obligatorios y llegan a tu puerta al ritmo exacto del original!)
// v5: la parada "2B"/"4B" es la esquina pegada a la puerta (mirando a su cámara, como en el original)
// o, a veces, la ventana. Son la misma parada: el número de pasos hasta tu puerta no cambia.
const CAMINO_PRINCIPAL = {
  bonnie: ["dining_w_mid", "west_2a", "west_2b", "west_door"],
  chica:  ["dining_e_mid", "east_4a", "east_4b", "east_door"],
  freddy: ["dining_c_mid", "restrooms_cam", "kitchen_cam", "east_4a", "east_4b", "east_door"],
};
const VENTANA_EN_VEZ_DE_ESQUINA = { west_2b: "west_window", east_4b: "east_window" };
const PROB_VENTANA = 0.5;

// Revisa si algún otro animatrónico ocupa, va hacia o tiene reservado este nodo (evita superposición en 3D).
function nodoOcupadoPorOtro(nodoId, cidExcluido) {
  if (!nodoId) return false;
  for (const cid of ANIM_IDS) {
    if (cid === cidExcluido) continue;
    const o = bots[cid];
    if (!o) continue;
    if (o.destinoPendiente === nodoId) return true;
    if (o.colaNodos.length > 0) {
      if (o.colaNodos[o.colaNodos.length - 1] === nodoId) return true;
    } else if (o.nodoActual === nodoId) {
      return true;
    }
  }
  return false;
}

// Alternativas dentro de la misma sala/zona cuando el nodo preferido está ocupado por otro animatrónico.
// Salas de un solo hueco (puertas, baños, cocina) no tienen alternativa: el animatrónico espera a que se libere.
const ALTERNATIVAS_NODO = {
  dining_w_mid: ["dining_sw", "dining_nw"],
  dining_c_mid: ["dining_c_south"],
  dining_e_mid: ["dining_se", "dining_ne"],
  west_2a:      ["west_entry"],
  west_2b:      ["west_window", "west_2a"],
  west_window:  ["west_2b", "west_2a"],
  east_4a:      ["east_entry", "east_kitchen_j"],
  east_4b:      ["east_window", "east_4a"],
  east_window:  ["east_4b", "east_4a"],
};

function resolverNodoLibre(candidato, cid) {
  if (!candidato) return null;
  if (!nodoOcupadoPorOtro(candidato, cid)) return candidato;
  for (const alt of ALTERNATIVAS_NODO[candidato] ?? []) {
    if (!nodoOcupadoPorOtro(alt, cid)) return alt;
  }
  return null;
}

function paradaEsquina(nodo, cid = null) {
  const ventana = VENTANA_EN_VEZ_DE_ESQUINA[nodo];
  if (!ventana) return nodo;
  const preferido = Math.random() < PROB_VENTANA ? ventana : nodo;
  if (!cid) return preferido;
  if (!nodoOcupadoPorOtro(preferido, cid)) return preferido;
  const otro = preferido === ventana ? nodo : ventana;
  if (!nodoOcupadoPorOtro(otro, cid)) return otro;
  return preferido;
}

const DESVIOS_OPCIONALES = {
  bonnie: { dining_w_mid: "backstage_cam", west_2a: "supply_closet" },
  chica:  { dining_e_mid: "restrooms_cam", east_4a: "kitchen_cam" },
  freddy: {},
};

function crearEstadoInicial(cid) {
  const nodoInicio =
    cid === "freddy" ? "stage_freddy" :
    cid === "bonnie" ? "stage_bonnie" :
    cid === "chica"  ? "stage_chica"  : "pirate_hide";
  const n = NODOS[nodoInicio];
  return {
    id: cid,
    typeId: `fnaf1:${cid}`,
    nodoActual: nodoInicio,
    colaNodos: [],
    camOrigen: null,
    camDestino: null,
    pos: { x: n.x, y: n.y, z: n.z },
    yaw: n.lookYaw ?? 0,
    headYaw: 0,
    headPitch: 0,
    animEstado: 0,       // 0=stage, 1=walk, 2=run, 3=cam, 4=window, 5=jumpscare, 6=golpe, 7=apagado, 8=despertar, 9=acercon, 10=entrar_puerta, 11=freddy_apagon
    oportunidadTicks: INTERVALO_OPORTUNIDAD[cid] ?? 100,
    ticksEnPuerta: 0,
    sustoVentanaDado: false,
    ultimoSustoTick: -9999,
    gemidoPuertaDado: false,
    ultimoToreadorCocinaTick: -9999,
    proximoCantoFoxyTick: 260 + Math.floor(Math.random() * 340),
    pasoTimer: 0,
    pasoDist: 0,         // bloques recorridos desde la última pisada (pisadas metálicas por distancia)
    ultimoPasoLuzTick: -9999,
    ultimoPasoLuzEncenderTick: -9999,
    // v11: encendido nocturno en el Show Stage (Freddy, Bonnie y Chica)
    despierto: false,
    despertarTicks: 0,
    destinoPendiente: null,
    // v12: entrada rápida por la puerta de la oficina (mano arriba por dentro -> agache -> correr al jugador)
    entradaFase: 0,      // 0=ninguna, 1=agarrando puerta y agachándose, 2=corriendo al jugador
    entradaTicks: 0,
    entradaLado: null,
    // Exclusivo Freddy: lock al vigilar CAM 4B (mantiene a Freddy frenado ~7s al bajar monitor, fiel a FNAF 1)
    freddyLock4BTicks: 0,
    // Exclusivo Foxy:
    foxyFase: 0,         // 0..2 en Pirate Cove, 3=cortina vacía IT'S ME (espera 20s o CAM 2A), 4=corriendo, 5=golpeando puerta, 6=regresando, 7=embestida
    foxyTimer: INTERVALO_OPORTUNIDAD.foxy,
    foxyEsperaTicks: 0,
    // v10/v11: reacción en la ventana al prender LIGHT ("acercon" estado 9 por defecto; "golpe" estado 6 disponible)
    golpeTicks: 0,       // ticks que faltan de la reacción en ventana (estado 6 o 9)
    desvanecerTicks: 0,  // si apagas LIGHT durante la reacción: sigue visible casi a oscuras y se apaga despacio
    golpeVisita: false,  // ya reaccionó en esta visita a la ventana
    golpeUltimo: -99999, // tick de la última reacción (enfriamiento de 1 minuto solo para golpe)
    golpeLado: null,
    golpeBaseX: 0,
    golpeTipo: null,     // "acercon" | "golpe"
  };
}

export function spawnearAnimatronicos(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;

  jumpscareActivo = false;
  cancelarApagonFreddy(ctx);
  repararVidrios(ctx); // v10: las grietas de la noche anterior desaparecen

  // Limpiar anteriores
  const centro = ctx.absPos(MAPA_FNAF1.spawnJugador);
  for (const cid of ANIM_IDS) {
    try {
      for (const e of dim.getEntities({ type: `fnaf1:${cid}`, location: centro, maxDistance: 75 })) {
        if (valida(e)) e.remove();
      }
    } catch {}
  }

  for (const cid of ANIM_IDS) {
    const b = crearEstadoInicial(cid);
    // De día: Show Stage actúa (0) y Foxy permanece apagado (7, Fuera de Servicio) en Pirate Cove.
    // De noche: Show Stage inicia apagado (7) hasta despertar; Foxy está listo en Pirate Cove (0).
    const apagadoInicio = cid === "foxy"
      ? ctx.estado.modoLuz === "dia"
      : ctx.estado.modoLuz !== "dia";
    b.animEstado = apagadoInicio ? 7 : 0;
    bots[cid] = b;
    const wpos = ctx.absPos(b.pos);
    try {
      const ent = dim.spawnEntity(b.typeId, wpos);
      ent.setRotation({ x: 0, y: b.yaw });
      ent.setProperty("fnaf1:estado", b.animEstado);
      ent.setProperty("fnaf1:yaw", b.yaw);
      ent.setProperty("fnaf1:head_yaw", 0);
      ent.setProperty("fnaf1:head_pitch", 0);
    } catch (e) {
      console.warn(`[FNAF 1] Error spawneando ${cid}: ${e}`);
    }
  }
}

export function reiniciarAnimatronicos(ctx, numNoche = 1, aiPersonalizada = null) {
  nocheNumero = numNoche;
  if (aiPersonalizada) {
    customAI = {
      freddy: Math.max(0, Math.min(20, aiPersonalizada.freddy ?? 20)),
      bonnie: Math.max(0, Math.min(20, aiPersonalizada.bonnie ?? 20)),
      chica:  Math.max(0, Math.min(20, aiPersonalizada.chica  ?? 20)),
      foxy:   Math.max(0, Math.min(20, aiPersonalizada.foxy   ?? 20)),
    };
  }
  freddyNoche4Base = Math.random() < 0.5 ? 1 : 2;
  freddyMirandoCamStage = false;
  foxyLockoutTicks = 0;
  foxyGolpes = 0;
  aplicarNivelHora(0);
  spawnearAnimatronicos(ctx);
  ctx.setFaseCortina(0, null, true);
}

export function forzarCorridaFoxy(ctx, jugadorAviso = null) {
  const foxy = bots.foxy;
  if (!foxy) spawnearAnimatronicos(ctx);
  const f = bots.foxy;
  if (!f) return;
  const bonnie = bots.bonnie;
  if (bonnie && bonnie.entradaFase === 0 && (bonnie.nodoActual === "west_door" || bonnie.colaNodos[bonnie.colaNodos.length - 1] === "west_door")) {
    const retiro = resolverNodoLibre("dining_w_mid", "bonnie") ?? "dining_nw";
    iniciarRuta(bonnie, retiro, ctx);
  }
  f.foxyFase = 4;
  iniciarRuta(f, "west_door", ctx);
  if (f.colaNodos.length === 0) {
    f.nodoActual = "pirate_exit";
    f.pos = { ...NODOS.pirate_exit };
    iniciarRuta(f, "west_door", ctx);
  }
  ctx.setFaseCortina(3);
  reproducirCorridaFoxy(ctx);
  if (jugadorAviso) {
    jugadorAviso.sendMessage("§c[FNAF 1] §f¡Foxy salió de Pirate Cove y viene CORRIENDO por el Pasillo Oeste (CAM 2A)! ¡Cierra la puerta IZQUIERDA!");
  }
}

function obtenerEntidad(ctx, cid) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return null;
  const b = bots[cid];
  if (!b) return null;
  const wpos = ctx.absPos(b.pos);
  try {
    const ents = dim.getEntities({ type: `fnaf1:${cid}`, location: wpos, maxDistance: 8 });
    if (ents[0] && valida(ents[0])) return ents[0];
    const all = dim.getEntities({ type: `fnaf1:${cid}`, location: ctx.absPos(MAPA_FNAF1.spawnJugador), maxDistance: 75 });
    return all[0] ?? null;
  } catch {
    return null;
  }
}

// Desplazamiento lateral seguro solo en render cuando dos animatrónicos se cruzan en marcha (jamás los mete en muros).
function posSinCruce(b) {
  if (jumpscareActivo || b.entradaFase > 0 || b.golpeTicks > 0 || (b.id === "freddy" && blackoutBossActivo)) {
    return b.pos;
  }
  let ox = 0;
  let oz = 0;
  const miIdx = ANIM_IDS.indexOf(b.id);
  for (let i = 0; i < ANIM_IDS.length; i++) {
    const cid = ANIM_IDS[i];
    if (cid === b.id) continue;
    const o = bots[cid];
    if (!o) continue;
    const dx = b.pos.x - o.pos.x;
    const dz = b.pos.z - o.pos.z;
    const dist = Math.hypot(dx, dz);
    if (dist < 1.15) {
      const empuje = (1.15 - dist) * 0.45;
      const signo = miIdx < i ? -1 : 1;
      if (b.pos.z >= 29.5 && b.pos.z <= 51.5 && (b.pos.x < 19.5 || b.pos.x > 35.5)) {
        // En pasillos oeste/este (3 bloques libres de ancho) separa ligeramente en X sin tocar paredes
        ox += signo * Math.min(0.45, empuje);
      } else if (dist > 0.01) {
        ox += (dx / dist) * empuje;
        oz += (dz / dist) * empuje;
      } else {
        ox += signo * 0.45;
      }
    }
  }
  if (ox === 0 && oz === 0) return b.pos;
  let nx = b.pos.x + ox;
  let nz = b.pos.z + oz;
  if (b.pos.z >= 29.5 && b.pos.z <= 51.5) {
    if (b.pos.x < 19.5) nx = Math.max(15.6, Math.min(18.2, nx));
    else if (b.pos.x > 35.5) nx = Math.max(36.8, Math.min(39.4, nx));
  }
  return { x: nx, y: b.pos.y, z: nz };
}

// Verifica si algún jugador dentro de la oficina tiene línea de visión real por el hueco ABIERTO de la puerta
// (JAMÁS espiando en diagonal a través del vidrio de la ventana Z=43..45, ni con la puerta blindada cerrada!).
function jugadorVePuertaOficina(ctx, lado, ax, az) {
  if (ctx.estado.puertas?.[lado]) return false;
  if (!ctx.estado.origen) return true;
  const dim = ctx.getDimOficina?.();
  const xInner = lado === "izq" ? 20.0 : 35.0;
  const xOuter = lado === "izq" ? 19.0 : 36.0;
  let hayJugadorOficina = false;
  for (const p of world.getPlayers()) {
    if (dim && p.dimension.id !== dim.id) continue;
    if (ctx.enCamaras.has(p.id)) continue;
    const rx = p.location.x - ctx.estado.origen.x;
    const rz = p.location.z - ctx.estado.origen.z;
    if (rx < 19.85 || rx > 35.15 || rz < 41.85 || rz > 51.15) continue;
    hayJugadorOficina = true;
    const dx = ax - rx;
    if (Math.abs(dx) < 0.05) {
      if (rz >= 47.3) return true;
      continue;
    }
    // Si el jugador está ya metido en el marco de la puerta, solo puede ser el hueco abierto (Z>=47.3)
    if (lado === "izq" ? rx <= xInner : rx >= xInner) {
      if (rz >= 47.3) return true;
      continue;
    }
    const tInner = (xInner - rx) / dx;
    const tOuter = (xOuter - rx) / dx;
    if (tInner < 0 || tOuter < 0 || tOuter > 1) continue;
    const zInner = rz + tInner * (az - rz);
    const zOuter = rz + tOuter * (az - rz);
    // La ventana ocupa Z=43..46; la puerta abierta ocupa Z=48..50 (con margen natural desde el botón LIGHT/silla)
    if (zInner >= 46.75 && zOuter >= 47.55) return true;
  }
  return !hayJugadorOficina;
}

function jugadoresEnPizzeriaAnim(ctx) {
  const dim = ctx.getDimOficina?.();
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

// Elige SIEMPRE al jugador más cercano a `relPos` (prioriza jugadores dentro de la oficina si la noche está activa).
function jugadorMasCercano(ctx, relPos) {
  const dim = ctx.getDimOficina?.();
  if (!dim || !ctx.estado.origen) return world.getPlayers().find((p) => valida(p)) ?? null;
  const rx0 = relPos?.x ?? MAPA_FNAF1.spawnJugador.x;
  const rz0 = relPos?.z ?? MAPA_FNAF1.spawnJugador.z;
  let mejorOficina = null;
  let distOficina = Infinity;
  let mejorGeneral = null;
  let distGeneral = Infinity;

  for (const p of world.getPlayers()) {
    if (!valida(p) || p.dimension.id !== dim.id) continue;
    if (ctx.estaEnCuartoCustom?.(p.id)) continue;
    const rx = p.location.x - ctx.estado.origen.x;
    const ry = p.location.y - ctx.estado.origen.y;
    const rz = p.location.z - ctx.estado.origen.z;
    if (ry < -1.0 || ry > 6.5) continue;
    const d2 = (rx - rx0) * (rx - rx0) + (rz - rz0) * (rz - rz0);
    if (d2 < distGeneral) {
      distGeneral = d2;
      mejorGeneral = p;
    }
    if (rx >= 19.2 && rx <= 35.8 && rz >= 41.5 && rz <= 51.5 && d2 < distOficina) {
      distOficina = d2;
      mejorOficina = p;
    }
  }
  return mejorOficina ?? mejorGeneral ?? world.getPlayers().find((p) => valida(p)) ?? null;
}

// Vidrio de la ventana de la oficina (plano v5): pared en X 19..20 (izq) y 35..36 (der), vidrio en Z 43..46; la puerta
// está en la misma pared en Z 48..50. Desde la esquinita norte de la oficina se alcanza a ver en diagonal, por la orilla
// del vidrio, el lugar de la puerta (west_door / east_door): es la ÚNICA vista en la que el animatrónico ya plantado en
// la puerta se vuelve invisible. Desde la puerta, las cámaras o cualquier otro lado se ve normal.
const VIDRIO_VENTANA = {
  izq: { xIn: 20, xOut: 19, z0: 43, z1: 46 },
  der: { xIn: 35, xOut: 36, z0: 43, z1: 46 },
};
// Rejilla de 3x3 sobre el cuerpo (x ±0.7, z ±0.9): los v10 son corpulentos y a la puerta se inclinan, así que por la
// orilla del vidrio se alcanza a ver su lado de atrás (desde la repisa y desde la esquina norte del piso).
const MUESTRAS_CUERPO = [];
for (const mx of [-0.7, 0, 0.7]) for (const mz of [-0.9, 0, 0.9]) MUESTRAS_CUERPO.push([mx, mz]);

function loVenPorElVidrio(ctx, b, lado) {
  const v = VIDRIO_VENTANA[lado];
  const o = ctx.estado.origen;
  if (!v || !o) return false;
  const cuerpo = posSinCruce(b);
  const dimOf = ctx.getDimOficina?.();
  for (const p of world.getPlayers()) {
    if (!valida(p) || (dimOf && p.dimension.id !== dimOf.id)) continue;
    if (ctx.enCamaras.has(p.id) || ctx.estaEnCuartoCustom?.(p.id)) continue;
    let ojo = p.location;
    try { ojo = p.getHeadLocation(); } catch {}
    const ex = ojo.x - o.x;
    const ey = ojo.y - o.y;
    const ez = ojo.z - o.z;
    if (ey < 1.0 || ey > 5.0) continue;
    if (ex < 19.85 || ex > 35.15 || ez < 41.85 || ez > 51.15) continue; // solo desde adentro de la oficina
    for (const [mx, mz] of MUESTRAS_CUERPO) {
      const tx = cuerpo.x + mx;
      const tz = cuerpo.z + mz;
      const dx = tx - ex;
      if (Math.abs(dx) < 1e-3) continue;
      const zIn = ez + (tz - ez) * ((v.xIn - ex) / dx);
      const zOut = ez + (tz - ez) * ((v.xOut - ex) / dx);
      if (zIn >= v.z0 && zIn < v.z1 && zOut >= v.z0 && zOut < v.z1) return true;
    }
  }
  return false;
}

function estadoJugadoresPresencia(ctx) {
  let enOficina = false;
  let afuera = false;
  if (!ctx.estado.origen) return { enOficina, afuera };
  const dimOf = ctx.getDimOficina?.();
  for (const p of world.getPlayers()) {
    if (!valida(p) || (dimOf && p.dimension.id !== dimOf.id)) continue;
    if (ctx.enCamaras.has(p.id) || ctx.estaEnCuartoCustom?.(p.id)) continue;
    const rx = p.location.x - ctx.estado.origen.x;
    const ry = p.location.y - ctx.estado.origen.y;
    const rz = p.location.z - ctx.estado.origen.z;
    if (ry < -0.5 || ry > 4.5) continue;
    if (rx < -2 || rx > 57 || rz < -2 || rz > 56) continue;
    if (rx < 19.85 || rx > 35.15 || rz < 41.85 || rz > 51.15) afuera = true;
    else enOficina = true;
  }
  return { enOficina, afuera };
}

function syncEntidad(ctx, b, ent) {
  if (!ent || !valida(ent)) return;
  const wpos = ctx.absPos(posSinCruce(b));
  // Oscuridad REAL afuera de puertas y ventanas:
  // • Sin LIGHT: ocultos en los puntos ciegos exteriores.
  // • Con puerta CERRADA: los enemigos en la puerta/esquina (Z>=46.75) quedan ocultos si alguien los espiaría por el vidrio.
  // • En ventana de oficina (west_window / east_window): punto ciego de CÁMARAS (jamás visible al mirar cámaras;
  //   solo visible fuera de cámaras al alumbrar la ventana desde la oficina o caminando por el pasillo).
  // • Fondo del pasillo (CAM 2A/4A, Z<41.5): oculto desde la oficina y desde CAM 2B/4B.
  // • En multiplayer: si un jugador mira CAM 1A/1C/5 mientras otro vigila la oficina, los pasillos siguen a oscuras!
  const enPasilloIzq = b.pos.x < 19.6 && b.pos.z >= 29.0 && b.pos.z <= 52.0;
  const enPasilloDer = b.pos.x > 35.4 && b.pos.z >= 29.0 && b.pos.z <= 52.0;
  const ladoPasillo = enPasilloIzq ? "izq" : (enPasilloDer ? "der" : null);
  const esFoxyAtacando = b.id === "foxy" && (b.foxyFase === 4 || b.foxyFase === 7);
  const esFreddyApagon = b.id === "freddy" && blackoutBossActivo;
  const esEntrandoPuerta = b.entradaFase > 0;
  const detenido = b.colaNodos.length === 0;
  const enVentanaOficina = Boolean(
    ladoPasillo &&
    ((detenido && (b.nodoActual === "west_window" || b.nodoActual === "east_window")) ||
      (b.pos.z > 42.2 && b.pos.z < 46.75))
  );
  let enSombra = false;
  let ocultoPorCamara = false;
  let ladoAlumbrado = null;

  if (!jumpscareActivo && !esFreddyApagon && !esEntrandoPuerta) {
    const ve2A = camaraSiendoVista(ctx, 3);
    const ve2B = camaraSiendoVista(ctx, 4);
    const ve4A = camaraSiendoVista(ctx, 6);
    const ve4B = camaraSiendoVista(ctx, 7);
    const alguienEnCamIzq = ve2A || ve2B;
    const alguienEnCamDer = ve4A || ve4B;
    const camObservaEsteLado = (enPasilloIzq && alguienEnCamIzq) || (enPasilloDer && alguienEnCamDer);
    const presencia = (enPasilloIzq || enPasilloDer) ? estadoJugadoresPresencia(ctx) : { enOficina: false, afuera: false };
    const alguienViendoVentanaOficina = Boolean(
      ladoPasillo &&
      presencia.enOficina &&
      (ctx.estado.modoLuz === "dia" || ctx.estado.luces[ladoPasillo])
    );

    if (enVentanaOficina && (camObservaEsteLado || ctx.enCamaras.size > 0) && !presencia.afuera && !alguienViendoVentanaOficina) {
      // Punto ciego de la ventana de oficina: nunca visible por cámaras (ni siquiera en CAM 2B/4B o con LIGHT dejado prendido),
      // pero sí visible en cuanto sales de cámaras!
      enSombra = true;
      ocultoPorCamara = true;
    } else if (ctx.estado.modoLuz === "noche") {
      if (!camObservaEsteLado && !esFoxyAtacando) {
        if (!presencia.afuera && ladoPasillo) {
          const lado = ladoPasillo;
          if (b.pos.z < 41.5) {
            // Fondo del pasillo (CAM 2A/4A): desde la oficina no se alcanza a ver; territorio de cámaras.
            enSombra = true;
          } else if (b.pos.z < 46.75) {
            // Zona de ventana (west_window / east_window)
            if (!ctx.estado.luces[lado]) enSombra = true;
            else ladoAlumbrado = lado;
          } else {
            // Puerta y su esquina (west_door/west_2b, east_door/east_4b; Z >= 46.75):
            // • LIGHT apagado: a oscuras, no se ve (igual que en la ventana).
            // • LIGHT prendido: se ve desde donde se alcance a ver (la puerta abierta), también en la esquina de CAM 2B/4B,
            //   que está pegada a la puerta (antes la esquina se ocultaba siempre: "desaparecía al ir a la puerta").
            // • ÚNICA invisibilidad con luz: ya plantado en la puerta o la esquina y alguien de la oficina lo vería en
            //   diagonal por el vidrio de la ventana (el truco para espiar la puerta).
            const nodoPuerta = lado === "izq" ? "west_door" : "east_door";
            const nodoEsquina = lado === "izq" ? "west_2b" : "east_4b";
            const plantado = detenido && (b.nodoActual === nodoPuerta || b.nodoActual === nodoEsquina);
            if (!ctx.estado.luces[lado]) {
              enSombra = true;
            } else if (plantado && loVenPorElVidrio(ctx, b, lado)) {
              enSombra = true;
            } else {
              ladoAlumbrado = lado;
              // Si el jugador tenía LIGHT prendido y el animatrónico aparece en la puerta abierta, dispara el susto!
              if (!ctx.estado.puertas[lado] && !b.sustoVentanaDado && tickBot - (b.ultimoSustoTick ?? -9999) >= 40) {
                verificarSustoVentana(ctx, lado);
              }
            }
          }
        }
      } else if (camObservaEsteLado) {
        // Fiel al FNAF 1 real: en cámaras de pasillo (2A/2B y 4A/4B), cada cámara solo muestra su propio tramo!
        // • CAM 2B/4B solo muestran la esquina y puerta (Z >= 46.75), jamás la ventana ni el fondo 2A/4A.
        // • CAM 2A/4A solo muestran el fondo del pasillo (Z <= 42.8), jamás la ventana/puerta/esquina.
        const luzActivaOficinaIzq = presencia.enOficina && ctx.estado.luces.izq;
        const luzActivaOficinaDer = presencia.enOficina && ctx.estado.luces.der;
        if (enPasilloIzq) {
          if (ve2B && !ve2A && b.pos.z < 46.75) { enSombra = true; ocultoPorCamara = true; }
          else if (ve2A && !ve2B && b.pos.z > 42.8 && !luzActivaOficinaIzq) { enSombra = true; ocultoPorCamara = true; }
          if (!enSombra && ctx.estado.luces.izq && b.pos.z >= 41.5 && b.pos.z <= 50.25) ladoAlumbrado = "izq";
        } else if (enPasilloDer) {
          if (ve4B && !ve4A && b.pos.z < 46.75) { enSombra = true; ocultoPorCamara = true; }
          else if (ve4A && !ve4B && b.pos.z > 42.8 && !luzActivaOficinaDer) { enSombra = true; ocultoPorCamara = true; }
          if (!enSombra && ctx.estado.luces.der && b.pos.z >= 41.5 && b.pos.z <= 50.25) ladoAlumbrado = "der";
        }
      }
    }
  }
  const luzPasilloProp = (!enSombra && ladoAlumbrado)
    ? Math.max(1, Math.min(16, (ctx.getNivelLuzPasillo?.(ladoAlumbrado) ?? 14) + 1))
    : 0;
  // Si está oculto específicamente por punto ciego de cámara, evitar el desvanecimiento lento de golpe/acercón (estados 6/9).
  const estadoRender = (enSombra && ocultoPorCamara && (b.animEstado === 6 || b.animEstado === 9)) ? 4 : b.animEstado;
  try {
    ent.teleport(wpos, { rotation: { x: 0, y: b.yaw } });
    ent.setProperty("fnaf1:estado", estadoRender);
    ent.setProperty("fnaf1:yaw", Math.max(-180, Math.min(180, b.yaw)));
    ent.setProperty("fnaf1:head_yaw", Math.max(-75, Math.min(75, b.headYaw)));
    ent.setProperty("fnaf1:head_pitch", Math.max(-45, Math.min(45, b.headPitch)));
    ent.setProperty("fnaf1:en_sombra", enSombra);
    ent.setProperty("fnaf1:luz_pasillo", luzPasilloProp);
    if (b.id === "freddy") ent.setProperty("fnaf1:fase_apagon", esFreddyApagon ? freddyApagonFase : 0);
  } catch {}
}

// Revisa si algún jugador está viendo exactamente esta cámara (`camIdx`)
function camaraSiendoVista(ctx, camIdx) {
  if (camIdx === undefined || camIdx === null) return false;
  for (const ses of ctx.enCamaras.values()) {
    if (ses.camIdx === camIdx) return true;
  }
  return false;
}

// Calcula mirada de cuerpo + cabeza directamente hacia la cámara de la habitación!
function apuntarACamara(b, nodo) {
  if (nodo.windowSide || nodo.doorSide) {
    // En ventana/puerta mira fijamente hacia el interior de la oficina!
    const targetYaw = nodo.lookYaw ?? 0;
    b.yaw = lerpAngle(b.yaw, targetYaw, 6);
    b.headYaw = 0;
    // v10: con 3.3 bloques sus ojos quedan ~1 bloque por encima de los del guardia: miran hacia abajo
    // (pitch positivo = abajo, negativo = arriba).
    b.headPitch = 6;
    return;
  }
  if (nodo.camIdx !== undefined && MAPA_FNAF1.camaras[nodo.camIdx] && !MAPA_FNAF1.camaras[nodo.camIdx].audioOnly) {
    const camPos = MAPA_FNAF1.camaras[nodo.camIdx].pos;
    const targetYaw = yawHacia(b.pos, camPos);
    b.yaw = lerpAngle(b.yaw, targetYaw, 5);
    const dx = camPos.x - b.pos.x;
    const dy = camPos.y - (b.pos.y + 2.7); // altura de los ojos (v10: ~2.7 bloques)
    const dz = camPos.z - b.pos.z;
    const distH = Math.max(0.5, Math.hypot(dx, dz));
    const pitch = -(Math.atan2(dy, distH) * 180) / Math.PI;
    b.headYaw = normAngle(targetYaw - b.yaw);
    b.headPitch = Math.max(-35, Math.min(25, pitch));
  } else {
    b.headYaw = 0;
    b.headPitch = 0;
  }
}

// ── SUSTO DE VENTANA / PUERTA AL PRENDER LIGHT ───────────────
// v11/v12: al alumbrar un animatrónico en la ventana usa "acercon" (estado 9) por predeterminado (95%)
// y alterna con un 5% de probabilidad hacia "golpe" (estado 6, golpear el vidrio).
const ANIM_VENTANA_PREDETERMINADA = "acercon";
const PROB_GOLPE_VENTANA = 0.05;

export function verificarSustoVentana(ctx, lado) {
  if (jumpscareActivo) return;
  const dim = ctx.getDimOficina();
  if (!dim) return;
  const nodoWin = lado === "izq" ? "west_window" : "east_window";
  const nodoDor = lado === "izq" ? "west_door" : "east_door";
  let sonidoRevelado = false;

  for (const cid of ANIM_IDS) {
    const b = bots[cid];
    if (!b) continue;
    const detenido = b.colaNodos.length === 0;
    let ventana = false;
    let puerta = false;
    if (detenido) {
      ventana = b.nodoActual === nodoWin;
      puerta = b.nodoActual === nodoDor;
    } else {
      // Si ya entró al punto ciego del lado iluminado y va hacia la ventana o la puerta
      const destFinal = b.colaNodos[b.colaNodos.length - 1];
      const haciaOficina = destFinal === nodoWin || destFinal === nodoDor;
      const enLado = lado === "izq" ? b.pos.x < 19.6 : b.pos.x > 35.4;
      if (haciaOficina && enLado) {
        if (b.pos.z >= 42.2 && b.pos.z <= 46.75) ventana = true;
        else if (b.pos.z > 46.75 && b.pos.z <= 51.0) puerta = true;
      }
    }
    if (!ventana && !puerta) continue;
    if (detenido && ventana) intentarReaccionVentana(ctx, b, lado);
    // Si ya fue alumbrado en esta visita (ventana o puerta) o está detrás de la puerta cerrada, no dispara stinger.
    if (b.sustoVentanaDado) continue;
    if (!ventana && ctx.estado.puertas[lado]) continue;
    if (tickBot - (b.ultimoSustoTick ?? -9999) < 40) continue;
    b.sustoVentanaDado = true;
    b.ultimoSustoTick = tickBot;
    const centroOf = ctx.estado.origen ? ctx.absPos(MAPA_FNAF1.spawnJugador) : null;
    for (const p of world.getPlayers()) {
      if (!valida(p) || p.dimension.id !== dim.id || ctx.enCamaras.has(p.id) || ctx.estaEnCuartoCustom?.(p.id)) continue;
      if (centroOf) {
        const dx = p.location.x - centroOf.x;
        const dz = p.location.z - centroOf.z;
        const ry = p.location.y - ctx.estado.origen.y;
        if (dx * dx + dz * dz > 256 || ry < -0.5 || ry > 4.5) continue;
      }
      if (!sonidoRevelado && ctx.estado.modoLuz !== "dia") {
        ctx.sonidoJugador(p, "fnaf1.revelar_puerta", { volume: 1.0 });
      }
      p.onScreenDisplay.setActionBar(`§4§l¡${cid.toUpperCase()} ESTÁ EN LA ${ventana ? "VENTANA" : "PUERTA"} ${lado === "izq" ? "IZQUIERDA" : "DERECHA"}!`);
    }
    sonidoRevelado = true;
  }
}

// ── REACCIÓN EN VENTANA AL PRENDER LIGHT (v10 golpe / v11 acercón) ──
// Por defecto ejecuta "acercon" (estado 9): acercón rápido hacia el vidrio sin sonido ni grietas.
// Si se selecciona "golpe" (estado 6): se estrella dos veces contra el vidrio con impactos y grietas.
const VENTANA_LADO = { west_window: "izq", east_window: "der" };
const GOLPE_PASO = 0.2;           // bloques que se acerca al vidrio en "golpe" (los pies quedan bajo el marco)
const GOLPE_RETIRADA = 22;        // tick del clip desde el que vuelve a su lugar en "golpe"
const GOLPE_ENFRIAMIENTO = 1200;  // 1 minuto entre golpes del mismo animatrónico (solo para "golpe")
const GOLPE_DESVANECER = 70;      // ticks que sigue a la vista casi a oscuras si apagas LIGHT
const VIDRIO = {
  izq: { x: 19, frente: 20.08, dir: 1 },   // vidrio en X=19; la oficina está del lado X>20
  der: { x: 35, frente: 34.92, dir: -1 },  // vidrio en X=35; la oficina está del lado X<35
};
// Orden en que se rajan los paneles de cada ventana: primero la fila de arriba (donde pega la cara)
const ORDEN_GRIETAS = [[3, 44], [3, 43], [3, 45], [2, 44], [2, 43], [2, 45]];
const TONO_GOLPE = { freddy: 0.86, bonnie: 1.0, chica: 0.94, foxy: 1.05 };

function intentarReaccionVentana(ctx, b, lado, tipo = null) {
  if (b.id === "foxy" || jumpscareActivo) return false;
  if (b.id === "freddy" && blackoutBossActivo) return false;
  if (VENTANA_LADO[b.nodoActual] !== lado || b.colaNodos.length > 0) return false;
  if (!ctx.estado.luces?.[lado]) return false;
  if (b.golpeTicks > 0 || b.desvanecerTicks > 0 || b.golpeVisita) return false;
  const golpeListo = tickBot - (b.golpeUltimo ?? -99999) >= GOLPE_ENFRIAMIENTO;
  if (!tipo) {
    tipo = (golpeListo && Math.random() < PROB_GOLPE_VENTANA) ? "golpe" : ANIM_VENTANA_PREDETERMINADA;
  } else if (tipo === "golpe" && !golpeListo) {
    return false;
  }
  const nodo = NODOS[b.nodoActual];
  b.golpeVisita = true;
  if (tipo === "golpe") b.golpeUltimo = tickBot;
  b.golpeTipo = tipo;
  b.golpeTicks = tipo === "golpe" ? GOLPE.largoTicks : ACERCON.largoTicks;
  b.golpeLado = lado;
  b.golpeBaseX = nodo.x;
  b.animEstado = tipo === "golpe" ? 6 : 9;
  b.yaw = nodo.lookYaw ?? b.yaw;
  b.headYaw = 0;
  b.headPitch = 0;
  return true;
}

function avanzarGolpe(ctx, b, ent) {
  const v = VIDRIO[b.golpeLado];
  const esGolpe = b.golpeTipo === "golpe";
  const estadoAnim = esGolpe ? 6 : 9;
  if (b.golpeTicks > 0) {
    if (esGolpe) {
      const t = GOLPE.largoTicks - b.golpeTicks;
      const k = t < GOLPE_RETIRADA
        ? Math.min(1, t / 3)
        : Math.max(0, (GOLPE.largoTicks - t) / (GOLPE.largoTicks - GOLPE_RETIRADA));
      b.pos.x = b.golpeBaseX + v.dir * GOLPE_PASO * k;
      const n = GOLPE.impactosTicks.indexOf(t);
      if (n >= 0) efectosGolpe(ctx, b, n === 0);
    } else {
      const t = ACERCON.largoTicks - b.golpeTicks;
      let k;
      if (t <= ACERCON.inicioTicks) {
        k = 0;
      } else if (t < ACERCON.cimaTicks) {
        const u = (t - ACERCON.inicioTicks) / Math.max(1, ACERCON.cimaTicks - ACERCON.inicioTicks);
        k = u * u * (3 - 2 * u);
      } else if (t < ACERCON.retiradaTicks) {
        k = 1;
      } else {
        k = Math.max(0, (ACERCON.largoTicks - t) / Math.max(1, ACERCON.largoTicks - ACERCON.retiradaTicks));
      }
      b.pos.x = b.golpeBaseX + v.dir * ACERCON.paso * k;
    }
    b.golpeTicks--;
    b.animEstado = estadoAnim;
    if (b.golpeTicks === 0) {
      b.pos.x = b.golpeBaseX;
      if (ctx.estado.luces?.[b.golpeLado]) {
        b.animEstado = 4;
        b.golpeTipo = null;
      } else {
        b.desvanecerTicks = GOLPE_DESVANECER;
      }
    }
  } else if (b.desvanecerTicks > 0) {
    b.desvanecerTicks--;
    // Si vuelves a prender LIGHT, vuelve a la pose normal de la ventana
    if (b.desvanecerTicks === 0 || ctx.estado.luces?.[b.golpeLado]) {
      b.desvanecerTicks = 0;
      b.animEstado = 4;
      b.golpeTipo = null;
    } else {
      b.animEstado = estadoAnim;
    }
  }
  syncEntidad(ctx, b, ent);
}

function efectosGolpe(ctx, b, fuerte) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  const lado = b.golpeLado;
  const v = VIDRIO[lado];
  const id = fuerte ? "fnaf1.golpe_vidrio" : "fnaf1.golpe_vidrio_suave";
  const tono = (TONO_GOLPE[b.id] ?? 1) * (0.97 + Math.random() * 0.06);
  const golpe = ctx.absPos({ x: v.x + 0.5, y: 3.0, z: b.pos.z });
  const camVentana = NODOS[b.nodoActual]?.camIdx;
  for (const p of world.getPlayers()) {
    try {
      if (p.dimension.id !== dim.id) continue;
      const ses = ctx.enCamaras.get(p.id);
      if (!ses) {
        if (ctx.estaEnCuartoCustom?.(p.id)) continue;
        const dxG = p.location.x - golpe.x;
        const dzG = p.location.z - golpe.z;
        const ryG = p.location.y - ctx.estado.origen.y;
        if (dxG * dxG + dzG * dzG > 324 || ryG < -0.5 || ryG > 4.5) continue;
        p.playSound(id, { location: golpe, volume: fuerte ? 1.0 : 0.85, pitch: tono });
        p.runCommand(`camerashake add @s ${fuerte ? 0.45 : 0.3} ${fuerte ? 0.35 : 0.25} positional`);
        continue;
      }
      if (ses.camIdx !== camVentana) continue;
      // Desde la cámara de ese pasillo también se oye, como si viniera del vidrio hacia el lente
      const cam = MAPA_FNAF1.camaras[ses.camIdx];
      if (!cam) continue;
      const lente = ctx.absPos(cam.pos);
      const dx = golpe.x - lente.x;
      const dy = golpe.y - lente.y;
      const dz = golpe.z - lente.z;
      const d = Math.max(0.01, Math.hypot(dx, dy, dz));
      const k = Math.min(1, 1.5 / d);
      p.playSound(id, {
        location: { x: lente.x + dx * k, y: lente.y + dy * k, z: lente.z + dz * k },
        volume: fuerte ? 0.9 : 0.75,
        pitch: tono,
      });
    } catch {}
  }
  // Chispas del impacto del lado de la oficina (solo si se ve: con LIGHT prendido)
  if (ctx.estado.luces?.[lado]) {
    for (const dz of [-0.65, 0, 0.65]) {
      try {
        dim.spawnParticle("minecraft:critical_hit_emitter",
          ctx.absPos({ x: v.frente, y: 3.25 + Math.random() * 0.4, z: b.pos.z + dz }));
      } catch {}
    }
  }
  rajarVidrio(ctx, lado);
}

function rajarVidrio(ctx, lado) {
  const dim = ctx.getDimOficina();
  if (!dim) return;
  const v = VIDRIO[lado];
  for (const [y, z] of ORDEN_GRIETAS) {
    try {
      const blk = dim.getBlock(ctx.absPos({ x: v.x, y, z }));
      if (blk?.typeId === "fnaf1:vidrio_oficina") {
        blk.setType("fnaf1:vidrio_oficina_roto");
        return;
      }
    } catch {}
  }
}

// Las grietas duran toda la noche; al empezar la siguiente, los vidrios vuelven a estar sanos.
export function repararVidrios(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return false;
  let completo = true;
  for (const v of Object.values(VIDRIO)) {
    for (const [y, z] of ORDEN_GRIETAS) {
      try {
        const blk = dim.getBlock(ctx.absPos({ x: v.x, y, z }));
        if (!blk) { completo = false; continue; }
        if (blk.typeId === "fnaf1:vidrio_oficina_roto") blk.setType("fnaf1:vidrio_oficina");
      } catch { completo = false; }
    }
  }
  return completo;
}

// Mientras dura un golpe/acercón en ese lado (o el apagón de Freddy en el lado izquierdo), el velo oscuro
// del pasillo no se pone: en el apagón Freddy emerge de forma natural desde el fondo oscuro real sin aparecer de golpe.
export function golpeVisibleEnLado(lado) {
  if (lado === "izq" && blackoutBossActivo) return true;
  for (const cid of ANIM_IDS) {
    const b = bots[cid];
    if (b && b.golpeLado === lado && (b.golpeTicks > 0 || b.desvanecerTicks > 0)) return true;
  }
  return false;
}

let jumpscareGen = 0;
let apagonGen = 0;

// Cancela limpiamente cualquier secuencia de jumpscare o apagón en curso (p. ej. al abandonar la partida).
export function cancelarEventosAnimatronicos(ctx) {
  jumpscareGen++;
  jumpscareActivo = false;
  cancelarApagonFreddy(ctx);
}

// ── JUMPSCARE 3D ANIMADO + GAME OVER (MULTIPLAYER: ATACA AL MÁS CERCANO Y ASUSTA A TODOS) ─
export function activarJumpscare(ctx, cid, victimaPreferida = null) {
  if (jumpscareActivo) return;
  jumpscareActivo = true;
  const jsGen = ++jumpscareGen;
  const sustoApagon = cid === "freddy" && freddyApagonFase === 4;
  cancelarApagonFreddy(ctx);
  ctx.estado.nocheActiva = false;

  const dim = ctx.getDimOficina();
  if (!dim) { jumpscareActivo = false; return; }
  const b = bots[cid];
  const ent = obtenerEntidad(ctx, cid);

  ctx.desmontarDeAsientos?.();
  ctx.sacarTodosDeCuartoCustom?.();
  ctx.detenerLlamadaTelefono?.(true);

  const jugadores = jugadoresEnPizzeriaAnim(ctx);
  const victima =
    (victimaPreferida && valida(victimaPreferida) && victimaPreferida.dimension.id === dim.id)
      ? victimaPreferida
      : jugadorMasCercano(ctx, b?.pos ?? MAPA_FNAF1.spawnJugador);
  if (!victima) { jumpscareActivo = false; return; }
  if (!jugadores.some((p) => p.id === victima.id)) jugadores.push(victima);

  for (const p of jugadores) {
    if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
    else ctx.limpiarAnimMonitor?.(p, false);
  }

  // Dirección limpia hacia el animatrónico atacante (evita clipear muros y bloqueos en multiplayer!)
  const vLoc = victima.location;
  const rot = victima.getRotation();
  let fwdX = -Math.sin((rot.y * Math.PI) / 180);
  let fwdZ =  Math.cos((rot.y * Math.PI) / 180);
  if (b && ctx.estado.origen) {
    const bw = ctx.absPos(b.pos);
    const dxB = bw.x - vLoc.x;
    const dzB = bw.z - vLoc.z;
    const dB = Math.hypot(dxB, dzB);
    if (dB >= 0.25 && dB <= 5.5) {
      fwdX = dxB / dB;
      fwdZ = dzB / dB;
    } else {
      const testRx = vLoc.x + fwdX * 1.45 - ctx.estado.origen.x;
      const testRz = vLoc.z + fwdZ * 1.45 - ctx.estado.origen.z;
      if (testRx < 20.3 || testRx > 34.7 || testRz < 42.3 || testRz > 50.7) {
        const cOf = ctx.absPos({ x: 27.5, y: 1.0, z: 46.5 });
        const dxC = cOf.x - vLoc.x;
        const dzC = cOf.z - vLoc.z;
        const dC = Math.hypot(dxC, dzC);
        if (dC > 0.2) {
          fwdX = dxC / dC;
          fwdZ = dzC / dC;
        }
      }
    }
  }

  const ax = vLoc.x + fwdX * 1.42;
  const ay = vLoc.y - 0.35;
  const az = vLoc.z + fwdZ * 1.42;
  const camX = vLoc.x + fwdX * 0.25;
  const camY = vLoc.y + 1.55;
  const camZ = vLoc.z + fwdZ * 0.25;
  const faceYaw = normAngle((Math.atan2(fwdX, -fwdZ) * 180) / Math.PI);

  if (b && ent && valida(ent)) {
    b.despertarTicks = 0;
    b.destinoPendiente = null;
    b.despierto = true;
    b.entradaFase = 0;
    b.entradaTicks = 0;
    b.animEstado = 5;
    b.yaw = faceYaw;
    b.headYaw = 0;
    b.headPitch = -5;
    try {
      ent.teleport({ x: ax, y: ay, z: az }, { rotation: { x: 0, y: faceYaw } });
      ent.setProperty("fnaf1:estado", 5);
      ent.setProperty("fnaf1:yaw", faceYaw);
      ent.setProperty("fnaf1:head_yaw", 0);
      ent.setProperty("fnaf1:head_pitch", -5);
      ent.setProperty("fnaf1:en_sombra", false);
      if (sustoApagon) {
        ent.setProperty("fnaf1:fase_apagon", 4);
        freddyApagonFase = 4;
      }
    } catch {}
  }

  // Bloquear cámara y movimiento para TODOS los jugadores + invisibilidad breve para que ningún cuerpo tape al otro jugador!
  for (const p of jugadores) {
    for (const stp of [
      "fnaf1.toreador_musicbox",
      "fnaf1.ambience_office", "fnaf1.oficina_zumbido", "fnaf1.ventilacion_aire",
      "fnaf1.ambience_office_cam", "fnaf1.oficina_zumbido_cam", "fnaf1.ventilacion_aire_cam",
      "fnaf1.night_eerie", "fnaf1.night_eerie_cam", "fnaf1.circo_lejano", "fnaf1.circo_lejano_cam",
      "fnaf1.luz_zumbido", "fnaf1.luz_zumbido_cam",
      "fnaf1.paso_luz", "fnaf1.paso_luz_rapido",
      "fnaf1.foxy_canto", "fnaf1.foxy_corrida",
    ]) {
      try { p.runCommand(`stopsound @s ${stp}`); } catch {}
    }
    try { p.addEffect("invisibility", 32, { amplifier: 0, showParticles: false }); } catch {}
    try { p.runCommand("inputpermission set @s movement disabled"); } catch {}
    try {
      p.runCommand(`camera @s set minecraft:free pos ${camX.toFixed(2)} ${camY.toFixed(2)} ${camZ.toFixed(2)} facing ${ax.toFixed(2)} ${(ay + 1.95).toFixed(2)} ${az.toFixed(2)}`);
    } catch {}
    ctx.sonidoJugador(p, "mob.enderdragon.growl", { volume: 1.0, pitch: 1.55 });
    ctx.sonidoJugador(p, "mob.ghast.scream",      { volume: 1.0, pitch: 0.72 });
    ctx.sonidoJugador(p, "mob.ravager.roar",      { volume: 1.0, pitch: 1.35 });
    ctx.sonidoJugador(p, "random.explode",        { volume: 0.65, pitch: 0.45 });
  }

  // Sacudida de cámara sincronizada para todos los jugadores durante el jumpscare (1.2 segundos)
  for (let i = 1; i <= 10; i++) {
    system.runTimeout(() => {
      if (jsGen !== jumpscareGen) return;
      const jx = (Math.random() - 0.5) * 0.22;
      const jy = (Math.random() - 0.5) * 0.18;
      for (const p of jugadores) {
        if (!valida(p)) continue;
        try {
          p.runCommand(`camera @s set minecraft:free pos ${(camX + jx).toFixed(2)} ${(camY + jy).toFixed(2)} ${camZ.toFixed(2)} facing ${ax.toFixed(2)} ${(ay + 1.95).toFixed(2)} ${az.toFixed(2)}`);
        } catch {}
      }
    }, i * 2);
  }

  // Estática TV (`Died`) + Cinemática 3D en Backstage metido en el traje de Freddy (`Game Over`) + reinicio limpio!
  system.runTimeout(() => {
    if (jsGen !== jumpscareGen) return;
    for (const p of jugadores) {
      if (!valida(p)) continue;
      try { p.removeEffect("invisibility"); } catch {}
    }
    const finalizarMuerte = () => {
      if (jsGen !== jumpscareGen) return;
      for (const p of world.getPlayers()) {
        if (!valida(p)) continue;
        try { p.removeEffect("invisibility"); } catch {}
        try { p.runCommand("inputpermission set @s movement enabled"); } catch {}
        try { p.runCommand("camera @s clear"); } catch {}
      }
      ctx.estado.apagon = false;
      if (ctx.onFinMuerteADia) {
        ctx.onFinMuerteADia(nocheNumero);
      } else {
        ctx.aplicarModoLuz("dia");
        ctx.actualizarTopesPuertas?.();
        ctx.setVentilador(true);
        reiniciarAnimatronicos(ctx, nocheNumero);
      }
      jumpscareActivo = false;
    };

    if (ctx.iniciarCinematicaGameOver) {
      ctx.iniciarCinematicaGameOver(cid, finalizarMuerte);
    } else {
      const nombres = { freddy: "FREDDY FAZBEAR", bonnie: "BONNIE", chica: "CHICA", foxy: "FOXY EL PIRATA" };
      for (const p of jugadores) {
        if (!valida(p)) continue;
        try { p.runCommand("camera @s fade time 0.1 1.6 0.6 color 18 4 6"); } catch {}
        p.onScreenDisplay.setTitle("§4§lGAME OVER", {
          subtitle: `§7Te atrapó §c${nombres[cid] ?? cid}  §8—  §7Usa el Teléfono o §f/scriptevent fnaf1:noche`,
          fadeInDuration: 4,
          stayDuration: 60,
          fadeOutDuration: 15,
        });
      }
      system.runTimeout(finalizarMuerte, 42);
    }
  }, 24);
}

// ── SECUENCIA DE APAGÓN DE FREDDY (0% ENERGÍA) ───────────────
// Fases: 0=inactivo, 1=acercamiento, 2=cabeza iluminada con música, 3=oscuridad, 4=entrada y embestida.
let freddyApagonFase = 0;
const APAGON_SILENCIO_TICKS = 30;
const FREDDY_MARCO_X = 18.55;
const SONIDO_MUSICA_APAGON = "fnaf1.toreador_musicbox";

function detenerMusicaApagonFreddy() {
  for (const p of world.getPlayers()) {
    try { p.runCommand(`stopsound @s ${SONIDO_MUSICA_APAGON}`); } catch {}
  }
}

function cancelarApagonFreddy(ctx) {
  apagonGen++;
  const faseAnterior = freddyApagonFase;
  blackoutBossActivo = false;
  freddyApagonFase = 0;
  if (faseAnterior === 4 && bots.freddy) {
    bots.freddy.entradaFase = 0;
    bots.freddy.entradaTicks = 0;
  }
  if (faseAnterior === 2) detenerMusicaApagonFreddy();
  if (!ctx || !faseAnterior) return;
  try { obtenerEntidad(ctx, "freddy")?.setProperty("fnaf1:fase_apagon", 0); } catch {}
}

// Pisadas metálicas fuertes y pesadas EXCLUSIVAS cuando el animatrónico entra o embiste hacia la oficina.
// Jamás suenan por rondar pasillos sin ver cámaras: solo en la irrupción/entrada real a la oficina.
function sonidoPasoOficina(ctx, b, esCorrida, vol = 1.15) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  const id = "fnaf1.paso_metal_entrada";
  const basePitch = (TONO_PASO[b.id] ?? 1) * (esCorrida ? 1.03 : 0.92);
  const tono = basePitch * (0.96 + Math.random() * 0.08);
  const wpos = ctx.absPos(b.pos);
  for (const p of world.getPlayers()) {
    try {
      if (p.dimension.id !== dim.id || ctx.enCamaras.has(p.id)) continue;
      const dx = p.location.x - wpos.x;
      const dz = p.location.z - wpos.z;
      if (dx * dx + dz * dz > 26 * 26) continue;
      p.playSound(id, { location: wpos, volume: vol, pitch: tono });
    } catch {}
  }
}

export function iniciarSecuenciaApagonFreddy(ctx) {
  if (blackoutBossActivo || jumpscareActivo) return;
  const f = bots.freddy;
  if (!f) return;
  blackoutBossActivo = true;
  freddyApagonFase = 1;
  ctx.actualizarVeloOscuridad?.(true, "izq");
  f.golpeTicks = 0;
  f.desvanecerTicks = 0;
  f.despertarTicks = 0;
  f.destinoPendiente = null;
  f.despierto = true;
  f.entradaFase = 0;
  f.entradaTicks = 0;
  f.pasoDist = 0;

  // Freddy emerge desde el fondo oscuro del pasillo izquierdo.
  f.nodoActual = "west_door";
  f.pos = { x: 15.6, y: 1.0, z: 49.0 };
  f.colaNodos = [];
  f.yaw = -90;
  f.headYaw = 0;
  f.headPitch = 0;
  f.animEstado = 1;
}

function iniciarMusicaApagonFreddy(ctx) {
  const apGen = ++apagonGen;
  const { intervaloTicks, maxTicks, probCorte } = APAGON_MUSICA;
  let duracionTicks = intervaloTicks;
  while (duracionTicks < maxTicks && Math.random() >= probCorte) {
    duracionTicks += intervaloTicks;
  }
  freddyApagonFase = 2;
  for (const p of jugadoresEnPizzeriaAnim(ctx)) {
    try { p.runCommand(`stopsound @s ${SONIDO_MUSICA_APAGON}`); } catch {}
    try { p.runCommand(`playsound ${SONIDO_MUSICA_APAGON} @s ~ ~ ~ 1.0 1.0 1.0`); } catch {}
  }

  system.runTimeout(() => {
    if (apGen !== apagonGen || !ctx.estado.apagon || jumpscareActivo) return;
    freddyApagonFase = 3;
    detenerMusicaApagonFreddy();
    for (const p of jugadoresEnPizzeriaAnim(ctx)) {
      ctx.sonidoJugador(p, "beacon.deactivate", { volume: 0.6, pitch: 0.4 });
    }
  }, duracionTicks);

  system.runTimeout(() => {
    if (apGen !== apagonGen || !ctx.estado.apagon || jumpscareActivo) return;
    freddyApagonFase = 4;
  }, duracionTicks + APAGON_SILENCIO_TICKS);
}

// ── ENTRADA RÁPIDA POR LA PUERTA DE LA OFICINA (v12: BONNIE, CHICA Y FREDDY EN NOCHE NORMAL) ─
const TONO_MANO_PUERTA = { freddy: 0.88, bonnie: 1.0, chica: 0.95, foxy: 1.04 };

function iniciarEntradaPuerta(ctx, b, ent, lado) {
  if (jumpscareActivo || b.entradaFase > 0) return;
  for (const p of world.getPlayers()) {
    if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
  }
  b.entradaFase = 1;
  b.entradaTicks = ENTRADA.largoTicks;
  b.entradaLado = lado;
  b.colaNodos = [];
  b.camOrigen = null;
  b.camDestino = null;
  b.golpeTicks = 0;
  b.desvanecerTicks = 0;
  b.pos.x = lado === "izq" ? 19.05 : 35.95;
  b.pos.y = 1.0;
  b.pos.z = 49.0;
  b.yaw = lado === "izq" ? -90 : 90;
  b.headYaw = 0;
  b.headPitch = 0;
  b.animEstado = 10; // entrar_puerta
  b.pasoDist = MARCHA[b.id].pasoCorrida * 0.55;
  sonidoPasoOficina(ctx, b, true, 1.15);
  syncEntidad(ctx, b, ent);
}

function avanzarEntradaPuerta(ctx, b, ent) {
  const dim = ctx.getDimOficina();
  if (b.entradaFase === 2) {
    embestirHaciaJugador(ctx, b, ent, 0.36, true);
    return;
  }
  const t = ENTRADA.largoTicks - b.entradaTicks;
  const u = Math.min(1, t / Math.max(1, ENTRADA.largoTicks));
  const ease = u * u * (3 - 2 * u);
  const izq = b.entradaLado === "izq";
  const xIni = izq ? 19.05 : 35.95;
  const xFin = izq ? 21.15 : 33.85;
  b.pos.x = xIni + (xFin - xIni) * ease;
  b.pos.y = 1.0;
  b.pos.z = 49.0;
  b.yaw = izq ? -90 : 90;
  b.headYaw = 0;
  b.headPitch = 0;
  b.animEstado = 10;

  if (t === ENTRADA.manoTick && dim && ctx.estado.origen) {
    const posMano = ctx.absPos({ x: izq ? 20.0 : 35.0, y: 3.8, z: 49.0 });
    const tono = (TONO_MANO_PUERTA[b.id] ?? 1.0) * (0.97 + Math.random() * 0.06);
    for (const p of world.getPlayers()) {
      try {
        if (!valida(p) || p.dimension.id !== dim.id || ctx.estaEnCuartoCustom?.(p.id)) continue;
        const dxM = p.location.x - posMano.x;
        const dzM = p.location.z - posMano.z;
        const ryM = p.location.y - ctx.estado.origen.y;
        if (dxM * dxM + dzM * dzM > 484 || ryM < -0.5 || ryM > 4.5) continue;
        p.playSound("fnaf1.mano_puerta", { location: posMano, volume: 0.95, pitch: tono });
        p.runCommand("camerashake add @s 0.14 0.16 positional");
      } catch {}
    }
  }
  if (t === ENTRADA.pisadaTick) {
    sonidoPasoOficina(ctx, b, true, 1.25);
  }

  b.entradaTicks--;
  if (b.entradaTicks <= 0) {
    b.entradaFase = 2;
    embestirHaciaJugador(ctx, b, ent, 0.36, true);
    return;
  }
  syncEntidad(ctx, b, ent);
}

// Embestida física directa desde la puerta hacia el jugador MÁS CERCANO dentro de la oficina!
function embestirHaciaJugador(ctx, b, ent, velocidad, esCorrida) {
  const victima = jugadorMasCercano(ctx, b.pos);
  if (!victima || !ctx.estado.origen) {
    activarJumpscare(ctx, b.id, victima);
    return;
  }
  const relTarget = {
    x: victima.location.x - ctx.estado.origen.x,
    y: 1.0,
    z: victima.location.z - ctx.estado.origen.z,
  };
  const dx = relTarget.x - b.pos.x;
  const dz = relTarget.z - b.pos.z;
  const dist = Math.hypot(dx, dz);

  b.yaw = yawHacia(b.pos, relTarget);
  b.headYaw = 0;
  b.headPitch = -4;
  b.animEstado = esCorrida ? 2 : 1;

  const largoPaso = esCorrida ? MARCHA[b.id].pasoCorrida : MARCHA[b.id].pasoCaminata;
  b.pasoDist = (b.pasoDist ?? 0) + Math.min(velocidad, dist);
  if (b.pasoDist >= largoPaso) {
    b.pasoDist -= largoPaso;
    sonidoPasoOficina(ctx, b, esCorrida, 1.25);
  }

  if (dist <= 1.65) {
    activarJumpscare(ctx, b.id, victima);
    return;
  }

  const f = velocidad / dist;
  b.pos.x += dx * f;
  b.pos.y = 1.0;
  b.pos.z += dz * f;
  syncEntidad(ctx, b, ent);
}

// ── ENCENDIDO NOCTURNO EN EL ESCENARIO (v11: FREDDY, BONNIE Y CHICA) ─
const TONO_DESPERTAR = { freddy: 0.86, bonnie: 1.0, chica: 0.94, foxy: 1.04 };

function sonidoDespertarMetal(ctx, b) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  const wpos = ctx.absPos({ x: b.pos.x, y: b.pos.y + 2.4, z: b.pos.z });
  const tono = (TONO_DESPERTAR[b.id] ?? 1.0) * (0.97 + Math.random() * 0.06);
  const camEscenario = NODOS[b.nodoActual]?.camIdx ?? 0;
  for (const p of world.getPlayers()) {
    try {
      if (p.dimension.id !== dim.id) continue;
      const ses = ctx.enCamaras.get(p.id);
      if (!ses) {
        const dx = p.location.x - wpos.x;
        const dz = p.location.z - wpos.z;
        if (dx * dx + dz * dz <= 22 * 22) {
          p.playSound("fnaf1.despertar_metal", { location: wpos, volume: 0.68, pitch: tono });
        }
        continue;
      }
      if (ses.camEnPantalla !== camEscenario && ses.camEnPantalla !== 1) continue;
      const cam = MAPA_FNAF1.camaras[ses.camEnPantalla];
      if (!cam) continue;
      const lente = ctx.absPos(cam.pos);
      const dx = wpos.x - lente.x;
      const dy = wpos.y - lente.y;
      const dz = wpos.z - lente.z;
      const d = Math.max(0.01, Math.hypot(dx, dy, dz));
      const k = Math.min(1, 1.5 / d);
      const vol = ses.camEnPantalla === camEscenario ? 0.65 : 0.24;
      p.playSound("fnaf1.despertar_metal", {
        location: { x: lente.x + dx * k, y: lente.y + dy * k, z: lente.z + dz * k },
        volume: vol,
        pitch: tono,
      });
    } catch {}
  }
}

function iniciarDespertar(ctx, b, ent, dest) {
  b.destinoPendiente = dest;
  b.despertarTicks = DESPERTAR.largoTicks;
  b.animEstado = 8;
  b.yaw = lerpAngle(b.yaw, 0, 8);
  b.headYaw = 0;
  b.headPitch = 0;
  sonidoDespertarMetal(ctx, b);
  syncEntidad(ctx, b, ent);
}

// Risa profunda descendente de Freddy (5B, 5D y 5E aprobadas): suena cada vez que avanza y sube de volumen al acercarse
function reproducirRisaFreddy(ctx, b) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  const dist = Math.hypot((b?.pos?.x ?? 27.5) - 27.5, (b?.pos?.z ?? 20.0) - 46.5);
  const cercania = Math.max(0, Math.min(1, 1 - (dist - 6) / 30));
  const vol = 0.38 + cercania * 0.67; // 0.38 lejos (Dining/Baños) -> 1.05 pegado a la oficina (FNAF 1)
  const posOficina = ctx.absPos({ x: 27.5, y: 2.2, z: 46.5 });
  ctx.sonido(dim, "fnaf1.freddy_risa", posOficina, {
    volume: vol,
    pitch: 0.97 + Math.random() * 0.06,
  });
}

function reproducirCorridaFoxy(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  // Carrera frenética por el Pasillo Oeste audible tanto en CAM 2A como en la oficina (alerta oficial FNAF 1!)
  const posPasillo = ctx.absPos({ x: 17.5, y: 1.5, z: 42.5 });
  ctx.sonido(dim, "fnaf1.foxy_corrida", posPasillo, { volume: 1.15, pitch: 0.97 + Math.random() * 0.06 });
}

function avanzarDespertar(ctx, b, ent) {
  if (ctx.estado.modoLuz === "dia") {
    b.despertarTicks = 0;
    b.destinoPendiente = null;
    b.despierto = false;
    b.animEstado = 0;
    syncEntidad(ctx, b, ent);
    return;
  }
  b.despertarTicks--;
  b.yaw = lerpAngle(b.yaw, 0, 6);
  b.headYaw = 0;
  b.headPitch = 0;
  if (b.despertarTicks > 0) {
    b.animEstado = 8;
    syncEntidad(ctx, b, ent);
    return;
  }
  // Terminó el encendido (~1.60 s): ojos ya en blanco, arranca a avanzar enseguida.
  b.despierto = true;
  const dest = b.destinoPendiente;
  b.destinoPendiente = null;
  const nodo = NODOS[b.nodoActual];
  if (dest && ctx.estado.nocheActiva && !ctx.estado.apagon) {
    const destLibre = resolverNodoLibre(dest, b.id);
    if (destLibre) iniciarRuta(b, destLibre, ctx);
    if (b.id === "freddy" && b.colaNodos.length > 0) {
      reproducirRisaFreddy(ctx, b);
    }
    if (b.colaNodos.length > 0) {
      if (b.id === "freddy" && ctx.enCamaras.size > 0) {
        b.animEstado = 3;
        apuntarACamara(b, nodo);
        syncEntidad(ctx, b, ent);
        return;
      }
      avanzarCaminata(ctx, b, ent, MARCHA[b.id].velCorrida, true);
      return;
    }
  }
  b.animEstado = 3;
  syncEntidad(ctx, b, ent);
}

// ── PISADAS METÁLICAS ────────────────────────────────────────
// Tono base por personaje: Freddy el más pesado, Foxy el más seco.
const TONO_PASO = { freddy: 0.84, bonnie: 0.97, chica: 0.92, foxy: 1.06 };
const SONIDOS_PASO_LUZ = ["fnaf1.paso_luz", "fnaf1.paso_luz_rapido"];
const NODOS_LUZ_OFICINA = {
  izq: new Set(["west_window", "west_door", "west_2b"]),
  der: new Set(["east_window", "east_door", "east_4b"]),
};

// Límites físicos estrictos de cada pasillo (excluye Supply Closet x=10.5, Cocina x=31.5 y Comedor z<29)
function estaEnPasilloLado(pos, lado) {
  if (!pos || pos.z < 29.0 || pos.z > 52.0) return false;
  if (lado === "izq") return pos.x >= 14.8 && pos.x < 19.6;
  if (lado === "der") return pos.x > 35.4 && pos.x <= 40.5;
  return false;
}

function jugadorEnOficinaSinCamara(ctx, p, dimId) {
  if (!valida(p) || p.dimension.id !== dimId) return false;
  if (ctx.enCamaras.has(p.id) || ctx.estaEnCuartoCustom?.(p.id)) return false;
  const o = ctx.estado.origen;
  if (!o) return false;
  const rx = p.location.x - o.x;
  const ry = p.location.y - o.y;
  const rz = p.location.z - o.z;
  return rx >= 19.2 && rx <= 35.8 && rz >= 41.5 && rz <= 51.5 && ry >= -0.5 && ry <= 5.5;
}

export function detenerPasosLuzJugador(p) {
  if (!valida(p)) return;
  for (const s of SONIDOS_PASO_LUZ) {
    try { p.runCommand(`stopsound @s ${s}`); } catch {}
  }
}

export function detenerPasosLuzOficina(ctx = null) {
  const dimId = ctx?.getDimOficina?.()?.id ?? null;
  for (const p of world.getPlayers()) {
    if (!valida(p)) continue;
    if (dimId && p.dimension.id !== dimId) continue;
    detenerPasosLuzJugador(p);
  }
}

// Determina si `b` está caminando activamente en el pasillo `lado` hacia la zona visible de la luz de oficina
// (ventana/puerta/esquina de ESE lado) o cruzando visiblemente frente a la luz encendida de ese lado.
function animatronicoCaminaEnPasilloLuz(ctx, b, lado, llegandoA = null) {
  if (!b || !lado || !ctx?.estado?.origen) return false;
  if (!ctx.estado.luces?.[lado]) return false;
  if (ctx.estado.modoLuz === "dia" || ctx.estado.apagon || jumpscareActivo || ctx.hayCinematicaActiva?.()) return false;
  if (b.entradaFase > 0 || b.golpeTicks > 0 || b.desvanecerTicks > 0 || b.despertarTicks > 0) return false;
  if (b.id === "freddy" && blackoutBossActivo) return false;
  if (!llegandoA && b.colaNodos.length === 0) return false;
  if (!llegandoA && b.id === "freddy" && camaraSiendoVista(ctx, NODOS[b.nodoActual]?.camIdx)) return false;
  if (!estaEnPasilloLado(b.pos, lado)) return false;

  const visibles = NODOS_LUZ_OFICINA[lado];
  const destFinal = llegandoA ?? b.colaNodos[b.colaNodos.length - 1];
  // 1) Viene llegando o avanzando por ese pasillo hacia lo visible de la luz de oficina (ventana / puerta / esquina)
  if (destFinal && visibles.has(destFinal)) return true;
  // 2) Cruza visiblemente frente a la ventana iluminada (o puerta abierta iluminada) de ese lado
  if (b.pos.z >= 41.5 && b.pos.z <= 51.5) {
    if (b.pos.z <= 46.75) return true;
    if (!ctx.estado.puertas?.[lado]) return true;
  }
  return false;
}

function pisadaLuzOficina(ctx, b, lado, esCorrida, fuerza = 1, desdeEncender = false) {
  const dimId = ctx.getDimOficina()?.id;
  if (!dimId || !ctx.estado.origen || !ctx.estado.luces?.[lado]) return;
  if (desdeEncender) {
    if (tickBot - (b.ultimoPasoLuzTick ?? -9999) < 4) return;
    b.ultimoPasoLuzEncenderTick = tickBot;
  } else if (tickBot - (b.ultimoPasoLuzEncenderTick ?? -9999) < 3) {
    return;
  }
  b.ultimoPasoLuzTick = tickBot;

  const id = esCorrida ? "fnaf1.paso_luz_rapido" : "fnaf1.paso_luz";
  const tono = (TONO_PASO[b.id] ?? 1) * (0.95 + Math.random() * 0.1);
  const pRef = posSinCruce(b);
  const wpos = ctx.absPos({ x: pRef.x, y: pRef.y + 0.25, z: pRef.z });
  const cercania = Math.max(0, Math.min(1, (b.pos.z - 30.0) / 14.5));
  const volBase = (0.78 + cercania * 0.27) * fuerza;
  const vol = Math.min(1.25, b.id === "foxy" && b.foxyFase === 4 ? volBase * 0.7 : volBase);

  for (const p of world.getPlayers()) {
    if (!jugadorEnOficinaSinCamara(ctx, p, dimId)) continue;
    try {
      p.playSound(id, { location: wpos, volume: vol, pitch: tono });
    } catch {}
  }
}

// Llamado en el instante exacto en que se enciende o apaga la luz de oficina (`izq` / `der`).
// • Al ENCENDER: si hay un animatrónico caminando en ese pasillo hacia lo visible de la luz, suena en ese instante.
// • Al APAGAR: corta de inmediato (`stopsound`) cualquier pisada de luz de oficina que estuviera sonando.
export function notificarLuzPasillo(ctx, lado, encendida) {
  if (!encendida) {
    detenerPasosLuzOficina(ctx);
    return;
  }
  if (!ctx?.estado?.origen || !lado || !ctx.estado.luces?.[lado]) return;
  for (const cid of ANIM_IDS) {
    const b = bots[cid];
    if (!animatronicoCaminaEnPasilloLuz(ctx, b, lado)) continue;
    const esCorrida = b.animEstado === 2 || b.colaNodos.length > 0;
    pisadaLuzOficina(ctx, b, lado, esCorrida, 1.0, true);
  }
}

// Quien está en la oficina oye pasos en un pasillo ÚNICAMENTE si mantiene encendida la luz de ESE lado
// y el animatrónico camina hacia lo visible de la luz de oficina (o cruza frente a ella).
// Quien mira cámaras oye los pasos ÚNICAMENTE si tiene abierta la cámara donde EMPEZÓ el viaje (camOrigen)
// o la cámara a la que VA el animatrónico (camDestino) — jamás en cámaras intermedias.
function pisadaMetalica(ctx, b, esCorrida, fuerza = 1, llegandoA = null) {
  if (!ctx.estado.origen) return;

  const ladoLuz = ctx.estado.luces?.izq ? "izq" : (ctx.estado.luces?.der ? "der" : null);
  if (ladoLuz && animatronicoCaminaEnPasilloLuz(ctx, b, ladoLuz, llegandoA)) {
    pisadaLuzOficina(ctx, b, ladoLuz, esCorrida, fuerza, false);
  }

  if (!ctx.enCamaras.size) return;
  const dimId = ctx.getDimOficina()?.id;
  const id = esCorrida ? "fnaf1.paso_metal_rapido" : "fnaf1.paso_metal";
  const tono = (TONO_PASO[b.id] ?? 1) * (0.95 + Math.random() * 0.1);
  const wpos = ctx.absPos(b.pos);
  const camIni = b.camOrigen ?? NODOS[b.nodoActual]?.camIdx ?? null;
  const camFin =
    b.camDestino ??
    (b.colaNodos.length > 0 ? NODOS[b.colaNodos[b.colaNodos.length - 1]]?.camIdx : camIni) ??
    null;
  if (camIni === null && camFin === null) return;
  for (const p of world.getPlayers()) {
    try {
      const ses = ctx.enCamaras.get(p.id);
      if (ses?.camEnPantalla == null || p.dimension.id !== dimId) continue;
      if (ses.camEnPantalla !== camIni && ses.camEnPantalla !== camFin) continue;
      const cam = MAPA_FNAF1.camaras[ses.camEnPantalla];
      if (!cam) continue;
      const lente = ctx.absPos(cam.pos);
      const dx = wpos.x - lente.x;
      const dy = wpos.y + 0.3 - lente.y;
      const dz = wpos.z - lente.z;
      const d = Math.max(0.01, Math.hypot(dx, dy, dz));
      const k = Math.min(1, 1.5 / d);
      const vol = Math.max(0.48, Math.min(1, 1.2 - d / 24)) * fuerza;
      p.playSound(id, {
        location: { x: lente.x + dx * k, y: lente.y + dy * k, z: lente.z + dz * k },
        volume: vol,
        pitch: tono,
      });
    } catch {}
  }
}

// ── AVANCE DE CAMINATA ROBÓTICA FRAME A FRAME (1 TICK = 20Hz) ─
function avanzarCaminata(ctx, b, ent, velocidad, esCorrida) {
  const nextId = b.colaNodos[0];
  const target = NODOS[nextId];
  if (!target) { b.colaNodos.shift(); return; }

  const dx = target.x - b.pos.x;
  const dy = target.y - b.pos.y;
  const dz = target.z - b.pos.z;
  const dist = Math.hypot(dx, dy, dz);

  const arrancando = b.animEstado !== 1 && b.animEstado !== 2;
  const desiredYaw = yawHacia(b.pos, target);
  b.yaw = lerpAngle(b.yaw, desiredYaw, esCorrida ? 24 : 9);
  b.headYaw = normAngle(desiredYaw - b.yaw) * 0.4;
  b.headPitch = 0;
  b.animEstado = esCorrida ? 2 : 1;

  // Pisadas metálicas por distancia recorrida, con el mismo largo de pisada con que se horneó el clip
  // (tools/fnaf1_motion.py -> animatronicos_marcha.js). La primera suena enseguida al arrancar.
  const marcha = MARCHA[b.id];
  const largoPaso = esCorrida ? marcha.pasoCorrida : marcha.pasoCaminata;
  if (arrancando) b.pasoDist = largoPaso * 0.6;
  b.pasoDist = (b.pasoDist ?? 0) + Math.min(velocidad, dist);
  if (b.pasoDist >= largoPaso) {
    b.pasoDist -= largoPaso;
    pisadaMetalica(ctx, b, esCorrida);
  }

  if (dist <= velocidad) {
    const camAnterior = NODOS[b.nodoActual]?.camIdx;
    b.pos.x = target.x;
    b.pos.y = target.y;
    b.pos.z = target.z;
    b.nodoActual = nextId;
    b.colaNodos.shift();
    const camNueva = target.camIdx;
    const esFoxy = b.id === "foxy";
    if (camAnterior !== undefined && camAnterior !== camNueva) {
      ctx.notificarInterferenciaCamara?.(camAnterior, esFoxy);
    }
    if (camNueva !== undefined && camNueva !== camAnterior) {
      ctx.notificarInterferenciaCamara?.(camNueva, esFoxy);
    }
    if (b.colaNodos.length === 0) {
      // Asegura pulso de interferencia en la cámara final al terminar el movimiento
      if (camNueva !== undefined) {
        ctx.notificarInterferenciaCamara?.(camNueva, esFoxy);
      }
      if (!esNodoOficina(nextId)) {
        b.sustoVentanaDado = false;
        b.gemidoPuertaDado = false;
      }
      b.golpeVisita = false;
      b.ticksEnPuerta = 0;
      b.pasoDist = 0;
      // Frenazo pesado al plantarse en la ventana/puerta/esquina (cámaras del viaje u oficina con luz de ese lado encendida).
      if (target.windowSide || target.doorSide || nextId === "west_2b" || nextId === "east_4b") {
        pisadaMetalica(ctx, b, false, 1.25, nextId);
      }
      b.camOrigen = null;
      b.camDestino = null;
      // v10/v11: si llega a la ventana o puerta con LIGHT ya prendido, dispara el susto (y la reacción de ventana si aplica)
      const ladoVisible = target.windowSide || target.doorSide;
      if (ladoVisible && ctx.estado.luces?.[ladoVisible]) verificarSustoVentana(ctx, ladoVisible);
    }
  } else {
    const f = velocidad / dist;
    b.pos.x += dx * f;
    b.pos.y += dy * f;
    b.pos.z += dz * f;
    // Si camina directo al punto ciego mientras el jugador YA tiene LIGHT encendido, dispara el susto al aparecer!
    if (b.pos.z >= 42.2) {
      if (b.pos.x < 19.6 && ctx.estado.luces?.izq) verificarSustoVentana(ctx, "izq");
      else if (b.pos.x > 35.4 && ctx.estado.luces?.der) verificarSustoVentana(ctx, "der");
    }
  }

  syncEntidad(ctx, b, ent);
}

// ── DECISIONES DE IA PARA FREDDY, BONNIE Y CHICA ─────────────
function elegirSiguienteDestino(ctx, b) {
  const ruta = CAMINO_PRINCIPAL[b.id];
  const puertaCerrada =
    (b.nodoActual === "west_door" && ctx.estado.puertas.izq) ||
    (b.nodoActual === "east_door" && ctx.estado.puertas.der);

  // Si está en puerta cerrada -> se retira (Freddy a CAM 4A como en FNAF 1 original; Bonnie/Chica al Comedor)
  if (b.nodoActual === "west_door" || b.nodoActual === "east_door") {
    if (puertaCerrada) {
      if (b.id === "freddy") {
        return resolverNodoLibre("east_4a", b.id) ?? resolverNodoLibre("dining_c_mid", b.id);
      }
      return resolverNodoLibre(b.id === "bonnie" ? "dining_w_mid" : "dining_e_mid", b.id);
    }
    return null;
  }

  let candidato = null;
  const r = Math.random();
  // Retroceso natural fiel a FNAF 1 en Noches 2..7 (en Noche 1 se mantiene directo para que mantenga buen ritmo)
  const retro = nocheNumero === 1 ? 0 : 1;

  if (b.id === "bonnie") {
    if (b.nodoActual === "stage_bonnie") {
      candidato = "dining_w_mid";
    } else if (b.nodoActual === "dining_w_mid" || b.nodoActual === "dining_sw" || b.nodoActual === "dining_nw") {
      candidato = (!nodoOcupadoPorOtro("backstage_cam", b.id) && r < 0.32) ? "backstage_cam" : "west_2a";
    } else if (b.nodoActual === "backstage_cam") {
      candidato = (r < 0.28 * retro) ? "dining_w_mid" : "west_2a";
    } else if (b.nodoActual === "west_2a" || b.nodoActual === "west_entry") {
      if (r < 0.22 * retro) candidato = "dining_w_mid";
      else if (r < 0.22 * retro + 0.28 && !nodoOcupadoPorOtro("supply_closet", b.id)) candidato = "supply_closet";
      else candidato = paradaEsquina("west_2b", b.id);
    } else if (b.nodoActual === "supply_closet") {
      candidato = (r < 0.25 * retro) ? "west_2a" : paradaEsquina("west_2b", b.id);
    } else if (b.nodoActual === "west_2b") {
      candidato = (r < 0.18 * retro) ? "west_2a" : "west_door";
    } else if (b.nodoActual === "west_window") {
      candidato = (r < 0.15 * retro) ? "west_2a" : "west_door";
    } else {
      candidato = "dining_w_mid";
    }
  } else if (b.id === "chica") {
    if (b.nodoActual === "stage_chica") {
      candidato = "dining_e_mid";
    } else if (b.nodoActual === "dining_e_mid" || b.nodoActual === "dining_se" || b.nodoActual === "dining_ne") {
      candidato = (!nodoOcupadoPorOtro("restrooms_cam", b.id) && r < 0.32) ? "restrooms_cam" : "east_4a";
    } else if (b.nodoActual === "restrooms_cam") {
      candidato = (r < 0.28 * retro) ? "dining_e_mid" : "east_4a";
    } else if (b.nodoActual === "east_4a" || b.nodoActual === "east_entry" || b.nodoActual === "east_kitchen_j") {
      if (r < 0.22 * retro) candidato = "dining_e_mid";
      else if (r < 0.22 * retro + 0.28 && !nodoOcupadoPorOtro("kitchen_cam", b.id)) candidato = "kitchen_cam";
      else candidato = paradaEsquina("east_4b", b.id);
    } else if (b.nodoActual === "kitchen_cam") {
      candidato = (r < 0.25 * retro) ? "east_4a" : paradaEsquina("east_4b", b.id);
    } else if (b.nodoActual === "east_4b") {
      candidato = (r < 0.18 * retro) ? "east_4a" : "east_door";
    } else if (b.nodoActual === "east_window") {
      candidato = (r < 0.15 * retro) ? "east_4a" : "east_door";
    } else {
      candidato = "dining_e_mid";
    }
  } else {
    // Freddy sigue su ruta fija fiel al FNAF 1 original (Escenario -> Comedor -> Baños -> Cocina -> 4A -> 4B/Ventana -> Puerta)
    if (b.nodoActual === "dining_c_south") candidato = "restrooms_cam";
    else if (b.nodoActual === "east_entry" || b.nodoActual === "east_kitchen_j") candidato = paradaEsquina("east_4b", b.id);
    else if (b.nodoActual === "east_window") candidato = "east_door";
    else {
      const idx = ruta.indexOf(b.nodoActual);
      if (idx === -1) candidato = ruta[0];
      else if (idx < ruta.length - 1) candidato = paradaEsquina(ruta[idx + 1], b.id);
      else candidato = ruta[0];
    }
  }

  // Si el destino elegido está ocupado por otro animatrónico, busca un hueco libre cercano o espera este turno!
  return resolverNodoLibre(candidato, b.id);
}

function tickBotEstandar(ctx, b, ent) {
  const dim = ctx.getDimOficina();
  const nodo = NODOS[b.nodoActual];

  // Secuencia especial animada de Freddy durante el apagón (0% energía):
  if (b.id === "freddy" && blackoutBossActivo && ctx.estado.apagon) {
    if (freddyApagonFase === 1) {
      const vel = 0.06;
      b.pos.x = Math.min(FREDDY_MARCO_X, b.pos.x + vel);
      if (b.pos.x < FREDDY_MARCO_X) {
        b.yaw = -90;
        b.headYaw = 0;
        b.headPitch = 4;
        b.animEstado = 1;
        b.pasoDist = (b.pasoDist ?? 0) + vel;
        if (b.pasoDist >= MARCHA.freddy.pasoCaminata) {
          b.pasoDist -= MARCHA.freddy.pasoCaminata;
          sonidoPasoOficina(ctx, b, false, 0.90);
        }
      } else {
        b.yaw = -90;
        b.headYaw = 0;
        b.headPitch = 6;
        b.animEstado = 11;
        iniciarMusicaApagonFreddy(ctx);
      }
      syncEntidad(ctx, b, ent);
      return;
    }
    if (freddyApagonFase === 2 || freddyApagonFase === 3) {
      syncEntidad(ctx, b, ent);
      return;
    }
    if (freddyApagonFase === 4) {
      if (b.entradaFase === 0) {
        iniciarEntradaPuerta(ctx, b, ent, "izq");
        for (const p of jugadoresEnPizzeriaAnim(ctx)) {
          ctx.sonidoJugador(p, "mob.ravager.roar", { volume: 0.9, pitch: 0.55 });
        }
      } else {
        avanzarEntradaPuerta(ctx, b, ent);
      }
      return;
    }
  }

  // v12: irrupción rápida por la puerta de la oficina (mano arriba por dentro -> agache -> correr al jugador)
  if (b.entradaFase > 0) {
    avanzarEntradaPuerta(ctx, b, ent);
    return;
  }

  // v10: golpe contra el vidrio en curso (o desvaneciéndose a oscuras): termina antes de cualquier otra cosa
  if (b.golpeTicks > 0 || b.desvanecerTicks > 0) {
    avanzarGolpe(ctx, b, ent);
    return;
  }

  // v11: animación de encendido nocturno en el escenario (levanta cabeza + ojos rojos -> blancos) antes de avanzar
  if (b.despertarTicks > 0) {
    avanzarDespertar(ctx, b, ent);
    return;
  }

  // En Freddy: vigilar CAM 4B mientras acecha en east_4b / east_window refresca su lock (7 s) fiel al 4/20 original!
  if (b.id === "freddy" && !ctx.estado.apagon) {
    if ((b.nodoActual === "east_4b" || b.nodoActual === "east_window") && camaraSiendoVista(ctx, 7)) {
      b.freddyLock4BTicks = 140;
    } else if (ctx.enCamaras.size === 0 && b.freddyLock4BTicks > 0) {
      b.freddyLock4BTicks--;
    }
  }

  // Si está caminando hacia un destino -> seguir caminando suavemente SIN teletransportar!
  if (b.colaNodos.length > 0) {
    // Freddy se congela si cualquier cámara está abierta (mecánica oficial FNAF 1!)
    if (b.id === "freddy" && ctx.enCamaras.size > 0 && !ctx.estado.apagon) {
      b.animEstado = 3;
      apuntarACamara(b, nodo);
      syncEntidad(ctx, b, ent);
      return;
    }
    // v9.2: traslado veloz de zona a zona a la carrera. Las tiradas y tiempos de la IA no cambian;
    // solo el viaje entre nodos es rápido.
    avanzarCaminata(ctx, b, ent, MARCHA[b.id].velCorrida, true);
    return;
  }

  // En reposo dentro de un nodo:
  if (b.nodoActual.startsWith("stage_")) {
    if (ctx.estado.modoLuz === "dia") {
      b.despierto = false;
      b.animEstado = 0; // Actuación mecánica alegre en el Show Stage (día)
      b.yaw = lerpAngle(b.yaw, 0, 4);
      b.headYaw = 0;
      b.headPitch = 0;
    } else if (!b.despierto) {
      // v11: de noche en el escenario permanecen apagados y mirando hacia abajo hasta empezar a moverse.
      b.animEstado = 7;
      b.yaw = lerpAngle(b.yaw, 0, 4);
      b.headYaw = 0;
      b.headPitch = 0;
    } else {
      // Ya despierto en el escenario (p. ej. Freddy frenado al observar CAM 1A): mira fijamente al lente!
      b.animEstado = 3;
      apuntarACamara(b, nodo);
    }
  } else if (nodo.windowSide || nodo.doorSide) {
    b.animEstado = 4; // Acechando en ventana / puerta!
    apuntarACamara(b, nodo);
  } else {
    b.animEstado = 3; // Pose mirando fijamente hacia la cámara de esa sala!
    apuntarACamara(b, nodo);
  }

  // Audio EXCLUSIVO de la Cocina (CAM 6 solo-audio): jamás se escucha desde la oficina sin abrir CAM 6!
  //   • Chica en cocina -> 9A (`random.anvil_use` solo para jugadores viendo CAM 6!)
  //   • Freddy en cocina -> 10A Toreador March amortiguada por micrófono CCTV (`fnaf1.toreador_cocina`)
  if (nodo.isKitchen && dim) {
    const dimId = dim.id;
    if (b.id === "chica" && tickBot % 42 === 0 && Math.random() < 0.65) {
      for (const p of world.getPlayers()) {
        const ses = ctx.enCamaras.get(p.id);
        if (!ses || ses.camEnPantalla !== 9 || p.dimension.id !== dimId) continue;
        ctx.sonidoJugador(p, "random.anvil_use", { volume: 0.75, pitch: 1.3 + Math.random() * 0.4 });
      }
    } else if (b.id === "freddy" && tickBot - (b.ultimoToreadorCocinaTick ?? -9999) >= 210) {
      let alguienEnCocina = false;
      for (const p of world.getPlayers()) {
        const ses = ctx.enCamaras.get(p.id);
        if (!ses || ses.camEnPantalla !== 9 || p.dimension.id !== dimId) continue;
        alguienEnCocina = true;
        ctx.sonidoJugador(p, "fnaf1.toreador_cocina", { volume: 0.78, pitch: 1.0 });
      }
      if (alguienEnCocina) b.ultimoToreadorCocinaTick = tickBot;
    }
  }

  syncEntidad(ctx, b, ent);

  // Solo se mueven si la noche está activa (y no en apagón)
  if (!ctx.estado.nocheActiva || ctx.estado.apagon) return;

  // Lógica de puerta de oficina fiel al FNAF 1 original:
  // En lugar de matar en tiempo fijo, usan su propia tirada de movimiento (rand 1..20 <= nivel IA) cada ~5s!
  if (nodo.doorSide) {
    const cerrada = ctx.estado.puertas[nodo.doorSide];
    const nivelPuerta = Math.max(1, aiActual[b.id] ?? 1);
    b.ticksEnPuerta++;
    b.oportunidadTicks--;
    if (cerrada) {
      // Bloqueado por la puerta blindada -> se retira en 6..9s (120..180t) sin encimarse con otro animatrónico!
      if (b.ticksEnPuerta >= 180 || (b.ticksEnPuerta >= 110 && b.oportunidadTicks <= 0 && Math.floor(Math.random() * 20) + 1 <= Math.max(6, nivelPuerta))) {
        b.oportunidadTicks = INTERVALO_OPORTUNIDAD[b.id] ?? 100;
        const dest = elegirSiguienteDestino(ctx, b);
        if (dest) {
          b.ticksEnPuerta = 0;
          iniciarRuta(b, dest, ctx);
          pisadaMetalica(ctx, b, false, 1.1);
        }
      } else if (b.oportunidadTicks <= 0) {
        b.oportunidadTicks = INTERVALO_OPORTUNIDAD[b.id] ?? 100;
      }
    } else {
      // Respiración/gemido robótico inquietante si Bonnie o Chica llevan un rato acechando en la puerta abierta!
      if ((b.id === "bonnie" || b.id === "chica") && !b.gemidoPuertaDado && b.ticksEnPuerta === 80) {
        b.gemidoPuertaDado = true;
        if (Math.random() < 0.50 && dim) {
          ctx.sonido(dim, "fnaf1.gemido_animatronico", ctx.absPos(b.pos), { volume: 0.62, pitch: b.id === "bonnie" ? 0.94 : 1.04 });
        }
      }
      // Puerta abierta -> margen mínimo justo de 8s (160t) al llegar antes de poder atacar (4s en modo 4/20)!
      const margenMin = nocheNumero >= 6 ? 80 : 160;
      if (b.oportunidadTicks <= 0) {
        b.oportunidadTicks = INTERVALO_OPORTUNIDAD[b.id] ?? 100;
        if (b.ticksEnPuerta >= margenMin && Math.floor(Math.random() * 20) + 1 <= nivelPuerta) {
          iniciarEntradaPuerta(ctx, b, ent, nodo.doorSide);
        }
      }
    }
    return;
  }

  // Mecánica oficial de FNAF 1 (TODAS las noches 1..7): Freddy no sale del escenario hasta que Bonnie y Chica hayan salido!
  if (b.id === "freddy" && b.nodoActual === "stage_freddy") {
    if (bots.bonnie?.nodoActual === "stage_bonnie" || bots.chica?.nodoActual === "stage_chica") {
      return;
    }
  }

  // Freddy fiel al FNAF 1 original:
  // • Cualquier cámara abierta frena su avance mientras se acerca a la oficina.
  // • En CAM 4B (east_4b / east_window), vigilar CAM 4B lo mantiene trabado 7 s (evita spam en Noche 6 y 4/20).
  if (b.id === "freddy") {
    if (ctx.enCamaras.size > 0) return;
    if ((b.nodoActual === "east_4b" || b.nodoActual === "east_window") && b.freddyLock4BTicks > 0) return;
  }

  // Tirada oficial de "Movement Opportunity" de FNAF 1 (1..20 <= nivel IA)
  const nivel = aiActual[b.id] ?? 0;
  if (nivel <= 0) return;

  b.oportunidadTicks--;
  if (b.oportunidadTicks <= 0) {
    b.oportunidadTicks = INTERVALO_OPORTUNIDAD[b.id] ?? 100;
    const tirada = Math.floor(Math.random() * 20) + 1;
    if (tirada <= nivel) {
      const dest = elegirSiguienteDestino(ctx, b);
      if (dest) {
        // v11: si todavía está apagado en el escenario de noche, primero hace su encendido (1.60 s) y arranca!
        if (b.nodoActual.startsWith("stage_") && !b.despierto && ctx.estado.modoLuz !== "dia") {
          iniciarDespertar(ctx, b, ent, dest);
          return;
        }
        iniciarRuta(b, dest, ctx);
        if (b.id === "freddy") {
          reproducirRisaFreddy(ctx, b);
        }
      }
    }
  }
}

// ── IA EXCLUSIVA DE FOXY (PIRATE COVE + CORRIDA POR CAM 2A!) ─
function tickFoxy(ctx, f, ent) {
  const dim = ctx.getDimOficina();

  // Fase 7: ¡FOXY SE TE AVIENTA DIRECTO DESDE LA PUERTA IZQUIERDA HACIA TU CARA!
  if (f.foxyFase === 7) {
    embestirHaciaJugador(ctx, f, ent, 0.44, true);
    return;
  }

  // Fase 4: ¡CORRIENDO A TODA VELOCIDAD POR EL PASILLO OESTE!
  if (f.foxyFase === 4) {
    if (f.colaNodos.length > 0) {
      avanzarCaminata(ctx, f, ent, MARCHA.foxy.velCorrida, true);
      return;
    }
    // ¡Llegó a la puerta izquierda (`west_door`)!
    if (ctx.estado.puertas.izq) {
      f.foxyFase = 5;
      f.ticksEnPuerta = 0;
      f.animEstado = 4;
      f.yaw = -90;
      syncEntidad(ctx, f, ent);

      foxyGolpes++;
      const drenajeFoxy = 1 + (foxyGolpes - 1) * 5; // Fórmula oficial FNAF 1: -1%, -6%, -11%, -16%...
      ctx.estado.energia = Math.max(0, ctx.estado.energia - drenajeFoxy);
      const doorPos = ctx.absPos(MAPA_FNAF1.puertas.izq.entidad);
      for (const [idx, delay] of [[0, 0], [1, 9], [2, 18]]) {
        system.runTimeout(() => {
          if (dim) {
            ctx.sonido(dim, "fnaf1.foxy_golpe_puerta", doorPos, { volume: 1.3, pitch: 0.94 + idx * 0.04 });
          }
          if (delay === 0) {
            for (const p of jugadoresEnPizzeriaAnim(ctx)) {
              p.onScreenDisplay.setActionBar(`§c§l*BAM! BAM! BAM!* §7¡Foxy se estampó contra la puerta izquierda! (-${drenajeFoxy}% energía)`);
            }
          }
        }, delay);
      }
      system.runTimeout(() => {
        if (jumpscareActivo) return;
        f.foxyFase = 6;
        iniciarRuta(f, "pirate_hide", ctx);
      }, 34);
    } else {
      // ¡PUERTA ABIERTA! Saca al jugador de cámaras sin animación de monitor y Foxy SE LE AVIENTA CORRIENDO!
      f.foxyFase = 7;
      f.pos = { x: 18.8, y: 1.0, z: 49.0 };
      f.pasoDist = MARCHA.foxy.pasoCorrida * 0.55;
      for (const p of world.getPlayers()) {
        if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
      }
      sonidoPasoOficina(ctx, f, true, 1.3);
    }
    return;
  }

  // Fase 5: golpeando puerta
  if (f.foxyFase === 5) {
    syncEntidad(ctx, f, ent);
    return;
  }

  // Fase 6: regresando caminando a Pirate Cove
  if (f.foxyFase === 6) {
    if (f.colaNodos.length > 0) {
      avanzarCaminata(ctx, f, ent, MARCHA.foxy.velCorrida * 0.9, true);
      return;
    }
    f.foxyFase = 0;
    f.foxyTimer = INTERVALO_OPORTUNIDAD.foxy;
    ctx.setFaseCortina(0);
    syncEntidad(ctx, f, ent);
    return;
  }

  // Fase 3 OFICIAL DE FNAF 1: Cortina vacía ("IT'S ME") -> Foxy sale de Pirate Cove y espera 20s
  // (¡Si miras CAM 2A el Pasillo Oeste, arranca a correr al instante frente a tu cámara!)
  if (f.foxyFase === 3) {
    if (f.colaNodos.length > 0) {
      avanzarCaminata(ctx, f, ent, MARCHA.foxy.velCorrida * 0.93, true);
      return;
    }
    f.animEstado = 4;
    f.yaw = 0;
    syncEntidad(ctx, f, ent);

    f.foxyEsperaTicks--;
    const vistoEnPasilloOeste = camaraSiendoVista(ctx, 3); // CAM 2A = índice 3
    if (vistoEnPasilloOeste || f.foxyEsperaTicks <= 0) {
      // Evita que Foxy y Bonnie queden superpuestos en la puerta izquierda al cargar por el pasillo
      const bonnie = bots.bonnie;
      if (bonnie && bonnie.entradaFase === 0 && (bonnie.nodoActual === "west_door" || bonnie.colaNodos[bonnie.colaNodos.length - 1] === "west_door")) {
        const retiro = resolverNodoLibre("dining_w_mid", "bonnie") ?? "dining_nw";
        bonnie.ticksEnPuerta = 0;
        iniciarRuta(bonnie, retiro, ctx);
      }
      f.foxyFase = 4;
      iniciarRuta(f, "west_door", ctx);
      // Pisadas frenéticas acelerando por el Pasillo Oeste (suenan tanto viendo CAM 2A como en la oficina sin cámaras!)
      reproducirCorridaFoxy(ctx);
    }
    return;
  }

  // Fases 0..2 en Pirate Cove (caminando pasos cortos al frente según la cortina)
  if (f.colaNodos.length > 0) {
    avanzarCaminata(ctx, f, ent, MARCHA.foxy.velCaminata, false);
    return;
  }

  if (ctx.estado.modoLuz === "dia" && f.foxyFase === 0) {
    f.animEstado = 7; // De día Foxy permanece apagado (Fuera de Servicio) en Pirate Cove
    f.yaw = lerpAngle(f.yaw, NODOS.pirate_hide.lookYaw ?? -90, 4);
    f.headYaw = 0;
    f.headPitch = 0;
  } else {
    f.animEstado = f.foxyFase === 0 ? 0 : 3;
    apuntarACamara(f, NODOS[f.nodoActual]);
  }
  syncEntidad(ctx, f, ent);

  if (!ctx.estado.nocheActiva || ctx.estado.apagon) return;

  // Tarareo pirata 6A desde detrás de la cortina de Pirate Cove (claro en CAM 1C, lejano en oficina)
  if (f.foxyFase <= 2 && tickBot >= (f.proximoCantoFoxyTick ?? 0)) {
    f.proximoCantoFoxyTick = tickBot + 520 + Math.floor(Math.random() * 680);
    const dimId = dim?.id;
    if (dimId) {
      const pitchCanto = 0.98 + Math.random() * 0.04;
      const centroOf = ctx.estado.origen ? ctx.absPos(MAPA_FNAF1.spawnJugador) : null;
      for (const p of world.getPlayers()) {
        if (!valida(p) || p.dimension.id !== dimId || ctx.estaEnCuartoCustom?.(p.id)) continue;
        const ses = ctx.enCamaras.get(p.id);
        if (ses?.camEnPantalla === 2) {
          ctx.sonidoJugador(p, "fnaf1.foxy_canto", { volume: 0.62, pitch: pitchCanto });
        } else if (!ses) {
          if (centroOf) {
            const dx = p.location.x - centroOf.x;
            const dz = p.location.z - centroOf.z;
            if (dx * dx + dz * dz > 1600) continue;
          }
          ctx.sonidoJugador(p, "fnaf1.foxy_canto", { volume: 0.19, pitch: pitchCanto });
        }
      }
    }
  }

  // Mecánica OFICIAL de FNAF 1: si cualquier cámara está abierta o recién cerrada (lockout), Foxy NO avanza!
  if (ctx.enCamaras.size > 0) return;
  if (foxyLockoutTicks > 0) {
    foxyLockoutTicks--;
    return;
  }

  const nivelFoxy = aiActual.foxy ?? 0;
  if (nivelFoxy <= 0) return;

  // Tirada oficial de Foxy cada 5.01s (100 ticks)
  f.foxyTimer--;
  if (f.foxyTimer <= 0) {
    f.foxyTimer = INTERVALO_OPORTUNIDAD.foxy;
    const tirada = Math.floor(Math.random() * 20) + 1;
    if (tirada <= nivelFoxy) {
      f.foxyFase++;
      if (f.foxyFase === 1) {
        ctx.setFaseCortina(1);
        iniciarRuta(f, "pirate_peek1", ctx);
      } else if (f.foxyFase === 2) {
        ctx.setFaseCortina(2);
        iniciarRuta(f, "pirate_peek2", ctx);
      } else if (f.foxyFase >= 3) {
        // Fase 3 oficial: cortina abierta total + cartel IT'S ME + espera 20s (o hasta mirar CAM 2A)!
        ctx.setFaseCortina(3);
        f.foxyFase = 3;
        f.foxyEsperaTicks = 400;
        iniciarRuta(f, "west_entry", ctx);
      }
    }
  }
}

export function colocarAnimatronicoQA(ctx, cid, nodoId) {
  const b = bots[cid];
  const n = NODOS[nodoId];
  if (!b || !n) return false;
  b.nodoActual = nodoId;
  b.colaNodos = [];
  b.camOrigen = null;
  b.camDestino = null;
  b.destinoPendiente = null;
  b.despierto = true;
  b.despertarTicks = 0;
  b.golpeTicks = 0;
  b.desvanecerTicks = 0;
  b.entradaFase = 0;
  b.entradaTicks = 0;
  b.pos = { x: n.x, y: n.y, z: n.z };
  b.animEstado = (n.windowSide || n.doorSide) ? 4 : 3;
  if (n.windowSide || n.doorSide) {
    b.yaw = n.lookYaw ?? 0;
    b.headYaw = 0;
    b.headPitch = 6;
  } else if (n.camIdx !== undefined && MAPA_FNAF1.camaras[n.camIdx] && !MAPA_FNAF1.camaras[n.camIdx].audioOnly) {
    const camPos = MAPA_FNAF1.camaras[n.camIdx].pos;
    b.yaw = yawHacia(b.pos, camPos);
    b.headYaw = 0;
    const dx = camPos.x - b.pos.x;
    const dy = camPos.y - (b.pos.y + 2.7);
    const dz = camPos.z - b.pos.z;
    const pitch = -(Math.atan2(dy, Math.max(0.5, Math.hypot(dx, dz))) * 180) / Math.PI;
    b.headPitch = Math.max(-35, Math.min(25, pitch));
  }
  const ent = obtenerEntidad(ctx, cid);
  if (ent) syncEntidad(ctx, b, ent);
  return true;
}

export function auditarAnimatronicosEnVivo(ctx) {
  const dim = ctx.getDimOficina?.();
  if (!dim || !ctx.estado.origen) {
    console.warn("[FNAF1_QA] IA_AUDIT sin origen o dimension");
    return;
  }
  const orig = ctx.estado.origen;
  const jugadores = world.getPlayers().length;
  console.warn(
    `[FNAF1_QA] IA_AUDIT noche=${nocheNumero} activa=${ctx.estado.nocheActiva ? 1 : 0} hora=${ctx.estado.hora} modoLuz=${ctx.estado.modoLuz} jugadores=${jugadores} AI=F:${aiActual.freddy}/B:${aiActual.bonnie}/C:${aiActual.chica}/X:${aiActual.foxy}`
  );
  // 1. Verificar entidades reales en mundo y sus propiedades sincronizadas
  for (const cid of ANIM_IDS) {
    const b = bots[cid];
    const ents = dim.getEntities({ type: `fnaf1:${cid}`, location: ctx.absPos(MAPA_FNAF1.spawnJugador), maxDistance: 90 });
    const ent = ents[0] ?? null;
    if (!ent || !valida(ent)) {
      console.warn(`[FNAF1_QA] IA_BOT ${cid} ENT=MISSING count=${ents.length} memNodo=${b?.nodoActual ?? "none"}`);
      continue;
    }
    const loc = ent.location;
    const rx = (loc.x - orig.x).toFixed(1);
    const ry = (loc.y - orig.y).toFixed(1);
    const rz = (loc.z - orig.z).toFixed(1);
    let est = -1, som = "?", luz = -1;
    try { est = ent.getProperty("fnaf1:estado"); } catch {}
    try { som = ent.getProperty("fnaf1:en_sombra"); } catch {}
    try { luz = ent.getProperty("fnaf1:luz_pasillo"); } catch {}
    console.warn(
      `[FNAF1_QA] IA_BOT ${cid} count=${ents.length} nodo=${b?.nodoActual ?? "uninit"} cola=${b?.colaNodos?.length ?? 0} pos=(${rx},${ry},${rz}) est=${est} sombra=${som} luzPas=${luz}`
    );
  }
  // 2. Auditar los 39 nodos reales en el mundo cargado (chunks cargados y bloques en pies/torso/cabeza)
  let descargados = 0;
  const obstruidos = [];
  for (const [nid, n] of Object.entries(NODOS)) {
    const bx = Math.floor(orig.x + n.x);
    const by = Math.floor(orig.y + n.y);
    const bz = Math.floor(orig.z + n.z);
    for (const dy of [0, 1, 2]) {
      try {
        const blk = dim.getBlock({ x: bx, y: by + dy, z: bz });
        if (!blk) { descargados++; break; }
        const tid = blk.typeId;
        const ok = tid === "minecraft:air" || tid.startsWith("minecraft:light_block") || tid.includes("slab") || tid.includes("carpet") || tid.includes("curtain") || tid.includes("cortina");
        if (!ok) {
          obstruidos.push(`${nid}@y+${dy}=${tid}`);
        }
      } catch {
        descargados++;
        break;
      }
    }
  }
  console.warn(`[FNAF1_QA] IA_NODOS total=${Object.keys(NODOS).length} descargados=${descargados} obstruidos=${obstruidos.length} [${obstruidos.slice(0, 12).join(", ")}]`);
}

// ── BUCLE DE 20 TICKS/SEGUNDO (1 TICK) PARA CAMINATA SUAVE ───
export function iniciarBucleAnimatronicos(ctx) {
  system.runInterval(() => {
    tickBot++;
    if (!ctx.estado.origen || jumpscareActivo || ctx.hayCinematicaActiva?.()) return;
    const dim = ctx.getDimOficina();
    if (!dim) return;

    // Solo correr si hay al menos un jugador cerca de la pizzería
    const centro = ctx.absPos(MAPA_FNAF1.spawnJugador);
    let alguienCerca = false;
    for (const p of world.getPlayers()) {
      if (p.dimension.id !== dim.id) continue;
      const dx = p.location.x - centro.x;
      const dz = p.location.z - centro.z;
      if (dx * dx + dz * dz < 4900 || ctx.enCamaras.has(p.id)) {
        alguienCerca = true;
        break;
      }
    }
    if (!alguienCerca) return;

    // Si se recargó el mundo y aún no había estado en memoria, inicializar los 4 en su sitio
    if (!bots.freddy) {
      spawnearAnimatronicos(ctx);
      return;
    }

    for (const cid of ANIM_IDS) {
      const b = bots[cid];
      if (!b) continue;
      const ent = obtenerEntidad(ctx, cid);
      if (!ent) continue;

      if (cid === "foxy") {
        tickFoxy(ctx, b, ent);
      } else {
        tickBotEstandar(ctx, b, ent);
      }
    }
  }, 1);
}
