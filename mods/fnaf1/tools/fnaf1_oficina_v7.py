"""
Generador v7 — FNAF 1 Nivel Juego Completo:
  1. `fnaf1:velo_oscuridad`: bloque invisible al paso (sin colisión ni hitbox) 94% negro + light_dampening 15
     colocado justo afuera de las ventanas 3x2 y puertas 2x3 cuando LIGHT está apagado -> oscuridad REAL!
  2. `fnaf1:reloj_hora` (estados `fnaf1:hora` 0..7): Reloj digital LED funcional en pared que muestra la HORA REAL
     (`12:00`, `1:00`, `2:00`, `3:00`, `4:00`, `5:00`, `6:00 AM` verde, y `7` = apagado en apagón!).
  3. `fnaf1:panel_energia` (estados `fnaf1:nivel` 0..4): Medidor físico LED de energía en la pared trasera
     que baja en tiempo real de 4 barras verdes -> 3 -> 2 amarillas -> 1 roja crítica -> 0 apagado!
  4. `fnaf1:telefono` mejorado con estado `fnaf1:brillando` [0, 1] (`light_emission: 8` + textura con LED brillante
     cuando está listo para Iniciar / Continuar la siguiente noche!).
  5. `fnaf1:tapete_oficina` rediseñado como tapete profesional sobrio de goma oscura para silla (cero saturación!).
  6. Propiedad `fnaf1:en_sombra` en Freddy, Bonnie, Chica y Foxy + `part_visibility` en render controller
     para que los animatrónicos en el punto ciego de ventana/puerta NO se vean sin encender LIGHT!
  7. `fnaf1_horror_fog.json` afinado a 7.5..18.0 para que el interior de la oficina se vea nítido y presentable
     mientras afuera de ventanas/puertas manda `velo_oscuridad` en oscuridad total!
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

DIGITS_3X5 = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    ":": ["0", "1", "0", "1", "0"],
    "A": ["010", "101", "111", "101", "101"],
    "M": ["101", "111", "111", "101", "101"],
    "P": ["110", "101", "110", "100", "100"],
    "W": ["101", "101", "111", "111", "101"],
    "R": ["110", "101", "110", "101", "101"],
}


def draw_led_text(draw, text, x, y, color, glow_color=None, scale=2, spacing=1):
    # Dos pasadas: primero todo el brillo (glow), luego los píxeles LED nítidos encima!
    for paso in (0, 1):
        if paso == 0 and not glow_color:
            continue
        cx = x
        for ch in text:
            pat = DIGITS_3X5.get(ch, ["000"] * 5)
            w = len(pat[0])
            for ry, row in enumerate(pat):
                for rx, bit in enumerate(row):
                    if bit == "1":
                        x0, y0 = cx + rx * scale, y + ry * scale
                        if paso == 0:
                            draw.rectangle([x0 - 1, y0 - 1, x0 + scale, y0 + scale], fill=glow_color)
                        else:
                            draw.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill=color)
            cx += (w + spacing) * scale


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def uv_all(u, v, uw, vh):
    face = {"uv": [u, v], "uv_size": [uw, vh]}
    return {"north": face, "south": face, "east": face, "west": face, "up": face, "down": face}


def cardinal_perms():
    return [
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'north'", "components": {"minecraft:transformation": {"rotation": [0, 0, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'east'",  "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'south'", "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'west'",  "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
    ]


def build_v7():
    os.makedirs(TEX_B, exist_ok=True)
    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    with open(tt_path, "r", encoding="utf-8") as f:
        tt = json.load(f)

    # ─────────────────────────────────────────────────────────
    # 1. `fnaf1:velo_oscuridad` — Oscuridad real penetrante afuera de ventanas/puertas!
    #    94% negro profundo (`alpha=240`) + light_dampening 15 + SIN colisión ni hitbox!
    # ─────────────────────────────────────────────────────────
    vo = Image.new("RGBA", (16, 16), (3, 4, 7, 240))
    vo.save(os.path.join(TEX_B, "velo_oscuridad.png"))
    tt["texture_data"]["fnaf1_velo_oscuridad"] = {"textures": "textures/fnaf1/blocks/velo_oscuridad"}

    write_json(os.path.join(BP, "blocks", "velo_oscuridad.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:velo_oscuridad",
                "menu_category": {"category": "none"},
            },
            "components": {
                "minecraft:display_name": "Velo de Oscuridad FNAF",
                "minecraft:geometry": "minecraft:geometry.full_block",
                "minecraft:material_instances": {
                    "*": {
                        "texture": "fnaf1_velo_oscuridad",
                        "render_method": "blend",
                        "ambient_occlusion": False,
                        "face_dimming": False,
                    }
                },
                "minecraft:collision_box": False,
                "minecraft:selection_box": False,
                "minecraft:destructible_by_mining": False,
                "minecraft:destructible_by_explosion": False,
                "minecraft:light_dampening": 15,
            },
        },
    })

    # ─────────────────────────────────────────────────────────
    # 2. `fnaf1:reloj_hora` — RELOJ DIGITAL LED FUNCIONAL DE PARED (12 AM .. 6 AM + OFF!)
    # ─────────────────────────────────────────────────────────
    labels = ["12:00", "1:00", "2:00", "3:00", "4:00", "5:00", "6:00", "OFF"]
    for h_idx, txt in enumerate(labels):
        ck = Image.new("RGBA", (64, 32), (24, 26, 30, 255))
        dc = ImageDraw.Draw(ck)
        # Carcasa metálica industrial oscura
        dc.rectangle([0, 0, 63, 31], fill=(32, 36, 42, 255), outline=(14, 16, 18, 255), width=2)
        dc.rectangle([3, 3, 60, 28], fill=(10, 12, 14, 255), outline=(58, 64, 72, 255), width=1)
        if h_idx == 7:
            # Apagado en 0% energía (pantalla oscura muerta)
            dc.rectangle([5, 5, 58, 26], fill=(8, 10, 11, 255))
        else:
            is_6am = (h_idx == 6)
            col = (95, 255, 118, 255) if is_6am else (255, 56, 52, 255)
            glow = (24, 96, 34, 255) if is_6am else (112, 18, 16, 255)
            start_x = 6 if len(txt) == 5 else 11
            draw_led_text(dc, txt, start_x, 11, col, glow_color=glow, scale=2, spacing=1)
            # Indicador "AM" pequeño en esquina superior derecha
            draw_led_text(dc, "AM", 48, 6, col, glow_color=None, scale=1, spacing=1)
        fname = f"reloj_hora_{h_idx}"
        ck.save(os.path.join(TEX_B, f"{fname}.png"))
        tt["texture_data"][f"fnaf1_{fname}"] = {"textures": f"textures/fnaf1/blocks/{fname}"}

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_reloj_hora.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_reloj_hora", "texture_width": 64, "texture_height": 32},
            "bones": [{
                "name": "clock_led", "pivot": [0, 8, 8],
                "cubes": [{
                    "origin": [-7.5, 4.0, 5.8], "size": [15.0, 7.6, 2.2],
                    "uv": {
                        "north": {"uv": [0, 0], "uv_size": [64, 32]},
                        "south": {"uv": [0, 0], "uv_size": [8, 8]},
                        "east":  {"uv": [0, 0], "uv_size": [8, 8]},
                        "west":  {"uv": [0, 0], "uv_size": [8, 8]},
                        "up":    {"uv": [0, 0], "uv_size": [8, 8]},
                        "down":  {"uv": [0, 0], "uv_size": [8, 8]},
                    }
                }]
            }]
        }]
    })
    reloj_perms = cardinal_perms()
    for h_idx in range(8):
        reloj_perms.append({
            "condition": f"q.block_state('fnaf1:hora') == {h_idx}",
            "components": {
                "minecraft:material_instances": {
                    "*": {"texture": f"fnaf1_reloj_hora_{h_idx}", "render_method": "opaque", "face_dimming": False}
                },
                "minecraft:light_emission": 0 if h_idx == 7 else 4,
            }
        })
    write_json(os.path.join(BP, "blocks", "reloj_hora.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:reloj_hora",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
                "states": {"fnaf1:hora": [0, 1, 2, 3, 4, 5, 6, 7]},
            },
            "components": {
                "minecraft:display_name": "Reloj Digital de Turno FNAF",
                "minecraft:geometry": "geometry.fnaf1_reloj_hora",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_reloj_hora_0", "render_method": "opaque", "face_dimming": False}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-7.5, 4, 5.8], "size": [15, 8, 2.2]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                "minecraft:light_emission": 4,
                "minecraft:light_dampening": 0,
            },
            "permutations": reloj_perms,
        },
    })

    # ─────────────────────────────────────────────────────────
    # 3. `fnaf1:panel_energia` — MEDIDOR FÍSICO LED DE BATERÍA EN PARED (0..4 barras!)
    # ─────────────────────────────────────────────────────────
    for lvl in range(5):
        pm = Image.new("RGBA", (64, 64), (36, 40, 46, 255))
        dp = ImageDraw.Draw(pm)
        # Caja industrial metálica
        dp.rectangle([0, 0, 63, 63], fill=(42, 46, 54, 255), outline=(18, 20, 24, 255), width=2)
        dp.rectangle([4, 4, 59, 59], fill=(28, 32, 38, 255), outline=(68, 74, 84, 255), width=1)
        # Cabecera "PWR"
        hdr_col = (195, 205, 212, 255) if lvl > 0 else (72, 76, 82, 255)
        draw_led_text(dp, "PWR", 17, 7, hdr_col, scale=2, spacing=1)
        # Pantalla hundida de 4 barras LED (de abajo hacia arriba: b=0..3)
        dp.rectangle([10, 21, 53, 55], fill=(10, 12, 14, 255), outline=(56, 62, 70, 255), width=1)
        bar_cols = [
            (245, 48, 44, 255),   # barra 1 (crítica roja)
            (246, 198, 42, 255),  # barra 2 (amarilla)
            (130, 232, 64, 255),  # barra 3 (verde-lima)
            (66, 242, 98, 255),   # barra 4 (verde brillante)
        ]
        for b in range(4):
            y0 = 47 - b * 8
            y1 = y0 + 5
            if b < lvl:
                c = bar_cols[b] if lvl > 1 else (255, 42, 42, 255)
                dp.rectangle([14, y0, 49, y1], fill=c)
            else:
                dp.rectangle([14, y0, 49, y1], fill=(22, 25, 28, 255))
        fname = f"panel_energia_{lvl}"
        pm.save(os.path.join(TEX_B, f"{fname}.png"))
        tt["texture_data"][f"fnaf1_{fname}"] = {"textures": f"textures/fnaf1/blocks/{fname}"}

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_panel_energia.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_panel_energia", "texture_width": 64, "texture_height": 64},
            "bones": [{
                "name": "pwr", "pivot": [0, 8, 8],
                "cubes": [{
                    "origin": [-6.5, 1.5, 5.5], "size": [13.0, 13.0, 2.5],
                    "uv": {
                        "north": {"uv": [0, 0], "uv_size": [64, 64]},
                        "south": {"uv": [0, 0], "uv_size": [8, 8]},
                        "east":  {"uv": [0, 0], "uv_size": [8, 8]},
                        "west":  {"uv": [0, 0], "uv_size": [8, 8]},
                        "up":    {"uv": [0, 0], "uv_size": [8, 8]},
                        "down":  {"uv": [0, 0], "uv_size": [8, 8]},
                    }
                }]
            }]
        }]
    })
    pwr_perms = cardinal_perms()
    for lvl in range(5):
        pwr_perms.append({
            "condition": f"q.block_state('fnaf1:nivel') == {lvl}",
            "components": {
                "minecraft:material_instances": {
                    "*": {"texture": f"fnaf1_panel_energia_{lvl}", "render_method": "opaque", "face_dimming": False}
                },
                "minecraft:light_emission": 0 if lvl == 0 else 4,
            }
        })
    write_json(os.path.join(BP, "blocks", "panel_energia.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:panel_energia",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
                "states": {"fnaf1:nivel": [4, 3, 2, 1, 0]},
            },
            "components": {
                "minecraft:display_name": "Medidor de Energia FNAF",
                "minecraft:geometry": "geometry.fnaf1_panel_energia",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_panel_energia_4", "render_method": "opaque", "face_dimming": False}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-6.5, 1.5, 5.5], "size": [13, 13, 2.5]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.5},
                "minecraft:light_emission": 4,
                "minecraft:light_dampening": 0,
            },
            "permutations": pwr_perms,
        },
    })

    # ─────────────────────────────────────────────────────────
    # 4. TELÉFONO BRILLANTE (`fnaf1:telefono` con estado `fnaf1:brillando: [0, 1]`)!
    #    Cuando brilla (listo para Iniciar / Continuar Noche), su textura enciende un halo dorado/LED
    #    y emite luz (`light_emission: 8`)!
    # ─────────────────────────────────────────────────────────
    tel_src = os.path.join(TEX_B, "telefono.png")
    if os.path.exists(tel_src):
        tb = Image.open(tel_src).convert("RGBA")
        px = tb.load()
        w, h = tb.size
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                # Baño cálido dorado/brillante estilo objeto interactivo destacado!
                nr = min(255, int(r * 1.35 + 58))
                ng = min(255, int(g * 1.28 + 44))
                nb = min(255, int(b * 0.95 + 8))
                px[x, y] = (nr, ng, nb, a)
        tb.save(os.path.join(TEX_B, "telefono_brillo.png"))
        tt["texture_data"]["fnaf1_telefono_brillo"] = {"textures": "textures/fnaf1/blocks/telefono_brillo"}

    tel_perms = cardinal_perms() + [
        {
            "condition": "q.block_state('fnaf1:brillando') == 0",
            "components": {
                "minecraft:material_instances": {"*": {"texture": "fnaf1_telefono", "render_method": "opaque"}},
                "minecraft:light_emission": 0,
            }
        },
        {
            "condition": "q.block_state('fnaf1:brillando') == 1",
            "components": {
                "minecraft:material_instances": {"*": {"texture": "fnaf1_telefono_brillo", "render_method": "opaque", "face_dimming": False}},
                "minecraft:light_emission": 8,
            }
        },
    ]
    write_json(os.path.join(BP, "blocks", "telefono.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:telefono",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
                "states": {"fnaf1:brillando": [0, 1]},
            },
            "components": {
                "minecraft:display_name": "Telefono de Oficina FNAF",
                "minecraft:geometry": "geometry.fnaf1_telefono",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_telefono", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-5, 0, -4], "size": [10, 5, 8]},
                "minecraft:selection_box": {"origin": [-5, 0, -4], "size": [10, 5.5, 8]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.5},
                "minecraft:light_emission": 0,
                "minecraft:light_dampening": 0,
                "fnaf1:telefono_cc": {},
            },
            "permutations": tel_perms,
        },
    })

    # ─────────────────────────────────────────────────────────
    # 5. TAPETE SOBRIO DE GOMA OSCURA PARA SILLA (`fnaf1:tapete_oficina`)
    #    Reemplaza el diseño rojo/dorado llamativo por un protector profesional de oficina industrial!
    # ─────────────────────────────────────────────────────────
    tp = Image.new("RGBA", (32, 32), (34, 36, 40, 255))
    dt = ImageDraw.Draw(tp)
    dt.rectangle([0, 0, 31, 31], fill=(32, 34, 38, 255), outline=(22, 24, 28, 255))
    dt.rectangle([2, 2, 29, 29], fill=(40, 43, 48, 255), outline=(54, 58, 64, 255))
    for y in range(4, 28, 4):
        dt.line([(4, y), (27, y)], fill=(34, 37, 42, 255))
    rng = random.Random(905)
    pxt = tp.load()
    for y in range(32):
        for x in range(32):
            r, g, b, a = pxt[x, y]
            d = rng.randint(-3, 3)
            pxt[x, y] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)), a)
    tp.save(os.path.join(TEX_B, "tapete_oficina.png"))

    # Guardar terrain_texture.json actualizado
    write_json(tt_path, tt)

    # ─────────────────────────────────────────────────────────
    # 6. PROPIEDAD `fnaf1:en_sombra` EN LOS 4 ANIMATRÓNICOS + RENDER CONTROLLER
    #    (No se ven parados en la oscuridad de la puerta/ventana hasta encender LIGHT!)
    # ─────────────────────────────────────────────────────────
    for cid in ("freddy", "bonnie", "chica", "foxy"):
        ep = os.path.join(BP, "entities", f"{cid}.json")
        with open(ep, "r", encoding="utf-8") as f:
            ed = json.load(f)
        ed["minecraft:entity"]["description"]["properties"]["fnaf1:en_sombra"] = {
            "type": "bool",
            "default": False,
            "client_sync": True,
        }
        write_json(ep, ed)

    write_json(os.path.join(RP, "render_controllers", "fnaf1_animatronic.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_animatronic": {
                "geometry": "Geometry.default",
                "part_visibility": [
                    {"*": "!q.property('fnaf1:en_sombra')"}
                ],
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
            }
        }
    })

    # ─────────────────────────────────────────────────────────
    # 7. NIEBLA `fnaf1_horror_fog.json` LIMPIA ADENTRO (7.5..18.0)
    #    Porque ahora `velo_oscuridad` + `vidrio_oficina` + `en_sombra` oscurecen los pasillos de verdad!
    # ─────────────────────────────────────────────────────────
    write_json(os.path.join(RP, "fogs", "fnaf1_horror_fog.json"), {
        "format_version": "1.16.100",
        "minecraft:fog_settings": {
            "description": {"identifier": "fnaf1:horror_fog"},
            "distance": {
                "air": {
                    "fog_start": 7.5,
                    "fog_end": 18.0,
                    "fog_color": "#05060A",
                    "render_distance_type": "fixed",
                }
            },
        },
    })

    print("OK: v7 generado (velo_oscuridad, reloj_hora LED, panel_energia LED, telefono brillante, en_sombra).")


if __name__ == "__main__":
    build_v7()
