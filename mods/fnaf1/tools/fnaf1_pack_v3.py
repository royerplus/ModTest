"""
Generador v3 de muebles 3D interactivos y detalles para FNAF 1:
  - Texturas + modelos + bloques:
      1. fnaf1:mesa_fiesta   -> Mesa con mantel blanco, faldón con borde ajedrezado rojo/negro y patas de acero
      2. fnaf1:pizza_mesa    -> Pizza de pepperoni en bandeja + vaso de refresco rojo + gorrito de cumpleaños
      3. fnaf1:silla_fiesta  -> Silla de pizzería 3D con asiento y respaldo acolchado rojo (¡SENTABLE!)
      4. fnaf1:silla_oficina -> Silla giratoria negra de oficina con respaldo alto y ruedas (¡SENTABLE!)
  - Entidad invisible montable:
      5. fnaf1:asiento       -> Entidad rideable (1 asiento) usada al hacer clic derecho en cualquier silla
"""

import os
import json
import random
from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")
TEX_B = os.path.join(RP, "textures", "fnaf1", "blocks")


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(round(v))))


def add_noise(img, amount=6, seed=7):
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            d = rng.randint(-amount, amount)
            px[x, y] = (clamp(r + d), clamp(g + d), clamp(b + d), a)
    return img


def cardinal_perms():
    return [
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'north'", "components": {"minecraft:transformation": {"rotation": [0, 0, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'east'",  "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'south'", "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'west'",  "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
    ]


