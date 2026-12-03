// ─────────────────────────────────────────────────────────────
//  FNAF 1 — BAÑOS v5 (solo para explorar; nada de esto cambia la noche)
//   • Puertas de cubículo: clic (izquierdo o derecho) -> se abren con un vaivén y rebotan contra su tope;
//     al cerrar se azotan y suena el pasador. Cerradas, no se puede pasar.
//   • Inodoros: clic derecho -> te sientas. Agachado + clic derecho -> jalas la palanca (descarga y remolino).
//   • Lavabos: clic derecho -> abre/cierra la llave (chorro de agua animado, salpicaduras y sonido; se cierra solo).
//   • Secadores de manos y mingitorios: clic derecho.
// ─────────────────────────────────────────────────────────────

import { world, system } from "@minecraft/server";
import { MAPA_FNAF1 } from "./mapa_coords.js";
import { lanzarOnomatopeya, normalDeCardinal, normalHaciaJugador } from "./onomatopeyas.js";

const ROT = { north: 0, east: 270, south: 180, west: 90 };
const YAW = { south: 0, west: 90, north: 180, east: -90 };
const DURACION = { agua: Infinity, descarga: 50, secador: 72 };

function valida(e) {
  if (!e) return false;
  const v = e.isValid;
  return typeof v === "function" ? v.call(e) : Boolean(v);
}

function dirDe(b) {
  try {
    return String(b.permutation.getState("minecraft:cardinal_direction"));
  } catch {
    return "north";
  }
}

// Punto del modelo del bloque (en px: 16 = 1 bloque, origen al centro del piso) en coordenadas del mundo.
// En Bedrock el eje X del modelo de bloque sale espejado (la mampara izquierda queda al oeste mirando al sur).
function puntoLocal(b, lx, ly, lz) {
  const t = ((ROT[dirDe(b)] ?? 0) * Math.PI) / 180;
  lx = -lx;
  const x = lx * Math.cos(t) + lz * Math.sin(t);
  const z = -lx * Math.sin(t) + lz * Math.cos(t);
  return { x: b.location.x + 0.5 + x / 16, y: b.location.y + ly / 16, z: b.location.z + 0.5 + z / 16 };
}

function ponerEstado(b, k, v) {
  try {
    b.setPermutation(b.permutation.withState(k, v));
  } catch {}
}

function sonar(dim, id, loc, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, loc, { volume, pitch });
  } catch {}
}

function particula(dim, id, loc) {
  try {
    dim.spawnParticle(id, loc);
  } catch {}
}

const ultimoClic = new Map();
function antirrebote(p, ticks = 6) {
  const t = system.currentTick;
  if (t - (ultimoClic.get(p.id) ?? -99) < ticks) return false;
  ultimoClic.set(p.id, t);
  return true;
}

// ── Efectos con duración (agua del lavabo, descarga del inodoro, secador) ──
const activos = new Map(); // clave -> { dim, loc, tipo, hasta, proxSonido }

function claveDe(b) {
  return `${b.dimension.id}|${b.location.x}|${b.location.y}|${b.location.z}`;
}

function apagar(a) {
  try {
    const b = a.dim.getBlock(a.loc);
    if (!b) return;
    if (a.tipo === "agua" && b.typeId === "fnaf1:lavabo") ponerEstado(b, "fnaf1:agua", 0);
    if (a.tipo === "descarga" && b.typeId === "fnaf1:cubiculo_bano") ponerEstado(b, "fnaf1:descarga", 0);
    if (a.tipo === "secador" && b.typeId === "fnaf1:secador_manos") ponerEstado(b, "fnaf1:encendido", 0);
  } catch {}
  if (a.tipo === "agua") {
    try {
      a.dim.runCommand("stopsound @a fnaf1.bano_agua");
    } catch {}
  }
}

system.runInterval(() => {
  if (activos.size === 0) return;
  const t = system.currentTick;
  for (const [k, a] of activos) {
    let b;
    try {
      b = a.dim.getBlock(a.loc);
    } catch {}
    if (!b || t >= a.hasta) {
      apagar(a);
      activos.delete(k);
      continue;
    }
    if (a.tipo === "agua") {
      if (t % 4 === 0) particula(a.dim, "fnaf1:salpicadura", puntoLocal(b, 0, 11.3, 4.2));
      if (t % 6 === 0) particula(a.dim, "fnaf1:gota", puntoLocal(b, 0, 12.6, 3.6));
      if (t >= a.proxSonido) {
        sonar(a.dim, "fnaf1.bano_agua", a.centro, 0.7, 1.0);
        a.proxSonido = t + 50;
      }
      if (t >= (a.proxOno ?? 0)) {
        const nrm = normalDeCardinal(dirDe(b));
        lanzarOnomatopeya(a.dim, puntoLocal(b, 0, 14.0, 3.2), "*shhh~*", {
          ...nrm,
          color: [0.54, 0.90, 1.0],
          escala: 0.56,
          altura: 0.10,
          sub_t: 0.28,
          sostener: 0.68,
          dc: 0.34,
          sinCaida: true,
          flota: 0.014,
          subeExtra: 0.15,
          empuje: 0.08,
        });
        a.proxOno = t + 24;
      }
    } else if (a.tipo === "descarga") {
      if (t % 5 === 0) particula(a.dim, "fnaf1:salpicadura", puntoLocal(b, 0, 6.2, 1.0));
    } else if (a.tipo === "secador") {
      if (t % 3 === 0) particula(a.dim, "fnaf1:polvo_luz", puntoLocal(b, 0, 4.2, 3.2));
    }
  }
}, 2);

