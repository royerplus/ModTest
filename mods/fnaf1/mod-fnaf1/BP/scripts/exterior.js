// ─────────────────────────────────────────────────────────────
//  FNAF 1 — EXTERIOR v5
//   • Puerta doble comercial animada de la entrada principal (`fnaf1:puerta_entrada`):
//     - Clic izquierdo o derecho abre/cierra ambas hojas de aluminio y vidrio hacia afuera
//       con animación de cierra-puertas hidráulico y timbre clásico de pizzería ("ding-a-ling!").
//     - Cerrada: bloquea el paso con topes invisibles `fnaf1:tope_entrada` en x=57, y=1..2, z=21..22.
//     - Abierta: despeja el paso libremente hacia el vestíbulo.
//   • Iluminación exterior sincronizada día/noche (faroles de pared + postes de estacionamiento).
// ─────────────────────────────────────────────────────────────

import { world, system } from "@minecraft/server";
import { MAPA_FNAF1 } from "./mapa_coords.js";

function valida(e) {
  if (!e) return false;
  const v = e.isValid;
  return typeof v === "function" ? v.call(e) : Boolean(v);
}

function sonar(dim, id, loc, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, loc, { volume, pitch });
  } catch {}
}

const ultimoClic = new Map();
function antirrebote(p, ticks = 8) {
  const t = system.currentTick;
  if (t - (ultimoClic.get(p.id) ?? -99) < ticks) return false;
  ultimoClic.set(p.id, t);
  return true;
}

// Aplica o quita los 4 bloques de colisión invisible en el vano de la puerta doble (2x2 inferior)
function aplicarTopesEntrada(dim, loc, abierta) {
  const bx = Math.floor(loc.x);
  const by = Math.floor(loc.y);
  // Entidad centrada en z = 22.0 -> cubre bloques z = 21 y z = 22
  const z0 = Math.round(loc.z) - 1;
  for (const dz of [0, 1]) {
    for (const dy of [0, 1]) {
      try {
        const b = dim.getBlock({ x: bx, y: by + dy, z: z0 + dz });
        if (!b) continue;
        if (abierta && (b.typeId === "fnaf1:tope_entrada" || b.typeId === "minecraft:dark_oak_door")) {
          b.setType("minecraft:air");
        } else if (!abierta && (b.typeId === "minecraft:air" || b.typeId === "minecraft:dark_oak_door")) {
          b.setType("fnaf1:tope_entrada");
        }
      } catch {}
    }
  }
}

function deduplicarPuertaEntrada(dim, loc, conservar = null) {
  try {
    const ents = dim.getEntities({ type: "fnaf1:puerta_entrada", location: loc, maxDistance: 4.0 });
    let principal = conservar && valida(conservar) ? conservar : null;
    for (const e of ents) {
      if (!valida(e)) continue;
      if (!principal) {
        principal = e;
      } else if (e.id !== principal.id) {
        try { e.remove(); } catch {}
      }
    }
    return principal;
  } catch {
    return conservar;
  }
}

export function alternarPuertaEntrada(ent) {
  if (!valida(ent)) return;
  const dim = ent.dimension;
  const loc = ent.location;
  deduplicarPuertaEntrada(dim, loc, ent);
  let abierta = false;
  try {
    abierta = !Boolean(ent.getProperty("fnaf1:abierta"));
    ent.setProperty("fnaf1:abierta", abierta);
  } catch {
    return;
  }
  if (abierta) {
    sonar(dim, "fnaf1.puerta_entrada_abrir", { x: loc.x, y: loc.y + 1.5, z: loc.z }, 0.95, 1.0);
  } else {
    sonar(dim, "fnaf1.puerta_entrada_cerrar", { x: loc.x, y: loc.y + 1.5, z: loc.z }, 0.9, 1.0);
  }
  aplicarTopesEntrada(dim, loc, abierta);
}

world.afterEvents.playerInteractWithEntity.subscribe((ev) => {
  if (ev.target?.typeId !== "fnaf1:puerta_entrada" || !ev.player || !antirrebote(ev.player)) return;
  const ent = ev.target;
  system.run(() => alternarPuertaEntrada(ent));
});

