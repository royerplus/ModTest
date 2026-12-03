"""
Módulo de Arte Pixel-Art Detallado y Props Icónicos 1980s para el Exterior de Freddy Fazbear's Pizza (v5).

Añade:
  • Fuente bitmap pixel-art nítida (0 antialiasing borroso) + utilidades de sombreado pixel-art
  • `fnaf1:columna_portico`  — Columnas retro con mosaico ajedrezado y cromo para el pórtico cubierto
  • `fnaf1:portico_techo`    — Marquesina/pórtico proyectado con franja neón 1980s y plafón cálido
  • `fnaf1:neon_franja`      — Tubos de neón tricolor 1980s (cian/rojo/oro) + variante parpadeante (flipbook)
  • `fnaf1:letrero_ala_neon` — Letreros luminosos pixel-art de neón para las alas ("ARCADE" y "PARTIES")
  • `fnaf1:mural_fazbear`    — Cinta pixel-art "WHERE FANTASY AND FUN COME TO LIFE!"
  • `fnaf1:enredadera_ext`   — Enredaderas e hiedra pixel-art trepando ladrillos y esquinas
  • `fnaf1:cerca_malla`      — Cerca metálica de malla ciclónica con alambre superior y letrero "FAZBEAR ENT."
  • `fnaf1:telefono_publico` — Teléfono público callejero clásico de 1987 con capucha iluminada "PHONE"
  • `fnaf1:auto_retro`       — Autos sedán ochenteros 3D en pixel-art (azul del guardia + morado easter egg FNAF!)
"""

import math
import numpy as np
from PIL import Image, ImageDraw

from fnaf1_v9_modelos import (
    Atlas, C, todas, caras, hueso, geometria, bloque, mat,
    l_acero, l_plastico, l_cromo,
)
import fnaf1_v9_tex as T

# ─────────────────────────────────────────────────────────────────────────────
# Fuente Bitmap Pixel-Art 5x7 nítida (sin suavizado borroso)
# ─────────────────────────────────────────────────────────────────────────────

FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "'": ["00100", "00100", "00000", "00000", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "·": ["00000", "00000", "00100", "01110", "00100", "00000", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "$": ["00100", "01111", "10100", "01110", "00101", "11110", "00100"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def px_text_w(txt, scale=1, gap=1):
    if not txt:
        return 0
    return len(txt) * (5 * scale + gap * scale) - gap * scale


def px_text(im, txt, x, y, col, scale=1, gap=1, shadow=None, glow=None, bold=False):
    """Dibuja texto pixel-art ultra nítido sobre PIL.Image RGBA (bold=True engrosa trazos 1px para lectura de lejos)."""
    dr = ImageDraw.Draw(im)
    txt = txt.upper()

    def _draw_pass(ox, oy, c):
        cx = int(x) + ox
        extra = 1 if bold else 0
        for ch in txt:
            g = FONT_5X7.get(ch, FONT_5X7[" "])
            for r, row in enumerate(g):
                for cc, bit in enumerate(row):
                    if bit == "1":
                        rx = cx + cc * scale
                        ry = int(y) + oy + r * scale
                        dr.rectangle([rx, ry, rx + scale - 1 + extra, ry + scale - 1], fill=c)
            cx += (5 + gap) * scale + extra

    if glow is not None:
        for ox, oy in ((-scale, 0), (scale, 0), (0, -scale), (0, scale)):
            _draw_pass(ox, oy, glow)
    if shadow is not None:
        _draw_pass(scale, scale, shadow)
    _draw_pass(0, 0, col)


def px_text_center(im, txt, y, col, scale=1, gap=1, shadow=None, glow=None, x0=0, x1=None, bold=False):
    if x1 is None:
        x1 = im.width
    extra = len(txt) if bold else 0
    w = px_text_w(txt, scale, gap) + extra
    px_text(im, txt, x0 + (x1 - x0 - w) // 2, y, col, scale=scale, gap=gap, shadow=shadow, glow=glow, bold=bold)


def _pared(o, s):
    return {"origin": [round(v, 3) for v in o], "size": [round(v, 3) for v in s]}


# ─────────────────────────────────────────────────────────────────────────────
# 1. PÓRTICO CUBIERTO DE ENTRADA (Columnas retro con mosaico + techo con neón)
# ─────────────────────────────────────────────────────────────────────────────

def portico_entrada(R, sonidos, reg_nombre):
    # A) Columna del pórtico: base piedra oscura, fuste ladrillo + banda ajedrezada Fazbear + anillos cromo
    A = Atlas(64, 64)
    # Ladrillo pixel-art nítido
    lad = Image.new("RGBA", (32, 32), (62, 54, 50, 255))
    dr = ImageDraw.Draw(lad)
    pal = [(134, 54, 42), (120, 46, 36), (146, 62, 46), (108, 42, 34)]
    rng = np.random.default_rng(9100)
    for row in range(8):
        y0 = row * 4
        off = 0 if row % 2 == 0 else 4
        for bx in range(-off, 32, 8):
            x0, x1 = max(0, bx), min(31, bx + 6)
            if x1 < x0:
                continue
            c = pal[int(rng.integers(0, len(pal)))]
            dr.rectangle([x0, y0, x1, y0 + 2], fill=c + (255,))
            dr.line([(x0, y0), (x1, y0)], fill=(min(255, c[0] + 22), min(255, c[1] + 16), min(255, c[2] + 12), 255))
            dr.line([(x0, y0 + 2), (x1, y0 + 2)], fill=(max(0, c[0] - 24), max(0, c[1] - 18), max(0, c[2] - 14), 255))
    A.reg("lad", 0, 0, 32, 32, T.Lienzo.desde_imagen(lad) if hasattr(T.Lienzo, "desde_imagen") else None)

    # Usamos PIL directo en un atlas 64x64 para pixel-art 100% nítido sin reconversiones!
    im = Image.new("RGBA", (64, 64), (42, 44, 50, 255))
    im.paste(lad, (0, 0))
    dr = ImageDraw.Draw(im)
    # Banda ajedrezada Fazbear roja/blanca-negra (32..64, 0..32)
    dr.rectangle([32, 0, 63, 31], fill=(154, 28, 30, 255))
    dr.rectangle([32, 0, 63, 3], fill=(246, 202, 64, 255))
    dr.rectangle([32, 28, 63, 31], fill=(246, 202, 64, 255))
    for r in range(4):
        for c in range(8):
            col = (242, 236, 220, 255) if (r + c) % 2 == 0 else (20, 20, 24, 255)
            dr.rectangle([32 + c * 4, 6 + r * 5, 32 + c * 4 + 3, 6 + r * 5 + 4], fill=col)
    # Piedra oscura biselada (0..32, 32..64)
    dr.rectangle([0, 32, 31, 63], fill=(42, 44, 50, 255))
    dr.rectangle([0, 32, 31, 35], fill=(86, 90, 98, 255))
    dr.rectangle([0, 36, 31, 37], fill=(24, 26, 30, 255))
    dr.rectangle([0, 61, 31, 63], fill=(24, 26, 30, 255))
    # Cromo / acero cepillado (32..64, 32..64)
    dr.rectangle([32, 32, 63, 63], fill=(152, 160, 172, 255))
    for x in range(32, 64, 4):
        dr.line([(x, 32), (x, 63)], fill=(198, 206, 218, 255) if (x % 8 == 0) else (102, 108, 118, 255))
    cl_col = R.tex("columna_portico", im)
    uv_lad, uv_chk, uv_pie, uv_cro = (0, 0, 32, 32), (32, 0, 32, 32), (0, 32, 32, 32), (32, 32, 32, 32)

    # pieza=0 (base y=1): pedestal de piedra + arranque de ladrillo
    c0 = [
        C([-5.2, 0.0, -5.2], [10.4, 9.0, 10.4], todas(uv_pie)),
        C([-5.6, 8.6, -5.6], [11.2, 1.6, 11.2], todas(uv_cro)),
        C([-4.2, 10.2, -4.2], [8.4, 5.8, 8.4], todas(uv_lad)),
    ]
    # pieza=1 (fuste medio y=2): ladrillo con anillo ajedrezado Fazbear brillante!
    c1 = [
        C([-4.2, 0.0, -4.2], [8.4, 16.0, 8.4], todas(uv_lad)),
        C([-4.6, 4.5, -4.6], [9.2, 7.0, 9.2], todas(uv_chk)),
        C([-4.8, 3.8, -4.8], [9.6, 0.8, 9.6], todas(uv_cro)),
        C([-4.8, 11.4, -4.8], [9.6, 0.8, 9.6], todas(uv_cro)),
    ]
    # pieza=2 (capitel y=3): ladrillo + moldura escalonada bajo el pórtico
    c2 = [
        C([-4.2, 0.0, -4.2], [8.4, 11.5, 8.4], todas(uv_lad)),
        C([-5.2, 11.5, -5.2], [10.4, 2.0, 10.4], todas(uv_cro)),
        C([-5.8, 13.5, -5.8], [11.6, 2.5, 11.6], todas(uv_pie)),
    ]
    for i, cb in enumerate((c0, c1, c2)):
        R.geo(f"fnaf1_col_portico_{i}", geometria(f"geometry.fnaf1_col_portico_{i}", 64, 64, [hueso("c", cb)]))
    perms = [{"condition": f"q.block_state('fnaf1:pieza') == {i}",
              "components": {"minecraft:geometry": f"geometry.fnaf1_col_portico_{i}"}} for i in range(3)]
    R.bloque("columna_portico", bloque(
        "fnaf1:columna_portico", "Columna de Portico Fazbear", "geometry.fnaf1_col_portico_0",
        {"*": mat(cl_col)}, coll={"origin": [-5.2, 0, -5.2], "size": [10.4, 16, 10.4]},
        sel={"origin": [-5.5, 0, -5.5], "size": [11, 16, 11]}, rotar=False,
        estados={"fnaf1:pieza": [0, 1, 2]}, perms=perms, categoria="construction", seg=1.2))
    sonidos["fnaf1:columna_portico"] = "stone"
    reg_nombre("fnaf1:columna_portico", "Fazbear Portico Column", "Columna de Portico Fazbear")

    # B) Marquesina / techo del pórtico cubierto (X=59, Y=4, Z=20..23):
    # fascia ajedrezada + doble tubo neón cian/rojo/dorado + plafón iluminado cálido por debajo!
    im_p = Image.new("RGBA", (64, 64), (26, 20, 32, 255))
    dr = ImageDraw.Draw(im_p)
    # 0..32 x 0..32: frente fascia del pórtico (franja roja + ajedrezado + ribete metálico)
    dr.rectangle([0, 0, 31, 31], fill=(32, 24, 38, 255))
    dr.rectangle([0, 0, 31, 5], fill=(168, 28, 30, 255))
    dr.rectangle([0, 6, 31, 7], fill=(248, 204, 64, 255))
    for r in range(2):
        for c in range(8):
            col = (242, 236, 220, 255) if (r + c) % 2 == 0 else (18, 18, 22, 255)
            dr.rectangle([c * 4, 8 + r * 4, c * 4 + 3, 11 + r * 4], fill=col)
    dr.rectangle([0, 16, 31, 17], fill=(248, 204, 64, 255))
    dr.rectangle([0, 18, 31, 27], fill=(28, 22, 36, 255))
    dr.rectangle([0, 28, 31, 31], fill=(54, 58, 66, 255))
    # 32..64 x 0..32: cubierta acanalada roja retro (techo del pórtico!)
    for x in range(32, 64, 4):
        dr.rectangle([x, 0, x + 2, 31], fill=(154, 34, 32, 255))
        dr.rectangle([x + 3, 0, x + 3, 31], fill=(96, 18, 18, 255))
    # 0..32 x 32..64: plafón inferior oscuro con cuadrícula acústica
    dr.rectangle([0, 32, 31, 63], fill=(46, 44, 52, 255))
    for k in range(0, 32, 8):
        dr.line([(k, 32), (k, 63)], fill=(30, 28, 34, 255))
        dr.line([(0, 32 + k), (31, 32 + k)], fill=(30, 28, 34, 255))
    cl_por = R.tex("portico_techo", im_p)
    cl_nc = R.tex("portico_neon_cian", Image.new("RGBA", (8, 8), (68, 238, 255, 255)))
    cl_nr = R.tex("portico_neon_rojo", Image.new("RGBA", (8, 8), (255, 62, 58, 255)))
    cl_pl = R.tex("portico_plafon_luz", Image.new("RGBA", (8, 8), (255, 238, 186, 255)))

    uv_fr, uv_ro, uv_pl = (0, 0, 32, 32), (32, 0, 32, 32), (0, 32, 32, 32)
    cub_por = [
        # cuerpo de la marquesina del pórtico
        C([-8.0, 0.0, -8.0], [16.0, 12.0, 16.0],
          caras(n=uv_fr, s=uv_fr, e=uv_fr, w=uv_fr, u=uv_ro, d=uv_pl)),
        # borde metálico sobresaliente + techo ligeramente inclinado
        C([-8.0, 12.0, -8.2], [16.0, 3.0, 16.4], todas(uv_ro)),
        # tubos de neón 1980s brillantes en el borde frontal (-Z) y costados!
        C([-8.0, 3.2, -8.6], [16.0, 1.0, 0.7], todas([[0, 0, 8, 8], "nc"])),
        C([-8.0, 1.4, -8.6], [16.0, 1.0, 0.7], todas([[0, 0, 8, 8], "nr"])),
        # lámpara cálida empotrada en el plafón inferior
        C([-4.0, -0.3, -4.0], [8.0, 0.5, 8.0], caras(d=[[0, 0, 8, 8], "luz"])),
    ]
    # var=1: remate lateral izquierdo/derecho con neón doblando por los costados (este/oeste)
    cub_end = cub_por + [
        C([-8.6, 3.2, -8.6], [0.7, 1.0, 16.8], todas([[0, 0, 8, 8], "nc"])),
        C([-8.6, 1.4, -8.6], [0.7, 1.0, 16.8], todas([[0, 0, 8, 8], "nr"])),
        C([7.9, 3.2, -8.6], [0.7, 1.0, 16.8], todas([[0, 0, 8, 8], "nc"])),
        C([7.9, 1.4, -8.6], [0.7, 1.0, 16.8], todas([[0, 0, 8, 8], "nr"])),
    ]
    R.geo("fnaf1_portico_0", geometria("geometry.fnaf1_portico_0", 64, 64, [hueso("p", cub_por)]))
    R.geo("fnaf1_portico_1", geometria("geometry.fnaf1_portico_1", 64, 64, [hueso("p", cub_end)]))
    mats_p = {
        "*": mat(cl_por),
        "nc": mat(cl_nc, fd=False, ao=False),
        "nr": mat(cl_nr, fd=False, ao=False),
        "luz": mat(cl_pl, fd=False, ao=False),
    }
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:geometry": f"geometry.fnaf1_portico_{v}"}} for v in (0, 1)]
    R.bloque("portico_techo", bloque(
        "fnaf1:portico_techo", "Marquesina de Portico con Neon", "geometry.fnaf1_portico_0", mats_p,
        coll=True, luz=13, estados={"fnaf1:var": [0, 1]}, perms=perms, categoria="construction", seg=1.0))
    sonidos["fnaf1:portico_techo"] = "metal"
    reg_nombre("fnaf1:portico_techo", "Neon Portico Canopy", "Marquesina de Portico con Neon")


# ─────────────────────────────────────────────────────────────────────────────
# 2. FRANJA CONTINUA DE NEÓN TRICOLOR 1980s (con variante parpadeante FNAF!)
# ─────────────────────────────────────────────────────────────────────────────

def franja_neon_exterior(R, sonidos, reg_nombre):
    # Flipbook de 8 cuadros para neón con parpadeo sutil (1 fallo eléctrico breve cada ciclo!)
    def _tira(rgb_on, rgb_dim, parpadea=False):
        if not parpadea:
            return Image.new("RGBA", (16, 16), rgb_on + (255,))
        tira = Image.new("RGBA", (16, 16 * 8), (0, 0, 0, 255))
        patron = [1, 1, 1, 1, 0, 1, 0, 1]
        for i, on in enumerate(patron):
            fr = Image.new("RGBA", (16, 16), (rgb_on if on else rgb_dim) + (255,))
            tira.paste(fr, (0, i * 16))
        return tira

    cl_sop = R.tex("neon_soporte", Image.new("RGBA", (8, 8), (34, 36, 42, 255)))
    cl_c_on = R.tex("neon_tubo_cian", _tira((72, 240, 255), (26, 74, 86), False))
    cl_r_on = R.tex("neon_tubo_rojo", _tira((255, 62, 68), (82, 22, 26), False))
    cl_o_on = R.tex("neon_tubo_oro", _tira((255, 212, 68), (94, 72, 24), False))
    cl_c_fl = R.tex("neon_tubo_cian_fl", _tira((72, 240, 255), (26, 68, 78), True),
                    flip={"ticks_per_frame": 5, "blend_frames": False})
    cl_r_fl = R.tex("neon_tubo_rojo_fl", _tira((255, 62, 68), (74, 18, 22), True),
                    flip={"ticks_per_frame": 4, "blend_frames": False})

    # 3 tubos horizontales finos sobre soportes pegados al muro (+Z = pared, -Z = afuera)
    cub = [
        # clips traseros
        C([-5.5, 2.0, 6.9], [1.2, 10.0, 1.1], todas([[0, 0, 8, 8], "sop"])),
        C([4.3, 2.0, 6.9], [1.2, 10.0, 1.1], todas([[0, 0, 8, 8], "sop"])),
        # tubo superior ROJO neón
        C([-8.0, 10.2, 6.2], [16.0, 1.4, 1.0], todas([[0, 0, 16, 16], "rojo"])),
        # tubo central DORADO neón
        C([-8.0, 6.4, 6.2], [16.0, 1.4, 1.0], todas([[0, 0, 16, 16], "oro"])),
        # tubo inferior CIAN neón
        C([-8.0, 2.6, 6.2], [16.0, 1.4, 1.0], todas([[0, 0, 16, 16], "cian"])),
    ]
    R.geo("fnaf1_neon_franja", geometria("geometry.fnaf1_neon_franja", 16, 16, [hueso("n", cub)]))
    m_steady = {
        "*": mat(cl_sop), "sop": mat(cl_sop),
        "rojo": mat(cl_r_on, fd=False, ao=False),
        "oro": mat(cl_o_on, fd=False, ao=False),
        "cian": mat(cl_c_on, fd=False, ao=False),
    }
    m_flicker = {
        "*": mat(cl_sop), "sop": mat(cl_sop),
        "rojo": mat(cl_r_fl, fd=False, ao=False),
        "oro": mat(cl_o_on, fd=False, ao=False),
        "cian": mat(cl_c_fl, fd=False, ao=False),
    }
    perms = [
        {"condition": "q.block_state('fnaf1:var') == 0",
         "components": {"minecraft:material_instances": m_steady}},
        {"condition": "q.block_state('fnaf1:var') == 1",
         "components": {"minecraft:material_instances": m_flicker}},
    ]
    R.bloque("neon_franja", bloque(
        "fnaf1:neon_franja", "Franja Neon Tricolor 1980s", "geometry.fnaf1_neon_franja", m_steady,
        coll=False, sel=_pared([-8, 2, 6], [16, 10, 2]), luz=11,
        estados={"fnaf1:var": [0, 1]}, perms=perms, categoria="construction", seg=0.4))
    sonidos["fnaf1:neon_franja"] = "glass"
    reg_nombre("fnaf1:neon_franja", "1980s Tri-Color Neon Trim", "Franja Neon Tricolor 1980s")


# ─────────────────────────────────────────────────────────────────────────────
# 3. LETREROS NEÓN PIXEL-ART DE ALAS ("ARCADE" / "PARTIES") + MURAL ESLOGAN
# ─────────────────────────────────────────────────────────────────────────────

def letreros_ala_y_mural(R, sonidos, reg_nombre):
    cl_met = R.tex("ala_neon_met", Image.new("RGBA", (8, 8), (30, 32, 38, 255)))
    # Dos banners pixel-art 4x1 bloques (256x64 cada uno): tipo=0 "ARCADE", tipo=1 "PARTIES"
    specs = [
        ("ARCADE", (72, 248, 255, 255), (20, 128, 178, 255), (255, 72, 168, 255)),
        ("PARTIES", (255, 218, 72, 255), (188, 92, 24, 255), (82, 244, 134, 255)),
    ]
    cub = [
        C([-8.0, 2.0, 5.2], [16.0, 12.0, 2.8],
          caras(n=[[0, 0, 16, 16], "cara"], s=[[0, 0, 16, 16], "met"],
                e=[[0, 0, 16, 16], "met"], w=[[0, 0, 16, 16], "met"],
                u=[[0, 0, 16, 16], "met"], d=[[0, 0, 16, 16], "met"])),
    ]
    R.geo("fnaf1_letrero_ala", geometria("geometry.fnaf1_letrero_ala", 16, 16, [hueso("a", cub)]))
    perms = []
    cl_def = None
    for tipo, (word, col_c, col_g, col_b) in enumerate(specs):
        im = Image.new("RGBA", (256, 64), (16, 12, 24, 255))
        dr = ImageDraw.Draw(im)
        dr.rectangle([2, 2, 253, 61], outline=col_b, width=3)
        dr.rectangle([6, 6, 249, 57], outline=col_c, width=1)
        # estrellas pixel-art en los extremos
        for sx in (18, 237):
            dr.rectangle([sx - 3, 30, sx + 3, 33], fill=col_b)
            dr.rectangle([sx - 1, 26, sx + 1, 37], fill=col_b)
            dr.rectangle([sx - 1, 30, sx + 1, 33], fill=(255, 252, 236, 255))
        sc = 4 if len(word) <= 6 else 4
        px_text_center(im, word, 18, col_c, scale=sc, gap=1, shadow=(8, 6, 14, 255), glow=col_g)
        for col in range(4):
            tile = im.crop((col * 64, 0, (col + 1) * 64, 64))
            ct = R.tex(f"ala_neon_{tipo}_c{col}", tile)
            if tipo == 0 and col == 0:
                cl_def = ct
            perms.append({
                "condition": f"q.block_state('fnaf1:tipo') == {tipo} && q.block_state('fnaf1:col') == {col}",
                "components": {"minecraft:material_instances": {
                    "*": mat(cl_met), "met": mat(cl_met), "cara": mat(ct, fd=False, ao=False),
                }},
            })
    R.bloque("letrero_ala_neon", bloque(
        "fnaf1:letrero_ala_neon", "Letrero Neon Pixel-Art de Ala", "geometry.fnaf1_letrero_ala",
        {"*": mat(cl_met), "met": mat(cl_met), "cara": mat(cl_def, fd=False, ao=False)},
        coll=False, sel=_pared([-8, 2, 5], [16, 12, 3]), luz=12,
        estados={"fnaf1:tipo": [0, 1], "fnaf1:col": [0, 1, 2, 3]}, perms=perms, categoria="construction", seg=0.6))
    sonidos["fnaf1:letrero_ala_neon"] = "glass"
    reg_nombre("fnaf1:letrero_ala_neon", "Wing Pixel-Art Neon Sign", "Letrero Neon Pixel-Art de Ala")

    # Cinta mural eslogan "WHERE FANTASY & FUN COME TO LIFE!" (4 bloques de ancho x 1 alto, montada SOBRE el frente del pórtico!)
    mur = Image.new("RGBA", (256, 64), (24, 16, 30, 255))
    dr = ImageDraw.Draw(mur)
    dr.rectangle([0, 2, 255, 61], fill=(154, 26, 28, 255), outline=(250, 206, 66, 255), width=3)
    dr.rectangle([5, 7, 250, 56], fill=(26, 16, 36, 255))
    px_text_center(mur, "WHERE FANTASY & FUN", 12, (255, 226, 94, 255), scale=2, gap=1,
                   shadow=(12, 6, 16, 255), bold=True)
    px_text_center(mur, "COME TO LIFE!", 36, (252, 250, 240, 255), scale=2, gap=1,
                   shadow=(12, 6, 16, 255), bold=True)
    # Caja luminosa 3D sentada al ras sobre la marquesina del pórtico (X=59, Y=5 -> z = -8..-4.5, 100% visible!)
    c_mur = [C([-8.0, 0.0, -7.8], [16.0, 11.5, 3.6],
               caras(n=[[0, 0, 16, 16], "cara"], s=[[0, 0, 16, 16], "met"],
                     u=[[0, 0, 16, 16], "met"], d=[[0, 0, 16, 16], "met"],
                     e=[[0, 0, 16, 16], "met"], w=[[0, 0, 16, 16], "met"]))]
    R.geo("fnaf1_mural_fazbear", geometria("geometry.fnaf1_mural_fazbear", 16, 16, [hueso("m", c_mur)]))
    perms_m = []
    cl_m0 = None
    for col in range(4):
        ct = R.tex(f"mural_eslogan_c{col}", mur.crop((col * 64, 0, (col + 1) * 64, 64)))
        if col == 0:
            cl_m0 = ct
        perms_m.append({
            "condition": f"q.block_state('fnaf1:col') == {col}",
            "components": {"minecraft:material_instances": {
                "*": mat(cl_met), "met": mat(cl_met), "cara": mat(ct, fd=False, ao=False),
            }},
        })
    R.bloque("mural_fazbear", bloque(
        "fnaf1:mural_fazbear", "Placa Eslogan Fazbear", "geometry.fnaf1_mural_fazbear",
        {"*": mat(cl_met), "met": mat(cl_met), "cara": mat(cl_m0, fd=False, ao=False)},
        coll=False, sel=_pared([-8, 0, -8], [16, 12, 4]), luz=10,
        estados={"fnaf1:col": [0, 1, 2, 3]}, perms=perms_m, categoria="construction", seg=0.5))
    sonidos["fnaf1:mural_fazbear"] = "metal"
    reg_nombre("fnaf1:mural_fazbear", "Fazbear Slogan Plaque", "Placa Eslogan Fazbear")


# ─────────────────────────────────────────────────────────────────────────────
# 4. ENREDADERAS PIXEL-ART + CERCA DE MALLA CICLÓNICA + TELÉFONO PÚBLICO 1987
# ─────────────────────────────────────────────────────────────────────────────

def detalles_ambientales_pixelart(R, sonidos, reg_nombre):
    # A) Enredaderas / Hiedra pixel-art trepadora (3 variantes ultra-planas 0.5 px)
    def _enredadera(var):
        im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        rng = np.random.default_rng(9200 + var * 17)
        tallo = (38, 62, 30, 255)
        hojas = [(34, 78, 34, 255), (48, 102, 42, 255), (68, 128, 52, 255), (26, 56, 26, 255)]
        if var == 0:  # colgante superior desde cornisa
            for sx in (4, 11, 18, 25):
                largo = int(rng.integers(14, 30))
                x = sx
                for y in range(0, largo):
                    if y % 4 == 0:
                        x = int(np.clip(x + rng.integers(-1, 2), 1, 30))
                    dr.point((x, y), fill=tallo)
                    if y % 3 == 0:
                        c = hojas[int(rng.integers(0, len(hojas)))]
                        lx = x + (1 if (y // 3) % 2 == 0 else -3)
                        dr.rectangle([lx, y, lx + 2, y + 2], fill=c)
                        dr.point((lx, y), fill=(92, 152, 68, 255))
        elif var == 1:  # tallo vertical trepador de ladrillo
            for sx in (7, 16, 24):
                x = sx
                for y in range(32):
                    if y % 5 == 0:
                        x = int(np.clip(x + rng.integers(-1, 2), 2, 29))
                    dr.point((x, y), fill=tallo)
                    if y % 2 == 0 and rng.random() > 0.28:
                        c = hojas[int(rng.integers(0, len(hojas)))]
                        dx = int(rng.choice([-3, 1]))
                        dr.rectangle([x + dx, y, x + dx + 2, y + 2], fill=c)
                        dr.point((x + dx, y), fill=(88, 146, 66, 255))
        else:  # mata de maleza / raíz al pie del muro
            for sx in range(2, 30, 3):
                h = int(rng.integers(8, 20))
                for y in range(32 - h, 32):
                    c = hojas[int(rng.integers(0, len(hojas)))]
                    dr.rectangle([sx, y, sx + 2, y + 1], fill=c)
                dr.point((sx, 32 - h), fill=(104, 162, 74, 255))
        return im

    cl_enr = [R.tex(f"enredadera_ext_{v}", _enredadera(v)) for v in range(3)]
    c_enr = [C([-8.0, 0.0, 7.45], [16.0, 16.0, 0.45],
               caras(n=[[0, 0, 32, 32], "hoja"], s=[[0, 0, 32, 32], "hoja"]))]
    R.geo("fnaf1_enredadera_ext", geometria("geometry.fnaf1_enredadera_ext", 32, 32, [hueso("e", c_enr)]))
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {
                  "*": mat(cl_enr[v], "alpha_test"), "hoja": mat(cl_enr[v], "alpha_test"),
              }}} for v in range(3)]
    R.bloque("enredadera_ext", bloque(
        "fnaf1:enredadera_ext", "Enredadera Pixel-Art de Fachada", "geometry.fnaf1_enredadera_ext",
        {"*": mat(cl_enr[0], "alpha_test"), "hoja": mat(cl_enr[0], "alpha_test")},
        coll=False, sel=_pared([-8, 0, 7], [16, 16, 1]),
        estados={"fnaf1:var": [0, 1, 2]}, perms=perms, categoria="construction", seg=0.2))
    sonidos["fnaf1:enredadera_ext"] = "grass"
    reg_nombre("fnaf1:enredadera_ext", "Pixel-Art Creeping Ivy", "Enredadera Pixel-Art de Fachada")

    # B) Cerca de malla ciclónica galvanizada (var=0 tramo normal | var=1 esquina | var=2 con letrero FAZBEAR ENT.)
    malla = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    dr = ImageDraw.Draw(malla)
    for y in range(32):
        for x in range(32):
            if (x + y) % 6 == 0 or (x - y) % 6 == 0:
                col = (146, 152, 160, 255) if ((x + y) % 12 == 0) else (104, 110, 118, 255)
                dr.point((x, y), fill=col)
    cl_malla = R.tex("cerca_malla_red", malla)
    cl_tubo = R.tex("cerca_malla_tubo", l_acero(16, 16, 9220, (124, 130, 138)).imagen())
    # Letrero metálico amarillo pixel-art "FAZBEAR ENT. / PRIVATE"
    let = Image.new("RGBA", (64, 48), (236, 194, 44, 255))
    dl = ImageDraw.Draw(let)
    dl.rectangle([0, 0, 63, 47], outline=(28, 26, 26, 255), width=3)
    dl.rectangle([3, 3, 60, 16], fill=(176, 30, 28, 255))
    px_text_center(let, "NOTICE", 6, (255, 248, 230, 255), scale=1, gap=1)
    px_text_center(let, "FAZBEAR", 21, (26, 24, 26, 255), scale=1, gap=1)
    px_text_center(let, "PRIVATE", 33, (156, 24, 24, 255), scale=1, gap=1)
    cl_let = R.tex("cerca_letrero_fazbear", let)

    c_m0 = [
        C([-8.0, 0.0, -0.3], [16.0, 15.0, 0.6], caras(n=[[0, 0, 32, 32], "red"], s=[[0, 0, 32, 32], "red"])),
        C([-8.0, 14.8, -0.8], [16.0, 1.2, 1.6], todas([[0, 0, 16, 16], "tubo"])),  # riel superior
        C([-8.0, 0.0, -0.8], [1.4, 16.0, 1.6], todas([[0, 0, 16, 16], "tubo"])),   # poste izq
    ]
    c_m1 = c_m0 + [
        C([6.6, 0.0, -0.8], [1.4, 16.0, 1.6], todas([[0, 0, 16, 16], "tubo"])),    # poste der cierre
        C([-0.3, 0.0, 0.0], [0.6, 15.0, 8.0], caras(e=[[0, 0, 32, 32], "red"], w=[[0, 0, 32, 32], "red"])),
        C([-0.8, 14.8, 0.0], [1.6, 1.2, 8.0], todas([[0, 0, 16, 16], "tubo"])),
    ]
    c_m2 = c_m0 + [
        C([-5.5, 4.5, -0.9], [11.0, 8.2, 0.5], caras(n=[[0, 0, 64, 48], "let"], s=[[0, 0, 16, 16], "tubo"])),
    ]
    for i, cb in enumerate((c_m0, c_m1, c_m2)):
        R.geo(f"fnaf1_cerca_malla_{i}", geometria(f"geometry.fnaf1_cerca_malla_{i}", 32, 32, [hueso("c", cb)]))
    m_cerca = {"*": mat(cl_tubo), "tubo": mat(cl_tubo), "red": mat(cl_malla, "alpha_test"), "let": mat(cl_let)}
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:geometry": f"geometry.fnaf1_cerca_malla_{v}"}} for v in range(3)]
    R.bloque("cerca_malla", bloque(
        "fnaf1:cerca_malla", "Cerca Ciclonica Fazbear", "geometry.fnaf1_cerca_malla_0", m_cerca,
        coll={"origin": [-8, 0, -1.2], "size": [16, 16, 2.4]},
        sel={"origin": [-8, 0, -1.5], "size": [16, 16, 3]},
        estados={"fnaf1:var": [0, 1, 2]}, perms=perms, categoria="construction", seg=1.0))
    sonidos["fnaf1:cerca_malla"] = "metal"
    reg_nombre("fnaf1:cerca_malla", "Chain-Link Security Fence", "Cerca Ciclonica Fazbear")

    # C) Teléfono público callejero clásico 1987 (pedestal + capucha azul "PHONE" + teclado cromo + auricular)
    ph = Image.new("RGBA", (64, 64), (44, 48, 56, 255))
    dp = ImageDraw.Draw(ph)
    # 0..32 x 0..16: letrero superior azul iluminado "PHONE"
    dp.rectangle([0, 0, 31, 15], fill=(24, 92, 186, 255), outline=(228, 236, 246, 255), width=1)
    px_text_center(ph, "PHONE", 4, (248, 252, 255, 255), scale=1, gap=1, x0=0, x1=32)
    # 0..32 x 16..48: frente metálico del teléfono (ranura moneda + teclado 3x4 + devolución)
    dp.rectangle([0, 16, 31, 47], fill=(124, 130, 138, 255), outline=(42, 46, 52, 255), width=1)
    dp.rectangle([4, 19, 14, 24], fill=(28, 30, 34, 255))  # tarjeta instrucciones
    dp.rectangle([19, 19, 27, 23], fill=(54, 58, 66, 255))  # ranura monedas
    for r in range(4):
        for c in range(3):
            dp.rectangle([15 + c * 4, 26 + r * 3, 17 + c * 4, 27 + r * 3], fill=(216, 222, 228, 255))
    dp.rectangle([4, 27, 10, 40], fill=(24, 24, 28, 255))   # auricular colgado!
    dp.rectangle([16, 40, 26, 44], fill=(24, 26, 30, 255))  # caja devolución
    # 32..64 x 0..32: acero azulado exterior cabina
    dp.rectangle([32, 0, 63, 31], fill=(52, 74, 104, 255), outline=(30, 42, 62, 255), width=1)
    # 32..64 x 32..64: poste acero oscuro
    dp.rectangle([32, 32, 63, 63], fill=(48, 52, 58, 255))
    cl_ph = R.tex("telefono_publico", ph)
    uv_hdr, uv_tel, uv_cab, uv_pos = (0, 0, 32, 16), (0, 16, 32, 32), (32, 0, 32, 32), (32, 32, 32, 32)
    c_ph = [
        C([-1.8, 0.0, -1.8], [3.6, 12.0, 3.6], todas(uv_pos)),               # pedestal
        C([-4.2, 0.0, -4.2], [8.4, 1.4, 8.4], todas(uv_pos)),                # base
        C([-5.0, 12.0, -4.5], [10.0, 14.0, 9.0],
          caras(s=uv_cab, e=uv_cab, w=uv_cab, u=uv_cab, d=uv_cab)),          # carcasa abierta al frente
        C([-5.2, 22.8, -5.0], [10.4, 3.4, 9.6],
          caras(n=[uv_hdr, "hdr"], s=uv_cab, e=uv_cab, w=uv_cab, u=uv_cab, d=uv_cab)),  # visera "PHONE"
        C([-3.6, 13.0, -1.5], [7.2, 9.2, 4.5],
          caras(n=uv_tel, s=uv_pos, e=uv_pos, w=uv_pos, u=uv_pos, d=uv_pos)),  # aparato
    ]
    R.geo("fnaf1_telefono_publico", geometria("geometry.fnaf1_telefono_publico", 64, 64, [hueso("p", c_ph)]))
    R.bloque("telefono_publico", bloque(
        "fnaf1:telefono_publico", "Telefono Publico 1987", "geometry.fnaf1_telefono_publico",
        {"*": mat(cl_ph), "hdr": mat(cl_ph, fd=False, ao=False)},
        coll={"origin": [-5, 0, -4.5], "size": [10, 16, 9]},
        sel={"origin": [-5.2, 0, -5], "size": [10.4, 16, 10]}, luz=5, categoria="construction", seg=0.8))
    sonidos["fnaf1:telefono_publico"] = "metal"
    reg_nombre("fnaf1:telefono_publico", "1987 Street Payphone", "Telefono Publico 1987")


# ─────────────────────────────────────────────────────────────────────────────
# 5. AUTOS SEDÁN OCHENTEROS 3D EN PIXEL-ART (Azul del guardia + Morado Easter Egg!)
# ─────────────────────────────────────────────────────────────────────────────

def autos_retro_1980s(R, sonidos, reg_nombre):
    """
    Auto sedán cuadrado 1980s en pixel-art (2 bloques de ancho x 3 bloques de largo).
    pieza: 0=frente-izq, 1=frente-der, 2=cabina-izq, 3=cabina-der, 4=cajuela-izq, 5=cajuela-der.
    color: 0=Sedán azul pizarra desgastado (Guardia Nocturno), 1=Sedán morado clásico FNAF (Easter Egg!).
    """
    def _atlas_auto(base_rgb, plate_txt):
        im = Image.new("RGBA", (64, 64), (24, 24, 28, 255))
        dr = ImageDraw.Draw(im)
        r, g, b = base_rgb
        hi = (min(255, r + 32), min(255, g + 32), min(255, b + 36), 255)
        md = (r, g, b, 255)
        lo = (max(0, r - 32), max(0, g - 32), max(0, b - 28), 255)
        # 0..32 x 0..16: chapa pintura con moldura cromada lateral
        dr.rectangle([0, 0, 31, 15], fill=md)
        dr.rectangle([0, 0, 31, 2], fill=hi)
        dr.rectangle([0, 9, 31, 10], fill=(208, 214, 222, 255))  # moldura cromada lateral 80s
        dr.rectangle([0, 11, 31, 15], fill=lo)
        # 32..64 x 0..16: cristal lateral / parabrisas SIN borde vertical central (vidrio corrido 2 bloques!)
        dr.rectangle([32, 0, 63, 15], fill=(24, 34, 48, 255))
        dr.line([(32, 0), (63, 0)], fill=(12, 16, 22, 255), width=1)
        dr.line([(32, 15), (63, 15)], fill=(12, 16, 22, 255), width=1)
        dr.line([(38, 2), (46, 10)], fill=(86, 126, 156, 255), width=2)
        dr.line([(43, 2), (48, 7)], fill=(142, 184, 210, 255), width=1)
        # 0..32 x 48..64: cristal limpio sin destello repetido (para mitad derecha del parabrisas continuo!)
        dr.rectangle([0, 48, 31, 63], fill=(24, 34, 48, 255))
        dr.line([(0, 48), (31, 48)], fill=(12, 16, 22, 255), width=1)
        dr.line([(0, 63), (31, 63)], fill=(12, 16, 22, 255), width=1)
        # 0..16 x 16..32: llanta de goma + rin plateado ochentero
        dr.rectangle([0, 16, 15, 31], fill=(22, 22, 26, 255))
        dr.ellipse([1, 17, 14, 30], fill=(32, 34, 38, 255), outline=(16, 16, 18, 255))
        dr.ellipse([4, 20, 11, 27], fill=(168, 174, 182, 255), outline=(88, 92, 98, 255))
        dr.rectangle([7, 23, 8, 24], fill=(54, 58, 64, 255))
        # 16..32 x 16..32: parrilla delantera + faro rectangular 80s
        dr.rectangle([16, 16, 31, 31], fill=(32, 34, 38, 255))
        for y in range(18, 30, 3):
            dr.line([(16, y), (31, y)], fill=(124, 130, 138, 255))
        dr.rectangle([18, 19, 25, 26], fill=(238, 236, 214, 255), outline=(176, 180, 188, 255))
        dr.rectangle([26, 20, 30, 25], fill=(242, 164, 42, 255))  # direccional ámbar
        # 32..48 x 16..32: defensa cromada
        dr.rectangle([32, 16, 47, 31], fill=(176, 184, 194, 255))
        dr.rectangle([32, 16, 47, 20], fill=(228, 234, 242, 255))
        dr.rectangle([32, 26, 47, 31], fill=(96, 102, 112, 255))
        # 48..64 x 16..32: calavera trasera roja + placa pixel-art
        dr.rectangle([48, 16, 63, 31], fill=lo)
        dr.rectangle([49, 18, 62, 24], fill=(208, 30, 32, 255), outline=(92, 14, 16, 255))
        dr.rectangle([50, 19, 55, 22], fill=(255, 96, 78, 255))
        # 0..32 x 32..48: techo chapa liso SIN borde en la unión central!
        dr.rectangle([0, 32, 31, 47], fill=md)
        dr.line([(0, 32), (31, 32)], fill=hi, width=2)
        # 32..64 x 32..48: placa trasera
        dr.rectangle([32, 32, 63, 47], fill=(238, 234, 214, 255), outline=(42, 54, 96, 255), width=2)
        px_text_center(im, plate_txt, 36, (34, 46, 94, 255), scale=1, gap=1, x0=32, x1=64)
        return im

    cl_c0 = R.tex("auto_retro_azul", _atlas_auto((68, 94, 128), "87-NG"))
    cl_c1 = R.tex("auto_retro_morado", _atlas_auto((98, 44, 126), "FNAF"))
    uv_ch = (0, 0, 32, 16)
    uv_vi = (32, 0, 32, 16)
    uv_vi2 = (0, 48, 32, 16)
    uv_ll = (0, 16, 16, 16)
    uv_fa = (16, 16, 16, 16)
    uv_cr = (32, 16, 16, 16)
    uv_ca = (48, 16, 16, 16)
    uv_te = (0, 32, 32, 16)
    uv_pl = (32, 32, 32, 16)

    # Frente (-Z): cofre + defensa cromada + faros + llanta delantera (izq = lado -X, der = lado +X)
    def _frente(lado):
        x0 = -7.2 if lado < 0 else -8.0
        w = 15.2
        xl = -8.0 if lado < 0 else 5.2
        return [
            C([x0, 3.0, -7.2], [w, 8.6, 15.2], caras(n=uv_fa, s=uv_ch, e=uv_ch, w=uv_ch, u=uv_te, d=uv_cr)),
            C([x0, 2.2, -8.0], [w, 2.8, 1.4], todas(uv_cr)),
            C([xl, 0.0, -4.5], [2.8, 6.8, 7.2], todas(uv_ll)),
        ]

    # Cabina continua SIN costura vertical central en parabrisas ni techo!
    def _cabina(lado):
        x0 = -7.2 if lado < 0 else -8.0
        w = 15.2
        xm = -8.5 if lado < 0 else 6.8
        v_front = uv_vi if lado < 0 else uv_vi2
        v_back = uv_vi2 if lado < 0 else uv_vi
        return [
            C([x0, 3.0, -8.0], [w, 8.8, 16.0], todas(uv_ch)),
            C([x0 + (0.8 if lado < 0 else 0.0), 11.8, -6.5], [w - 0.8, 7.6, 13.5],
              caras(n=v_front, s=v_back, e=uv_vi, w=uv_vi,
                    u=uv_te, d=uv_ch)),
            C([xm, 11.5, -5.8], [1.7, 1.4, 2.0], todas(uv_cr)),
        ]

    # Cajuela (+Z): maletero + calaveras rojas + defensa trasera + llanta trasera + placa!
    def _cajuela(lado):
        x0 = -7.2 if lado < 0 else -8.0
        w = 15.2
        xl = -8.0 if lado < 0 else 5.2
        cubs = [
            C([x0, 3.0, -8.0], [w, 8.6, 15.2], caras(s=uv_ca, n=uv_ch, e=uv_ch, w=uv_ch, u=uv_te, d=uv_cr)),
            C([x0, 2.2, 6.6], [w, 2.8, 1.4], todas(uv_cr)),            # defensa trasera cromada
            C([xl, 0.0, -2.5], [2.8, 6.8, 7.2], todas(uv_ll)),         # llanta trasera
        ]
        if lado < 0:
            cubs.append(C([2.0, 5.2, 7.1], [5.8, 2.4, 0.4], caras(s=uv_pl)))  # placa pixel-art
        return cubs

    geos_a = [
        ("f0", _frente(-1)), ("f1", _frente(+1)),
        ("c0", _cabina(-1)), ("c1", _cabina(+1)),
        ("r0", _cajuela(-1)), ("r1", _cajuela(+1)),
    ]
    for i, (suf, cb) in enumerate(geos_a):
        R.geo(f"fnaf1_auto_{i}", geometria(f"geometry.fnaf1_auto_{i}", 64, 64, [hueso("a", cb)]))

    perms = []
    for col_i, cl_t in ((0, cl_c0), (1, cl_c1)):
        for p in range(6):
            perms.append({
                "condition": f"q.block_state('fnaf1:color') == {col_i} && q.block_state('fnaf1:pieza') == {p}",
                "components": {
                    "minecraft:geometry": f"geometry.fnaf1_auto_{p}",
                    "minecraft:material_instances": {"*": mat(cl_t)},
                },
            })
    R.bloque("auto_retro", bloque(
        "fnaf1:auto_retro", "Auto Sedan 1980s Pixel-Art", "geometry.fnaf1_auto_0",
        {"*": mat(cl_c0)}, coll=True,
        estados={"fnaf1:color": [0, 1], "fnaf1:pieza": [0, 1, 2, 3, 4, 5]},
        perms=perms, categoria="construction", seg=1.5))
    sonidos["fnaf1:auto_retro"] = "metal"
    reg_nombre("fnaf1:auto_retro", "1980s Retro Pixel-Art Sedan", "Auto Sedan 1980s Pixel-Art")


def construir_pixelart_extra(R, sonidos, reg_nombre):
    portico_entrada(R, sonidos, reg_nombre)
    franja_neon_exterior(R, sonidos, reg_nombre)
    letreros_ala_y_mural(R, sonidos, reg_nombre)
    detalles_ambientales_pixelart(R, sonidos, reg_nombre)
    autos_retro_1980s(R, sonidos, reg_nombre)
