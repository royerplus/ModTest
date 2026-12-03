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


def build_full_pizzeria():
    SX, SY, SZ = 55, 8, 54
    g = {}

    AIR         = ("minecraft:air", {})
    FLOOR       = ("fnaf1:piso_ajedrez", {})
    FLOOR_BATH  = ("minecraft:polished_diorite", {})
    FLOOR_BACK  = ("minecraft:polished_andesite", {})
    FLOOR_KITCH = ("minecraft:smooth_stone", {})
    WALL_MID    = ("fnaf1:pared_pizzeria", {})
    WALL_DARK   = ("fnaf1:pared_oscura", {})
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

    # Envolvente sólida oscura
    fill(0, 0, 0, SX - 1, SY - 1, SZ - 1, WALL_DARK)

    # Luces ambientales controladas dinámicamente por script (`dia` exploración vs `noche` terror vs `apagon` 0).
    # ¡NOTA v4: la estructura se guarda YA en modo `noche` para sentirse tenebrosa desde el primer segundo!
    luces_ambiente = []
    def add_light(x, y, z, dia, noche):
        luces_ambiente.append({"x": x, "y": y, "z": z, "dia": dia, "noche": noche})
        g[(x, y, z)] = (f"minecraft:light_block_{noche}", {}) if noche > 0 else AIR

    # ═══════════════════════════════════════════════════════════
    # 1. GRAN COMEDOR PRINCIPAL AMPLIO (X=12..42, Z=1..27) — CAM 1B
    # ═══════════════════════════════════════════════════════════
    room(12, 1, 42, 27, FLOOR, wall_h=6)

    # Columnas laterales bien abiertas para no tapar Show Stage ni Pirate Cove
    for cx in (18, 36):
        for cz in (13, 21):
            g[(cx, 1, cz)] = WALL_DARK
            g[(cx, 2, cz)] = WALL_MID
            g[(cx, 3, cz)] = WALL_DARK
            g[(cx, 4, cz)] = WALL_DARK
            g[(cx, 5, cz)] = WALL_DARK

    # 6 MESAS DE FIESTA 3D (`fnaf1:mesa_fiesta`) + PIZZAS COMESTIBLES (`fnaf1:pizza_mesa`) + SILLAS SENTABLES!
    # Franja Z=8..12 100% abierta y amplia frente al escenario!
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

    # Mostrador de pedidos/cajas de pizza en el borde Este del comedor (X=40..41, Z=20..24)
    for cz in range(20, 25):
        g[(40, 1, cz)] = WOOD_DARK
        g[(41, 1, cz)] = WOOD_DARK
    g[(40, 2, 21)] = ("fnaf1:cajas_pizza", {"minecraft:cardinal_direction": "west"})
    g[(40, 2, 23)] = ("fnaf1:pizza_mesa",  {"minecraft:cardinal_direction": "west", "fnaf1:porciones": 0})
    g[(41, 2, 22)] = ("fnaf1:cupcake",     {"minecraft:cardinal_direction": "west"})

    # Banderines, estrellas doradas y pósters en el comedor
    for bx in range(20, 35, 2):
        g[(bx, 5, 11)] = ("fnaf1:banderines", {"minecraft:cardinal_direction": "south"})
        g[(bx, 5, 16)] = ("fnaf1:banderines", {"minecraft:cardinal_direction": "south"})
        g[(bx, 5, 20)] = ("fnaf1:banderines", {"minecraft:cardinal_direction": "south"})
    for sx, sz in [(22, 9), (27, 9), (32, 9), (24, 16), (30, 16), (27, 24), (16, 10), (38, 11)]:
        g[(sx, 5, sz)] = STAR
    g[(41, 3, 16)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "west"})
    g[(41, 3, 18)] = ("fnaf1:dibujos_ninos",    {"minecraft:cardinal_direction": "west"})
    g[(41, 3, 25)] = ("fnaf1:poster_reglas",    {"minecraft:cardinal_direction": "west"})

    # Luces del comedor (noche: penumbra extrema 1-2!)
    for lx, lz in [(27, 13), (27, 20), (17, 17), (37, 17)]:
        add_light(lx, 5, lz, dia=8, noche=1)

    # ═══════════════════════════════════════════════════════════
    # 2. SHOW STAGE GRANDE CON CORTINAS DE ESTRELLAS (X=20..34, Z=2..7) — CAM 1A
    # ═══════════════════════════════════════════════════════════
    fill(20, 1, 2, 34, 1, 6, STAGE_WOOD)
    for x in range(20, 35):
        g[(x, 1, 7)] = STAGE_SLAB
    # Cortinas de terciopelo morado con estrellas (`fnaf1:cortina_estrellas`)!
    for y in range(2, 6):
        for x in range(20, 35):
            g[(x, y, 2)] = CURTAIN
        g[(20, y, 3)] = CURTAIN
        g[(20, y, 4)] = CURTAIN
        g[(34, y, 3)] = CURTAIN
        g[(34, y, 4)] = CURTAIN
    # Micrófono central de Freddy + estrellas colgantes + póster de fondo
    g[(27, 2, 4)] = IRON_BARS
    g[(23, 5, 5)] = STAR
    g[(27, 5, 5)] = STAR
    g[(31, 5, 5)] = STAR
    g[(27, 3, 2)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "south"})
    # Reflectores tenues sobre el escenario (noche: 3 al centro, 2 a los lados)
    add_light(27, 5, 4, dia=11, noche=3)
    add_light(22, 5, 4, dia=9,  noche=2)
    add_light(32, 5, 4, dia=9,  noche=2)

    # ═══════════════════════════════════════════════════════════
    # 3. PIRATE COVE REUBICADA EN NICHO PROPIO (X=6..12, Z=14..21) — CAM 1C
    #    ¡Bien adentro al Oeste medio y LEJOS de la oficina (Z=41..51)!
    #    Cortina 3D ANIMADA `fnaf1:cortina_pirate` cierra la boca (X=12, Z=16..19)!
    # ═══════════════════════════════════════════════════════════
    room(6, 14, 12, 21, FLOOR, wall_h=6)
    # Escenario de madera oscura elevado dentro del nicho (X=7..11, Z=15..20)
    fill(7, 1, 15, 11, 1, 20, WOOD_DARK)
    # Escalón de madera al frente (X=12, Z=16..19)
    for pz in range(16, 20):
        g[(12, 1, pz)] = STAGE_SLAB
        for py in range(2, 6):
            g[(12, py, pz)] = AIR  # boca 4x4 limpia para la entidad `fnaf1:cortina_pirate`!
    # Marcos de cortina de estrellas rodeando la boca y paredes internas
    for py in range(2, 6):
        g[(12, py, 15)] = CURTAIN
        g[(12, py, 20)] = CURTAIN
        for pz in range(15, 21):
            g[(7, py, pz)] = CURTAIN
        for px in range(8, 12):
            g[(px, py, 15)] = CURTAIN
            g[(px, py, 20)] = CURTAIN
    # Detalles dentro del nicho pirata (barril, estrella, cables)
    g[(8, 2, 16)] = BARREL
    g[(9, 5, 18)] = STAR
    g[(10, 5, 17)] = CABLES
    # Cartel interactivo "SORRY! OUT OF ORDER" / "IT'S ME" frente a Pirate Cove!
    g[(13, 1, 21)] = ("fnaf1:cartel_pirate", {"minecraft:cardinal_direction": "east", "fnaf1:itsme": 0})
    add_light(10, 5, 18, dia=7, noche=2)
    add_light(14, 5, 18, dia=7, noche=2)

    # ═══════════════════════════════════════════════════════════
    # 4. BACKSTAGE / PARTS & SERVICE (X=2..12, Z=2..12) — CAM 5
    #    ¡Llena de cabezas de repuesto (Freddy/Bonnie/Endo), tablero y cables!
    # ═══════════════════════════════════════════════════════════
    room(2, 2, 12, 12, FLOOR_BACK, wall_h=5)
    fill(12, 1, 6, 12, 3, 7, AIR)  # puerta al Comedor Norte-Oeste
    # Mesa de trabajo central (X=5..8, Z=6..7) con cabeza de Endoesqueleto!
    for tx in range(5, 9):
        g[(tx, 1, 6)] = DESK_TOP
        g[(tx, 1, 7)] = DESK_TOP
    g[(5, 1, 6)] = DESK_LEG
    g[(8, 1, 7)] = DESK_LEG
    g[(6, 2, 6)] = ("fnaf1:cabeza_repuesto", {"minecraft:cardinal_direction": "east", "fnaf1:tipo": 2})  # Endo!
    g[(7, 2, 7)] = ANVIL
    # Estantería Oeste con cabezas de repuesto Freddy y Bonnie mirando a la cámara!
    for sz in range(3, 12):
        g[(3, 1, sz)] = WOOD_DARK if sz % 2 == 0 else BARREL
        g[(3, 2, sz)] = SLAB_SMOOTH
    g[(3, 3, 4)]  = ("fnaf1:cabeza_repuesto", {"minecraft:cardinal_direction": "east", "fnaf1:tipo": 0})  # Freddy
    g[(3, 3, 7)]  = ("fnaf1:cabeza_repuesto", {"minecraft:cardinal_direction": "east", "fnaf1:tipo": 1})  # Bonnie
    g[(3, 3, 10)] = ("fnaf1:cabeza_repuesto", {"minecraft:cardinal_direction": "east", "fnaf1:tipo": 0})  # Freddy
    # Estantería Norte con más repuestos + caja eléctrica + cables colgantes!
    g[(6, 1, 3)]  = BARREL
    g[(7, 1, 3)]  = ("fnaf1:cajas_pizza",     {"minecraft:cardinal_direction": "south"})
    g[(8, 2, 3)]  = ("fnaf1:caja_electrica",  {"minecraft:cardinal_direction": "south"})
    g[(6, 4, 5)]  = CABLES
    g[(9, 4, 9)]  = CABLES
    g[(10, 1, 10)] = ("fnaf1:cabeza_repuesto", {"minecraft:cardinal_direction": "north", "fnaf1:tipo": 1})
    add_light(7, 4, 7, dia=7, noche=2)

    # ═══════════════════════════════════════════════════════════
    # 5. CORREDOR DE BAÑOS + BAÑOS MEN/WOMEN (X=42..53, Z=3..17) — CAM 7
    #    ¡Ahora con corredor icónico de FNAF 1 + placas MEN / WOMEN + cubeta!
    # ═══════════════════════════════════════════════════════════
    room(42, 3, 53, 17, FLOOR_BATH, wall_h=5)
    fill(42, 1, 9, 42, 3, 11, AIR)  # arco desde el Comedor Este
    # Pared divisoria creando el corredor principal de Baños (X=43..46) y los 2 baños (X=47..52)
    for bz in range(4, 17):
        g[(47, 1, bz)] = WALL_DARK
        g[(47, 2, bz)] = WALL_MID
        g[(47, 3, bz)] = WALL_DARK
        g[(47, 4, bz)] = WALL_DARK
    # Pared divisoria central entre MEN (Z=4..9) y WOMEN (Z=11..16)
    for bx in range(48, 53):
        g[(bx, 1, 10)] = WALL_DARK
        g[(bx, 2, 10)] = WALL_MID
        g[(bx, 3, 10)] = WALL_DARK
        g[(bx, 4, 10)] = WALL_DARK
    # Entradas a baño MEN (Z=6..7) y WOMEN (Z=13..14)
    fill(47, 1, 6,  47, 2, 7,  AIR)
    fill(47, 1, 13, 47, 2, 14, AIR)
    # Placas MEN / WOMEN en el corredor (visibles desde CAM 7!)
    g[(46, 3, 5)]  = ("fnaf1:letrero_banos", {"minecraft:cardinal_direction": "west", "fnaf1:genero": 0})
    g[(46, 3, 15)] = ("fnaf1:letrero_banos", {"minecraft:cardinal_direction": "west", "fnaf1:genero": 1})
    g[(44, 1, 16)] = ("fnaf1:cubeta_trapeador", {"minecraft:cardinal_direction": "north"})
    g[(45, 4, 8)]  = CABLES
    g[(45, 4, 13)] = CABLES
    g[(43, 3, 4)]  = ("fnaf1:poster_reglas", {"minecraft:cardinal_direction": "south"})
    # Interior baños (lavabos, espejos e inodoros)
    for bz in (4, 16):
        g[(51, 1, bz)] = QUARTZ
        g[(51, 2, bz)] = TRAP_IRON
        g[(49, 1, bz)] = CAULDRON
        g[(49, 2, bz)] = GLASS
    add_light(45, 4, 10, dia=7, noche=2)
    add_light(50, 4, 6,  dia=6, noche=1)
    add_light(50, 4, 14, dia=6, noche=1)

    # ═══════════════════════════════════════════════════════════
    # 6. KITCHEN / COCINA (Sureste: X=43..53, Z=28..40) — CAM 6 (Audio Only!)
    # ═══════════════════════════════════════════════════════════
    room(43, 28, 53, 40, FLOOR_KITCH, wall_h=5)
    # Hornos de pizza en pared Este
    for kz in range(30, 39):
        g[(52, 1, kz)] = FURNACE if kz % 2 == 0 else SMOKER
        g[(52, 2, kz)] = SLAB_SMOOTH
    # Fregadero y barra norte
    for kx in range(45, 51):
        g[(kx, 1, 29)] = IRON_BLK
        g[(kx, 2, 29)] = CAULDRON if kx == 48 else SLAB_SMOOTH
    # Refrigerador industrial
    fill(44, 1, 36, 45, 3, 39, IRON_BLK)
    # Isla central con pizza comestible + pilas de cajas de pizza!
    for kz in range(32, 36):
        g[(48, 1, kz)] = QUARTZ
        g[(48, 2, kz)] = SLAB_SMOOTH
    g[(48, 2, 33)] = ("fnaf1:pizza_mesa",  {"minecraft:cardinal_direction": "west", "fnaf1:porciones": 0})
    g[(48, 2, 34)] = ("fnaf1:cajas_pizza", {"minecraft:cardinal_direction": "west"})
    g[(46, 1, 30)] = ("fnaf1:cajas_pizza", {"minecraft:cardinal_direction": "south"})
    g[(48, 4, 33)] = CHAIN
    g[(50, 4, 35)] = CABLES
    add_light(48, 4, 34, dia=6, noche=0)
    # Cabina negra sellada 3x3 sobre el techo de la Cocina para CAM 6 (imposible ver la cocina al spamear!)
    fill(47, 5, 33, 49, 7, 35, ("minecraft:black_concrete", {}))
    g[(48, 6, 34)] = AIR

    # ═══════════════════════════════════════════════════════════
    # 7. PASILLO OESTE LARGO Y TENEBROSO (X=15..19, Z=27..51) — CAM 2A & 2B
    #    ¡24 bloques de largo! Oscuridad TOTAL (0) en todo el pasillo de noche!
    # ═══════════════════════════════════════════════════════════
    room(15, 27, 19, 51, FLOOR, wall_h=6)
    fill(16, 1, 27, 18, 3, 27, AIR)  # entrada desde el Comedor
    g[(16, 3, 30)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "east"})
    g[(16, 3, 35)] = ("fnaf1:dibujos_ninos",    {"minecraft:cardinal_direction": "east"})
    g[(16, 2, 42)] = ("fnaf1:caja_electrica",   {"minecraft:cardinal_direction": "east"})
    g[(16, 3, 46)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "east"})
    g[(16, 1, 50)] = ("fnaf1:cajas_pizza",      {"minecraft:cardinal_direction": "east"})
    g[(17, 5, 31)] = CABLES
    g[(18, 5, 37)] = CHAIN
    g[(17, 5, 44)] = CABLES
    g[(16, 5, 49)] = CABLES
    # En NOCHE: 0 ABSOLUTO en ambos tramos del pasillo -> obliga a usar LIGHT y cámaras!
    add_light(17, 5, 30, dia=6, noche=0)
    add_light(17, 5, 43, dia=6, noche=0)

    # ═══════════════════════════════════════════════════════════
    # 8. SUPPLY CLOSET (X=8..15, Z=35..42) — CAM 3
    #    ¡Con cubeta + trapeador, tablero eléctrico, cables y estantes!
    # ═══════════════════════════════════════════════════════════
    room(8, 35, 15, 42, FLOOR_BACK, wall_h=5)
    fill(15, 1, 38, 15, 3, 39, AIR)  # puerta al Pasillo Oeste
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

    # ═══════════════════════════════════════════════════════════
    # 9. PASILLO ESTE LARGO Y TENEBROSO (X=35..39, Z=27..51) — CAM 4A & 4B
    #    ¡24 bloques de largo + conector a Cocina en Z=31..33!
    # ═══════════════════════════════════════════════════════════
    room(35, 27, 39, 51, FLOOR, wall_h=6)
    fill(36, 1, 27, 38, 3, 27, AIR)  # entrada desde el Comedor
    # Corredor conector hacia la Cocina (X=39..43, Z=31..33)
    room(39, 30, 43, 34, FLOOR, wall_h=5)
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

    # ═══════════════════════════════════════════════════════════
    # 10. LA OFICINA DEL GUARDIA — REDISEÑO LIMPIO, FIEL Y CINEMATOGRÁFICO (X=19..35, Z=41..51)
    #     Sin saturación: paredes con franja clásica, reloj digital LED vivo, medidor físico de
    #     energía, teléfono brillante, silla ejecutiva grande, vidrio antiluz y velo de oscuridad!
    # ═══════════════════════════════════════════════════════════
    room(19, 41, 35, 51, FLOOR, wall_h=6)
    GLASS_OFICINA = ("fnaf1:vidrio_oficina", {})
    VELO_OSCURO   = ("fnaf1:velo_oscuridad", {})

    # VENTANAS GRANDES 3x2 DE CRISTAL ANTILUZ (cristal limpio pero light_dampening=15!)
    for wz in (43, 44, 45):
        g[(19, 1, wz)] = WALL_DARK
        g[(19, 2, wz)] = GLASS_OFICINA
        g[(19, 3, wz)] = GLASS_OFICINA
        g[(19, 4, wz)] = STEEL
        g[(35, 1, wz)] = WALL_DARK
        g[(35, 2, wz)] = GLASS_OFICINA
        g[(35, 3, wz)] = GLASS_OFICINA
        g[(35, 4, wz)] = STEEL
        # Velo de oscuridad justo afuera de cada ventana (se quita al presionar LIGHT!)
        g[(18, 2, wz)] = VELO_OSCURO
        g[(18, 3, wz)] = VELO_OSCURO
        g[(36, 2, wz)] = VELO_OSCURO
        g[(36, 3, wz)] = VELO_OSCURO

    # MARCOS INDUSTRIALES DE ACERO EN VENTANAS Y PUERTAS (Z=42, 46, 47, 50)
    for my in range(1, 6):
        for mz in (42, 46, 47, 50):
            g[(19, my, mz)] = STEEL if my >= 4 or mz in (46, 47) else WALL_DARK
            g[(35, my, mz)] = STEEL if my >= 4 or mz in (46, 47) else WALL_DARK

    # PUERTAS BLINDADAS GRANDES (2x3 en Z=48..49, Y=1..3) + velo de oscuridad exterior (X=18 y X=36)
    fill(19, 1, 48, 19, 3, 49, AIR)
    fill(35, 1, 48, 35, 3, 49, AIR)
    for z_d in (48, 49):
        for y_d in (4, 5):
            g[(19, y_d, z_d)] = STEEL
            g[(35, y_d, z_d)] = STEEL
        for y_v in (1, 2, 3):
            g[(18, y_v, z_d)] = VELO_OSCURO
            g[(36, y_v, z_d)] = VELO_OSCURO

    # BOTONES SEPARADOS 1-CLIC (Y=2) + cables del motor de puerta arriba (limpio, sin saturar)
    g[(20, 2, 46)] = ("fnaf1:boton_luz",    {"minecraft:cardinal_direction": "east", "fnaf1:activo": 0})
    g[(20, 2, 47)] = ("fnaf1:boton_puerta", {"minecraft:cardinal_direction": "east", "fnaf1:activo": 0})
    g[(20, 3, 46)] = ("fnaf1:dibujos_ninos", {"minecraft:cardinal_direction": "east"})
    g[(20, 4, 47)] = ("fnaf1:cables_pared",  {"minecraft:cardinal_direction": "east"})

    g[(34, 2, 46)] = ("fnaf1:boton_luz",    {"minecraft:cardinal_direction": "west", "fnaf1:activo": 0})
    g[(34, 2, 47)] = ("fnaf1:boton_puerta", {"minecraft:cardinal_direction": "west", "fnaf1:activo": 0})
    g[(34, 4, 47)] = ("fnaf1:cables_pared",  {"minecraft:cardinal_direction": "west"})

    # ESCRITORIO DEL GUARDIA (X=24..30, Z=42..43, Y=1) — silueta fiel al original
    for dx in range(24, 31):
        g[(dx, 1, 42)] = DESK_TOP
        g[(dx, 1, 43)] = DESK_TOP
    g[(24, 1, 43)] = DESK_LEG
    g[(30, 1, 43)] = DESK_LEG
    g[(24, 1, 42)] = WOOD_DARK
    g[(30, 1, 42)] = WOOD_DARK

    # PROPS ICÓNICOS SOBRE EL ESCRITORIO (Y=2)
    g[(24, 2, 42)] = ("fnaf1:pila_monitores", {"minecraft:cardinal_direction": "south"})
    # (26, 2, 43) -> TABLET 3D INVULNERABLE (`fnaf1:tablet_ent`)
    # (27, 2, 43) -> VENTILADOR 3D GIRATORIO!
    g[(28, 2, 42)] = ("fnaf1:cupcake",        {"minecraft:cardinal_direction": "south"})
    # (29, 2, 43) -> TELÉFONO 3D ENTIDAD CON PULSO DORADO 60+ FPS (`fnaf1:telefono_ent`)!
    g[(30, 2, 42)] = ("fnaf1:vaso_papeles",   {"minecraft:cardinal_direction": "south"})

    # SOLO 1 papelera metálica junto al escritorio (¡espacio limpio y respirable como el original!)
    g[(23, 1, 42)] = ("fnaf1:basura_oficina", {"minecraft:cardinal_direction": "east"})

    # SILLA EJECUTIVA GRANDE (`fnaf1:silla_oficina`) sobre tapete sobrio oscuro de oficina (3x3 limpio!)
    g[(27, 1, 46)] = ("fnaf1:silla_oficina", {"minecraft:cardinal_direction": "north"})
    for rx in (26, 27, 28):
        for rz in (45, 46, 47):
            if (rx, rz) != (27, 46):
                g[(rx, 1, rz)] = ("fnaf1:tapete_oficina", {})

    # PARED FRONTAL ICÓNICA (limpia y equilibrada):
    # CELEBRATE! al centro, Reloj LED funcional vivo a la izq, dibujos a la der, 1 ducto y 1 altavoz arriba!
    g[(27, 3, 42)] = ("fnaf1:poster_celebrate",  {"minecraft:cardinal_direction": "south"})
    g[(25, 3, 42)] = ("fnaf1:reloj_hora",        {"minecraft:cardinal_direction": "south", "fnaf1:hora": 0})
    g[(29, 3, 42)] = ("fnaf1:dibujos_ninos",     {"minecraft:cardinal_direction": "south"})
    g[(22, 4, 42)] = ("fnaf1:ducto_ventilacion", {"minecraft:cardinal_direction": "south"})
    g[(32, 4, 42)] = ("fnaf1:altavoz_pared",     {"minecraft:cardinal_direction": "south"})

    # PARED TRASERA CURADA Y FUNCIONAL (¡elegante y fiel, sin amontonar bloques!):
    # Izquierda: 1 archivador + 1 estantería VHS | Centro: Medidor LED de Energía vivo + Reglas | Derecha: Breaker + cajas pizza
    g[(22, 1, 50)] = ("fnaf1:archivador_oficina", {"minecraft:cardinal_direction": "north"})
    g[(23, 1, 50)] = ("fnaf1:estante_oficina",    {"minecraft:cardinal_direction": "north"})
    g[(25, 3, 50)] = ("fnaf1:poster_reglas",      {"minecraft:cardinal_direction": "north"})
    g[(27, 2, 50)] = ("fnaf1:panel_energia",      {"minecraft:cardinal_direction": "north", "fnaf1:nivel": 4})
    g[(27, 3, 50)] = ("fnaf1:cables_pared",       {"minecraft:cardinal_direction": "north"})
    g[(27, 4, 50)] = ("fnaf1:cables_pared",       {"minecraft:cardinal_direction": "north"})
    g[(29, 3, 50)] = ("fnaf1:dibujos_ninos",      {"minecraft:cardinal_direction": "north"})
    g[(31, 1, 50)] = ("fnaf1:cajas_pizza",        {"minecraft:cardinal_direction": "north"})
    g[(32, 2, 50)] = ("fnaf1:caja_electrica",     {"minecraft:cardinal_direction": "north"})
    g[(32, 3, 50)] = ("fnaf1:cables_pared",       {"minecraft:cardinal_direction": "north"})

    # TECHO SOBRIO E INDUSTRIAL: banderines puntuales, 4 cables colgantes con chispas y lámpara central!
    for bx in (25, 27, 29):
        g[(bx, 5, 44)] = ("fnaf1:banderines", {"minecraft:cardinal_direction": "south"})
    for cx, cz in [(21, 43), (33, 43), (22, 49), (32, 49)]:
        g[(cx, 5, cz)] = CABLES
    g[(27, 5, 45)] = CHAIN
    g[(27, 4, 45)] = ("fnaf1:lampara_oficina", {"fnaf1:encendida": 1})

    # ILUMINACIÓN CÁLIDA ADENTRO (cero fuga afuera gracias a vidrio_oficina + velo_oscuridad!)
    add_light(27, 3, 45, dia=12, noche=10)
    add_light(27, 4, 43, dia=11, noche=10)
    add_light(27, 4, 49, dia=11, noche=9)

    # ═══════════════════════════════════════════════════════════
    # 11. CÁMARAS DE VIGILANCIA 3D EN TODAS LAS SALAS
    # ═══════════════════════════════════════════════════════════
    g[(27, 5, 11)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "north"}) # CAM 1A Show Stage
    g[(40, 5, 25)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "west"})  # CAM 1B Gran Comedor
    g[(17, 5, 18)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "west"})  # CAM 1C Pirate Cove
    g[(17, 5, 28)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "south"}) # CAM 2A Pasillo Oeste
    g[(16, 5, 50)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "north"}) # CAM 2B Esquina Oeste
    g[(14, 4, 36)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "west"})  # CAM 3  Supply Closet
    g[(37, 5, 28)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "south"}) # CAM 4A Pasillo Este
    g[(38, 5, 50)] = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "north"}) # CAM 4B Esquina Este
    g[(11, 4, 3)]  = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "west"})  # CAM 5  Backstage
    g[(43, 4, 4)]  = ("fnaf1:camara_techo", {"minecraft:cardinal_direction": "south"}) # CAM 7  Baños

    out_path = os.path.join(BP, "structures", "fnaf1", "pizzeria.mcstructure")
    nbytes = write_mcstructure(out_path, SX, SY, SZ, g)
    print(f"OK: {out_path} ({nbytes} bytes, {SX}x{SY}x{SZ})")

    luces_json = json.dumps(luces_ambiente, indent=2)
    coords_js = f"""// Coordenadas relativas exactas de la Pizzería Completa FNAF 1 v4 (55x8x54).
export const MAPA_FNAF1 = {{
  size: {{ x: 55, y: 8, z: 54 }},
  spawnJugador:   {{ x: 27.5, y: 1.0, z: 47.2, yaw: 180, pitch: 4 }},
  sillaOficina:   {{ x: 27, y: 1, z: 46 }},
  tabletMesa:     {{ x: 26.5, y: 2.0, z: 43.5, yaw: 0 }},
  ventilador:     {{ x: 27.5, y: 2.0, z: 43.5, dir: 0 }},
  luzOficina:     {{ x: 27, y: 3, z: 45 }},
  lamparaOficina: {{ x: 27, y: 4, z: 45 }},
  relojHora:      {{ x: 25, y: 3, z: 42 }},
  panelEnergia:   {{ x: 27, y: 2, z: 50 }},
  telefono:       {{ x: 29, y: 2, z: 43 }},
  cupcake:        {{ x: 28, y: 2, z: 42 }},
  veloOscuridad: {{
    izq: [
      {{ x: 18, y: 2, z: 43 }}, {{ x: 18, y: 3, z: 43 }},
      {{ x: 18, y: 2, z: 44 }}, {{ x: 18, y: 3, z: 44 }},
      {{ x: 18, y: 2, z: 45 }}, {{ x: 18, y: 3, z: 45 }},
      {{ x: 18, y: 1, z: 48 }}, {{ x: 18, y: 2, z: 48 }}, {{ x: 18, y: 3, z: 48 }},
      {{ x: 18, y: 1, z: 49 }}, {{ x: 18, y: 2, z: 49 }}, {{ x: 18, y: 3, z: 49 }},
    ],
    der: [
      {{ x: 36, y: 2, z: 43 }}, {{ x: 36, y: 3, z: 43 }},
      {{ x: 36, y: 2, z: 44 }}, {{ x: 36, y: 3, z: 44 }},
      {{ x: 36, y: 2, z: 45 }}, {{ x: 36, y: 3, z: 45 }},
      {{ x: 36, y: 1, z: 48 }}, {{ x: 36, y: 2, z: 48 }}, {{ x: 36, y: 3, z: 48 }},
      {{ x: 36, y: 1, z: 49 }}, {{ x: 36, y: 2, z: 49 }}, {{ x: 36, y: 3, z: 49 }},
    ],
  }},
  cortinaPirate:  {{ x: 12.25, y: 2.0, z: 18.0, dir: 1 }},
  cartelPirate:   {{ x: 13, y: 1, z: 21 }},
  lucesAmbiente: {luces_json},
  puertas: {{
    izq: {{
      entidad:  {{ x: 19.5, y: 1.0, z: 49.0, dir: 3 }},
      colision: [
        {{ x: 19, y: 1, z: 48 }}, {{ x: 19, y: 2, z: 48 }}, {{ x: 19, y: 3, z: 48 }},
        {{ x: 19, y: 1, z: 49 }}, {{ x: 19, y: 2, z: 49 }}, {{ x: 19, y: 3, z: 49 }},
      ],
      botonPuerta: {{ x: 20, y: 2, z: 47 }},
      botonLuz:    {{ x: 20, y: 2, z: 46 }},
      luzPasillo: [
        {{ x: 18, y: 2, z: 44 }},
        {{ x: 17, y: 3, z: 45 }},
        {{ x: 18, y: 2, z: 48 }},
        {{ x: 17, y: 3, z: 49 }},
      ],
    }},
    der: {{
      entidad:  {{ x: 35.5, y: 1.0, z: 49.0, dir: 1 }},
      colision: [
        {{ x: 35, y: 1, z: 48 }}, {{ x: 35, y: 2, z: 48 }}, {{ x: 35, y: 3, z: 48 }},
        {{ x: 35, y: 1, z: 49 }}, {{ x: 35, y: 2, z: 49 }}, {{ x: 35, y: 3, z: 49 }},
      ],
      botonPuerta: {{ x: 34, y: 2, z: 47 }},
      botonLuz:    {{ x: 34, y: 2, z: 46 }},
      luzPasillo: [
        {{ x: 36, y: 2, z: 44 }},
        {{ x: 37, y: 3, z: 45 }},
        {{ x: 36, y: 2, z: 48 }},
        {{ x: 37, y: 3, z: 49 }},
      ],
    }},
  }},
  camaras: [
    {{ id: "CAM 1A", nombre: "Show Stage",          pos: {{ x: 27.5, y: 4.8, z: 11.4 }}, yaw: 180, pitch: 15, pan: 24 }},
    {{ id: "CAM 1B", nombre: "Gran Comedor",        pos: {{ x: 39.8, y: 4.8, z: 24.8 }}, yaw: 132, pitch: 18, pan: 26 }},
    {{ id: "CAM 1C", nombre: "Pirate Cove",         pos: {{ x: 17.4, y: 4.8, z: 18.0 }}, yaw: 90,  pitch: 15, pan: 16 }},
    {{ id: "CAM 2A", nombre: "Pasillo Oeste",       pos: {{ x: 17.5, y: 4.8, z: 28.6 }}, yaw: 0,   pitch: 13, pan: 10 }},
    {{ id: "CAM 2B", nombre: "Esquina Oeste",       pos: {{ x: 16.6, y: 4.7, z: 50.2 }}, yaw: 196, pitch: 18, pan: 16 }},
    {{ id: "CAM 3",  nombre: "Supply Closet",       pos: {{ x: 14.2, y: 3.9, z: 36.4 }}, yaw: 62,  pitch: 20, pan: 16 }},
    {{ id: "CAM 4A", nombre: "Pasillo Este",        pos: {{ x: 37.5, y: 4.8, z: 28.6 }}, yaw: 0,   pitch: 13, pan: 10 }},
    {{ id: "CAM 4B", nombre: "Esquina Este",        pos: {{ x: 38.4, y: 4.7, z: 50.2 }}, yaw: 164, pitch: 18, pan: 16 }},
    {{ id: "CAM 5",  nombre: "Backstage",           pos: {{ x: 11.2, y: 3.9, z: 3.6 }},  yaw: 54,  pitch: 20, pan: 18 }},
    {{ id: "CAM 6",  nombre: "Cocina (SOLO AUDIO)", audioOnly: true, pos: {{ x: 48.5, y: 6.5, z: 34.5 }}, yaw: 0, pitch: 85, pan: 0 }},
    {{ id: "CAM 7",  nombre: "Corredor de Baños",   pos: {{ x: 43.5, y: 3.9, z: 4.6 }},  yaw: 344, pitch: 15, pan: 14 }},
  ],
}};
"""
    with open(os.path.join(BP, "scripts", "mapa_coords.js"), "w", encoding="utf-8") as f:
        f.write(coords_js)
    print("OK: mapa_coords.js v4 generado.")


if __name__ == "__main__":
    build_full_pizzeria()
