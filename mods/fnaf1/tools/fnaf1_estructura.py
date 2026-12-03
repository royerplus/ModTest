"""
Genera la estructura completa de Freddy Fazbear's Pizza (Fase 1 jugable) en NBT binario:
  `BP/structures/fnaf1/pizzeria.mcstructure`  (Tamaño: 27 x 7 x 25 bloques)

Distribución fiel al mapa original de FNAF 1 (Norte = -Z hacia el escenario, Sur = +Z hacia tu espalda):
  - Z = 1..9,   X = 1..25  -> COMEDOR PRINCIPAL (CAM 1B) con mesas con manteles blancos, sillas,
                              SHOW STAGE al Norte-Centro (CAM 1A, tarima elevada con cortinas moradas y focos)
                              y PIRATE COVE al Oeste (CAM 1C, cortina morada estrellada + cartel).
  - Z = 10..21, X = 3..6   -> PASILLO OESTE (CAM 2A arriba / CAM 2B esquina junto a tu puerta izquierda)
                              con pósters y cables en el techo.
  - Z = 10..21, X = 20..23 -> PASILLO ESTE (CAM 4A arriba / CAM 4B esquina junto a tu puerta derecha).
  - Z = 16..22, X = 8..18  -> LA OFICINA DEL GUARDIA (frente mirando al Norte -Z):
      * Piso ajedrezado blanco/negro (`fnaf1:piso_ajedrez`), paredes con franja roja + ajedrezado (`fnaf1:pared_pizzeria`).
      * Puerta Izquierda en X=7, Z=19 (entidad `fnaf1:puerta` animada) + Panel de Botones en X=8, Y=2, Z=18 + Ventana a X=7, Z=17..18!
      * Puerta Derecha  en X=19, Z=19 (entidad `fnaf1:puerta` animada) + Panel de Botones en X=18, Y=2, Z=18 + Ventana a X=19, Z=17..18!
      * Escritorio del guardia frente a ti (X=11..15, Z=17, Y=1) con:
          - Monitor CRT funcional (`fnaf1:monitor`) en (12, 2, 17)
          - Ventilador giratorio (`fnaf1:ventilador`, spawneado por el script) en (13.5, 2, 17.5)
          - Carl el Cupcake (`fnaf1:cupcake`) en (14, 2, 17)
          - Teléfono de oficina (`fnaf1:telefono`) en (15, 2, 17)
          - Pila de monitores/decoración en (11, 2, 17)
      * Póster "CELEBRATE!" (`fnaf1:poster_celebrate`) en la pared frontal (13, 3, 16) -> ¡nariz clickeable *BOOP*!
      * Iluminación atmosférica tenue (luz suave sobre el escritorio + pasillos oscuros que se iluminan con parpadeo al pulsar el botón de LUZ!).

También escribe `BP/scripts/mapa_coords.js` con las coordenadas relativas exactas de las 2 puertas,
2 paneles de botones, 2 luces de pasillo, ventilador, spawn del jugador y las 6 cámaras de seguridad!
"""

import os
import json
import struct

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(BASE, "mod-fnaf1", "BP")
BLOCK_VERSION = 18168865


class NBTWriter:
    def __init__(self): self.buf = bytearray()
    def byte(self, v):   self.buf.extend(struct.pack("<b", v))
    def short(self, v):  self.buf.extend(struct.pack("<h", v))
    def int(self, v):    self.buf.extend(struct.pack("<i", v))
    def string(self, s):
        b = s.encode("utf-8")
        self.buf.extend(struct.pack("<H", len(b)))
        self.buf.extend(b)
    def tag_header(self, t, name): self.byte(t); self.string(name)
    def write_value(self, t, val):
        if t == 1: self.byte(val)
        elif t == 2: self.short(val)
        elif t == 3: self.int(val)
        elif t == 8: self.string(val)
        elif t == 9:
            et, items = val
            self.byte(et); self.int(len(items))
            for it in items: self.write_value(et, it)
        elif t == 10:
            for k, (kt, kv) in val.items():
                self.tag_header(kt, k); self.write_value(kt, kv)
            self.byte(0)
        else:
            raise ValueError(t)


