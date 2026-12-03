"""
Generador v4: LA PIZZERÍA COMPLETA, FIEL Y TENEBROSA DE FNAF 1 (55 x 8 x 54 bloques)
Archivo: `BP/structures/fnaf1/pizzeria.mcstructure` + `BP/scripts/mapa_coords.js`

Mejoras clave v4:
  1. PLANO FIEL AL ORIGINAL DE FNAF 1:
     - Pirate Cove reubicada en su propio nicho hondo al Oeste medio del Comedor (Z=14..21),
       ¡LEJOS de la oficina (Z=41..51)! con cortina 3D ANIMADA `fnaf1:cortina_pirate` (4 fases)
       y cartel interactivo `fnaf1:cartel_pirate` ("SORRY! OUT OF ORDER" <-> "IT'S ME").
     - Pasillo Oeste (CAM 2A/2B) y Pasillo Este (CAM 4A/4B) largos y tenebrosos (24 bloques de largo!).
     - Corredor real de Baños (CAM 7) con placas MEN/WOMEN y puertas; corredor hacia la Cocina (CAM 6).
  2. CORTINAS DE TERCIOPELO CON ESTRELLAS (`fnaf1:cortina_estrellas`) en Show Stage y Pirate Cove.
  3. HABITACIONES EXTRA DETALLADAS (nada plano!):
     - Backstage (CAM 5): cabezas de repuesto de Freddy, Bonnie y Endoesqueleto (`fnaf1:cabeza_repuesto`),
       tablero eléctrico (`fnaf1:caja_electrica`) y cables colgantes (`fnaf1:cables_techo`).
     - Supply Closet (CAM 3): cubeta + trapeador (`fnaf1:cubeta_trapeador`), tablero eléctrico, cables y barriles.
     - Baños (CAM 7): corredor con placas `fnaf1:letrero_banos` (MEN/WOMEN), cubeta, espejos y lavabos.
     - Cocina (CAM 6): pilas de cajas de pizza (`fnaf1:cajas_pizza`), pizza comestible, hornos y refrigerador.
     - Pasillos 2A/2B/4A/4B: cables colgantes, tableros eléctricos, cajas de pizza, dibujos y reglas.
  4. OSCURIDAD REAL DE TERROR:
     - Estructura inicia YA en modo oscuro (pasillos = 0, comedor = 1, oficina = 3) junto con niebla
       `fnaf1:horror_fog` en el script -> el botón LIGHT hace un contraste brutal!
"""

import os
import json
import struct
import zlib

BASE = r"c:\Users\PC\Downloads\royerdos"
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


