// ─────────────────────────────────────────────────────────────
//  FNAF 1 — MOTOR DE ANIMATRÓNICOS ROBÓTICOS (CAMINATA FLUIDA SIN TP)
//  Freddy, Bonnie, Chica y Foxy con:
//   • Navegación por grafo de pasillos 100% libre de colisiones (BFS)
//   • Caminata robótica pesada con pisadas metálicas sincronizadas al paso
//   • Mirada directa a cada cámara (cuerpo + cabeza apuntando al lente!)
//   • Mecánica oficial de Foxy (4 fases en cortina de Pirate Cove + corrida brutal por CAM 2A + golpes a puerta!)
//   • Mecánica oficial de Freddy (mirarlo en cámara lo congela + secuencia de apagón con Toreador March!)
//   • Sustos de ventana al prender LIGHT + Jumpscare 3D animado con cámara bloqueada!
// ─────────────────────────────────────────────────────────────

import { world, system } from "@minecraft/server";
import { MAPA_FNAF1 } from "./mapa_coords.js";
import { MARCHA, GOLPE } from "./animatronicos_marcha.js";

// Grafo exacto de nodos caminables en la pizzería 55x8x54 (coordenadas relativas al origen)
export const NODOS = {
  // SHOW STAGE (Y=2 arriba del escenario -> baja por Z=7 a Y=1)
  stage_bonnie:    { x: 23.5, y: 2.0, z: 4.5,  camIdx: 0, lookYaw: 0 },
  stage_freddy:    { x: 27.5, y: 2.0, z: 4.5,  camIdx: 0, lookYaw: 0 },
  stage_chica:     { x: 31.5, y: 2.0, z: 4.5,  camIdx: 0, lookYaw: 0 },
  stage_step_w:    { x: 23.5, y: 1.4, z: 7.4 },
  stage_step_c:    { x: 27.5, y: 1.4, z: 7.4 },
  stage_step_e:    { x: 31.5, y: 1.4, z: 7.4 },
  stage_front_w:   { x: 23.5, y: 1.0, z: 9.5,  camIdx: 0 },
  stage_front_c:   { x: 27.5, y: 1.0, z: 9.5,  camIdx: 0 },
  stage_front_e:   { x: 31.5, y: 1.0, z: 9.5,  camIdx: 0 },

  // COMEDOR PRINCIPAL (pasillos 100% libres alrededor de mesas/columnas)
  dining_nw:       { x: 16.0, y: 1.0, z: 9.5,  camIdx: 1 },
  dining_w_mid:    { x: 16.0, y: 1.0, z: 16.5, camIdx: 1 },
  dining_sw:       { x: 16.0, y: 1.0, z: 25.5, camIdx: 1 },
  dining_c_mid:    { x: 27.5, y: 1.0, z: 16.5, camIdx: 1 },
  dining_c_south:  { x: 27.5, y: 1.0, z: 25.5, camIdx: 1 },
  dining_ne:       { x: 38.0, y: 1.0, z: 10.5, camIdx: 1 },
  dining_e_mid:    { x: 38.0, y: 1.0, z: 17.5, camIdx: 1 },
  dining_se:       { x: 38.0, y: 1.0, z: 25.5, camIdx: 1 },

  // BACKSTAGE / PARTS & SERVICE (CAM 5)
  backstage_door:  { x: 12.5, y: 1.0, z: 7.0 },
  backstage_cam:   { x: 8.5,  y: 1.0, z: 7.5,  camIdx: 8 },

  // PIRATE COVE (CAM 1C)
  pirate_hide:     { x: 9.5,  y: 2.0, z: 18.0, camIdx: 2, lookYaw: -90 },
  pirate_peek1:    { x: 11.1, y: 2.0, z: 18.0, camIdx: 2 },
  pirate_peek2:    { x: 11.7, y: 2.0, z: 18.0, camIdx: 2 },
  pirate_exit:     { x: 14.5, y: 1.0, z: 18.0, camIdx: 2 },

  // CORREDOR DE BAÑOS (CAM 7)
  restrooms_door:  { x: 42.0, y: 1.0, z: 10.5 },
  restrooms_cam:   { x: 45.0, y: 1.0, z: 10.5, camIdx: 10 },

  // PASILLO OESTE (CAM 2A, CAM 2B) + SUPPLY CLOSET (CAM 3)
  west_entry:      { x: 17.5, y: 1.0, z: 27.5, camIdx: 3 },
  west_2a:         { x: 17.5, y: 1.0, z: 34.5, camIdx: 3 },
  west_closet_j:   { x: 17.0, y: 1.0, z: 39.0, camIdx: 3 },
  supply_closet:   { x: 12.5, y: 1.0, z: 39.0, camIdx: 5 },
  west_2b:         { x: 17.5, y: 1.0, z: 44.5, camIdx: 4 },
  west_window:     { x: 17.7, y: 1.0, z: 44.5, camIdx: 4, windowSide: "izq", lookYaw: -90 },
  // v10: puertas 0.2 más atrás: los gigantes se asoman con la mano estirada sin tocar la hoja cerrada (x=19.31)
  west_door:       { x: 17.9, y: 1.0, z: 49.0, camIdx: 4, doorSide: "izq",   lookYaw: -90 },

  // PASILLO ESTE (CAM 4A, CAM 4B) + COCINA (CAM 6)
  east_entry:      { x: 37.5, y: 1.0, z: 27.5, camIdx: 6 },
  east_kitchen_j:  { x: 37.5, y: 1.0, z: 32.5, camIdx: 6 },
  kitchen_cam:     { x: 46.2, y: 1.0, z: 32.5, camIdx: 9, isKitchen: true },
  east_4a:         { x: 37.5, y: 1.0, z: 37.0, camIdx: 6 },
  east_4b:         { x: 37.5, y: 1.0, z: 44.5, camIdx: 7 },
  east_window:     { x: 37.3, y: 1.0, z: 44.5, camIdx: 7, windowSide: "der", lookYaw: 90 },
  east_door:       { x: 37.1, y: 1.0, z: 49.0, camIdx: 7, doorSide: "der",   lookYaw: 90 },
};

