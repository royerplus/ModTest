"""
Generador de Entidades 3D para Cinemáticas y Eventos Reales de FNAF 1:
  1. `fnaf1:pila_monitores_ent` — Pila de 3 monitores CRT en el escritorio con:
     - Geometría exacta de la Oficina v9 (11 cubos) en atlas 192x64 (chasis + pantalla A + pantalla B)
     - 4 cuadros animados de pantallas verdes normales + estado apagado + 4 cuadros de anomalía dorada
     - Material oficial Mojang `creeper` + `overlay_color` dorado a 60-144 FPS (idéntico al teléfono)
     - Solo brilla en dorado cuando `fnaf1:brillando == true` (exclusivamente por probabilidad real de FNAF 1!)
     - `minecraft:interact` para clic derecho + respaldo de clic izquierdo en `main.js`
  2. `fnaf1:golden_freddy` — Golden Freddy 3D oficial de FNAF 1:
     - Geometría de alta precisión de Freddy (mismo esqueleto)
     - Textura dorada desgastada generada con el motor de tela/metal de `fnaf1_atlas.py`, cuencas vacías negras
     - Animación oficial desplomada sentado en el suelo de la oficina (`slump`) con espasmo sutil
"""

import copy
import json
import os
import sys
from random import Random

import numpy as np
from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(BASE, "tools")
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import fnaf1_atlas as ATLAS  # noqa: E402


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


# ─────────────────────────────────────────────────────────────
# 1. ENTIDAD 3D: PILA DE MONITORES CRT (`fnaf1:pila_monitores_ent`)
# ─────────────────────────────────────────────────────────────

