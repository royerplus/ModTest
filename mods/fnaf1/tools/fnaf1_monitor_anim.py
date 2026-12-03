"""
Generador de la animación auténtica estilo FNAF 1 al SUBIR y BAJAR el monitor CCTV:
  1. `RP/textures/fnaf1/ui/monitor_flip_up.png`   (320x2160 -> 12 cuadros de 320x180 @ 36 FPS):
     Proyección en perspectiva 3D real de la tablet/monitor metálico girando hacia ARRIBA
     desde el borde inferior hasta cubrir la pantalla (cuadros 0..7) + hold limpio (8..11).
  2. `RP/textures/fnaf1/ui/monitor_flip_down.png` (320x2160 -> 12 cuadros de 320x180 @ 36 FPS):
     Exactamente la inversa: el monitor se inclina y cae fuera de pantalla (cuadros 0..7)
     + cuadros 8..11 100% transparentes para evitar cualquier parpadeo o repetición.
  3. `RP/ui/hud_screen.json`:
     Enruta `hud_title_text_area` con códigos invisibles `§1§0§1` (SUBIR) y `§2§0§2` (BAJAR)
     sin afectar nunca a los títulos normales (`12:00 AM`, `6:00 AM`, `GAME OVER`, `0% ENERGÍA`)!
  4. `RP/sounds/fnaf1/monitor_up.ogg` y `monitor_down.ogg`:
     Sonidos mecánicos cortos estilo FNAF 1 al levantar y bajar la cámara.
"""

import os
import json
import math
import wave
import random
import tempfile
import subprocess
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
RP = os.path.join(MOD, "RP")
TEX_UI = os.path.join(RP, "textures", "fnaf1", "ui")
UI_DIR = os.path.join(RP, "ui")
SOUNDS_DIR = os.path.join(RP, "sounds", "fnaf1")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR = 22050

FW, FH = 320, 180
N_FRAMES = 12