const ARISTAS = [
  ["stage_bonnie", "stage_step_w"], ["stage_step_w", "stage_front_w"],
  ["stage_freddy", "stage_step_c"], ["stage_step_c", "stage_front_c"],
  ["stage_chica",  "stage_step_e"], ["stage_step_e", "stage_front_e"],
  ["stage_front_w", "stage_front_c"], ["stage_front_c", "stage_front_e"],
  ["stage_front_w", "dining_nw"], ["stage_front_c", "dining_c_mid"], ["stage_front_e", "dining_ne"],

  ["dining_nw", "backstage_door"], ["backstage_door", "backstage_cam"],
  ["dining_nw", "dining_w_mid"], ["dining_w_mid", "dining_sw"],
  ["dining_w_mid", "pirate_exit"], ["pirate_exit", "pirate_peek2"], ["pirate_peek2", "pirate_peek1"], ["pirate_peek1", "pirate_hide"],
  ["dining_c_mid", "dining_c_south"], ["dining_sw", "dining_c_south"], ["dining_c_south", "dining_se"],
  ["dining_ne", "restrooms_door"], ["restrooms_door", "restrooms_cam"],
  ["dining_ne", "dining_e_mid"], ["dining_e_mid", "dining_se"],

  ["dining_sw", "west_entry"], ["west_entry", "west_2a"], ["west_2a", "west_closet_j"],
  ["west_closet_j", "supply_closet"], ["west_closet_j", "west_2b"],
  ["west_2b", "west_window"], ["west_window", "west_door"],

  ["dining_se", "east_entry"], ["east_entry", "east_kitchen_j"], ["east_kitchen_j", "kitchen_cam"],
  ["east_kitchen_j", "east_4a"], ["east_4a", "east_4b"],
  ["east_4b", "east_window"], ["east_window", "east_door"],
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
let foxyLockoutTicks = 0; // Bloqueo oficial de Foxy al cerrar el monitor (3..16s)
let foxyGolpes = 0;       // Escala progresiva de drenaje de energía cuando Foxy golpea la puerta (-2%, -4%, -6%)
let tickBot = 0;

// Niveles base de IA al inicio de cada noche (12 AM) fieles al FNAF 1 original!
const AI_BASE_NOCHE = {
  1: { freddy: 0,  bonnie: 0,  chica: 0,  foxy: 0  }, // Noche 1: tranquilo al inicio, sube a la 1/2/3/4 AM!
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
  if (nocheNumero === 1) {
    // Noche 1 balanceada (introducción dinámica con Bonnie y Chica; Foxy duerme en Pirate Cove hasta la Noche 2!)
    // 12 AM: 0/0/0/0 (tranquilo mientras habla el Tipo del Teléfono)
    // 1 AM: Bonnie 1 (empieza a merodear)
    // 2 AM: Bonnie 2, Chica 1
    // 3 AM: Bonnie 3, Chica 2
    // 4 AM - 5 AM: Bonnie 3, Chica 3 (Foxy sigue en 0 toda la Noche 1!)
    if (hora >= 1) ai.bonnie += 1;
    if (hora >= 2) { ai.bonnie += 1; ai.chica += 1; }
    if (hora >= 3) { ai.bonnie += 1; ai.chica += 1; }
    if (hora >= 4) { ai.chica += 1; }
  } else if (nocheNumero <= 6) {
    // Fórmula EXACTA del código fuente de FNAF 1 para Noches 2 a 6:
    // 2 AM: Bonnie +1 | 3 AM: Bonnie/Chica/Foxy +1 | 4 AM: Bonnie/Chica/Foxy +1
    if (hora >= 2) ai.bonnie += 1;
    if (hora >= 3) { ai.bonnie += 1; ai.chica += 1; ai.foxy += 1; }
    if (hora >= 4) { ai.bonnie += 1; ai.chica += 1; ai.foxy += 1; }
  }
  for (const k of ANIM_IDS) {
    aiActual[k] = Math.min(20, Math.max(0, ai[k]));
  }
}

export function notificarCerrarCamara() {
  // Bloqueo oficial de Foxy al cerrar el monitor (3.0s a 16.0s de margen justo!)
  foxyLockoutTicks = 60 + Math.floor(Math.random() * 260);
}

export function hayMovimientoEnCamara(camIdx) {
  for (const cid of ANIM_IDS) {
    const b = bots[cid];
    if (!b) continue;
    const nodoAct = NODOS[b.nodoActual];
    const nodoSig = b.colaNodos.length > 0 ? NODOS[b.colaNodos[0]] : null;
    if (b.colaNodos.length > 0 && (nodoAct?.camIdx === camIdx || nodoSig?.camIdx === camIdx)) {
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
    if (b.colaNodos.length > 0 && (nodoAct?.camIdx === camIdx || nodoSig?.camIdx === camIdx)) {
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
const CAMINO_PRINCIPAL = {
  bonnie: ["dining_w_mid", "west_2a", "west_window", "west_door"],
  chica:  ["dining_e_mid", "east_4a", "east_window", "east_door"],
  freddy: ["dining_c_mid", "restrooms_cam", "kitchen_cam", "east_4a", "east_window", "east_door"],
};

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
    pos: { x: n.x, y: n.y, z: n.z },
    yaw: n.lookYaw ?? 0,
    headYaw: 0,
    headPitch: 0,
    animEstado: 0,       // 0=stage, 1=walk, 2=run, 3=cam, 4=window, 5=jumpscare
    oportunidadTicks: INTERVALO_OPORTUNIDAD[cid] ?? 100,
    ticksEnPuerta: 0,
    sustoVentanaDado: false,
    pasoTimer: 0,
    pasoDist: 0,         // bloques recorridos desde la última pisada (pisadas metálicas por distancia)
    // Exclusivo Foxy:
    foxyFase: 0,         // 0..2 en Pirate Cove, 3=cortina vacía IT'S ME (espera 20s o CAM 2A), 4=corriendo, 5=golpeando puerta, 6=regresando, 7=embestida
    foxyTimer: INTERVALO_OPORTUNIDAD.foxy,
    foxyEsperaTicks: 0,
    // v10: golpe contra el vidrio de la ventana
    golpeTicks: 0,       // ticks que faltan del golpe (estado 6)
    desvanecerTicks: 0,  // si apagas LIGHT durante el golpe: sigue visible casi a oscuras y se apaga despacio
    golpeVisita: false,  // ya golpeó en esta visita a la ventana
    golpeUltimo: -99999, // tick del último golpe (enfriamiento de 1 minuto)
    golpeLado: null,
    golpeBaseX: 0,
  };
}

export function spawnearAnimatronicos(ctx) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;

  jumpscareActivo = false;
  blackoutBossActivo = false;
  freddyApagonFase = 0;
  setLuzCaraFreddy(ctx, 0);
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
    bots[cid] = b;
    const wpos = ctx.absPos(b.pos);
    try {
      const ent = dim.spawnEntity(b.typeId, wpos);
      ent.setRotation({ x: 0, y: b.yaw });
      ent.setProperty("fnaf1:estado", 0);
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
  ctx.setFaseCortina(0);
}

export function forzarCorridaFoxy(ctx, jugadorAviso = null) {
  const foxy = bots.foxy;
  if (!foxy) spawnearAnimatronicos(ctx);
  const f = bots.foxy;
  if (!f) return;
  f.foxyFase = 4;
  f.colaNodos = rutaBFS(f.nodoActual, "west_door");
  if (f.colaNodos.length === 0) {
    f.nodoActual = "pirate_exit";
    f.pos = { ...NODOS.pirate_exit };
    f.colaNodos = rutaBFS("pirate_exit", "west_door");
  }
  ctx.setFaseCortina(3);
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

function syncEntidad(ctx, b, ent) {
  if (!ent || !valida(ent)) return;
  const wpos = ctx.absPos(b.pos);
  // Oscuridad REAL afuera de puertas y ventanas: si el animatrónico está en el punto ciego sin LIGHT
  // (y el jugador está en la oficina de noche), queda oculto en sombra hasta que presiones LIGHT!
  const enPuntoCiegoIzq = b.pos.x < 19.6 && b.pos.z >= 41.5 && b.pos.z <= 51.0;
  const enPuntoCiegoDer = b.pos.x > 35.4 && b.pos.z >= 41.5 && b.pos.z <= 51.0;
  const esFoxyAtacando = b.id === "foxy" && (b.foxyFase === 4 || b.foxyFase === 7);
  const esFreddyApagon = b.id === "freddy" && blackoutBossActivo;
  let enSombra = false;
  if (!jumpscareActivo && !esFreddyApagon && ctx.estado.modoLuz === "noche") {
    if (ctx.enCamaras.size === 0 && !esFoxyAtacando) {
      // Desde la oficina: ocultar en los puntos ciegos exteriores hasta que presiones LIGHT!
      let alguienAfuera = false;
      if (ctx.estado.origen) {
        for (const p of world.getPlayers()) {
          const rx = p.location.x - ctx.estado.origen.x;
          const rz = p.location.z - ctx.estado.origen.z;
          if (rx < 19.85 || rx > 35.15 || rz < 41.85 || rz > 51.15) {
            alguienAfuera = true;
            break;
          }
        }
      }
      if (!alguienAfuera) {
        if (enPuntoCiegoIzq && !ctx.estado.luces.izq) enSombra = true;
        if (enPuntoCiegoDer && !ctx.estado.luces.der) enSombra = true;
      }
    } else if (ctx.enCamaras.size > 0) {
      // Fiel al FNAF 1 real: en cámaras de pasillo (2A/2B y 4A/4B), cada cámara solo muestra su propio tramo!
      // Si el animatrónico está en el fondo del pasillo (en la otra cámara), queda oculto en la oscuridad
      // y solo emerge desde la negrura al entrar en el tramo de la cámara que estás viendo!
      let todosEn2B = true, todosEn4B = true, todosEn2A = true, todosEn4A = true;
      for (const ses of ctx.enCamaras.values()) {
        if (ses.camIdx !== 4) todosEn2B = false;
        if (ses.camIdx !== 7) todosEn4B = false;
        if (ses.camIdx !== 3) todosEn2A = false;
        if (ses.camIdx !== 6) todosEn4A = false;
      }
      // En CAM 2B (esquina oeste): ocultar animatrónicos que siguen lejos en CAM 2A (Z < 41.2)
      if (todosEn2B && b.pos.x < 20.0 && b.pos.z < 41.2) enSombra = true;
      // En CAM 4B (esquina este): ocultar animatrónicos que siguen lejos en CAM 4A (Z < 41.2)
      if (todosEn4B && b.pos.x > 35.0 && b.pos.z < 41.2) enSombra = true;
      // En CAM 2A (pasillo oeste): ocultar animatrónicos que ya bajaron al fondo/esquina CAM 2B (Z > 42.8)
      if (todosEn2A && b.pos.x < 20.0 && b.pos.z > 42.8) enSombra = true;
      // En CAM 4A (pasillo este): ocultar animatrónicos que ya bajaron al fondo/esquina CAM 4B (Z > 42.8)
      if (todosEn4A && b.pos.x > 35.0 && b.pos.z > 42.8) enSombra = true;
    }
  }
  try {
    ent.teleport(wpos, { rotation: { x: 0, y: b.yaw } });
    ent.setProperty("fnaf1:estado", b.animEstado);
    ent.setProperty("fnaf1:yaw", Math.max(-180, Math.min(180, b.yaw)));
    ent.setProperty("fnaf1:head_yaw", Math.max(-75, Math.min(75, b.headYaw)));
    ent.setProperty("fnaf1:head_pitch", Math.max(-45, Math.min(45, b.headPitch)));
    ent.setProperty("fnaf1:en_sombra", enSombra);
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

// ── SUSTO DE VENTANA AL PRENDER LIGHT ────────────────────────
// v10: si hay un animatrónico plantado en la ventana, al prender LIGHT se estrella contra el vidrio
// (una vez por visita y como mucho una vez por minuto).
export function verificarSustoVentana(ctx, lado) {
  if (jumpscareActivo) return;
  const dim = ctx.getDimOficina();
  if (!dim) return;
  const nodoWin = lado === "izq" ? "west_window" : "east_window";
  const nodoDor = lado === "izq" ? "west_door" : "east_door";
  let sonidoRevelado = false;

  for (const cid of ANIM_IDS) {
    const b = bots[cid];
    if (!b || b.colaNodos.length > 0) continue;
    const ventana = b.nodoActual === nodoWin;
    if (!ventana && b.nodoActual !== nodoDor) continue;
    if (ventana) intentarGolpeVidrio(ctx, b, lado);
    if (b.sustoVentanaDado || (!ventana && ctx.estado.puertas[lado])) continue;
    b.sustoVentanaDado = true;
    const pos = ctx.absPos(b.pos);
    for (const p of world.getPlayers()) {
      if (p.dimension.id !== dim.id || ctx.enCamaras.has(p.id)) continue;
      if (!sonidoRevelado && ctx.estado.modoLuz === "noche") {
        ctx.sonidoJugador(p, "fnaf1.revelar_puerta", { location: pos, volume: 0.8 });
      }
      p.onScreenDisplay.setActionBar(`§4§l¡${cid.toUpperCase()} ESTÁ EN LA ${ventana ? "VENTANA" : "PUERTA"} ${lado === "izq" ? "IZQUIERDA" : "DERECHA"}!`);
    }
    sonidoRevelado = true;
  }
}

// ── GOLPE CONTRA EL VIDRIO (v10) ─────────────────────────────
// Toma impulso, se estrella dos veces contra el vidrio (manos abiertas y cara pegada), se queda resbalando y
// vuelve a asomarse. Solo pasa con LIGHT prendido: al prenderla con él en la ventana o si llega a la ventana
// con la luz ya prendida (no si va de paso hacia la puerta). Los tiempos salen del clip horneado (GOLPE).
const VENTANA_LADO = { west_window: "izq", east_window: "der" };
const GOLPE_PASO = 0.2;           // bloques que se acerca al vidrio (los pies quedan bajo el marco)
const GOLPE_RETIRADA = 22;        // tick del clip desde el que vuelve a su lugar
const GOLPE_ENFRIAMIENTO = 1200;  // 1 minuto entre golpes del mismo animatrónico
const GOLPE_DESVANECER = 70;      // ticks que sigue a la vista casi a oscuras si apagas LIGHT
const VIDRIO = {
  izq: { x: 19, frente: 20.08, dir: 1 },   // vidrio en X=19; la oficina está del lado X>20
  der: { x: 35, frente: 34.92, dir: -1 },  // vidrio en X=35; la oficina está del lado X<35
};
// Orden en que se rajan los paneles de cada ventana: primero la fila de arriba (donde pega la cara)
const ORDEN_GRIETAS = [[3, 44], [3, 43], [3, 45], [2, 44], [2, 43], [2, 45]];
const TONO_GOLPE = { freddy: 0.86, bonnie: 1.0, chica: 0.94, foxy: 1.05 };

function intentarGolpeVidrio(ctx, b, lado) {
  if (b.id === "foxy" || jumpscareActivo) return false;
  if (b.id === "freddy" && blackoutBossActivo) return false;
  if (VENTANA_LADO[b.nodoActual] !== lado || b.colaNodos.length > 0) return false;
  if (!ctx.estado.luces?.[lado]) return false;
  if (b.golpeTicks > 0 || b.desvanecerTicks > 0 || b.golpeVisita) return false;
  if (tickBot - (b.golpeUltimo ?? -99999) < GOLPE_ENFRIAMIENTO) return false;
  const nodo = NODOS[b.nodoActual];
  b.golpeVisita = true;
  b.golpeUltimo = tickBot;
  b.golpeTicks = GOLPE.largoTicks;
  b.golpeLado = lado;
  b.golpeBaseX = nodo.x;
  b.animEstado = 6;
  b.yaw = nodo.lookYaw ?? b.yaw;
  b.headYaw = 0;
  b.headPitch = 0;
  return true;
}

function avanzarGolpe(ctx, b, ent) {
  const v = VIDRIO[b.golpeLado];
  if (b.golpeTicks > 0) {
    const t = GOLPE.largoTicks - b.golpeTicks;
    const k = t < GOLPE_RETIRADA
      ? Math.min(1, t / 3)
      : Math.max(0, (GOLPE.largoTicks - t) / (GOLPE.largoTicks - GOLPE_RETIRADA));
    b.pos.x = b.golpeBaseX + v.dir * GOLPE_PASO * k;
    const n = GOLPE.impactosTicks.indexOf(t);
    if (n >= 0) efectosGolpe(ctx, b, n === 0);
    b.golpeTicks--;
    b.animEstado = 6;
    if (b.golpeTicks === 0) {
      b.pos.x = b.golpeBaseX;
      if (ctx.estado.luces?.[b.golpeLado]) b.animEstado = 4;
      else b.desvanecerTicks = GOLPE_DESVANECER;
    }
  } else if (b.desvanecerTicks > 0) {
    b.desvanecerTicks--;
    // Si vuelves a prender LIGHT, vuelve a la pose normal de la ventana
    if (b.desvanecerTicks === 0 || ctx.estado.luces?.[b.golpeLado]) {
      b.desvanecerTicks = 0;
      b.animEstado = 4;
    } else {
      b.animEstado = 6;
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
  if (!dim || !ctx.estado.origen) return;
  for (const v of Object.values(VIDRIO)) {
    for (const [y, z] of ORDEN_GRIETAS) {
      try {
        const blk = dim.getBlock(ctx.absPos({ x: v.x, y, z }));
        if (blk?.typeId === "fnaf1:vidrio_oficina_roto") blk.setType("fnaf1:vidrio_oficina");
      } catch {}
    }
  }
}

// Mientras dura un golpe (o su desvanecimiento) en ese lado, el velo oscuro del pasillo no se pone:
// así se le ve casi a oscuras con los ojos brillando hasta que se apaga del todo.
export function golpeVisibleEnLado(lado) {
  for (const cid of ANIM_IDS) {
    const b = bots[cid];
    if (b && b.golpeLado === lado && (b.golpeTicks > 0 || b.desvanecerTicks > 0)) return true;
  }
  return false;
}

// ── JUMPSCARE 3D ANIMADO + GAME OVER ─────────────────────────
export function activarJumpscare(ctx, cid) {
  if (jumpscareActivo) return;
  jumpscareActivo = true;
  ctx.estado.nocheActiva = false;

  const dim = ctx.getDimOficina();
  if (!dim) return;
  const b = bots[cid];
  const ent = obtenerEntidad(ctx, cid);

  // Sacar a todos de cámaras y bajarlos de sillas
  const jugadores = world.getPlayers();
  const victima = jugadores[0];
  if (!victima) { jumpscareActivo = false; return; }

  for (const p of jugadores) {
    if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p, true);
  }

  // Posicionar al animatrónico justo en frente de la cara de la víctima!
  const vLoc = victima.location;
  const rot = victima.getRotation();
  const rad = (rot.y * Math.PI) / 180;
  const fwdX = -Math.sin(rad);
  const fwdZ =  Math.cos(rad);

  const ax = vLoc.x + fwdX * 1.35;
  const ay = vLoc.y - 0.35;
  const az = vLoc.z + fwdZ * 1.35;
  const faceYaw = normAngle(rot.y + 180);

  if (b && ent && valida(ent)) {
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
    } catch {}
  }

  // Bloquear cámara mirando directo a la boca del animatrónico + alarido robótico!
  for (const p of jugadores) {
    try { p.runCommand("stopsound @s fnaf1.toreador_musicbox"); } catch {}
    try { p.runCommand("stopsound @s fnaf1.ambience_office"); } catch {}
    try { p.runCommand("stopsound @s fnaf1.night_eerie"); } catch {}
    try {
      p.runCommand(`camera @s set minecraft:free pos ${vLoc.x.toFixed(2)} ${(vLoc.y + 1.55).toFixed(2)} ${vLoc.z.toFixed(2)} facing ${ax.toFixed(2)} ${(ay + 1.95).toFixed(2)} ${az.toFixed(2)}`);
    } catch {}
    ctx.sonidoJugador(p, "mob.enderdragon.growl", { volume: 1.0, pitch: 1.55 });
    ctx.sonidoJugador(p, "mob.ghast.scream",      { volume: 1.0, pitch: 0.72 });
    ctx.sonidoJugador(p, "mob.ravager.roar",      { volume: 1.0, pitch: 1.35 });
    ctx.sonidoJugador(p, "random.explode",        { volume: 0.65, pitch: 0.45 });
  }

  // Sacudida de cámara durante el jumpscare (1.4 segundos)
  for (let i = 1; i <= 10; i++) {
    system.runTimeout(() => {
      const jx = (Math.random() - 0.5) * 0.22;
      const jy = (Math.random() - 0.5) * 0.18;
      for (const p of world.getPlayers()) {
        try {
          p.runCommand(`camera @s set minecraft:free pos ${(vLoc.x + jx).toFixed(2)} ${(vLoc.y + 1.55 + jy).toFixed(2)} ${vLoc.z.toFixed(2)} facing ${ax.toFixed(2)} ${(ay + 1.95).toFixed(2)} ${az.toFixed(2)}`);
        } catch {}
      }
    }, i * 2);
  }

  // Estática TV (`Died`) + Cinemática 3D en Backstage metido en el traje de Freddy (`Game Over`) + reinicio limpio!
  system.runTimeout(() => {
    const finalizarMuerte = () => {
      for (const p of world.getPlayers()) {
        try { p.runCommand("camera @s clear"); } catch {}
      }
      ctx.estado.apagon = false;
      ctx.aplicarModoLuz("dia");
      ctx.actualizarTopesPuertas?.();
      ctx.setVentilador(true);
      reiniciarAnimatronicos(ctx, nocheNumero);
      jumpscareActivo = false;
    };

    if (ctx.iniciarCinematicaGameOver) {
      ctx.iniciarCinematicaGameOver(cid, finalizarMuerte);
    } else {
      const nombres = { freddy: "FREDDY FAZBEAR", bonnie: "BONNIE", chica: "CHICA", foxy: "FOXY EL PIRATA" };
      for (const p of world.getPlayers()) {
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
// Fases: 0=inactivo, 1=caminando al marco de la puerta izq, 2=parpadeando con Toreador March,
//        3=silencio total en oscuridad, 4=embestida desde la puerta hacia el guardia -> jumpscare!
let freddyApagonFase = 0;

function setLuzCaraFreddy(ctx, nivel) {
  const dim = ctx.getDimOficina();
  if (!dim || !ctx.estado.origen) return;
  const p = ctx.absPos({ x: 20, y: 3, z: 48 });
  const blk = nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air";
  try {
    const b = dim.getBlock(p);
    if (b && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
      b.setType(blk);
    }
  } catch {}
}

export function iniciarSecuenciaApagonFreddy(ctx) {
  if (blackoutBossActivo || jumpscareActivo) return;
  blackoutBossActivo = true;
  freddyApagonFase = 1;
  const f = bots.freddy;
  if (!f) return;
  f.golpeTicks = 0;
  f.desvanecerTicks = 0;

  // 1. Freddy aparece en el Pasillo Oeste y avanza hasta quedar enmarcado por la puerta izquierda
  //    (18.3, 1, 49.0). v10: mide 3.3 bloques; dentro del marco, la hoja levantada (borde a y=3.8) le
  //    taparía los ojos, así que se para un bloque antes: el sombrero queda tras el dintel y la cara a la vista.
  f.nodoActual = "west_door";
  f.pos = { x: 16.8, y: 1.0, z: 49.0 };
  f.colaNodos = [];
  f.yaw = -90;
  f.animEstado = 1;

  // 2. Melodía oficial de Toreador March (cajita de música .ogg real!) sincronizada con el parpadeo de Freddy en la puerta!
  const notas = [
    [0, 1.00], [8, 1.12], [14, 1.00], [20, 0.84], [28, 0.84],
    [36, 0.84], [42, 0.94], [48, 1.00], [54, 0.84], [62, 1.00],
    [70, 0.89], [78, 0.79], [86, 0.89], [94, 0.75],
    [104, 1.00], [112, 1.12], [118, 1.00], [124, 0.84],
  ];
  system.runTimeout(() => {
    if (!ctx.estado.apagon || jumpscareActivo) return;
    freddyApagonFase = 2; // Parado en el marco cantando Toreador March!
    for (const p of world.getPlayers()) {
      try { p.runCommand("stopsound @s fnaf1.toreador_musicbox"); } catch {}
      try { p.runCommand("playsound fnaf1.toreador_musicbox @s ~ ~ ~ 1.0 1.0 1.0"); } catch {}
    }
  }, 24);

  for (const [delay] of notas) {
    system.runTimeout(() => {
      if (!ctx.estado.apagon || jumpscareActivo) { setLuzCaraFreddy(ctx, 0); return; }
      // Parpadeo clásico de Freddy en la puerta izquierda al ritmo de cada nota de la cajita!
      setLuzCaraFreddy(ctx, 11);
      system.runTimeout(() => {
        if (ctx.estado.apagon && freddyApagonFase === 2) setLuzCaraFreddy(ctx, 0);
      }, 4);
    }, 28 + delay);
  }

  // 3. Tick 162 (~8.1s): Se corta la música + oscuridad total (`darkness`) durante 1.5s de puro silencio!
  system.runTimeout(() => {
    if (!ctx.estado.apagon || jumpscareActivo) return;
    freddyApagonFase = 3;
    setLuzCaraFreddy(ctx, 0);
    for (const p of world.getPlayers()) {
      try { p.runCommand("stopsound @s fnaf1.toreador_musicbox"); } catch {}
      ctx.sonidoJugador(p, "beacon.deactivate", { volume: 0.6, pitch: 0.4 });
      try { p.addEffect("darkness", 20 * 10, { amplifier: 0, showParticles: false }); } catch {}
    }
  }, 162);

  // 4. Tick 192 (~9.6s): ¡Freddy embiste desde la puerta izquierda directo hacia ti!
  system.runTimeout(() => {
    if (!ctx.estado.apagon || jumpscareActivo) { blackoutBossActivo = false; freddyApagonFase = 0; return; }
    freddyApagonFase = 4;
    for (const p of world.getPlayers()) {
      ctx.sonidoJugador(p, "mob.ravager.roar", { volume: 0.9, pitch: 0.55 });
    }
  }, 192);
}

// Embestida física directa desde la puerta izquierda hacia el jugador dentro de la oficina!
function embestirHaciaJugador(ctx, b, ent, velocidad, esCorrida) {
  const victima = world.getPlayers()[0];
  if (!victima || !ctx.estado.origen) {
    activarJumpscare(ctx, b.id);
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
    pisadaMetalica(ctx, b, esCorrida, 1.3);
  }

  if (dist <= 1.65) {
    blackoutBossActivo = false;
    freddyApagonFase = 0;
    setLuzCaraFreddy(ctx, 0);
    activarJumpscare(ctx, b.id);
    return;
  }

  const f = velocidad / dist;
  b.pos.x += dx * f;
  b.pos.y = 1.0;
  b.pos.z += dz * f;
  syncEntidad(ctx, b, ent);
}

// ── PISADAS METÁLICAS ────────────────────────────────────────
// Tono base por personaje: Freddy el más pesado, Foxy el más seco.
const TONO_PASO = { freddy: 0.84, bonnie: 0.97, chica: 0.92, foxy: 1.06 };

// Quien mira cámaras oye los pasos SOLO si la cámara que tiene abierta cubre el tramo por donde va el
// animatrónico (nodo actual o siguiente): el micrófono del lente los capta. El sonido se coloca junto al
// lente, del lado por donde viene el robot, y baja de volumen con la distancia. La cocina (solo audio)
// también los capta.
function pisadaMetalica(ctx, b, esCorrida, fuerza = 1) {
  if (!ctx.estado.origen || !ctx.enCamaras.size) return;
  const dimId = ctx.getDimOficina()?.id;
  const id = esCorrida ? "fnaf1.paso_metal_rapido" : "fnaf1.paso_metal";
  const tono = (TONO_PASO[b.id] ?? 1) * (0.95 + Math.random() * 0.1);
  const wpos = ctx.absPos(b.pos);
  const camAct = NODOS[b.nodoActual]?.camIdx;
  const camSig = b.colaNodos.length > 0 ? NODOS[b.colaNodos[0]]?.camIdx : undefined;
  for (const p of world.getPlayers()) {
    try {
      const ses = ctx.enCamaras.get(p.id);
      if (ses?.camEnPantalla == null || p.dimension.id !== dimId) continue;
      if (ses.camEnPantalla !== camAct && ses.camEnPantalla !== camSig) continue;
      const cam = MAPA_FNAF1.camaras[ses.camEnPantalla];
      if (!cam) continue;
      const lente = ctx.absPos(cam.pos);
      const dx = wpos.x - lente.x;
      const dy = wpos.y + 0.3 - lente.y;
      const dz = wpos.z - lente.z;
      const d = Math.max(0.01, Math.hypot(dx, dy, dz));
      const k = Math.min(1, 1.5 / d);
      const vol = Math.max(0.4, Math.min(1, 1.2 - d / 20)) * fuerza;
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
    if (camAnterior !== undefined && camAnterior !== camNueva) {
      ctx.notificarInterferenciaCamara?.(camAnterior, b.id === "foxy");
    }
    if (camNueva !== undefined && camNueva !== camAnterior) {
      ctx.notificarInterferenciaCamara?.(camNueva, b.id === "foxy");
    }
    if (b.colaNodos.length === 0) {
      b.sustoVentanaDado = false;
      b.golpeVisita = false;
      b.ticksEnPuerta = 0;
      b.pasoDist = 0;
      // Frenazo pesado al plantarse en la ventana/puerta: pista sonora para el jugador atento.
      if (target.windowSide || target.doorSide) pisadaMetalica(ctx, b, false, 1.25);
      // v10: si llega a la ventana con LIGHT ya prendido, se estrella contra el vidrio al llegar
      if (target.windowSide && ctx.estado.luces?.[target.windowSide]) intentarGolpeVidrio(ctx, b, target.windowSide);
    }
  } else {
    const f = velocidad / dist;
    b.pos.x += dx * f;
    b.pos.y += dy * f;
    b.pos.z += dz * f;
  }

  syncEntidad(ctx, b, ent);
}

// ── DECISIONES DE IA PARA FREDDY, BONNIE Y CHICA ─────────────
function elegirSiguienteDestino(ctx, b) {
  const ruta = CAMINO_PRINCIPAL[b.id];
  const desvios = DESVIOS_OPCIONALES[b.id] ?? {};
  const puertaCerrada =
    (b.nodoActual === "west_door" && ctx.estado.puertas.izq) ||
    (b.nodoActual === "east_door" && ctx.estado.puertas.der);

  // Si está en puerta cerrada -> se retira al Comedor
  if (b.nodoActual === "west_door" || b.nodoActual === "east_door") {
    if (puertaCerrada) {
      return b.id === "bonnie" ? "dining_w_mid" : "dining_e_mid";
    }
    return null;
  }

  // Si estaba en una sala lateral (Backstage, Closet, Baños, Cocina), regresa al siguiente punto principal!
  if (b.nodoActual === "backstage_cam") return "west_2a";
  if (b.nodoActual === "supply_closet") return "west_window";
  if (b.nodoActual === "restrooms_cam" && b.id === "chica") return "east_4a";
  if (b.nodoActual === "kitchen_cam"   && b.id === "chica") return "east_window";

  const idx = ruta.indexOf(b.nodoActual);
  if (idx === -1) return ruta[0]; // saliendo del Show Stage

  // 30% de probabilidad de desvío a una sala lateral (Backstage/Closet/Baños/Cocina) si aplica
  const desvio = desvios[b.nodoActual];
  if (desvio && Math.random() < 0.30) {
    return desvio;
  }

  if (idx < ruta.length - 1) {
    return ruta[idx + 1];
  }
  return ruta[0];
}

function tickBotEstandar(ctx, b, ent) {
  const dim = ctx.getDimOficina();
  const nodo = NODOS[b.nodoActual];

  // Secuencia especial animada de Freddy durante el apagón (0% energía):
  if (b.id === "freddy" && blackoutBossActivo && ctx.estado.apagon) {
    if (freddyApagonFase === 1) {
      // Avanza por el pasillo hasta quedar enmarcado por la puerta izquierda (x=18.3)
      const dx = 18.3 - b.pos.x;
      if (Math.abs(dx) > 0.08) {
        b.pos.x += Math.sign(dx) * 0.08;
        b.yaw = -90;
        b.animEstado = 1;
      } else {
        b.pos.x = 18.3;
        b.yaw = -90;
        b.animEstado = 0; // Animación cantando/balanceando la cabeza al ritmo de Toreador March!
      }
      syncEntidad(ctx, b, ent);
      return;
    }
    if (freddyApagonFase === 2) {
      // En la puerta izquierda mirando directo al guardia mientras parpadea con Toreador March!
      b.pos.x = 18.3;
      b.pos.z = 49.0;
      b.yaw = -90;
      b.headYaw = 0;
      b.headPitch = 8; // v10: es más alto que la puerta; mira hacia abajo, al guardia (positivo = abajo)
      b.animEstado = 0;
      syncEntidad(ctx, b, ent);
      return;
    }
    if (freddyApagonFase === 3) {
      // Silencio tenso antes del ataque
      b.animEstado = 4;
      syncEntidad(ctx, b, ent);
      return;
    }
    if (freddyApagonFase === 4) {
      // ¡Embestida desde la puerta hacia el jugador!
      embestirHaciaJugador(ctx, b, ent, 0.38, true);
      return;
    }
  }

  // v10: golpe contra el vidrio en curso (o desvaneciéndose a oscuras): termina antes de cualquier otra cosa
  if (b.golpeTicks > 0 || b.desvanecerTicks > 0) {
    avanzarGolpe(ctx, b, ent);
    return;
  }

  // Si está caminando hacia un destino -> seguir caminando suavemente SIN teletransportar!
  if (b.colaNodos.length > 0) {
    // Freddy se congela si lo miras directo en su cámara (mecánica oficial FNAF 1!)
    if (b.id === "freddy" && camaraSiendoVista(ctx, nodo?.camIdx) && !ctx.estado.apagon) {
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
    const freddySolo = b.id === "freddy" && freddyMirandoCamStage &&
      bots.bonnie?.nodoActual !== "stage_bonnie" && bots.chica?.nodoActual !== "stage_chica";
    if (freddySolo) {
      // Easter egg oficial FNAF 1 (10%): Freddy solo en Show Stage mirando directo al lente de CAM 1A!
      b.animEstado = 3;
      apuntarACamara(b, nodo);
    } else {
      b.animEstado = 0; // Actuación mecánica en el Show Stage!
      b.yaw = lerpAngle(b.yaw, 0, 4);
      b.headYaw = 0;
      b.headPitch = 0;
    }
  } else if (nodo.windowSide || nodo.doorSide) {
    b.animEstado = 4; // Acechando en ventana / puerta!
    apuntarACamara(b, nodo);
  } else {
    b.animEstado = 3; // Pose mirando fijamente hacia la cámara de esa sala!
    apuntarACamara(b, nodo);
  }

  // Sonido de ollas si Chica o Freddy están en la Cocina (CAM 6) -> dispara ruido/estática!
  if (nodo.isKitchen && tickBot % 38 === 0 && Math.random() < 0.65 && dim) {
    ctx.sonido(dim, "random.anvil_use", ctx.absPos(b.pos), { volume: 0.75, pitch: 1.3 + Math.random() * 0.4 });
    ctx.notificarInterferenciaCamara?.(9);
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
      // Bloqueado por la puerta blindada -> se retira en 6..9s (120..180t) para no drenar energía injustamente!
      if (b.ticksEnPuerta >= 180 || (b.ticksEnPuerta >= 110 && b.oportunidadTicks <= 0 && Math.floor(Math.random() * 20) + 1 <= Math.max(6, nivelPuerta))) {
        b.oportunidadTicks = INTERVALO_OPORTUNIDAD[b.id] ?? 100;
        b.ticksEnPuerta = 0;
        const dest = b.id === "bonnie" ? "dining_w_mid" : "dining_e_mid";
        b.colaNodos = rutaBFS(b.nodoActual, dest);
        pisadaMetalica(ctx, b, false, 1.1);
      } else if (b.oportunidadTicks <= 0) {
        b.oportunidadTicks = INTERVALO_OPORTUNIDAD[b.id] ?? 100;
      }
    } else {
      // Puerta abierta -> margen mínimo justo de 8s (160t) al llegar antes de poder atacar (4s en modo 4/20)!
      const margenMin = nocheNumero >= 6 ? 80 : 160;
      if (b.oportunidadTicks <= 0) {
        b.oportunidadTicks = INTERVALO_OPORTUNIDAD[b.id] ?? 100;
        if (b.ticksEnPuerta >= margenMin && Math.floor(Math.random() * 20) + 1 <= nivelPuerta) {
          activarJumpscare(ctx, b.id);
        }
      }
    }
    return;
  }

  // Freddy no sale del escenario hasta que Bonnie y Chica hayan salido (salvo Noche 5 / 20)
  if (b.id === "freddy" && b.nodoActual === "stage_freddy" && nocheNumero < 5) {
    if (bots.bonnie?.nodoActual === "stage_bonnie" || bots.chica?.nodoActual === "stage_chica") {
      return;
    }
  }

  // Freddy se congela si cualquier cámara está observándolo
  if (b.id === "freddy" && camaraSiendoVista(ctx, nodo.camIdx)) {
    return;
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
        b.colaNodos = rutaBFS(b.nodoActual, dest);
        if (nodo.camIdx !== undefined) ctx.notificarInterferenciaCamara?.(nodo.camIdx, b.id === "foxy");
        if (b.id === "freddy" && dim) {
          for (const p of world.getPlayers()) {
            ctx.sonidoJugador(p, "mob.evocation_illager.ambient", { volume: 0.75, pitch: 0.45 });
          }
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
      const drenajeFoxy = Math.min(6, foxyGolpes * 2); // Escala justa: -2%, -4%, -6% (como FNAF 1 original!)
      ctx.estado.energia = Math.max(0, ctx.estado.energia - drenajeFoxy);
      const doorPos = ctx.absPos(MAPA_FNAF1.puertas.izq.entidad);
      for (const delay of [0, 8, 16]) {
        system.runTimeout(() => {
          if (dim) ctx.sonido(dim, "random.anvil_land", doorPos, { volume: 1.3, pitch: 0.45 + delay * 0.01 });
          for (const p of world.getPlayers()) {
            ctx.sonidoJugador(p, "mob.iron_golem.hurt", { volume: 0.9, pitch: 0.65 });
            if (delay === 0) p.onScreenDisplay.setActionBar(`§c§l*BAM! BAM! BAM!* §7¡Foxy golpeó la puerta izquierda! (-${drenajeFoxy}% energía)`);
          }
        }, delay);
      }
      system.runTimeout(() => {
        if (jumpscareActivo) return;
        f.foxyFase = 6;
        f.colaNodos = rutaBFS(f.nodoActual, "pirate_hide");
      }, 34);
    } else {
      // ¡PUERTA ABIERTA! Saca al jugador de cámaras y Foxy SE LE AVIENTA CORRIENDO desde la puerta!
      f.foxyFase = 7;
      f.pos = { x: 18.8, y: 1.0, z: 49.0 };
      for (const p of world.getPlayers()) {
        if (ctx.enCamaras.has(p.id)) ctx.salirDeCamaras(p);
        ctx.sonidoJugador(p, "mob.fox.screech", { volume: 1.0, pitch: 0.65 });
        ctx.sonidoJugador(p, "mob.ravager.roar", { volume: 0.85, pitch: 1.15 });
      }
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
      f.foxyFase = 4;
      f.colaNodos = rutaBFS(f.nodoActual, "west_door");
      for (const p of world.getPlayers()) {
        ctx.sonidoJugador(p, "mob.fox.screech", { volume: 0.75, pitch: 0.62 });
      }
    }
    return;
  }

  // Fases 0..2 en Pirate Cove (caminando pasos cortos al frente según la cortina)
  if (f.colaNodos.length > 0) {
    avanzarCaminata(ctx, f, ent, MARCHA.foxy.velCaminata, false);
    return;
  }

  f.animEstado = f.foxyFase === 0 ? 0 : 3;
  apuntarACamara(f, NODOS[f.nodoActual]);
  syncEntidad(ctx, f, ent);

  if (!ctx.estado.nocheActiva || ctx.estado.apagon) return;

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
        f.colaNodos = rutaBFS(f.nodoActual, "pirate_peek1");
      } else if (f.foxyFase === 2) {
        ctx.setFaseCortina(2);
        f.colaNodos = rutaBFS(f.nodoActual, "pirate_peek2");
      } else if (f.foxyFase >= 3) {
        // Fase 3 oficial: cortina abierta total + cartel IT'S ME + espera 20s (o hasta mirar CAM 2A)!
        ctx.setFaseCortina(3);
        f.foxyFase = 3;
        f.foxyEsperaTicks = 400;
        f.colaNodos = rutaBFS(f.nodoActual, "west_entry");
      }
    }
  }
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