def _slice_crt_frames(strip_path, count=4):
    """Extrae 4 cuadros representativos de un flipbook vertical de 32px de ancho y los escala a 64x64."""
    im = Image.open(strip_path).convert("RGBA")
    w, h = im.size
    n_total = max(1, h // w)
    frames = []
    for i in range(count):
        idx = int((i * n_total) / count) % n_total
        crop = im.crop((0, idx * w, w, (idx + 1) * w))
        frames.append(crop.resize((64, 64), Image.Resampling.NEAREST))
    return frames


def _paint_gold_crt_screen(seed, phase):
    """Pinta una pantalla CRT 64x64 con estática dorada/ámbar retro + scanlines + señal anómala."""
    rng = Random(seed)
    img = Image.new("RGBA", (64, 64), (16, 12, 4, 255))
    px = img.load()
    for y in range(64):
        scan = 0.72 if (y % 2 == 0) else 1.0
        band = 1.0
        band_y = (phase * 15 + 12) % 64
        if abs(y - band_y) < 4:
            band = 1.45
        for x in range(64):
            n = rng.randint(-28, 36)
            base_r = int(max(0, min(255, (148 + n) * scan * band)))
            base_g = int(max(0, min(255, (112 + n * 0.85) * scan * band)))
            base_b = int(max(0, min(255, (22 + n * 0.25) * scan * band)))
            # Viñeta sutil de tubo CRT curvo
            dx = (x - 31.5) / 32.0
            dy = (y - 31.5) / 32.0
            vig = max(0.38, 1.0 - 0.55 * (dx * dx + dy * dy))
            px[x, y] = (int(base_r * vig), int(base_g * vig), int(base_b * vig), 255)

    draw = ImageDraw.Draw(img)
    # Barras horizontales de interferencia VHS/CRT dorada
    for _ in range(3):
        yy = rng.randint(12, 50)
        x0 = rng.randint(2, 24)
        x1 = rng.randint(x0 + 14, 60)
        draw.line((x0, yy, x1, yy), fill=(255, 224, 96, 255), width=1)
    # Punto REC parpadeante arriba a la izquierda + líneas de texto "SEÑAL"
    if phase % 2 == 0:
        draw.rectangle((6, 14, 10, 18), fill=(255, 232, 110, 255))
    draw.rectangle((14, 15, 34, 17), fill=(245, 200, 68, 255))
    draw.rectangle((8, 28, 54, 30), fill=(255, 215, 84, 220))
    draw.rectangle((14, 35, 48, 37), fill=(220, 175, 52, 220))
    draw.rectangle((10, 44, 42, 46), fill=(195, 150, 42, 200))
    return img


def build_pila_monitores_entity():
    blk_tex = os.path.join(RP, "textures", "fnaf1", "blocks")
    ent_tex = os.path.join(RP, "textures", "fnaf1", "entity")
    os.makedirs(ent_tex, exist_ok=True)

    casing = Image.open(os.path.join(blk_tex, "pila_monitores.png")).convert("RGBA")
    off_scr = Image.open(os.path.join(blk_tex, "crt_apagado.png")).convert("RGBA").resize((64, 64), Image.Resampling.NEAREST)
    frames_a = _slice_crt_frames(os.path.join(blk_tex, "crt_pantalla_a.png"), 4)
    frames_b = _slice_crt_frames(os.path.join(blk_tex, "crt_pantalla_b.png"), 4)

    def compose(scr_a, scr_b, out_name):
        atlas = Image.new("RGBA", (192, 64), (0, 0, 0, 255))
        atlas.paste(casing, (0, 0))
        atlas.paste(scr_a, (64, 0))
        atlas.paste(scr_b, (128, 0))
        atlas.save(os.path.join(ent_tex, out_name))

    compose(off_scr, off_scr, "pila_monitores_off.png")
    for i in range(4):
        compose(frames_a[i], frames_b[i], f"pila_monitores_on_{i}.png")
        compose(_paint_gold_crt_screen(1987 + i * 17, i), _paint_gold_crt_screen(1993 + i * 29, (i + 2) % 4), f"pila_monitores_gold_{i}.png")

    # Clonar la geometría exacta de `fnaf1_pila_monitores.geo.json` remapeando los UV de pantallas al atlas 192x64
    with open(os.path.join(RP, "models", "blocks", "fnaf1_pila_monitores.geo.json"), "r", encoding="utf-8") as f:
        src_geo = json.load(f)
    src_cubes = copy.deepcopy(src_geo["minecraft:geometry"][0]["bones"][0]["cubes"])

    for c in src_cubes:
        uv_dict = c.get("uv")
        if not isinstance(uv_dict, dict):
            continue
        for face, fdata in uv_dict.items():
            mat_inst = fdata.pop("material_instance", None)
            if mat_inst == "pantalla_a":
                fdata["uv"] = [fdata["uv"][0] + 64, fdata["uv"][1]]
            elif mat_inst == "pantalla_b":
                fdata["uv"] = [fdata["uv"][0] + 128, fdata["uv"][1]]

    write_json(os.path.join(RP, "models", "entity", "fnaf1_pila_monitores_ent.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.fnaf1_pila_monitores_ent",
                    "texture_width": 192,
                    "texture_height": 64,
                    "visible_bounds_width": 2.2,
                    "visible_bounds_height": 2.4,
                    "visible_bounds_offset": [0, 0.8, 0],
                },
                "bones": [
                    {"name": "orient", "pivot": [0, 0, 0]},
                    {"name": "pila", "parent": "orient", "pivot": [0, 0, 0], "cubes": src_cubes},
                ],
            }
        ],
    })

    # BP Entity `fnaf1:pila_monitores_ent`
    write_json(os.path.join(BP, "entities", "pila_monitores_ent.json"), {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:pila_monitores_ent",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:yaw": {
                        "type": "float",
                        "range": [-180.0, 180.0],
                        "default": 0.0,
                        "client_sync": True,
                    },
                    "fnaf1:encendida": {
                        "type": "bool",
                        "default": True,
                        "client_sync": True,
                    },
                    "fnaf1:brillando": {
                        "type": "bool",
                        "default": False,
                        "client_sync": True,
                    },
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_prop", "inanimate"]},
                "minecraft:collision_box": {"width": 0.86, "height": 1.50},
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
                "minecraft:conditional_bandwidth_optimization": {},
            },
        },
    })

    # Animación de orientación
    write_json(os.path.join(RP, "animations", "fnaf1_pila_monitores_ent.animation.json"), {
        "format_version": "1.8.0",
        "animations": {
            "animation.fnaf1.pila_monitores_orientar": {
                "loop": True,
                "bones": {
                    "orient": {
                        "rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0],
                    }
                },
            }
        },
    })

    # Render Controller con `creeper` + `overlay_color` dorado a 60-144 FPS y 9 skins (off + 4 on + 4 gold)
    write_json(os.path.join(RP, "render_controllers", "fnaf1_pila_monitores_ent.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_pila_monitores_ent": {
                "arrays": {
                    "textures": {
                        "Array.skins": [
                            "Texture.off",
                            "Texture.on_0",
                            "Texture.on_1",
                            "Texture.on_2",
                            "Texture.on_3",
                            "Texture.gold_0",
                            "Texture.gold_1",
                            "Texture.gold_2",
                            "Texture.gold_3",
                        ]
                    }
                },
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Array.skins[v.skin_idx]"],
                "overlay_color": {
                    "r": 1.0,
                    "g": 0.90,
                    "b": 0.24,
                    "a": "v.pulso",
                },
            }
        },
    })

    # Client Entity `RP/entity/pila_monitores_ent.entity.json`
    write_json(os.path.join(RP, "entity", "pila_monitores_ent.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:pila_monitores_ent",
                "materials": {"default": "creeper"},
                "textures": {
                    "off": "textures/fnaf1/entity/pila_monitores_off",
                    "on_0": "textures/fnaf1/entity/pila_monitores_on_0",
                    "on_1": "textures/fnaf1/entity/pila_monitores_on_1",
                    "on_2": "textures/fnaf1/entity/pila_monitores_on_2",
                    "on_3": "textures/fnaf1/entity/pila_monitores_on_3",
                    "gold_0": "textures/fnaf1/entity/pila_monitores_gold_0",
                    "gold_1": "textures/fnaf1/entity/pila_monitores_gold_1",
                    "gold_2": "textures/fnaf1/entity/pila_monitores_gold_2",
                    "gold_3": "textures/fnaf1/entity/pila_monitores_gold_3",
                },
                "geometry": {"default": "geometry.fnaf1_pila_monitores_ent"},
                "animations": {"orientar": "animation.fnaf1.pila_monitores_orientar"},
                "scripts": {
                    "initialize": [
                        "v.tiempo = 0.0;",
                        "v.fase = 0.0;",
                        "v.pulso = 0.0;",
                        "v.skin_idx = 1;",
                    ],
                    "pre_animation": [
                        "v.tiempo = v.tiempo + q.delta_time;",
                        "v.fase = v.fase + 110.0 * q.delta_time;",
                        "v.pulso = q.property('fnaf1:brillando') ? (0.38 + 0.36 * math.sin(v.fase)) : 0.0;",
                        "v.frm = math.floor(math.mod(v.tiempo * 4.5, 4.0));",
                        "v.skin_idx = !q.property('fnaf1:encendida') ? 0 : (q.property('fnaf1:brillando') ? (5 + v.frm) : (1 + v.frm));",
                    ],
                    "animate": ["orientar"],
                },
                "render_controllers": ["controller.render.fnaf1_pila_monitores_ent"],
            }
        },
    })
    print("OK: fnaf1:pila_monitores_ent (geo 192x64 + 9 skins + creeper gold pulse)")


