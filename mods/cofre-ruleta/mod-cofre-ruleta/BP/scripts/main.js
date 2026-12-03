// ─────────────────────────────────────────────────────────────
//  COFRE RULETA v2 — Lógica principal (@minecraft/server)
//
//  - Los 5 cofres cerrados son BLOQUES 3D sólidos (se ven 3D en hotbar y mano,
//    se colocan clickeando el piso, miran exactamente hacia ti, no se atraviesan,
//    no giran solos y no tienen botón flotante de interactuar).
//  - Al clickear un cofre (clic derecho sobre el bloque):
//      1. El bloque se cambia por `cofre_ruleta:colision` (sólido invisible 14x14x14)
//         y se invoca la entidad animada `cofre_ruleta:cofre` exactamente en esa
//         dirección cardinal (`cofre_ruleta:dir`, inmutable en Molang).
//      2. Animación 3D de salto + tapa con rebote + sonido + chispas.
//      3. Sale la ruleta horizontal de 5 slots (grosor blanco) desde dentro del cofre
//         con opacidad/escala creciente hasta la altura de la tapa abierta (~1.08 bloques).
//      4. Los ítems giran rápido de izquierda a derecha y frenan en el ganador central.
//      5. Se muestra el ítem ganador + su nombre con fondo transparente y fuente normal.
//      6. El cofre tiembla, destella y ¡EXPLOTA! eliminando bloque invisible + entidades
//         y soltando el ítem real con salto hacia arriba.
//  - Comandos:
//      * `/locate structure cofre_ruleta:arena` -> nativo de Bedrock
//      * `/scriptevent cofre_ruleta:ir` -> busca la estructura más cercana y te teletransporta a ella
//      * `/scriptevent cofre_ruleta:dar` -> te entrega los 5 cofres 3D
//      * `/scriptevent cofre_ruleta:spawn_arena` (opcional: madera/hierro/oro/diamante/amatista) -> genera una arena frente a ti para probarla ya
// ─────────────────────────────────────────────────────────────

import { world, system, ItemStack } from "@minecraft/server";
import { ITEMS_RULETA, COFRES_POR_ITEM } from "./catalogo.js";

function suscribir(nombres, fn) {
  for (const nombre of [].concat(nombres)) {
    const ev = world.afterEvents?.[nombre];
    if (ev?.subscribe) {
      ev.subscribe(fn);
      return nombre;
    }
  }
  console.warn(`[CofreRuleta] Ninguno de los eventos [${nombres}] existe en esta version.`);
  return null;
}

function esValida(entidad) {
  if (!entidad) return false;
  const v = entidad.isValid;
  return typeof v === "function" ? v.call(entidad) : Boolean(v);
}

function particulaSegura(dimension, id, pos) {
  try {
    dimension.spawnParticle(id, pos);
  } catch {}
}

function sonidoSeguro(dimension, id, pos, opts = {}) {
  try {
    dimension.playSound(id, pos, opts);
  } catch {}
}

// ── SELECCIÓN PONDERADA DE ÍTEM GANADOR ──────────────────────
function elegirGanadorIndex() {
  const total = ITEMS_RULETA.reduce((s, it) => s + (it.peso ?? 10), 0);
  let r = Math.random() * total;
  for (let i = 0; i < ITEMS_RULETA.length; i++) {
    r -= ITEMS_RULETA[i].peso ?? 10;
    if (r <= 0) return i;
  }
  return 0;
}

function construirCinta(ganadorIdx, totalPasos) {
  const n = ITEMS_RULETA.length;
  const largo = totalPasos + 6;
  const cinta = new Array(largo);
  const idxCentroFinal = totalPasos + 2;

  for (let i = 0; i < largo; i++) {
    if (i === idxCentroFinal) {
      cinta[i] = ganadorIdx;
      continue;
    }
    let pick = Math.floor(Math.random() * n);
    let intentos = 0;
    while (
      intentos < 10 &&
      ((i > 0 && pick === cinta[i - 1]) ||
        (i === idxCentroFinal - 1 && pick === ganadorIdx) ||
        (i === idxCentroFinal + 1 && pick === ganadorIdx))
    ) {
      pick = Math.floor(Math.random() * n);
      intentos++;
    }
    cinta[i] = pick;
  }
  return cinta;
}