world.afterEvents.entityHitEntity.subscribe((ev) => {
  const p = ev.damagingEntity;
  if (!p || p.typeId !== "minecraft:player" || ev.hitEntity?.typeId !== "fnaf1:puerta_entrada") return;
  if (!antirrebote(p)) return;
  alternarPuertaEntrada(ev.hitEntity);
});

// Coloca (o recoloca) la puerta doble comercial animada al construir la pizzería
export function spawnearPuertaEntrada(dim, absPos) {
  const cfg = MAPA_FNAF1.puertaEntrada;
  if (!cfg) return;
  const pos = absPos(cfg);
  try {
    for (const e of dim.getEntities({ type: "fnaf1:puerta_entrada", location: pos, maxDistance: 4.0 })) {
      if (valida(e)) e.remove();
    }
    const ent = dim.spawnEntity("fnaf1:puerta_entrada", pos);
    const yaw = cfg.yaw ?? -90;
    ent.setRotation({ x: 0, y: yaw });
    ent.setProperty("fnaf1:yaw", yaw);
    ent.setProperty("fnaf1:abierta", false);
    aplicarTopesEntrada(dim, pos, false);
  } catch (e) {
    console.warn(`[FNAF 1] No pude colocar la puerta principal animada: ${e}`);
  }
}

// Garantiza que exista exactamente UNA puerta animada al recargar el mundo (elimina duplicados y sincroniza topes)
export function asegurarPuertaEntrada(dim, absPos) {
  const cfg = MAPA_FNAF1.puertaEntrada;
  if (!dim || !cfg) return;
  const pos = absPos(cfg);
  try {
    const ent = deduplicarPuertaEntrada(dim, pos, null);
    if (ent && valida(ent)) {
      const yaw = cfg.yaw ?? -90;
      try {
        ent.setRotation({ x: 0, y: yaw });
        ent.setProperty("fnaf1:yaw", yaw);
      } catch {}
      const abierta = Boolean(ent.getProperty("fnaf1:abierta"));
      aplicarTopesEntrada(dim, pos, abierta);
      return;
    }
    spawnearPuertaEntrada(dim, absPos);
  } catch {}
}

// Sincroniza faroles de fachada, luminarias de estacionamiento y puntos reales de luz nocturna
// Devuelve true solo si todos los bloques estuvieron en chunks cargados.
export function actualizarLucesExterior(dim, absPos, modo) {
  if (!dim) return false;
  let completo = true;
  const encPoste = modo === "noche" ? 1 : 0;
  const encFarol = modo === "apagon" ? 0 : 1;
  for (const pRel of MAPA_FNAF1.lucesExterior?.postes ?? []) {
    try {
      const b = dim.getBlock(absPos(pRel));
      if (!b) { completo = false; continue; }
      if (b.typeId === "fnaf1:poste_luz" && (b.permutation.getState("fnaf1:encendida") ?? 1) !== encPoste) {
        b.setPermutation(b.permutation.withState("fnaf1:encendida", encPoste));
      }
    } catch { completo = false; }
  }
  for (const fRel of MAPA_FNAF1.lucesExterior?.faroles ?? []) {
    try {
      const b = dim.getBlock(absPos(fRel));
      if (!b) { completo = false; continue; }
      if (b.typeId === "fnaf1:farol_pared" && (b.permutation.getState("fnaf1:encendida") ?? 1) !== encFarol) {
        b.setPermutation(b.permutation.withState("fnaf1:encendida", encFarol));
      }
    } catch { completo = false; }
  }
  // Pozos de luz reales (minecraft:light_block_*) bajo postes, marquesina, toldo y vitrinas de noche!
  for (const lRel of MAPA_FNAF1.lucesExterior?.bloques ?? []) {
    try {
      const p = absPos(lRel);
      const nivel = modo === "noche" ? (lRel.noche ?? 13) : (modo === "dia" ? (lRel.dia ?? 0) : 0);
      const target = nivel > 0 ? `minecraft:light_block_${nivel}` : "minecraft:air";
      const b = dim.getBlock(p);
      if (!b) { completo = false; continue; }
      if (b.typeId !== target && (b.typeId === "minecraft:air" || b.typeId.startsWith("minecraft:light_block"))) {
        b.setType(target);
      }
    } catch { completo = false; }
  }
  return completo;
}
