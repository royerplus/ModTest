"""
Generador v5: LA PIZZERÍA COMPLETA DE FNAF 1 CON DISEÑO INTERIOR MEJORADO,
ENTRADA PRINCIPAL, VESTÍBULO, SALA ARCADE, PRIZE CORNER Y FACHADA EXTERIOR + ESTACIONAMIENTO.

Archivos generados:
  - `BP/structures/fnaf1/pizzeria.mcstructure`         (55 x 8 x 54, Z = 0..53)
  - `BP/structures/fnaf1/fachada_exterior.mcstructure` (55 x 14 x 26, Z = 54..79 -> cargada en oz + 54)
  - `BP/scripts/mapa_coords.js`                        (coordenadas exactas + luces día/noche + efectos exterior)

REGLA SAGRADA:
  - La Oficina del Guardia (`X=19..35, Y=0..7, Z=41..51`, 1,496 voxels) permanece 100% INTACTA bit por bit!
  - Ningún nodo ni arista de navegación de los animatrónicos (`NODOS` en `animatronicos_ia.js`) se bloquea!
"""

import json
import os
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
    """Devuelve (grid_interior, luces_ambiente_interior) para pizzeria.mcstructure (55x8x54)."""
    SX, SY, SZ = 55, 8, 54
    g = {}

    AIR          = ("minecraft:air", {})
    FLOOR        = ("fnaf1:piso_ajedrez", {})
    FLOOR_CONF   = ("fnaf1:alfombra_confetti", {})
    FLOOR_BATH   = ("fnaf1:azulejo_bano", {})
    FLOOR_BACK   = ("minecraft:polished_andesite", {})
    FLOOR_KITCH  = ("fnaf1:piso_cocina", {})
    WALL_BASE    = ("fnaf1:zocalo_pizzeria", {})
    WALL_MID     = ("fnaf1:pared_pizzeria", {})
    WALL_DARK    = ("fnaf1:pared_oscura", {})
    CEIL_PIZZ    = ("fnaf1:techo_pizzeria", {})
    CEIL         = ("minecraft:polished_deepslate", {})
    ROOF         = ("minecraft:deepslate_tiles", {})
    BRICK_EXT    = ("fnaf1:ladrillo_exterior", {})
    BASE_EXT     = ("fnaf1:zocalo_exterior", {})
    FRIEZE_EXT   = ("fnaf1:friso_ajedrez", {})
    GLASS        = ("minecraft:glass", {})
    DESK_TOP     = ("minecraft:dark_oak_slab", {"minecraft:vertical_half": "top"})
    DESK_LEG     = ("minecraft:dark_oak_fence", {})
    WOOD_DARK    = ("minecraft:dark_oak_planks", {})
    STAGE_WOOD   = ("minecraft:spruce_planks", {})
    STAGE_SLAB   = ("minecraft:spruce_slab", {"minecraft:vertical_half": "bottom"})
    CURTAIN      = ("fnaf1:cortina_estrellas", {})
    MESA         = ("fnaf1:mesa_fiesta", {})
    CARPET_RED   = ("minecraft:red_carpet", {})
    CHAIN        = ("minecraft:chain", {"pillar_axis": "y"})
    CABLES       = ("fnaf1:cables_techo", {})
    BARREL       = ("minecraft:barrel", {"facing_direction": 1, "open_bit": False})
    CAULDRON     = ("minecraft:cauldron", {})
    ANVIL        = ("minecraft:anvil", {})
    HOPPER       = ("minecraft:hopper", {"facing_direction": 0, "toggle_bit": False})
    FURNACE      = ("minecraft:blast_furnace", {"minecraft:cardinal_direction": "west"})
    SMOKER       = ("minecraft:smoker", {"minecraft:cardinal_direction": "west"})
    IRON_BLK     = ("minecraft:iron_block", {})
    IRON_BARS    = ("minecraft:iron_bars", {})
    QUARTZ       = ("minecraft:quartz_block", {})
    SLAB_SMOOTH  = ("minecraft:smooth_stone_slab", {"minecraft:vertical_half": "top"})
    TRAP_IRON    = ("minecraft:iron_trapdoor", {"direction": 0, "open_bit": False, "upside_down_bit": False})
    STAR         = ("fnaf1:estrella_techo", {})

    def fill(x0, y0, z0, x1, y1, z1, blk):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    g[(x, y, z)] = blk

    # Helper original (usado EXCLUSIVAMENTE por la Oficina del Guardia Sección 10 para mantenerla 100% intacta!)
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

    # Nuevo helper con lambrín inferior (`zocalo_pizzeria`), cenefa FNAF 1 (`pared_pizzeria`) y plafón acústico (`techo_pizzeria`)
    def room_pizzeria(x0, z0, x1, z1, floor_blk=FLOOR, wall_h=6):
        fill(x0, 0, z0, x1, 0, z1, floor_blk)
        fill(x0, 1, z0, x1, wall_h - 1, z1, AIR)
        fill(x0, wall_h, z0, x1, wall_h, z1, CEIL_PIZZ)
        if wall_h + 1 < SY:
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

    # Envolvente sólida base
    fill(0, 0, 0, SX - 1, SY - 1, SZ - 1, WALL_DARK)

    luces_ambiente = []
    def add_light(x, y, z, dia, noche):
        luces_ambiente.append({"x": x, "y": y, "z": z, "dia": dia, "noche": noche})
        g[(x, y, z)] = (f"minecraft:light_block_{noche}", {}) if noche > 0 else AIR

    # ═══════════════════════════════════════════════════════════
    # 1. GRAN COMEDOR PRINCIPAL MEJORADO (X=12..42, Z=1..27) — CAM 1B
    # ═══════════════════════════════════════════════════════════
    room_pizzeria(12, 1, 42, 27, FLOOR, wall_h=6)

    # Columnas estructurales con zócalo, cenefa y apliques cálidos ochenteros
    for cx in (18, 36):
        for cz in (13, 21):
            g[(cx, 1, cz)] = WALL_BASE
            g[(cx, 2, cz)] = WALL_MID
            for cy in (3, 4, 5):
                g[(cx, cy, cz)] = WALL_DARK
            g[(cx, 3, cz - 1)] = ("fnaf1:aplique_pared", {"minecraft:cardinal_direction": "north"})
            g[(cx, 3, cz + 1)] = ("fnaf1:aplique_pared", {"minecraft:cardinal_direction": "south"})

    # Racimos 3D de globos festivos interactivos junto a las columnas (100% fuera de carriles IA X=16, 27.5, 38!)
    for gx, gz in [(19, 13), (35, 13), (19, 21), (35, 21)]:
        g[(gx, 1, gz)] = ("fnaf1:globos_fiesta", {"minecraft:cardinal_direction": "south"})

    # 6 MESAS DE FIESTA 3D + PIZZAS COMESTIBLES + CUPCAKES + SILLAS SENTABLES
    for mx0 in (21, 30):
        for mz in (14, 18, 22):
            for mx in range(mx0, mx0 + 4):
                g[(mx, 1, mz)] = MESA
            g[(mx0 + 1, 2, mz)] = ("fnaf1:pizza_mesa", {"minecraft:cardinal_direction": "south", "fnaf1:porciones": 0})
            g[(mx0 + 2, 2, mz)] = ("fnaf1:pizza_mesa", {"minecraft:cardinal_direction": "north", "fnaf1:porciones": 0})
            if mz == 18 and mx0 == 21:
                g[(mx0, 2, mz)] = ("fnaf1:cupcake", {"minecraft:cardinal_direction": "south"})
            if mz == 14 and mx0 == 30:
                g[(mx0 + 3, 2, mz)] = ("fnaf1:peluche_chica", {"minecraft:cardinal_direction": "north"})
            if mz == 22 and mx0 == 30:
                g[(mx0 + 3, 2, mz)] = ("fnaf1:cajas_pizza", {"minecraft:cardinal_direction": "west"})
            for mx in (mx0, mx0 + 2, mx0 + 3):
                g[(mx, 1, mz - 1)] = ("fnaf1:silla_fiesta", {"minecraft:cardinal_direction": "south"})
                g[(mx, 1, mz + 1)] = ("fnaf1:silla_fiesta", {"minecraft:cardinal_direction": "north"})

    # Barra de Pedidos + Fuente de Sodas Fizzy-Faz en el borde Este norte-medio (X=40..41, Z=13..17)
    for cz in range(14, 18):
        g[(40, 1, cz)] = WOOD_DARK
        g[(41, 1, cz)] = WOOD_DARK
    g[(40, 2, 14)] = ("fnaf1:cajas_pizza", {"minecraft:cardinal_direction": "west"})
    g[(40, 2, 16)] = ("fnaf1:pizza_mesa",  {"minecraft:cardinal_direction": "west", "fnaf1:porciones": 0})
    g[(41, 2, 15)] = ("fnaf1:cupcake",     {"minecraft:cardinal_direction": "west"})
    g[(41, 1, 13)] = ("fnaf1:maquina_refrescos", {"minecraft:cardinal_direction": "west"})

    # Banderines, estrellas, tubos neón cálidos y pósters en el comedor
    for bx in range(20, 35, 2):
        g[(bx, 5, 11)] = ("fnaf1:banderines", {"minecraft:cardinal_direction": "south"})
        g[(bx, 5, 16)] = ("fnaf1:banderines", {"minecraft:cardinal_direction": "south"})
        g[(bx, 5, 20)] = ("fnaf1:banderines", {"minecraft:cardinal_direction": "south"})
    for sx, sz in [(22, 9), (27, 9), (32, 9), (24, 16), (30, 16), (27, 24), (16, 10), (38, 11)]:
        g[(sx, 5, sz)] = STAR
    g[(15, 3, 2)]  = ("fnaf1:aplique_pared",    {"minecraft:cardinal_direction": "south"})
    g[(39, 3, 2)]  = ("fnaf1:aplique_pared",    {"minecraft:cardinal_direction": "south"})
    g[(23, 3, 26)] = ("fnaf1:aplique_pared",    {"minecraft:cardinal_direction": "north"})
    g[(31, 3, 26)] = ("fnaf1:aplique_pared",    {"minecraft:cardinal_direction": "north"})
    g[(27, 3, 26)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "north"})
    g[(41, 3, 15)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "west"})
    g[(41, 3, 18)] = ("fnaf1:dibujos_ninos",    {"minecraft:cardinal_direction": "west"})
    g[(41, 3, 26)] = ("fnaf1:poster_reglas",    {"minecraft:cardinal_direction": "west"})

    # Luces del comedor (día alegre 14..15, noche penumbra 0..1)
    add_light(27, 5, 13, dia=15, noche=1)
    add_light(27, 5, 20, dia=15, noche=1)
    add_light(17, 5, 17, dia=14, noche=1)
    add_light(37, 5, 17, dia=14, noche=1)
    add_light(22, 5, 14, dia=14, noche=0)
    add_light(32, 5, 14, dia=14, noche=0)
    add_light(22, 5, 22, dia=14, noche=0)
    add_light(32, 5, 22, dia=14, noche=0)

    # ═══════════════════════════════════════════════════════════
    # 2. SHOW STAGE MEJORADO CON NUBES, SOL Y REFLECTORES 3D (X=20..34, Z=2..7) — CAM 1A
    # ═══════════════════════════════════════════════════════════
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
    # Nubes blancas y sol ochentero de FNAF 1 sobre el telón trasero (sin colisión, detrás de Freddy/Bonnie/Chica!)
    g[(22, 4, 3)] = ("fnaf1:nube_escenario", {"minecraft:cardinal_direction": "south", "fnaf1:tipo": 0})
    g[(25, 5, 3)] = ("fnaf1:nube_escenario", {"minecraft:cardinal_direction": "south", "fnaf1:tipo": 0})
    g[(27, 4, 3)] = ("fnaf1:nube_escenario", {"minecraft:cardinal_direction": "south", "fnaf1:tipo": 1})  # Sol
    g[(29, 5, 3)] = ("fnaf1:nube_escenario", {"minecraft:cardinal_direction": "south", "fnaf1:tipo": 0})
    g[(32, 4, 3)] = ("fnaf1:nube_escenario", {"minecraft:cardinal_direction": "south", "fnaf1:tipo": 0})
    # Altavoces laterales del escenario + reflectores de techo 3D
    for px in (19, 35):
        g[(px, 1, 2)] = WALL_BASE
        g[(px, 2, 2)] = WALL_MID
        for py in (3, 4, 5):
            g[(px, py, 2)] = WALL_DARK
        g[(px, 4, 3)] = ("fnaf1:altavoz_pared", {"minecraft:cardinal_direction": "south"})
    for fx in (21, 25, 29, 33):
        g[(fx, 5, 6)] = ("fnaf1:foco_escenario", {"minecraft:cardinal_direction": "north"})

    g[(27, 2, 4)] = IRON_BARS
    g[(23, 5, 5)] = STAR
    g[(27, 5, 5)] = STAR
    g[(31, 5, 5)] = STAR
    g[(27, 3, 2)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "south"})

    add_light(27, 5, 4, dia=15, noche=3)
    add_light(22, 5, 4, dia=15, noche=2)
    add_light(32, 5, 4, dia=15, noche=2)
    add_light(27, 4, 8, dia=14, noche=0)

    # ═══════════════════════════════════════════════════════════
    # 2B. NUEVO PRIZE CORNER / RINCÓN DE PREMIOS (Este: X=42..52, Z=18..27)
    # ═══════════════════════════════════════════════════════════
    room_pizzeria(42, 18, 52, 27, FLOOR_CONF, wall_h=6)
    fill(42, 1, 20, 42, 4, 23, AIR)  # Amplio arco abierto desde el Comedor Este!
    # Neones festivos enmarcando el Prize Corner
    for nz in (20, 21, 22, 23):
        g[(43, 4, nz)] = ("fnaf1:tubo_neon", {"minecraft:cardinal_direction": "west", "fnaf1:color": 3 if nz in (20, 23) else 2})
    g[(46, 4, 19)] = ("fnaf1:tubo_neon", {"minecraft:cardinal_direction": "south", "fnaf1:color": 1})
    g[(46, 4, 26)] = ("fnaf1:tubo_neon", {"minecraft:cardinal_direction": "north", "fnaf1:color": 1})
    # Mostrador de canje con Caja Interactiva (`fnaf1:mostrador_premios` — canjea 3 Faz-Tokens!)
    for pz in range(20, 26):
        g[(47, 1, pz)] = WOOD_DARK
    g[(47, 2, 22)] = ("fnaf1:mostrador_premios", {"minecraft:cardinal_direction": "west"})
    g[(47, 2, 20)] = ("fnaf1:peluche_freddy",    {"minecraft:cardinal_direction": "west"})
    g[(47, 2, 25)] = ("fnaf1:caja_regalo",       {"minecraft:cardinal_direction": "west", "fnaf1:color": 0})
    # Estanterías traseras llenas de los 4 Peluches 3D interactivos (*Honk!*) y regalos
    for sz in range(19, 27):
        g[(51, 1, sz)] = WOOD_DARK
        g[(51, 3, sz)] = DESK_TOP
    g[(51, 2, 19)] = ("fnaf1:caja_regalo",    {"minecraft:cardinal_direction": "west", "fnaf1:color": 1})
    g[(51, 2, 20)] = ("fnaf1:peluche_freddy", {"minecraft:cardinal_direction": "west"})
    g[(51, 2, 21)] = ("fnaf1:peluche_bonnie", {"minecraft:cardinal_direction": "west"})
    g[(51, 2, 23)] = ("fnaf1:peluche_chica",  {"minecraft:cardinal_direction": "west"})
    g[(51, 2, 24)] = ("fnaf1:peluche_foxy",   {"minecraft:cardinal_direction": "west"})
    g[(51, 2, 26)] = ("fnaf1:caja_regalo",    {"minecraft:cardinal_direction": "west", "fnaf1:color": 2})
    g[(51, 4, 20)] = ("fnaf1:peluche_bonnie", {"minecraft:cardinal_direction": "west"})
    g[(51, 4, 22)] = ("fnaf1:caja_regalo",    {"minecraft:cardinal_direction": "west", "fnaf1:color": 0})
    g[(51, 4, 24)] = ("fnaf1:peluche_freddy", {"minecraft:cardinal_direction": "west"})
    g[(44, 1, 25)] = ("fnaf1:globos_fiesta",  {"minecraft:cardinal_direction": "north"})
    add_light(45, 5, 22, dia=15, noche=3)
    add_light(50, 5, 22, dia=14, noche=2)

    # ═══════════════════════════════════════════════════════════
    # 2C. SALA ARCADE 80s Y GALERÍA DE CLIENTES HACIA LA ENTRADA (Oeste: X=3..12, Z=22..53)
    # ═══════════════════════════════════════════════════════════
    room_pizzeria(3, 22, 12, 34, FLOOR_CONF, wall_h=6)
    room_pizzeria(3, 34, 7, 43, FLOOR_CONF, wall_h=6)
    room_pizzeria(3, 43, 14, 53, FLOOR_CONF, wall_h=6)
    # Unir limpiamente los 3 tramos de la Galería Arcade + arco ancho desde el Comedor (X=12, Z=23..25)
    fill(12, 1, 23, 12, 4, 25, AIR)
    fill(4, 1, 34, 6, 4, 34, AIR)
    fill(4, 1, 43, 6, 4, 43, AIR)
    # Conectar el Salón Arcade Suroeste directamente hacia el Gran Vestíbulo de Entrada (Z=53 -> Z=54)!
    fill(8, 1, 53, 12, 4, 53, AIR)
    for x in range(8, 13):
        g[(x, 0, 53)] = FLOOR_CONF

    # 8 Maquinitas Arcade 80s Jugables (`fnaf1:arcade` — dan Faz-Tokens y guardan récord!)
    arcades = [
        (5, 23, "south", 0), (7, 23, "south", 1), (9, 23, "south", 2),
        (4, 26, "east",  1), (4, 28, "east",  0), (4, 30, "east",  2),
        (4, 46, "east",  0), (4, 49, "east",  2),
    ]
    for ax, az, adir, ajuego in arcades:
        g[(ax, 1, az)] = ("fnaf1:arcade", {"minecraft:cardinal_direction": adir, "fnaf1:juego": ajuego})
        g[(ax, 2, az)] = AIR

    # Máquina de Chicles / Fichas + Fuente de Sodas Fizzy-Faz en el Arcade y Lounge
    g[(10, 1, 32)] = ("fnaf1:maquina_chicles",   {"minecraft:cardinal_direction": "north"})
    g[(11, 1, 29)] = ("fnaf1:maquina_refrescos", {"minecraft:cardinal_direction": "west"})
    g[(13, 1, 45)] = ("fnaf1:maquina_chicles",   {"minecraft:cardinal_direction": "west"})
    # Mesa de espera familiar en el Lounge Suroeste
    g[(9, 1, 48)]  = MESA
    g[(10, 1, 48)] = MESA
    g[(9, 2, 48)]  = ("fnaf1:pizza_mesa", {"minecraft:cardinal_direction": "south", "fnaf1:porciones": 0})
    g[(10, 2, 48)] = ("fnaf1:peluche_foxy", {"minecraft:cardinal_direction": "north"})
    g[(9, 1, 47)]  = ("fnaf1:silla_fiesta", {"minecraft:cardinal_direction": "south"})
    g[(10, 1, 49)] = ("fnaf1:silla_fiesta", {"minecraft:cardinal_direction": "north"})
    g[(12, 1, 44)] = ("fnaf1:globos_fiesta", {"minecraft:cardinal_direction": "south"})

    # Tubos de neón ochenteros y pósters en el Arcade
    g[(6, 4, 23)]  = ("fnaf1:tubo_neon", {"minecraft:cardinal_direction": "south", "fnaf1:color": 0})
    g[(8, 4, 23)]  = ("fnaf1:tubo_neon", {"minecraft:cardinal_direction": "south", "fnaf1:color": 1})
    g[(4, 4, 27)]  = ("fnaf1:tubo_neon", {"minecraft:cardinal_direction": "east",  "fnaf1:color": 3})
    g[(4, 4, 29)]  = ("fnaf1:tubo_neon", {"minecraft:cardinal_direction": "east",  "fnaf1:color": 2})
    g[(6, 3, 38)]  = ("fnaf1:aplique_pared", {"minecraft:cardinal_direction": "west"})
    g[(4, 3, 40)]  = ("fnaf1:dibujos_ninos", {"minecraft:cardinal_direction": "east"})
    g[(9, 4, 44)]  = ("fnaf1:tubo_neon", {"minecraft:cardinal_direction": "south", "fnaf1:color": 1})
    g[(10, 4, 52)] = ("fnaf1:letrero_salida", {"minecraft:cardinal_direction": "north"})

    add_light(7, 5, 26, dia=14, noche=3)
    add_light(7, 5, 31, dia=14, noche=3)
    add_light(5, 4, 39, dia=13, noche=2)
    add_light(9, 5, 48, dia=14, noche=2)

    # ═══════════════════════════════════════════════════════════
    # 3. PIRATE COVE EN NICHO PROPIO (X=6..12, Z=14..21) — CAM 1C
    # ═══════════════════════════════════════════════════════════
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
    add_light(10, 5, 18, dia=13, noche=2)
    add_light(14, 5, 18, dia=14, noche=2)

    # ═══════════════════════════════════════════════════════════
    # 4. BACKSTAGE / PARTS & SERVICE (X=2..12, Z=2..12) — CAM 5
    # ═══════════════════════════════════════════════════════════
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
    add_light(7, 4, 7, dia=13, noche=2)

    # ═══════════════════════════════════════════════════════════
    # 5. CORREDOR DE BAÑOS + BAÑOS MEN/WOMEN (X=42..53, Z=3..17) — CAM 7
    # ═══════════════════════════════════════════════════════════
    room_pizzeria(42, 3, 53, 17, FLOOR_BATH, wall_h=5)
    fill(42, 1, 9, 42, 3, 11, AIR)
    for bz in range(4, 17):
        g[(47, 1, bz)] = WALL_BASE
        g[(47, 2, bz)] = WALL_MID
        g[(47, 3, bz)] = WALL_DARK
        g[(47, 4, bz)] = WALL_DARK
    for bx in range(48, 53):
        g[(bx, 1, 10)] = FLOOR_BATH
        g[(bx, 2, 10)] = WALL_MID
        g[(bx, 3, 10)] = WALL_DARK
        g[(bx, 4, 10)] = WALL_DARK
    fill(47, 1, 6,  47, 2, 7,  AIR)
    fill(47, 1, 13, 47, 2, 14, AIR)
    g[(46, 3, 5)]  = ("fnaf1:letrero_banos", {"minecraft:cardinal_direction": "west", "fnaf1:genero": 0})
    g[(46, 3, 15)] = ("fnaf1:letrero_banos", {"minecraft:cardinal_direction": "west", "fnaf1:genero": 1})
    g[(46, 3, 10)] = ("fnaf1:aplique_pared", {"minecraft:cardinal_direction": "west"})
    g[(44, 1, 16)] = ("fnaf1:cubeta_trapeador", {"minecraft:cardinal_direction": "north"})
    g[(45, 4, 8)]  = CABLES
    g[(45, 4, 13)] = CABLES
    g[(43, 3, 4)]  = ("fnaf1:poster_reglas", {"minecraft:cardinal_direction": "south"})
    for bz in (4, 16):
        g[(51, 1, bz)] = QUARTZ
        g[(51, 2, bz)] = TRAP_IRON
        g[(49, 1, bz)] = CAULDRON
        g[(49, 2, bz)] = GLASS
    add_light(45, 4, 10, dia=13, noche=2)
    add_light(50, 4, 6,  dia=12, noche=1)
    add_light(50, 4, 14, dia=12, noche=1)

    # ═══════════════════════════════════════════════════════════
    # 6. KITCHEN / COCINA (Sureste: X=43..53, Z=28..40) — CAM 6 (Audio Only!)
    # ═══════════════════════════════════════════════════════════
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
    add_light(48, 4, 34, dia=13, noche=0)
    fill(47, 5, 33, 49, 7, 35, ("minecraft:black_concrete", {}))
    g[(48, 6, 34)] = AIR

    # ═══════════════════════════════════════════════════════════
    # 7. PASILLO OESTE (X=15..19, Z=27..51) + SALIDA SUR AL VESTÍBULO — CAM 2A & 2B
    # ═══════════════════════════════════════════════════════════
    room_pizzeria(15, 27, 19, 51, FLOOR, wall_h=6)
    fill(16, 1, 27, 18, 3, 27, AIR)
    # Conector sur hacia el Gran Vestíbulo de Entrada (X=17..18, Z=51..53 — detrás de CAM 2B y sin tocar X=19!)
    room_pizzeria(15, 51, 18, 53, FLOOR, wall_h=6)
    fill(17, 1, 51, 18, 3, 53, AIR)
    for z_ex in (51, 52, 53):
        g[(17, 0, z_ex)] = FLOOR
        g[(18, 0, z_ex)] = FLOOR
    g[(17, 4, 51)] = ("fnaf1:letrero_salida", {"minecraft:cardinal_direction": "north"})

    g[(16, 3, 30)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "east"})
    g[(18, 3, 33)] = ("fnaf1:aplique_pared",    {"minecraft:cardinal_direction": "west"})
    g[(16, 3, 35)] = ("fnaf1:dibujos_ninos",    {"minecraft:cardinal_direction": "east"})
    g[(16, 2, 42)] = ("fnaf1:caja_electrica",   {"minecraft:cardinal_direction": "east"})
    g[(16, 3, 46)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "east"})
    g[(16, 1, 50)] = ("fnaf1:cajas_pizza",      {"minecraft:cardinal_direction": "east"})
    g[(17, 5, 31)] = CABLES
    g[(18, 5, 37)] = CHAIN
    g[(17, 5, 44)] = CABLES
    g[(16, 5, 49)] = CABLES
    add_light(17, 5, 30, dia=13, noche=0)
    add_light(17, 5, 43, dia=13, noche=0)
    add_light(17, 4, 49, dia=13, noche=0)
    add_light(17, 4, 52, dia=13, noche=1)

    # ═══════════════════════════════════════════════════════════
    # 8. SUPPLY CLOSET (X=8..15, Z=35..42) — CAM 3
    # ═══════════════════════════════════════════════════════════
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
    add_light(12, 4, 38, dia=12, noche=2)

    # ═══════════════════════════════════════════════════════════
    # 9. PASILLO ESTE (X=35..39, Z=27..51) + SALIDA SUR AL VESTÍBULO — CAM 4A & 4B
    # ═══════════════════════════════════════════════════════════
    room_pizzeria(35, 27, 39, 51, FLOOR, wall_h=6)
    fill(36, 1, 27, 38, 3, 27, AIR)
    room_pizzeria(39, 30, 43, 34, FLOOR, wall_h=5)
    fill(39, 1, 31, 43, 3, 33, AIR)
    # Conector sur hacia el Gran Vestíbulo de Entrada (X=36..37, Z=51..53 — sin tocar X=35!)
    room_pizzeria(36, 51, 39, 53, FLOOR, wall_h=6)
    fill(36, 1, 51, 37, 3, 53, AIR)
    for z_ex in (51, 52, 53):
        g[(36, 0, z_ex)] = FLOOR
        g[(37, 0, z_ex)] = FLOOR
    g[(37, 4, 51)] = ("fnaf1:letrero_salida", {"minecraft:cardinal_direction": "north"})

    g[(38, 3, 29)] = ("fnaf1:dibujos_ninos",  {"minecraft:cardinal_direction": "west"})
    g[(36, 3, 33)] = ("fnaf1:aplique_pared",  {"minecraft:cardinal_direction": "east"})
    g[(38, 3, 36)] = ("fnaf1:poster_reglas",  {"minecraft:cardinal_direction": "west"})
    g[(38, 2, 42)] = ("fnaf1:caja_electrica", {"minecraft:cardinal_direction": "west"})
    g[(38, 3, 47)] = ("fnaf1:poster_reglas",  {"minecraft:cardinal_direction": "west"})
    g[(38, 1, 50)] = ("fnaf1:cajas_pizza",    {"minecraft:cardinal_direction": "west"})
    g[(37, 5, 31)] = CABLES
    g[(36, 5, 38)] = CHAIN
    g[(37, 5, 44)] = CABLES
    g[(38, 5, 49)] = CABLES
    add_light(37, 5, 30, dia=13, noche=0)
    add_light(37, 5, 43, dia=13, noche=0)
    add_light(37, 4, 49, dia=13, noche=0)
    add_light(37, 4, 52, dia=13, noche=1)

    # ═══════════════════════════════════════════════════════════
    # 9B. ENVOLVENTE EXTERIOR DE LADRILLO COMERCIAL OCHENTERO (X=0, X=54, Z=0)
    # ═══════════════════════════════════════════════════════════
    def pintar_muro_ext(x, z):
        g[(x, 0, z)] = BASE_EXT
        g[(x, 1, z)] = BASE_EXT
        g[(x, 2, z)] = BRICK_EXT
        g[(x, 3, z)] = BRICK_EXT
        g[(x, 4, z)] = BRICK_EXT
        g[(x, 5, z)] = FRIEZE_EXT
        g[(x, 6, z)] = BRICK_EXT
        g[(x, 7, z)] = ROOF

    for x in range(SX):
        pintar_muro_ext(x, 0)
    for z in range(SZ):
        pintar_muro_ext(0, z)
        pintar_muro_ext(SX - 1, z)

    # ═══════════════════════════════════════════════════════════
    # 10. LA OFICINA DEL GUARDIA v9 — 100% SAGRADA E INTACTA (X=19..35, Z=41..51)
    #     ¡NO MODIFICAR NI UN SOLO BLOQUE!
    # ═══════════════════════════════════════════════════════════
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

    # Luces de la Oficina: noche idéntica a v9 (11,6,6,6,6,8,7,7) + día cálido (15,14,13)
    add_light(27, 3, 44, dia=15, noche=11)
    add_light(23, 4, 46, dia=14, noche=6)
    add_light(31, 4, 46, dia=14, noche=6)
    add_light(21, 2, 46, dia=13, noche=6)
    add_light(33, 2, 46, dia=13, noche=6)
    add_light(27, 3, 49, dia=14, noche=8)
    add_light(22, 2, 49, dia=13, noche=7)
    add_light(32, 2, 49, dia=13, noche=7)
    add_light(24, 4, 44, dia=14, noche=0)
    add_light(30, 4, 44, dia=14, noche=0)

    # ═══════════════════════════════════════════════════════════
    # 11. CÁMARAS DE VIGILANCIA 3D EN TODAS LAS SALAS
    # ═══════════════════════════════════════════════════════════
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