function construirTiemposPasos() {
  const pasos = [];
  for (let i = 0; i < 16; i++) pasos.push(1);
  for (let i = 0; i < 10; i++) pasos.push(2);
  for (let i = 0; i < 6; i++) pasos.push(3);
  pasos.push(4, 5, 6, 7);
  pasos.push(9, 12);
  return pasos;
}

// Mapea el `minecraft:cardinal_direction` del bloque a la orientación exacta de la entidad.
// En bloques (`cofre_madera.json`):
//   north -> frente (-Z), east -> frente (+X), south -> frente (+Z), west -> frente (-X).
// En entidades de Bedrock, el modelo con frente -Z y yaw=0 mira hacia SOUTH (+Z):
//   south (+Z) -> dir=0, yaw=0
//   west  (-X) -> dir=1, yaw=90
//   north (-Z) -> dir=2, yaw=180
//   east  (+X) -> dir=3, yaw=-90 (270)
const ORIENTACION_DE_CARDINAL = {
  south: { dir: 0, yaw: 0 },
  west:  { dir: 1, yaw: 90 },
  north: { dir: 2, yaw: 180 },
  east:  { dir: 3, yaw: -90 },
};

// ── ABRIR BLOQUE COFRE + SECUENCIA COMPLETA ──────────────────
const posicionesActivas = new Set();
const entidadesActivas = new Set(); // IDs de entidades que pertenecen a una animación viva
const ultimoClicJugador = new Map();

function claveBloque(dimId, loc) {
  return `${dimId}:${loc.x},${loc.y},${loc.z}`;
}

