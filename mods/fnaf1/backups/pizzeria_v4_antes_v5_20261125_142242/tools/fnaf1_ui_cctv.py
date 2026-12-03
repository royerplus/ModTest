"""
Generador de la Interfaz Visual CCTV estilo FNAF 1 original (JSON UI `RP/ui/server_form.json` + texturas pixel-art):
  - Marco CCTV transparente a pantalla completa con indicador rojo `● REC` y scanlines sutiles (`cctv_frame.png`)
  - Mapa arquitectónico blanco sobre fondo oscuro translúcido en la esquina inferior derecha (`fnaf1_cam_map.png`, 180x156)
  - 11 botones de cámara pixel-art nítidos (56x34 @ 2x) en versión apagada (gris oscuro) y activa (verde neón FNAF 1!)
    posicionados EXACTAMENTE sobre cada sala del mapa!
  - Barra ancha translúcida estilo FNAF 1 en la parte inferior central (`btn_bajar.png`) para bajar el monitor con 1 clic!
  - `RP/ui/server_form.json` condicional: solo se activa cuando `#title_text = 'fnaf1_cctv_ui'` (mantiene 100% intactos los
    demás menús de Minecraft!).
"""

import os
import json
import random
from PIL import Image, ImageDraw

BASE = r"c:\Users\PC\Downloads\royerdos"
MOD = os.path.join(BASE, "mod-fnaf1")
RP = os.path.join(MOD, "RP")
TEX_UI = os.path.join(RP, "textures", "fnaf1", "ui")
UI_DIR = os.path.join(RP, "ui")