function activar(b, tipo) {
  const k = claveDe(b);
  const t = system.currentTick;
  const centro = { x: b.location.x + 0.5, y: b.location.y + 0.7, z: b.location.z + 0.5 };
  activos.set(k, {
    dim: b.dimension,
    loc: { ...b.location },
    tipo,
    hasta: Number.isFinite(DURACION[tipo]) ? t + DURACION[tipo] : Infinity,
    proxSonido: t,
    proxOno: t,
    centro,
  });
}

// ── Inodoro: sentarse o jalar la palanca ──
function sentarEnInodoro(jugador, b) {
  const dim = b.dimension;
  const pos = puntoLocal(b, 0, 0, 0.8);
  const yaw = YAW[dirDe(b)] ?? 0;
  system.run(() => {
    try {
      for (const e of dim.getEntities({ type: "fnaf1:asiento", location: pos, maxDistance: 0.7 })) {
        if (!valida(e)) continue;
        const riders = e.getComponent("minecraft:rideable")?.getRiders?.() ?? [];
        if (riders.some((r) => valida(r) && r.id !== jugador.id)) return;
        e.remove();
      }
      const seat = dim.spawnEntity("fnaf1:asiento", pos);
      seat.setRotation({ x: 0, y: yaw });
      seat.getComponent("minecraft:rideable")?.addRider?.(jugador);
      sonar(dim, "use.stone", pos, 0.5, 1.3);
    } catch (e) {
      console.warn(`[FNAF 1] No pude sentar al jugador en el inodoro: ${e}`);
    }
  });
}

function jalarPalanca(b) {
  system.run(() => {
    ponerEstado(b, "fnaf1:descarga", 1);
    activar(b, "descarga");
    sonar(b.dimension, "random.click", puntoLocal(b, 3, 11.8, 4.4), 0.6, 0.8);
    sonar(b.dimension, "fnaf1.bano_descarga", puntoLocal(b, 0, 7, 2), 1.0, 1.0);
  });
}

// ── Puertas de cubículo (entidad animada fnaf1:puerta_cubiculo) ──
function alternarPuertaCubiculo(ent, jugador = null) {
  if (!valida(ent)) return;
  let abierta = false;
  try {
    abierta = !Boolean(ent.getProperty("fnaf1:abierta"));
    ent.setProperty("fnaf1:abierta", abierta);
  } catch {
    return;
  }
  const dim = ent.dimension;
  const loc = ent.location;
  const onoPos = { x: loc.x, y: loc.y + 1.42, z: loc.z };
  const nrm = normalHaciaJugador(onoPos, jugador);
  if (abierta) {
    sonar(dim, "random.click", loc, 0.5, 1.7);
    sonar(dim, "random.door_open", loc, 0.75, 1.25);
    lanzarOnomatopeya(dim, onoPos, "*ñiiik*", {
      ...nrm,
      color: [0.96, 0.88, 0.64],
      escala: 0.62,
      altura: 0.15,
      sub_t: 0.24,
      sostener: 0.48,
      dc: 0.30,
      sinCaida: true,
      subeExtra: 0.13,
      empuje: 0.20,
    });
  } else {
    sonar(dim, "random.door_close", loc, 0.9, 1.15);
    system.runTimeout(() => sonar(dim, "random.click", loc, 0.6, 1.9), 6);
    lanzarOnomatopeya(dim, onoPos, "*clack!*", {
      ...nrm,
      color: [0.88, 0.94, 1.0],
      escala: 0.66,
      altura: 0.14,
      sub_t: 0.18,
      sostener: 0.42,
      dc: 0.26,
      sinCaida: false,
      vibra: 0.7,
      subeExtra: 0.08,
      empuje: 0.20,
    });
  }
  // Tope invisible en la línea de la puerta: cerrada no deja pasar, abierta sí
  try {
    const b = dim.getBlock({ x: Math.floor(loc.x), y: Math.floor(loc.y), z: Math.floor(loc.z) });
    if (abierta && b?.typeId === "fnaf1:tope_cubiculo") b.setType("minecraft:air");
    if (!abierta && b?.typeId === "minecraft:air") b.setType("fnaf1:tope_cubiculo");
  } catch {}
}