function abrirBloqueCofre(bloque, jugador) {
  const def = COFRES_POR_ITEM[bloque?.typeId];
  if (!def) return;

  const ahora = system.currentTick;
  if (jugador && ahora - (ultimoClicJugador.get(jugador.id) ?? -99) < 5) return;
  if (jugador) ultimoClicJugador.set(jugador.id, ahora);

  const dim = bloque.dimension;
  const blkLoc = { x: bloque.location.x, y: bloque.location.y, z: bloque.location.z };
  const key = claveBloque(dim.id, blkLoc);
  if (posicionesActivas.has(key)) return;

  // Leer la dirección exacta del bloque antes de sustituirlo por el bloque de colisión
  let orient = ORIENTACION_DE_CARDINAL.south;
  try {
    const cardinal = String(bloque.permutation.getState("minecraft:cardinal_direction"));
    if (ORIENTACION_DE_CARDINAL[cardinal]) {
      orient = ORIENTACION_DE_CARDINAL[cardinal];
    }
  } catch {}

  posicionesActivas.add(key);

  system.run(() => {
    // 1. Mantener la solidez exacta sustituyendo el bloque visible por `cofre_ruleta:colision`
    try {
      const b = dim.getBlock(blkLoc);
      if (!b || b.typeId !== bloque.typeId) {
        posicionesActivas.delete(key);
        return;
      }
      b.setType("cofre_ruleta:colision");
    } catch (e) {
      console.warn(`[CofreRuleta] No pude poner bloque de colision: ${e}`);
      posicionesActivas.delete(key);
      return;
    }

    const basePos = { x: blkLoc.x + 0.5, y: blkLoc.y, z: blkLoc.z + 0.5 };
    const ruletaPos = { x: basePos.x, y: basePos.y + 1.08, z: basePos.z };
    const premioPos = { x: basePos.x, y: basePos.y + 1.12, z: basePos.z };

    // 2. Spawnear la entidad animada en el centro del bloque con dirección exacta (yaw + dir)
    let cofre;
    try {
      cofre = dim.spawnEntity("cofre_ruleta:cofre", basePos);
      entidadesActivas.add(cofre.id);
      cofre.setRotation({ x: 0, y: orient.yaw });
      cofre.setProperty("cofre_ruleta:skin", def.skin);
      cofre.setProperty("cofre_ruleta:dir", orient.dir);
      cofre.setProperty("cofre_ruleta:estado", 1);
    } catch (e) {
      console.warn(`[CofreRuleta] No pude invocar entidad animada: ${e}`);
      try { dim.getBlock(blkLoc)?.setType("minecraft:air"); } catch {}
      posicionesActivas.delete(key);
      return;
    }

    const ganadorIdx = elegirGanadorIndex();
    const itemGanador = ITEMS_RULETA[ganadorIdx];
    const tiempos = construirTiemposPasos();
    const totalPasos = tiempos.length;
    const cinta = construirCinta(ganadorIdx, totalPasos);

    // Sonido y partículas de apertura (en el color exacto de este cofre)
    sonidoSeguro(dim, "random.chestopen", basePos, { volume: 1.0, pitch: 1.05 });
    sonidoSeguro(dim, "note.chime", basePos, { volume: 0.7, pitch: 1.25 });

    // Ráfaga principal justo cuando se levanta la tapa (tick 3 = 0.15s)
    system.runTimeout(() => {
      particulaSegura(dim, def.abrir, basePos);
    }, 3);
    // Partículas de ascenso mientras emerge la ruleta desde el cofre
    system.runTimeout(() => {
      particulaSegura(dim, def.subida, { x: basePos.x, y: basePos.y + 0.55, z: basePos.z });
    }, 5);
    system.runTimeout(() => {
      particulaSegura(dim, def.subida, { x: basePos.x, y: basePos.y + 0.85, z: basePos.z });
    }, 9);

    let ruleta = null;
    let premioEnt = null;

    function limpiarTodo() {
      posicionesActivas.delete(key);
      for (const e of [ruleta, premioEnt, cofre]) {
        if (e) entidadesActivas.delete(e.id);
        if (esValida(e)) {
          try { e.remove(); } catch {}
        }
      }
      try {
        const b = dim.getBlock(blkLoc);
        if (b && b.typeId === "cofre_ruleta:colision") {
          b.setType("minecraft:air");
        }
      } catch {}
    }

    function aplicarVentana(ent, arr, k) {
      ent.setProperty("cofre_ruleta:s0", arr[k + 4]);
      ent.setProperty("cofre_ruleta:s1", arr[k + 3]);
      ent.setProperty("cofre_ruleta:s2", arr[k + 2]);
      ent.setProperty("cofre_ruleta:s3", arr[k + 1]);
      ent.setProperty("cofre_ruleta:s4", arr[k]);
      ent.setProperty("cofre_ruleta:pulso", k % 4);
    }

    // 3. Emerge la ruleta desde el interior del cofre
    system.runTimeout(() => {
      if (!esValida(cofre)) {
        limpiarTodo();
        return;
      }
      try {
        ruleta = dim.spawnEntity("cofre_ruleta:ruleta", ruletaPos);
        entidadesActivas.add(ruleta.id);
        aplicarVentana(ruleta, cinta, 0);
        ruleta.setProperty("cofre_ruleta:fase", 0);
        sonidoSeguro(dim, "random.pop", ruletaPos, { volume: 0.8, pitch: 1.3 });
      } catch (e) {
        console.warn(`[CofreRuleta] No pude invocar la ruleta: ${e}`);
        limpiarTodo();
        return;
      }

      system.runTimeout(() => avanzarPaso(0), 6);
    }, 5);

    // 4. Giro de izquierda a derecha desacelerando
    function avanzarPaso(pasoIdx) {
      if (!esValida(ruleta) || !esValida(cofre)) {
        limpiarTodo();
        return;
      }

      const k = pasoIdx + 1;
      try {
        aplicarVentana(ruleta, cinta, k);
      } catch {}

      const progreso = pasoIdx / Math.max(1, totalPasos - 1);
      const pitch = 1.15 + progreso * 0.65;
      sonidoSeguro(dim, "note.hat", ruletaPos, { volume: 0.65, pitch });
      if (pasoIdx >= totalPasos - 6) {
        sonidoSeguro(dim, "random.click", ruletaPos, { volume: 0.45, pitch: 1.0 + progreso * 0.5 });
      }
      if (pasoIdx % 4 === 0) {
        particulaSegura(dim, def.subida, { x: basePos.x, y: basePos.y + 0.72, z: basePos.z });
      }

      if (k < totalPasos) {
        system.runTimeout(() => avanzarPaso(pasoIdx + 1), tiempos[pasoIdx]);
      } else {
        mostrarGanador();
      }
    }

    // 5. Resultado: ítem ganador + nombre con fondo transparente
    function mostrarGanador() {
      if (!esValida(ruleta) || !esValida(cofre)) {
        limpiarTodo();
        return;
      }

      try { ruleta.setProperty("cofre_ruleta:fase", 1); } catch {}
      sonidoSeguro(dim, "random.levelup", ruletaPos, { volume: 1.0, pitch: 1.15 });
      sonidoSeguro(dim, "note.bell", ruletaPos, { volume: 0.85, pitch: 1.5 });
      particulaSegura(dim, def.premio, ruletaPos);
      particulaSegura(dim, def.abrir, basePos);

      system.runTimeout(() => {
        if (esValida(ruleta)) {
          try { ruleta.setProperty("cofre_ruleta:fase", 2); } catch {}
        }

        system.runTimeout(() => {
          if (ruleta) entidadesActivas.delete(ruleta.id);
          if (esValida(ruleta)) {
            try { ruleta.remove(); } catch {}
            ruleta = null;
          }
          if (!esValida(cofre)) {
            limpiarTodo();
            return;
          }

          try {
            premioEnt = dim.spawnEntity("cofre_ruleta:premio", premioPos);
            entidadesActivas.add(premioEnt.id);
            premioEnt.setProperty("cofre_ruleta:item", ganadorIdx);
            premioEnt.setProperty("cofre_ruleta:salida", false);
            particulaSegura(dim, def.premio, premioPos);
            sonidoSeguro(dim, "random.orb", premioPos, { volume: 0.9, pitch: 1.35 });
          } catch (e) {
            console.warn(`[CofreRuleta] Error mostrando premio: ${e}`);
          }

          // Pulso suave del color del cofre mientras muestra el resultado antes de explotar
          system.runTimeout(() => {
            if (esValida(premioEnt)) particulaSegura(dim, def.subida, { x: basePos.x, y: basePos.y + 0.75, z: basePos.z });
          }, 22);

          system.runTimeout(() => iniciarExplosion(), 44);
        }, 6);
      }, 17);
    }

    // 6. Temblor y explosión del cofre + soltar ítem real
    function iniciarExplosion() {
      if (!esValida(cofre)) {
        limpiarTodo();
        return;
      }

      try { cofre.setProperty("cofre_ruleta:estado", 2); } catch {}
      sonidoSeguro(dim, "random.fuse", basePos, { volume: 1.0, pitch: 1.25 });
      particulaSegura(dim, def.subida, { x: basePos.x, y: basePos.y + 0.55, z: basePos.z });

      system.runTimeout(() => {
        if (esValida(premioEnt)) {
          try { premioEnt.setProperty("cofre_ruleta:salida", true); } catch {}
        }
      }, 8);

      system.runTimeout(() => {
        const expPos = { x: basePos.x, y: basePos.y + 0.55, z: basePos.z };
        sonidoSeguro(dim, "random.explode", expPos, { volume: 1.15, pitch: 1.05 });
        sonidoSeguro(dim, "firework.blast", expPos, { volume: 0.9, pitch: 1.1 });
        particulaSegura(dim, "minecraft:huge_explosion_emitter", expPos);
        particulaSegura(dim, def.explosion, expPos);
        particulaSegura(dim, def.premio, expPos);

        limpiarTodo();

        try {
          const stack = new ItemStack(itemGanador.id, itemGanador.amount);
          const drop = dim.spawnItem(stack, { x: basePos.x, y: basePos.y + 0.65, z: basePos.z });
          try { drop.applyImpulse({ x: 0, y: 0.28, z: 0 }); } catch {}
        } catch (e) {
          console.warn(`[CofreRuleta] No pude soltar el item ${itemGanador.id}: ${e}`);
        }
      }, 13);
    }
  });
}