# Mini fuente pixel-art 3x5 / 4x5 ultra nítida para etiquetas CAM 1A..7, REC, YOU, BAJAR
FONT_3X5 = {
    "A": ["010", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "101", "110", "101", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["111", "101", "101", "101", "101"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "001", "010", "010"],
    " ": ["000", "000", "000", "000", "000"],
    "-": ["000", "000", "111", "000", "000"],
}


def draw_pixel_text(draw, text, x, y, color, scale=2, spacing=1):
    cx = x
    for ch in text.upper():
        pat = FONT_3X5.get(ch, FONT_3X5[" "])
        for ry, row in enumerate(pat):
            for rx, bit in enumerate(row):
                if bit == "1":
                    draw.rectangle(
                        [cx + rx * scale, y + ry * scale, cx + (rx + 1) * scale - 1, y + (ry + 1) * scale - 1],
                        fill=color,
                    )
        cx += (3 + spacing) * scale


def text_width(text, scale=2, spacing=1):
    if not text:
        return 0
    return (len(text) * (3 + spacing) - spacing) * scale


# Coordenadas EXACTAS [x, y] de cada cámara dentro del mapa 180x156 (esquina inferior derecha!)
CAM_LAYOUT = [
    ("1a", "1A", [68,  8]),   # 0: Show Stage
    ("1b", "1B", [68,  46]),  # 1: Gran Comedor
    ("1c", "1C", [12,  70]),  # 2: Pirate Cove
    ("2a", "2A", [44,  96]),  # 3: Pasillo Oeste
    ("2b", "2B", [44,  128]), # 4: Esquina Oeste
    ("3",  "3",  [14,  112]), # 5: Supply Closet
    ("4a", "4A", [96,  96]),  # 6: Pasillo Este
    ("4b", "4B", [96,  128]), # 7: Esquina Este
    ("5",  "5",  [8,   36]),  # 8: Backstage
    ("6",  "6",  [140, 102]), # 9: Cocina (Audio Only)
    ("7",  "7",  [138, 38]),  # 10: Baños
]


def build_ui_textures():
    os.makedirs(TEX_UI, exist_ok=True)

    # 1. MARCO CCTV RESPONSIVO (funciona perfecto en PC 16:9, ultrawide 21:9, tablet 4:3 y celular 19.5:9 / 20:9!)
    #    a) Scanlines CRT sutiles en patrón repetible 16x16 (`tiled: true`)
    scan = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ds = ImageDraw.Draw(scan)
    for y in range(0, 16, 4):
        ds.line([(0, y), (15, y)], fill=(12, 20, 16, 16))
    scan.save(os.path.join(TEX_UI, "cctv_scanlines.png"))

    #    b) Píxeles nítidos para las 4 líneas blancas del marco CCTV (externa nítida + brillo interno sutil)
    bpx = Image.new("RGBA", (4, 4), (232, 236, 232, 224))
    bpx.save(os.path.join(TEX_UI, "cctv_border_px.png"))
    bglow = Image.new("RGBA", (4, 4), (232, 236, 232, 82))
    bglow.save(os.path.join(TEX_UI, "cctv_border_glow.png"))

    #    c) Insignia `● REC` dedicada a 2x (112x36 -> 56x18 UI con keep_ratio: true -> círculo siempre redondo!)
    rec = Image.new("RGBA", (112, 36), (0, 0, 0, 0))
    drec = ImageDraw.Draw(rec)
    drec.ellipse([4, 6, 28, 30], fill=(215, 28, 28, 248), outline=(255, 112, 112, 230), width=2)
    draw_pixel_text(drec, "REC", 38, 8, (242, 245, 242, 242), scale=4, spacing=1)
    rec.save(os.path.join(TEX_UI, "cctv_rec.png"))

    #    d) Conservar también `cctv_frame.png` (320x180) por compatibilidad con herramientas de vista previa
    frame = Image.new("RGBA", (320, 180), (0, 0, 0, 0))
    df = ImageDraw.Draw(frame)
    for y in range(0, 180, 4):
        df.line([(0, y), (319, y)], fill=(12, 20, 16, 16))
    df.rectangle([5, 5, 314, 174], outline=(228, 232, 228, 210), width=1)
    df.rectangle([6, 6, 313, 173], outline=(228, 232, 228, 80), width=1)
    df.ellipse([13, 12, 25, 24], fill=(215, 28, 28, 245), outline=(255, 100, 100, 220))
    draw_pixel_text(df, "REC", 30, 14, (240, 242, 240, 235), scale=2, spacing=1)
    frame.save(os.path.join(TEX_UI, "cctv_frame.png"))

    # 2. MAPA ARQUITECTÓNICO BLANCO DE LA PIZZERÍA FNAF 1 (360x312 @ 2x -> 180x156 UI!)
    W, H = 360, 312
    mp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dm = ImageDraw.Draw(mp)
    s = 2  # escala 2x para líneas ultra nítidas

    def room_box(x0, y0, x1, y1, fill=(10, 14, 12, 135)):
        dm.rectangle([x0 * s, y0 * s, x1 * s, y1 * s], fill=fill, outline=(218, 224, 218, 235), width=2)

    def door_gap(x0, y0, x1, y1):
        dm.rectangle([x0 * s, y0 * s, x1 * s, y1 * s], fill=(10, 14, 12, 150))

    # Habitaciones en el plano exacto de FNAF 1
    room_box(50,  4,   114, 28)   # Show Stage (1A)
    room_box(36,  28,  128, 84)   # Gran Comedor (1B)
    room_box(4,   28,  36,  60)   # Backstage (5)
    room_box(8,   64,  36,  92)   # Pirate Cove (1C)
    room_box(128, 28,  174, 64)   # Baños (7)
    room_box(48,  84,  68,  148)  # Pasillo Oeste (2A/2B)
    room_box(10,  104, 48,  134)  # Supply Closet (3)
    room_box(96,  84,  116, 148)  # Pasillo Este (4A/4B)
    room_box(130, 88,  174, 130)  # Cocina (6)
    room_box(68,  122, 96,  148, fill=(20, 28, 24, 175))  # OFICINA ("YOU")

    # Conectores / aberturas de puertas en el plano
    door_gap(60,  27,  104, 29)   # Stage -> Dining
    door_gap(35,  38,  37,  50)   # Backstage -> Dining
    door_gap(35,  72,  37,  84)   # Pirate Cove -> Dining
    door_gap(127, 40,  129, 52)   # Restrooms -> Dining
    door_gap(52,  83,  64,  85)   # Dining -> West Hall
    door_gap(100, 83,  112, 85)   # Dining -> East Hall
    door_gap(47,  114, 49,  124)  # Supply Closet -> West Hall
    door_gap(116, 102, 130, 112)  # East Hall -> Kitchen corridor
    dm.line([(116 * s, 102 * s), (130 * s, 102 * s)], fill=(218, 224, 218, 235), width=2)
    dm.line([(116 * s, 112 * s), (130 * s, 112 * s)], fill=(218, 224, 218, 235), width=2)
    door_gap(67,  132, 69,  142)  # West Hall -> Office
    door_gap(95,  132, 97,  142)  # East Hall -> Office

    # Mesitas sutiles en el Comedor para toque auténtico de plano FNAF 1
    for mx in (56, 92):
        for my in (38, 52, 66):
            dm.rectangle([mx * s, my * s, (mx + 16) * s, (my + 6) * s], outline=(120, 130, 124, 140), width=1)

    # Cuadrito "YOU" en la oficina!
    dm.rectangle([77 * s, 132 * s, 87 * s, 142 * s], fill=(230, 234, 230, 240))
    draw_pixel_text(dm, "YOU", 72 * s, 124 * s, (236, 240, 236, 240), scale=2, spacing=1)

    mp.save(os.path.join(TEX_UI, "fnaf1_cam_map.png"))

    # 3. 22 BOTONES DE CÁMARA CRISP (56x34 @ 2x -> 28x17 UI!) — OFF (gris) y ON (verde neón FNAF 1!)
    for slug, label, _ in CAM_LAYOUT:
        for state, bg_col, inner_col, border_col, txt_col in [
            ("off", (44, 48, 52, 238),  (60, 64, 70, 238),   (222, 226, 222, 255), (238, 242, 238, 255)),
            ("on",  (124, 186, 36, 250),(152, 216, 48, 250), (248, 255, 238, 255), (255, 255, 255, 255)),
        ]:
            b = Image.new("RGBA", (56, 34), bg_col)
            db = ImageDraw.Draw(b)
            db.rectangle([0, 0, 55, 33], fill=bg_col, outline=border_col, width=2)
            db.rectangle([3, 3, 52, 15], fill=inner_col)
            # "CAM" arriba + número ("1A", "1B", ..., "7") abajo centrado
            w_cam = text_width("CAM", scale=2, spacing=1)
            draw_pixel_text(db, "CAM", (56 - w_cam) // 2, 5, txt_col, scale=2, spacing=1)
            w_num = text_width(label, scale=2, spacing=1)
            draw_pixel_text(db, label, (56 - w_num) // 2, 19, txt_col, scale=2, spacing=1)
            b.save(os.path.join(TEX_UI, f"btn_{slug}_{state}.png"))

    # 4. BARRA ANCHA INFERIOR ESTILO FNAF 1 PARA BAJAR EL MONITOR (320x44 @ 2x -> 160x22 UI!)
    bar = Image.new("RGBA", (320, 44), (0, 0, 0, 0))
    dbar = ImageDraw.Draw(bar)
    dbar.rectangle([2, 2, 317, 41], fill=(58, 64, 70, 175), outline=(228, 234, 230, 235), width=2)
    dbar.rectangle([5, 5, 314, 38], outline=(160, 170, 166, 120), width=1)
    # Flechas dobles hacia abajo a izquierda y derecha (icono icónico de FNAF 1!)
    for fx in (22, 286):
        dbar.line([(fx - 10, 13), (fx, 23), (fx + 10, 13)], fill=(238, 244, 240, 245), width=3)
        dbar.line([(fx - 10, 21), (fx, 31), (fx + 10, 21)], fill=(238, 244, 240, 245), width=3)
    txt = "BAJAR MONITOR"
    tw = text_width(txt, scale=3, spacing=1)
    draw_pixel_text(dbar, txt, (320 - tw) // 2, 15, (242, 246, 242, 250), scale=3, spacing=1)
    bar.save(os.path.join(TEX_UI, "btn_bajar.png"))

    # La máscara comparte proporciones y borde visible con su botón, incluso al escalar la interfaz.
    for filename, base in [("btn_hover.png", b), ("btn_bajar_hover.png", bar)]:
        hov = Image.new("RGBA", base.size)
        left, top, right, bottom = base.getbbox()
        ImageDraw.Draw(hov).rectangle((left, top, right - 1, bottom - 1),
                                     fill=(255, 255, 255, 52), outline=(255, 255, 255, 220), width=2)
        hov.save(os.path.join(TEX_UI, filename))

    # 6. ESTÁTICA DE TV ANIMADA EN 4 CUADROS (128x512 -> 4 frames de 128x128 para flip_book a 18 FPS!)
    #    Grano blanco/negro CRT + bandas horizontales blancas de interferencia como en FNAF 1 original!
    strip = Image.new("RGBA", (128, 512), (0, 0, 0, 255))
    px = strip.load()
    for fidx in range(4):
        rng = random.Random(900 + fidx * 37)
        y0 = fidx * 128
        # 2-3 franjas horizontales de interferencia blanca por cuadro
        bands = [rng.randint(4, 120) for _ in range(3)]
        for y in range(128):
            in_band = any(abs(y - by) <= 2 for by in bands)
            scan = (y % 2 == 0)
            for x in range(128):
                v = rng.randint(15, 240)
                if in_band:
                    v = min(255, v + 85)
                elif scan:
                    v = max(0, v - 35)
                # Estática monocroma fría CRT
                px[x, y0 + y] = (v, min(255, v + 4), v, 255)
    strip.save(os.path.join(TEX_UI, "cctv_static_strip.png"))

    # 7. FONDO NEGRO SÓLIDO PARA CAM 6 (16x16) + BANNER CENTRADO "- CAMERA DISABLED - / AUDIO ONLY" (240x64)
    blk = Image.new("RGBA", (16, 16), (5, 6, 8, 255))
    blk.save(os.path.join(TEX_UI, "cam6_black.png"))

    ban = Image.new("RGBA", (240, 64), (0, 0, 0, 0))
    dban = ImageDraw.Draw(ban)
    t1 = "- CAMERA DISABLED -"
    t2 = "AUDIO ONLY"
    w1 = text_width(t1, scale=3, spacing=1)
    w2 = text_width(t2, scale=3, spacing=1)
    draw_pixel_text(dban, t1, (240 - w1) // 2, 10, (242, 244, 242, 250), scale=3, spacing=1)
    draw_pixel_text(dban, t2, (240 - w2) // 2, 36, (190, 198, 194, 235), scale=3, spacing=1)
    ban.save(os.path.join(TEX_UI, "cam6_banner.png"))

    # 8. BOTÓN "LUZ" JUNTO A BAJAR MONITOR (104x44 @ 2x -> 52x22 UI!) + PNG 1x1 TRANSPARENTE PARA CLIC EN PANTALLA
    luz = Image.new("RGBA", (104, 44), (0, 0, 0, 0))
    dluz = ImageDraw.Draw(luz)
    dluz.rectangle([2, 2, 101, 41], fill=(56, 62, 50, 190), outline=(238, 224, 128, 240), width=2)
    dluz.rectangle([5, 5, 98, 38], outline=(180, 170, 96, 120), width=1)
    # Iconito de foco/linterna a la izquierda + "LUZ"
    dluz.ellipse([11, 12, 25, 26], fill=(252, 232, 112, 250), outline=(255, 252, 210, 255))
    dluz.rectangle([15, 26, 21, 31], fill=(170, 174, 180, 255))
    draw_pixel_text(dluz, "LUZ", 34, 15, (252, 246, 200, 250), scale=3, spacing=1)
    luz.save(os.path.join(TEX_UI, "btn_luz_cam.png"))

    tr = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    tr.save(os.path.join(TEX_UI, "transparent.png"))
    # Brillo cálido visible mientras mantienes presionada la parte izquierda de la cámara!
    pr = Image.new("RGBA", (16, 16), (255, 250, 215, 58))
    pr.save(os.path.join(TEX_UI, "cam_light_pressed.png"))


def make_static_cam_button(name, token, tex_path, offset, size, layer=20, sound="ui.cartography_table.take_result", vol=0.55, pitch=2.0):
    """Wrapper panel con #visible por #form_button_text + @common.button limpio con textura estática 100% infalible."""
    return {
        f"{name}_wrap": {
            "type": "panel",
            "anchor_from": "top_left",
            "anchor_to": "top_left",
            "offset": offset,
            "size": size,
            "layer": layer,
            "bindings": [
                {
                    "binding_name": "#form_button_text",
                    "binding_type": "collection",
                    "binding_collection_name": "form_buttons"
                },
                {
                    "binding_type": "view",
                    "source_property_name": f"(#form_button_text = '{token}')",
                    "target_property_name": "#visible"
                }
            ],
            "controls": [
                {
                    f"{name}@common.button": {
                        "$pressed_button_name": "button.form_button_click",
                        "size": ["100%", "100%"],
                        "layer": 2,
                        "sound_name": sound,
                        "sound_volume": vol,
                        "sound_pitch": pitch,
                        "bindings": [
                            {
                                "binding_type": "collection_details",
                                "binding_collection_name": "form_buttons"
                            }
                        ],
                        "controls": [
                            {
                                "default": {
                                    "type": "image",
                                    "texture": tex_path,
                                    "size": ["100%", "100%"],
                                    "layer": 1
                                }
                            },
                            {
                                "hover": {
                                    "type": "panel",
                                    "size": ["100%", "100%"],
                                    "controls": [
                                        {
                                            "base_img": {
                                                "type": "image",
                                                "texture": tex_path,
                                                "size": ["100%", "100%"],
                                                "layer": 1
                                            }
                                        },
                                        {
                                            "hl": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/btn_hover",
                                                "size": ["100%", "100%"],
                                                "layer": 2
                                            }
                                        }
                                    ]
                                }
                            },
                            {
                                "pressed": {
                                    "type": "image",
                                    "texture": tex_path,
                                    "size": ["96%", "96%"],
                                    "layer": 1
                                }
                            }
                        ]
                    }
                }
            ]
        }
    }


def build_server_form_json():
    os.makedirs(UI_DIR, exist_ok=True)

    # 22 variantes (OFF gris + ON verde neón) de las 11 cámaras dentro del ancla del mapa (180x156 en top_right [-8, 0])
    map_controls = []
    for slug, label, pos in CAM_LAYOUT:
        map_controls.append(
            make_static_cam_button(f"cam_{slug}_off", f"FNAF_CAM_{label}_OFF", f"textures/fnaf1/ui/btn_{slug}_off", pos, [28, 17])
        )
        map_controls.append(
            make_static_cam_button(f"cam_{slug}_on",  f"FNAF_CAM_{label}_ON",  f"textures/fnaf1/ui/btn_{slug}_on",  pos, [28, 17])
        )

    # Botón BAJAR MONITOR 100% CENTRADO abajo (anchor top_middle, offset [0, 134] dentro de la franja inferior de 156px!)
    bajar_centered = {
        "bajar_monitor_wrap": {
            "type": "panel",
            "anchor_from": "top_middle",
            "anchor_to": "top_middle",
            "offset": [0, 134],
            "size": [160, 22],
            "layer": 20,
            "bindings": [
                {"binding_name": "#form_button_text", "binding_type": "collection", "binding_collection_name": "form_buttons"},
                {"binding_type": "view", "source_property_name": "(#form_button_text = 'FNAF_BAJAR')", "target_property_name": "#visible"}
            ],
            "controls": [
                {
                    "bajar_monitor@common.button": {
                        "$pressed_button_name": "button.form_button_click",
                        "size": ["100%", "100%"],
                        "layer": 2,
                        "sound_name": "random.click",
                        "sound_volume": 0.8,
                        "sound_pitch": 0.9,
                        "bindings": [
                            {"binding_type": "collection_details", "binding_collection_name": "form_buttons"}
                        ],
                        "controls": [
                            {"default": {"type": "image", "texture": "textures/fnaf1/ui/btn_bajar", "size": ["100%", "100%"], "layer": 1}},
                            {
                                "hover": {
                                    "type": "panel",
                                    "size": ["100%", "100%"],
                                    "controls": [
                                        {"base_img": {"type": "image", "texture": "textures/fnaf1/ui/btn_bajar", "size": ["100%", "100%"], "layer": 1}},
                                        {"hl": {"type": "image", "texture": "textures/fnaf1/ui/btn_bajar_hover", "size": ["100%", "100%"], "layer": 2}}
                                    ]
                                }
                            },
                            {"pressed": {"type": "image", "texture": "textures/fnaf1/ui/btn_bajar", "size": ["96%", "96%"], "layer": 1}}
                        ]
                    }
                }
            ]
        }
    }

    # Área clicable de LUZ DE CÁMARA: EXCLUSIVAMENTE en la mitad IZQUIERDA (44% ancho, 100% dentro del viewport)!
    luz_left_only = {
        "luz_cam_area_wrap": {
            "type": "panel",
            "anchor_from": "top_left",
            "anchor_to": "top_left",
            "offset": [6, -180],
            "size": ["44%", 336],
            "layer": 1,
            "bindings": [
                {"binding_name": "#form_button_text", "binding_type": "collection", "binding_collection_name": "form_buttons"},
                {"binding_type": "view", "source_property_name": "(#form_button_text = 'FNAF_LUZ_CAM')", "target_property_name": "#visible"}
            ],
            "controls": [
                {
                    "luz_cam_area@common.button": {
                        "$pressed_button_name": "button.form_button_click",
                        "size": ["100%", "100%"],
                        "layer": 1,
                        "sound_name": "random.click",
                        "sound_volume": 0.9,
                        "sound_pitch": 1.65,
                        "bindings": [
                            {"binding_type": "collection_details", "binding_collection_name": "form_buttons"}
                        ],
                        "controls": [
                            {"default": {"type": "image", "texture": "textures/fnaf1/ui/transparent", "size": ["100%", "100%"]}},
                            {"hover":   {"type": "image", "texture": "textures/fnaf1/ui/transparent", "size": ["100%", "100%"]}},
                            {"pressed": {"type": "image", "texture": "textures/fnaf1/ui/transparent", "size": ["100%", "100%"]}}
                        ]
                    }
                }
            ]
        }
    }

    slot_controls = [
        luz_left_only,
        bajar_centered,
        {
            "map_buttons_anchor": {
                "type": "panel",
                "anchor_from": "top_right",
                "anchor_to": "top_right",
                "offset": [-8, 0],
                "size": [180, 156],
                "clips_children": False,
                "layer": 12,
                "controls": map_controls
            }
        }
    ]

    ui_doc = {
        "namespace": "server_form",

        # Quitar el fondo gris oscuro de pausa Y las animaciones vanilla de slide/fade al abrir/cerrar
        # (esas animaciones de 0.25s de common.base_screen eran las que retrasaban el nuevo form y hacian que la pantalla se deslizara!)
        "third_party_server_screen": {
            "$screen_bg_content": "server_form.fnaf1_conditional_bg",
            "$screen_animations": [],
            "$background_animations": []
        },

        "fnaf1_conditional_bg": {
            "type": "panel",
            "size": ["100%", "100%"],
            "controls": [
                {
                    "vanilla_bg@common.screen_background": {
                        "bindings": [
                            {"binding_name": "#title_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "((not (#title_text = 'fnaf1_cctv_ui')) and (not (#title_text = '')))",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                }
            ]
        },

        # Redimensionar main_screen_content a 100%x100% y rutear long_form entre vanilla y FNAF CCTV!
        "main_screen_content": {
            "type": "panel",
            "size": ["100%", "100%"],
            "controls": [
                {
                    "server_form_factory": {
                        "type": "factory",
                        "control_ids": {
                            "long_form": "@server_form.fnaf1_long_form_router",
                            "custom_form": "@server_form.custom_form"
                        }
                    }
                }
            ]
        },

        "fnaf1_long_form_router": {
            "type": "panel",
            "size": ["100%", "100%"],
            "controls": [
                {
                    "fnaf1_cctv_screen@server_form.fnaf1_cctv_screen": {
                        "bindings": [
                            {"binding_name": "#title_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "(#title_text = 'fnaf1_cctv_ui')",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                },
                {
                    "vanilla_long_form@server_form.long_form": {
                        "bindings": [
                            {"binding_name": "#title_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "((not (#title_text = 'fnaf1_cctv_ui')) and (not (#title_text = '')))",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                }
            ]
        },

        # ANIMACIONES NATIVAS DE ESTÁTICA DE TV (18 FPS flip_book + flash al cambiar de cámara!)
        "fnaf1_static_flipbook": {
            "anim_type": "flip_book",
            "initial_uv": [0, 0],
            "frame_count": 4,
            "frame_step": 128,
            "fps": 18,
            "reversible": False,
            "easing": "linear"
        },

        "fnaf1_switch_flash_wait": {
            "anim_type": "wait",
            "duration": 0.25,
            "next": "@server_form.fnaf1_switch_flash_fade"
        },

        "fnaf1_switch_flash_fade": {
            "anim_type": "alpha",
            "easing": "out_quad",
            "duration": 0.24,
            "from": 0.96,
            "to": 0.0,
            "destroy_at_end": "switch_static_flash"
        },

        # PANTALLA COMPLETA TRANSPARENTE DEL MONITOR CCTV DE FNAF 1
        "fnaf1_cctv_screen": {
            "type": "panel",
            "size": ["100%", "100%"],
            "layer": 2,
            "controls": [
                # 1A. Pantalla negra + estática + "- CAMERA DISABLED - AUDIO ONLY" exclusiva de CAM 6!
                {
                    "cam6_disabled_overlay": {
                        "type": "panel",
                        "size": ["100%", "100%"],
                        "layer": 1,
                        "bindings": [
                            {"binding_name": "#form_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "(not ((#form_text - 'AUDIO ONLY') = #form_text))",
                                "target_property_name": "#visible"
                            }
                        ],
                        "controls": [
                            {
                                "cam6_bg": {
                                    "type": "image",
                                    "texture": "textures/fnaf1/ui/cam6_black",
                                    "size": ["100%", "100%"],
                                    "keep_ratio": False,
                                    "layer": 1
                                }
                            },
                            {
                                "cam6_static": {
                                    "type": "image",
                                    "texture": "textures/fnaf1/ui/cctv_static_strip",
                                    "uv": "@server_form.fnaf1_static_flipbook",
                                    "uv_size": [128, 128],
                                    "size": ["100%", "100%"],
                                    "alpha": 0.30,
                                    "layer": 2,
                                    "fill": True
                                }
                            },
                            {
                                "cam6_text_img": {
                                    "type": "image",
                                    "texture": "textures/fnaf1/ui/cam6_banner",
                                    "anchor_from": "center",
                                    "anchor_to": "center",
                                    "offset": [0, -14],
                                    "size": [180, 48],
                                    "layer": 3
                                }
                            }
                        ]
                    }
                },
                # 1B. Interferencia semitransparente (50% más suave!) SOLO cuando un animatrónico se mueve en cámaras visibles!
                {
                    "anim_interference_overlay": {
                        "type": "image",
                        "texture": "textures/fnaf1/ui/cctv_static_strip",
                        "uv": "@server_form.fnaf1_static_flipbook",
                        "uv_size": [128, 128],
                        "size": ["100%", "100%"],
                        "alpha": 0.18,
                        "layer": 3,
                        "fill": True,
                        "bindings": [
                            {"binding_name": "#form_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "((not ((#form_text - 'INTERFERENCIA') = #form_text)) and ((#form_text - 'AUDIO ONLY') = #form_text))",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                },
                # 1C. Destello único de estática opaca (0.25s hold -> 0.24s fade -> destroy_at_end!)
                #     Se oculta si solo prendiste la luz de la cámara ('LUZ ACTIVA') para no tapar el flash de luz!
                {
                    "switch_static_flash": {
                        "type": "image",
                        "texture": "textures/fnaf1/ui/cctv_static_strip",
                        "uv": "@server_form.fnaf1_static_flipbook",
                        "uv_size": [128, 128],
                        "size": ["100%", "100%"],
                        "alpha": 0.96,
                        "anims": [
                            "@server_form.fnaf1_switch_flash_wait"
                        ],
                        "layer": 4,
                        "fill": True,
                        "bindings": [
                            {"binding_name": "#form_text"},
                            {
                                "binding_type": "view",
                                "source_property_name": "((#form_text - '§u§r') = #form_text)",
                                "target_property_name": "#visible"
                            }
                        ]
                    }
                },
                # 1E. Marco CCTV blanco responsivo + ● REC + scanlines (JAMÁS recorta arriba/abajo en celulares 19.5:9 / 20:9!)
                {
                    "cctv_border_overlay": {
                        "type": "panel",
                        "size": ["100%", "100%"],
                        "anchor_from": "center",
                        "anchor_to": "center",
                        "layer": 5,
                        "controls": [
                            {
                                "cctv_scanlines": {
                                    "type": "image",
                                    "texture": "textures/fnaf1/ui/cctv_scanlines",
                                    "size": ["100%", "100%"],
                                    "tiled": True,
                                    "keep_ratio": False,
                                    "layer": 1
                                }
                            },
                            {
                                "cctv_frame_outer": {
                                    "type": "panel",
                                    "anchor_from": "center",
                                    "anchor_to": "center",
                                    "size": ["100% - 10px", "100% - 10px"],
                                    "layer": 2,
                                    "controls": [
                                        {
                                            "border_top": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_px",
                                                "anchor_from": "top_middle",
                                                "anchor_to": "top_middle",
                                                "size": ["100%", 2],
                                                "keep_ratio": False,
                                                "layer": 2
                                            }
                                        },
                                        {
                                            "border_bottom": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_px",
                                                "anchor_from": "bottom_middle",
                                                "anchor_to": "bottom_middle",
                                                "size": ["100%", 2],
                                                "keep_ratio": False,
                                                "layer": 2
                                            }
                                        },
                                        {
                                            "border_left": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_px",
                                                "anchor_from": "left_middle",
                                                "anchor_to": "left_middle",
                                                "size": [2, "100% - 4px"],
                                                "keep_ratio": False,
                                                "layer": 2
                                            }
                                        },
                                        {
                                            "border_right": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_px",
                                                "anchor_from": "right_middle",
                                                "anchor_to": "right_middle",
                                                "size": [2, "100% - 4px"],
                                                "keep_ratio": False,
                                                "layer": 2
                                            }
                                        },
                                        {
                                            "glow_top": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_glow",
                                                "anchor_from": "top_middle",
                                                "anchor_to": "top_middle",
                                                "offset": [0, 2],
                                                "size": ["100% - 4px", 1],
                                                "keep_ratio": False,
                                                "layer": 1
                                            }
                                        },
                                        {
                                            "glow_bottom": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_glow",
                                                "anchor_from": "bottom_middle",
                                                "anchor_to": "bottom_middle",
                                                "offset": [0, -2],
                                                "size": ["100% - 4px", 1],
                                                "keep_ratio": False,
                                                "layer": 1
                                            }
                                        },
                                        {
                                            "glow_left": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_glow",
                                                "anchor_from": "left_middle",
                                                "anchor_to": "left_middle",
                                                "offset": [2, 0],
                                                "size": [1, "100% - 6px"],
                                                "keep_ratio": False,
                                                "layer": 1
                                            }
                                        },
                                        {
                                            "glow_right": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_border_glow",
                                                "anchor_from": "right_middle",
                                                "anchor_to": "right_middle",
                                                "offset": [-2, 0],
                                                "size": [1, "100% - 6px"],
                                                "keep_ratio": False,
                                                "layer": 1
                                            }
                                        },
                                        {
                                            "cctv_rec_badge": {
                                                "type": "image",
                                                "texture": "textures/fnaf1/ui/cctv_rec",
                                                "anchor_from": "top_left",
                                                "anchor_to": "top_left",
                                                "offset": [10, 8],
                                                "size": [56, 18],
                                                "keep_ratio": True,
                                                "layer": 3
                                            }
                                        }
                                    ]
                                }
                            }
                        ]
                    }
                },
                # 2. Etiqueta centrada limpiamente justo arriba del mapa 180x156 (¡nunca pegada al borde derecho!)
                {
                    "cam_hud_label": {
                        "type": "label",
                        "anchor_from": "bottom_right",
                        "anchor_to": "bottom_right",
                        "offset": [-10, -166],
                        "size": [176, "default"],
                        "text_alignment": "center",
                        "shadow": True,
                        "font_scale_factor": 0.95,
                        "color": [0.95, 0.98, 0.95],
                        "layer": 7,
                        "text": "#form_text",
                        "bindings": [
                            {"binding_name": "#form_text"}
                        ]
                    }
                },
                # 3. Fondo del mapa arquitectónico 180x156 en bottom_right [-8, -8]
                {
                    "fnaf1_map_bg": {
                        "type": "panel",
                        "anchor_from": "bottom_right",
                        "anchor_to": "bottom_right",
                        "offset": [-8, -8],
                        "size": [180, 156],
                        "clips_children": False,
                        "layer": 8,
                        "controls": [
                            {
                                "map_blueprint": {
                                    "type": "image",
                                    "texture": "textures/fnaf1/ui/fnaf1_cam_map",
                                    "size": ["100%", "100%"],
                                    "layer": 1
                                }
                            }
                        ]
                    }
                },
                # 4. Franja inferior de ancho 100% (156px de alto en bottom_left [0, -8]) con el stack_panel de botones:
                #    - Izquierda (44%): zona clicable de luz de cámara
                #    - Centro exacto: botón BAJAR MONITOR
                #    - Derecha ([-8, 0], 180x156): los 11 botones de cámara sobre el mapa!
                {
                    "fnaf1_all_buttons_factory": {
                        "type": "stack_panel",
                        "orientation": "vertical",
                        "anchor_from": "bottom_left",
                        "anchor_to": "bottom_left",
                        "offset": [0, -8],
                        "size": ["100%", 156],
                        "clips_children": False,
                        "allow_clipping": False,
                        "layer": 10,
                        "collection_name": "form_buttons",
                        "factory": {
                            "name": "buttons",
                            "control_ids": {
                                "button": "server_form.fnaf1_button_slot",
                                "label": "@server_form.dynamic_label",
                                "header": "@server_form.dynamic_header",
                                "divider": "@settings_common.option_group_section_divider"
                            }
                        },
                        "bindings": [
                            {
                                "binding_name": "#form_button_contents",
                                "binding_name_override": "#collection_length"
                            }
                        ]
                    }
                }
            ]
        },

        # Cada slot tiene ancho 100% y altura 0 -> todos nacen en el borde superior de la franja inferior de 156px!
        "fnaf1_button_slot": {
            "type": "panel",
            "size": ["100%", 0],
            "clips_children": False,
            "allow_clipping": False,
            "controls": slot_controls
        }
    }

    with open(os.path.join(UI_DIR, "server_form.json"), "w", encoding="utf-8") as f:
        json.dump(ui_doc, f, indent=2, ensure_ascii=False)
    print("OK: Texturas CCTV FNAF 1 + RP/ui/server_form.json generados.")


if __name__ == "__main__":
    build_ui_textures()
    build_server_form_json()
