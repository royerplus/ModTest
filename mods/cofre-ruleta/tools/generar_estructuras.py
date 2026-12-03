"""
Generador v3 (Final Pulido) de las 5 estructuras temáticas (.mcstructure + Jigsaw worldgen):

Arquitectura ceremonial sin techo (17 x 8 x 17 bloques):
  1. 1 SOLA CAPA DE PISO (y = 0) al ras del terreno natural (`start_height: -1` + `beard_thin`):
     - Patrón de brújula / estrella de 8 puntas irradiando desde el centro hacia las 4 entradas
       y las 4 esquinas curvas, con detalles de mosaico y puntos luminosos empotrados.
  2. CERO BLOQUES DE ORES EN LA DECORACIÓN — SOLO 1 ÚNICO BLOQUE DE ORE bajo el cofre (8, 0, 8):
     - Madera   -> 1x minecraft:copper_ore
     - Hierro   -> 1x minecraft:iron_ore
     - Oro      -> 1x minecraft:gold_ore
     - Diamante -> 1x minecraft:diamond_ore
     - Amatista -> 1x minecraft:ancient_debris
  3. ESQUINAS CURVAS ESCULPIDAS HACIA AFUERA:
     - Escaleras invertidas orientadas hacia el interior (`weirdo_direction` + `upside_down_bit: True`)
       para que la silueta se curve de forma fluida hacia afuera al subir (`y=1 -> y=4`).
     - Puntas exteriores coronadas con farol/luz arriba Y una linterna colgando debajo del voladizo
       hacia el centro de la plaza.
     - 4 entradas cardinales amplias (ancho 3) flanqueadas por pilares estilizados con muro/valla y remate.
"""

import os
import json
import struct

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(BASE, "mod-cofre-ruleta", "BP")

BLOCK_VERSION = 18168865


class NBTWriter:
    def __init__(self):
        self.buf = bytearray()

    def byte(self, v):   self.buf.extend(struct.pack("<b", v))
    def short(self, v):  self.buf.extend(struct.pack("<h", v))
    def int(self, v):    self.buf.extend(struct.pack("<i", v))
    def long(self, v):   self.buf.extend(struct.pack("<q", v))
    def float(self, v):  self.buf.extend(struct.pack("<f", v))
    def double(self, v): self.buf.extend(struct.pack("<d", v))

    def string(self, s):
        b = s.encode("utf-8")
        self.buf.extend(struct.pack("<H", len(b)))
        self.buf.extend(b)

    def tag_header(self, tag_type, name):
        self.byte(tag_type)
        self.string(name)

    def write_value(self, tag_type, val):
        if tag_type == 1:
            self.byte(val)
        elif tag_type == 2:
            self.short(val)
        elif tag_type == 3:
            self.int(val)
        elif tag_type == 4:
            self.long(val)
        elif tag_type == 5:
            self.float(val)
        elif tag_type == 6:
            self.double(val)
        elif tag_type == 8:
            self.string(val)
        elif tag_type == 9:
            elem_type, items = val
            self.byte(elem_type)
            self.int(len(items))
            for it in items:
                self.write_value(elem_type, it)
        elif tag_type == 10:
            for k, (t, v) in val.items():
                self.tag_header(t, k)
                self.write_value(t, v)
            self.byte(0)
        else:
            raise ValueError(f"Unsupported NBT tag type: {tag_type}")


def state_val_to_nbt(v):
    if isinstance(v, bool):
        return (1, 1 if v else 0)
    if isinstance(v, int):
        return (3, v)
    if isinstance(v, str):
        return (8, v)
    raise ValueError(f"Unsupported state value: {v!r}")


def build_mcstructure_bytes(sx, sy, sz, grid):
    palette_map = {}
    palette_list = []

    def get_palette_idx(block_spec):
        name, states = block_spec
        key = (name, tuple(sorted(states.items())))
        if key not in palette_map:
            palette_map[key] = len(palette_list)
            palette_list.append((name, states))
        return palette_map[key]

    indices_layer0 = []
    indices_layer1 = []

    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                spec = grid.get((x, y, z))
                if spec is None:
                    indices_layer0.append(-1)
                else:
                    indices_layer0.append(get_palette_idx(spec))
                indices_layer1.append(-1)

    nbt_palette = []
    for name, states in palette_list:
        states_compound = {sk: state_val_to_nbt(sv) for sk, sv in states.items()}
        nbt_palette.append({
            "name": (8, name),
            "states": (10, states_compound),
            "version": (3, BLOCK_VERSION),
        })

    root = {
        "format_version": (3, 1),
        "size": (9, (3, [sx, sy, sz])),
        "structure": (10, {
            "block_indices": (9, (9, [
                (3, indices_layer0),
                (3, indices_layer1),
            ])),
            "entities": (9, (10, [])),
            "palette": (10, {
                "default": (10, {
                    "block_palette": (9, (10, nbt_palette)),
                    "block_position_data": (10, {}),
                })
            }),
        }),
        "structure_world_origin": (9, (3, [0, 0, 0])),
    }

    w = NBTWriter()
    w.tag_header(10, "")
    w.write_value(10, root)
    return bytes(w.buf)