// ── CUSTOM BLOCK COMPONENTS NATIVOS ──────────────────────────
// 1. `cofre_ruleta:interactivo`:
//    - onPlayerInteract: clic derecho abre el cofre limpiamente.
//    - onTick: suelta mini partículas brillantes del color del cofre mientras está cerrado.
// 2. `cofre_ruleta:colision_check`:
//    - onTick: si un bloque invisible de colisión quedó huérfano tras salir/entrar al mundo,
//      se borra automáticamente a aire (y limpia cualquier entidad huérfana en ese punto).
if (system.beforeEvents?.startup?.subscribe) {
  system.beforeEvents.startup.subscribe(({ blockComponentRegistry }) => {
    blockComponentRegistry.registerCustomComponent("cofre_ruleta:interactivo", {
      onPlayerInteract(ev) {
        const bloque = ev.block;
        const jugador = ev.player;
        if (!bloque || !COFRES_POR_ITEM[bloque.typeId]) return;
        if (jugador?.isSneaking) return;
        abrirBloqueCofre(bloque, jugador);
      },
      onTick(ev) {
        const bloque = ev.block;
        const def = COFRES_POR_ITEM[bloque?.typeId];
        if (!def) return;
        const dim = bloque.dimension;
        const loc = bloque.location;
        // Optimización: solo emitir partículas si hay un jugador a menos de 26 bloques
        let cerca = false;
        const cx = loc.x + 0.5, cy = loc.y + 0.5, cz = loc.z + 0.5;
        for (const p of world.getPlayers()) {
          if (p.dimension.id !== dim.id) continue;
          const dx = p.location.x - cx;
          const dy = p.location.y - cy;
          const dz = p.location.z - cz;
          if (dx * dx + dy * dy + dz * dz <= 676) { // 26^2
            cerca = true;
            break;
          }
        }
        if (!cerca) return;
        particulaSegura(dim, def.aura, { x: cx, y: loc.y + 0.15, z: cz });
      },
    });

    blockComponentRegistry.registerCustomComponent("cofre_ruleta:colision_check", {
      onTick(ev) {
        const bloque = ev.block;
        if (!bloque || bloque.typeId !== "cofre_ruleta:colision") return;
        const key = claveBloque(bloque.dimension.id, bloque.location);
        if (posicionesActivas.has(key)) return;
        // Bloque huérfano de una sesión anterior: limpiar a aire!
        try {
          bloque.setType("minecraft:air");
        } catch {}
      },
    });
  });
}

