// ─────────────────────────────────────────────────────────────
//  FNAF 1 — ESCENARIO v5
//   Las luces del escalón, la barra de reflectores, la consola, el rack y el letrero EN FUNCION de la cabina del
//   show se prenden de día y se apagan de noche y en el apagón. Las posiciones (relativas) las escribe
//   tools/fnaf1_estructura_v5.py en MAPA_FNAF1.lucesEscenario; aquí solo se cambia el estado fnaf1:encendida.
// ─────────────────────────────────────────────────────────────

import { MAPA_FNAF1 } from "./mapa_coords.js";

export function actualizarLucesEscenario(dim, absPos, modo) {
  if (!dim) return false;
  let completo = true;
  const enc = modo === "dia" ? 1 : 0;
  for (const p of MAPA_FNAF1.lucesEscenario ?? []) {
    try {
      const b = dim.getBlock(absPos(p));
      if (!b) { completo = false; continue; }
      if (!b.typeId.startsWith("fnaf1:")) continue;
      const actual = b.permutation.getState("fnaf1:encendida");
      if (actual === undefined || actual === enc) continue;
      b.setPermutation(b.permutation.withState("fnaf1:encendida", enc));
    } catch { completo = false; }
  }
  return completo;
}