# ─────────────────────────────────────────────────────────────
# 2. ENTIDAD 3D: GOLDEN FREDDY (`fnaf1:golden_freddy`)
# ─────────────────────────────────────────────────────────────

def _paint_golden_freddy_atlas():
    """Genera textura 128x128 de Golden Freddy usando el shader de tela/metal de `fnaf1_atlas.py`."""
    rng = Random(1987)
    fur = ATLAS.rgb("C1962B")
    light = ATLAS.rgb("DDB74F")
    muzzle = ATLAS.rgb("E3C363")
    inner = ATLAS.rgb("917021")
    fleece = {
        "fur": fur,
        "fur_dark": ATLAS.shade(fur, -28),
        "fur_light": light,
        "muzzle": muzzle,
        "belly": light,
        "inner_ear": inner,
    }
    atlas = Image.new("RGB", (128, 128), ATLAS.shade(fur, -38))
    void_eye = Image.new("RGB", (16, 16), (6, 5, 8))
    # Pequeño reflejo espectral casi imperceptible en las cuencas vacías
    draw_eye = ImageDraw.Draw(void_eye)
    draw_eye.rectangle((7, 7, 8, 8), fill=(22, 20, 26))

    void_iris = Image.new("RGB", (16, 16), (4, 4, 6))
    draw_iris = ImageDraw.Draw(void_iris)
    draw_iris.point((7, 7), fill=(195, 200, 210))

    col_over = dict(ATLAS.COLOURS)
    col_over["hat"] = "14121B"
    col_over["black"] = "100E16"
    col_over["nose"] = "121018"
    col_over["socket"] = "060508"
    col_over["glint"] = "221F28"

    for name, (x, y, w, h) in ATLAS.REGIONS.items():
        if name in fleece:
            tile = ATLAS.fabric((w, h), fleece[name], rng, distressed=True)
        elif name == "eye":
            tile = void_eye
        elif name == "iris":
            tile = void_iris
        elif name == "bib_print":
            tile = ATLAS.fabric((w, h), light, rng, distressed=True)
        elif name in ("suit_panel", "suit_back", "denim_panel"):
            tile = ATLAS.shell_panel(fur, rng, back=(name == "suit_back"), trousers=True)
        else:
            tile = ATLAS.hardware(name, ATLAS.rgb(col_over[name]), rng)
        atlas.paste(tile, (x, y))
    return atlas