// ── VIGILANTE ANTI-HUÉRFANOS OPTIMIZADO ──────────────────────
// - Al arrancar el mundo (ticks 20 y 100): barrido completo en dimensiones cargadas.
// - En ejecución normal (cada 100 ticks = 5 s): solo inspecciona un radio de 48 bloques
//   alrededor de cada jugador conectado, evitando escanear dimensiones vacías.
const TIPOS_TEMPORALES = [
  "cofre_ruleta:cofre",
  "cofre_ruleta:ruleta",
  "cofre_ruleta:premio",
];

function limpiarEntidadHuerfana(dim, e) {
  if (!esValida(e) || entidadesActivas.has(e.id)) return;
  try {
    const bx = Math.floor(e.location.x);
    const by = Math.floor(e.location.y);
    const bz = Math.floor(e.location.z);
    for (let dy = -2; dy <= 0; dy++) {
      const b = dim.getBlock({ x: bx, y: by + dy, z: bz });
      if (b && b.typeId === "cofre_ruleta:colision") {
        const k = claveBloque(dim.id, b.location);
        if (!posicionesActivas.has(k)) b.setType("minecraft:air");
      }
    }
  } catch {}
  try {
    e.remove();
  } catch {}
}

function limpiarHuerfanosGlobal() {
  for (const dimId of ["overworld", "nether", "the_end"]) {
    let dim;
    try { dim = world.getDimension(dimId); } catch { continue; }
    for (const tipo of TIPOS_TEMPORALES) {
      let ents;
      try { ents = dim.getEntities({ type: tipo }); } catch { continue; }
      for (const e of ents) limpiarEntidadHuerfana(dim, e);
    }
  }
}