# Bedrock `weirdo_direction` en escaleras:
#   0 = asciende hacia +X (East)  -> parte alta/sólida en +X
#   1 = asciende hacia -X (West)  -> parte alta/sólida en -X
#   2 = asciende hacia +Z (South) -> parte alta/sólida en +Z
#   3 = asciende hacia -Z (North) -> parte alta/sólida en -Z
def stair_outward_x(sx_s, upside_down=True):
    # Parte sólida hacia afuera en X (sx_s > 0 -> +X = 0; sx_s < 0 -> -X = 1)
    return {"weirdo_direction": 0 if sx_s > 0 else 1, "upside_down_bit": upside_down}

def stair_outward_z(sz_s, upside_down=True):
    # Parte sólida hacia afuera en Z (sz_s > 0 -> +Z = 2; sz_s < 0 -> -Z = 3)
    return {"weirdo_direction": 2 if sz_s > 0 else 3, "upside_down_bit": upside_down}


THEMES = [
    {
        "key": "madera",
        "chest": "cofre_ruleta:cofre_madera",
        "center_ore": ("minecraft:copper_ore", {}),
        "floor_main": ("minecraft:oak_planks", {}),
        "floor_alt": ("minecraft:spruce_planks", {}),
        "floor_accent": ("minecraft:stripped_oak_log", {"pillar_axis": "y"}),
        "floor_ring": ("minecraft:dark_oak_planks", {}),
        "floor_diag": ("minecraft:chiseled_stone_bricks", {}),
        "floor_glow": ("minecraft:shroomlight", {}),
        "wall_low": ("minecraft:stone_bricks", {}),
        "wall_mid": ("minecraft:stripped_spruce_log", {"pillar_axis": "y"}),
        "wall_out": ("minecraft:dark_oak_planks", {}),
        "stairs_id": "minecraft:spruce_stairs",
        "slab_bot": ("minecraft:dark_oak_slab", {"minecraft:vertical_half": "bottom"}),
        "slab_top": ("minecraft:dark_oak_slab", {"minecraft:vertical_half": "top"}),
        "post": ("minecraft:spruce_fence", {}),
        "light_top": ("minecraft:lantern", {"hanging": False}),
        "light_hang": ("minecraft:lantern", {"hanging": True}),
    },
    {
        "key": "hierro",
        "chest": "cofre_ruleta:cofre_hierro",
        "center_ore": ("minecraft:iron_ore", {}),
        "floor_main": ("minecraft:polished_diorite", {}),
        "floor_alt": ("minecraft:polished_andesite", {}),
        "floor_accent": ("minecraft:smooth_stone", {}),
        "floor_ring": ("minecraft:polished_deepslate", {}),
        "floor_diag": ("minecraft:chiseled_stone_bricks", {}),
        "floor_glow": ("minecraft:sea_lantern", {}),
        "wall_low": ("minecraft:polished_deepslate", {}),
        "wall_mid": ("minecraft:stone_bricks", {}),
        "wall_out": ("minecraft:polished_diorite", {}),
        "stairs_id": "minecraft:polished_deepslate_stairs",
        "slab_bot": ("minecraft:smooth_stone_slab", {"minecraft:vertical_half": "bottom"}),
        "slab_top": ("minecraft:smooth_stone_slab", {"minecraft:vertical_half": "top"}),
        "post": ("minecraft:iron_bars", {}),
        "light_top": ("minecraft:soul_lantern", {"hanging": False}),
        "light_hang": ("minecraft:soul_lantern", {"hanging": True}),
    },
    {
        "key": "oro",
        "chest": "cofre_ruleta:cofre_oro",
        "center_ore": ("minecraft:gold_ore", {}),
        "floor_main": ("minecraft:smooth_sandstone", {}),
        "floor_alt": ("minecraft:cut_sandstone", {}),
        "floor_accent": ("minecraft:chiseled_sandstone", {}),
        "floor_ring": ("minecraft:polished_blackstone_bricks", {}),
        "floor_diag": ("minecraft:gilded_blackstone", {}),
        "floor_glow": ("minecraft:ochre_froglight", {"pillar_axis": "y"}),
        "wall_low": ("minecraft:polished_blackstone_bricks", {}),
        "wall_mid": ("minecraft:gilded_blackstone", {}),
        "wall_out": ("minecraft:chiseled_sandstone", {}),
        "stairs_id": "minecraft:polished_blackstone_brick_stairs",
        "slab_bot": ("minecraft:sandstone_slab", {"minecraft:vertical_half": "bottom"}),
        "slab_top": ("minecraft:sandstone_slab", {"minecraft:vertical_half": "top"}),
        "post": ("minecraft:blackstone_wall", {}),
        "light_top": ("minecraft:lantern", {"hanging": False}),
        "light_hang": ("minecraft:lantern", {"hanging": True}),
    },
    {
        "key": "diamante",
        "chest": "cofre_ruleta:cofre_diamante",
        "center_ore": ("minecraft:diamond_ore", {}),
        "floor_main": ("minecraft:prismarine_bricks", {}),
        "floor_alt": ("minecraft:prismarine", {}),
        "floor_accent": ("minecraft:warped_planks", {}),
        "floor_ring": ("minecraft:dark_prismarine", {}),
        "floor_diag": ("minecraft:stripped_warped_stem", {"pillar_axis": "y"}),
        "floor_glow": ("minecraft:sea_lantern", {}),
        "wall_low": ("minecraft:dark_prismarine", {}),
        "wall_mid": ("minecraft:prismarine_bricks", {}),
        "wall_out": ("minecraft:prismarine", {}),
        "stairs_id": "minecraft:dark_prismarine_stairs",
        "slab_bot": ("minecraft:prismarine_brick_slab", {"minecraft:vertical_half": "bottom"}),
        "slab_top": ("minecraft:prismarine_brick_slab", {"minecraft:vertical_half": "top"}),
        "post": ("minecraft:prismarine_wall", {}),
        "light_top": ("minecraft:soul_lantern", {"hanging": False}),
        "light_hang": ("minecraft:soul_lantern", {"hanging": True}),
    },
    {
        "key": "amatista",
        "chest": "cofre_ruleta:cofre_amatista",
        "center_ore": ("minecraft:ancient_debris", {}),
        "floor_main": ("minecraft:polished_deepslate", {}),
        "floor_alt": ("minecraft:deepslate_bricks", {}),
        "floor_accent": ("minecraft:purpur_block", {}),
        "floor_ring": ("minecraft:obsidian", {}),
        "floor_diag": ("minecraft:crying_obsidian", {}),
        "floor_glow": ("minecraft:pearlescent_froglight", {"pillar_axis": "y"}),
        "wall_low": ("minecraft:deepslate_tiles", {}),
        "wall_mid": ("minecraft:crying_obsidian", {}),
        "wall_out": ("minecraft:obsidian", {}),
        "stairs_id": "minecraft:deepslate_tile_stairs",
        "slab_bot": ("minecraft:deepslate_tile_slab", {"minecraft:vertical_half": "bottom"}),
        "slab_top": ("minecraft:deepslate_tile_slab", {"minecraft:vertical_half": "top"}),
        "post": ("minecraft:deepslate_tile_wall", {}),
        "light_top": ("minecraft:end_rod", {"facing_direction": 1}),
        "light_hang": ("minecraft:soul_lantern", {"hanging": True}),
    },
]


