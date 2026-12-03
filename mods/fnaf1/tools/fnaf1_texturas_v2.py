"""
Generador v2 de texturas pixel-art detalladas para la Pizzería completa de FNAF 1:
  - Mantiene y mejora todas las texturas base (piso ajedrezado, pared franja roja, pared oscura,
    puerta blindada grande, monitor CRT, ventilador, póster CELEBRATE!, Carl el Cupcake, teléfono, cámara)
  - Añade texturas nuevas de detalle fieles a FNAF 1:
      * Botón PUERTA dedicado (OFF rojo / ON verde brillante) -> 1 clic derecho sin Shift!
      * Botón LUZ dedicado (OFF blanco-gris / ON azul-cian brillante) -> 1 clic derecho sin Shift!
      * Cartel "IT'S ME / SORRY! OUT OF ORDER" de Pirate Cove
      * Dibujos infantiles de la pizzería en la pared (niños + Freddy/Bonnie/Chica)
      * Póster de Reglas de Seguridad ("RULES FOR SAFETY") del Pasillo Este
      * Banderines de fiesta colgantes (triángulos rojo, amarillo, azul, verde)
      * Pila de 2 monitores CRT con estática y cables para el escritorio
      * Estrella dorada colgante de techo (clásica del comedor y Pirate Cove!)
"""

import os
import random
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
RP = os.path.join(MOD, "RP")
BP = os.path.join(MOD, "BP")
FONT_PATH = os.path.join(BASE, "referencia", "vanilla-items", "minecraft.ttf")
TEX = os.path.join(RP, "textures", "fnaf1")


def ensure_dirs():
    for d in [
        os.path.join(TEX, "blocks"),
        os.path.join(TEX, "entity"),
        os.path.join(TEX, "items"),
        os.path.join(BP, "scripts"),
    ]:
        os.makedirs(d, exist_ok=True)


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(round(v))))


def add_noise(img, amount=8, seed=42):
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