function limpiarHuerfanosCercaDeJugadores() {
  for (const p of world.getPlayers()) {
    const dim = p.dimension;
    for (const tipo of TIPOS_TEMPORALES) {
      let ents;
      try {
        ents = dim.getEntities({ type: tipo, location: p.location, maxDistance: 48 });
      } catch {
        continue;
      }
      for (const e of ents) limpiarEntidadHuerfana(dim, e);
    }
  }
}

system.runTimeout(limpiarHuerfanosGlobal, 20);
system.runTimeout(limpiarHuerfanosGlobal, 100);
system.runInterval(limpiarHuerfanosCercaDeJugadores, 100);

// Limpiar mapa de debounce cuando sale un jugador (cero fugas de memoria)
suscribir("playerLeave", (ev) => {
  if (ev?.playerId) ultimoClicJugador.delete(ev.playerId);
});

// Respaldo adicional por afterEvents (protegido por debounce `ultimoClicJugador` + `posicionesActivas`
// para que jamás se dispare dos veces)
suscribir(["playerInteractWithBlock", "itemUseOn"], (ev) => {
  const bloque = ev.block;
  const jugador = ev.player ?? ev.source;
  if (!bloque || !COFRES_POR_ITEM[bloque.typeId]) return;
  if (jugador?.isSneaking) return;
  abrirBloqueCofre(bloque, jugador);
});

// ── COMANDO: IR A LA ESTRUCTURA MÁS CERCANA ──────────────────
// Funciona con: /scriptevent cofre_ruleta:ir
// Usa el comando nativo `locate structure cofre_ruleta:arena` para obtener las coordenadas exactas
// y teletransporta al jugador de forma segura sobre la superficie de la arena!
function irAEstructuraMasCercana(jugador) {
  if (!jugador || jugador.typeId !== "minecraft:player") return;
  const dim = jugador.dimension;

  jugador.sendMessage("§f[§bCofre Ruleta§f] §eBuscando la estructura más cercana...");

  // Ejecutar locate structure desde el jugador para capturar coordenadas en la respuesta o vía chat
  try {
    // En Bedrock 1.21+, dimension.runCommandAsync / runCommand devuelve CommandResult o lanza error
    const res = jugador.runCommand("locate structure cofre_ruleta:arena");
    // Si Bedrock soporta extraer coordenadas del statusMessage o mensaje:
    const msg = String(res?.statusMessage ?? res?.message ?? "");
    const match = msg.match(/(-?\d+)\s*,\s*(?:~|-?\d+)\s*,\s*(-?\d+)/);
    if (match) {
      const tx = parseInt(match[1], 10);
      const tz = parseInt(match[2], 10);
      teletransportarSeguro(jugador, tx, tz);
      return;
    }
    // Si locate tuvo éxito pero no expuso el texto al script, le mostramos la salida nativa en pantalla:
    jugador.sendMessage("§f[§bCofre Ruleta§f] §aEstructura localizada. Usa las coordenadas mostradas o escribe §f/locate structure cofre_ruleta:arena§a.");
  } catch (e) {
    jugador.sendMessage(`§f[§bCofre Ruleta§f] §cNo se encontró una estructura cercana en esta dimensión (${e?.message ?? "prueba en Overworld en un mundo nuevo o chunks nuevos"}).`);
  }
}