# Altura de la pelvis (unidades de modelo) para la que se armó la pose desplomada: con `pelvis -10.5`
# el traje queda sentado en el piso frente al escritorio sin tocar la silla. Freddy puede crecer
# (v9.2: 2.94 bloques), así que el clon se escala de forma uniforme a esta medida.
GOLDEN_PELVIS_Y = 13.558


def geometria_golden(fred_geo):
    """Clon del diseño actual de Freddy, solo el cuerpo, al tamaño de la pose desplomada."""
    gf_geo = copy.deepcopy(fred_geo)
    # Solo el cuerpo: la geometría extra de pupilas de Freddy no debe duplicarse con otro identificador.
    gf_geo["minecraft:geometry"] = gf_geo["minecraft:geometry"][:1]
    geo = gf_geo["minecraft:geometry"][0]
    geo["description"]["identifier"] = "geometry.fnaf1_golden_freddy"
    pelvis = next(b for b in geo["bones"] if b["name"] == "pelvis")
    k = GOLDEN_PELVIS_Y / pelvis["pivot"][1]
    if abs(k - 1) > 1e-4:
        for bone in geo["bones"]:
            bone["pivot"] = [round(v * k, 5) for v in bone["pivot"]]
            for cube in bone.get("cubes", []):
                for key in ("origin", "size", "pivot"):
                    if key in cube:
                        cube[key] = [round(v * k, 5) for v in cube[key]]
    return gf_geo