# 1. BOTÓN DEDICADO DE PUERTA (OFF rojo / ON verde brillante) y BOTÓN DE LUZ (OFF gris / ON cian brillante)
def build_separate_buttons():
    def make_btn(fname, col, hi, sh, label_txt, txt_col):
        img = Image.new("RGBA", (32, 32), (48, 52, 60, 255))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 31, 31], fill=(54, 58, 66, 255))
        d.rectangle([1, 1, 30, 30], outline=(82, 88, 98, 255))
        for sx, sy in [(3, 3), (28, 3), (3, 28), (28, 28)]:
            d.point((sx, sy), fill=(135, 142, 155, 255))
        # Hueco negro y botón saliente grande
        d.rectangle([4, 5, 27, 26], fill=(18, 20, 24, 255))
        d.rectangle([5, 6, 26, 25], fill=col)
        d.line([(5, 6), (26, 6)], fill=hi)
        d.line([(5, 6), (5, 25)], fill=hi)
        d.line([(5, 25), (26, 25)], fill=sh)
        d.line([(26, 6), (26, 25)], fill=sh)
        # Texto pixelado ("DOOR" o "LIGHT")
        try:
            font = ImageFont.truetype(FONT_PATH, 7)
            bb = d.textbbox((0, 0), label_txt, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx = (32 - tw) // 2 - bb[0]
            ty = (32 - th) // 2 - bb[1]
            d.text((tx + 1, ty + 1), label_txt, font=font, fill=(18, 18, 22, 220))
            d.text((tx, ty), label_txt, font=font, fill=txt_col)
        except Exception:
            d.rectangle([10, 14, 21, 17], fill=txt_col)
        add_noise(img, 3, seed=hash(fname) & 0xFFFF)
        img.save(os.path.join(TEX, "blocks", fname))

    make_btn("boton_puerta_0.png", (185, 34, 34, 255), (235, 86, 86, 255), (96, 16, 16, 255), "DOOR", (255, 240, 240, 255))
    make_btn("boton_puerta_1.png", (42, 225, 86, 255), (145, 255, 168, 255), (18, 125, 42, 255), "DOOR", (255, 255, 255, 255))
    make_btn("boton_luz_0.png",    (176, 182, 194, 255), (225, 230, 240, 255), (98, 104, 114, 255), "LIGHT", (35, 38, 45, 255))
    make_btn("boton_luz_1.png",    (76, 218, 255, 255), (190, 248, 255, 255), (24, 118, 165, 255), "LIGHT", (255, 255, 255, 255))


# 2. CARTEL "SORRY! OUT OF ORDER" DE PIRATE COVE (64x64)
def build_pirate_sign():
    img = Image.new("RGBA", (64, 64), (156, 112, 68, 255))
    d = ImageDraw.Draw(img)
    # Tablón de madera rústico con marco oscuro
    d.rectangle([0, 0, 63, 63], fill=(116, 78, 42, 255))
    d.rectangle([3, 3, 60, 60], fill=(172, 128, 82, 255))
    for y in range(6, 60, 12):
        d.line([(3, y), (60, y)], fill=(138, 96, 56, 255))
    try:
        f1 = ImageFont.truetype(FONT_PATH, 10)
        f2 = ImageFont.truetype(FONT_PATH, 8)
        d.text((10, 10), "SORRY!", font=f1, fill=(30, 22, 18, 255))
        d.text((14, 28), "OUT OF", font=f2, fill=(135, 24, 24, 255))
        d.text((14, 42), "ORDER",  font=f2, fill=(135, 24, 24, 255))
    except Exception:
        pass
    add_noise(img, 7, seed=101)
    img.save(os.path.join(TEX, "blocks", "cartel_pirate.png"))


# 3. DIBUJOS DE NIÑOS EN LA PARED (64x64 sobre fondo transparente -> 4 hojitas pegadas!)
def build_kids_drawings():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    papers = [
        (3, 4, 28, 30),
        (34, 6, 60, 32),
        (6, 35, 31, 60),
        (36, 36, 61, 61),
    ]
    colors = [
        ((142, 86, 44, 255), (220, 48, 48, 255)),   # Freddy + globo rojo
        ((102, 84, 182, 255), (62, 175, 235, 255)), # Bonnie + estrella azul
        ((228, 195, 48, 255), (235, 118, 178, 255)),# Chica + cupcake rosa
        ((178, 52, 42, 255), (242, 198, 54, 255)),  # Foxy + estrella dorada
    ]
    for (x0, y0, x1, y1), (c1, c2) in zip(papers, colors):
        d.rectangle([x0, y0, x1, y1], fill=(235, 230, 214, 255))
        d.rectangle([x0, y0, x1, y1], outline=(170, 162, 146, 255))
        # Cinta adhesiva arriba
        d.rectangle([(x0 + x1) // 2 - 3, y0 - 1, (x0 + x1) // 2 + 3, y0 + 2], fill=(210, 204, 172, 220))
        # Garabato infantil del animatrónico + niño
        cx = (x0 + x1) // 2
        cy = (y0 + y1) // 2
        d.rectangle([cx - 5, cy - 4, cx + 2, cy + 4], fill=c1)
        d.rectangle([cx - 4, cy - 8, cx + 1, cy - 4], fill=c1)
        d.point((cx - 3, cy - 6), fill=(20, 20, 20, 255))
        d.point((cx - 1, cy - 6), fill=(20, 20, 20, 255))
        # Niño / globo al lado
        d.ellipse([cx + 4, cy - 7, cx + 9, cy - 2], fill=c2)
        d.line([(cx + 6, cy - 2), (cx + 6, cy + 7)], fill=(40, 40, 40, 255))
        # Suelo verde crayon
        d.line([(x0 + 2, y1 - 3), (x1 - 2, y1 - 3)], fill=(72, 155, 68, 255))
    add_noise(img, 5, seed=102)
    img.save(os.path.join(TEX, "blocks", "dibujos_ninos.png"))


# 4. PÓSTER DE REGLAS DE SEGURIDAD (64x64)
def build_rules_poster():
    img = Image.new("RGBA", (64, 64), (228, 222, 206, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 63, 63], fill=(224, 218, 200, 255))
    d.rectangle([2, 2, 61, 61], outline=(40, 36, 32, 255), width=2)
    d.rectangle([4, 4, 59, 14], fill=(165, 32, 36, 255))
    try:
        f = ImageFont.truetype(FONT_PATH, 7)
        d.text((10, 6), "RULES", font=f, fill=(255, 236, 130, 255))
    except Exception:
        pass
    # Líneas simulando las 6 reglas icónicas de FNAF 1
    for i, y in enumerate(range(19, 57, 6)):
        d.rectangle([7, y, 9, y + 2], fill=(165, 32, 36, 255))
        w = 46 if i % 2 == 0 else 38
        d.rectangle([12, y, 12 + w, y + 2], fill=(42, 40, 38, 255))
    add_noise(img, 5, seed=103)
    img.save(os.path.join(TEX, "blocks", "poster_reglas.png"))


# 5. BANDERINES DE FIESTA COLGANTES (32x16 transparente) + ESTRELLA DORADA COLGANTE (16x16 transparente)
def build_party_decor():
    ban = Image.new("RGBA", (32, 16), (0, 0, 0, 0))
    db = ImageDraw.Draw(ban)
    # Cuerda oscura arriba
    db.line([(0, 1), (31, 1)], fill=(45, 45, 50, 255))
    db.line([(0, 2), (31, 2)], fill=(70, 70, 78, 255))
    tri_cols = [
        (220, 42, 46, 255),   # rojo
        (242, 202, 44, 255),  # amarillo
        (56, 152, 235, 255),  # azul
        (64, 198, 86, 255),   # verde
    ]
    for i, col in enumerate(tri_cols):
        x0 = i * 8
        for row in range(10):
            inset = row // 2
            if x0 + inset <= x0 + 7 - inset:
                db.line([(x0 + inset, 3 + row), (x0 + 7 - inset, 3 + row)], fill=col)
    ban.save(os.path.join(TEX, "blocks", "banderines.png"))

    # Estrella colgante dorada (16x16)
    st = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ds = ImageDraw.Draw(st)
    # Hilo arriba
    ds.line([(7, 0), (7, 4)], fill=(180, 180, 190, 255))
    ds.line([(8, 0), (8, 4)], fill=(180, 180, 190, 255))
    # Estrella 5 puntas pixel art
    star_pts = [
        (7, 4, 8, 4), (7, 5, 8, 5), (6, 6, 9, 6),
        (2, 7, 13, 7), (3, 8, 12, 8), (4, 9, 11, 9),
        (5, 10, 10, 10), (4, 11, 11, 11),
        (3, 12, 6, 12), (9, 12, 12, 12),
        (2, 13, 5, 13), (10, 13, 13, 13),
    ]
    for x0, y0, x1, y1 in star_pts:
        ds.line([(x0, y0), (x1, y1)], fill=(246, 206, 48, 255))
    ds.rectangle([6, 7, 9, 9], fill=(255, 240, 145, 255))
    st.save(os.path.join(TEX, "blocks", "estrella_techo.png"))


# 6. PILA DE MONITORES CRT (64x64)
def build_crt_stack():
    img = Image.new("RGBA", (64, 64), (48, 52, 58, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 63, 63], fill=(52, 56, 62, 255))
    # Dos pantallas CRT con estática y tono distinto (una gris estática, otra azulada)
    rng = random.Random(108)
    for ox, oy, tint in [(2, 2, (40, 48, 54)), (2, 34, (36, 56, 48))]:
        d.rectangle([ox, oy, ox + 28, oy + 26], fill=(24, 26, 30, 255))
        for y in range(oy + 2, oy + 23):
            scan = -10 if y % 2 == 0 else 10
            for x in range(ox + 2, ox + 26):
                n = rng.randint(-18, 18)
                d.point((x, y), fill=(clamp(tint[0] + scan + n), clamp(tint[1] + scan + n), clamp(tint[2] + scan + n), 255))
        d.rectangle([ox + 22, oy + 24, ox + 25, oy + 25], fill=(230, 48, 48, 255))
    # Ventilación atrás (x=32..63)
    for y in range(4, 60, 4):
        d.line([(36, y), (59, y)], fill=(30, 32, 36, 255))
    add_noise(img, 4, seed=109)
    img.save(os.path.join(TEX, "blocks", "pila_monitores.png"))


if __name__ == "__main__":
    ensure_dirs()
    build_separate_buttons()
    build_pirate_sign()
    build_kids_drawings()
    build_rules_poster()
    build_party_decor()
    build_crt_stack()
    print("OK: Texturas v2 detalladas de FNAF 1 generadas.")