def construir_grid():
    """Devuelve (grid, luces_ambiente) de la pizzería completa (usado también por el previsualizador)."""
    SX, SY, SZ = 55, 8, 54
    g = {}

    AIR         = ("minecraft:air", {})
    FLOOR       = ("fnaf1:piso_ajedrez", {})
    FLOOR_BATH  = ("minecraft:polished_diorite", {})
    FLOOR_BACK  = ("minecraft:polished_andesite", {})
    FLOOR_KITCH = ("minecraft:smooth_stone", {})
    WALL_BASE   = ("fnaf1:zocalo_pizzeria", {})
    WALL_MID    = ("fnaf1:pared_pizzeria", {})
    WALL_DARK   = ("fnaf1:pared_oscura", {})
    CEIL_PIZZ   = ("fnaf1:techo_pizzeria", {})
    CEIL        = ("minecraft:polished_deepslate", {})
    ROOF        = ("minecraft:deepslate_tiles", {})
    GLASS       = ("minecraft:glass", {})
    STEEL       = ("minecraft:polished_deepslate", {})
    DESK_TOP    = ("minecraft:dark_oak_slab", {"minecraft:vertical_half": "top"})
    DESK_LEG    = ("minecraft:dark_oak_fence", {})
    WOOD_DARK   = ("minecraft:dark_oak_planks", {})
    STAGE_WOOD  = ("minecraft:spruce_planks", {})
    STAGE_SLAB  = ("minecraft:spruce_slab", {"minecraft:vertical_half": "bottom"})
    CURTAIN     = ("fnaf1:cortina_estrellas", {})
    MESA        = ("fnaf1:mesa_fiesta", {})
    CARPET_RED  = ("minecraft:red_carpet", {})
    CHAIN       = ("minecraft:chain", {"pillar_axis": "y"})
    CABLES      = ("fnaf1:cables_techo", {})
    BARREL      = ("minecraft:barrel", {"facing_direction": 1, "open_bit": False})
    CAULDRON    = ("minecraft:cauldron", {})
    ANVIL       = ("minecraft:anvil", {})
    HOPPER      = ("minecraft:hopper", {"facing_direction": 0, "toggle_bit": False})
    FURNACE     = ("minecraft:blast_furnace", {"minecraft:cardinal_direction": "west"})
    SMOKER      = ("minecraft:smoker", {"minecraft:cardinal_direction": "west"})
    IRON_BLK    = ("minecraft:iron_block", {})
    IRON_BARS   = ("minecraft:iron_bars", {})
    QUARTZ      = ("minecraft:quartz_block", {})
    SLAB_SMOOTH = ("minecraft:smooth_stone_slab", {"minecraft:vertical_half": "top"})
    TRAP_IRON   = ("minecraft:iron_trapdoor", {"direction": 0, "open_bit": False, "upside_down_bit": False})
    TRAP_LAMP   = ("minecraft:iron_trapdoor", {"direction": 0, "open_bit": False, "upside_down_bit": True})
    STAR        = ("fnaf1:estrella_techo", {})

    def fill(x0, y0, z0, x1, y1, z1, blk):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    g[(x, y, z)] = blk

    def room(x0, z0, x1, z1, floor_blk=FLOOR, wall_h=6):
        fill(x0, 0, z0, x1, 0, z1, floor_blk)
        fill(x0, 1, z0, x1, wall_h - 1, z1, AIR)
        fill(x0, wall_h, z0, x1, wall_h, z1, CEIL)
        fill(x0, wall_h + 1, z0, x1, wall_h + 1, z1, ROOF)
        for x in range(x0, x1 + 1):
            for z in (z0, z1):
                g[(x, 1, z)] = WALL_DARK
                g[(x, 2, z)] = WALL_MID
                for y in range(3, wall_h):
                    g[(x, y, z)] = WALL_DARK
        for z in range(z0, z1 + 1):
            for x in (x0, x1):
                g[(x, 1, z)] = WALL_DARK
                g[(x, 2, z)] = WALL_MID
                for y in range(3, wall_h):
                    g[(x, y, z)] = WALL_DARK

    def room_pizzeria(x0, z0, x1, z1, floor_blk=FLOOR, wall_h=6):
        fill(x0, 0, z0, x1, 0, z1, floor_blk)
        fill(x0, 1, z0, x1, wall_h - 1, z1, AIR)
        fill(x0, wall_h, z0, x1, wall_h, z1, CEIL_PIZZ)
        fill(x0, wall_h + 1, z0, x1, wall_h + 1, z1, ROOF)
        for x in range(x0, x1 + 1):
            for z in (z0, z1):
                g[(x, 1, z)] = WALL_BASE
                g[(x, 2, z)] = WALL_MID
                for y in range(3, wall_h):
                    g[(x, y, z)] = WALL_DARK
        for z in range(z0, z1 + 1):
            for x in (x0, x1):
                g[(x, 1, z)] = WALL_BASE
                g[(x, 2, z)] = WALL_MID
                for y in range(3, wall_h):
                    g[(x, y, z)] = WALL_DARK

    # Envolvente sólida oscura
    fill(0, 0, 0, SX - 1, SY - 1, SZ - 1, WALL_DARK)

    luces_ambiente = []
    def add_light(x, y, z, dia, noche):
        luces_ambiente.append({"x": x, "y": y, "z": z, "dia": dia, "noche": noche})
        g[(x, y, z)] = (f"minecraft:light_block_{noche}", {}) if noche > 0 else AIR

    # 1. GRAN COMEDOR PRINCIPAL AMPLIO (X=12..42, Z=1..27) — CAM 1B
    room_pizzeria(12, 1, 42, 27, FLOOR, wall_h=6)
    for cx in (18, 36):
        for cz in (13, 21):
            g[(cx, 1, cz)] = WALL_BASE
            g[(cx, 2, cz)] = WALL_MID
            g[(cx, 3, cz)] = WALL_DARK
            g[(cx, 4, cz)] = WALL_DARK
            g[(cx, 5, cz)] = WALL_DARK
            g[(cx, 3, cz - 1)] = ("fnaf1:aplique_pared", {"minecraft:cardinal_direction": "north"})
            g[(cx, 3, cz + 1)] = ("fnaf1:aplique_pared", {"minecraft:cardinal_direction": "south"})

    for mx0 in (21, 30):
        for mz in (14, 18, 22):
            for mx in range(mx0, mx0 + 4):
                g[(mx, 1, mz)] = MESA
            g[(mx0 + 1, 2, mz)] = ("fnaf1:pizza_mesa", {"minecraft:cardinal_direction": "south", "fnaf1:porciones": 0})
            g[(mx0 + 2, 2, mz)] = ("fnaf1:pizza_mesa", {"minecraft:cardinal_direction": "north", "fnaf1:porciones": 0})
            if mz == 18 and mx0 == 21:
                g[(mx0, 2, mz)] = ("fnaf1:cupcake", {"minecraft:cardinal_direction": "south"})
            if mz == 22 and mx0 == 30:
                g[(mx0 + 3, 2, mz)] = ("fnaf1:cajas_pizza", {"minecraft:cardinal_direction": "west"})
            for mx in (mx0, mx0 + 2, mx0 + 3):
                g[(mx, 1, mz - 1)] = ("fnaf1:silla_fiesta", {"minecraft:cardinal_direction": "south"})
                g[(mx, 1, mz + 1)] = ("fnaf1:silla_fiesta", {"minecraft:cardinal_direction": "north"})

    for cz in range(20, 25):
        g[(40, 1, cz)] = WOOD_DARK
        g[(41, 1, cz)] = WOOD_DARK
    g[(40, 2, 21)] = ("fnaf1:cajas_pizza", {"minecraft:cardinal_direction": "west"})
    g[(40, 2, 23)] = ("fnaf1:pizza_mesa",  {"minecraft:cardinal_direction": "west", "fnaf1:porciones": 0})
    g[(41, 2, 22)] = ("fnaf1:cupcake",     {"minecraft:cardinal_direction": "west"})

    for bx in range(20, 35, 2):
        g[(bx, 5, 11)] = ("fnaf1:banderines", {"minecraft:cardinal_direction": "south"})
        g[(bx, 5, 16)] = ("fnaf1:banderines", {"minecraft:cardinal_direction": "south"})
        g[(bx, 5, 20)] = ("fnaf1:banderines", {"minecraft:cardinal_direction": "south"})
    for sx, sz in [(22, 9), (27, 9), (32, 9), (24, 16), (30, 16), (27, 24), (16, 10), (38, 11)]:
        g[(sx, 5, sz)] = STAR
    g[(41, 3, 16)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "west"})
    g[(41, 3, 18)] = ("fnaf1:dibujos_ninos",    {"minecraft:cardinal_direction": "west"})
    g[(41, 3, 25)] = ("fnaf1:poster_reglas",    {"minecraft:cardinal_direction": "west"})

    for lx, lz in [(27, 13), (27, 20), (17, 17), (37, 17)]:
        add_light(lx, 5, lz, dia=8, noche=1)

    # 2. SHOW STAGE GRANDE CON CORTINAS DE ESTRELLAS (X=20..34, Z=2..7) — CAM 1A
    fill(20, 1, 2, 34, 1, 6, STAGE_WOOD)
    for x in range(20, 35):
        g[(x, 1, 7)] = STAGE_SLAB
    for y in range(2, 6):
        for x in range(20, 35):
            g[(x, y, 2)] = CURTAIN
        g[(20, y, 3)] = CURTAIN
        g[(20, y, 4)] = CURTAIN
        g[(34, y, 3)] = CURTAIN
        g[(34, y, 4)] = CURTAIN
    g[(27, 2, 4)] = IRON_BARS
    g[(23, 5, 5)] = STAR
    g[(27, 5, 5)] = STAR
    g[(31, 5, 5)] = STAR
    g[(27, 3, 2)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "south"})
    add_light(27, 5, 4, dia=11, noche=3)
    add_light(22, 5, 4, dia=9,  noche=2)
    add_light(32, 5, 4, dia=9,  noche=2)

    # 3. PIRATE COVE REUBICADA EN NICHO PROPIO (X=6..12, Z=14..21) — CAM 1C
    room_pizzeria(6, 14, 12, 21, FLOOR, wall_h=6)
    fill(7, 1, 15, 11, 1, 20, WOOD_DARK)
    for pz in range(16, 20):
        g[(12, 1, pz)] = STAGE_SLAB
        for py in range(2, 6):
            g[(12, py, pz)] = AIR
    for py in range(2, 6):
        g[(12, py, 15)] = CURTAIN
        g[(12, py, 20)] = CURTAIN
        for pz in range(15, 21):
            g[(7, py, pz)] = CURTAIN
        for px in range(8, 12):
            g[(px, py, 15)] = CURTAIN
            g[(px, py, 20)] = CURTAIN
    g[(8, 2, 16)] = BARREL
    g[(9, 5, 18)] = STAR
    g[(10, 5, 17)] = CABLES
    g[(13, 1, 21)] = ("fnaf1:cartel_pirate", {"minecraft:cardinal_direction": "east", "fnaf1:itsme": 0})
    add_light(10, 5, 18, dia=7, noche=2)
    add_light(14, 5, 18, dia=7, noche=2)

    # 4. BACKSTAGE / PARTS & SERVICE (X=2..12, Z=2..12) — CAM 5
    room_pizzeria(2, 2, 12, 12, FLOOR_BACK, wall_h=5)
    fill(12, 1, 6, 12, 3, 7, AIR)
    for tx in range(5, 9):
        g[(tx, 1, 6)] = DESK_TOP
        g[(tx, 1, 7)] = DESK_TOP
    g[(5, 1, 6)] = DESK_LEG
    g[(8, 1, 7)] = DESK_LEG
    g[(6, 2, 6)] = ("fnaf1:cabeza_repuesto", {"minecraft:cardinal_direction": "east", "fnaf1:tipo": 2})
    g[(7, 2, 7)] = ANVIL
    for sz in range(3, 12):
        g[(3, 1, sz)] = WOOD_DARK if sz % 2 == 0 else BARREL
        g[(3, 2, sz)] = SLAB_SMOOTH
    g[(3, 3, 4)]  = ("fnaf1:cabeza_repuesto", {"minecraft:cardinal_direction": "east", "fnaf1:tipo": 0})
    g[(3, 3, 7)]  = ("fnaf1:cabeza_repuesto", {"minecraft:cardinal_direction": "east", "fnaf1:tipo": 1})
    g[(3, 3, 10)] = ("fnaf1:cabeza_repuesto", {"minecraft:cardinal_direction": "east", "fnaf1:tipo": 0})
    g[(6, 1, 3)]  = BARREL
    g[(7, 1, 3)]  = ("fnaf1:cajas_pizza",     {"minecraft:cardinal_direction": "south"})
    g[(8, 2, 3)]  = ("fnaf1:caja_electrica",  {"minecraft:cardinal_direction": "south"})
    g[(6, 4, 5)]  = CABLES
    g[(9, 4, 9)]  = CABLES
    g[(10, 1, 10)] = ("fnaf1:cabeza_repuesto", {"minecraft:cardinal_direction": "north", "fnaf1:tipo": 1})
    add_light(7, 4, 7, dia=7, noche=2)

    # 5. CORREDOR DE BAÑOS + BAÑOS MEN/WOMEN (X=42..53, Z=3..17) — CAM 7
    room_pizzeria(42, 3, 53, 17, FLOOR_BATH, wall_h=5)
    fill(42, 1, 9, 42, 3, 11, AIR)
    for bz in range(4, 17):
        g[(47, 1, bz)] = WALL_BASE
        g[(47, 2, bz)] = WALL_MID
        g[(47, 3, bz)] = WALL_DARK
        g[(47, 4, bz)] = WALL_DARK
    for bx in range(48, 53):
        g[(bx, 1, 10)] = WALL_BASE
        g[(bx, 2, 10)] = WALL_MID
        g[(bx, 3, 10)] = WALL_DARK
        g[(bx, 4, 10)] = WALL_DARK
    fill(47, 1, 6,  47, 2, 7,  AIR)
    fill(47, 1, 13, 47, 2, 14, AIR)
    g[(46, 3, 5)]  = ("fnaf1:letrero_banos", {"minecraft:cardinal_direction": "west", "fnaf1:genero": 0})
    g[(46, 3, 15)] = ("fnaf1:letrero_banos", {"minecraft:cardinal_direction": "west", "fnaf1:genero": 1})
    g[(44, 1, 16)] = ("fnaf1:cubeta_trapeador", {"minecraft:cardinal_direction": "north"})
    g[(45, 4, 8)]  = CABLES
    g[(45, 4, 13)] = CABLES
    g[(43, 3, 4)]  = ("fnaf1:poster_reglas", {"minecraft:cardinal_direction": "south"})
    for bz in (4, 16):
        g[(51, 1, bz)] = QUARTZ
        g[(51, 2, bz)] = TRAP_IRON
        g[(49, 1, bz)] = CAULDRON
        g[(49, 2, bz)] = GLASS
    add_light(45, 4, 10, dia=7, noche=2)
    add_light(50, 4, 6,  dia=6, noche=1)
    add_light(50, 4, 14, dia=6, noche=1)

    # 6. KITCHEN / COCINA (Sureste: X=43..53, Z=28..40) — CAM 6 (Audio Only!)
    room_pizzeria(43, 28, 53, 40, FLOOR_KITCH, wall_h=5)
    for kz in range(30, 39):
        g[(52, 1, kz)] = FURNACE if kz % 2 == 0 else SMOKER
        g[(52, 2, kz)] = SLAB_SMOOTH
    for kx in range(45, 51):
        g[(kx, 1, 29)] = IRON_BLK
        g[(kx, 2, 29)] = CAULDRON if kx == 48 else SLAB_SMOOTH
    fill(44, 1, 36, 45, 3, 39, IRON_BLK)
    for kz in range(32, 36):
        g[(48, 1, kz)] = QUARTZ
        g[(48, 2, kz)] = SLAB_SMOOTH
    g[(48, 2, 33)] = ("fnaf1:pizza_mesa",  {"minecraft:cardinal_direction": "west", "fnaf1:porciones": 0})
    g[(48, 2, 34)] = ("fnaf1:cajas_pizza", {"minecraft:cardinal_direction": "west"})
    g[(46, 1, 30)] = ("fnaf1:cajas_pizza", {"minecraft:cardinal_direction": "south"})
    g[(48, 4, 33)] = CHAIN
    g[(50, 4, 35)] = CABLES
    add_light(48, 4, 34, dia=6, noche=0)
    fill(47, 5, 33, 49, 7, 35, ("minecraft:black_concrete", {}))
    g[(48, 6, 34)] = AIR

    # 7. PASILLO OESTE LARGO Y TENEBROSO (X=15..19, Z=27..51) — CAM 2A & 2B
    room_pizzeria(15, 27, 19, 51, FLOOR, wall_h=6)
    fill(16, 1, 27, 18, 3, 27, AIR)
    g[(16, 3, 30)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "east"})
    g[(16, 3, 35)] = ("fnaf1:dibujos_ninos",    {"minecraft:cardinal_direction": "east"})
    g[(16, 2, 42)] = ("fnaf1:caja_electrica",   {"minecraft:cardinal_direction": "east"})
    g[(16, 3, 46)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "east"})
    g[(16, 1, 50)] = ("fnaf1:cajas_pizza",      {"minecraft:cardinal_direction": "east"})
    g[(17, 5, 31)] = CABLES
    g[(18, 5, 37)] = CHAIN
    g[(17, 5, 44)] = CABLES
    g[(16, 5, 49)] = CABLES
    add_light(17, 5, 30, dia=6, noche=0)
    add_light(17, 5, 43, dia=6, noche=0)

    # 8. SUPPLY CLOSET (X=8..15, Z=35..42) — CAM 3
    room_pizzeria(8, 35, 15, 42, FLOOR_BACK, wall_h=5)
    fill(15, 1, 38, 15, 3, 39, AIR)
    for cz in range(36, 42):
        g[(9, 1, cz)] = BARREL if cz % 2 == 0 else WOOD_DARK
        g[(9, 2, cz)] = SLAB_SMOOTH
    g[(11, 1, 37)] = ("fnaf1:cubeta_trapeador", {"minecraft:cardinal_direction": "east"})
    g[(10, 2, 36)] = ("fnaf1:caja_electrica",   {"minecraft:cardinal_direction": "south"})
    g[(12, 1, 41)] = ("fnaf1:cajas_pizza",      {"minecraft:cardinal_direction": "north"})
    g[(11, 1, 41)] = HOPPER
    g[(10, 1, 40)] = CAULDRON
    g[(12, 4, 38)] = CABLES
    g[(11, 4, 39)] = CHAIN
    add_light(12, 4, 38, dia=6, noche=2)

    # 9. PASILLO ESTE LARGO Y TENEBROSO (X=35..39, Z=27..51) — CAM 4A & 4B
    room_pizzeria(35, 27, 39, 51, FLOOR, wall_h=6)
    fill(36, 1, 27, 38, 3, 27, AIR)
    room_pizzeria(39, 30, 43, 34, FLOOR, wall_h=5)
    fill(39, 1, 31, 43, 3, 33, AIR)
    g[(38, 3, 29)] = ("fnaf1:dibujos_ninos",  {"minecraft:cardinal_direction": "west"})
    g[(38, 3, 36)] = ("fnaf1:poster_reglas",  {"minecraft:cardinal_direction": "west"})
    g[(38, 2, 42)] = ("fnaf1:caja_electrica", {"minecraft:cardinal_direction": "west"})
    g[(38, 3, 47)] = ("fnaf1:poster_reglas",  {"minecraft:cardinal_direction": "west"})
    g[(38, 1, 50)] = ("fnaf1:cajas_pizza",    {"minecraft:cardinal_direction": "west"})
    g[(37, 5, 31)] = CABLES
    g[(36, 5, 38)] = CHAIN
    g[(37, 5, 44)] = CABLES
    g[(38, 5, 49)] = CABLES
    add_light(37, 5, 30, dia=6, noche=0)
    add_light(37, 5, 43, dia=6, noche=0)

    # 10. LA OFICINA DEL GUARDIA v9 — REDISEÑO ORIGINAL INDUSTRIAL NOVENTERO (X=19..35, Z=41..51)
    room(19, 41, 35, 51, FLOOR, wall_h=6)

    def azar(*k):
        return (zlib.crc32(repr(k).encode("utf-8")) % 100003) / 100003.0

    def st(dir_=None, **extra):
        d = {} if dir_ is None else {"minecraft:cardinal_direction": dir_}
        for k, v in extra.items():
            d["fnaf1:" + k] = v
        return d

    def muro(x, y, z, cara):
        ident = "fnaf1:zocalo_oficina" if y == 1 else ("fnaf1:franja_oficina" if y == 2 else "fnaf1:pared_oficina")
        r = azar("muro", x, y, z)
        var = 0 if r < 0.55 else (1 if r < 0.72 else (2 if r < 0.86 else 3))
        g[(x, y, z)] = (ident, st(var=var, cara=cara))

    for y in range(1, 6):
        for z in range(41, 52):
            muro(19, y, z, 3)
            muro(35, y, z, 4)
        for x in range(20, 35):
            muro(x, y, 41, 2)
            muro(x, y, 51, 1)

    MARCO = lambda tipo: ("fnaf1:marco_acero", st(tipo=tipo))
    VIDRIO = ("fnaf1:vidrio_oficina", {})
    VELO = ("fnaf1:velo_oscuridad", {})
    for xw, xo in ((19, 18), (35, 36)):
        for z in (42, 46):
            for y in range(1, 5):
                g[(xw, y, z)] = MARCO(0)
        for z in (43, 44, 45):
            g[(xw, 1, z)] = MARCO(2)
            g[(xw, 2, z)] = VIDRIO
            g[(xw, 3, z)] = VIDRIO
            g[(xw, 4, z)] = MARCO(0)
            g[(xo, 2, z)] = VELO
            g[(xo, 3, z)] = VELO
        for z in (47, 50):
            for y in range(1, 5):
                g[(xw, y, z)] = MARCO(0)
        for z in (48, 49):
            for y in (1, 2, 3):
                g[(xw, y, z)] = AIR
                g[(xo, y, z)] = VELO
            g[(xw, 4, z)] = MARCO(1)
            g[(xw, 0, z)] = MARCO(2)

    for x in range(20, 35):
        for z in range(42, 51):
            r = azar("piso", x, z)
            transito = 46 <= z <= 49
            if r < (0.26 if transito else 0.10):
                var = 1
            elif r < (0.31 if transito else 0.14):
                var = 2
            elif r < (0.35 if transito else 0.18):
                var = 3
            else:
                var = 0
            g[(x, 0, z)] = ("fnaf1:piso_oficina", st(var=var))
            g[(x, 6, z)] = ("fnaf1:techo_oficina", {})
    g[(32, 0, 48)] = ("fnaf1:piso_oficina", st(var=4))
    g[(32, 0, 49)] = ("fnaf1:piso_oficina", st(var=2))

    for (x, z, d) in ((20, 42, "south"), (34, 42, "south"), (20, 50, "north"), (34, 50, "north")):
        for y in range(1, 6):
            g[(x, y, z)] = ("fnaf1:columna_esquina", st(d))

    for x in range(24, 31):
        ped = x in (24, 25, 29, 30)
        g[(x, 1, 42)] = ("fnaf1:escritorio_oficina", st("south", pieza=2 if ped else 0))
        g[(x, 1, 43)] = ("fnaf1:escritorio_oficina", st("south", pieza=3 if ped else 1))

    g[(24, 2, 42)] = ("fnaf1:pila_monitores", st("south", encendida=1))
    g[(24, 2, 43)] = ("fnaf1:teclado_mesa", st("south"))
    g[(25, 2, 42)] = ("fnaf1:papeles_mesa", st("south"))
    g[(28, 2, 42)] = ("fnaf1:cupcake", st("south"))
    g[(30, 2, 42)] = ("fnaf1:vaso_papeles", st("south"))

    g[(21, 4, 42)] = ("fnaf1:ducto_ventilacion", st("south"))
    g[(22, 3, 42)] = ("fnaf1:dibujos_pared", st("south", var=0))
    g[(23, 1, 42)] = ("fnaf1:basura_oficina", st("south"))
    g[(25, 3, 42)] = ("fnaf1:reloj_hora", st("south", hora=0))
    g[(25, 4, 42)] = ("fnaf1:cables_pared", st("south", tipo=0))
    g[(25, 5, 42)] = ("fnaf1:cables_pared", st("south", tipo=0))
    g[(27, 3, 42)] = ("fnaf1:poster_celebrate_grande", st("south"))
    g[(29, 3, 42)] = ("fnaf1:dibujos_pared", st("south", var=1))
    g[(30, 4, 42)] = ("fnaf1:dibujos_pared", st("south", var=3))
    g[(32, 4, 42)] = ("fnaf1:altavoz_pared", st("south"))
    g[(33, 3, 42)] = ("fnaf1:dibujos_ninos", st("south"))

    for (x, d) in ((20, "east"), (34, "west")):
        for z in (43, 44, 45):
            g[(x, 1, z)] = ("fnaf1:repisa_ventana", st(d))
            g[(x, 4, z)] = ("fnaf1:dintel_ventana", st(d))
        g[(x, 2, 46)] = ("fnaf1:boton_luz", st(d, activo=0))
        g[(x, 2, 47)] = ("fnaf1:boton_puerta", st(d, activo=0))
        g[(x, 3, 47)] = ("fnaf1:cables_pared", st(d, tipo=0))
        g[(x, 4, 47)] = ("fnaf1:cables_pared", st(d, tipo=1))
        g[(x, 4, 48)] = ("fnaf1:motor_puerta", st(d, pieza=0))
        g[(x, 4, 49)] = ("fnaf1:motor_puerta", st(d, pieza=1))

    g[(21, 1, 50)] = ("fnaf1:estante_oficina", st("north"))
    g[(22, 3, 50)] = ("fnaf1:tablero_corcho", st("north"))
    g[(23, 1, 50)] = ("fnaf1:archivador_oficina", st("north"))
    g[(25, 3, 50)] = ("fnaf1:poster_reglas", st("north"))
    g[(27, 2, 50)] = ("fnaf1:panel_energia", st("north", nivel=4))
    g[(27, 3, 50)] = ("fnaf1:cables_pared", st("north", tipo=1))
    g[(27, 4, 50)] = ("fnaf1:cables_pared", st("north", tipo=0))
    g[(27, 5, 50)] = ("fnaf1:cables_pared", st("north", tipo=0))
    g[(31, 2, 50)] = ("fnaf1:caja_electrica", st("north"))
    for y in (3, 4, 5):
        g[(31, y, 50)] = ("fnaf1:cables_pared", st("north", tipo=0))
    g[(32, 1, 50)] = ("fnaf1:cajas_pizza", st("north"))
    g[(33, 2, 50)] = ("fnaf1:extintor", st("north"))

    for x in range(20, 35):
        for z in (43, 47):
            cruce = 1 if x == 32 else (2 if x == 22 else 0)
            g[(x, 5, z)] = ("fnaf1:viga_techo", st("east", cruce=cruce))
    for z in range(42, 51):
        if z in (43, 47):
            continue
        g[(32, 5, z)] = ("fnaf1:tuberia_techo", st("north", tipo=1 if z == 45 else (2 if z == 48 else 0)))
        g[(22, 5, z)] = ("fnaf1:bandeja_cables", st("north"))
    g[(23, 5, 49)] = CABLES
    g[(30, 5, 45)] = CABLES

    g[(27, 5, 44)] = CHAIN
    g[(27, 4, 44)] = ("fnaf1:lampara_oficina", st(encendida=1))
    g[(27, 1, 46)] = ("fnaf1:silla_oficina", st("north"))

    add_light(27, 3, 44, dia=12, noche=11)
    add_light(23, 4, 46, dia=9, noche=6)
    add_light(31, 4, 46, dia=9, noche=6)
    add_light(21, 2, 46, dia=8, noche=6)
    add_light(33, 2, 46, dia=8, noche=6)
    add_light(27, 3, 49, dia=10, noche=8)
    add_light(22, 2, 49, dia=9, noche=7)
    add_light(32, 2, 49, dia=9, noche=7)

    # 11. CÁMARAS DE VIGILANCIA 3D EN TODAS LAS SALAS
    g[(27, 5, 11)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "north"})
    g[(40, 5, 25)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "west"})
    g[(17, 5, 18)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "west"})
    g[(17, 5, 28)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "south"})
    g[(16, 5, 50)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "north"})
    g[(14, 4, 36)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "west"})
    g[(37, 5, 28)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "south"})
    g[(38, 5, 50)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "north"})
    g[(11, 4, 3)]  = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "west"})
    g[(43, 4, 4)]  = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "south"})

    return g, luces_ambiente


def build_full_pizzeria():
    SX, SY, SZ = 55, 8, 54
    g, _ = construir_grid()
    out_path = os.path.join(BP, "structures", "fnaf1", "pizzeria.mcstructure")
    nbytes = write_mcstructure(out_path, SX, SY, SZ, g)
    print(f"OK: {out_path} ({nbytes} bytes, {SX}x{SY}x{SZ})")


if __name__ == "__main__":
    build_full_pizzeria()