# ─────────────────────────────────────────────────────────────
# 1. TEXTURAS PIXEL-ART DE MUEBLES Y PIZZAS
# ─────────────────────────────────────────────────────────────
def build_v3_textures():
    os.makedirs(TEX_B, exist_ok=True)

    # A) MESA DE FIESTA (32x32):
    #    - Top mantel blanco/crema con estrella/borde sutil (0..15, 0..15)
    #    - Faldón lateral del mantel con franja roja + ajedrezado blanco/negro FNAF! (0..15, 16..23)
    #    - Metal de pata gris oscuro (16..31, 0..15)
    m = Image.new("RGBA", (32, 32), (225, 222, 214, 255))
    dm = ImageDraw.Draw(m)
    # Top mantel blanco-crema con rayita roja fina
    dm.rectangle([0, 0, 15, 15], fill=(230, 226, 218, 255))
    dm.rectangle([0, 0, 15, 15], outline=(204, 198, 188, 255))
    # Faldón lateral (0..15, 16..23): blanco arriba, línea roja, ajedrezado B/N abajo!
    dm.rectangle([0, 16, 15, 17], fill=(224, 220, 212, 255))
    dm.rectangle([0, 18, 15, 19], fill=(176, 32, 36, 255))
    for col in range(8):
        c1 = (228, 226, 220, 255) if col % 2 == 0 else (24, 24, 28, 255)
        c2 = (24, 24, 28, 255) if col % 2 == 0 else (228, 226, 220, 255)
        dm.rectangle([col * 2, 20, col * 2 + 1, 21], fill=c1)
        dm.rectangle([col * 2, 22, col * 2 + 1, 23], fill=c2)
    # Patas metálicas (16..31, 0..15)
    dm.rectangle([16, 0, 31, 15], fill=(64, 68, 76, 255))
    dm.line([(16, 0), (16, 15)], fill=(96, 102, 114, 255))
    dm.line([(31, 0), (31, 15)], fill=(36, 38, 44, 255))
    add_noise(m, 5, seed=201)
    m.save(os.path.join(TEX_B, "mesa_fiesta.png"))

    # B) PIZZA DE PEPPERONI + VASO + GORRITO DE CUMPLEAÑOS (32x32):
    #    - Pizza redonda vista desde arriba (0..15, 0..15) con masa dorada, queso amarillo y pepperonis rojos!
    #    - Borde/caja de cartón y bandeja metálica (16..31, 0..15)
    #    - Vaso rojo de refresco con rayas blancas + popote (0..15, 16..31)
    #    - Gorrito de cumpleaños de colores (16..31, 16..31)
    pz = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    dp = ImageDraw.Draw(pz)
    # Bandeja metálica + pizza circular (0..15, 0..15)
    dp.rectangle([0, 0, 15, 15], fill=(168, 174, 182, 255))
    dp.ellipse([1, 1, 14, 14], fill=(198, 138, 66, 255))   # borde masa
    dp.ellipse([2, 2, 13, 13], fill=(238, 198, 62, 255))   # queso derretido
    # Líneas de rebanadas sutiles
    dp.line([(7, 2), (7, 13)], fill=(208, 162, 42, 255))
    dp.line([(2, 7), (13, 7)], fill=(208, 162, 42, 255))
    # Pepperonis rojos bien visibles!
    for px_i, py_i in [(4, 4), (10, 4), (4, 10), (10, 10), (6, 9), (9, 6), (6, 5)]:
        dp.rectangle([px_i, py_i, px_i + 1, py_i + 1], fill=(182, 34, 28, 255))
    # Borde metálico / caja (16..31, 0..15)
    dp.rectangle([16, 0, 31, 15], fill=(152, 158, 168, 255))
    dp.rectangle([16, 12, 31, 15], fill=(110, 115, 124, 255))
    # Vaso de refresco rojo/blanco (0..15, 16..31)
    dp.rectangle([0, 16, 15, 31], fill=(215, 42, 46, 255))
    dp.rectangle([0, 16, 15, 18], fill=(242, 240, 236, 255)) # tapa blanca
    for x in range(1, 15, 4):
        dp.rectangle([x, 19, x + 1, 31], fill=(240, 236, 228, 255))
    # Gorrito de fiesta azul/amarillo/morado a rayas (16..31, 16..31)
    dp.rectangle([16, 16, 31, 31], fill=(56, 132, 228, 255))
    for y in range(18, 32, 4):
        dp.rectangle([16, y, 31, y + 1], fill=(245, 206, 48, 255))
    dp.rectangle([16, 16, 31, 17], fill=(240, 82, 145, 255)) # pompón arriba
    add_noise(pz, 4, seed=202)
    pz.save(os.path.join(TEX_B, "pizza_mesa.png"))

    # C) SILLA DE FIESTA ROJA CON ACERO (32x32):
    sf = Image.new("RGBA", (32, 32), (0, 0, 0, 255))
    ds = ImageDraw.Draw(sf)
    # Cojín rojo vinilo acolchado (0..15, 0..31)
    ds.rectangle([0, 0, 15, 31], fill=(174, 34, 38, 255))
    ds.rectangle([1, 1, 14, 14], outline=(206, 62, 66, 255))
    ds.rectangle([1, 17, 14, 30], outline=(132, 22, 26, 255))
    # Marco y patas cromadas (16..31, 0..31)
    ds.rectangle([16, 0, 31, 31], fill=(118, 124, 134, 255))
    ds.line([(16, 0), (16, 31)], fill=(158, 164, 176, 255))
    ds.line([(31, 0), (31, 31)], fill=(64, 68, 76, 255))
    add_noise(sf, 5, seed=203)
    sf.save(os.path.join(TEX_B, "silla_fiesta.png"))

    # D) SILLA GIRATORIA DE OFICINA NEGRA (32x32):
    so = Image.new("RGBA", (32, 32), (0, 0, 0, 255))
    do = ImageDraw.Draw(so)
    # Cuero negro / gris oscuro acolchado (0..15, 0..31)
    do.rectangle([0, 0, 15, 31], fill=(34, 36, 42, 255))
    do.rectangle([2, 2, 13, 13], outline=(58, 62, 70, 255))
    do.rectangle([2, 18, 13, 29], outline=(52, 56, 64, 255))
    # Base y pistón metálico gris oscuro (16..31, 0..31)
    do.rectangle([16, 0, 31, 31], fill=(66, 70, 78, 255))
    do.line([(16, 0), (16, 31)], fill=(96, 102, 114, 255))
    add_noise(so, 4, seed=204)
    so.save(os.path.join(TEX_B, "silla_oficina.png"))


