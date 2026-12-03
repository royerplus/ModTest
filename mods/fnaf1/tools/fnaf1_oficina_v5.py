"""
Generador v5: Rediseño fiel de la Oficina de FNAF 1 + Música y Ambiente .ogg originales (public domain / procedural):
  1. 4 nuevos bloques decorativos 3D auténticos de la oficina de FNAF 1:
     - `fnaf1:lampara_oficina` -> Lámpara colgante de domo metálico con foco cálido brillante (light_emission: 8)
     - `fnaf1:vaso_papeles`    -> Vaso rojo/blanco Fazbear con popote + bolitas de papel arrugado y notas del escritorio
     - `fnaf1:basura_oficina`  -> Papelera metálica junto al escritorio llena de bolitas de papel arrugado
     - `fnaf1:altavoz_pared`   -> Altavoz / intercomunicador cuadrado de pared (de donde viene el ambiente/llamadas)
  2. Ajuste de `fnaf1_horror_fog.json` (start=5.2, end=15.5) para que la oficina se vea cálida y clara,
     mientras los pasillos al fondo siguen tragados en negrura total!
  3. 4 pistas de audio .ogg Vorbis sintetizadas con numpy + ffmpeg:
     - `fnaf1.ambience_office`   (zumbido real del ventilador + drone eléctrico oscuro de la oficina, 14s loop)
     - `fnaf1.toreador_musicbox` (cajita de música metálica real de la Marcha del Toreador de Bizet, dominio público!)
     - `fnaf1.night_eerie`       (ambiente tenebroso lejano de pizzería embrujada para 2 AM / 4 AM)
     - `fnaf1.chime_6am`         (campanadas clásicas de reloj de péndulo 6:00 AM + celebración brillante!)
"""

import os
import json
import wave
import random
import tempfile
import subprocess
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")
TEX_B = os.path.join(RP, "textures", "fnaf1", "blocks")
SOUNDS_DIR = os.path.join(RP, "sounds", "fnaf1")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR = 22050


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def add_noise(img, amount=5, seed=71):
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            d = rng.randint(-amount, amount)
            px[x, y] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)), a)
    return img


def cardinal_perms():
    return [
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'north'", "components": {"minecraft:transformation": {"rotation": [0, 0, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'east'",  "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'south'", "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'west'",  "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
    ]