def build_golden_freddy_entity():
    # 1. Textura 128x128 desgastada de Golden Freddy
    gf_img = _paint_golden_freddy_atlas()
    gf_tex_path = os.path.join(RP, "textures", "fnaf1", "entity", "golden_freddy.png")
    os.makedirs(os.path.dirname(gf_tex_path), exist_ok=True)
    gf_img.save(gf_tex_path)

    # 2. Geometría clonada de Astra `fnaf1_freddy.geo.json` -> `geometry.fnaf1_golden_freddy`
    with open(os.path.join(RP, "models", "entity", "fnaf1_freddy.geo.json"), "r", encoding="utf-8") as f:
        fred_geo = json.load(f)
    write_json(os.path.join(RP, "models", "entity", "fnaf1_golden_freddy.geo.json"), geometria_golden(fred_geo))

    # 3. BP Entity `fnaf1:golden_freddy`
    write_json(os.path.join(BP, "entities", "golden_freddy.json"), {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:golden_freddy",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:yaw": {
                        "type": "float",
                        "range": [-180.0, 180.0],
                        "default": 0.0,
                        "client_sync": True,
                    },
                    "fnaf1:espasmo": {
                        "type": "bool",
                        "default": False,
                        "client_sync": True,
                    },
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_animatronic", "monster"]},
                "minecraft:collision_box": {"width": 0.9, "height": 1.6},
                "minecraft:health": {"value": 9999, "max": 9999},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
                "minecraft:conditional_bandwidth_optimization": {},
            },
        },
    })

    # 4. Animaciones (pose desplomada icónica sentado en la oficina + espasmo eléctrico!)
    write_json(os.path.join(RP, "animations", "fnaf1_golden_freddy.animation.json"), {
        "format_version": "1.8.0",
        "animations": {
            "animation.fnaf1.golden_freddy.orientar": {
                "loop": True,
                "bones": {
                    "orient": {
                        "rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0],
                    }
                },
            },
            "animation.fnaf1.golden_freddy.slump": {
                "loop": True,
                "bones": {
                    "pelvis": {
                        "position": [0, -10.5, 0],
                        "rotation": [-8, 0, 0],
                    },
                    "leg_r": {"rotation": [-82, -22, 6]},
                    "shin_r": {"rotation": [12, 0, 0]},
                    "foot_r": {"rotation": [18, 0, 0]},
                    "leg_l": {"rotation": [-80, 20, -6]},
                    "shin_l": {"rotation": [10, 0, 0]},
                    "foot_l": {"rotation": [16, 0, 0]},
                    "torso": {
                        "rotation": [
                            "13.0 + (q.property('fnaf1:espasmo') ? math.sin(q.anim_time * 2400) * 3.5 : 0)",
                            0,
                            "5.0 + (q.property('fnaf1:espasmo') ? math.cos(q.anim_time * 2100) * 4.5 : 0)",
                        ]
                    },
                    "arm_r": {"rotation": [-18, 0, 20]},
                    "forearm_r": {"rotation": [-28, 0, 0]},
                    "arm_l": {"rotation": [-14, 0, -24]},
                    "forearm_l": {"rotation": [-22, 0, 0]},
                    "head": {
                        "rotation": [
                            "16.0 + (q.property('fnaf1:espasmo') ? math.sin(q.anim_time * 3200) * 14.0 : math.sin(q.anim_time * 90) * 0.6)",
                            "q.property('fnaf1:espasmo') ? math.cos(q.anim_time * 2900) * 18.0 : 0",
                            "-26.0 + (q.property('fnaf1:espasmo') ? math.sin(q.anim_time * 2600) * 16.0 : 0)",
                        ]
                    },
                    "jaw": {
                        "rotation": [
                            "28.0 + (q.property('fnaf1:espasmo') ? math.abs(math.sin(q.anim_time * 1800)) * 12.0 : 0)",
                            0,
                            0,
                        ]
                    },
                    "ear_r": {"rotation": [0, 0, 10]},
                    "ear_l": {"rotation": [0, 0, -12]},
                },
            },
        },
    })

    # 5. Render Controller de Golden Freddy
    write_json(os.path.join(RP, "render_controllers", "fnaf1_golden_freddy.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_golden_freddy": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
            }
        },
    })

    # 6. Client Entity `RP/entity/golden_freddy.entity.json`
    write_json(os.path.join(RP, "entity", "golden_freddy.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:golden_freddy",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/fnaf1/entity/golden_freddy"},
                "geometry": {"default": "geometry.fnaf1_golden_freddy"},
                "animations": {
                    "orientar": "animation.fnaf1.golden_freddy.orientar",
                    "slump": "animation.fnaf1.golden_freddy.slump",
                },
                "scripts": {
                    "animate": ["orientar", "slump"],
                },
                "render_controllers": ["controller.render.fnaf1_golden_freddy"],
            }
        },
    })
    print("OK: fnaf1:golden_freddy (geo Freddy + atlas dorado desgastado + pose desplomada)")


if __name__ == "__main__":
    build_pila_monitores_entity()
    build_golden_freddy_entity()
