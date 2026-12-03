"""
Generador Visual de Cinemáticas, Pantallas Raras, Pósteres y HUD Pixel-Art para FNAF 1:
  1. 29 texturas pixel-art 320x180 en `RP/textures/fnaf1/ui/cine/`:
     - Estática CRT 4 cuadros (`static_0..3.png`) + viñeta/scanlines CRT (`crt_vignette.png`)
     - Periódico introductorio "Help Wanted" (`help_wanted.png`)
     - Animación 5 AM -> 6 AM en 6 cuadros (`six_am_0..5.png`)
     - Game Over POV dentro del traje de Freddy (`gameover_mask.png` + `gameover_suit.png`)
     - Finales oficiales: Cheque Noche 5 ($120.00), Cheque Overtime Noche 6 ($120.50), Carta Despido Noche 7
     - Eventos raros reales: Creepy Start (Bonnie sin ojos + pupilas blancas), Creepy End (Golden Freddy + glitch),
       Alucinaciones (IT'S ME, Bonnie, Freddy ojos humanos, niños llorando), 4 Recortes de Periódico CAM 4B
  2. Variantes reales en el mundo 3D:
     - `fnaf1:poster_celebrate`: variante 0 (normal), 1 (Freddy arrancándose cabeza CAM 2B), 2 (Golden Freddy CAM 2B)
     - `fnaf1:poster_reglas`: variante 0 (normal), 1..4 (4 periódicos CAM 4B), 5 (niños llorando CAM 4A), 6 (IT'S ME CAM 4A)
     - `fnaf1:cabeza_repuesto`: estado `fnaf1:mirando` 0 (normal) / 1 (mirando directo a CAM 5 con pupilas blancas)
  3. Inyección limpia en `RP/ui/hud_screen.json` preservando intacta la animación del monitor (`mon_f1..6`).
"""

import json
import math
import os
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")
CINE_DIR = os.path.join(RP, "textures", "fnaf1", "ui", "cine")
BLK_DIR = os.path.join(RP, "textures", "fnaf1", "blocks")
TTF = os.path.join(BASE, "referencia", "vanilla-items", "minecraft.ttf")

W, H = 320, 180


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def get_font(size):
    try:
        return ImageFont.truetype(TTF, size)
    except OSError:
        return ImageFont.load_default()