# ─────────────────────────────────────────────────────────────
# 1. TEXTURAS Y BLOQUES 3D DE LA OFICINA ORIGINAL
# ─────────────────────────────────────────────────────────────
def build_office_props():
    os.makedirs(TEX_B, exist_ok=True)

    # A) LÁMPARA COLGANTE DE OFICINA (`fnaf1:lampara_oficina`)
    lm = Image.new("RGBA", (32, 32), (44, 48, 54, 255))
    dl = ImageDraw.Draw(lm)
    # Domo metálico oscuro industrial (0..15, 0..15)
    dl.rectangle([0, 0, 15, 15], fill=(46, 50, 56, 255), outline=(28, 30, 34, 255))
    dl.rectangle([1, 12, 14, 14], fill=(78, 84, 92, 255))
    # Interior cálido + bombilla brillante (16..31, 0..15)
    dl.rectangle([16, 0, 31, 15], fill=(246, 224, 156, 255))
    dl.rectangle([19, 3, 28, 12], fill=(255, 248, 212, 255))
    # Cordón/tubo colgante (0..15, 16..31)
    dl.rectangle([0, 16, 15, 31], fill=(26, 28, 32, 255))
    add_noise(lm, 4, seed=701)
    lm.save(os.path.join(TEX_B, "lampara_oficina.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_lampara_oficina.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_lampara_oficina", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "lamp", "pivot": [0, 16, 0],
                "cubes": [
                    # Cable negro colgando desde el techo
                    {"origin": [-0.8, 10, -0.8], "size": [1.6, 6, 1.6], "uv": {
                        "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                        "up":    {"uv": [0, 16], "uv_size": [16, 16]}, "down":  {"uv": [0, 16], "uv_size": [16, 16]}
                    }},
                    # Pantalla metálica superior
                    {"origin": [-4, 8, -4], "size": [8, 2.5, 8], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [16, 16]}, "south": {"uv": [0, 0], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 0], "uv_size": [16, 16]}, "west":  {"uv": [0, 0], "uv_size": [16, 16]},
                        "up":    {"uv": [0, 0], "uv_size": [16, 16]}, "down":  {"uv": [16, 0], "uv_size": [16, 16]}
                    }},
                    # Campana ancha del domo
                    {"origin": [-6.5, 5.5, -6.5], "size": [13, 2.5, 13], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [16, 16]}, "south": {"uv": [0, 0], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 0], "uv_size": [16, 16]}, "west":  {"uv": [0, 0], "uv_size": [16, 16]},
                        "up":    {"uv": [0, 0], "uv_size": [16, 16]}, "down":  {"uv": [16, 0], "uv_size": [16, 16]}
                    }},
                    # Foco cálido brillante asomando abajo
                    {"origin": [-2.2, 3.6, -2.2], "size": [4.4, 2.4, 4.4], "uv": {
                        "north": {"uv": [16, 0], "uv_size": [16, 16]}, "south": {"uv": [16, 0], "uv_size": [16, 16]},
                        "east":  {"uv": [16, 0], "uv_size": [16, 16]}, "west":  {"uv": [16, 0], "uv_size": [16, 16]},
                        "up":    {"uv": [16, 0], "uv_size": [16, 16]}, "down":  {"uv": [16, 0], "uv_size": [16, 16]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "lampara_oficina.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:lampara_oficina",
                "menu_category": {"category": "items"},
                "states": {"fnaf1:encendida": [1, 0]},
            },
            "components": {
                "minecraft:display_name": "Lampara de Oficina FNAF",
                "minecraft:geometry": "geometry.fnaf1_lampara_oficina",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_lampara_oficina", "render_method": "opaque", "face_dimming": False}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-6.5, 4, -6.5], "size": [13, 12, 13]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                "minecraft:light_emission": 8,
                "minecraft:light_dampening": 0
            },
            "permutations": [
                {"condition": "q.block_state('fnaf1:encendida') == 0", "components": {"minecraft:light_emission": 0}},
                {"condition": "q.block_state('fnaf1:encendida') == 1", "components": {"minecraft:light_emission": 8}},
            ]
        }
    })

    # B) VASO DE REFRESCO FAZBEAR + BOLITAS DE PAPEL + NOTAS (`fnaf1:vaso_papeles`)
    vp = Image.new("RGBA", (32, 32), (225, 222, 212, 255))
    dv = ImageDraw.Draw(vp)
    # Vaso rojo/blanco rayado (0..15, 0..15)
    dv.rectangle([0, 0, 15, 15], fill=(204, 38, 42, 255))
    for x in range(1, 15, 4):
        dv.rectangle([x, 0, x + 1, 15], fill=(236, 232, 224, 255))
    dv.rectangle([0, 0, 15, 2], fill=(242, 240, 236, 255)) # tapa blanca
    # Popote blanco con rayita roja (16..31, 0..15)
    dv.rectangle([16, 0, 31, 15], fill=(244, 242, 238, 255))
    dv.rectangle([16, 4, 31, 6], fill=(214, 42, 46, 255))
    dv.rectangle([16, 10, 31, 12], fill=(214, 42, 46, 255))
    # Bolitas de papel arrugado (0..15, 16..31)
    dv.rectangle([0, 16, 15, 31], fill=(220, 216, 204, 255))
    for lx, ly in [(2, 19), (6, 22), (10, 18), (4, 27), (11, 26)]:
        dv.line([(lx, ly), (lx + 3, ly + 2)], fill=(154, 148, 136, 255))
    # Hojas / notas del escritorio (16..31, 16..31)
    dv.rectangle([16, 16, 31, 31], fill=(232, 226, 204, 255), outline=(176, 168, 148, 255))
    for y in range(19, 30, 3):
        dv.line([(18, y), (29, y)], fill=(120, 124, 142, 255))
    add_noise(vp, 4, seed=702)
    vp.save(os.path.join(TEX_B, "vaso_papeles.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_vaso_papeles.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_vaso_papeles", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "clutter", "pivot": [0, 0, 0],
                "cubes": [
                    # Vaso Fazbear rojo/blanco
                    {"origin": [-5.2, 0, -2.8], "size": [3.4, 5.2, 3.4], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [16, 16]}, "south": {"uv": [0, 0], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 0], "uv_size": [16, 16]}, "west":  {"uv": [0, 0], "uv_size": [16, 16]},
                        "up":    {"uv": [0, 0], "uv_size": [16, 4]},  "down":  {"uv": [0, 0], "uv_size": [16, 4]}
                    }},
                    # Popote inclinado
                    {"origin": [-3.8, 5.0, -1.4], "size": [0.7, 3.0, 0.7], "pivot": [-3.5, 5.0, -1.1], "rotation": [14, 0, -16], "uv": {
                        "north": {"uv": [16, 0], "uv_size": [16, 16]}, "south": {"uv": [16, 0], "uv_size": [16, 16]},
                        "east":  {"uv": [16, 0], "uv_size": [16, 16]}, "west":  {"uv": [16, 0], "uv_size": [16, 16]},
                        "up":    {"uv": [16, 0], "uv_size": [16, 16]}, "down":  {"uv": [16, 0], "uv_size": [16, 16]}
                    }},
                    # Hojas / notas esparcidas sobre el escritorio
                    {"origin": [-0.5, 0.05, -4.5], "size": [6.5, 0.25, 5.2], "pivot": [2.5, 0.1, -2], "rotation": [0, 12, 0], "uv": {
                        "up": {"uv": [16, 16], "uv_size": [16, 16]}, "down": {"uv": [16, 16], "uv_size": [16, 16]},
                        "north": {"uv": [16, 16], "uv_size": [16, 2]}, "south": {"uv": [16, 16], "uv_size": [16, 2]},
                        "east":  {"uv": [16, 16], "uv_size": [16, 2]}, "west":  {"uv": [16, 16], "uv_size": [16, 2]}
                    }},
                    # 3 bolitas de papel arrugado icónicas de FNAF 1!
                    {"origin": [1.8, 0, 2.2], "size": [2.1, 2.0, 2.1], "pivot": [2.8, 1, 3.2], "rotation": [12, 24, 8], "uv": {
                        "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                        "up":    {"uv": [0, 16], "uv_size": [16, 16]}, "down":  {"uv": [0, 16], "uv_size": [16, 16]}
                    }},
                    {"origin": [-2.2, 0, 3.4], "size": [1.8, 1.7, 1.8], "pivot": [-1.3, 0.8, 4.3], "rotation": [-10, 38, 14], "uv": {
                        "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                        "up":    {"uv": [0, 16], "uv_size": [16, 16]}, "down":  {"uv": [0, 16], "uv_size": [16, 16]}
                    }},
                    {"origin": [4.5, 0, 0.4], "size": [1.6, 1.5, 1.6], "pivot": [5.3, 0.8, 1.2], "rotation": [18, -22, 6], "uv": {
                        "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                        "up":    {"uv": [0, 16], "uv_size": [16, 16]}, "down":  {"uv": [0, 16], "uv_size": [16, 16]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "vaso_papeles.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:vaso_papeles",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Vaso y Papeles de Oficina",
                "minecraft:geometry": "geometry.fnaf1_vaso_papeles",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_vaso_papeles", "render_method": "opaque"}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-6, 0, -5], "size": [12, 8, 10]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.2},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms()
        }
    })

    # C) PAPELERA METÁLICA REBOSANTE DE BOLITAS DE PAPEL (`fnaf1:basura_oficina`)
    bo = Image.new("RGBA", (32, 32), (58, 62, 68, 255))
    dbo = ImageDraw.Draw(bo)
    # Rejilla metálica gris oscura (0..15, 0..31)
    dbo.rectangle([0, 0, 15, 31], fill=(56, 60, 66, 255), outline=(36, 38, 44, 255))
    for y in range(3, 30, 4):
        dbo.line([(1, y), (14, y)], fill=(38, 40, 46, 255))
    for x in range(3, 14, 4):
        dbo.line([(x, 1), (x, 30)], fill=(42, 46, 52, 255))
    # Bolitas de papel arrugado adentro (16..31, 0..31)
    dbo.rectangle([16, 0, 31, 31], fill=(216, 210, 198, 255))
    for x, y in [(18, 4), (24, 10), (20, 18), (26, 24)]:
        dbo.rectangle([x, y, x + 3, y + 3], fill=(166, 160, 148, 255))
    add_noise(bo, 5, seed=703)
    bo.save(os.path.join(TEX_B, "basura_oficina.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_basura_oficina.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_basura_oficina", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "bin", "pivot": [0, 0, 0],
                "cubes": [
                    {"origin": [-4.2, 0, -4.2], "size": [8.4, 9.5, 8.4], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [16, 32]}, "south": {"uv": [0, 0], "uv_size": [16, 32]},
                        "east":  {"uv": [0, 0], "uv_size": [16, 32]}, "west":  {"uv": [0, 0], "uv_size": [16, 32]},
                        "up":    {"uv": [16, 0], "uv_size": [16, 16]}, "down": {"uv": [0, 0], "uv_size": [16, 16]}
                    }},
                    # Bolitas sobresaliendo arriba y una tirada en el piso al lado!
                    {"origin": [-2.8, 8.8, -2.2], "size": [3.2, 2.8, 3.0], "pivot": [-1, 9.5, -1], "rotation": [14, 22, 8], "uv": {
                        "north": {"uv": [16, 0], "uv_size": [16, 16]}, "south": {"uv": [16, 0], "uv_size": [16, 16]},
                        "east":  {"uv": [16, 0], "uv_size": [16, 16]}, "west":  {"uv": [16, 0], "uv_size": [16, 16]},
                        "up":    {"uv": [16, 0], "uv_size": [16, 16]}, "down":  {"uv": [16, 0], "uv_size": [16, 16]}
                    }},
                    {"origin": [0.4, 9.0, 0.2], "size": [2.8, 2.4, 2.8], "pivot": [1.8, 10, 1.6], "rotation": [-12, -18, 10], "uv": {
                        "north": {"uv": [16, 0], "uv_size": [16, 16]}, "south": {"uv": [16, 0], "uv_size": [16, 16]},
                        "east":  {"uv": [16, 0], "uv_size": [16, 16]}, "west":  {"uv": [16, 0], "uv_size": [16, 16]},
                        "up":    {"uv": [16, 0], "uv_size": [16, 16]}, "down":  {"uv": [16, 0], "uv_size": [16, 16]}
                    }},
                    {"origin": [5.0, 0.0, 2.8], "size": [2.0, 1.9, 2.0], "pivot": [6, 1, 3.8], "rotation": [16, 30, -10], "uv": {
                        "north": {"uv": [16, 0], "uv_size": [16, 16]}, "south": {"uv": [16, 0], "uv_size": [16, 16]},
                        "east":  {"uv": [16, 0], "uv_size": [16, 16]}, "west":  {"uv": [16, 0], "uv_size": [16, 16]},
                        "up":    {"uv": [16, 0], "uv_size": [16, 16]}, "down":  {"uv": [16, 0], "uv_size": [16, 16]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "basura_oficina.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:basura_oficina",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Papelera de Oficina FNAF",
                "minecraft:geometry": "geometry.fnaf1_basura_oficina",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_basura_oficina", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-4.2, 0, -4.2], "size": [8.4, 10, 8.4]},
                "minecraft:selection_box": {"origin": [-4.2, 0, -4.2], "size": [8.4, 11.5, 8.4]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms()
        }
    })

    # D) ALTAVOZ / INTERCOMUNICADOR DE PARED (`fnaf1:altavoz_pared`)
    av = Image.new("RGBA", (32, 32), (48, 52, 58, 255))
    dav = ImageDraw.Draw(av)
    dav.rectangle([1, 1, 30, 30], fill=(64, 68, 74, 255), outline=(30, 32, 36, 255))
    dav.rectangle([4, 4, 27, 25], fill=(34, 36, 40, 255))
    # Rejilla clásica de altavoz PA de los 90s
    for y in range(6, 24, 3):
        dav.line([(6, y), (25, y)], fill=(18, 20, 24, 255), width=1)
    # LED verde tenue encendido abajo
    dav.rectangle([22, 27, 24, 28], fill=(62, 198, 72, 255))
    add_noise(av, 4, seed=704)
    av.save(os.path.join(TEX_B, "altavoz_pared.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_altavoz_pared.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_altavoz_pared", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "spk", "pivot": [0, 8, 6],
                "cubes": [{
                    "origin": [-5.5, 2.5, 4.2], "size": [11, 11, 3.8],
                    "uv": {
                        "north": {"uv": [0, 0], "uv_size": [32, 32]}, "south": {"uv": [0, 0], "uv_size": [6, 6]},
                        "east":  {"uv": [0, 0], "uv_size": [4, 32]},  "west":  {"uv": [0, 0], "uv_size": [4, 32]},
                        "up":    {"uv": [0, 0], "uv_size": [32, 4]},  "down":  {"uv": [0, 0], "uv_size": [32, 4]}
                    }
                }]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "altavoz_pared.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:altavoz_pared",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Altavoz de Pared FNAF",
                "minecraft:geometry": "geometry.fnaf1_altavoz_pared",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_altavoz_pared", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-5.5, 2.5, 4.2], "size": [11, 11, 3.8]},
                "minecraft:selection_box": {"origin": [-5.5, 2.5, 4.2], "size": [11, 11, 3.8]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.5},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms()
        }
    })

    # Actualizar terrain_texture.json, blocks.json y .lang
    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    tt = json.load(open(tt_path, encoding="utf-8"))
    tt["texture_data"].update({
        "fnaf1_lampara_oficina": {"textures": "textures/fnaf1/blocks/lampara_oficina"},
        "fnaf1_vaso_papeles":    {"textures": "textures/fnaf1/blocks/vaso_papeles"},
        "fnaf1_basura_oficina":  {"textures": "textures/fnaf1/blocks/basura_oficina"},
        "fnaf1_altavoz_pared":   {"textures": "textures/fnaf1/blocks/altavoz_pared"},
    })
    write_json(tt_path, tt)

    blk_path = os.path.join(RP, "blocks.json")
    blks = json.load(open(blk_path, encoding="utf-8"))
    blks.update({
        "fnaf1:lampara_oficina": {"sound": "metal"},
        "fnaf1:vaso_papeles":    {"sound": "cloth"},
        "fnaf1:basura_oficina":  {"sound": "metal"},
        "fnaf1:altavoz_pared":   {"sound": "metal"},
    })
    write_json(blk_path, blks)

    extra_lang = "\n".join([
        "tile.fnaf1:lampara_oficina.name=Lampara de Oficina FNAF",
        "tile.fnaf1:vaso_papeles.name=Vaso y Papeles de Oficina",
        "tile.fnaf1:basura_oficina.name=Papelera de Oficina FNAF",
        "tile.fnaf1:altavoz_pared.name=Altavoz de Pared FNAF",
    ]) + "\n"
    for loc in ["es_ES.lang", "es_MX.lang", "en_US.lang"]:
        lp = os.path.join(RP, "texts", loc)
        cur = open(lp, encoding="utf-8").read()
        if "lampara_oficina" not in cur:
            open(lp, "a", encoding="utf-8").write(extra_lang)

    # Ajustar horror_fog para que el interior de la oficina (3..6 bloques) se vea claro/cálido y los pasillos negros!
    write_json(os.path.join(RP, "fogs", "fnaf1_horror_fog.json"), {
        "format_version": "1.16.100",
        "minecraft:fog_settings": {
            "description": {"identifier": "fnaf1:horror_fog"},
            "distance": {
                "air": {
                    "fog_start": 5.2,
                    "fog_end": 15.5,
                    "fog_color": "#030206",
                    "render_distance_type": "fixed"
                }
            }
        }
    })
    print("OK: 4 props 3D de oficina + horror_fog ajustado generados.")


# ─────────────────────────────────────────────────────────────
# 2. MÚSICA Y AMBIENTE AUTÉNTICO DE FNAF 1 (.ogg VORBIS)
# ─────────────────────────────────────────────────────────────
def save_ogg(samples, out_ogg, af=None):
    with tempfile.TemporaryDirectory() as tmp:
        wav_p = os.path.join(tmp, "tmp.wav")
        pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
        with wave.open(wav_p, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())
        cmd = [FFMPEG, "-y", "-i", wav_p]
        if af:
            cmd += ["-af", af]
        cmd += ["-c:a", "libvorbis", "-q:a", "3", out_ogg]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def synth_musicbox_note(freq, dur, sr=SR, vol=0.32):
    t = np.arange(int(sr * dur)) / sr
    # Timbre cristalino metálico de cajita de música (fundamental + 2º + 3er + sobretono metálico 5.4x)
    env = np.minimum(1.0, t * 280.0) * np.exp(-t * 3.8)
    s = (
        1.00 * np.sin(2 * np.pi * freq * t) +
        0.38 * np.sin(2 * np.pi * (freq * 2.0) * t) * np.exp(-t * 2.5) +
        0.16 * np.sin(2 * np.pi * (freq * 3.0) * t) * np.exp(-t * 5.0) +
        0.10 * np.sin(2 * np.pi * (freq * 5.42) * t) * np.exp(-t * 14.0)
    )
    return (s * env * vol).astype(np.float32)


def build_music_and_ambience():
    os.makedirs(SOUNDS_DIR, exist_ok=True)
    rng = np.random.default_rng(1987)

    # 1) AMBIENTE DE OFICINA (ventilador girando + zumbido eléctrico grave de pizzería, 14s suave)
    dur_amb = 14.0
    t = np.arange(int(SR * dur_amb)) / SR
    white = rng.normal(0, 1, len(t)).astype(np.float32)
    # Zumbido 60Hz + 120Hz + palas del ventilador (~18Hz modulación suave) + aire filtrado
    hum = (
        0.16 * np.sin(2 * np.pi * 60.0 * t) +
        0.09 * np.sin(2 * np.pi * 120.0 * t) +
        0.04 * np.sin(2 * np.pi * 180.0 * t)
    )
    fan_mod = 0.78 + 0.22 * np.sin(2 * np.pi * 16.5 * t)
    air = white * 0.14 * fan_mod
    # Pulso sub-grave ominoso muy lento
    drone = 0.08 * np.sin(2 * np.pi * 42.0 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.18 * t))
    amb = (hum + air + drone).astype(np.float32)
    # Fade suave en bordes para que el bucle suene impecable
    fade = int(SR * 0.4)
    amb[:fade] *= np.linspace(0, 1, fade)
    amb[-fade:] *= np.linspace(1, 0, fade)
    save_ogg(amb, os.path.join(SOUNDS_DIR, "ambience_office.ogg"), af="lowpass=f=680,highpass=f=38,volume=0.85")

    # 2) CAJITA DE MÚSICA REAL — MARCHA DEL TOREADOR (Bizet, dominio público!) para el apagón de Freddy!
    # Escala en Fa mayor / Do: frecuencias reales en Hz (octava alta de cajita de música!)
    N = {
        "C5": 523.25, "D5": 587.33, "Eb5": 622.25, "E5": 659.25, "F5": 698.46,
        "F#5": 739.99, "G5": 783.99, "A5": 880.00, "Bb5": 932.33, "B5": 987.77, "C6": 1046.50,
    }
    # Secuencia rítmica fiel de Toreador March (~7.8 segundos!)
    melody = [
        (0.00, "A5", 0.55), (0.42, "B5", 0.35), (0.68, "A5", 0.45), (1.02, "F#5", 0.60),
        (1.50, "F#5", 0.50), (1.92, "F#5", 0.42), (2.26, "G5", 0.36), (2.56, "A5", 0.42),
        (2.88, "F#5", 0.52), (3.32, "A5", 0.52), (3.76, "G5", 0.45), (4.16, "E5", 0.48),
        (4.56, "G5", 0.48), (4.96, "F#5", 0.72),
        (5.60, "A5", 0.52), (6.02, "B5", 0.34), (6.28, "A5", 0.45), (6.62, "F#5", 0.85),
    ]
    total_tor = 8.0
    tor = np.zeros(int(SR * total_tor), dtype=np.float32)
    for start_s, note, dur_n in melody:
        idx0 = int(start_s * SR)
        seg = synth_musicbox_note(N[note], dur_n + 0.35, vol=0.34)
        # Armonía baja suave una octava abajo en notas largas
        if dur_n >= 0.50:
            seg = seg + synth_musicbox_note(N[note] * 0.5, dur_n + 0.35, vol=0.14)
        end_i = min(len(tor), idx0 + len(seg))
        tor[idx0:end_i] += seg[:end_i - idx0]
    # Leve eco de pasillo oscuro + crujido de cuerda de cajita
    delay_s = int(0.19 * SR)
    tor_echo = np.copy(tor)
    tor_echo[delay_s:] += tor[:-delay_s] * 0.28
    save_ogg(tor_echo, os.path.join(SOUNDS_DIR, "toreador_musicbox.ogg"), af="highpass=f=220,lowpass=f=5200,volume=1.15")

    # 3) AMBIENTE TENEBROSO DE NOCHE (suspiro metálico lejano + melodía infantil distorsionada, 11s)
    dur_ee = 11.0
    te = np.arange(int(SR * dur_ee)) / SR
    ee = (
        0.14 * np.sin(2 * np.pi * 55.0 * te) * np.sin(2 * np.pi * 0.09 * te) +
        0.10 * np.sin(2 * np.pi * 82.4 * te + 0.6 * np.sin(2 * np.pi * 0.3 * te))
    ).astype(np.float32)
    # 4 notas espeluznantes lejanas desafinadas tipo pizzería abandonada
    for st, fq in [(1.2, 515.0), (2.9, 488.0), (4.8, 545.0), (7.1, 460.0)]:
        i0 = int(st * SR)
        seg = synth_musicbox_note(fq, 1.6, vol=0.14)
        ei = min(len(ee), i0 + len(seg))
        ee[i0:ei] += seg[:ei - i0]
    fe = int(SR * 0.6)
    ee[:fe] *= np.linspace(0, 1, fe)
    ee[-fe:] *= np.linspace(1, 0, fe)
    save_ogg(ee, os.path.join(SOUNDS_DIR, "night_eerie.ogg"), af="lowpass=f=2600,volume=0.9")

    # 4) CAMPANADAS DE 6:00 AM (Reloj Westminster clásico + campanas brillantes de victoria, 6.2s)
    dur_6 = 6.2
    c6 = np.zeros(int(SR * dur_6), dtype=np.float32)
    chimes = [
        (0.00, 659.25, 0.9), (0.62, 523.25, 0.9), (1.24, 587.33, 0.9), (1.86, 392.00, 1.2),
        (2.85, 392.00, 0.9), (3.45, 587.33, 0.9), (4.05, 659.25, 0.9), (4.65, 523.25, 1.4),
    ]
    for st, fq, dn in chimes:
        i0 = int(st * SR)
        tb = np.arange(int(SR * dn)) / SR
        env = np.minimum(1.0, tb * 220.0) * np.exp(-tb * 2.2)
        bell = (
            0.65 * np.sin(2 * np.pi * fq * tb) +
            0.35 * np.sin(2 * np.pi * (fq * 2.0) * tb) * np.exp(-tb * 1.8) +
            0.18 * np.sin(2 * np.pi * (fq * 2.756) * tb) * np.exp(-tb * 4.5)
        ) * env * 0.38
        ei = min(len(c6), i0 + len(bell))
        c6[i0:ei] += bell[:ei - i0].astype(np.float32)
    save_ogg(c6, os.path.join(SOUNDS_DIR, "chime_6am.ogg"), af="volume=1.1")

    # Registrar las 4 pistas nuevas en RP/sounds/sound_definitions.json (conservando phone_n1..n5!)
    sd_path = os.path.join(RP, "sounds", "sound_definitions.json")
    sd = json.load(open(sd_path, encoding="utf-8"))
    for key, fname, cat in [
        ("fnaf1.ambience_office",   "sounds/fnaf1/ambience_office",   "ambient"),
        ("fnaf1.toreador_musicbox", "sounds/fnaf1/toreador_musicbox", "record"),
        ("fnaf1.night_eerie",       "sounds/fnaf1/night_eerie",       "ambient"),
        ("fnaf1.chime_6am",         "sounds/fnaf1/chime_6am",         "record"),
    ]:
        sd["sound_definitions"][key] = {
            "category": cat,
            "sounds": [{"name": fname, "stream": True, "volume": 1.0, "load_on_low_memory": True}]
        }
    write_json(sd_path, sd)

    for fn in ("ambience_office.ogg", "toreador_musicbox.ogg", "night_eerie.ogg", "chime_6am.ogg"):
        kb = os.path.getsize(os.path.join(SOUNDS_DIR, fn)) / 1024.0
        print(f"OK: {fn} ({kb:.1f} KB)")
    print("OK: sound_definitions.json actualizado con música y ambiente FNAF 1.")


if __name__ == "__main__":
    build_office_props()
    build_music_and_ambience()