def build_arena_grid(theme):
    S = 17
    H = 8
    C = 8
    grid = {}
    AIR = ("minecraft:air", {})

    def inside_floor(x, z):
        dx, dz = abs(x - C), abs(z - C)
        return dx <= 6 and dz <= 6 and (dx + dz) <= 9

    def is_floor_edge(x, z):
        if not inside_floor(x, z):
            return False
        for nx, nz in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if not inside_floor(nx, nz):
                return True
        return False

    # 1. Aire despejado sobre la plaza y sus curvas salientes (SIN TECHO)
    for x in range(S):
        for z in range(S):
            dx, dz = abs(x - C), abs(z - C)
            if dx <= 7 and dz <= 7 and (dx + dz) <= 13:
                for y in range(1, H):
                    grid[(x, y, z)] = AIR

    # 2. PISO ÚNICO (y = 0) al ras del ambiente — diseño ceremonial en estrella de 8 puntas
    for x in range(S):
        for z in range(S):
            if not inside_floor(x, z):
                continue
            dx, dz = abs(x - C), abs(z - C)
            man = dx + dz
            cheb = max(dx, dz)

            if dx == 0 and dz == 0:
                # ÚNICO BLOQUE DE ORE EN TODA LA ESTRUCTURA (exactamente debajo del cofre)
                grid[(x, 0, z)] = theme["center_ore"]
            elif is_floor_edge(x, z):
                # Marco exterior + alfombra de entrada en N/S/E/W
                if dx == 0 or dz == 0:
                    grid[(x, 0, z)] = theme["floor_glow"]
                elif dx == 1 or dz == 1:
                    grid[(x, 0, z)] = theme["floor_accent"]
                else:
                    grid[(x, 0, z)] = theme["floor_ring"]
            elif cheb == 1:
                # Anillo central enmarcando el ore único y el cofre
                grid[(x, 0, z)] = theme["floor_diag"] if (dx == 1 and dz == 1) else theme["floor_ring"]
            elif (dx == 3 and dz == 3) or (dx == 0 and dz == 3) or (dz == 0 and dx == 3):
                # 8 focos luminosos simétricos (4 cardinales + 4 diagonales)
                grid[(x, 0, z)] = theme["floor_glow"]
            elif dx == 0 or dz == 0:
                # Rayos cardinales de la brújula
                grid[(x, 0, z)] = theme["floor_accent"] if man % 2 == 0 else theme["floor_ring"]
            elif dx == dz:
                # Rayos diagonales hacia las 4 esquinas curvas
                grid[(x, 0, z)] = theme["floor_diag"]
            elif man == 5:
                # Octágono / rombo interior contrastado
                grid[(x, 0, z)] = theme["floor_accent"]
            elif cheb == 5 or man == 8:
                # Borde interior siguiendo el contorno curvo
                grid[(x, 0, z)] = theme["floor_alt"]
            else:
                # Mosaico ajedrezado limpio
                grid[(x, 0, z)] = theme["floor_main"] if (x + z) % 2 == 0 else theme["floor_alt"]

    # 3. ARQUITECTURA EN LOS 4 CUADRANTES: entradas estilizadas + esquinas curvadas HACIA AFUERA
    for sx_s in (-1, 1):
        for sz_s in (-1, 1):
            def put(dx, y, dz, blk):
                grid[(C + sx_s * dx, y, C + sz_s * dz)] = blk

            st_x = (theme["stairs_id"], stair_outward_x(sx_s, upside_down=True))
            st_z = (theme["stairs_id"], stair_outward_z(sz_s, upside_down=True))
            st_x_up = (theme["stairs_id"], stair_outward_x(sx_s, upside_down=False))
            st_z_up = (theme["stairs_id"], stair_outward_z(sz_s, upside_down=False))

            # --- PILARES DE ENTRADA (esbeltos y elegantes flanqueando cada acceso de 3 bloques) ---
            put(2, 1, 6, theme["wall_low"])
            put(2, 2, 6, theme["post"])
            put(2, 3, 6, theme["slab_bot"])

            put(6, 1, 2, theme["wall_low"])
            put(6, 2, 2, theme["post"])
            put(6, 3, 2, theme["slab_bot"])

            # --- ESQUINA CURVA ABRIÉNDOSE SUAVEMENTE HACIA AFUERA (efecto pétalo / corona) ---
            # Nivel y = 1 (base pegada al borde curvo del piso: dx+dz == 9)
            put(3, 1, 6, theme["wall_low"])
            put(4, 1, 5, theme["wall_low"])
            put(5, 1, 4, theme["wall_low"])
            put(6, 1, 3, theme["wall_low"])

            # Pequeño remate interior en el suelo de la curva (dx=4, dz=4 -> zócalo sutil con escalera)
            put(4, 1, 4, theme["slab_bot"])

            # Nivel y = 2: transición suave hacia afuera con ESCALERAS INVERTIDAS (dx+dz == 9..10)
            put(3, 2, 6, st_z)              # se inclina hacia afuera en Z
            put(6, 2, 3, st_x)              # se inclina hacia afuera en X
            put(4, 2, 5, st_z)              # curva interior en voladizo
            put(5, 2, 4, st_x)
            put(4, 2, 6, theme["wall_mid"]) # cuerpo saliente 1 bloque hacia afuera
            put(5, 2, 5, theme["wall_mid"])
            put(6, 2, 4, theme["wall_mid"])

            # Nivel y = 3: el arco se abre MÁS hacia afuera (dx+dz == 11) con curvas de escalera
            put(3, 3, 6, theme["slab_bot"])
            put(6, 3, 3, theme["slab_bot"])
            put(4, 3, 6, st_z)              # sigue abriéndose hacia afuera en Z
            put(6, 3, 4, st_x)              # sigue abriéndose hacia afuera en X
            put(4, 3, 7, theme["slab_top"]) # aleta lateral externa
            put(7, 3, 4, theme["slab_top"])
            put(5, 3, 6, theme["wall_out"]) # cuerpo curvo exterior
            put(6, 3, 5, theme["wall_out"])
            put(5, 3, 5, theme["slab_top"]) # transición suave bajo el arco

            # Nivel y = 4: punta curva exterior abriéndose al cielo (dx=6, dz=6 y brazos en 5,7 / 7,5)
            put(6, 4, 6, theme["wall_out"])
            put(5, 4, 6, st_x_up)           # escalera inclinada estilizando el ala hacia la punta
            put(6, 4, 5, st_z_up)
            put(5, 4, 7, theme["slab_bot"]) # aletas externas prolongando la curva hacia afuera
            put(7, 4, 5, theme["slab_bot"])
            put(6, 5, 6, theme["light_top"]) # farol/vara coronando la punta curva

            # Linterna colgante bajo el arco de y=3 en la cara interior (5,5 tiene slab_top arriba en y=3,
            # así que en (5,3,6)/(6,3,5) hay bloques y en (5,2,6)/(6,2,5) aire libre debajo para colgar!)
            put(5, 2, 6, theme["light_hang"])
            put(6, 2, 5, theme["light_hang"])

    # 4. Cofre Ruleta justo en el centro encima del bloque de ore único (y = 1)
    grid[(C, 1, C)] = (theme["chest"], {"minecraft:cardinal_direction": "south"})

    return S, H, S, grid


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def generate_structures_and_worldgen():
    struct_dir = os.path.join(BP, "structures", "cofre_ruleta")
    os.makedirs(struct_dir, exist_ok=True)

    for theme in THEMES:
        sx, sy, sz, grid = build_arena_grid(theme)
        raw = build_mcstructure_bytes(sx, sy, sz, grid)
        out_path = os.path.join(struct_dir, f"arena_{theme['key']}.mcstructure")
        with open(out_path, "wb") as f:
            f.write(raw)
        ore_name = theme["center_ore"][0]
        ore_count = sum(1 for v in grid.values() if v[0] == ore_name)
        assert ore_count == 1, f"Se esperaba 1 ore en {theme['key']}, hay {ore_count}"
        print(f"OK: arena_{theme['key']}.mcstructure ({len(raw)} B, {sx}x{sy}x{sz}) | ore unico: {ore_name} x{ore_count}")

    template_pool = {
        "format_version": "1.21.100",
        "minecraft:template_pool": {
            "description": {
                "identifier": "cofre_ruleta:arenas_pool"
            },
            "elements": [
                {
                    "element": {
                        "element_type": "minecraft:single_pool_element",
                        "location": f"cofre_ruleta/arena_{t['key']}",
                        "projection": "rigid"
                    },
                    "weight": 1
                }
                for t in THEMES
            ]
        }
    }
    write_json(os.path.join(BP, "worldgen", "template_pools", "arenas_pool.json"), template_pool)

    jigsaw_structure = {
        "format_version": "1.21.100",
        "minecraft:jigsaw": {
            "description": {
                "identifier": "cofre_ruleta:arena"
            },
            "biome_filters": [
                {
                    "all_of": [
                        {"test": "has_biome_tag", "operator": "==", "value": "overworld"},
                        {"test": "has_biome_tag", "operator": "!=", "value": "ocean"},
                        {"test": "has_biome_tag", "operator": "!=", "value": "deep_ocean"},
                        {"test": "has_biome_tag", "operator": "!=", "value": "river"}
                    ]
                }
            ],
            "step": "surface_structures",
            "terrain_adaptation": "beard_thin",
            "start_pool": "cofre_ruleta:arenas_pool",
            "max_depth": 1,
            "start_height": {
                "type": "constant",
                "value": {
                    "absolute": -1
                }
            },
            "heightmap_projection": "world_surface"
        }
    }
    write_json(os.path.join(BP, "worldgen", "structures", "arena.json"), jigsaw_structure)

    structure_set = {
        "format_version": "1.21.100",
        "minecraft:structure_set": {
            "description": {
                "identifier": "cofre_ruleta:arenas"
            },
            "placement": {
                "type": "minecraft:random_spread",
                "salt": 74829103,
                "separation": 8,
                "spacing": 34,
                "spread_type": "linear"
            },
            "structures": [
                {
                    "structure": "cofre_ruleta:arena",
                    "weight": 1
                }
            ]
        }
    }
    write_json(os.path.join(BP, "worldgen", "structure_sets", "arenas.json"), structure_set)
    print("OK: Worldgen Jigsaw final generado.")


if __name__ == "__main__":
    generate_structures_and_worldgen()