# ─────────────────────────────────────────────────────────────
# 2. MODELOS 3D + BLOQUES + ENTIDAD ASIENTO MONTABLE
# ─────────────────────────────────────────────────────────────
def build_v3_blocks_and_seat():
    # A) MESA DE FIESTA 3D (fnaf1:mesa_fiesta)
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_mesa_fiesta.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_mesa_fiesta", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "mesa", "pivot": [0, 0, 0],
                "cubes": [
                    # Tablero + faldón del mantel (16x5x16 arriba -> encaja perfecto en filas largas de mesas!)
                    {"origin": [-8, 11, -8], "size": [16, 5, 16], "uv": {
                        "up":    {"uv": [0, 0], "uv_size": [16, 16]},
                        "down":  {"uv": [16, 0], "uv_size": [16, 16]},
                        "north": {"uv": [0, 16], "uv_size": [16, 8]},
                        "south": {"uv": [0, 16], "uv_size": [16, 8]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 8]},
                        "west":  {"uv": [0, 16], "uv_size": [16, 8]}
                    }},
                    # Pata central robusta metálica + base
                    {"origin": [-2, 1, -2], "size": [4, 10, 4], "uv": {
                        "north": {"uv": [16, 0], "uv_size": [8, 16]}, "south": {"uv": [16, 0], "uv_size": [8, 16]},
                        "east":  {"uv": [16, 0], "uv_size": [8, 16]}, "west":  {"uv": [16, 0], "uv_size": [8, 16]},
                        "up":    {"uv": [16, 0], "uv_size": [8, 8]},  "down":  {"uv": [16, 0], "uv_size": [8, 8]}
                    }},
                    {"origin": [-5, 0, -5], "size": [10, 1.2, 10], "uv": {
                        "north": {"uv": [16, 0], "uv_size": [16, 4]}, "south": {"uv": [16, 0], "uv_size": [16, 4]},
                        "east":  {"uv": [16, 0], "uv_size": [16, 4]}, "west":  {"uv": [16, 0], "uv_size": [16, 4]},
                        "up":    {"uv": [16, 0], "uv_size": [16, 16]},"down":  {"uv": [16, 0], "uv_size": [16, 16]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "mesa_fiesta.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {"identifier": "fnaf1:mesa_fiesta", "menu_category": {"category": "items"}},
            "components": {
                "minecraft:display_name": "Mesa de Fiesta FNAF",
                "minecraft:geometry": "geometry.fnaf1_mesa_fiesta",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_mesa_fiesta", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.8},
                "minecraft:light_dampening": 0
            }
        }
    })

    # B) PIZZA DE PEPPERONI + VASO + GORRITO DE FIESTA (fnaf1:pizza_mesa)
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_pizza_mesa.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_pizza_mesa", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "pizza", "pivot": [0, 0, 0],
                "cubes": [
                    # Bandeja con pizza redonda de pepperoni (10 x 1.2 x 10)
                    {"origin": [-6.5, 0, -5], "size": [10, 1.3, 10], "uv": {
                        "up":    {"uv": [0, 0], "uv_size": [16, 16]},
                        "down":  {"uv": [16, 0], "uv_size": [16, 16]},
                        "north": {"uv": [16, 0], "uv_size": [16, 4]}, "south": {"uv": [16, 0], "uv_size": [16, 4]},
                        "east":  {"uv": [16, 0], "uv_size": [16, 4]}, "west":  {"uv": [16, 0], "uv_size": [16, 4]}
                    }},
                    # Vaso rojo de refresco al lado
                    {"origin": [4.2, 0, -4.5], "size": [2.8, 4.5, 2.8], "uv": {
                        "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                        "up":    {"uv": [0, 16], "uv_size": [16, 4]},  "down":  {"uv": [0, 16], "uv_size": [16, 4]}
                    }},
                    # Gorrito de cumpleaños (pirámide escalonada 2 pisos)
                    {"origin": [3.8, 0, 1.5], "size": [3.6, 2.5, 3.6], "uv": {
                        "north": {"uv": [16, 20], "uv_size": [16, 12]}, "south": {"uv": [16, 20], "uv_size": [16, 12]},
                        "east":  {"uv": [16, 20], "uv_size": [16, 12]}, "west":  {"uv": [16, 20], "uv_size": [16, 12]},
                        "up":    {"uv": [16, 16], "uv_size": [16, 16]}, "down":  {"uv": [16, 16], "uv_size": [16, 16]}
                    }},
                    {"origin": [4.6, 2.5, 2.3], "size": [2.0, 2.5, 2.0], "uv": {
                        "north": {"uv": [16, 16], "uv_size": [16, 12]}, "south": {"uv": [16, 16], "uv_size": [16, 12]},
                        "east":  {"uv": [16, 16], "uv_size": [16, 12]}, "west":  {"uv": [16, 16], "uv_size": [16, 12]},
                        "up":    {"uv": [16, 16], "uv_size": [16, 4]},  "down":  {"uv": [16, 16], "uv_size": [16, 4]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "pizza_mesa.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:pizza_mesa",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Pizza y Fiesta FNAF",
                "minecraft:geometry": "geometry.fnaf1_pizza_mesa",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_pizza_mesa", "render_method": "opaque"}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-7, 0, -5], "size": [14, 5, 10]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.3},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms()
        }
    })

    # C) SILLA DE FIESTA 3D SENTABLE (fnaf1:silla_fiesta)
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_silla_fiesta.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_silla_fiesta", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "silla", "pivot": [0, 0, 0],
                "cubes": [
                    # Asiento acolchado rojo
                    {"origin": [-5.5, 6.5, -5.5], "size": [11, 2.2, 11], "uv": {
                        "up": {"uv": [0, 0], "uv_size": [16, 16]}, "down": {"uv": [0, 16], "uv_size": [16, 16]},
                        "north": {"uv": [0, 0], "uv_size": [16, 6]}, "south": {"uv": [0, 0], "uv_size": [16, 6]},
                        "east":  {"uv": [0, 0], "uv_size": [16, 6]}, "west":  {"uv": [0, 0], "uv_size": [16, 6]}
                    }},
                    # Respaldo rojo (en la parte trasera +Z para que mire hacia -Z!)
                    {"origin": [-5.5, 10.5, 3.8], "size": [11, 5.5, 2], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 0], "uv_size": [4, 16]},  "west":  {"uv": [0, 0], "uv_size": [4, 16]},
                        "up":    {"uv": [0, 0], "uv_size": [16, 4]},  "down":  {"uv": [0, 0], "uv_size": [16, 4]}
                    }},
                    # 4 patas cromadas + 2 barras de respaldo
                    {"origin": [-5, 0, -5], "size": [1.5, 6.5, 1.5], "uv": {"north": {"uv": [16, 0], "uv_size": [8, 16]}, "south": {"uv": [16, 0], "uv_size": [8, 16]}, "east": {"uv": [16, 0], "uv_size": [8, 16]}, "west": {"uv": [16, 0], "uv_size": [8, 16]}, "up": {"uv": [16, 0], "uv_size": [8, 8]}, "down": {"uv": [16, 0], "uv_size": [8, 8]}}},
                    {"origin": [3.5, 0, -5], "size": [1.5, 6.5, 1.5], "uv": {"north": {"uv": [16, 0], "uv_size": [8, 16]}, "south": {"uv": [16, 0], "uv_size": [8, 16]}, "east": {"uv": [16, 0], "uv_size": [8, 16]}, "west": {"uv": [16, 0], "uv_size": [8, 16]}, "up": {"uv": [16, 0], "uv_size": [8, 8]}, "down": {"uv": [16, 0], "uv_size": [8, 8]}}},
                    {"origin": [-5, 0, 3.8], "size": [1.5, 11, 1.5], "uv": {"north": {"uv": [16, 0], "uv_size": [8, 16]}, "south": {"uv": [16, 0], "uv_size": [8, 16]}, "east": {"uv": [16, 0], "uv_size": [8, 16]}, "west": {"uv": [16, 0], "uv_size": [8, 16]}, "up": {"uv": [16, 0], "uv_size": [8, 8]}, "down": {"uv": [16, 0], "uv_size": [8, 8]}}},
                    {"origin": [3.5, 0, 3.8], "size": [1.5, 11, 1.5], "uv": {"north": {"uv": [16, 0], "uv_size": [8, 16]}, "south": {"uv": [16, 0], "uv_size": [8, 16]}, "east": {"uv": [16, 0], "uv_size": [8, 16]}, "west": {"uv": [16, 0], "uv_size": [8, 16]}, "up": {"uv": [16, 0], "uv_size": [8, 8]}, "down": {"uv": [16, 0], "uv_size": [8, 8]}}}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "silla_fiesta.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:silla_fiesta",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Silla de Fiesta FNAF",
                "minecraft:geometry": "geometry.fnaf1_silla_fiesta",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_silla_fiesta", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-5.5, 0, -5.5], "size": [11, 9, 11]},
                "minecraft:selection_box": {"origin": [-5.5, 0, -5.5], "size": [11, 16, 11]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.6},
                "minecraft:light_dampening": 0,
                "fnaf1:silla_cc": {}
            },
            "permutations": cardinal_perms()
        }
    })

    # D) SILLA GIRATORIA DE OFICINA NEGRA 3D SENTABLE (fnaf1:silla_oficina)
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_silla_oficina.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_silla_oficina", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "chair", "pivot": [0, 0, 0],
                "cubes": [
                    # Base en cruz con ruedas
                    {"origin": [-6, 0, -1], "size": [12, 1.5, 2], "uv": {"north": {"uv": [16, 0], "uv_size": [16, 6]}, "south": {"uv": [16, 0], "uv_size": [16, 6]}, "east": {"uv": [16, 0], "uv_size": [6, 6]}, "west": {"uv": [16, 0], "uv_size": [6, 6]}, "up": {"uv": [16, 0], "uv_size": [16, 6]}, "down": {"uv": [16, 0], "uv_size": [16, 6]}}},
                    {"origin": [-1, 0, -6], "size": [2, 1.5, 12], "uv": {"north": {"uv": [16, 0], "uv_size": [6, 6]}, "south": {"uv": [16, 0], "uv_size": [6, 6]}, "east": {"uv": [16, 0], "uv_size": [16, 6]}, "west": {"uv": [16, 0], "uv_size": [16, 6]}, "up": {"uv": [16, 0], "uv_size": [6, 16]}, "down": {"uv": [16, 0], "uv_size": [6, 16]}}},
                    # Pistón central
                    {"origin": [-1.2, 1.5, -1.2], "size": [2.4, 5.5, 2.4], "uv": {"north": {"uv": [16, 0], "uv_size": [8, 16]}, "south": {"uv": [16, 0], "uv_size": [8, 16]}, "east": {"uv": [16, 0], "uv_size": [8, 16]}, "west": {"uv": [16, 0], "uv_size": [8, 16]}, "up": {"uv": [16, 0], "uv_size": [8, 8]}, "down": {"uv": [16, 0], "uv_size": [8, 8]}}},
                    # Asiento acolchado negro
                    {"origin": [-6, 7, -6], "size": [12, 2.5, 12], "uv": {
                        "up": {"uv": [0, 0], "uv_size": [16, 16]}, "down": {"uv": [0, 16], "uv_size": [16, 16]},
                        "north": {"uv": [0, 0], "uv_size": [16, 8]}, "south": {"uv": [0, 0], "uv_size": [16, 8]},
                        "east":  {"uv": [0, 0], "uv_size": [16, 8]}, "west":  {"uv": [0, 0], "uv_size": [16, 8]}
                    }},
                    # Reposabrazos izquierdo y derecho
                    {"origin": [-6.5, 9.5, -4], "size": [1.5, 3, 8], "uv": {"north": {"uv": [16, 0], "uv_size": [8, 8]}, "south": {"uv": [16, 0], "uv_size": [8, 8]}, "east": {"uv": [16, 0], "uv_size": [16, 8]}, "west": {"uv": [16, 0], "uv_size": [16, 8]}, "up": {"uv": [0, 0], "uv_size": [8, 16]}, "down": {"uv": [16, 0], "uv_size": [8, 16]}}},
                    {"origin": [5, 9.5, -4], "size": [1.5, 3, 8], "uv": {"north": {"uv": [16, 0], "uv_size": [8, 8]}, "south": {"uv": [16, 0], "uv_size": [8, 8]}, "east": {"uv": [16, 0], "uv_size": [16, 8]}, "west": {"uv": [16, 0], "uv_size": [16, 8]}, "up": {"uv": [0, 0], "uv_size": [8, 16]}, "down": {"uv": [16, 0], "uv_size": [8, 16]}}},
                    # Respaldo ergonómico alto atrás (+Z)
                    {"origin": [-5.5, 9.5, 4], "size": [11, 6.5, 2.2], "uv": {
                        "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 0], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 0], "uv_size": [6, 16]},  "west":  {"uv": [0, 0], "uv_size": [6, 16]},
                        "up":    {"uv": [0, 0], "uv_size": [16, 6]},  "down":  {"uv": [0, 0], "uv_size": [16, 6]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "silla_oficina.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:silla_oficina",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Silla de Oficina FNAF",
                "minecraft:geometry": "geometry.fnaf1_silla_oficina",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_silla_oficina", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-6, 0, -6], "size": [12, 9.5, 12]},
                "minecraft:selection_box": {"origin": [-6, 0, -6], "size": [12, 16, 12]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.7},
                "minecraft:light_dampening": 0,
                "fnaf1:silla_cc": {}
            },
            "permutations": cardinal_perms()
        }
    })

    # E) ENTIDAD INVISIBLE MONTABLE `fnaf1:asiento` (para sentarse en cualquier silla!)
    write_json(os.path.join(BP, "entities", "asiento.json"), {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:asiento",
                "is_spawnable": False,
                "is_summonable": True
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_seat", "inanimate"]},
                "minecraft:collision_box": {"width": 0.0, "height": 0.0},
                "minecraft:health": {"value": 1, "max": 1},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:rideable": {
                    "seat_count": 1,
                    "family_types": ["player"],
                    "interact_text": "action.interact.sit",
                    "seats": [
                        {
                            "position": [0.0, 0.42, 0.0],
                            "lock_rider_rotation": 180
                        }
                    ]
                }
            }
        }
    })
    write_json(os.path.join(RP, "models", "entity", "fnaf1_asiento.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_asiento", "texture_width": 16, "texture_height": 16},
            "bones": [{"name": "r", "pivot": [0, 0, 0]}]
        }]
    })
    write_json(os.path.join(RP, "render_controllers", "fnaf1_asiento.render_controllers.json"), {
        "format_version": "1.10.0",
        "render_controllers": {
            "controller.render.fnaf1_asiento": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"]
            }
        }
    })
    write_json(os.path.join(RP, "entity", "asiento.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:asiento",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/fnaf1/blocks/invisible"},
                "geometry": {"default": "geometry.fnaf1_asiento"},
                "render_controllers": ["controller.render.fnaf1_asiento"]
            }
        }
    })

    # Actualizar terrain_texture.json, blocks.json y .lang
    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    tt = json.load(open(tt_path, encoding="utf-8"))
    tt["texture_data"].update({
        "fnaf1_mesa_fiesta":   {"textures": "textures/fnaf1/blocks/mesa_fiesta"},
        "fnaf1_pizza_mesa":    {"textures": "textures/fnaf1/blocks/pizza_mesa"},
        "fnaf1_silla_fiesta":  {"textures": "textures/fnaf1/blocks/silla_fiesta"},
        "fnaf1_silla_oficina": {"textures": "textures/fnaf1/blocks/silla_oficina"},
    })
    write_json(tt_path, tt)

    blk_path = os.path.join(RP, "blocks.json")
    blks = json.load(open(blk_path, encoding="utf-8"))
    blks.update({
        "fnaf1:mesa_fiesta":   {"sound": "cloth"},
        "fnaf1:pizza_mesa":    {"sound": "cloth"},
        "fnaf1:silla_fiesta":  {"sound": "metal"},
        "fnaf1:silla_oficina": {"sound": "metal"},
    })
    write_json(blk_path, blks)

    extra_lang = "\n".join([
        "tile.fnaf1:mesa_fiesta.name=Mesa de Fiesta FNAF",
        "tile.fnaf1:pizza_mesa.name=Pizza y Fiesta FNAF",
        "tile.fnaf1:silla_fiesta.name=Silla de Fiesta FNAF",
        "tile.fnaf1:silla_oficina.name=Silla de Oficina FNAF",
        "entity.fnaf1:asiento.name=",
        "action.hint.exit.fnaf1:asiento=",
        "action.hint.exit.console.fnaf1:asiento=",
        "action.hint.exit.scheme.fnaf1:asiento=",
        "action.hint.exit.raw.fnaf1:asiento=",
    ]) + "\n"
    for loc in ["es_ES.lang", "es_MX.lang", "en_US.lang"]:
        lp = os.path.join(RP, "texts", loc)
        cur = open(lp, encoding="utf-8").read()
        if "mesa_fiesta" not in cur:
            open(lp, "a", encoding="utf-8").write(extra_lang)

    print("OK: Muebles 3D (mesa_fiesta, pizza_mesa, silla_fiesta, silla_oficina) y entidad fnaf1:asiento generados.")


if __name__ == "__main__":
    build_v3_textures()
    build_v3_blocks_and_seat()