def construir_fachada_exterior():
    """
    Construye `fachada_exterior.mcstructure` (55 x 14 x 26), cargada en (ox, oy, oz + 54) -> Z global = 54..79:
      • Z=54..60 (lz=0..6): Gran Vestíbulo / Entrada Principal (taquilla, alfombra roja, puertas dobles con campanita,
        ventanales, máquinas de sodas/chicles, conexión directa a Pasillos Oeste/Este y Galería Arcade).
      • Z=60..61 (lz=6..7): Fachada icónica ochentera de Freddy Fazbear's Pizza (ladrillo comercial, friso ajedrezado,
        arco escalonado de estuco crema hasta Y=13, letrero neón 3D gigante "FREDDY FAZBEAR'S PIZZA" y toldo rayado).
      • Z=61..79 (lz=7..25): Acera de concreto con jardineras, patio lateral de servicio cercado y estacionamiento
        asfaltado con cajones pintados y 4 farolas altas luminosas.
    """
    SX, SY, SZ = 55, 14, 26
    Z_OFF = 54
    fg = {}
    luces_ext = []

    AIR         = ("minecraft:air", {})
    FLOOR       = ("fnaf1:piso_ajedrez", {})
    FLOOR_CONF  = ("fnaf1:alfombra_confetti", {})
    WALL_BASE   = ("fnaf1:zocalo_pizzeria", {})
    WALL_MID    = ("fnaf1:pared_pizzeria", {})
    WALL_DARK   = ("fnaf1:pared_oscura", {})
    CEIL_PIZZ   = ("fnaf1:techo_pizzeria", {})
    ROOF        = ("minecraft:deepslate_tiles", {})
    ROOF_SLAB   = ("minecraft:deepslate_tile_slab", {"minecraft:vertical_half": "bottom"})
    BRICK_EXT   = ("fnaf1:ladrillo_exterior", {})
    BASE_EXT    = ("fnaf1:zocalo_exterior", {})
    FRIEZE_EXT  = ("fnaf1:friso_ajedrez", {})
    STUCCO_EXT  = ("fnaf1:estuco_fachada", {})
    AWNING      = ("fnaf1:toldo_entrada", {})
    SIDEWALK    = ("fnaf1:acera_concreto", {})
    ASPHALT     = ("fnaf1:asfalto_calle", {})
    LINE_NS     = ("fnaf1:asfalto_linea", {"minecraft:cardinal_direction": "north"})
    RED_TRIM    = ("minecraft:red_concrete", {})
    CARPET_RED  = ("minecraft:red_carpet", {})
    WOOD_DARK   = ("minecraft:dark_oak_planks", {})
    GLASS_TINT  = ("minecraft:tinted_glass", {})
    GLASS_CLR   = ("minecraft:glass", {})
    LEAVES      = ("minecraft:azalea_leaves", {"persistent_bit": True, "update_bit": False})
    WHEEL_STOP  = ("minecraft:smooth_stone_slab", {"minecraft:vertical_half": "bottom"})
    IRON_BARS   = ("minecraft:iron_bars", {})
    IRON_BLK    = ("minecraft:iron_block", {})
    GREEN_DUMP  = ("minecraft:green_concrete", {})
    TRAP_DARK   = ("minecraft:dark_oak_trapdoor", {"direction": 0, "open_bit": False, "upside_down_bit": True})

    def ffill(x0, y0, z0, x1, y1, z1, blk):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    fg[(x, y, z)] = blk

    def add_ext_light(x, y, lz, dia, noche):
        luces_ext.append({"x": x, "y": y, "z": Z_OFF + lz, "dia": dia, "noche": noche})
        fg[(x, y, lz)] = (f"minecraft:light_block_{noche}", {}) if noche > 0 else AIR

    # 0. Limpiar todo el volumen exterior con aire puro + base de acera/asfalto
    ffill(0, 0, 0, SX - 1, SY - 1, SZ - 1, AIR)
    ffill(0, 0, 0, SX - 1, 0, 9, SIDEWALK)
    ffill(0, 0, 10, SX - 1, 0, SZ - 1, ASPHALT)

    # ═══════════════════════════════════════════════════════════
    # 1. ALA DELANTERA DEL EDIFICIO Y GRAN VESTÍBULO DE ENTRADA (lz = 0..6 -> Z = 54..60)
    # ═══════════════════════════════════════════════════════════
    # Cuerpo exterior de ladrillo de toda la fachada frontal (X=0..54, lz=0..6, Y=0..7)
    for x in range(0, SX):
        for lz in range(0, 7):
            fg[(x, 0, lz)] = BASE_EXT
            fg[(x, 1, lz)] = BASE_EXT
            for y in (2, 3, 4):
                fg[(x, y, lz)] = BRICK_EXT
            fg[(x, 5, lz)] = FRIEZE_EXT
            fg[(x, 6, lz)] = BRICK_EXT
            fg[(x, 7, lz)] = ROOF

    # Interior del Gran Vestíbulo / Foyer de Entrada (X=7..46, lz=0..6 -> Z=54..60)
    ffill(7, 0, 0, 46, 0, 5, FLOOR)
    ffill(8, 1, 1, 45, 5, 5, AIR)
    ffill(7, 6, 0, 46, 6, 5, CEIL_PIZZ)
    # Muros internos del vestíbulo
    for x in range(7, 47):
        fg[(x, 1, 0)] = WALL_BASE
        fg[(x, 2, 0)] = WALL_MID
        for y in (3, 4, 5):
            fg[(x, y, 0)] = WALL_DARK
    for lz in range(0, 6):
        for xw in (7, 46):
            fg[(xw, 1, lz)] = WALL_BASE
            fg[(xw, 2, lz)] = WALL_MID
            for y in (3, 4, 5):
                fg[(xw, y, lz)] = WALL_DARK
    # Cara interior de la fachada sur (lz=6) dentro del vestíbulo: zócalo abajo, ventanales al centro!
    for x in range(8, 46):
        fg[(x, 1, 6)] = BASE_EXT
        fg[(x, 5, 6)] = FRIEZE_EXT

    # Abrir conexiones fluidas en lz=0 (Z=54) hacia:
    #   • Galería Arcade Oeste (X=8..12)
    #   • Salida Sur Pasillo Oeste (X=17..18)
    #   • Salida Sur Pasillo Este (X=36..37)
    ffill(8, 1, 0, 12, 4, 0, AIR)
    for x in range(8, 13):
        fg[(x, 0, 0)] = FLOOR_CONF
    ffill(17, 1, 0, 18, 3, 0, AIR)
    ffill(36, 1, 0, 37, 3, 0, AIR)

    # Alfombra roja real de bienvenida alineada con ambas puertas dobles comerciales (X=25..29, lz=1..5)
    for lz in range(1, 6):
        for rx in range(25, 30):
            fg[(rx, 1, lz)] = CARPET_RED

    # Letrero Neón interior de bienvenida sobre el muro central del vestíbulo (X=26..28, Y=3, lz=1 mirando al sur!)
    fg[(26, 3, 1)] = ("fnaf1:letrero_neon_fazbear", {"minecraft:cardinal_direction": "south", "fnaf1:pieza": 0})
    fg[(27, 3, 1)] = ("fnaf1:letrero_neon_fazbear", {"minecraft:cardinal_direction": "south", "fnaf1:pieza": 1})
    fg[(28, 3, 1)] = ("fnaf1:letrero_neon_fazbear", {"minecraft:cardinal_direction": "south", "fnaf1:pieza": 2})

    # Taquilla de Recepción / Cambio de Fichas (X=21..23, lz=2..3) + Máquinas interactivas en el Lobby
    for bx in range(21, 24):
        fg[(bx, 1, 2)] = WOOD_DARK
    fg[(22, 2, 2)] = ("fnaf1:mostrador_premios", {"minecraft:cardinal_direction": "south"})
    fg[(20, 1, 2)] = ("fnaf1:maquina_chicles",   {"minecraft:cardinal_direction": "south"})
    fg[(34, 1, 2)] = ("fnaf1:maquina_refrescos", {"minecraft:cardinal_direction": "south"})
    fg[(36, 1, 2)] = ("fnaf1:arcade",            {"minecraft:cardinal_direction": "south", "fnaf1:juego": 0})
    fg[(38, 1, 2)] = ("fnaf1:arcade",            {"minecraft:cardinal_direction": "south", "fnaf1:juego": 1})
    fg[(14, 1, 4)] = ("fnaf1:globos_fiesta",     {"minecraft:cardinal_direction": "north"})
    fg[(40, 1, 4)] = ("fnaf1:globos_fiesta",     {"minecraft:cardinal_direction": "north"})

    # Pósters, apliques cálidos y letrero EXIT en el vestíbulo
    fg[(15, 3, 1)] = ("fnaf1:poster_celebrate", {"minecraft:cardinal_direction": "south"})
    fg[(32, 3, 1)] = ("fnaf1:poster_reglas",    {"minecraft:cardinal_direction": "south"})
    fg[(24, 3, 1)] = ("fnaf1:aplique_pared",    {"minecraft:cardinal_direction": "south"})
    fg[(30, 3, 1)] = ("fnaf1:aplique_pared",    {"minecraft:cardinal_direction": "south"})
    fg[(27, 4, 5)] = ("fnaf1:letrero_salida",   {"minecraft:cardinal_direction": "north"})

    # PUERTAS DOBLES COMERCIALES SIMÉTRICAS (`fnaf1:puerta_entrada` en X=25..26 y X=28..29, parteaguas central en X=27, lz=6)!
    for px in (24, 27, 30):
        fg[(px, 1, 6)] = BRICK_EXT
        fg[(px, 2, 6)] = BRICK_EXT
        fg[(px, 3, 6)] = BRICK_EXT
    for dx0 in (25, 28):
        fg[(dx0, 0, 6)] = FLOOR
        fg[(dx0 + 1, 0, 6)] = FLOOR
        fg[(dx0, 1, 6)]     = ("fnaf1:puerta_entrada", {"minecraft:cardinal_direction": "south", "fnaf1:mitad": 0, "fnaf1:abierta": 0, "fnaf1:bisagra": 0})
        fg[(dx0, 2, 6)]     = ("fnaf1:puerta_entrada", {"minecraft:cardinal_direction": "south", "fnaf1:mitad": 1, "fnaf1:abierta": 0, "fnaf1:bisagra": 0})
        fg[(dx0 + 1, 1, 6)] = ("fnaf1:puerta_entrada", {"minecraft:cardinal_direction": "south", "fnaf1:mitad": 0, "fnaf1:abierta": 0, "fnaf1:bisagra": 1})
        fg[(dx0 + 1, 2, 6)] = ("fnaf1:puerta_entrada", {"minecraft:cardinal_direction": "south", "fnaf1:mitad": 1, "fnaf1:abierta": 0, "fnaf1:bisagra": 1})
        fg[(dx0, 3, 6)]     = GLASS_CLR
        fg[(dx0 + 1, 3, 6)] = GLASS_CLR

    # Grandes ventanales comerciales de la pizzería a ambos lados de la entrada (lz=6)
    for wx in list(range(11, 16)) + list(range(19, 24)) + list(range(31, 36)) + list(range(39, 44)):
        fg[(wx, 2, 6)] = GLASS_CLR
        fg[(wx, 3, 6)] = GLASS_CLR

    # ═══════════════════════════════════════════════════════════
    # 2. FACHADA MONUMENTAL OCHENTERA DE FREDDY FAZBEAR'S PIZZA (lz=6..8, Y=4..13, 100% simétrica en X=27!)
    # ═══════════════════════════════════════════════════════════
    tramos_arco = [
        (17, 37, 7, 8),
        (20, 34, 9, 10),
        (23, 31, 11, 12),
    ]
    for x0, x1, y0, y1 in tramos_arco:
        ffill(x0, y0, 5, x1, y1, 6, STUCCO_EXT)
        for y in range(y0, y1 + 1):
            fg[(x0, y, 6)] = RED_TRIM
            fg[(x1, y, 6)] = RED_TRIM
        for x in range(x0, x1 + 1):
            fg[(x, y1, 6)] = RED_TRIM
            if y1 + 1 < SY:
                fg[(x, y1 + 1, 6)] = ROOF_SLAB

    # Pilastras frontales de ladrillo flanqueando el pórtico central (X=17, X=37)
    for px in (17, 37):
        for py in range(1, 7):
            fg[(px, py, 7)] = BASE_EXT if py <= 1 else (FRIEZE_EXT if py == 5 else BRICK_EXT)

    # LETRERO NEÓN 3D GIGANTE EN LA FACHADA PRINCIPAL (X=26..28 centrado en X=27, Y=9, lz=7!)
    fg[(26, 9, 7)] = ("fnaf1:letrero_neon_fazbear", {"minecraft:cardinal_direction": "south", "fnaf1:pieza": 0})
    fg[(27, 9, 7)] = ("fnaf1:letrero_neon_fazbear", {"minecraft:cardinal_direction": "south", "fnaf1:pieza": 1})
    fg[(28, 9, 7)] = ("fnaf1:letrero_neon_fazbear", {"minecraft:cardinal_direction": "south", "fnaf1:pieza": 2})
    # Tubos de neón rojo/dorado laterales simétricos acompañando el gran letrero exterior
    for nx, col in [(21, 0), (22, 2), (23, 0), (31, 0), (32, 2), (33, 0)]:
        fg[(nx, 8, 7)] = ("fnaf1:tubo_neon", {"minecraft:cardinal_direction": "south", "fnaf1:color": col})

    # Toldo comercial rayado rojo/crema sobre la entrada principal (X=20..34, Y=4, lz=7..8)
    for tx in range(20, 35):
        fg[(tx, 4, 7)] = AWNING
        fg[(tx, 4, 8)] = AWNING
    # Apliques cálidos exteriores flanqueando las puertas principales
    fg[(24, 3, 7)] = ("fnaf1:aplique_pared", {"minecraft:cardinal_direction": "south"})
    fg[(30, 3, 7)] = ("fnaf1:aplique_pared", {"minecraft:cardinal_direction": "south"})

    # ═══════════════════════════════════════════════════════════
    # 3. ACERA, JARDINERAS, CALLEJÓN DE SERVICIO Y ESTACIONAMIENTO CON FAROLAS (lz=7..25)
    # ═══════════════════════════════════════════════════════════
    # Jardineras de ladrillo con arbustos junto a los ventanales
    for jx0, jx1 in [(11, 15), (18, 19), (34, 35), (38, 42)]:
        for jx in range(jx0, jx1 + 1):
            fg[(jx, 1, 7)] = TRAP_DARK
            fg[(jx, 1, 8)] = LEAVES if jx0 in (18, 34) else AIR
            if jx0 not in (18, 34):
                fg[(jx, 1, 7)] = BRICK_EXT
                fg[(jx, 2, 7)] = LEAVES

    # Bancas exteriores en la acera
    fg[(16, 1, 7)] = ("fnaf1:silla_fiesta", {"minecraft:cardinal_direction": "south"})
    fg[(37, 1, 7)] = ("fnaf1:silla_fiesta", {"minecraft:cardinal_direction": "south"})

    # Rincón lateral cercado de servicio / contenedor de basura verde (lore clásico de Fazbear! X=46..52, lz=7..11)
    for fx in range(46, 53):
        fg[(fx, 1, 11)] = IRON_BARS
        fg[(fx, 2, 11)] = IRON_BARS
    for fz in range(7, 12):
        fg[(46, 1, fz)] = IRON_BARS
        fg[(46, 2, fz)] = IRON_BARS
        fg[(52, 1, fz)] = IRON_BARS
        fg[(52, 2, fz)] = IRON_BARS
    fg[(46, 1, 9)] = AIR
    fg[(46, 2, 9)] = AIR  # paso abierto al área de servicio
    ffill(49, 1, 8, 51, 2, 9, GREEN_DUMP)  # Contenedor de basura industrial
    ffill(47, 1, 7, 48, 2, 7, IRON_BLK)    # Unidad de aire acondicionado exterior

    # Cajones de estacionamiento pintados en amarillo (`fnaf1:asfalto_linea`) + topes de concreto
    for px in range(6, 49, 4):
        for lz in range(10, 15):
            fg[(px, 0, lz)] = LINE_NS
        if px + 2 < 49:
            fg[(px + 2, 1, 10)] = WHEEL_STOP
        for lz in range(20, 25):
            fg[(px, 0, lz)] = LINE_NS
        if px + 2 < 49:
            fg[(px + 2, 1, 24)] = WHEEL_STOP

    # 4 FAROLAS ALTAS RETRO EN EL ESTACIONAMIENTO (iluminadas tanto de día como de noche!)
    farolas = [(12, 12), (42, 12), (12, 22), (42, 22)]
    for fx, fz in farolas:
        fg[(fx, 1, fz)] = BASE_EXT
        for fy in range(2, 7):
            fg[(fx, fy, fz)] = ("fnaf1:farola_poste", {})
        fg[(fx, 7, fz)] = ("fnaf1:farola_cabeza", {"minecraft:cardinal_direction": "south"})
        # Halos reales de luz cálida bajo cada farola (activos de día y de noche!)
        add_ext_light(fx, 6, fz - 1, dia=15, noche=14)
        add_ext_light(fx, 2, fz - 1, dia=14, noche=11)

    # Luces del Gran Vestíbulo, pórtico de entrada y letrero neón exterior
    add_ext_light(27, 5, 3, dia=15, noche=4)
    add_ext_light(16, 5, 3, dia=14, noche=3)
    add_ext_light(38, 5, 3, dia=14, noche=3)
    add_ext_light(26, 3, 7, dia=15, noche=13)
    add_ext_light(27, 3, 7, dia=15, noche=13)
    add_ext_light(26, 9, 8, dia=15, noche=15)
    add_ext_light(27, 9, 8, dia=15, noche=15)

    efectos_exterior = {
        "farolas": [
            {"x": fx + 0.5, "y": 6.6, "z": Z_OFF + fz + 0.5}
            for fx, fz in farolas
        ],
        "neonFachada": [
            {"x": 25.5, "y": 9.5, "z": Z_OFF + 7.8},
            {"x": 27.5, "y": 9.5, "z": Z_OFF + 7.8},
        ],
        "toldoEntrada": {"x": 27.0, "y": 3.4, "z": Z_OFF + 7.5},
    }
    return fg, luces_ext, efectos_exterior


