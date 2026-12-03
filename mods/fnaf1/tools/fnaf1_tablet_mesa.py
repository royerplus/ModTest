"""
Generador del bloque 3D `fnaf1:tablet_mesa` (Tablet / Monitor de Cámaras sobre el escritorio):
  - Textura 32x32 (carcasa metálica oscura + pantalla CCTV verde oscuro con punto rojo REC y líneas de radar)
  - Geometría 3D elegante inclinada sobre el escritorio (11 x 1.8 x 8 u)
  - Bloque interactivo: clic izquierdo la recoge en tu mano (`fnaf1:tablet_camaras`) y volver a hacer clic izquierdo
    en el escritorio con la tablet en la mano la vuelve a colocar ahí mismo!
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


def cardinal_perms():
    return [
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'north'", "components": {"minecraft:transformation": {"rotation": [0, 0, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'east'",  "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'south'", "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'west'",  "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
    ]


def main():
    os.makedirs(TEX_B, exist_ok=True)
    img = Image.new("RGBA", (32, 32), (38, 42, 48, 255))
    d = ImageDraw.Draw(img)

    # Pantalla superior (0..15, 0..15): bisel oscuro + pantalla CCTV verde oscura + punto REC rojo + mini mapa blanco
    d.rectangle([0, 0, 15, 15], fill=(32, 35, 40, 255), outline=(66, 70, 78, 255))
    d.rectangle([2, 2, 13, 13], fill=(16, 36, 26, 255))
    # Líneas CRT
    for y in range(3, 13, 2):
        d.line([(2, y), (13, y)], fill=(24, 54, 38, 255))
    # Punto rojo REC esquina superior izquierda
    d.rectangle([3, 3, 4, 4], fill=(220, 36, 36, 255))
    # Mini cuadrito mapa esquina inferior derecha
    d.rectangle([9, 8, 12, 12], outline=(190, 224, 198, 255))
    d.point((11, 10), fill=(140, 236, 76, 255))

    # Carcasa metálica lateral/trasera (16..31, 0..31)
    d.rectangle([16, 0, 31, 31], fill=(44, 48, 56, 255))
    d.rectangle([17, 1, 30, 30], outline=(28, 30, 36, 255))
    d.rectangle([20, 12, 27, 16], fill=(64, 70, 80, 255)) # botón / soporte trasero

    # Parte inferior bisel frontal (0..15, 16..31)
    d.rectangle([0, 16, 15, 31], fill=(36, 40, 46, 255))
    d.rectangle([6, 22, 9, 25], fill=(92, 102, 114, 255)) # LED/botón home

    rng = random.Random(612)
    px = img.load()
    for y in range(32):
        for x in range(32):
            r, g, b, a = px[x, y]
            v = rng.randint(-4, 4)
            px[x, y] = (max(0, min(255, r + v)), max(0, min(255, g + v)), max(0, min(255, b + v)), a)

    img.save(os.path.join(TEX_B, "tablet_mesa.png"))

    # Geometría 3D elegante sobre el escritorio (ligeramente inclinada hacia el guardia!)
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_tablet_mesa.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_tablet_mesa", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "tablet", "pivot": [0, 0, 0],
                "cubes": [
                    # Base de goma / soporte pequeño
                    {"origin": [-4.5, 0.0, -2.5], "size": [9.0, 0.8, 5.0], "uv": {
                        "up": {"uv": [16, 0], "uv_size": [16, 16]}, "down": {"uv": [16, 0], "uv_size": [16, 16]},
                        "north": {"uv": [16, 0], "uv_size": [16, 4]}, "south": {"uv": [16, 0], "uv_size": [16, 4]},
                        "east": {"uv": [16, 0], "uv_size": [16, 4]}, "west": {"uv": [16, 0], "uv_size": [16, 4]}
                    }},
                    # Cuerpo principal de la tablet inclinado +22° hacia el jugador (pantalla mirando directo hacia acá!)
                    {"origin": [-5.8, 0.7, -4.0], "size": [11.6, 1.3, 8.2], "pivot": [0, 0.8, -3.5], "rotation": [22, 0, 0], "uv": {
                        "up":    {"uv": [16, 16], "uv_size": [-16, -16]},
                        "down":  {"uv": [16, 0],  "uv_size": [16, 16]},
                        "north": {"uv": [0, 16],  "uv_size": [16, 6]},
                        "south": {"uv": [0, 16],  "uv_size": [16, 6]},
                        "east":  {"uv": [16, 0],  "uv_size": [16, 6]},
                        "west":  {"uv": [16, 0],  "uv_size": [16, 6]}
                    }}
                ]
            }]
        }]
    })

    write_json(os.path.join(BP, "blocks", "tablet_mesa.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:tablet_mesa",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Monitor Tablet en Escritorio",
                "minecraft:geometry": "geometry.fnaf1_tablet_mesa",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_tablet_mesa", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-6, 0, -4.5], "size": [12, 3.0, 9]},
                "minecraft:selection_box": {"origin": [-6, 0, -4.5], "size": [12, 3.5, 9]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                "minecraft:loot": "loot_tables/fnaf1/empty.json",
                "minecraft:light_emission": 2,
                "minecraft:light_dampening": 0,
                "fnaf1:monitor_cc": {}
            },
            "permutations": cardinal_perms()
        }
    })

    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    tt = json.load(open(tt_path, encoding="utf-8"))
    tt["texture_data"]["fnaf1_tablet_mesa"] = {"textures": "textures/fnaf1/blocks/tablet_mesa"}
    write_json(tt_path, tt)

    blk_path = os.path.join(RP, "blocks.json")
    blks = json.load(open(blk_path, encoding="utf-8"))
    blks["fnaf1:tablet_mesa"] = {"sound": "metal"}
    write_json(blk_path, blks)

    for loc in ["es_ES.lang", "es_MX.lang", "en_US.lang"]:
        lp = os.path.join(RP, "texts", loc)
        cur = open(lp, encoding="utf-8").read()
        if "tablet_mesa" not in cur:
            open(lp, "a", encoding="utf-8").write("tile.fnaf1:tablet_mesa.name=Monitor Tablet en Escritorio\n")

    print("OK: Bloque 3D fnaf1:tablet_mesa generado.")


if __name__ == "__main__":
    main()
