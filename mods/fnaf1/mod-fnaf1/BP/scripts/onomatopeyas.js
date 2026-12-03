// ─────────────────────────────────────────────────────────────
//  FNAF 1 — ONOMATOPEYAS ANIMADAS 3D DE PERSPECTIVA FIJA (`fnaf1:letra_ono`)
//  Inspirado en el motor paramétrico 60+ FPS de la voz del teléfono (`fnaf1:letra_voz`),
//  pero con `facing_camera_mode: "direction_z"` (orientación fija en el espacio: NO sigue la cámara).
// ─────────────────────────────────────────────────────────────

import { MolangVariableMap } from "@minecraft/server";
import { FUENTE_VOZ } from "./fuente_voz.js";

// Normal unitaria (nx, nz) apuntando desde `origen` HACIA la posición del jugador (sin depender de hacia dónde mire su cámara).
export function normalHaciaJugador(origen, jugador) {
  if (jugador?.location) {
    const dx = jugador.location.x - origen.x;
    const dz = jugador.location.z - origen.z;
    const len = Math.hypot(dx, dz);
    if (len > 0.08) return { nx: dx / len, nz: dz / len };
  }
  return { nx: 0, nz: 1 };
}

export function normalDeCardinal(dir) {
  switch (String(dir)) {
    case "north": return { nx: 0, nz: -1 };
    case "south": return { nx: 0, nz: 1 };
    case "east":  return { nx: 1, nz: 0 };
    case "west":  return { nx: -1, nz: 0 };
    default:      return { nx: 0, nz: 1 };
  }
}

export const COLOR_PELUCHE = {
  freddy: [0.95, 0.64, 0.34],
  bonnie: [0.68, 0.56, 0.98],
  chica:  [1.0,  0.88, 0.24],
  foxy:   [0.96, 0.34, 0.28],
};

/**
 * Lanza una onomatopeya animada con letras pixel 3D a 60+ FPS en orientación FIJA.
 * @param {import("@minecraft/server").Dimension} dim
 * @param {{x:number, y:number, z:number}} origen
 * @param {string} texto
 * @param {object} [opts]
 */
export function lanzarOnomatopeya(dim, origen, texto, opts = {}) {
  if (!dim || !origen || !texto) return;
  const cel = FUENTE_VOZ.celda;
  const escala = opts.escala ?? 0.65;
  const texel = 0.0095 * escala;
  const nx0 = Number(opts.nx ?? 0);
  const nz0 = Number(opts.nz ?? 1);
  const nlen = Math.hypot(nx0, nz0) || 1;
  const nx = nx0 / nlen;
  const nz = nz0 / nlen;
  // Vector "derecha" leyendo de frente contra custom_direction=(nx, 0, nz) -> (nz, 0, -nx)
  const rx = nz;
  const rz = -nx;

  // Medir ancho total
  let ancho = 0;
  for (const ch of texto) {
    ancho += FUENTE_VOZ.glifos[ch]?.[1] ?? FUENTE_VOZ.espacio;
  }

  const [cr, cg, cb] = opts.color ?? [1.0, 0.95, 0.82];
  const altura = opts.altura ?? 0.22;
  const cascada = opts.cascada ?? 0.025;
  const sub_t = opts.sub_t ?? 0.24;
  const sostener = opts.sostener ?? 0.65;
  const dc = opts.dc ?? 0.32;
  const sin_caida = opts.sinCaida ? 1 : 0;
  const vibra = opts.vibra ?? 0;
  const pulso = opts.pulso ?? 0;
  const flota_a = opts.flota ?? 0.008;
  const sube_extra = opts.subeExtra ?? 0.14;
  const arcoY = opts.arcoY ?? 0.035;
  const empuje = opts.empuje ?? 0.0;

  let cursor = -ancho / 2;
  let idxLetra = 0;
  const totalLetras = [...texto].filter((c) => FUENTE_VOZ.glifos[c]).length || 1;

  for (const ch of texto) {
    const g = FUENTE_VOZ.glifos[ch];
    const avance = g ? g[1] : FUENTE_VOZ.espacio;
    if (g) {
      const lat = (cursor + avance / 2) * texel;
      const u = totalLetras > 1 ? (idxLetra / (totalLetras - 1)) * 2 - 1 : 0;
      const curva = arcoY * (1 - u * u);
      const ret = idxLetra * cascada;
      const tc = ret + sub_t + sostener;
      const vida = tc + dc + 0.08;

      const datos = {
        gu: (g[0] % FUENTE_VOZ.cols) * cel,
        gv: Math.floor(g[0] / FUENTE_VOZ.cols) * cel,
        sx: rx * lat + nx * empuje,
        sy: altura + curva,
        sz: rz * lat + nz * empuje,
        rx,
        rz,
        ret,
        tc,
        vida,
        fase: Math.random() * 360,
        esc: (cel / 2) * texel,
        sub_t,
        ent_t: Math.min(0.14, sub_t * 0.6),
        dc,
        sin_caida,
        cr,
        cg,
        cb,
        vibra,
        pulso,
        flota_a,
        sube_extra,
      };
      try {
        const mv = new MolangVariableMap();
        for (const [k, val] of Object.entries(datos)) mv.setFloat(`variable.${k}`, val);
        dim.spawnParticle("fnaf1:letra_ono", origen, mv);
      } catch {}
      idxLetra++;
    }
    cursor += avance;
  }
}