def add_crt_grain(img, seed=1, scan_strength=0.18, grain=12, vignette=0.45):
    """Aplica grano retro, scanlines CRT y viñeta suave manteniendo estética pixel-art nítida."""
    arr = np.asarray(img.convert("RGBA")).astype(np.float32)
    rng = np.random.default_rng(seed)
    h, w, _ = arr.shape
    noise = rng.integers(-grain, grain + 1, size=(h, w, 1)).astype(np.float32)
    arr[:, :, :3] += noise
    # Scanlines horizontales cada 2 filas
    arr[1::2, :, :3] *= (1.0 - scan_strength)
    # Viñeta radial sutil
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w * 0.5) / (w * 0.5)
    ny = (yy - h * 0.5) / (h * 0.5)
    vig = np.clip(1.0 - vignette * (nx * nx + ny * ny) * 0.65, 0.18, 1.0)
    arr[:, :, :3] *= vig[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def draw_centered_text(draw, y, text, font, fill, shadow=(10, 8, 12, 230), ox=1, oy=1):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = (W - tw) // 2
    if shadow is not None:
        draw.text((x + ox, y + oy), text, font=font, fill=shadow)
    draw.text((x, y), text, font=font, fill=fill)
    return x, tw


def draw_wrapped(draw, x, y, max_w, text, font, fill, line_h=10):
    words = text.split(" ")
    line = ""
    cy = y
    for w in words:
        cand = (line + " " + w).strip()
        if draw.textlength(cand, font=font) <= max_w or not line:
            line = cand
        else:
            draw.text((x, cy), line, font=font, fill=fill)
            cy += line_h
            line = w
    if line:
        draw.text((x, cy), line, font=font, fill=fill)
        cy += line_h
    return cy


def _draw_bear_face(draw, cx, cy, scale, fur, muzzle, dark, hat_col, eye_mode="void", pupils=False, teeth_open=False):
    """Dibuja un rostro pixel-art expresivo de Freddy / Golden Freddy a escala arbitraria."""
    s = scale
    # Orejas redondeadas
    for side in (-1, 1):
        ex = cx + side * int(34 * s)
        ey = cy - int(32 * s)
        draw.ellipse((ex - int(13 * s), ey - int(13 * s), ex + int(13 * s), ey + int(13 * s)), fill=fur, outline=dark)
        draw.ellipse((ex - int(7 * s), ey - int(7 * s), ex + int(7 * s), ey + int(7 * s)), fill=dark)

    # Sombrero de copa
    draw.rectangle((cx - int(22 * s), cy - int(42 * s), cx + int(22 * s), cy - int(36 * s)), fill=hat_col)
    draw.rectangle((cx - int(14 * s), cy - int(62 * s), cx + int(14 * s), cy - int(40 * s)), fill=hat_col)

    # Cráneo principal + mejillas anchas
    draw.rounded_rectangle((cx - int(38 * s), cy - int(38 * s), cx + int(38 * s), cy + int(24 * s)), radius=int(12 * s), fill=fur, outline=dark)
    draw.ellipse((cx - int(46 * s), cy - int(6 * s), cx + int(46 * s), cy + int(30 * s)), fill=fur, outline=dark)

    # Cejas gruesas
    for side in (-1, 1):
        bx0 = cx + side * int(7 * s)
        bx1 = cx + side * int(27 * s)
        x0, x1 = min(bx0, bx1), max(bx0, bx1)
        draw.rectangle((x0, cy - int(25 * s), x1, cy - int(19 * s)), fill=dark)

    # Cuencas de ojos
    for side in (-1, 1):
        ox = cx + side * int(17 * s)
        oy = cy - int(10 * s)
        r = int(10 * s)
        draw.ellipse((ox - r, oy - r, ox + r, oy + r), fill=(6, 5, 9, 255))
        if eye_mode == "human":
            # Ojos humanos inquietantes inyectados en sangre (alucinación oficial FNAF 1)
            draw.ellipse((ox - int(8 * s), oy - int(7 * s), ox + int(8 * s), oy + int(7 * s)), fill=(225, 212, 205, 255))
            draw.line((ox - int(7 * s), oy, ox - int(4 * s), oy - int(2 * s)), fill=(168, 42, 42, 255), width=1)
            draw.line((ox + int(4 * s), oy + int(1 * s), ox + int(7 * s), oy + int(2 * s)), fill=(168, 42, 42, 255), width=1)
            draw.ellipse((ox - int(4.5 * s), oy - int(4.5 * s), ox + int(4.5 * s), oy + int(4.5 * s)), fill=(52, 108, 162, 255))
            draw.ellipse((ox - int(2.2 * s), oy - int(2.2 * s), ox + int(2.2 * s), oy + int(2.2 * s)), fill=(8, 8, 12, 255))
            draw.point((ox - int(1.5 * s), oy - int(2 * s)), fill=(250, 250, 255, 255))
        elif eye_mode == "void" and pupils:
            pr = max(1, int(2 * s))
            draw.rectangle((ox - pr, oy - pr, ox + pr, oy + pr), fill=(242, 246, 255, 255))
        elif eye_mode == "blue":
            draw.ellipse((ox - int(7 * s), oy - int(7 * s), ox + int(7 * s), oy + int(7 * s)), fill=(215, 218, 224, 255))
            draw.ellipse((ox - int(4 * s), oy - int(4 * s), ox + int(4 * s), oy + int(4 * s)), fill=(72, 152, 228, 255))
            draw.ellipse((ox - int(2 * s), oy - int(2 * s), ox + int(2 * s), oy + int(2 * s)), fill=(10, 10, 16, 255))

    # Hocico + pecas + nariz
    draw.ellipse((cx - int(26 * s), cy + int(2 * s), cx + int(26 * s), cy + int(24 * s)), fill=muzzle, outline=dark)
    draw.polygon([(cx - int(10 * s), cy + int(3 * s)), (cx + int(10 * s), cy + int(3 * s)), (cx, cy + int(12 * s))], fill=(18, 16, 22, 255))
    for sx in (-17, -12, -14, 12, 17, 14):
        sy = 14 if abs(sx) != 14 else 18
        draw.rectangle((cx + int(sx * s), cy + int(sy * s), cx + int(sx * s) + 1, cy + int(sy * s) + 1), fill=dark)

    # Mandíbula abierta / cerrada con dientes cuadrados animatrónicos
    jaw_drop = int(20 * s) if teeth_open else int(8 * s)
    draw.rectangle((cx - int(24 * s), cy + int(22 * s), cx + int(24 * s), cy + int(22 * s) + jaw_drop), fill=(10, 7, 11, 255))
    # Dientes inferiores y endosqueleto
    for i in range(-3, 4):
        tx = cx + int(i * 6.2 * s)
        draw.rectangle((tx - int(2.2 * s), cy + int(18 * s) + jaw_drop, tx + int(2.2 * s), cy + int(24 * s) + jaw_drop), fill=(224, 214, 192, 255), outline=(42, 36, 34, 255))
        if teeth_open:
            draw.rectangle((tx - int(1.6 * s), cy + int(22 * s), tx + int(1.6 * s), cy + int(27 * s)), fill=(165, 162, 155, 255))
    draw.rounded_rectangle((cx - int(27 * s), cy + int(23 * s) + jaw_drop, cx + int(27 * s), cy + int(34 * s) + jaw_drop), radius=int(6 * s), fill=fur, outline=dark)


def _draw_bonnie_face(draw, cx, cy, scale, pupils=False, cross_eyed=False):
    """Dibuja primer plano inquietante en pixel art de Bonnie sin ojos (Creepy Start / alucinación)."""
    s = scale
    fur = (92, 78, 148, 255)
    fur_hi = (118, 102, 178, 255)
    muzzle = (146, 134, 196, 255)
    dark = (24, 18, 38, 255)

    # Orejas largas de conejo saliendo hacia arriba
    for side in (-1, 1):
        ex = cx + side * int(22 * s)
        draw.rectangle((ex - int(9 * s), cy - int(84 * s), ex + int(9 * s), cy - int(32 * s)), fill=fur, outline=dark)
        draw.rectangle((ex - int(4 * s), cy - int(78 * s), ex + int(4 * s), cy - int(38 * s)), fill=(138, 108, 158, 255))
        # Bisagra metálica de la oreja
        draw.rectangle((ex - int(9 * s), cy - int(58 * s), ex + int(9 * s), cy - int(55 * s)), fill=(48, 52, 62, 255))

    # Cabeza ovalada y mejillas abultadas características de Bonnie
    draw.rounded_rectangle((cx - int(36 * s), cy - int(38 * s), cx + int(36 * s), cy + int(18 * s)), radius=int(14 * s), fill=fur, outline=dark)
    draw.ellipse((cx - int(48 * s), cy - int(4 * s), cx + int(48 * s), cy + int(32 * s)), fill=fur_hi, outline=dark)
    draw.ellipse((cx - int(34 * s), cy - int(34 * s), cx + int(34 * s), cy + int(12 * s)), fill=fur)

    # Cuencas negras profundas (huecas)
    for side in (-1, 1):
        ox = cx + side * int(17 * s)
        oy = cy - int(11 * s)
        r = int(11.5 * s)
        draw.ellipse((ox - r, oy - r, ox + r, oy + r), fill=(4, 3, 7, 255), outline=(18, 14, 28, 255))
        if pupils:
            px_off = -int(3 * s) * side if cross_eyed else 0
            pr = max(1, int(2.2 * s))
            draw.rectangle((ox + px_off - pr, oy - pr, ox + px_off + pr, oy + pr), fill=(246, 248, 255, 255))
            draw.rectangle((ox + px_off - pr - 1, oy - pr - 1, ox + px_off + pr + 1, oy + pr + 1), outline=(140, 155, 195, 140))

    # Hocico ancho con nariz triangular negra
    draw.ellipse((cx - int(29 * s), cy + int(1 * s), cx + int(29 * s), cy + int(24 * s)), fill=muzzle, outline=dark)
    draw.polygon([(cx - int(10 * s), cy + int(2 * s)), (cx + int(10 * s), cy + int(2 * s)), (cx, cy + int(11 * s))], fill=(14, 12, 18, 255))
    draw.line((cx, cy + int(11 * s), cx, cy + int(19 * s)), fill=dark, width=2)

    # Boca entreabierta y mandíbula pesada con dientes de bloque
    draw.rectangle((cx - int(25 * s), cy + int(20 * s), cx + int(25 * s), cy + int(34 * s)), fill=(8, 6, 12, 255))
    for i in range(-3, 4):
        tx = cx + int(i * 6.5 * s)
        draw.rectangle((tx - int(2.4 * s), cy + int(20 * s), tx + int(2.4 * s), cy + int(26 * s)), fill=(224, 218, 206, 255), outline=(36, 32, 42, 255))
        draw.rectangle((tx - int(2.4 * s), cy + int(29 * s), tx + int(2.4 * s), cy + int(35 * s)), fill=(214, 206, 192, 255), outline=(36, 32, 42, 255))
    draw.rounded_rectangle((cx - int(28 * s), cy + int(34 * s), cx + int(28 * s), cy + int(45 * s)), radius=int(6 * s), fill=fur, outline=dark)


# ─────────────────────────────────────────────────────────────
# 1. GENERAR TODAS LAS PANTALLAS PIXEL-ART 320x180
# ─────────────────────────────────────────────────────────────

def build_cinematic_screens():
    os.makedirs(CINE_DIR, exist_ok=True)
    f_huge = get_font(34)
    f_big = get_font(18)
    f_med = get_font(12)
    f_sm = get_font(9)
    f_xs = get_font(8)

    # A. 4 cuadros de estática TV CRT (`static_0..3.png`)
    Image.new("RGB", (1, 1), "black").save(os.path.join(CINE_DIR, "negro.png"))
    for i in range(4):
        rng = np.random.default_rng(700 + i * 31)
        # Estática pixelada gruesa (2x2 texels por grano) para sensación retro CRT
        small = rng.integers(14, 238, size=(H // 2, W // 2), dtype=np.uint8)
        g = np.repeat(np.repeat(small, 2, axis=0), 2, axis=1)
        # Bandas horizontales de barrido VHS/CRT
        band_y = (i * 44 + 18) % H
        g[band_y:min(H, band_y + 14), :] = np.clip(g[band_y:min(H, band_y + 14), :].astype(np.int16) + 48, 0, 255).astype(np.uint8)
        g[1::2, :] = (g[1::2, :] * 0.72).astype(np.uint8)
        rgba = np.zeros((H, W, 4), dtype=np.uint8)
        rgba[:, :, 0] = g
        rgba[:, :, 1] = np.clip(g.astype(np.int16) + 4, 0, 255).astype(np.uint8)
        rgba[:, :, 2] = np.clip(g.astype(np.int16) + 8, 0, 255).astype(np.uint8)
        rgba[:, :, 3] = 242
        Image.fromarray(rgba, "RGBA").save(os.path.join(CINE_DIR, f"static_{i}.png"))

    # B. Viñeta CRT + scanlines translúcida (`crt_vignette.png`) para superponer en cámaras 3D cinematográficas
    vig = np.zeros((H, W, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    nx = (xx - W * 0.5) / (W * 0.5)
    ny = (yy - H * 0.5) / (H * 0.5)
    r2 = nx * nx + ny * ny
    alpha = np.clip((r2 - 0.35) * 185.0, 0, 215)
    # Scanlines suaves en toda la pantalla
    alpha[1::2, :] = np.maximum(alpha[1::2, :], 34)
    # Borde curvo de televisor CRT
    alpha[:4, :] = 235
    alpha[-4:, :] = 235
    alpha[:, :4] = 235
    alpha[:, -4:] = 235
    vig[:, :, 0] = 6
    vig[:, :, 1] = 8
    vig[:, :, 2] = 10
    vig[:, :, 3] = alpha.astype(np.uint8)
    Image.fromarray(vig, "RGBA").save(os.path.join(CINE_DIR, "crt_vignette.png"))

    # C. Intro "HELP WANTED" Periódico FNAF 1 (`help_wanted.png`)
    im = Image.new("RGBA", (W, H), (22, 18, 14, 255))
    d = ImageDraw.Draw(im)
    # Hoja de periódico sepia envejecida
    d.rectangle((14, 10, W - 14, H - 10), fill=(214, 198, 162, 255), outline=(66, 54, 38, 255), width=2)
    d.rectangle((19, 15, W - 19, H - 15), outline=(88, 72, 52, 255), width=1)
    # Cabecera del diario
    d.rectangle((24, 19, W - 24, 36), fill=(42, 34, 26, 255))
    draw_centered_text(d, 22, "SE BUSCA GUARDIA - HELP WANTED", f_med, (238, 224, 188, 255), shadow=None)
    draw_centered_text(d, 40, "FREDDY FAZBEAR'S PIZZA", f_med, (48, 34, 22, 255), shadow=None)
    # Recuadro fotográfico pixel-art con los 3 animatrónicos del escenario
    d.rectangle((26, 58, 152, 134), fill=(28, 22, 34, 255), outline=(56, 44, 32, 255), width=2)
    # Cortinas púrpuras + estrellas
    d.rectangle((28, 60, 42, 132), fill=(72, 30, 88, 255))
    d.rectangle((136, 60, 150, 132), fill=(72, 30, 88, 255))
    # Mini Bonnie (izq), Freddy (centro), Chica (der)
    _draw_bonnie_face(d, 56, 102, 0.30, pupils=True)
    _draw_bear_face(d, 89, 100, 0.34, (132, 82, 48, 255), (178, 128, 82, 255), (42, 26, 18, 255), (26, 24, 30, 255), eye_mode="blue")
    # Mini Chica
    d.ellipse((111, 88, 135, 114), fill=(216, 174, 48, 255), outline=(66, 48, 16, 255))
    d.polygon([(118, 102), (128, 102), (123, 110)], fill=(224, 132, 34, 255))
    d.rectangle((116, 95, 119, 98), fill=(195, 58, 142, 255))
    d.rectangle((126, 95, 129, 98), fill=(195, 58, 142, 255))
    # Texto del anuncio clasificado
    d.text((160, 58), "Pizzeria familiar busca", font=f_xs, fill=(38, 30, 22, 255))
    d.text((160, 69), "guardia de seguridad", font=f_xs, fill=(38, 30, 22, 255))
    d.text((160, 80), "para el turno nocturno.", font=f_xs, fill=(38, 30, 22, 255))
    d.line((160, 94, 294, 94), fill=(96, 78, 56, 255), width=1)
    d.text((160, 99), "HORARIO: 12 AM - 6 AM", font=f_xs, fill=(92, 28, 22, 255))
    d.text((160, 111), "PAGA: $120 / SEMANA", font=f_xs, fill=(32, 74, 38, 255))
    d.text((160, 124), "Vigilar camaras y asegurar", font=f_xs, fill=(46, 38, 28, 255))
    d.text((160, 134), "el equipo tras el cierre.", font=f_xs, fill=(46, 38, 28, 255))
    d.line((26, 146, W - 26, 146), fill=(110, 92, 66, 255), width=1)
    draw_centered_text(d, 152, "No responsables por lesiones o desmembramiento.", f_xs, (82, 66, 48, 255), shadow=None)
    add_crt_grain(im, seed=11, scan_strength=0.14, grain=10, vignette=0.50).save(os.path.join(CINE_DIR, "help_wanted.png"))

    # D. Animación 5 AM -> 6 AM CENTRADA AL PÍXEL (11 cuadros: 7 de giro mecánico suave + 4 de confeti cayendo animado!)
    # Medir ancho exacto de "5", "6" y "AM" para centrar en X = 160.0 con 0px de desfase!
    tmp_d = ImageDraw.Draw(Image.new("RGBA", (W, H)))
    w5 = tmp_d.textbbox((0, 0), "5", font=f_huge)[2] - tmp_d.textbbox((0, 0), "5", font=f_huge)[0]
    w6 = tmp_d.textbbox((0, 0), "6", font=f_huge)[2] - tmp_d.textbbox((0, 0), "6", font=f_huge)[0]
    wam = tmp_d.textbbox((0, 0), "AM", font=f_huge)[2] - tmp_d.textbbox((0, 0), "AM", font=f_huge)[0]
    w_dig = max(w5, w6)
    gap = 10
    total_w = w_dig + gap + wam
    x_dig = (W - total_w) // 2
    x_am = x_dig + w_dig + gap
    base_y = 68

    # 6 pasos fluidos del rodillo (0 -> 48 px) + 1 cuadro de destello dorado (`six_am_0..6.png`)
    roll_offsets = [0, 8, 16, 25, 34, 42, 48]
    for idx, off in enumerate(roll_offsets):
        im = Image.new("RGBA", (W, H), (4, 4, 8, 255))
        d = ImageDraw.Draw(im)
        digit_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dd = ImageDraw.Draw(digit_layer)
        dd.text((x_dig, base_y - off), "5", font=f_huge, fill=(242, 246, 255, 255))
        col6 = (255, 246, 188, 255) if idx >= 6 else (242, 246, 255, 255)
        dd.text((x_dig, base_y + 48 - off), "6", font=f_huge, fill=col6)
        # Ventana de recorte exacta para el dígito rodante
        c_x0, c_y0 = x_dig - 6, base_y - 4
        c_x1, c_y1 = x_dig + w_dig + 6, base_y + 36
        cropped = digit_layer.crop((c_x0, c_y0, c_x1, c_y1))
        im.alpha_composite(cropped, (c_x0, c_y0))
        d = ImageDraw.Draw(im)
        am_col = (255, 244, 182, 255) if idx >= 6 else (242, 246, 255, 255)
        d.text((x_am, base_y), "AM", font=f_huge, fill=am_col)
        if idx == 6:
            # Destello dorado limpio al encajar en 6 AM!
            d.line((W // 2 - 72, base_y + 44, W // 2 + 72, base_y + 44), fill=(255, 224, 96, 240), width=2)
            draw_centered_text(d, base_y + 54, "SOBREVIVISTE LA NOCHE!", f_sm, (154, 248, 174, 255))
        add_crt_grain(im, seed=20 + idx, scan_strength=0.16, grain=6, vignette=0.35).save(os.path.join(CINE_DIR, f"six_am_{idx}.png"))

    # 4 cuadros de celebración con confeti cayendo animado + pulso cálido en "6 AM" (`six_am_conf_0..3.png`)
    rng_conf = Random(600)
    confetti_base = [
        (rng_conf.randint(18, W - 22), rng_conf.randint(0, H - 1), rng_conf.randint(5, 11),
         rng_conf.choice([(245, 72, 92), (82, 228, 128), (255, 214, 72), (96, 182, 255), (218, 110, 245)]))
        for _ in range(68)
    ]
    for ci in range(4):
        im = Image.new("RGBA", (W, H), (4, 4, 8, 255))
        d = ImageDraw.Draw(im)
        # Confeti animado descendiendo con leve vaivén lateral
        for k, (bx, by, spd, col) in enumerate(confetti_base):
            cy = (by + ci * spd * 3) % H
            cx = bx + int(math.sin(ci * 1.57 + k) * 3)
            cx = max(8, min(W - 12, cx))
            # Evitar tapar directamente las letras "6 AM"
            if x_dig - 10 <= cx <= x_am + wam + 10 and base_y - 8 <= cy <= base_y + 40:
                continue
            w_p = 3 if (k + ci) % 2 == 0 else 2
            h_p = 2 if (k + ci) % 2 == 0 else 3
            d.rectangle((cx, cy, cx + w_p, cy + h_p), fill=(*col, 242))
        glow_col = (255, 246, 192, 255) if ci % 2 == 0 else (255, 232, 138, 255)
        d.text((x_dig, base_y), "6", font=f_huge, fill=glow_col)
        d.text((x_am, base_y), "AM", font=f_huge, fill=glow_col)
        bar_w = 74 if ci % 2 == 0 else 68
        d.line((W // 2 - bar_w, base_y + 44, W // 2 + bar_w, base_y + 44), fill=(255, 218, 86, 235), width=2)
        draw_centered_text(d, base_y + 54, "SOBREVIVISTE LA NOCHE!", f_sm, (148, 244, 168, 255))
        add_crt_grain(im, seed=40 + ci, scan_strength=0.15, grain=6, vignette=0.35).save(os.path.join(CINE_DIR, f"six_am_conf_{ci}.png"))

    # D2. Tarjetas oficiales de inicio de noche (Clickteam `What Day` — 12:00 AM · Noche 1..7, 100% centradas!)
    night_labels = [
        (1, "1ra Noche"),
        (2, "2da Noche"),
        (3, "3ra Noche"),
        (4, "4ta Noche"),
        (5, "5ta Noche"),
        (6, "6ta Noche - Overtime"),
        (7, "Noche 7 - Custom Night"),
    ]
    for n_num, n_lbl in night_labels:
        im = Image.new("RGBA", (W, H), (3, 3, 6, 255))
        d = ImageDraw.Draw(im)
        draw_centered_text(d, 58, "12:00 AM", f_big, (242, 244, 248, 255), shadow=(20, 20, 28, 255))
        d.line((W // 2 - 58, 88, W // 2 + 58, 88), fill=(110, 114, 128, 200), width=1)
        sub_col = (242, 110, 110, 255) if n_num >= 7 else ((248, 206, 108, 255) if n_num == 6 else (210, 214, 224, 255))
        draw_centered_text(d, 98, n_lbl, f_med, sub_col, shadow=(16, 16, 22, 255))
        draw_centered_text(d, 148, "FREDDY FAZBEAR'S PIZZA", f_xs, (108, 112, 124, 210), shadow=None)
        add_crt_grain(im, seed=150 + n_num, scan_strength=0.18, grain=8, vignette=0.45).save(
            os.path.join(CINE_DIR, f"night_{n_num}.png")
        )

    # E. Game Over POV Translúcido (`gameover_mask.png`) — superpuesto sobre cámara 3D fluida en Backstage
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    # Recorte de dos cuencas oculares oscuras muy abiertas + borde de máscara de Freddy en primer plano
    nx = (xx - W * 0.5) / (W * 0.5)
    ny = (yy - H * 0.5) / (H * 0.5)
    mask_alpha = np.clip(((nx * nx * 0.85 + ny * ny * 1.15) - 0.38) * 320.0, 0, 238)
    mask_alpha[1::2, :] = np.maximum(mask_alpha[1::2, :], 28)
    arr[:, :, 0] = 24
    arr[:, :, 1] = 14
    arr[:, :, 2] = 10
    arr[:, :, 3] = mask_alpha.astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    d = ImageDraw.Draw(im)
    # Dientes/bordes de máscara sutiles abajo y arriba
    d.rectangle((0, 0, W, 8), fill=(12, 8, 6, 240))
    d.rectangle((0, H - 10, W, H), fill=(12, 8, 6, 240))
    # Clásico "GAME OVER" rojo pixelado con margen generoso
    d.text((W - 134, H - 28), "GAME OVER", font=f_big, fill=(18, 6, 8, 220))
    d.text((W - 135, H - 29), "GAME OVER", font=f_big, fill=(218, 42, 42, 245))
    d.text((14, H - 22), "PARTS & SERVICE - CAM 05", font=f_xs, fill=(185, 178, 168, 190))
    im.save(os.path.join(CINE_DIR, "gameover_mask.png"))

    # E2. Game Over Traje de Freddy en Backstage (opaco, equilibrado y fiel a FNAF 1, `gameover_suit.png`)
    im = Image.new("RGBA", (W, H), (8, 7, 10, 255))
    d = ImageDraw.Draw(im)
    # Estantería tenebrosa izquierda con siluetas de cabezas de repuesto + spotlight central
    d.rectangle((16, 22, 74, 146), fill=(18, 15, 20, 255), outline=(28, 24, 30, 255))
    for sy in (54, 96, 136):
        d.line((18, sy, 72, sy), fill=(42, 36, 44, 255), width=2)
    d.ellipse((28, 30, 56, 52), fill=(52, 42, 74, 255), outline=(24, 18, 34, 255))  # Cabeza Bonnie en estante
    d.ellipse((30, 72, 58, 94), fill=(68, 44, 28, 255), outline=(24, 16, 12, 255))  # Cabeza Freddy en estante
    for r in range(95, 10, -5):
        a = int(6 + (95 - r) * 0.35)
        d.ellipse((W // 2 - r, 95 - r, W // 2 + r, 95 + r), fill=(26 + a // 3, 22 + a // 4, 20 + a // 4, 255))
    d.rectangle((36, 128, W - 36, 160), fill=(36, 30, 28, 255), outline=(18, 15, 16, 255))
    # Traje de Freddy desplomado con ojos humanos saliendo por las cuencas!
    _draw_bear_face(d, W // 2, 92, 0.85, (112, 68, 38, 255), (154, 106, 66, 255), (34, 20, 14, 255), (20, 18, 24, 255), eye_mode="human", teeth_open=True)
    d.text((16, H - 22), "PARTS & SERVICE - CAM 05", font=f_xs, fill=(142, 136, 128, 210))
    d.text((W - 135, H - 28), "GAME OVER", font=f_big, fill=(224, 44, 44, 255))
    add_crt_grain(im, seed=31, scan_strength=0.22, grain=14, vignette=0.65).save(os.path.join(CINE_DIR, "gameover_suit.png"))

    # F. Cheques Noche 5 ($120.00) y Noche 6 ($120.50)
    def draw_pixel_star(draw, cx, cy, col=(255, 220, 74, 255)):
        pts = [(0, -3), (0, -2), (-1, -1), (0, -1), (1, -1), (-3, 0), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (3, 0),
               (-1, 1), (0, 1), (1, 1), (-2, 2), (2, 2)]
        for dx, dy in pts:
            draw.point((cx + dx, cy + dy), fill=col)

    def save_check(filename, bg, border, title, amount, words, memo, footer, stars, seed):
        im = Image.new("RGBA", (W, H), (10, 10, 14, 255))
        d = ImageDraw.Draw(im)
        d.rectangle((16, 16, W - 16, H - 20), fill=bg, outline=border, width=2)
        d.rectangle((22, 22, W - 22, H - 26), outline=border, width=1)
        d.text((28, 28), "FAZBEAR ENTERTAINMENT", font=f_med, fill=(28, 42, 34, 255))
        d.text((28, 42), "500 Artesian Place, Suite 400", font=f_xs, fill=(58, 72, 62, 255))
        d.text((W - 92, 30), "11-12-1987", font=f_xs, fill=(44, 54, 48, 255))
        d.line((28, 55, W - 28, 55), fill=border, width=1)
        d.text((28, 61), "PAGAR A LA ORDEN DE:", font=f_xs, fill=(64, 72, 66, 255))
        d.text((34, 72), "Mike Schmidt", font=f_big, fill=(22, 28, 42, 255))
        d.line((28, 93, 210, 93), fill=border, width=1)
        d.rectangle((216, 70, W - 28, 94), fill=(248, 248, 240, 255), outline=border, width=1)
        d.text((222, 76), amount, font=f_med, fill=(24, 88, 38, 255))
        d.text((28, 100), words, font=f_xs, fill=(44, 54, 48, 255))
        d.text((28, 117), f"CONCEPTO: {memo}", font=f_xs, fill=(58, 52, 46, 255))
        d.text((200, 117), "Fazbear Ent.", font=f_sm, fill=(38, 44, 76, 255))
        d.line((192, 130, W - 28, 130), fill=border, width=1)
        draw_centered_text(d, 138, footer, f_sm, (42, 64, 48, 255), shadow=None)
        draw_centered_text(d, 165, title, f_xs, (226, 218, 178, 255))
        for si in range(stars):
            draw_pixel_star(d, 26 + si * 12, 169)
            draw_pixel_star(d, W - 26 - si * 12, 169)
        add_crt_grain(im, seed=seed, scan_strength=0.13, grain=8, vignette=0.40).save(os.path.join(CINE_DIR, filename))

    save_check(
        "paycheck_n5.png",
        (196, 216, 186, 255), (68, 98, 66, 255),
        "FIN DE LA SEMANA - NOCHE 6 DESBLOQUEADA",
        "$120.00", "Ciento veinte dolares con 00/100",
        "Semana 5", "Nos vemos la proxima semana!", 1, 51,
    )
    save_check(
        "paycheck_n6.png",
        (224, 198, 206, 255), (122, 68, 86, 255),
        "OVERTIME - CUSTOM NIGHT (NOCHE 7) ACTIVA",
        "$120.50", "Ciento veinte dolares con 50/100",
        "Tiempo Extra", "Te ganaste horas extra!", 2, 52,
    )

    # G. Carta de Despido Noche 7 (`pink_slip.png` — Notice of Termination)
    im = Image.new("RGBA", (W, H), (12, 8, 12, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((26, 14, W - 26, H - 14), fill=(232, 174, 188, 255), outline=(126, 48, 64, 255), width=2)
    d.rectangle((32, 20, W - 32, H - 20), outline=(146, 62, 78, 255), width=1)
    d.rectangle((38, 26, W - 38, 46), fill=(138, 32, 46, 255))
    draw_centered_text(d, 30, "AVISO DE DESPIDO - TERMINATION", f_med, (255, 232, 236, 255), shadow=None)
    d.text((42, 54), "EMPLEADO: Mike Schmidt", font=f_sm, fill=(58, 20, 28, 255))
    d.text((42, 69), "MOTIVOS:", font=f_sm, fill=(120, 22, 34, 255))
    d.text((48, 84), "- Manipulacion de los animatronicos", font=f_xs, fill=(46, 18, 24, 255))
    d.text((48, 97), "- Falta general de profesionalismo", font=f_xs, fill=(46, 18, 24, 255))
    d.text((48, 110), "- Olor", font=f_xs, fill=(46, 18, 24, 255))
    # Sello irónico "DESPEDIDO!" + "EMPLEADO DEL MES" tachado
    d.rectangle((196, 114, 276, 138), outline=(168, 22, 32, 255), width=2)
    d.text((206, 121), "DESPEDIDO!", font=f_sm, fill=(168, 22, 32, 255))
    d.text((42, 132), "EMPLEADO DEL MES", font=f_xs, fill=(98, 42, 54, 255))
    d.line((40, 136, 140, 136), fill=(150, 28, 36, 255), width=2)
    draw_centered_text(d, 150, "3 ESTRELLAS - FNAF 1 COMPLETADO", f_xs, (82, 22, 32, 255), shadow=None)
    for si in range(3):
        draw_pixel_star(d, 44 + si * 10, 154, (190, 38, 52, 255))
        draw_pixel_star(d, W - 44 - si * 10, 154, (190, 38, 52, 255))
    add_crt_grain(im, seed=53, scan_strength=0.14, grain=9, vignette=0.42).save(os.path.join(CINE_DIR, "pink_slip.png"))

    # H. `Creepy Start` — Bonnie sin ojos (Frame 0 cuencas negras, Frame 1 pupilas blancas)
    for idx, pupils in enumerate((False, True)):
        im = Image.new("RGBA", (W, H), (3, 2, 6, 255))
        d = ImageDraw.Draw(im)
        _draw_bonnie_face(d, W // 2, 102, 1.55, pupils=pupils)
        add_crt_grain(im, seed=60 + idx, scan_strength=0.22, grain=16, vignette=0.72).save(
            os.path.join(CINE_DIR, f"eyeless_bonnie_{idx}.png")
        )

    # I. `Creepy End` — Golden Freddy primer plano (`golden_freddy_face.png` + `golden_freddy_face_glitch.png`)
    im = Image.new("RGBA", (W, H), (5, 4, 6, 255))
    d = ImageDraw.Draw(im)
    _draw_bear_face(d, W // 2, 92, 1.85, (182, 142, 36, 255), (218, 182, 66, 255), (36, 26, 12, 255), (14, 12, 18, 255), eye_mode="void", pupils=False, teeth_open=True)
    gf_base = add_crt_grain(im, seed=71, scan_strength=0.24, grain=18, vignette=0.68)
    gf_base.save(os.path.join(CINE_DIR, "golden_freddy_face.png"))

    # Versión con distorsión cromática / desgarro CRT violento para sacudida del shriek!
    arr = np.asarray(gf_base).copy()
    arr[:, :, 0] = np.roll(arr[:, :, 0], 6, axis=1)
    arr[:, :, 2] = np.roll(arr[:, :, 2], -6, axis=1)
    for band in (28, 72, 118, 146):
        arr[band:band + 10, :, :3] = np.roll(arr[band:band + 10, :, :3], 14 if band % 4 == 0 else -12, axis=1)
    Image.fromarray(arr, "RGBA").save(os.path.join(CINE_DIR, "golden_freddy_face_glitch.png"))

    # J. Alucinaciones en partida (`hall_itsme`, `hall_bonnie`, `hall_freddy`, `hall_crying`) — simétricas y centradas!
    im = Image.new("RGBA", (W, H), (4, 3, 6, 255))
    d = ImageDraw.Draw(im)
    draw_centered_text(d, 72, "IT'S ME", f_huge, (242, 240, 236, 255), shadow=(120, 18, 24, 220), ox=2, oy=2)
    wm_w = d.textbbox((0, 0), "IT'S ME", font=f_med)[2]
    d.text((24, 22), "IT'S ME", font=f_med, fill=(130, 126, 132, 160))
    d.text((W - 24 - wm_w, 144), "IT'S ME", font=f_med, fill=(130, 126, 132, 160))
    add_crt_grain(im, seed=81, scan_strength=0.28, grain=26, vignette=0.55).save(os.path.join(CINE_DIR, "hall_itsme.png"))

    im = Image.new("RGBA", (W, H), (4, 3, 8, 255))
    d = ImageDraw.Draw(im)
    _draw_bonnie_face(d, W // 2, 102, 1.65, pupils=True, cross_eyed=True)
    add_crt_grain(im, seed=82, scan_strength=0.28, grain=24, vignette=0.68).save(os.path.join(CINE_DIR, "hall_bonnie.png"))

    im = Image.new("RGBA", (W, H), (6, 4, 5, 255))
    d = ImageDraw.Draw(im)
    _draw_bear_face(d, W // 2, 96, 1.72, (124, 74, 42, 255), (168, 118, 76, 255), (32, 18, 12, 255), (18, 16, 22, 255), eye_mode="human", teeth_open=False)
    add_crt_grain(im, seed=83, scan_strength=0.26, grain=22, vignette=0.65).save(os.path.join(CINE_DIR, "hall_freddy.png"))

    im = Image.new("RGBA", (W, H), (10, 9, 14, 255))
    d = ImageDraw.Draw(im)
    # 3 pósteres oscuros de niños llorando + "IT'S ME" rayado en la pared
    for idx_c, bx in enumerate((38, 122, 206)):
        d.rectangle((bx, 34, bx + 74, 128), fill=(192, 188, 176, 255), outline=(44, 40, 46, 255), width=2)
        cx = bx + 37
        d.ellipse((cx - 18, 52, cx + 18, 88), fill=(26, 24, 30, 255))
        # Lágrimas cayendo
        d.rectangle((cx - 9, 66, cx - 5, 86), fill=(185, 208, 232, 255))
        d.rectangle((cx + 5, 66, cx + 9, 86), fill=(185, 208, 232, 255))
        d.ellipse((cx - 12, 92, cx + 12, 122), fill=(26, 24, 30, 255))
    draw_centered_text(d, 140, "IT'S ME   -   IT'S ME", f_big, (226, 222, 218, 240))
    add_crt_grain(im, seed=84, scan_strength=0.25, grain=22, vignette=0.60).save(os.path.join(CINE_DIR, "hall_crying.png"))

    # K. 4 Recortes de Periódico del Incidente de los Niños Desaparecidos (`news_1..4.png` — CAM 4B real FNAF 1!)
    clippings = [
        (
            "news_1.png",
            "ARCHIVO CAM 4B - RECORTE 1/4",
            "NINOS DESAPARECEN EN PIZZERIA LOCAL",
            "DOS NINOS FUERON VISTOS POR ULTIMA VEZ LA NOCHE DEL 26 DE JUNIO EN FREDDY FAZBEAR'S PIZZA. "
            "LAS CAMARAS CAPTARON A UN HOMBRE VESTIDO CON TRAJE DE MASCOTA ATRAYENDOLOS A UN CUARTO TRASERO. "
            "LOS CUERPOS NUNCA FUERON ENCONTRADOS.",
            91,
        ),
        (
            "news_2.png",
            "ARCHIVO CAM 4B - RECORTE 2/4",
            "CINCO NINOS REPORTADOS DESAPARECIDOS",
            "CINCO NINOS AHORA ESTAN VINCULADOS AL INCIDENTE EN FREDDY FAZBEAR'S PIZZA, DONDE UN HOMBRE "
            "DISFRAZADO DE MASCOTA LOS ATRAJO A UNA HABITACION TRASERA. AUNQUE EL SOSPECHOSO FUE CONDENADO, "
            "LOS CUERPOS JAMAS APARECIERON.",
            92,
        ),
        (
            "news_3.png",
            "ARCHIVO CAM 4B - RECORTE 3/4",
            "PIZZERIA AMENAZADA CON CLAUSURA",
            "EL DEPARTAMENTO DE SALUD RECIBIO QUEJAS POR UN MAL OLOR PROVENIENTE DE LOS QUERIDOS ANIMATRONICOS. "
            "PADRES NOTARON LO QUE PARECIA SANGRE Y MUCOSIDAD ALREDEDOR DE LOS OJOS Y BOCAS DE LOS PERSONAJES. "
            "UN TESTIGO LOS DESCRIBIO COMO CADAVERES REANIMADOS.",
            93,
        ),
        (
            "news_4.png",
            "ARCHIVO CAM 4B - RECORTE 4/4",
            "FREDDY FAZBEAR'S CERRARA A FIN DE ANO",
            "TRAS UNA LARGA LUCHA POR MANTENERSE A FLOTE DESPUES DE LA TRAGEDIA OCURRIDA HACE ANOS, "
            "FREDDY FAZBEAR'S PIZZA ANUNCIO SU CIERRE DEFINITIVO. NINGUN COMPRADOR QUISO ASOCIAR SU NOMBRE "
            "CON LA MARCA. EL GERENTE AFIRMO: ESTOS PERSONAJES VIVIRAN EN EL CORAZON DE LOS NINOS.",
            94,
        ),
    ]
    for fname, tag, headline, body, seed in clippings:
        im = Image.new("RGBA", (W, H), (10, 12, 10, 255))
        d = ImageDraw.Draw(im)
        # Marco microfilm CRT verdoso/sepia
        d.rectangle((14, 12, W - 14, H - 12), fill=(198, 188, 158, 255), outline=(56, 48, 34, 255), width=2)
        d.rectangle((20, 18, W - 20, 32), fill=(36, 32, 24, 255))
        d.text((26, 21), tag, font=f_xs, fill=(224, 206, 134, 255))
        d.text((W - 84, 21), "MICROFILM", font=f_xs, fill=(142, 196, 132, 255))
        draw_centered_text(d, 38, headline, f_sm, (28, 22, 16, 255), shadow=None)
        d.line((24, 53, W - 24, 53), fill=(72, 60, 42, 255), width=2)
        draw_wrapped(d, 26, 60, W - 52, body, f_xs, (36, 30, 22, 255), line_h=12)
        d.line((24, H - 28, W - 24, H - 28), fill=(96, 82, 58, 255), width=1)
        draw_centered_text(d, H - 24, "[SHIFT / ESPERA PARA VOLVER A LA OFICINA]", f_xs, (82, 68, 48, 255), shadow=None)
        add_crt_grain(im, seed=seed, scan_strength=0.18, grain=13, vignette=0.48).save(os.path.join(CINE_DIR, fname))

    print("OK: 29 pantallas pixel-art 320x180 generadas en RP/textures/fnaf1/ui/cine/")


# ─────────────────────────────────────────────────────────────
# 2. VARIANTES DE BLOQUES EN EL MUNDO 3D (POSTERS CAM 2B/4A/4B + CABEZAS CAM 5)
# ─────────────────────────────────────────────────────────────

def build_world_rare_block_variants():
    os.makedirs(BLK_DIR, exist_ok=True)
    f_xs = get_font(8)

    # 1. `poster_headrip.png` (64x64 — CAM 2B Freddy arrancándose la cabeza)
    im = Image.new("RGBA", (64, 64), (24, 20, 26, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((2, 2, 61, 61), fill=(36, 28, 42, 255), outline=(188, 178, 158, 255), width=2)
    _draw_bear_face(d, 32, 34, 0.44, (124, 74, 42, 255), (168, 118, 76, 255), (30, 18, 12, 255), (18, 16, 22, 255), eye_mode="void", pupils=True, teeth_open=True)
    # Dos garras/manos tirando de los lados de la mandíbula/cabeza
    d.rectangle((6, 26, 15, 38), fill=(116, 68, 38, 255), outline=(24, 14, 10, 255))
    d.rectangle((49, 26, 58, 38), fill=(116, 68, 38, 255), outline=(24, 14, 10, 255))
    d.rectangle((14, 48, 50, 58), fill=(18, 12, 16, 255))
    add_crt_grain(im, seed=201, scan_strength=0.12, grain=10, vignette=0.35).save(os.path.join(BLK_DIR, "poster_headrip.png"))

    # 2. `poster_golden.png` (64x64 — CAM 2B Golden Freddy close-up!)
    im = Image.new("RGBA", (64, 64), (10, 8, 12, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((2, 2, 61, 61), fill=(16, 14, 18, 255), outline=(176, 148, 56, 255), width=2)
    _draw_bear_face(d, 32, 34, 0.56, (186, 146, 38, 255), (220, 184, 68, 255), (36, 26, 12, 255), (14, 12, 18, 255), eye_mode="void", pupils=False, teeth_open=True)
    add_crt_grain(im, seed=202, scan_strength=0.14, grain=12, vignette=0.40).save(os.path.join(BLK_DIR, "poster_golden.png"))

    # 3. `poster_news_1..4.png` (64x64 — CAM 4B 4 recortes de periódico en la pared)
    for idx in range(1, 5):
        im = Image.new("RGBA", (64, 64), (204, 192, 158, 255))
        d = ImageDraw.Draw(im)
        d.rectangle((1, 1, 62, 62), outline=(62, 52, 38, 255), width=2)
        d.rectangle((5, 5, 58, 14), fill=(42, 34, 26, 255))
        d.text((8, 6), f"NEWS #{idx}", font=f_xs, fill=(232, 218, 182, 255))
        # Foto oscura pequeña + columnas de texto de periódico
        d.rectangle((6, 18, 28, 38), fill=(32, 28, 26, 255), outline=(72, 60, 44, 255))
        if idx in (1, 2):
            d.ellipse((12, 22, 22, 32), fill=(138, 92, 54, 255))
        else:
            d.rectangle((10, 22, 24, 34), fill=(116, 32, 32, 255))
        for y in range(19, 58, 4):
            x0 = 32 if y < 40 else 6
            d.line((x0, y, 57, y), fill=(52, 44, 34, 255), width=2)
        add_crt_grain(im, seed=210 + idx, scan_strength=0.10, grain=9, vignette=0.25).save(os.path.join(BLK_DIR, f"poster_news_{idx}.png"))

    # 4. `poster_crying.png` (64x64 — CAM 4A niños llorando)
    im = Image.new("RGBA", (64, 64), (28, 26, 32, 255))
    d = ImageDraw.Draw(im)
    for bx in (4, 24, 44):
        d.rectangle((bx, 12, bx + 16, 52), fill=(192, 186, 174, 255), outline=(42, 38, 46, 255))
        cx = bx + 8
        d.ellipse((cx - 5, 18, cx + 5, 28), fill=(24, 22, 28, 255))
        d.line((cx - 2, 23, cx - 2, 32), fill=(176, 206, 234, 255), width=1)
        d.line((cx + 2, 23, cx + 2, 32), fill=(176, 206, 234, 255), width=1)
        d.rectangle((cx - 4, 32, cx + 4, 48), fill=(24, 22, 28, 255))
    add_crt_grain(im, seed=220, scan_strength=0.12, grain=10, vignette=0.35).save(os.path.join(BLK_DIR, "poster_crying.png"))

    # 5. `poster_itsme.png` (64x64 — CAM 4A pared con IT'S ME)
    im = Image.new("RGBA", (64, 64), (24, 22, 28, 255))
    d = ImageDraw.Draw(im)
    d.text((8, 12), "IT'S ME", font=f_xs, fill=(232, 226, 220, 255))
    d.text((14, 28), "IT'S ME", font=f_xs, fill=(208, 48, 48, 255))
    d.text((6, 44), "IT'S ME", font=f_xs, fill=(224, 218, 212, 255))
    add_crt_grain(im, seed=221, scan_strength=0.15, grain=14, vignette=0.35).save(os.path.join(BLK_DIR, "poster_itsme.png"))

    # 6. Variantes "mirando fijamente a cámara" de `cabeza_freddy`, `cabeza_bonnie`, `cabeza_endo` (CAM 5 5%!)
    for name in ("cabeza_freddy", "cabeza_bonnie", "cabeza_endo"):
        src = Image.open(os.path.join(BLK_DIR, f"{name}.png")).convert("RGBA")
        arr = np.asarray(src).copy()
        # Oscurecer ligeramente los ojos y agregar pupilas blancas inquietantes mirando directo a CAM 5
        arr[:, :, :3] = (arr[:, :, :3].astype(np.float32) * 0.82).astype(np.uint8)
        out = Image.fromarray(arr, "RGBA")
        dd = ImageDraw.Draw(out)
        # Resaltar dos puntos blancos brillantes en la zona frontal de la cabeza (u=0..16, v=0..16)
        dd.rectangle((4, 5, 6, 7), fill=(8, 6, 10, 255))
        dd.rectangle((10, 5, 12, 7), fill=(8, 6, 10, 255))
        dd.point((5, 6), fill=(252, 252, 255, 255))
        dd.point((11, 6), fill=(252, 252, 255, 255))
        out.save(os.path.join(BLK_DIR, f"{name}_stare.png"))

    # Registrar todas las texturas nuevas en `RP/textures/terrain_texture.json`
    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    tt = json.load(open(tt_path, "r", encoding="utf-8"))
    nuevas_tex = {
        "fnaf1_poster_headrip": "textures/fnaf1/blocks/poster_headrip",
        "fnaf1_poster_golden": "textures/fnaf1/blocks/poster_golden",
        "fnaf1_poster_news_1": "textures/fnaf1/blocks/poster_news_1",
        "fnaf1_poster_news_2": "textures/fnaf1/blocks/poster_news_2",
        "fnaf1_poster_news_3": "textures/fnaf1/blocks/poster_news_3",
        "fnaf1_poster_news_4": "textures/fnaf1/blocks/poster_news_4",
        "fnaf1_poster_crying": "textures/fnaf1/blocks/poster_crying",
        "fnaf1_poster_itsme": "textures/fnaf1/blocks/poster_itsme",
        "fnaf1_cabeza_freddy_stare": "textures/fnaf1/blocks/cabeza_freddy_stare",
        "fnaf1_cabeza_bonnie_stare": "textures/fnaf1/blocks/cabeza_bonnie_stare",
        "fnaf1_cabeza_endo_stare": "textures/fnaf1/blocks/cabeza_endo_stare",
    }
    for k, v in nuevas_tex.items():
        tt["texture_data"][k] = {"textures": v}
    write_json(tt_path, tt)

    # Actualizar `BP/blocks/poster_celebrate.json` con `fnaf1:variante: [0, 1, 2]`
    pc_path = os.path.join(BP, "blocks", "poster_celebrate.json")
    pc = json.load(open(pc_path, "r", encoding="utf-8"))
    pc["minecraft:block"]["description"]["states"] = {"fnaf1:variante": [0, 1, 2]}
    perms = [p for p in pc["minecraft:block"]["permutations"] if "fnaf1:variante" not in p["condition"]]
    for val, tex in ((0, "fnaf1_poster_celebrate"), (1, "fnaf1_poster_headrip"), (2, "fnaf1_poster_golden")):
        perms.append({
            "condition": f"q.block_state('fnaf1:variante') == {val}",
            "components": {
                "minecraft:material_instances": {
                    "*": {"texture": tex, "render_method": "opaque"}
                }
            },
        })
    pc["minecraft:block"]["permutations"] = perms
    write_json(pc_path, pc)

    # Actualizar `BP/blocks/poster_reglas.json` con `fnaf1:variante: [0, 1, 2, 3, 4, 5, 6]`
    pr_path = os.path.join(BP, "blocks", "poster_reglas.json")
    pr = json.load(open(pr_path, "r", encoding="utf-8"))
    pr["minecraft:block"]["description"]["states"] = {"fnaf1:variante": [0, 1, 2, 3, 4, 5, 6]}
    perms = [p for p in pr["minecraft:block"]["permutations"] if "fnaf1:variante" not in p["condition"]]
    variantes_reglas = (
        (0, "fnaf1_poster_reglas", "alpha_test"),
        (1, "fnaf1_poster_news_1", "opaque"),
        (2, "fnaf1_poster_news_2", "opaque"),
        (3, "fnaf1_poster_news_3", "opaque"),
        (4, "fnaf1_poster_news_4", "opaque"),
        (5, "fnaf1_poster_crying", "opaque"),
        (6, "fnaf1_poster_itsme", "opaque"),
    )
    for val, tex, rm in variantes_reglas:
        perms.append({
            "condition": f"q.block_state('fnaf1:variante') == {val}",
            "components": {
                "minecraft:material_instances": {
                    "*": {"texture": tex, "render_method": rm}
                }
            },
        })
    pr["minecraft:block"]["permutations"] = perms
    write_json(pr_path, pr)

    # Actualizar `BP/blocks/cabeza_repuesto.json` con `fnaf1:mirando: [0, 1]`
    cr_path = os.path.join(BP, "blocks", "cabeza_repuesto.json")
    cr = json.load(open(cr_path, "r", encoding="utf-8"))
    cr["minecraft:block"]["description"]["states"] = {
        "fnaf1:tipo": [0, 1, 2],
        "fnaf1:mirando": [0, 1],
    }
    perms = [p for p in cr["minecraft:block"]["permutations"] if "fnaf1:tipo" not in p["condition"]]
    heads = (
        (0, "geometry.fnaf1_cabeza_freddy", "fnaf1_cabeza_freddy", "fnaf1_cabeza_freddy_stare"),
        (1, "geometry.fnaf1_cabeza_bonnie", "fnaf1_cabeza_bonnie", "fnaf1_cabeza_bonnie_stare"),
        (2, "geometry.fnaf1_cabeza_endo", "fnaf1_cabeza_endo", "fnaf1_cabeza_endo_stare"),
    )
    for tipo, geo, tex_norm, tex_stare in heads:
        perms.append({
            "condition": f"q.block_state('fnaf1:tipo') == {tipo} && q.block_state('fnaf1:mirando') == 0",
            "components": {
                "minecraft:geometry": geo,
                "minecraft:material_instances": {"*": {"texture": tex_norm, "render_method": "opaque"}},
            },
        })
        perms.append({
            "condition": f"q.block_state('fnaf1:tipo') == {tipo} && q.block_state('fnaf1:mirando') == 1",
            "components": {
                "minecraft:geometry": geo,
                "minecraft:material_instances": {"*": {"texture": tex_stare, "render_method": "opaque", "face_dimming": False}},
            },
        })
    cr["minecraft:block"]["permutations"] = perms
    write_json(cr_path, cr)
    print("OK: Variantes 3D de poster_celebrate, poster_reglas y cabeza_repuesto actualizadas")


# ─────────────────────────────────────────────────────────────
# 3. ACTUALIZAR `RP/ui/hud_screen.json` (PRESERVANDO `mon_f1..6` AL 100%)
# ─────────────────────────────────────────────────────────────

def _hud_img(name, tex_path, token, layer, mode="contain", bg_alpha=1.0):
    bindings = [
        {
            "binding_name": "#hud_title_text_string",
            "binding_condition": "always",
        },
        {
            "binding_type": "view",
            "source_property_name": f"(not ((#hud_title_text_string - '{token}') = #hud_title_text_string))",
            "target_property_name": "#visible",
        },
    ]
    if mode == "contain":
        # Preserva proporción 16:9 exacta en celulares (20:9 / 21:9) y tablets (4:3) SIN recortar ni estirar,
        # rellenando las barras laterales/superiores con negro limpio para que no se asome el mundo 3D.
        bg_ctrl = {
            "type": "image",
            "texture": "textures/fnaf1/ui/cine/negro",
            "size": ["100%", "100%"],
            "anchor_from": "center",
            "anchor_to": "center",
            "keep_ratio": False,
            "fill": False,
            "layer": 0,
        }
        if bg_alpha < 1.0:
            bg_ctrl["alpha"] = bg_alpha
        return {
            name: {
                "type": "panel",
                "size": ["100%", "100%"],
                "anchor_from": "center",
                "anchor_to": "center",
                "layer": layer,
                "bindings": bindings,
                "controls": [
                    {"bg": bg_ctrl},
                    {
                        "img": {
                            "type": "image",
                            "texture": tex_path,
                            "size": ["100%", "100%"],
                            "anchor_from": "center",
                            "anchor_to": "center",
                            "keep_ratio": True,
                            "fill": False,
                            "layer": 1,
                        }
                    },
                ],
            }
        }
    img = {
        "type": "image",
        "texture": tex_path,
        "size": ["100%", "100%"],
        "anchor_from": "center",
        "anchor_to": "center",
        "layer": layer,
        "bindings": bindings,
    }
    if mode == "cover":
        img["fill"] = True
    else:
        # "stretch": encaja borde a borde sin recortar textos/bordes en pantallas alargadas (viñeta, máscara, flip de tablet)
        img["keep_ratio"] = False
        img["fill"] = False
    return {name: img}


def build_hud_screen():
    mon_controls = [
        {
            "cam_live_static": {
                "type": "image",
                "texture": "textures/fnaf1/ui/cctv_static_strip",
                "uv": "@hud.fnaf1_hud_static_flipbook",
                "uv_size": [128, 128],
                "size": ["100%", "100%"],
                "anchor_from": "center",
                "anchor_to": "center",
                "alpha": 0.07,
                "fill": True,
                "layer": 245,
                "bindings": [
                    {"binding_name": "#hud_title_text_string", "binding_condition": "always"},
                    {
                        "binding_type": "view",
                        "source_property_name": "(not ((#hud_title_text_string - '§1§2§z') = #hud_title_text_string))",
                        "target_property_name": "#visible",
                    },
                ],
            }
        }
    ] + [
        _hud_img(f"mon_f{i}", f"textures/fnaf1/ui/mon_f{i}", f"§1§0§{i}", 250, mode="stretch")
        for i in range(1, 7)
    ]

    # Capas cinematográficas y eventos raros (prefijos §1§0§ y §1§2§ ocultos en hud_title_text -> CERO caja gris!)
    # (nombre, textura, token, layer, mode, bg_alpha)
    cine_specs = [
        ("cine_negro", "textures/fnaf1/ui/cine/negro", "§1§2§0", 264, "stretch", 1.0),
        # Fondo / Pantallas completas 16:9 proporcionadas con letterboxing negro (layer 265..266)
        ("cine_help_wanted", "textures/fnaf1/ui/cine/help_wanted", "§1§0§h", 265, "contain", 1.0),
        # Animación fluida 5 AM -> 6 AM (7 cuadros rodillo + 4 cuadros confeti cayendo!)
        ("cine_six_am_0", "textures/fnaf1/ui/cine/six_am_0", "§1§0§7", 265, "contain", 1.0),
        ("cine_six_am_1", "textures/fnaf1/ui/cine/six_am_1", "§1§0§8", 265, "contain", 1.0),
        ("cine_six_am_2", "textures/fnaf1/ui/cine/six_am_2", "§1§0§9", 265, "contain", 1.0),
        ("cine_six_am_3", "textures/fnaf1/ui/cine/six_am_3", "§1§0§i", 265, "contain", 1.0),
        ("cine_six_am_4", "textures/fnaf1/ui/cine/six_am_4", "§1§0§j", 265, "contain", 1.0),
        ("cine_six_am_5", "textures/fnaf1/ui/cine/six_am_5", "§1§2§1", 265, "contain", 1.0),
        ("cine_six_am_6", "textures/fnaf1/ui/cine/six_am_6", "§1§2§2", 265, "contain", 1.0),
        ("cine_six_am_conf_0", "textures/fnaf1/ui/cine/six_am_conf_0", "§1§0§o", 265, "contain", 1.0),
        ("cine_six_am_conf_1", "textures/fnaf1/ui/cine/six_am_conf_1", "§1§2§3", 265, "contain", 1.0),
        ("cine_six_am_conf_2", "textures/fnaf1/ui/cine/six_am_conf_2", "§1§2§4", 265, "contain", 1.0),
        ("cine_six_am_conf_3", "textures/fnaf1/ui/cine/six_am_conf_3", "§1§2§5", 265, "contain", 1.0),
        # Tarjetas oficiales de inicio de noche (`12:00 AM · Noche 1..7`)
        ("cine_night_1", "textures/fnaf1/ui/cine/night_1", "§1§2§a", 265, "contain", 1.0),
        ("cine_night_2", "textures/fnaf1/ui/cine/night_2", "§1§2§b", 265, "contain", 1.0),
        ("cine_night_3", "textures/fnaf1/ui/cine/night_3", "§1§2§c", 265, "contain", 1.0),
        ("cine_night_4", "textures/fnaf1/ui/cine/night_4", "§1§2§d", 265, "contain", 1.0),
        ("cine_night_5", "textures/fnaf1/ui/cine/night_5", "§1§2§e", 265, "contain", 1.0),
        ("cine_night_6", "textures/fnaf1/ui/cine/night_6", "§1§2§f", 265, "contain", 1.0),
        ("cine_night_7", "textures/fnaf1/ui/cine/night_7", "§1§2§g", 265, "contain", 1.0),
        # Game Over, Cheques, Pink Slip, Rare Screens y Recortes
        ("cine_gameover_suit", "textures/fnaf1/ui/cine/gameover_suit", "§1§0§u", 265, "contain", 1.0),
        ("cine_paycheck_n5", "textures/fnaf1/ui/cine/paycheck_n5", "§1§0§p", 265, "contain", 1.0),
        ("cine_paycheck_n6", "textures/fnaf1/ui/cine/paycheck_n6", "§1§0§q", 265, "contain", 1.0),
        ("cine_pink_slip", "textures/fnaf1/ui/cine/pink_slip", "§1§0§r", 265, "contain", 1.0),
        ("cine_eyeless_bonnie_0", "textures/fnaf1/ui/cine/eyeless_bonnie_0", "§1§0§e", 265, "contain", 1.0),
        ("cine_eyeless_bonnie_1", "textures/fnaf1/ui/cine/eyeless_bonnie_1", "§1§0§t", 265, "contain", 1.0),
        ("cine_golden_face", "textures/fnaf1/ui/cine/golden_freddy_face", "§1§0§f", 267, "contain", 1.0),
        ("cine_golden_glitch", "textures/fnaf1/ui/cine/golden_freddy_face_glitch", "§1§0§s", 267, "contain", 1.0),
        ("cine_news_1", "textures/fnaf1/ui/cine/news_1", "§1§0§k", 265, "contain", 1.0),
        ("cine_news_2", "textures/fnaf1/ui/cine/news_2", "§1§0§l", 265, "contain", 1.0),
        ("cine_news_3", "textures/fnaf1/ui/cine/news_3", "§1§0§m", 265, "contain", 1.0),
        ("cine_news_4", "textures/fnaf1/ui/cine/news_4", "§1§0§n", 265, "contain", 1.0),
        # Máscara POV Game Over translúcida sobre Backstage 3D (layer 269, sin recortar el texto GAME OVER)
        ("cine_gameover_mask", "textures/fnaf1/ui/cine/gameover_mask", "§1§0§g", 269, "stretch", 1.0),
        # Alucinaciones instantáneas (layer 272..273)
        ("cine_hall_itsme", "textures/fnaf1/ui/cine/hall_itsme", "§1§0§w", 272, "contain", 0.72),
        ("cine_hall_bonnie", "textures/fnaf1/ui/cine/hall_bonnie", "§1§0§x", 272, "contain", 1.0),
        ("cine_hall_freddy", "textures/fnaf1/ui/cine/hall_freddy", "§1§0§y", 272, "contain", 1.0),
        ("cine_hall_crying", "textures/fnaf1/ui/cine/hall_crying", "§1§0§z", 272, "contain", 1.0),
        # Estática TV animada 4 cuadros (layer 275, cubre borde a borde)
        ("cine_static_0", "textures/fnaf1/ui/cine/static_0", "§1§0§a", 275, "cover", 1.0),
        ("cine_static_1", "textures/fnaf1/ui/cine/static_1", "§1§0§b", 275, "cover", 1.0),
        ("cine_static_2", "textures/fnaf1/ui/cine/static_2", "§1§0§c", 275, "cover", 1.0),
        ("cine_static_3", "textures/fnaf1/ui/cine/static_3", "§1§0§d", 275, "cover", 1.0),
        # Viñeta + scanlines CRT por encima de cámaras cinematográficas 3D (layer 278, borde a borde)
        ("cine_crt_vignette", "textures/fnaf1/ui/cine/crt_vignette", "§1§0§v", 278, "stretch", 1.0),
    ]
    cine_controls = [_hud_img(n, t, tok, ly, mode=m, bg_alpha=a) for (n, t, tok, ly, m, a) in cine_specs]

    hud = {
        "namespace": "hud",
        "hud_title_text": {
            "bindings": [
                {
                    "binding_name": "#hud_title_text_string",
                    "binding_condition": "always",
                },
                {
                    "binding_type": "view",
                    "source_property_name": "(((#hud_title_text_string - '§1§0§') = #hud_title_text_string) and ((#hud_title_text_string - '§1§2§') = #hud_title_text_string))",
                    "target_property_name": "#visible",
                },
            ]
        },
        "hud_actionbar_text": {
            "$fnaf1_texto_barra": "$actionbar_text",
            "visible": "(not ($fnaf1_texto_barra = '§r'))",
        },
        "fnaf1_hud_static_flipbook": {
            "anim_type": "flip_book",
            "initial_uv": [0, 0],
            "frame_count": 4,
            "frame_step": 128,
            "fps": 18,
            "reversible": False,
            "easing": "linear",
        },
        "fnaf1_monitor_layer": {
            "type": "panel",
            "size": ["100%", "100%"],
            "anchor_from": "center",
            "anchor_to": "center",
            "offset": [0, 0],
            "layer": 250,
            "controls": mon_controls,
        },
        "fnaf1_cine_layer": {
            "type": "panel",
            "size": ["100%", "100%"],
            "anchor_from": "center",
            "anchor_to": "center",
            "offset": [0, 0],
            "layer": 265,
            "controls": cine_controls,
        },
        "root_panel": {
            "modifications": [
                {
                    "array_name": "controls",
                    "operation": "insert_front",
                    "value": [
                        {"fnaf1_monitor_layer@hud.fnaf1_monitor_layer": {}},
                        {"fnaf1_cine_layer@hud.fnaf1_cine_layer": {}},
                    ],
                }
            ]
        },
    }
    write_json(os.path.join(RP, "ui", "hud_screen.json"), hud)
    print("OK: RP/ui/hud_screen.json actualizado con 29 capas cinematograficas + 6 cuadros de monitor")


if __name__ == "__main__":
    build_cinematic_screens()
    build_world_rare_block_variants()
    build_hud_screen()