def draw_monitor_frame(progress: float, seed: int) -> Image.Image:
    """
    Dibuja un cuadro 320x180 del monitor FNAF 1 en perspectiva 3D:
      progress = 0.0 -> casi escondido debajo del borde inferior
      progress = 1.0 -> levantado ocupando toda la pantalla (listo para la vista CCTV)
    """
    img = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    if progress <= 0.01:
        return img

    # Curva limpia y lineal-suave para que los 8 cuadros recorran TODA la pantalla (como FNAF 1 original!)
    p = max(0.0, min(1.0, progress))
    ease = p ** 1.05

    # Geometría trapezoidal 3D realista (borde superior más angosto cuando está inclinado!)
    # Cuando ease=0 -> borde superior en y=178 (abajo), borde inferior en y=210
    # Cuando ease=1 -> borde superior en y=-4 (llena toda la pantalla), borde inferior en y=184
    top_y = int(round(176 * (1.0 - ease) + (-4) * ease))
    bot_y = int(round(212 * (1.0 - ease) + 184 * ease))

    # Contracción horizontal por perspectiva en el borde superior (efecto 3D de abatimiento!)
    top_inset = int(round(68 * (1.0 - ease) ** 1.35))
    bot_inset = int(round(10 * (1.0 - ease)))

    tl = (top_inset, top_y)
    tr = (FW - 1 - top_inset, top_y)
    br = (FW - 1 - bot_inset, bot_y)
    bl = (bot_inset, bot_y)

    # Grosor del borde metálico (crece ligeramente al acercarse a los ojos)
    bezel_top = max(5, int(round(6 + 6 * ease)))
    bezel_side = max(7, int(round(10 + 4 * ease)))
    bezel_bot = max(10, int(round(14 + 4 * ease)))

    d = ImageDraw.Draw(img)

    # 1. Sombra suave proyectada detrás del borde superior del monitor
    shadow_poly = [
        (tl[0] - 4, tl[1] - 4),
        (tr[0] + 4, tr[1] - 4),
        (br[0] + 4, br[1]),
        (bl[0] - 4, bl[1]),
    ]
    d.polygon(shadow_poly, fill=(4, 5, 8, 120))

    # 2. Carcasa metálica gruesa (borde superior con grosor 3D visible al inclinarse!)
    rim_h = max(2, int(round(8 * (1.0 - ease) + 2)))
    rim_poly = [
        (tl[0] + 2, tl[1] - rim_h),
        (tr[0] - 2, tr[1] - rim_h),
        tr,
        tl,
    ]
    d.polygon(rim_poly, fill=(68, 74, 82, 255))
    d.line([(tl[0] + 2, tl[1] - rim_h), (tr[0] - 2, tr[1] - rim_h)], fill=(116, 124, 134, 255), width=1)

    # 3. Cuerpo principal del marco del monitor (gris industrial oscuro FNAF 1)
    d.polygon([tl, tr, br, bl], fill=(30, 34, 38, 255), outline=(74, 80, 88, 255))

    # Bisel interior metálico (línea clara superior e izquierda)
    def lerp2(a, b, t):
        return (int(round(a[0] + (b[0] - a[0]) * t)), int(round(a[1] + (b[1] - a[1]) * t)))

    h_span = max(1, bot_y - top_y)
    t_top = min(0.45, bezel_top / h_span)
    t_bot = max(t_top + 0.05, 1.0 - bezel_bot / h_span)

    l_top = lerp2(tl, bl, t_top)
    r_top = lerp2(tr, br, t_top)
    l_bot = lerp2(tl, bl, t_bot)
    r_bot = lerp2(tr, br, t_bot)

    stl = (l_top[0] + bezel_side, l_top[1])
    str_ = (r_top[0] - bezel_side, r_top[1])
    sbr = (r_bot[0] - bezel_side, r_bot[1])
    sbl = (l_bot[0] + bezel_side, l_bot[1])

    # 4. Pantalla CRT de cristal oscuro con brillo tenue azulado/verdoso y estática sutil!
    if str_[0] > stl[0] + 4 and sbl[1] > stl[1] + 4:
        # Marco hundido negro alrededor del cristal
        d.polygon(
            [(stl[0] - 2, stl[1] - 2), (str_[0] + 2, str_[1] - 2), (sbr[0] + 2, sbr[1] + 2), (sbl[0] - 2, sbl[1] + 2)],
            fill=(10, 12, 14, 255),
        )
        # Base del cristal CRT oscuro metálico auténtico de FNAF 1
        scr_alpha = 242 if p < 0.92 else 228
        d.polygon([stl, str_, sbr, sbl], fill=(16, 22, 20, scr_alpha))

        # Bandas CRT + grano de estática dentro del polígono de pantalla usando alpha_composite (¡sin borrar el vidrio oscuro!)
        mask = Image.new("L", (FW, FH), 0)
        ImageDraw.Draw(mask).polygon([stl, str_, sbr, sbl], fill=255)

        scr = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        ds = ImageDraw.Draw(scr)
        rng = random.Random(seed)

        # Franjas horizontales de estática TV + scanlines sobre el vidrio oscuro
        y_min = max(0, stl[1])
        y_max = min(FH - 1, sbl[1])
        bands = [rng.randint(y_min, max(y_min + 1, y_max)) for _ in range(4)]
        for y in range(y_min, y_max + 1, 2):
            in_band = any(abs(y - by) <= 2 for by in bands)
            if in_band:
                val = rng.randint(130, 210)
                ds.line([(0, y), (FW - 1, y)], fill=(val, min(255, val + 6), val, 75))
            else:
                v = rng.randint(45, 95)
                ds.line([(0, y), (FW - 1, y)], fill=(v, v + 8, v + 4, 32))

        # Reflejo diagonal especular de vidrio que se desplaza según el ángulo del monitor!
        glare_x = int(FW * (0.18 + 0.58 * ease))
        ds.polygon(
            [(glare_x - 32, y_min), (glare_x + 14, y_min), (glare_x - 42, y_max), (glare_x - 88, y_max)],
            fill=(200, 225, 218, 28),
        )

        # Borde blanco interior del visor CCTV (aparece conforme llega arriba!)
        if ease > 0.45:
            ba = int(175 * ((ease - 0.45) / 0.55))
            ds.line([stl, str_, sbr, sbl, stl], fill=(220, 232, 224, ba), width=1)

        # Recortar `scr` con `mask` y componer suavemente sobre el vidrio oscuro!
        scr_clipped = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        scr_clipped.paste(scr, (0, 0), mask)
        img = Image.alpha_composite(img, scr_clipped)
        d = ImageDraw.Draw(img)

        # 5. LED rojo/verde encendido + tornillos metálicos en el bisel inferior
        led_x = (sbl[0] + sbr[0]) // 2
        led_y = min(FH - 3, (sbl[1] + bot_y) // 2)
        if 0 <= led_y < FH - 2:
            d.rectangle([led_x - 5, led_y - 2, led_x + 5, led_y + 2], fill=(18, 20, 22, 255))
            d.rectangle([led_x - 3, led_y - 1, led_x + 3, led_y + 1], fill=(92, 236, 98, 255))

        # Detalles metálicos en biseles laterales (ranuras de ventilación / agarre)
        for side_t in (0.35, 0.50, 0.65):
            lp = lerp2(tl, bl, side_t)
            rp = lerp2(tr, br, side_t)
            if 0 <= lp[1] < FH:
                d.rectangle([lp[0] + 3, lp[1] - 2, lp[0] + 6, lp[1] + 2], fill=(56, 62, 68, 255))
                d.rectangle([rp[0] - 6, rp[1] - 2, rp[0] - 3, rp[1] + 2], fill=(56, 62, 68, 255))

    return img


def build_monitor_frames():
    os.makedirs(TEX_UI, exist_ok=True)
    # 6 cuadros individuales 320x180 nítidos en perspectiva 3D (del borde inferior a pantalla completa!)
    progs = [0.14, 0.30, 0.48, 0.68, 0.86, 1.00]
    for idx, pr in enumerate(progs, start=1):
        img = draw_monitor_frame(pr, seed=1500 + idx * 31)
        out = os.path.join(TEX_UI, f"mon_f{idx}.png")
        img.save(out)
    print(f"OK: mon_f1.png..mon_f6.png generados en {TEX_UI}")


def build_hud_screen_json():
    os.makedirs(UI_DIR, exist_ok=True)
    controls = []
    for i in range(1, 7):
        controls.append({
            f"mon_f{i}": {
                "type": "image",
                "texture": f"textures/fnaf1/ui/mon_f{i}",
                "size": ["100%", "100%"],
                "anchor_from": "center",
                "anchor_to": "center",
                "fill": True,
                "layer": 250,
                "bindings": [
                    {
                        "binding_name": "#hud_title_text_string",
                        "binding_condition": "always"
                    },
                    {
                        "binding_type": "view",
                        "source_property_name": f"(not ((#hud_title_text_string - '§1§0§{i}') = #hud_title_text_string))",
                        "target_property_name": "#visible"
                    }
                ]
            }
        })

    hud_doc = {
        "namespace": "hud",

        # Oculta el recuadro semitransparente negro/gris vanilla del título SOLO para nuestros tokens invisibles `§1§0§*`
        # (los títulos reales como 12:00 AM, 6:00 AM, 0% ENERGÍA y GAME OVER siguen 100% intactos!)
        "hud_title_text": {
            "bindings": [
                {
                    "binding_name": "#hud_title_text_string",
                    "binding_condition": "always"
                },
                {
                    "binding_type": "view",
                    "source_property_name": "((#hud_title_text_string - '§1§0§') = #hud_title_text_string)",
                    "target_property_name": "#visible"
                }
            ]
        },

        "fnaf1_monitor_layer": {
            "type": "panel",
            "size": ["100%", "100%"],
            "anchor_from": "center",
            "anchor_to": "center",
            "offset": [0, 0],
            "layer": 250,
            "controls": controls
        },

        # Inyectar directamente en `root_panel` (100% pantalla completa garantizada en Bedrock!)
        "root_panel": {
            "modifications": [
                {
                    "array_name": "controls",
                    "operation": "insert_front",
                    "value": [
                        {
                            "fnaf1_monitor_layer@hud.fnaf1_monitor_layer": {}
                        }
                    ]
                }
            ]
        }
    }

    hud_path = os.path.join(UI_DIR, "hud_screen.json")
    with open(hud_path, "w", encoding="utf-8") as f:
        json.dump(hud_doc, f, indent=2, ensure_ascii=False)
    print(f"OK: {hud_path} generado (root_panel + 6 frames sincronizados).")


if __name__ == "__main__":
    build_monitor_frames()
    build_hud_screen_json()