def state_nbt(v):
    if isinstance(v, bool): return (1, 1 if v else 0)
    if isinstance(v, int):  return (3, v)
    if isinstance(v, str):  return (8, v)
    raise ValueError(v)


def write_mcstructure(path, sx, sy, sz, grid):
    pal_map = {}
    pal_list = []
    def idx_of(spec):
        name, states = spec
        key = (name, tuple(sorted(states.items())))
        if key not in pal_map:
            pal_map[key] = len(pal_list)
            pal_list.append((name, states))
        return pal_map[key]

    l0, l1 = [], []
    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                spec = grid.get((x, y, z))
                l0.append(-1 if spec is None else idx_of(spec))
                l1.append(-1)

    nbt_pal = [
        {"name": (8, nm), "states": (10, {sk: state_nbt(sv) for sk, sv in st.items()}), "version": (3, BLOCK_VERSION)}
        for nm, st in pal_list
    ]
    root = {
        "format_version": (3, 1),
        "size": (9, (3, [sx, sy, sz])),
        "structure": (10, {
            "block_indices": (9, (9, [(3, l0), (3, l1)])),
            "entities": (9, (10, [])),
            "palette": (10, {"default": (10, {"block_palette": (9, (10, nbt_pal)), "block_position_data": (10, {})})})
        }),
        "structure_world_origin": (9, (3, [0, 0, 0])),
    }
    w = NBTWriter()
    w.tag_header(10, "")
    w.write_value(10, root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(bytes(w.buf))
    return len(w.buf)


def build_pizzeria():
    SX, SY, SZ = 27, 7, 25
    g = {}

    AIR         = ("minecraft:air", {})
    FLOOR       = ("fnaf1:piso_ajedrez", {})
    WALL_MID    = ("fnaf1:pared_pizzeria", {})
    WALL_DARK   = ("fnaf1:pared_oscura", {})
    CEIL        = ("minecraft:polished_deepslate", {})
    ROOF        = ("minecraft:deepslate_tiles", {})
    GLASS       = ("minecraft:tinted_glass", {})
    IRON_BARS   = ("minecraft:iron_bars", {})
    DESK_TOP    = ("minecraft:dark_oak_slab", {"minecraft:vertical_half": "top"})
    DESK_LEG    = ("minecraft:dark_oak_fence", {})
    CHAIR_STAIR = ("minecraft:polished_blackstone_stairs", {"weirdo_direction": 3, "upside_down_bit": False})
    STAGE_WOOD  = ("minecraft:spruce_planks", {})
    STAGE_SLAB  = ("minecraft:spruce_slab", {"minecraft:vertical_half": "bottom"})
    CURTAIN     = ("minecraft:purple_wool", {})
    CURTAIN_ALT = ("minecraft:magenta_wool", {})
    RED_CARPET  = ("minecraft:red_carpet", {})
    TABLE_TOP   = ("minecraft:white_carpet", {})
    TABLE_POST  = ("minecraft:oak_fence", {})
    SEAT        = ("minecraft:red_wool", {})
    DIM_LIGHT   = ("minecraft:light_block_7", {})
    OFFICE_LAMP = ("minecraft:light_block_9", {})
    STAGE_LAMP  = ("minecraft:light_block_11", {})
    LANTERN     = ("minecraft:lantern", {"hanging": True})
    CHAIN       = ("minecraft:chain", {"pillar_axis": "y"})

    def fill(x0, y0, z0, x1, y1, z1, blk):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    g[(x, y, z)] = blk

    def hollow_room(x0, z0, x1, z1, wall_h=5):
        # Piso en y=0, interior aire y=1..wall_h-1, techo y=wall_h, techo ext y=wall_h+1
        fill(x0, 0, z0, x1, 0, z1, FLOOR)
        fill(x0, 1, z0, x1, wall_h - 1, z1, AIR)
        fill(x0, wall_h, z0, x1, wall_h, z1, CEIL)
        fill(x0, wall_h + 1, z0, x1, wall_h + 1, z1, ROOF)
        # Muros perimetrales
        for x in range(x0, x1 + 1):
            for z in (z0, z1):
                g[(x, 1, z)] = WALL_DARK
                g[(x, 2, z)] = WALL_MID
                g[(x, 3, z)] = WALL_DARK
                g[(x, 4, z)] = WALL_DARK
        for z in range(z0, z1 + 1):
            for x in (x0, x1):
                g[(x, 1, z)] = WALL_DARK
                g[(x, 2, z)] = WALL_MID
                g[(x, 3, z)] = WALL_DARK
                g[(x, 4, z)] = WALL_DARK

    # 1. Bloque sólido base envolvente oscuro para bloquear 100% la luz solar (atmósfera nocturna de terror!)
    fill(0, 0, 0, SX - 1, SY - 1, SZ - 1, WALL_DARK)

    # 2. COMEDOR PRINCIPAL + SHOW STAGE + PIRATE COVE (X=1..25, Z=1..10)
    hollow_room(1, 1, 25, 10, wall_h=5)

    # SHOW STAGE (Norte-Centro: X=9..17, Z=1..4)
    fill(9, 1, 2, 17, 1, 4, STAGE_WOOD)
    for x in range(9, 18):
        g[(x, 1, 5)] = STAGE_SLAB
    # Cortinas moradas en el fondo y laterales del escenario
    for y in range(2, 5):
        for x in range(9, 18):
            g[(x, y, 1)] = CURTAIN if x % 2 == 0 else CURTAIN_ALT
        g[(9, y, 2)] = CURTAIN
        g[(17, y, 2)] = CURTAIN
    # Foco cálido del escenario
    g[(13, 4, 3)] = STAGE_LAMP
    g[(10, 4, 4)] = LANTERN
    g[(16, 4, 4)] = LANTERN

    # PIRATE COVE (Oeste del comedor: X=2..5, Z=4..8)
    fill(2, 1, 4, 4, 1, 8, STAGE_WOOD)
    for y in range(2, 5):
        g[(5, y, 4)] = CURTAIN
        g[(5, y, 5)] = CURTAIN_ALT
        g[(5, y, 7)] = CURTAIN_ALT
        g[(5, y, 8)] = CURTAIN
        g[(5, 4, 6)] = CURTAIN  # abertura central de la cortina de Foxy!
    g[(3, 4, 6)] = DIM_LIGHT

    # Mesas de fiesta en el comedor (2 filas con manteles blancos + sillas rojas)
    for tx_start in (9, 16):
        for tz in (7, 9):
            for tx in range(tx_start, tx_start + 3):
                g[(tx, 1, tz)] = TABLE_POST
                g[(tx, 2, tz)] = TABLE_TOP
            g[(tx_start - 1, 1, tz)] = SEAT
            g[(tx_start + 3, 1, tz)] = SEAT
    # Luz tenue en comedor
    g[(13, 4, 8)] = DIM_LIGHT
    g[(21, 4, 6)] = DIM_LIGHT

    # 3. PASILLO OESTE (X=3..6, Z=10..22) y PASILLO ESTE (X=20..23, Z=10..22)
    hollow_room(3, 10, 6, 22, wall_h=5)
    hollow_room(20, 10, 23, 22, wall_h=5)
    # Conectar pasillos con el comedor (abrir muro en Z=10)
    fill(4, 1, 10, 5, 3, 10, AIR)
    fill(21, 1, 10, 22, 3, 10, AIR)
    # Pasillos muy oscuros (luz mínima solo al fondo norte para suspenso!)
    g[(4, 4, 12)] = ("minecraft:light_block_5", {})
    g[(22, 4, 12)] = ("minecraft:light_block_5", {})
    # Cables/cadenas decorativas colgando del techo en pasillos
    g[(4, 4, 15)] = CHAIN
    g[(22, 4, 16)] = CHAIN
    # Pósters en pasillos
    g[(3, 2, 14)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "east"})
    g[(23, 2, 15)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "west"})

    # 4. LA OFICINA DEL GUARDIA (X=7..19, Z=15..22 — interior útil X=8..18, Z=16..21)
    hollow_room(7, 15, 19, 22, wall_h=5)

    # Abrir VANOS DE PUERTAS (Izquierda X=7, Z=19 y Derecha X=19, Z=19, altura y=1..2)
    # Nota: el pasillo Oeste está en X=4..5 (pared en X=6 y pared de oficina en X=7).
    # Conectamos X=6..7 en Z=19 (puerta izquierda) y X=19..20 en Z=19 (puerta derecha)!
    fill(6, 1, 19, 7, 2, 19, AIR)
    fill(19, 1, 19, 20, 2, 19, AIR)
    # Dintel metálico superior sobre las puertas (esconde la hoja cuando sube!)
    g[(7, 3, 19)] = ("minecraft:polished_deepslate", {})
    g[(19, 3, 19)] = ("minecraft:polished_deepslate", {})
    g[(6, 3, 19)] = ("minecraft:polished_deepslate", {})
    g[(20, 3, 19)] = ("minecraft:polished_deepslate", {})

    # VENTANAS LATERALES DE LA OFICINA (para ver si hay alguien en el pasillo al encender la LUZ!)
    # Izquierda: X=6..7, Z=17, Y=2 (cristal)
    g[(7, 2, 17)] = GLASS
    g[(6, 2, 17)] = AIR
    g[(7, 3, 17)] = IRON_BARS
    # Derecha: X=19..20, Z=17, Y=2 (cristal)
    g[(19, 2, 17)] = GLASS
    g[(20, 2, 17)] = AIR
    g[(19, 3, 17)] = IRON_BARS

    # PANELES DE BOTONES (PUERTA + LUZ) pegados al marco interior de cada puerta!
    # Panel Izquierdo: en (8, 2, 18) mirando hacia el Este (hacia el jugador en la oficina)
    g[(8, 2, 18)] = ("fnaf1:panel_botones", {"minecraft:cardinal_direction": "east", "fnaf1:puerta": 0, "fnaf1:luz": 0})
    # Panel Derecho: en (18, 2, 18) mirando hacia el Oeste (hacia el jugador)
    g[(18, 2, 18)] = ("fnaf1:panel_botones", {"minecraft:cardinal_direction": "west", "fnaf1:puerta": 0, "fnaf1:luz": 0})

    # ESCRITORIO DEL GUARDIA frente a ti (X=11..15, Z=16, Y=1)
    g[(11, 1, 16)] = DESK_LEG
    g[(12, 1, 16)] = DESK_TOP
    g[(13, 1, 16)] = DESK_TOP
    g[(14, 1, 16)] = DESK_TOP
    g[(15, 1, 16)] = DESK_LEG
    # Props interactivos encima del escritorio (Y=2, Z=16) mirando hacia el Sur (+Z, hacia el guardia!)
    g[(11, 2, 16)] = ("fnaf1:monitor", {"minecraft:cardinal_direction": "south"})  # Monitor secundario izq
    g[(12, 2, 16)] = ("fnaf1:monitor", {"minecraft:cardinal_direction": "south"})  # Monitor principal cámaras
    # (13, 2, 16) queda libre para el VENTILADOR 3D animado (`fnaf1:ventilador`)!
    g[(14, 2, 16)] = ("fnaf1:cupcake", {"minecraft:cardinal_direction": "south"})  # Carl el Cupcake!
    g[(15, 2, 16)] = ("fnaf1:telefono", {"minecraft:cardinal_direction": "south"}) # Teléfono retro!

    # Silla del guardia frente al escritorio + alfombra roja sutil
    g[(13, 1, 18)] = CHAIR_STAIR
    for rx in range(11, 16):
        g[(rx, 1, 19)] = RED_CARPET

    # PÓSTER "CELEBRATE!" en la pared frontal arriba del escritorio (X=13, Y=3, Z=16 -> pegado a pared Z=15 mirando al Sur)
    g[(13, 3, 16)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "south"})
    # Decoración lateral en pared trasera (Z=21)
    g[(10, 3, 21)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "north"})
    g[(16, 3, 21)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "north"})

    # Lámpara de techo de la oficina (luz atmosférica cálida controlada en apagón!)
    g[(13, 4, 17)] = CHAIN
    g[(13, 3, 17)] = LANTERN
    g[(13, 4, 18)] = OFFICE_LAMP

    # 5. CÁMARAS DE SEGURIDAD DE TECHO 3D EN LAS 6 SALAS
    g[(13, 4, 5)]  = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "north"}) # CAM 1A mirando al Show Stage
    g[(23, 4, 9)]  = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "west"})  # CAM 1B mirando Comedor
    g[(7, 4, 6)]   = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "west"})  # CAM 1C mirando Pirate Cove
    g[(5, 4, 11)]  = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "south"}) # CAM 2A Pasillo Oeste
    g[(4, 4, 21)]  = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "north"}) # CAM 2B Esquina Oeste
    g[(21, 4, 11)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "south"}) # CAM 4A Pasillo Este

    out_path = os.path.join(BP, "structures", "fnaf1", "pizzeria.mcstructure")
    nbytes = write_mcstructure(out_path, SX, SY, SZ, g)
    print(f"OK: {out_path} ({nbytes} bytes, {SX}x{SY}x{SZ})")

    # Guardar archivo JS con todas las coordenadas relativas exactas para main.js!
    coords_js = """// Coordenadas relativas exactas dentro de `fnaf1:pizzeria` (27x7x25).
export const MAPA_FNAF1 = {
  size: { x: 27, y: 7, z: 25 },
  spawnJugador: { x: 13.5, y: 1.0, z: 18.8, yaw: 180, pitch: 5 },
  ventilador:   { x: 13.5, y: 2.0, z: 16.5, dir: 0 }, // 0 = mirando al Sur (+Z, hacia el guardia)
  luzOficina:   { x: 13, y: 4, z: 18 },
  lamparaOficina: { x: 13, y: 3, z: 17 },
  puertas: {
    izq: {
      entidad:  { x: 7.5, y: 1.0, z: 19.5, dir: 3 }, // dir=3 (east) -> hoja paralela al eje Z cubriendo el vano X=7
      colision: [
        { x: 7, y: 1, z: 19 },
        { x: 7, y: 2, z: 19 },
      ],
      panel: { x: 8, y: 2, z: 18 },
      luzPasillo: [
        { x: 5, y: 2, z: 19 },
        { x: 5, y: 2, z: 17 },
      ],
    },
    der: {
      entidad:  { x: 19.5, y: 1.0, z: 19.5, dir: 1 }, // dir=1 (west) -> hoja paralela al eje Z cubriendo el vano X=19
      colision: [
        { x: 19, y: 1, z: 19 },
        { x: 19, y: 2, z: 19 },
      ],
      panel: { x: 18, y: 2, z: 18 },
      luzPasillo: [
        { x: 21, y: 2, z: 19 },
        { x: 21, y: 2, z: 17 },
      ],
    },
  },
  camaras: [
    { id: "CAM 1A", nombre: "Show Stage",       pos: { x: 13.5, y: 4.1, z: 5.8 },  yaw: 180, pitch: 18, pan: 24 },
    { id: "CAM 1B", nombre: "Comedor Principal",pos: { x: 22.8, y: 4.1, z: 8.8 },  yaw: 118, pitch: 20, pan: 26 },
    { id: "CAM 1C", nombre: "Pirate Cove",      pos: { x: 7.6,  y: 4.1, z: 6.5 },  yaw: 90,  pitch: 18, pan: 20 },
    { id: "CAM 2A", nombre: "Pasillo Oeste",    pos: { x: 5.0,  y: 4.1, z: 11.4 }, yaw: 0,   pitch: 16, pan: 14 },
    { id: "CAM 2B", nombre: "Esquina Oeste",    pos: { x: 4.8,  y: 4.1, z: 20.8 }, yaw: 180, pitch: 18, pan: 18 },
    { id: "CAM 4A", nombre: "Pasillo Este",     pos: { x: 21.8, y: 4.1, z: 11.4 }, yaw: 0,   pitch: 16, pan: 14 },
  ],
};
"""
    with open(os.path.join(BP, "scripts", "mapa_coords.js"), "w", encoding="utf-8") as f:
        f.write(coords_js)
    print("OK: mapa_coords.js generado.")


if __name__ == "__main__":
    build_pizzeria()