def verificar_oficina_intacta(g):
    snap_path = r"C:\Users\PC\.gemini\antigravity\brain\39993fc0-a461-4712-91a8-c9e169eba3e7\scratch\office_snapshot.json"
    if not os.path.isfile(snap_path):
        return
    snap = json.load(open(snap_path, "r", encoding="utf-8"))
    diffs = []
    for x in range(19, 36):
        for y in range(0, 8):
            for z in range(41, 52):
                k = f"{x},{y},{z}"
                actual = [g[(x, y, z)][0], g[(x, y, z)][1]]
                if actual != snap[k]:
                    diffs.append((k, snap[k], actual))
    if diffs:
        raise AssertionError(f"¡ERROR CRÍTICO! Se detectaron {len(diffs)} cambios en la Oficina: {diffs[:5]}")
    print(f"VERIFICADO AL 100%: Los {len(snap)} voxels de la Oficina (X=19..35, Z=41..51) están INTACTOS bit por bit!")


def build_full_pizzeria():
    SX, SY, SZ = 55, 8, 54
    g, luces_int = construir_grid()
    verificar_oficina_intacta(g)

    out_int = os.path.join(BP, "structures", "fnaf1", "pizzeria.mcstructure")
    nb_int = write_mcstructure(out_int, SX, SY, SZ, g)
    print(f"OK: {out_int} ({nb_int} bytes, {SX}x{SY}x{SZ})")

    fg, luces_ext, efectos_exterior = construir_fachada_exterior()
    out_ext = os.path.join(BP, "structures", "fnaf1", "fachada_exterior.mcstructure")
    nb_ext = write_mcstructure(out_ext, 55, 14, 26, fg)
    print(f"OK: {out_ext} ({nb_ext} bytes, 55x14x26)")

    todas_luces = luces_int + luces_ext
    luces_json = json.dumps(todas_luces, indent=2)
    fx_ext_json = json.dumps(efectos_exterior, indent=2)

    coords_js = f"""// Coordenadas relativas exactas de la Pizzería Completa FNAF 1 v5 (Interior 55x8x54 + Fachada Exterior 55x14x26).
export const MAPA_FNAF1 = {{
  size: {{ x: 55, y: 8, z: 54 }},
  fachadaOffset: {{ x: 0, y: 0, z: 54 }},
  totalSize: {{ x: 55, y: 14, z: 80 }},
  spawnJugador:   {{ x: 27.5, y: 1.0, z: 47.9, yaw: 180, pitch: 4 }},
  sillaOficina:   {{ x: 27, y: 1, z: 46 }},
  tabletMesa:     {{ x: 26.5, y: 2.0, z: 43.5, yaw: 0 }},
  ventilador:     {{ x: 27.5, y: 2.0, z: 43.5, dir: 0 }},
  luzOficina:     {{ x: 27, y: 3, z: 44 }},
  lamparaOficina: {{ x: 27, y: 4, z: 44 }},
  pilaMonitores:  {{ x: 24, y: 2, z: 42 }},
  relojHora:      {{ x: 25, y: 3, z: 42 }},
  panelEnergia:   {{ x: 27, y: 2, z: 50 }},
  telefono:       {{ x: 29, y: 2, z: 43 }},
  cupcake:        {{ x: 28, y: 2, z: 42 }},
  efectosOficina: {{
    polvo:       {{ x: 27.5, y: 3.05, z: 44.55 }},
    zumbido:     {{ x: 27.5, y: 4.3, z: 44.5 }},
    ventilacion: {{ x: 21.5, y: 4.5, z: 42.3 }},
    chispas: [
      {{ x: 23.5, y: 5.28, z: 49.5 }}, {{ x: 30.5, y: 5.28, z: 45.5 }}, {{ x: 31.5, y: 2.55, z: 50.62 }},
    ],
    goteo:       {{ x: 32.5, y: 5.18, z: 48.5, suelo: 1.02 }},
    tuberias: [
      {{ x: 32.5, y: 5.4, z: 44.5 }}, {{ x: 32.5, y: 5.4, z: 49.5 }}, {{ x: 25.5, y: 5.6, z: 47.5 }},
    ],
  }},
  efectosExterior: {fx_ext_json},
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
        {{ x: 17, y: 2, z: 44 }},
        {{ x: 17, y: 3, z: 45 }},
        {{ x: 17, y: 2, z: 48 }},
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
        {{ x: 37, y: 2, z: 44 }},
        {{ x: 37, y: 3, z: 45 }},
        {{ x: 37, y: 2, z: 48 }},
        {{ x: 37, y: 3, z: 49 }},
      ],
    }},
  }},
  camaras: [
    {{ id: "CAM 1A", nombre: "Show Stage",          pos: {{ x: 27.5, y: 4.8, z: 11.4 }}, yaw: 180, pitch: 15, pan: 24 }},
    {{ id: "CAM 1B", nombre: "Gran Comedor",        pos: {{ x: 39.8, y: 4.8, z: 24.8 }}, yaw: 132, pitch: 18, pan: 26 }},
    {{ id: "CAM 1C", nombre: "Pirate Cove",         pos: {{ x: 17.4, y: 4.8, z: 18.0 }}, yaw: 90,  pitch: 15, pan: 16 }},
    {{ id: "CAM 2A", nombre: "Pasillo Oeste",       pos: {{ x: 17.5, y: 4.8, z: 28.6 }}, yaw: 0,   pitch: 14, pan: 10 }},
    {{ id: "CAM 2B", nombre: "Esquina Oeste",       pos: {{ x: 16.5, y: 4.4, z: 49.8 }}, yaw: 192, pitch: 26, pan: 12 }},
    {{ id: "CAM 3",  nombre: "Supply Closet",       pos: {{ x: 14.2, y: 3.9, z: 36.4 }}, yaw: 62,  pitch: 20, pan: 16 }},
    {{ id: "CAM 4A", nombre: "Pasillo Este",        pos: {{ x: 37.5, y: 4.8, z: 28.6 }}, yaw: 0,   pitch: 14, pan: 10 }},
    {{ id: "CAM 4B", nombre: "Esquina Este",        pos: {{ x: 38.5, y: 4.4, z: 49.8 }}, yaw: 168, pitch: 26, pan: 12 }},
    {{ id: "CAM 5",  nombre: "Backstage",           pos: {{ x: 11.2, y: 3.9, z: 3.6 }},  yaw: 54,  pitch: 20, pan: 18 }},
    {{ id: "CAM 6",  nombre: "Cocina (SOLO AUDIO)", audioOnly: true, pos: {{ x: 48.5, y: 6.5, z: 34.5 }}, yaw: 0, pitch: 85, pan: 0 }},
    {{ id: "CAM 7",  nombre: "Corredor de Baños",   pos: {{ x: 43.5, y: 3.9, z: 4.6 }},  yaw: 344, pitch: 15, pan: 14 }},
  ],
}};
"""
    with open(os.path.join(BP, "scripts", "mapa_coords.js"), "w", encoding="utf-8") as f:
        f.write(coords_js)
    print("OK: mapa_coords.js v5 generado.")


if __name__ == "__main__":
    build_full_pizzeria()