function teletransportarSeguro(jugador, tx, tz) {
  const dim = jugador.dimension;
  // Primero teletransportar alto con caída lenta/segura para cargar el chunk y bajar exactamente a la entrada
  try {
    jugador.teleport({ x: tx + 7.5, y: 160, z: tz + 1.5 });
  } catch {}

  let intentos = 0;
  const check = () => {
    intentos++;
    if (!esValida(jugador)) return;
    try {
      const top = dim.getTopmostBlock({ x: tx + 7, z: tz + 1 });
      if (top) {
        jugador.teleport({ x: tx + 7.5, y: top.location.y + 1.2, z: tz + 1.5 });
        jugador.sendMessage(`§f[§bCofre Ruleta§f] §a¡Llegaste a la estructura en §f${tx}, ${top.location.y + 1}, ${tz}§a!`);
        sonidoSeguro(dim, "mob.endermen.portal", jugador.location, { volume: 0.8, pitch: 1.15 });
        return;
      }
    } catch {}
    if (intentos < 25) {
      system.runTimeout(check, 4);
    }
  };
  system.runTimeout(check, 6);
}

// ── COMANDOS POR /scriptevent ────────────────────────────────
//  1) /scriptevent cofre_ruleta:dar          -> te da los 5 cofres 3D
//  2) /scriptevent cofre_ruleta:ir           -> localiza y te lleva a la estructura más cercana
//  3) /scriptevent cofre_ruleta:arena [tipo] -> coloca una estructura frente a ti (madera/hierro/oro/diamante/amatista o random)
system.afterEvents?.scriptEventReceive?.subscribe((ev) => {
  const player = ev.sourceEntity;
  if (!player || player.typeId !== "minecraft:player") return;

  if (ev.id === "cofre_ruleta:dar") {
    system.run(() => {
      const inv = player.getComponent("minecraft:inventory")?.container;
      if (!inv) return;
      for (const blkId of Object.keys(COFRES_POR_ITEM)) {
        inv.addItem(new ItemStack(blkId, 4));
      }
      player.sendMessage("§f[§bCofre Ruleta§f] §a¡Recibiste los 5 cofres 3D!");
    });
    return;
  }

  if (ev.id === "cofre_ruleta:ir") {
    system.run(() => irAEstructuraMasCercana(player));
    return;
  }

  if (ev.id === "cofre_ruleta:arena") {
    const tipos = ["madera", "hierro", "oro", "diamante", "amatista"];
    const alias = { obsidiana: "amatista", netherita: "amatista", ender: "amatista" };
    const rawPedido = (ev.message ?? "").trim().toLowerCase();
    const pedido = alias[rawPedido] ?? rawPedido;
    const elegido = tipos.includes(pedido)
      ? pedido
      : tipos[Math.floor(Math.random() * tipos.length)];

    system.run(() => {
      try {
        const px = Math.floor(player.location.x) - 8;
        const py = Math.floor(player.location.y) - 1;
        const pz = Math.floor(player.location.z) + 4;
        player.dimension.runCommand(`structure load cofre_ruleta:arena_${elegido} ${px} ${py} ${pz}`);
        player.sendMessage(`§f[§bCofre Ruleta§f] §aArena temática de §e${elegido} §agenerada frente a ti.`);
      } catch (e) {
        player.sendMessage(`§f[§bCofre Ruleta§f] §cError al cargar la arena: ${e}`);
      }
    });
  }
});

system.run(() => {
  console.warn("[CofreRuleta v2] Bloques 3D solidos + 5 estructuras tematicas Jigsaw listos.");
});