world.afterEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target?.typeId !== "fnaf1:puerta_cubiculo" || !ev.player || !antirrebote(ev.player)) return;
  const ent = ev.target;
  const p = ev.player;
  system.run(() => alternarPuertaCubiculo(ent, p));
});

world.afterEvents.entityHitEntity.subscribe((ev) => {
  const p = ev.damagingEntity;
  if (!p || p.typeId !== "minecraft:player" || ev.hitEntity?.typeId !== "fnaf1:puerta_cubiculo") return;
  if (!antirrebote(p)) return;
  alternarPuertaCubiculo(ev.hitEntity, p);
});

// Coloca (o recoloca) las puertas animadas de los cubículos al construir la pizzería
export function spawnearPuertasCubiculo(dim, absPos) {
  for (const cfg of MAPA_FNAF1.puertasCubiculo ?? []) {
    const pos = absPos(cfg);
    try {
      for (const e of dim.getEntities({ type: "fnaf1:puerta_cubiculo", location: pos, maxDistance: 0.6 })) {
        if (valida(e)) e.remove();
      }
      const ent = dim.spawnEntity("fnaf1:puerta_cubiculo", pos);
      ent.setRotation({ x: 0, y: cfg.yaw ?? 0 });
      ent.setProperty("fnaf1:dir", cfg.dir ?? 0);
      ent.setProperty("fnaf1:abierta", false);
      const b = dim.getBlock({ x: Math.floor(pos.x), y: Math.floor(pos.y), z: Math.floor(pos.z) });
      if (b?.typeId === "minecraft:air") b.setType("fnaf1:tope_cubiculo");
    } catch (e) {
      console.warn(`[FNAF 1] No pude colocar una puerta de cubículo: ${e}`);
    }
  }
}

// ── Componentes de clic de los muebles del baño ──
system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
  blockComponentRegistry.registerCustomComponent("fnaf1:inodoro_cc", {
    onPlayerInteract(ev) {
      const b = ev.block;
      const p = ev.player;
      if (!b || !p || !antirrebote(p)) return;
      if ((b.permutation.getState("fnaf1:pieza") ?? 0) !== 0) return;
      if (p.isSneaking) jalarPalanca(b);
      else sentarEnInodoro(p, b);
    },
  });

  blockComponentRegistry.registerCustomComponent("fnaf1:urinario_cc", {
    onPlayerInteract(ev) {
      const b = ev.block;
      if (!b || !ev.player || !antirrebote(ev.player, 20)) return;
      system.run(() => {
        sonar(b.dimension, "fnaf1.bano_descarga", puntoLocal(b, 0, 8, 5), 0.6, 1.3);
        for (let i = 0; i < 3; i++) particula(b.dimension, "fnaf1:salpicadura", puntoLocal(b, 0, 6, 4));
      });
    },
  });

  blockComponentRegistry.registerCustomComponent("fnaf1:lavabo_cc", {
    onPlayerInteract(ev) {
      const b = ev.block;
      if (!b || !ev.player || !antirrebote(ev.player)) return;
      system.run(() => {
        const k = claveDe(b);
        sonar(b.dimension, "random.click", puntoLocal(b, 0, 12, 6), 0.4, 1.4);
        let aguaPrevia = 0;
        try { aguaPrevia = Number(b.permutation.getState("fnaf1:agua") ?? 0); } catch {}
        if (activos.has(k) || aguaPrevia === 1) {
          if (activos.has(k)) {
            apagar(activos.get(k));
            activos.delete(k);
          } else {
            ponerEstado(b, "fnaf1:agua", 0);
            try { b.dimension.runCommand("stopsound @a fnaf1.bano_agua"); } catch {}
          }
          return;
        }
        ponerEstado(b, "fnaf1:agua", 1);
        activar(b, "agua");
      });
    },
  });

  blockComponentRegistry.registerCustomComponent("fnaf1:secador_cc", {
    onPlayerInteract(ev) {
      const b = ev.block;
      if (!b || !ev.player || !antirrebote(ev.player, 10)) return;
      system.run(() => {
        if (activos.has(claveDe(b))) return;
        ponerEstado(b, "fnaf1:encendido", 1);
        activar(b, "secador");
        sonar(b.dimension, "fnaf1.bano_secador", puntoLocal(b, 0, 8, 5), 0.8, 1.0);
      });
    },
  });
});
