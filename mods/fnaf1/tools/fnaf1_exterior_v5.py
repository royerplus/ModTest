"""
Generador v5 — REDISEÑO INTEGRAL DEL EXTERIOR DE FREDDY FAZBEAR'S PIZZA (mod-fnaf1)

Genera todos los bloques 3D, texturas HD, carteles luminosos con focos animados (flipbook),
ventanas comerciales con neón y volantes, toldo a rayas, mobiliario urbano, luminarias,
estacionamiento con asfalto y líneas finas, detalles de azotea/callejón, la PUERTA DOBLE
COMERCIAL ANIMADA (`fnaf1:puerta_entrada`) y sus sonidos .ogg auténticos (timbre de tienda +
cierre hidráulico).

Si existen las artes generadas por IA en `referencia/exterior_cartel_freddy_ai.png` y
`referencia/exterior_posters_ai.png`, las integra automáticamente con nitidez HD; en su
defecto usa un arte retro provisional limpio basado en `referencia/custom_night_portraits_ai.png`.

Uso:
    python tools/fnaf1_exterior_v5.py
"""

import json
import math
import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import fnaf1_v9_tex as T  # noqa: E402
import fnaf1_exterior_pixelart as PX  # noqa: E402
from fnaf1_v9_modelos import (  # noqa: E402
    Atlas, C, todas, caras, hueso, geometria, bloque, mat, Registro,
    l_acero, l_plastico, l_cromo,
)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
RP = os.path.join(MOD, "RP")
BP = os.path.join(MOD, "BP")
REF = os.path.join(BASE, "referencia")

SONIDOS = {}
NOMBRES_LANG = {}  # tile.fnaf1:xxx.name -> (en, es)


def _font(size, bold=True):
    cands = (
        [r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\consolab.ttf"]
        if bold
        else [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\consola.ttf"]
    )
    for p in cands:
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def _registrar_nombre(ident, en, es):
    NOMBRES_LANG[ident] = (en, es)


def _pared(o, s):
    return {"origin": [round(v, 3) for v in o], "size": [round(v, 3) for v in s]}


# ─────────────────────────────────────────────────────────────────────────────
# 1. SUPERFICIES EXTERIORES (ladrillo 1980s, zócalo, cornisa, franja, asfalto, acera)
# ─────────────────────────────────────────────────────────────────────────────

def _ladrillo_ext(seed, var=0):
    """Ladrillo comercial 1980s desgastado: tonos rojo-terracoa oscuros, mortero sucio y pátina."""
    t = T.Lienzo(32, 32, (88, 82, 76))  # mortero envejecido
    rng = np.random.default_rng(seed)
    paleta = [
        (126, 54, 44), (114, 48, 39), (138, 62, 48),
        (104, 44, 38), (120, 56, 46), (95, 42, 36),
    ]
    row_h = 4
    for r in range(8):
        y0 = r * row_h
        offset = 0 if (r % 2 == 0) else 4
        for bx in range(-offset, 32, 8):
            x0, x1 = max(0, bx), min(31, bx + 6)
            if x1 < x0:
                continue
            col = list(paleta[int(rng.integers(0, len(paleta)))])
            col = tuple(int(np.clip(c + rng.uniform(-7, 7), 20, 230)) for c in col)
            t.rect(x0, y0, x1, y0 + 2, col)
            # luz superior y sombra inferior sutil
            t.mult(1.07, x0, y0, x1, y0)
            t.mult(0.88, x0, y0 + 2, x1, y0 + 2)
    t.mult(0.90 + 0.16 * T.fbm(32, 32, seed + 10, base=2, octavas=3))
    t.ruido(2.2, seed + 11)
    if var == 1:  # escurrimiento de lluvia desde cornisa
        for k in range(3):
            x = int(rng.integers(3, 28))
            largo = int(rng.integers(12, 26))
            for y in range(largo):
                f = 0.28 * (1.0 - y / largo)
                t.mezclar(x - 1, y, x + 1, y, (34, 32, 30), f)
    elif var == 2:  # humedad / musgo sutil en zona baja
        t.manchas(seed + 12, 3, (56, 68, 44), 0.26, radio=(3, 6), zona=(2, 18, 30, 31))
    elif var == 3:  # ladrillos reparados y pequeñas grietas
        t.lineamul(6, 5, 11, 16, 0.55)
        t.lineamul(11, 16, 9, 25, 0.58)
        t.manchas(seed + 13, 2, (46, 40, 38), 0.22, radio=(2, 5))
    return t


def _zocalo_ext(seed, var=0):
    """Zócalo de piedra oscura moldeada con remate superior biselado."""
    t = T.Lienzo(32, 32, (46, 48, 54))
    t.mult(0.90 + 0.16 * T.fbm(32, 32, seed, base=2, octavas=3))
    t.ruido(2.0, seed + 1)
    # sillares grandes
    for y in (15, 31):
        t.rect(0, y, 31, y, (28, 30, 34))
    t.rect(15, 0, 15, 15, (28, 30, 34))
    t.rect(31, 16, 31, 31, (28, 30, 34))
    t.rect(0, 16, 0, 31, (64, 68, 74))
    if var == 1:  # moldura superior (agua-table) en y=1
        t.rect(0, 0, 31, 3, (96, 98, 102))
        t.rect(0, 0, 31, 0, (124, 126, 130))
        t.rect(0, 3, 31, 3, (58, 60, 66))
        t.rect(0, 4, 31, 5, (30, 32, 36))
    t.manchas(seed + 2, 2, (36, 42, 34), 0.18, radio=(3, 6), zona=(2, 22, 30, 31))
    return t


def _cornisa_ext(seed, var=0):
    """Cornisa y pretil comercial 1980s: concreto acanalado, remate metálico o franja Fazbear."""
    if var == 0:  # concreto arquitectónico prefabricado con paneles verticales
        t = T.Lienzo(32, 32, (148, 145, 138))
        t.mult(0.92 + 0.14 * T.fbm(32, 32, seed, base=2, octavas=3))
        t.ruido(1.8, seed + 1)
        for x in (0, 8, 16, 24):
            t.rect(x, 2, x, 29, (112, 110, 105))
            t.rect(x + 1, 2, x + 1, 29, (166, 164, 156))
        t.rect(0, 0, 31, 1, (172, 170, 162))
        t.rect(0, 30, 31, 31, (98, 96, 92))
        return t
    if var == 1:  # coronamiento de pretil con tapajuntas metálico oscuro arriba
        t = T.Lienzo(32, 32, (142, 139, 132))
        t.mult(0.92 + 0.14 * T.fbm(32, 32, seed + 5, base=2, octavas=3))
        t.ruido(1.6, seed + 6)
        t.rect(0, 0, 31, 6, (44, 46, 52))     # capuchón metálico carbón
        t.rect(0, 0, 31, 1, (72, 76, 84))     # bisel de luz
        t.rect(0, 6, 31, 7, (26, 28, 32))     # sombra proyectada
        t.rect(0, 8, 31, 10, (168, 164, 156))
        t.rect(0, 26, 31, 29, (132, 36, 34))  # filete rojo Fazbear sutil en cornisa
        t.rect(0, 26, 31, 26, (168, 54, 48))
        t.rect(0, 30, 31, 31, (82, 80, 76))
        return t
    # var == 2: franja exterior retro Fazbear (ladrillo + moldura roja/blanca-negra ajedrezada)
    t = _ladrillo_ext(seed + 9, var=0)
    t.rect(0, 4, 31, 6, (150, 32, 32))       # banda roja superior
    t.rect(0, 4, 31, 4, (182, 54, 48))
    for r in range(2):
        for c in range(8):
            col = (224, 218, 202) if ((r + c) % 2 == 0) else (24, 24, 28)
            t.rect(c * 4, 7 + r * 4, c * 4 + 3, 10 + r * 4, col)
    t.rect(0, 15, 31, 17, (140, 28, 28))     # banda roja inferior
    t.rect(0, 18, 31, 18, (46, 34, 30))      # sombra sobre el ladrillo
    t.mult(0.95 + 0.08 * T.fbm(32, 32, seed + 14, base=3))
    return t


def _asfalto_ext(seed, var=0):
    """Asfalto oscuro realista con textura granulada y líneas finas pintadas (adiós franjas de 1 bloque!)."""
    t = T.Lienzo(32, 32, (44, 46, 50))
    t.mult(0.88 + 0.22 * T.fbm(32, 32, seed, base=4, octavas=4))
    t.ruido(4.8, seed + 1)
    # grietas sutiles
    if var in (0, 4):
        t.lineamul(4, 9, 13, 14, 0.72)
        t.lineamul(13, 14, 19, 11, 0.75)
    if var == 1:    # línea fina blanca de cajón de estacionamiento (borde norte, horizontal en mapa)
        t.rect(0, 0, 31, 2, (214, 212, 200))
        t.ruido(5.0, seed + 2, 0, 0, 31, 2)
        t.mult(0.94, 0, 0, 31, 2)
    elif var == 2:  # línea amarilla de precaución junto al bordillo
        t.rect(0, 0, 2, 31, (218, 174, 42))
        t.ruido(4.5, seed + 3, 0, 0, 2, 31)
    elif var == 3:  # paso peatonal (cebra nítida de 3 barras limpias dentro del bloque)
        for x0 in (4, 14, 24):
            t.rect(x0, 2, x0 + 5, 29, (218, 216, 206))
            t.mult(0.90 + 0.14 * T.fbm(6, 28, seed + x0, base=2), x0, 2, x0 + 5, 29)
    elif var == 4:  # mancha sutil y natural de desgaste/aceite (sin patrón repetitivo)
        t.elipse(16, 16, 11.0, 8.5, (34, 36, 40), t=0.38)
        t.elipse(15, 16, 6.0, 4.5, (30, 31, 35), t=0.28)
    elif var == 5:  # cajón accesible azul + símbolo silla de ruedas estilizado
        t.rect(3, 3, 28, 28, (36, 98, 168))
        t.rect(5, 5, 26, 26, (44, 112, 188))
        w = (232, 236, 240)
        t.rect(14, 8, 16, 10, w)   # cabeza
        t.rect(14, 11, 16, 17, w)  # torso
        t.rect(14, 16, 20, 18, w)  # pierna
        t.rect(19, 18, 21, 23, w)
        t.elipse(14.5, 20.5, 4.5, 4.5, w)
        t.elipse(14.5, 20.5, 2.6, 2.6, (44, 112, 188))
    elif var == 6:  # grieta pixel-art con pastito/maleza brotando del asfalto viejo!
        for x, y in ((5, 14), (6, 15), (7, 15), (8, 16), (9, 17), (10, 17), (11, 18), (12, 18),
                     (13, 19), (14, 19), (15, 20), (16, 20), (17, 21), (18, 20), (19, 20), (20, 19), (21, 19)):
            t.pix(x, y, (18, 19, 22))
            t.pix(x, y + 1, (26, 28, 32))
        for gx, gy, gc in ((8, 14, (44, 92, 38)), (9, 13, (66, 122, 48)), (10, 15, (38, 78, 32)),
                           (14, 17, (48, 98, 40)), (15, 16, (72, 132, 54)), (16, 18, (40, 82, 34)),
                           (19, 18, (54, 108, 44)), (20, 17, (76, 138, 56))):
            t.rect(gx, gy, gx + 1, gy + 1, gc)
    return t


def _acera_ext(seed, var=0):
    """Banqueta de concreto cepillado con juntas de dilatación y bordillo."""
    t = T.Lienzo(32, 32, (166, 164, 156))
    t.mult(0.93 + 0.12 * T.fbm(32, 32, seed, base=2, octavas=3))
    t.ruido(2.4, seed + 1)
    # juntas de losa
    t.rect(0, 0, 31, 0, (124, 122, 116))
    t.rect(0, 0, 0, 31, (124, 122, 116))
    t.rect(1, 1, 31, 1, (182, 180, 172))
    if var == 1:  # desgaste/grieta
        t.lineamul(7, 4, 18, 15, 0.72)
        t.lineamul(18, 15, 26, 22, 0.75)
        t.manchas(seed + 4, 2, (118, 114, 100), 0.18, radio=(3, 5))
    elif var == 2:  # borde de banqueta con franja amarilla desgastada en el filo este (+X)
        t.rect(26, 0, 31, 31, (198, 160, 44))
        t.mult(0.90 + 0.16 * T.fbm(6, 32, seed + 7, base=2), 26, 0, 31, 31)
        t.rect(25, 0, 25, 31, (112, 110, 104))
    return t


def superficies_exterior(R):
    # Ladrillo exterior desgastado (4 variantes)
    cl_lad = [R.tex(f"ladrillo_ext_{v}", _ladrillo_ext(8100 + v, v).imagen()) for v in range(4)]
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(k)}}} for v, k in enumerate(cl_lad)]
    R.bloque("ladrillo_exterior", bloque(
        "fnaf1:ladrillo_exterior", "Ladrillo Exterior Fazbear", "minecraft:geometry.full_block",
        {"*": mat(cl_lad[0])}, coll=True, damp=15, rotar=False,
        estados={"fnaf1:var": [0, 1, 2, 3]}, perms=perms, categoria="construction", seg=1.8))
    SONIDOS["fnaf1:ladrillo_exterior"] = "stone"
    _registrar_nombre("fnaf1:ladrillo_exterior", "Fazbear Exterior Brick", "Ladrillo Exterior Fazbear")

    # Zócalo exterior oscuro (2 variantes)
    cl_zoc = [R.tex(f"zocalo_ext_{v}", _zocalo_ext(8120 + v, v).imagen()) for v in range(2)]
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(k)}}} for v, k in enumerate(cl_zoc)]
    R.bloque("zocalo_exterior", bloque(
        "fnaf1:zocalo_exterior", "Zocalo Exterior de Piedra", "minecraft:geometry.full_block",
        {"*": mat(cl_zoc[0])}, coll=True, damp=15, rotar=False,
        estados={"fnaf1:var": [0, 1]}, perms=perms, categoria="construction", seg=1.8))
    SONIDOS["fnaf1:zocalo_exterior"] = "stone"
    _registrar_nombre("fnaf1:zocalo_exterior", "Exterior Stone Plinth", "Zocalo Exterior de Piedra")

    # Cornisa / pretil / franja Fazbear exterior (3 variantes)
    cl_cor = [R.tex(f"cornisa_ext_{v}", _cornisa_ext(8140 + v, v).imagen()) for v in range(3)]
    t_top_metal = R.tex("cornisa_ext_top", l_acero(16, 16, 8149, (52, 54, 60)).imagen())
    perms = []
    for v, k in enumerate(cl_cor):
        mi = {"*": mat(k), "up": mat(t_top_metal)} if v == 1 else {"*": mat(k)}
        perms.append({"condition": f"q.block_state('fnaf1:var') == {v}",
                      "components": {"minecraft:material_instances": mi}})
    R.bloque("cornisa_exterior", bloque(
        "fnaf1:cornisa_exterior", "Cornisa y Franja Exterior", "minecraft:geometry.full_block",
        {"*": mat(cl_cor[0])}, coll=True, damp=15, rotar=False,
        estados={"fnaf1:var": [0, 1, 2]}, perms=perms, categoria="construction", seg=1.8))
    SONIDOS["fnaf1:cornisa_exterior"] = "stone"
    _registrar_nombre("fnaf1:cornisa_exterior", "Exterior Parapet Cornice", "Cornisa y Franja Exterior")

    # Pilastra 3D de ladrillo/piedra (relieve vertical sobre las fachadas largas)
    A = Atlas(64, 64)
    A.reg("lad", 0, 0, 32, 32, _ladrillo_ext(8160, 0))
    A.reg("cap", 32, 0, 16, 16, _zocalo_ext(8161, 1))
    A.reg("piedra", 48, 0, 16, 16, _cornisa_ext(8162, 0))
    cl_pil = R.tex("pilastra_ladrillo", A.imagen())
    cub_mid = [
        C([-5.5, 0.0, 5.4], [11.0, 16.0, 2.6], todas(A["lad"])),
        C([-6.0, 0.0, 6.2], [12.0, 16.0, 1.8], todas(A["lad"])),
    ]
    cub_top = [
        C([-5.5, 0.0, 5.4], [11.0, 12.0, 2.6], todas(A["lad"])),
        C([-6.6, 12.0, 4.4], [13.2, 4.0, 3.6], todas(A["piedra"])),
    ]
    cub_base = [
        C([-6.6, 0.0, 4.4], [13.2, 16.0, 3.6], todas(A["cap"])),
    ]
    R.geo("fnaf1_pilastra_mid", geometria("geometry.fnaf1_pilastra_mid", 64, 64, [hueso("p", cub_mid)]))
    R.geo("fnaf1_pilastra_top", geometria("geometry.fnaf1_pilastra_top", 64, 64, [hueso("p", cub_top)]))
    R.geo("fnaf1_pilastra_base", geometria("geometry.fnaf1_pilastra_base", 64, 64, [hueso("p", cub_base)]))
    geos_p = {0: "geometry.fnaf1_pilastra_mid", 1: "geometry.fnaf1_pilastra_top", 2: "geometry.fnaf1_pilastra_base"}
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:geometry": g}} for v, g in geos_p.items()]
    R.bloque("pilastra_ladrillo", bloque(
        "fnaf1:pilastra_ladrillo", "Pilastra de Ladrillo 3D", geos_p[0], {"*": mat(cl_pil)},
        coll=False, sel=_pared([-6.6, 0, 4.4], [13.2, 16, 3.6]),
        estados={"fnaf1:var": [0, 1, 2]}, perms=perms, categoria="construction", seg=1.2))
    SONIDOS["fnaf1:pilastra_ladrillo"] = "stone"
    _registrar_nombre("fnaf1:pilastra_ladrillo", "3D Brick Pilaster", "Pilastra de Ladrillo 3D")

    # Asfalto exterior (7 variantes con líneas finas y grieta con maleza pixel-art)
    cl_asf = [R.tex(f"asfalto_ext_{v}", _asfalto_ext(8180 + v, v).imagen()) for v in range(7)]
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(k)}}} for v, k in enumerate(cl_asf)]
    R.bloque("asfalto_ext", bloque(
        "fnaf1:asfalto_ext", "Asfalto de Estacionamiento", "minecraft:geometry.full_block",
        {"*": mat(cl_asf[0])}, coll=True, damp=15, rotar=False,
        estados={"fnaf1:var": list(range(7))}, perms=perms, categoria="construction", seg=1.5))
    SONIDOS["fnaf1:asfalto_ext"] = "stone"
    _registrar_nombre("fnaf1:asfalto_ext", "Parking Lot Asphalt", "Asfalto de Estacionamiento")

    # Acera / banqueta exterior (3 variantes)
    cl_ace = [R.tex(f"acera_ext_{v}", _acera_ext(8200 + v, v).imagen()) for v in range(3)]
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(k)}}} for v, k in enumerate(cl_ace)]
    R.bloque("acera_ext", bloque(
        "fnaf1:acera_ext", "Banqueta de Concreto", "minecraft:geometry.full_block",
        {"*": mat(cl_ace[0])}, coll=True, damp=15, rotar=False,
        estados={"fnaf1:var": [0, 1, 2]}, perms=perms, categoria="construction", seg=1.5))
    SONIDOS["fnaf1:acera_ext"] = "stone"
    _registrar_nombre("fnaf1:acera_ext", "Concrete Sidewalk", "Banqueta de Concreto")


# ─────────────────────────────────────────────────────────────────────────────
# 2. VENTANAS COMERCIALES DE FACHADA (mullions aluminio + neón OPEN / PIZZA + volantes)
# ─────────────────────────────────────────────────────────────────────────────

def _vidrio_comercial(w=32, h=32, alfa=36):
    """Cristal comercial limpio con reflejos diagonales sutiles (deja ver clarísimo el vestíbulo)."""
    im = Image.new("RGBA", (w, h), (168, 206, 224, alfa))
    dr = ImageDraw.Draw(im)
    # destellos diagonales sutiles
    for d in (-1, 0, 1):
        dr.line([(4 + d, 2), (2, 4 + d)], fill=(235, 248, 255, min(140, alfa + 65)))
        dr.line([(w - 3, h - 10 + d), (w - 10 + d, h - 3)], fill=(230, 245, 255, min(125, alfa + 55)))
    dr.line([(6, 3), (3, 6)], fill=(245, 252, 255, min(160, alfa + 80)))
    # polvo sutil pegado al marco
    for y in range(2):
        for x in range(w):
            im.putpixel((x, y), (92, 108, 118, min(110, alfa + 45)))
            im.putpixel((x, h - 1 - y), (74, 84, 92, min(130, alfa + 65)))
    return im


def _neon_open_frames():
    """Flipbook 4 cuadros: letrero pixel-art de neón 'OPEN' azul/rojo con tubos y parpadeo suave."""
    frames = []
    for fi in range(4):
        im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.line([(15, 0), (15, 16)], fill=(42, 44, 48, 255), width=2)
        dr.line([(48, 0), (48, 16)], fill=(42, 44, 48, 255), width=2)
        dr.rounded_rectangle([5, 15, 58, 47], radius=8, fill=(14, 14, 22, 240), outline=(36, 40, 50, 255), width=2)
        glow_b = (68, 218, 255, 255) if fi != 2 else (44, 160, 224, 255)
        glow_r = (255, 58, 68, 255) if fi != 2 else (196, 42, 54, 255)
        core_r = (255, 226, 218, 255) if fi != 2 else (255, 156, 150, 255)
        dr.rounded_rectangle([8, 18, 55, 44], radius=6, outline=glow_b, width=3)
        dr.rounded_rectangle([9, 19, 54, 43], radius=5, outline=(224, 248, 255, 255), width=1)
        PX.px_text_center(im, "OPEN", 24, core_r, scale=2, gap=1, glow=glow_r)
        frames.append(im)
    tira = Image.new("RGBA", (64, 64 * len(frames)), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        tira.paste(fr, (0, i * 64))
    return tira


def _neon_pizza_frames():
    """Flipbook 4 cuadros: letrero pixel-art de neón 'PIZZA' con rebanada pixelada brillante."""
    frames = []
    for fi in range(4):
        im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.line([(15, 0), (15, 13)], fill=(42, 44, 48, 255), width=2)
        dr.line([(48, 0), (48, 13)], fill=(42, 44, 48, 255), width=2)
        dr.rounded_rectangle([4, 12, 59, 51], radius=7, fill=(18, 12, 18, 240), outline=(44, 36, 40, 255), width=2)
        pulso = 1.0 if fi in (0, 1) else (0.82 if fi == 2 else 0.96)
        c_grn = (int(74 * pulso), int(246 * pulso), int(124 * pulso), 255)
        c_yel = (255, int(218 * pulso), int(60 * pulso), 255)
        c_red = (255, int(68 * pulso), int(60 * pulso), 255)
        dr.rounded_rectangle([7, 15, 56, 48], radius=5, outline=c_grn, width=2)
        # Rebanada pixel-art nítida arriba
        for row in range(11):
            w2 = row + 1
            y = 17 + row
            dr.rectangle([32 - w2, y, 31 + w2, y], fill=(242, 188, 52, 255))
            dr.point((32 - w2, y), fill=c_yel)
            dr.point((31 + w2, y), fill=c_yel)
        dr.rectangle([20, 27, 43, 29], fill=(236, 144, 44, 255))  # orilla dorada
        for px_, py_ in ((31, 21), (28, 25), (34, 24)):
            dr.rectangle([px_, py_, px_ + 1, py_ + 1], fill=c_red)
        PX.px_text_center(im, "PIZZA", 33, (255, 236, 178, 255), scale=1, gap=2, glow=c_red)
        frames.append(im)
    tira = Image.new("RGBA", (64, 64 * len(frames)), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        tira.paste(fr, (0, i * 64))
    return tira


def _calcomania_ventana(tipo=0):
    """Calcomanías pixel-art ultra nítidas pegadas al cristal (HELP WANTED, HOURS y dibujos de niños!)."""
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    if tipo == 0:  # Volante pixel-art "HELP WANTED"
        dr.rectangle([8, 6, 55, 58], fill=(238, 224, 192, 255), outline=(58, 44, 32, 255), width=2)
        dr.rectangle([23, 3, 40, 8], fill=(228, 214, 168, 240))
        dr.rectangle([11, 9, 52, 19], fill=(176, 28, 28, 255))
        PX.px_text_center(im, "HELP", 11, (255, 246, 218, 255), scale=1, gap=1, x0=11, x1=52)
        PX.px_text_center(im, "WANTED", 21, (148, 24, 24, 255), scale=1, gap=1, x0=10, x1=54)
        # Carita pixel-art de Freddy con sombrerito
        dr.rectangle([22, 31, 25, 34], fill=(122, 72, 38, 255))
        dr.rectangle([38, 31, 41, 34], fill=(122, 72, 38, 255))
        dr.rectangle([25, 32, 38, 43], fill=(138, 82, 44, 255), outline=(34, 20, 12, 255))
        dr.rectangle([28, 28, 35, 32], fill=(22, 22, 28, 255))
        dr.rectangle([28, 35, 29, 36], fill=(96, 198, 255, 255))
        dr.rectangle([34, 35, 35, 36], fill=(96, 198, 255, 255))
        dr.rectangle([27, 38, 36, 41], fill=(198, 146, 94, 255))
        dr.rectangle([30, 38, 33, 39], fill=(24, 22, 24, 255))
        PX.px_text_center(im, "GUARD", 46, (34, 28, 22, 255), scale=1, gap=1, x0=10, x1=54)
    elif tipo == 1:  # Placa pixel-art HOURS + FAZBEAR
        dr.rounded_rectangle([6, 10, 57, 54], radius=4, fill=(22, 18, 30, 236), outline=(246, 198, 60, 255), width=2)
        PX.px_text_center(im, "HOURS", 14, (254, 214, 76, 255), scale=1, gap=1)
        dr.line([(10, 24), (53, 24)], fill=(224, 52, 46, 255), width=2)
        PX.px_text_center(im, "10-10", 29, (244, 246, 238, 255), scale=1, gap=1)
        PX.px_text_center(im, "DAILY", 41, (92, 238, 168, 255), scale=1, gap=1)
    else:  # Dibujitos infantiles pixel-art pegados en el vidrio (estilo FNAF 1!)
        # Dos hojas infantiles pegadas con cinta
        dr.rectangle([6, 10, 30, 38], fill=(244, 240, 226, 255), outline=(146, 138, 122, 255))
        dr.rectangle([14, 8, 22, 11], fill=(230, 218, 174, 240))
        dr.rectangle([13, 16, 23, 25], fill=(142, 84, 42, 255))   # oso crayón
        dr.rectangle([15, 13, 21, 16], fill=(28, 28, 32, 255))
        dr.rectangle([10, 28, 26, 34], fill=(222, 54, 48, 255))   # pastel/pizza
        dr.rectangle([34, 20, 58, 50], fill=(240, 238, 222, 255), outline=(146, 138, 122, 255))
        dr.rectangle([42, 18, 50, 21], fill=(230, 218, 174, 240))
        dr.rectangle([41, 28, 51, 38], fill=(116, 86, 182, 255))  # Bonnie crayón!
        dr.rectangle([42, 22, 44, 28], fill=(116, 86, 182, 255))
        dr.rectangle([48, 22, 50, 28], fill=(116, 86, 182, 255))
        dr.rectangle([44, 39, 48, 41], fill=(214, 38, 38, 255))   # moño rojo
    return im


def ventanas_fachada(R):
    """Ventana comercial de fachada (marco de aluminio oscuro, zócalo de ladrillo bajo, cristal nítido y neón)."""
    A = Atlas(64, 64)
    alu = l_acero(16, 16, 8250, (54, 58, 66))
    alu_hi = l_cromo(16, 16, 8251)
    A.reg("alu", 0, 0, 16, 16, alu)
    A.reg("alu_hi", 16, 0, 16, 16, alu_hi)
    A.reg("lad", 0, 16, 32, 32, _ladrillo_ext(8252, 0))
    A.reg("sill", 32, 0, 16, 16, _cornisa_ext(8253, 0))
    cl_base = R.tex("ventana_fachada_marco", A.imagen())
    cl_vidrio = R.tex("ventana_fachada_vidrio", _vidrio_comercial(32, 32, alfa=38))
    cl_open = R.tex("neon_ventana_open", _neon_open_frames(), flip={"ticks_per_frame": 10, "blend_frames": False})
    cl_pizza = R.tex("neon_ventana_pizza", _neon_pizza_frames(), flip={"ticks_per_frame": 8, "blend_frames": False})
    cl_help = R.tex("calco_ventana_help", _calcomania_ventana(0))
    cl_hours = R.tex("calco_ventana_hours", _calcomania_ventana(1))
    cl_dib = R.tex("calco_ventana_dibujos", _calcomania_ventana(2))

    # Nota: bloque mirando al este ('east'), frente = -Z (hacia afuera / estacionamiento).
    # El vidrio queda centrado en z = -0.5..+0.5 con pilares laterales de aluminio y zócalo abajo.
    def _marco_comun(con_sill=False, con_top=False, con_div=True):
        cub = []
        y_lo = 5.5 if con_sill else 0.0
        y_hi = 14.2 if con_top else 16.0
        if con_sill:
            # murete bajo de ladrillo + repisa de piedra biselada hacia afuera
            cub.append(C([-8.0, 0.0, -5.5], [16.0, 4.4, 13.5], todas(A["lad"])))
            cub.append(C([-8.0, 4.4, -7.2], [16.0, 1.4, 15.2], todas(A["sill"])))
            cub.append(C([-8.0, 5.8, -1.8], [16.0, 1.0, 3.6], todas(A["alu"])))
            y_lo = 6.8
        if con_top:
            cub.append(C([-8.0, 14.0, -2.4], [16.0, 2.0, 4.8], todas(A["alu"])))
            cub.append(C([-8.0, 13.5, -2.6], [16.0, 0.6, 5.2], todas(A["alu_hi"])))
            y_hi = 14.0
        # montantes verticales de aluminio en ambos extremos del módulo
        cub.append(C([-8.0, y_lo, -1.6], [1.1, y_hi - y_lo, 3.2], todas(A["alu"])))
        cub.append(C([6.9, y_lo, -1.6], [1.1, y_hi - y_lo, 3.2], todas(A["alu"])))
        if con_div:
            cub.append(C([-8.0, y_hi - 0.9, -1.4], [16.0, 0.9, 2.8], todas(A["alu"])))
        # panel de cristal comercial (nítido, ambos lados visibles)
        cub.append(C([-6.9, y_lo, -0.4], [13.8, y_hi - y_lo, 0.8],
                     caras(n=[[0, 0, 64, 64], "vidrio"], s=[[0, 0, 64, 64], "vidrio"])))
        return cub

    g_baja = _marco_comun(con_sill=True, con_top=False, con_div=False)
    g_mid = _marco_comun(con_sill=False, con_top=False, con_div=False)
    g_top = _marco_comun(con_sill=False, con_top=True, con_div=True)
    # Con letrero interior pegado justo detrás del cristal (plano único: alpha_test es doble cara -> cero espejo atrás!)
    g_sign = _marco_comun(con_sill=False, con_top=False, con_div=False) + [
        C([-6.4, 1.2, 0.7], [12.8, 12.8, 0.1],
          caras(n=[[0, 0, 64, 64], "extra"]))
    ]
    R.geo("fnaf1_ventana_ext_baja", geometria("geometry.fnaf1_ventana_ext_baja", 64, 64, [hueso("v", g_baja)]))
    R.geo("fnaf1_ventana_ext_mid", geometria("geometry.fnaf1_ventana_ext_mid", 64, 64, [hueso("v", g_mid)]))
    R.geo("fnaf1_ventana_ext_top", geometria("geometry.fnaf1_ventana_ext_top", 64, 64, [hueso("v", g_top)]))
    R.geo("fnaf1_ventana_ext_sign", geometria("geometry.fnaf1_ventana_ext_sign", 64, 64, [hueso("v", g_sign)]))

    m_base = {"*": mat(cl_base), "vidrio": mat(cl_vidrio, "blend", fd=False, ao=False)}
    perms = [
        {"condition": "q.block_state('fnaf1:var') == 0",
         "components": {"minecraft:geometry": "geometry.fnaf1_ventana_ext_baja",
                        "minecraft:material_instances": m_base}},
        {"condition": "q.block_state('fnaf1:var') == 1",
         "components": {"minecraft:geometry": "geometry.fnaf1_ventana_ext_mid",
                        "minecraft:material_instances": m_base}},
        {"condition": "q.block_state('fnaf1:var') == 2",
         "components": {"minecraft:geometry": "geometry.fnaf1_ventana_ext_top",
                        "minecraft:material_instances": m_base}},
        {"condition": "q.block_state('fnaf1:var') == 3",
         "components": {"minecraft:geometry": "geometry.fnaf1_ventana_ext_sign",
                        "minecraft:material_instances": {**m_base, "extra": mat(cl_open, "alpha_test", fd=False, ao=False)},
                        "minecraft:light_emission": 10}},
        {"condition": "q.block_state('fnaf1:var') == 4",
         "components": {"minecraft:geometry": "geometry.fnaf1_ventana_ext_sign",
                        "minecraft:material_instances": {**m_base, "extra": mat(cl_pizza, "alpha_test", fd=False, ao=False)},
                        "minecraft:light_emission": 10}},
        {"condition": "q.block_state('fnaf1:var') == 5",
         "components": {"minecraft:geometry": "geometry.fnaf1_ventana_ext_sign",
                        "minecraft:material_instances": {**m_base, "extra": mat(cl_help, "alpha_test")}}},
        {"condition": "q.block_state('fnaf1:var') == 6",
         "components": {"minecraft:geometry": "geometry.fnaf1_ventana_ext_sign",
                        "minecraft:material_instances": {**m_base, "extra": mat(cl_hours, "alpha_test")}}},
        {"condition": "q.block_state('fnaf1:var') == 7",
         "components": {"minecraft:geometry": "geometry.fnaf1_ventana_ext_sign",
                        "minecraft:material_instances": {**m_base, "extra": mat(cl_dib, "alpha_test")}}},
    ]
    R.bloque("ventana_fachada", bloque(
        "fnaf1:ventana_fachada", "Ventana Comercial de Fachada", "geometry.fnaf1_ventana_ext_mid", m_base,
        coll={"origin": [-8, 0, -2.5], "size": [16, 16, 5]},
        sel={"origin": [-8, 0, -3], "size": [16, 16, 6]},
        damp=0, estados={"fnaf1:var": list(range(8))}, perms=perms, categoria="construction", seg=0.8))
    SONIDOS["fnaf1:ventana_fachada"] = "glass"
    _registrar_nombre("fnaf1:ventana_fachada", "Commercial Storefront Window", "Ventana Comercial de Fachada")


# ─────────────────────────────────────────────────────────────────────────────
# 3. TOLDO COMERCIAL A RAYAS ROJO Y CREMA (con cenefa festoneada y foco empotrado)
# ─────────────────────────────────────────────────────────────────────────────

def toldo_pizzeria(R):
    A = Atlas(64, 64)
    # Lona a rayas borgoña Fazbear y crema vintage
    lona = T.Lienzo(32, 32, (152, 28, 30))
    for x in range(32):
        if (x // 8) % 2 == 1:
            lona.rect(x, 0, x, 31, (228, 216, 192))
        else:
            lona.rect(x, 0, x, 31, (148, 26, 28))
    # líneas finas doradas bordeando cada franja + textura de lona
    for x in (7, 8, 15, 16, 23, 24):
        lona.mult(0.84, x, 0, x, 31)
    lona.mult(0.92 + 0.14 * T.fbm(32, 32, 8300, base=3, octavas=3))
    lona.ruido(1.8, 8301)
    A.reg("lona", 0, 0, 32, 32, lona)

    # Cenefa inferior con festón ondulado (alpha_test)
    cen = T.Lienzo(32, 16, (0, 0, 0), a=0)
    for x in range(32):
        col = (228, 216, 192) if ((x // 8) % 2 == 1) else (148, 26, 28)
        onda = int(round(12 + 3.0 * math.sin((x % 8) / 8.0 * math.pi)))
        for y in range(min(16, onda)):
            cen.pix(x, y, col, a=255)
        if 0 <= onda - 1 < 16:
            cen.pix(x, onda - 1, (238, 198, 88), a=255)  # ribete dorado
    A.reg("cenefa", 0, 32, 32, 16, cen)
    A.reg("metal", 32, 0, 16, 16, l_acero(16, 16, 8302, (42, 44, 48)))
    A.reg("luz_on", 48, 0, 16, 16, T.Lienzo(16, 16, (255, 236, 184)))
    A.reg("luz_off", 48, 16, 16, 16, T.Lienzo(16, 16, (108, 104, 96)))
    cl = R.tex("toldo_pizzeria", A.imagen())

    # var=0: tramo estándar pegado al muro (+Z = muro, -Z = frente), inclinado de y=15 a y=5
    cub_std = [
        C([-8.0, 5.2, -7.2], [16.0, 1.8, 17.0], todas(A["lona"]), rot=[28, 0, 0], piv=[0, 5.2, -7.2]),
        # cenefa frontal vertical festoneada colgando del filo -Z
        C([-8.0, 0.5, -7.5], [16.0, 5.0, 0.6],
          caras(n=[A["cenefa"], "cenefa"], s=[A["cenefa"], "cenefa"])),
        # bastidor interior de acero oscuro
        C([-7.4, 4.4, -6.4], [1.0, 0.8, 14.4], todas(A["metal"])),
        C([6.4, 4.4, -6.4], [1.0, 0.8, 14.4], todas(A["metal"])),
        C([-8.0, 4.2, -6.6], [16.0, 0.8, 1.0], todas(A["metal"])),
    ]
    # var=1: tramo central sobre la puerta con foco cálido empotrado (soffit light!)
    cub_luz = cub_std + [
        C([-3.2, 4.4, -2.5], [6.4, 1.2, 6.4], todas(A["metal"])),
        C([-2.4, 4.2, -1.7], [4.8, 0.4, 4.8], caras(d=[A["luz_on"], "foco"])),
    ]
    # var=2: extremo lateral con costado triangular cerrado de lona (para puntas del toldo)
    cub_end = cub_std + [
        C([-8.0, 5.4, -6.5], [0.6, 5.0, 14.5], todas(A["lona"])),
        C([7.4, 5.4, -6.5], [0.6, 5.0, 14.5], todas(A["lona"])),
    ]
    R.geo("fnaf1_toldo_std", geometria("geometry.fnaf1_toldo_std", 64, 64, [hueso("t", cub_std)]))
    R.geo("fnaf1_toldo_luz", geometria("geometry.fnaf1_toldo_luz", 64, 64, [hueso("t", cub_luz)]))
    R.geo("fnaf1_toldo_end", geometria("geometry.fnaf1_toldo_end", 64, 64, [hueso("t", cub_end)]))

    m_base = {"*": mat(cl), "cenefa": mat(cl, "alpha_test"), "foco": mat(cl, fd=False, ao=False)}
    perms = [
        {"condition": "q.block_state('fnaf1:var') == 0",
         "components": {"minecraft:geometry": "geometry.fnaf1_toldo_std"}},
        {"condition": "q.block_state('fnaf1:var') == 1",
         "components": {"minecraft:geometry": "geometry.fnaf1_toldo_luz", "minecraft:light_emission": 12}},
        {"condition": "q.block_state('fnaf1:var') == 2",
         "components": {"minecraft:geometry": "geometry.fnaf1_toldo_end"}},
    ]
    R.bloque("toldo_pizzeria", bloque(
        "fnaf1:toldo_pizzeria", "Toldo Comercial a Rayas", "geometry.fnaf1_toldo_std", m_base,
        coll=False, sel={"origin": [-8, 1, -8], "size": [16, 14, 16]},
        estados={"fnaf1:var": [0, 1, 2]}, perms=perms, categoria="construction", seg=0.5))
    SONIDOS["fnaf1:toldo_pizzeria"] = "cloth"
    _registrar_nombre("fnaf1:toldo_pizzeria", "Striped Pizzeria Awning", "Toldo Comercial a Rayas")


# ─────────────────────────────────────────────────────────────────────────────
# 4. CARTEL MARQUESINA GIGANTE "FREDDY FAZBEAR'S PIZZA" + MEDALLÓN FREDDY + FOCOS ANIMADOS
# ─────────────────────────────────────────────────────────────────────────────

def _focos_marquesina_flipbook():
    """Flipbook de 4 cuadros: focos redondos dorados de marquesina persiguiéndose (chasing bulbs!)."""
    frames = []
    for fi in range(4):
        im = Image.new("RGBA", (32, 32), (32, 26, 28, 255))
        dr = ImageDraw.Draw(im)
        # moldura metálica de la marquesina con 4 focos por fila
        dr.rectangle([0, 0, 31, 31], fill=(38, 30, 34, 255), outline=(66, 52, 48, 255))
        for ry in (8, 24):
            for idx, cx in enumerate((4, 12, 20, 28)):
                enc = ((idx + fi) % 2 == 0)
                if enc:
                    dr.ellipse([cx - 4, ry - 4, cx + 4, ry + 4], fill=(255, 198, 68, 255))
                    dr.ellipse([cx - 2, ry - 2, cx + 2, ry + 2], fill=(255, 250, 224, 255))
                else:
                    dr.ellipse([cx - 3, ry - 3, cx + 3, ry + 3], fill=(118, 86, 36, 255))
                    dr.ellipse([cx - 1, ry - 1, cx + 1, ry + 1], fill=(168, 130, 62, 255))
        frames.append(im)
    tira = Image.new("RGBA", (32, 32 * len(frames)), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        tira.paste(fr, (0, i * 32))
    return tira


def _crear_arte_cartel_banner(W=1024, H=768):
    """Genera el logo exterior esculpido 'FREDDY FAZBEAR'S PIZZA' en pixel art (8x6 bloques, 1024x768 RGBA)."""
    px_logo = os.path.join(REF, "exterior_logo_freddy_pixelart.png")
    if os.path.isfile(px_logo):
        im = Image.open(px_logo).convert("RGBA")
        arr = np.array(im)
        ys, xs = np.where(arr[..., 3] > 0)
        tight = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if tight.width <= W and tight.height <= H - 6:
            # Escala nativa 1:1 exacta (0 reescalado = nitidez pixel-art 100% pura!)
            ox = (W - tight.width) // 2
            oy = H - tight.height - 6
            canvas.paste(tight, (ox, oy), tight)
        else:
            sc = min(W / tight.width, (H - 8) / tight.height)
            nw, nh = max(1, int(round(tight.width * sc))), max(1, int(round(tight.height * sc)))
            fitted = tight.resize((nw, nh), Image.Resampling.LANCZOS)
            canvas.paste(fitted, ((W - nw) // 2, H - nh - 6), fitted)
        return canvas

    ai_path = os.path.join(REF, "exterior_cartel_freddy_ai.png")
    if os.path.isfile(ai_path):
        im = Image.open(ai_path).convert("RGBA")
        # Recorte centrado manteniendo la proporción W:H sin aplastar
        target_ratio = W / H
        src_ratio = im.width / im.height
        if src_ratio > target_ratio:
            nw = int(im.height * target_ratio)
            x0 = (im.width - nw) // 2
            im = im.crop((x0, 0, x0 + nw, im.height))
        else:
            nh = int(im.width / target_ratio)
            y0 = (im.height - nh) // 2
            im = im.crop((0, y0, im.width, y0 + nh))
        return im.resize((W, H), Image.Resampling.LANCZOS)

    # Composición retro 1980s HD de respaldo (nítida y luminosa en Minecraft!)
    im = Image.new("RGBA", (W, H), (22, 14, 28, 255))
    dr = ImageDraw.Draw(im)
    # Fondo azul-noche retro con degradado cálido central
    yy, xx = np.mgrid[0:H, 0:W]
    dx = (xx - W * 0.5) / (W * 0.55)
    dy = (yy - H * 0.5) / (H * 0.65)
    rad = np.clip(1.0 - np.sqrt(dx * dx + dy * dy), 0, 1)
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[..., 0] = np.clip(24 + 54 * rad, 0, 255).astype(np.uint8)
    arr[..., 1] = np.clip(12 + 20 * rad, 0, 255).astype(np.uint8)
    arr[..., 2] = np.clip(34 + 34 * rad, 0, 255).astype(np.uint8)
    arr[..., 3] = 255
    im = Image.fromarray(arr, "RGBA")
    dr = ImageDraw.Draw(im)

    # Borde superior e inferior ajedrezado clásico Fazbear
    sq = 20
    for c in range(W // sq + 1):
        col1 = (242, 236, 220, 255) if c % 2 == 0 else (20, 18, 22, 255)
        col2 = (20, 18, 22, 255) if c % 2 == 0 else (242, 236, 220, 255)
        dr.rectangle([c * sq, 10, (c + 1) * sq, 10 + sq], fill=col1)
        dr.rectangle([c * sq, H - 10 - sq, (c + 1) * sq, H - 10], fill=col2)
    # Filete neón dorado alrededor
    dr.rectangle([8, 8, W - 9, H - 9], outline=(248, 198, 56, 255), width=6)
    dr.rectangle([16, 32, W - 17, H - 33], outline=(220, 44, 42, 255), width=4)

    # Estrellitas retro 80s en esquinas
    for sx, sy, sc in ((76, 110, (255, 220, 74)), (W - 76, 110, (255, 220, 74)),
                       (96, 275, (84, 240, 138)), (W - 96, 275, (84, 240, 138)),
                       (168, 290, (255, 90, 90)), (W - 168, 290, (255, 90, 90))):
        pts = []
        for k in range(10):
            ang = math.radians(k * 36 - 90)
            rr = 24 if k % 2 == 0 else 10
            pts.append((sx + rr * math.cos(ang), sy + rr * math.sin(ang)))
        dr.polygon(pts, fill=sc + (255,), outline=(255, 252, 230, 255))

    # Tipografía gigante neón "FREDDY FAZBEAR'S" (rojo brillante con contorno dorado y sombra)
    f_big = _font(114, bold=True)
    f_sub = _font(118, bold=True)
    t1 = "FREDDY FAZBEAR'S"
    w1 = dr.textlength(t1, font=f_big)
    x1 = (W - w1) / 2
    y1 = 56
    # Halo rojo neón
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.text((x1, y1), t1, font=f_big, fill=(255, 42, 34, 220))
    halo = halo.filter(ImageFilter.GaussianBlur(10))
    im = Image.alpha_composite(im, halo)
    dr = ImageDraw.Draw(im)
    for ox, oy in ((-4, 4), (4, 4), (-3, -3), (3, -3), (0, 6)):
        dr.text((x1 + ox, y1 + oy), t1, font=f_big, fill=(40, 8, 12, 255))
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        dr.text((x1 + ox, y1 + oy), t1, font=f_big, fill=(255, 214, 86, 255))
    dr.text((x1, y1), t1, font=f_big, fill=(246, 48, 44, 255))

    # "PIZZA" en verde esmeralda/neón estilo película & FNAF 1
    t2 = "PIZZA"
    w2 = dr.textlength(t2, font=f_sub)
    x2 = (W - w2) / 2
    y2 = 196
    halo2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd2 = ImageDraw.Draw(halo2)
    hd2.text((x2, y2), t2, font=f_sub, fill=(44, 255, 110, 210))
    halo2 = halo2.filter(ImageFilter.GaussianBlur(10))
    im = Image.alpha_composite(im, halo2)
    dr = ImageDraw.Draw(im)
    for ox, oy in ((-4, 4), (4, 4), (-3, -3), (3, -3), (0, 6)):
        dr.text((x2 + ox, y2 + oy), t2, font=f_sub, fill=(10, 34, 18, 255))
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        dr.text((x2 + ox, y2 + oy), t2, font=f_sub, fill=(246, 255, 184, 255))
    dr.text((x2, y2), t2, font=f_sub, fill=(58, 232, 108, 255))

    # Sub-leyenda lateral retro
    f_mini = _font(28, bold=True)
    dr.text((224, 244), "EST.", font=f_mini, fill=(255, 216, 110, 255))
    dr.text((216, 276), "1987", font=f_mini, fill=(255, 240, 194, 255))
    dr.text((W - 310, 244), "FAMILY", font=f_mini, fill=(255, 216, 110, 255))
    dr.text((W - 294, 276), "FUN!", font=f_mini, fill=(255, 240, 194, 255))
    return im


def _crear_arte_medallon_freddy(S=256):
    """Cresta/medallón 2x2 de Freddy Fazbear en pixel art (extraído del logo principal para 100% coherencia)."""
    px_logo = os.path.join(REF, "exterior_logo_freddy_pixelart.png")
    if os.path.isfile(px_logo):
        src = Image.open(px_logo).convert("RGBA")
        arr = np.array(src)
        ys, xs = np.where(arr[..., 3] > 0)
        tight = src.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
        ta = np.array(tight)
        # Recorte de Freddy + corona starburst (x=240..660, y=0..354), limpiando únicamente las barras horizontales laterales
        crest = ta[0:355, 240:660].copy()
        ch, cw, _ = crest.shape
        for y in range(277, ch):
            t = (y - 277) / max(1, (ch - 1 - 277))
            xl = int(round(20 + 6 * t))
            xr = int(round(396 - 15 * t))
            crest[y, :xl, 3] = 0
            crest[y, xr:, 3] = 0
            # Limpiar resto puntual del borde neón/ajedrezado si algún píxel roza los extremos
            if y < 306:
                crest[y, :max(xl, 26), 3] = 0
                crest[y, min(xr, 390):, 3] = 0
        c_im = Image.fromarray(crest, "RGBA")
        c_arr = np.array(c_im)
        cys, cxs = np.where(c_arr[..., 3] > 10)
        c_im = c_im.crop((int(cxs.min()), int(cys.min()), int(cxs.max()) + 1, int(cys.max()) + 1))
        sc = min((S - 4) / c_im.width, (S - 4) / c_im.height)
        nw, nh = max(1, int(round(c_im.width * sc))), max(1, int(round(c_im.height * sc)))
        c_res = c_im.resize((nw, nh), Image.Resampling.LANCZOS)
        out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        # Apoyado justo en la base inferior (y = S - nh) para asentarse al ras del techo del tótem vial!
        out.paste(c_res, ((S - nw) // 2, S - nh), c_res)
        return out

    ai_med = os.path.join(REF, "exterior_medallon_freddy_ai.png")
    if os.path.isfile(ai_med):
        return Image.open(ai_med).convert("RGBA").resize((S, S), Image.Resampling.LANCZOS)

    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    cx, cy = S // 2, S // 2
    # Rayos starburst dorados/rojos detrás del círculo
    pts = []
    for k in range(32):
        ang = math.radians(k * 11.25)
        rr = S * 0.49 if k % 2 == 0 else S * 0.42
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    dr.polygon(pts, fill=(196, 38, 34, 255), outline=(255, 210, 72, 255))
    dr.ellipse([22, 22, S - 22, S - 22], fill=(28, 18, 42, 255), outline=(255, 206, 64, 255), width=8)

    # Fuente de retrato Freddy: IA dedicada o nuestro retrato pixel-art IA existente (hoja 2x2: arriba-izq = Freddy)!
    src_path = ai_med if os.path.isfile(ai_med) else os.path.join(REF, "custom_night_portraits_ai.png")
    if os.path.isfile(src_path):
        src = Image.open(src_path).convert("RGBA")
        if src_path == os.path.join(REF, "custom_night_portraits_ai.png"):
            hw, hh = src.width // 2, src.height // 2
            crop = src.crop((int(hw * 0.04), int(hh * 0.04), int(hw * 0.96), int(hh * 0.96)))
        else:
            crop = src
        crop = ImageEnhance.Brightness(crop).enhance(1.22)
        crop = ImageEnhance.Contrast(crop).enhance(1.16)
        inner = S - 48
        crop = crop.resize((inner, inner), Image.Resampling.LANCZOS)
        mask = Image.new("L", (inner, inner), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, inner - 1, inner - 1], fill=255)
        im.paste(crop, (24, 24), mask)

    # Anillo dorado con focos brillantes alrededor del medallón
    dr.ellipse([20, 20, S - 20, S - 20], outline=(255, 208, 68, 255), width=7)
    for k in range(16):
        ang = math.radians(k * 22.5)
        bx = cx + (S * 0.425) * math.cos(ang)
        by = cy + (S * 0.425) * math.sin(ang)
        dr.ellipse([bx - 6, by - 6, bx + 6, by + 6], fill=(255, 220, 92, 255), outline=(140, 82, 18, 255))
        dr.ellipse([bx - 3, by - 3, bx + 3, by + 3], fill=(255, 252, 232, 255))
    return im


def letrero_fachada(R):
    """Logo exterior esculpido 3D en pixel art 'FREDDY FAZBEAR'S PIZZA' (8x6 bloques) + cresta 2x2 para el tótem."""
    banner = _crear_arte_cartel_banner(1024, 768)
    cl_caja = R.tex("caja_marquesina", l_acero(16, 16, 8320, (36, 38, 44)).imagen())

    # Geometría 3D esculpida con relieve real sin caja rectangular sobrante:
    # - Plano frontal luminoso (z=3.6, solo cara north para 0 doble reflejo) con recorte alpha_test nítido
    # - Plano trasero de carcasa metálica oscura (z=5.6) con la MISMA silueta recortada -> grosor 3D limpio en ángulo!
    cub_logo = [
        C([-8.0, 0.0, 3.6], [16.0, 16.0, 0.1], caras(n=[[0, 0, 16, 16], "cara"])),
        C([-8.0, 0.0, 5.6], [16.0, 16.0, 0.1], caras(n=[[0, 0, 16, 16], "fondo"])),
    ]
    g_logo = "geometry.fnaf1_marquesina_logo"
    R.geo("fnaf1_marquesina_logo", geometria(g_logo, 16, 16, [hueso("m", cub_logo)]))

    # 6 filas (fila 0 = tope Y=11 .. fila 5 = base Y=6), 8 columnas (col 0 = Z=25 izq .. col 7 = Z=18 der)
    for fila in range(6):
        perms = []
        cl_0, bg_0 = None, None
        for col in range(8):
            tile = banner.crop((col * 128, fila * 128, (col + 1) * 128, (fila + 1) * 128))
            t_arr = np.array(tile)
            # Silueta oscura metálica de carcasa trasera (idéntico canal alfa)
            bg_arr = np.zeros_like(t_arr)
            bg_arr[..., 0] = 22
            bg_arr[..., 1] = 22
            bg_arr[..., 2] = 28
            bg_arr[..., 3] = t_arr[..., 3]
            cl_t = R.tex(f"marquesina_f{fila}_c{col}", tile)
            cl_bg = R.tex(f"marquesina_bg_f{fila}_c{col}", Image.fromarray(bg_arr, "RGBA"))
            if col == 0:
                cl_0, bg_0 = cl_t, cl_bg
            perms.append({
                "condition": f"q.block_state('fnaf1:col') == {col}",
                "components": {"minecraft:material_instances": {
                    "*": mat(cl_caja),
                    "cara": mat(cl_t, "alpha_test", fd=False, ao=False),
                    "fondo": mat(cl_bg, "alpha_test", fd=True, ao=True),
                }},
            })
        mats_def = {
            "*": mat(cl_caja),
            "cara": mat(cl_0, "alpha_test", fd=False, ao=False),
            "fondo": mat(bg_0, "alpha_test", fd=True, ao=True),
        }
        R.bloque(f"letrero_fachada_{fila}", bloque(
            f"fnaf1:letrero_fachada_{fila}", f"Logo Fachada Fazbear Fila {fila + 1}", g_logo, mats_def,
            coll=False, sel=_pared([-8, 0, 3], [16, 16, 5]), luz=13,
            estados={"fnaf1:col": list(range(8))}, perms=perms, categoria="construction", seg=0.8))
        SONIDOS[f"fnaf1:letrero_fachada_{fila}"] = "metal"
        _registrar_nombre(f"fnaf1:letrero_fachada_{fila}", f"Fazbear Exterior Logo Row {fila + 1}",
                          f"Logo Fachada Fazbear Fila {fila + 1}")

    # Medallón / cresta 2x2 de Freddy Fazbear en pixel art (coronando el tótem vial: frente Freddy + reverso acero gris texturizado igual a las patas!)
    med = _crear_arte_medallon_freddy(256)
    cl_med, cl_med_bg = [], []
    # Misma textura metálica gris cepillada de las patas del tótem (`poste_luz`: l_acero(..., (48, 52, 58)))
    acero_med = np.array(l_acero(128, 128, 8371, (48, 52, 58)).imagen().convert("RGBA"))
    # pieza: 0=izq-sup, 1=der-sup, 2=izq-inf, 3=der-inf
    for idx, (cx, cy) in enumerate(((0, 0), (128, 0), (0, 128), (128, 128))):
        tile = med.crop((cx, cy, cx + 128, cy + 128))
        cl_med.append(R.tex(f"medallon_freddy_{idx}", tile))
        t_arr = np.array(tile)
        bg_arr = acero_med.copy()
        bg_arr[..., 3] = t_arr[..., 3]
        # Cara south (+Z) invierte U respecto a north (-Z): espejar horizontalmente para que la silueta cierre al centro!
        cl_med_bg.append(R.tex(f"medallon_freddy_atras_{idx}",
                               Image.fromarray(bg_arr, "RGBA").transpose(Image.Transpose.FLIP_LEFT_RIGHT)))
    cub_med = [
        C([-8.0, 0.0, 2.0], [16.0, 16.0, 0.1],
          caras(n=[[0, 0, 16, 16], "cara"])),
    ]
    cub_med_libre = [  # versión exenta para el tótem vial: frente Freddy (-Z) + reverso silueta full negro (+Z)!
        C([-8.0, 0.0, -0.45], [16.0, 16.0, 0.1],
          caras(n=[[0, 0, 16, 16], "cara"])),
        C([-8.0, 0.0, 0.45], [16.0, 16.0, 0.1],
          caras(s=[[0, 0, 16, 16], "atras"])),
    ]
    R.geo("fnaf1_medallon_freddy", geometria("geometry.fnaf1_medallon_freddy", 16, 16, [hueso("m", cub_med)]))
    R.geo("fnaf1_medallon_freddy_libre", geometria("geometry.fnaf1_medallon_freddy_libre", 16, 16, [hueso("m", cub_med_libre)]))
    perms = []
    for lib in (0, 1):
        for i in range(4):
            perms.append({
                "condition": f"q.block_state('fnaf1:pieza') == {i} && q.block_state('fnaf1:libre') == {lib}",
                "components": {
                    "minecraft:geometry": "geometry.fnaf1_medallon_freddy_libre" if lib else "geometry.fnaf1_medallon_freddy",
                    "minecraft:material_instances": {
                        "*": mat(cl_caja), "caja": mat(cl_caja),
                        "cara": mat(cl_med[i], "alpha_test", fd=False, ao=False),
                        "atras": mat(cl_med_bg[i], "alpha_test", fd=True, ao=True),
                    },
                },
            })
    R.bloque("medallon_freddy", bloque(
        "fnaf1:medallon_freddy", "Medallon Luminoso Freddy", "geometry.fnaf1_medallon_freddy",
        {"*": mat(cl_caja), "caja": mat(cl_caja),
         "cara": mat(cl_med[0], "alpha_test", fd=False, ao=False),
         "atras": mat(cl_med_bg[0], "alpha_test", fd=True, ao=True)},
        coll=False, sel=_pared([-8, 0, -1], [16, 16, 9]), luz=12,
        estados={"fnaf1:pieza": [0, 1, 2, 3], "fnaf1:libre": [0, 1]}, perms=perms, categoria="construction", seg=0.8))
    SONIDOS["fnaf1:medallon_freddy"] = "metal"
    _registrar_nombre("fnaf1:medallon_freddy", "Freddy Fazbear Illuminated Medallion", "Medallon Luminoso Freddy")


# ─────────────────────────────────────────────────────────────────────────────
# 5. VITRINAS EXTERIORES DE PÓSTERS (4 pósters HD) + LETRERO VERTICAL NEÓN "PIZZA"
# ─────────────────────────────────────────────────────────────────────────────

def _cargar_posters_exteriores():
    """Carga los 4 pósters exteriores en 128x256 nativo (1:1 por bloque 1x2, cero deformación!)."""
    ai_path = os.path.join(REF, "exterior_posters_ai.png")
    if os.path.isfile(ai_path):
        sheet = Image.open(ai_path).convert("RGBA")
        hw, hh = sheet.width // 2, sheet.height // 2
        pad_x, pad_y = int(hw * 0.015), int(hh * 0.012)
        out = []
        for r in range(2):
            for c in range(2):
                crop = sheet.crop((c * hw + pad_x, r * hh + pad_y, (c + 1) * hw - pad_x, (r + 1) * hh - pad_y))
                out.append(crop.resize((128, 256), Image.Resampling.LANCZOS))
        return out

    # 4 pósters verticales retro 128x256 nativos (nítidos y legibles 1:1 en cada bloque!)
    retratos = os.path.join(REF, "custom_night_portraits_ai.png")
    ret_im = Image.open(retratos).convert("RGBA") if os.path.isfile(retratos) else None
    specs = [
        ("HELP WANTED", "NIGHT GUARD", "$120 / WEEK", (236, 224, 192), (176, 28, 28), (34, 28, 22), 0),
        ("CELEBRATE!", "FREDDY'S BAND", "LIVE ON STAGE!", (28, 20, 56), (248, 198, 48), (248, 242, 226), 1),
        ("BIRTHDAY!", "PARTY PACKS", "PIZZA + CAKE", (142, 22, 34), (255, 214, 68), (252, 244, 220), 2),
        ("ARCADE FUN", "GRAND OPENING", "PRIZES & PIZZA", (16, 40, 58), (70, 242, 138), (244, 246, 238), 3),
    ]
    out = []
    f_h = _font(17, bold=True)
    f_s = _font(13, bold=True)
    f_f = _font(14, bold=True)
    for tit, sub, foot, bg, acc, fg, idx in specs:
        im = Image.new("RGBA", (128, 256), bg + (255,))
        dr = ImageDraw.Draw(im)
        dr.rectangle([4, 4, 123, 251], outline=acc + (255,), width=4)
        dr.rectangle([8, 8, 119, 44], fill=acc + (255,))
        tw = dr.textlength(tit, font=f_h)
        dr.text(((128 - tw) / 2, 16), tit, font=f_h,
                fill=(255, 250, 238, 255) if sum(acc) < 420 else (24, 16, 14, 255))
        if ret_im is not None:
            hw, hh = ret_im.width // 2, ret_im.height // 2
            cx0 = (idx % 2) * hw
            cy0 = (idx // 2) * hh
            p = ret_im.crop((cx0 + int(hw * 0.04), cy0 + int(hh * 0.04), cx0 + int(hw * 0.96), cy0 + int(hh * 0.96)))
            p = ImageEnhance.Brightness(p).enhance(1.18).resize((104, 104), Image.Resampling.LANCZOS)
            im.paste(p, (12, 56))
            dr.rectangle([11, 55, 116, 160], outline=fg + (255,), width=2)
        dr.line([(16, 174), (112, 174)], fill=acc + (255,), width=2)
        tw2 = dr.textlength(sub, font=f_s)
        dr.text(((128 - tw2) / 2, 184), sub, font=f_s, fill=fg + (255,))
        dr.rectangle([14, 210, 114, 240], fill=acc + (255,))
        tw3 = dr.textlength(foot, font=f_f)
        dr.text(((128 - tw3) / 2, 217), foot, font=f_f,
                fill=(255, 250, 238, 255) if sum(acc) < 420 else (24, 16, 14, 255))
        out.append(im)
    return out


def vitrina_poster_ext(R):
    """Vitrina metálica exterior iluminada con cristal (área de póster 14x28 = 1:2 EXACTO, cero estiramiento!)."""
    posters = _cargar_posters_exteriores()
    cl_marco = R.tex("vitrina_ext_marco", l_acero(16, 16, 8340, (42, 46, 52)).imagen())
    cl_luz = R.tex("vitrina_ext_luz", T.Lienzo(8, 8, (255, 244, 206)).imagen())

    # pieza=0 (mitad inferior: 14x14 exacto) y pieza=1 (mitad superior: 14x14 exacto -> total 14x28 = 1:2!)
    cub_inf = [
        C([-7.8, 0.0, 5.4], [15.6, 16.0, 2.6], todas([[0, 0, 16, 16], "marco"])),
        C([-7.0, 2.0, 5.1], [14.0, 14.0, 0.4], caras(n=[[0, 0, 16, 16], "poster"])),
        # marco frontal sobresaliente limpio (sin tapar el póster 14x14!)
        C([-7.8, 0.0, 4.6], [15.6, 2.0, 1.0], todas([[0, 0, 16, 16], "marco"])),
        C([-7.8, 2.0, 4.6], [0.8, 14.0, 1.0], todas([[0, 0, 16, 16], "marco"])),
        C([7.0, 2.0, 4.6], [0.8, 14.0, 1.0], todas([[0, 0, 16, 16], "marco"])),
    ]
    cub_sup = [
        C([-7.8, 0.0, 5.4], [15.6, 16.0, 2.6], todas([[0, 0, 16, 16], "marco"])),
        C([-7.0, 0.0, 5.1], [14.0, 14.0, 0.4], caras(n=[[0, 0, 16, 16], "poster"])),
        # visera superior con tubo fluorescente iluminando el póster
        C([-7.9, 14.0, 3.8], [15.8, 1.8, 4.2], todas([[0, 0, 16, 16], "marco"])),
        C([-6.0, 13.8, 4.4], [12.0, 0.4, 1.0], todas([[0, 0, 8, 8], "luz"])),
        C([-7.8, 0.0, 4.6], [0.8, 14.0, 1.0], todas([[0, 0, 16, 16], "marco"])),
        C([7.0, 0.0, 4.6], [0.8, 14.0, 1.0], todas([[0, 0, 16, 16], "marco"])),
    ]
    R.geo("fnaf1_vitrina_poster_inf", geometria("geometry.fnaf1_vitrina_poster_inf", 16, 16, [hueso("v", cub_inf)]))
    R.geo("fnaf1_vitrina_poster_sup", geometria("geometry.fnaf1_vitrina_poster_sup", 16, 16, [hueso("v", cub_sup)]))

    perms = []
    cl_def = None
    for v, pim in enumerate(posters):
        top_im = pim.crop((0, 0, 128, 128))
        bot_im = pim.crop((0, 128, 128, 256))
        ct = R.tex(f"poster_ext_{v}_sup", top_im)
        cb = R.tex(f"poster_ext_{v}_inf", bot_im)
        if v == 0:
            cl_def = cb
        perms.append({
            "condition": f"q.block_state('fnaf1:var') == {v} && q.block_state('fnaf1:pieza') == 0",
            "components": {"minecraft:geometry": "geometry.fnaf1_vitrina_poster_inf",
                           "minecraft:material_instances": {"*": mat(cl_marco), "marco": mat(cl_marco),
                                                            "poster": mat(cb, fd=False, ao=False),
                                                            "luz": mat(cl_luz, fd=False, ao=False)}}})
        perms.append({
            "condition": f"q.block_state('fnaf1:var') == {v} && q.block_state('fnaf1:pieza') == 1",
            "components": {"minecraft:geometry": "geometry.fnaf1_vitrina_poster_sup",
                           "minecraft:material_instances": {"*": mat(cl_marco), "marco": mat(cl_marco),
                                                            "poster": mat(ct, fd=False, ao=False),
                                                            "luz": mat(cl_luz, fd=False, ao=False)},
                           "minecraft:light_emission": 9}})
    R.bloque("vitrina_poster_ext", bloque(
        "fnaf1:vitrina_poster_ext", "Vitrina Iluminada de Poster", "geometry.fnaf1_vitrina_poster_inf",
        {"*": mat(cl_marco), "marco": mat(cl_marco), "poster": mat(cl_def, fd=False, ao=False),
         "luz": mat(cl_luz, fd=False, ao=False)},
        coll=False, sel=_pared([-7.6, 0, 3.8], [15.2, 16, 4.2]), luz=6,
        estados={"fnaf1:var": [0, 1, 2, 3], "fnaf1:pieza": [0, 1]}, perms=perms, categoria="construction", seg=0.6))
    SONIDOS["fnaf1:vitrina_poster_ext"] = "glass"
    _registrar_nombre("fnaf1:vitrina_poster_ext", "Illuminated Outdoor Poster Case", "Vitrina Iluminada de Poster")


def letrero_blade_pizza(R):
    """Letrero vertical retro pixel-art de neón 'PIZZA' con rebanada pixelada y focos en bordes."""
    cl_met = R.tex("blade_metal", l_acero(16, 16, 8350, (34, 36, 44)).imagen())
    letras = [("A", "*"), ("Z", "Z"), ("P", "I")]
    cl_caras = []
    for idx, (a, b) in enumerate(letras):
        im = Image.new("RGBA", (64, 128), (18, 12, 26, 255))
        dr = ImageDraw.Draw(im)
        # Marco pixel-art con focos dorados a los lados
        dr.rectangle([2, 0, 61, 127], outline=(248, 198, 56, 255), width=3)
        dr.rectangle([7, 0, 56, 127], outline=(72, 232, 255, 255), width=2)
        for by in range(8, 128, 16):
            for bx in (4, 59):
                dr.rectangle([bx - 1, by - 1, bx + 1, by + 1], fill=(255, 244, 186, 255))
        # Letra superior pixel-art gruesa (scale=6 -> 30x42 px!)
        PX.px_text_center(im, a, 12, (255, 228, 196, 255), scale=6, gap=1,
                          shadow=(24, 8, 12, 255), glow=(255, 52, 54, 255))
        if b == "*":  # Rebanada pixel-art neón abajo de la A!
            for row in range(20):
                w2 = int(row * 0.9) + 1
                yy = 74 + row
                dr.rectangle([32 - w2, yy, 31 + w2, yy], fill=(248, 194, 48, 255))
                dr.point((32 - w2, yy), fill=(255, 240, 140, 255))
                dr.point((31 + w2, yy), fill=(255, 240, 140, 255))
            dr.rectangle([13, 94, 50, 99], fill=(224, 128, 36, 255))
            for px_, py_ in ((30, 82), (24, 89), (36, 88), (31, 91)):
                dr.rectangle([px_, py_, px_ + 3, py_ + 3], fill=(232, 42, 38, 255))
        else:
            PX.px_text_center(im, b, 70, (232, 255, 224, 255), scale=6, gap=1,
                              shadow=(8, 24, 14, 255), glow=(58, 244, 122, 255))
        cl_caras.append(R.tex(f"blade_pizza_{idx}", im))

    # Caja vertical delgada que sobresale hacia -Z (hacia afuera) perpendicular a la fachada!
    cub = [
        # soportes de acero empotrados al muro en +Z
        C([-1.2, 2.0, 2.0], [2.4, 2.0, 6.0], todas([[0, 0, 16, 16], "met"])),
        C([-1.2, 12.0, 2.0], [2.4, 2.0, 6.0], todas([[0, 0, 16, 16], "met"])),
        # gabinete del letrero con las letras visibles en ambas caras laterales (este y oeste!)
        C([-2.4, 0.0, -7.2], [4.8, 16.0, 9.8],
          caras(e=[[0, 0, 16, 16], "cara"], w=[[0, 0, 16, 16], "cara"],
                n=[[0, 0, 16, 16], "met"], s=[[0, 0, 16, 16], "met"],
                u=[[0, 0, 16, 16], "met"], d=[[0, 0, 16, 16], "met"])),
    ]
    R.geo("fnaf1_letrero_blade", geometria("geometry.fnaf1_letrero_blade", 16, 16, [hueso("b", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:pieza') == {i}",
              "components": {"minecraft:material_instances": {
                  "*": mat(cl_met), "met": mat(cl_met),
                  "cara": mat(cl_caras[i], fd=False, ao=False)}}} for i in range(3)]
    R.bloque("letrero_blade_pizza", bloque(
        "fnaf1:letrero_blade_pizza", "Letrero Vertical Neon PIZZA", "geometry.fnaf1_letrero_blade",
        {"*": mat(cl_met), "met": mat(cl_met), "cara": mat(cl_caras[2], fd=False, ao=False)},
        coll=False, sel={"origin": [-3, 0, -7.5], "size": [6, 16, 15.5]}, luz=12,
        estados={"fnaf1:pieza": [0, 1, 2]}, perms=perms, categoria="construction", seg=0.8))
    SONIDOS["fnaf1:letrero_blade_pizza"] = "metal"
    _registrar_nombre("fnaf1:letrero_blade_pizza", "Vertical Neon PIZZA Blade Sign", "Letrero Vertical Neon PIZZA")


# ─────────────────────────────────────────────────────────────────────────────
# 6. LUMINARIAS EXTERIORES (Faroles de pared cuello de ganso + Postes de estacionamiento)
# ─────────────────────────────────────────────────────────────────────────────

def luminarias_exterior(R):
    # A) Farol de pared estilo 1980s "gooseneck" (cuello de ganso + pantalla metálica roja/oscura)
    A = Atlas(32, 32)
    A.reg("met", 0, 0, 16, 16, l_acero(16, 16, 8360, (44, 46, 52)))
    A.reg("pant", 16, 0, 16, 16, l_plastico(16, 16, 8361, (142, 32, 30)))
    cl = R.tex("farol_pared", A.imagen())
    cl_on = R.tex("farol_foco_on", T.Lienzo(8, 8, (255, 232, 166)).imagen())
    cl_off = R.tex("farol_foco_off", T.Lienzo(8, 8, (112, 108, 100)).imagen())
    cub = [
        C([-2.2, 9.5, 6.8], [4.4, 4.4, 1.2], todas(A["met"])),             # rosetón en la pared
        C([-0.7, 11.2, 1.0], [1.4, 1.2, 6.0], todas(A["met"])),            # brazo horizontal
        C([-0.7, 8.6, 0.8], [1.4, 3.0, 1.2], todas(A["met"])),             # bajada cuello
        C([-3.4, 7.6, -1.8], [6.8, 1.6, 6.8], todas(A["pant"])),           # cono superior
        C([-4.8, 6.2, -3.2], [9.6, 1.6, 9.6], todas(A["pant"])),           # campana inferior
        C([-2.0, 5.2, -0.4], [4.0, 1.4, 4.0], todas([[0, 0, 32, 32], "foco"])),
    ]
    R.geo("fnaf1_farol_pared", geometria("geometry.fnaf1_farol_pared", 32, 32, [hueso("f", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:encendida') == {e}",
              "components": {"minecraft:material_instances": {
                  "*": mat(cl),
                  "foco": mat(cl_on if e else cl_off, fd=False if e else None, ao=False if e else None)},
                  "minecraft:light_emission": 13 if e else 0}} for e in (0, 1)]
    R.bloque("farol_pared", bloque(
        "fnaf1:farol_pared", "Farol Exterior Cuello de Ganso", "geometry.fnaf1_farol_pared",
        {"*": mat(cl), "foco": mat(cl_on, fd=False, ao=False)},
        coll=False, sel=_pared([-4.8, 5, -3.2], [9.6, 9, 11.2]), luz=13,
        estados={"fnaf1:encendida": [1, 0]}, perms=perms, categoria="construction", seg=0.5))
    SONIDOS["fnaf1:farol_pared"] = "metal"
    _registrar_nombre("fnaf1:farol_pared", "Gooseneck Exterior Wall Light", "Farol Exterior Cuello de Ganso")

    # B) Poste de luz comercial de estacionamiento (base concreto + mástil oscuro + luminaria doble 80s)
    A2 = Atlas(32, 32)
    A2.reg("conc", 0, 0, 16, 16, _cornisa_ext(8370, 0))
    A2.reg("poste", 16, 0, 16, 16, l_acero(16, 16, 8371, (48, 52, 58)))
    cl_p = R.tex("poste_luz_ext", A2.imagen())
    cl_lon = R.tex("poste_lente_on", T.Lienzo(8, 8, (255, 236, 178)).imagen())
    cl_loff = R.tex("poste_lente_off", T.Lienzo(8, 8, (132, 136, 142)).imagen())

    cub_base = [
        C([-4.2, 0.0, -4.2], [8.4, 9.0, 8.4], todas(A2["conc"])),
        C([-3.4, 9.0, -3.4], [6.8, 2.0, 6.8], todas(A2["conc"])),
        C([-1.8, 11.0, -1.8], [3.6, 5.0, 3.6], todas(A2["poste"])),
    ]
    cub_mastil = [C([-1.5, 0.0, -1.5], [3.0, 16.0, 3.0], todas(A2["poste"]))]
    cub_cabeza = [
        C([-1.5, 0.0, -1.5], [3.0, 10.5, 3.0], todas(A2["poste"])),
        # doble brazo horizontal estilo estacionamiento comercial 1980s
        C([-12.0, 9.2, -1.2], [24.0, 1.8, 2.4], todas(A2["poste"])),
        # dos carcasas "shoebox" modernas de los 80s
        C([-14.5, 8.2, -4.2], [7.2, 3.0, 8.4], todas(A2["poste"])),
        C([7.3, 8.2, -4.2], [7.2, 3.0, 8.4], todas(A2["poste"])),
        # lentes luminosos por debajo
        C([-13.7, 7.8, -3.4], [5.6, 0.5, 6.8], caras(d=[[0, 0, 32, 32], "lente"])),
        C([8.1, 7.8, -3.4], [5.6, 0.5, 6.8], caras(d=[[0, 0, 32, 32], "lente"])),
    ]
    R.geo("fnaf1_poste_base", geometria("geometry.fnaf1_poste_base", 32, 32, [hueso("p", cub_base)]))
    R.geo("fnaf1_poste_mastil", geometria("geometry.fnaf1_poste_mastil", 32, 32, [hueso("p", cub_mastil)]))
    R.geo("fnaf1_poste_cabeza", geometria("geometry.fnaf1_poste_cabeza", 32, 32, [hueso("p", cub_cabeza)]))
    geos = {0: "geometry.fnaf1_poste_base", 1: "geometry.fnaf1_poste_mastil", 2: "geometry.fnaf1_poste_cabeza"}
    perms = []
    for p in (0, 1, 2):
        for e in (0, 1):
            comps = {"minecraft:geometry": geos[p]}
            if p == 2:
                comps["minecraft:material_instances"] = {
                    "*": mat(cl_p),
                    "lente": mat(cl_lon if e else cl_loff, fd=False if e else None, ao=False if e else None),
                }
                comps["minecraft:light_emission"] = 15 if e else 0
                comps["minecraft:collision_box"] = False
            elif p == 0:
                comps["minecraft:collision_box"] = {"origin": [-4.2, 0, -4.2], "size": [8.4, 16, 8.4]}
            else:
                comps["minecraft:collision_box"] = {"origin": [-2, 0, -2], "size": [4, 16, 4]}
            perms.append({"condition": f"q.block_state('fnaf1:pieza') == {p} && q.block_state('fnaf1:encendida') == {e}",
                          "components": comps})
    R.bloque("poste_luz", bloque(
        "fnaf1:poste_luz", "Poste de Luz de Estacionamiento", geos[0],
        {"*": mat(cl_p), "lente": mat(cl_lon, fd=False, ao=False)},
        coll={"origin": [-4.2, 0, -4.2], "size": [8.4, 16, 8.4]},
        sel={"origin": [-4.2, 0, -4.2], "size": [8.4, 16, 8.4]},
        estados={"fnaf1:pieza": [0, 1, 2], "fnaf1:encendida": [1, 0]}, perms=perms, categoria="construction", seg=1.2))
    SONIDOS["fnaf1:poste_luz"] = "metal"
    _registrar_nombre("fnaf1:poste_luz", "Parking Lot Streetlight", "Poste de Luz de Estacionamiento")


# ─────────────────────────────────────────────────────────────────────────────
# 7. MOBILIARIO URBANO, ESTACIONAMIENTO, CALLEJÓN DE SERVICIO Y AZOTEA
# ─────────────────────────────────────────────────────────────────────────────

def mobiliario_y_servicio(R):
    # 1) Tope de concreto de estacionamiento (parking bumper)
    cl_conc = R.tex("tope_est_conc", _cornisa_ext(8400, 0).imagen())
    cl_amar = R.tex("tope_est_amar", l_plastico(8, 8, 8401, (220, 174, 42)).imagen())
    cub_tope = [
        C([-7.5, 0.0, -2.6], [15.0, 2.2, 5.2], todas([[0, 0, 16, 16], "conc"])),
        C([-7.2, 2.2, -2.0], [14.4, 1.4, 4.0], todas([[0, 0, 16, 16], "conc"])),
        C([-6.0, 2.4, -2.1], [2.4, 1.2, 4.2], todas([[0, 0, 8, 8], "amar"])),
        C([3.6, 2.4, -2.1], [2.4, 1.2, 4.2], todas([[0, 0, 8, 8], "amar"])),
    ]
    R.geo("fnaf1_tope_estacionamiento", geometria("geometry.fnaf1_tope_estacionamiento", 16, 16, [hueso("t", cub_tope)]))
    R.bloque("tope_estacionamiento", bloque(
        "fnaf1:tope_estacionamiento", "Tope de Estacionamiento", "geometry.fnaf1_tope_estacionamiento",
        {"*": mat(cl_conc), "conc": mat(cl_conc), "amar": mat(cl_amar)},
        coll={"origin": [-7.5, 0, -2.6], "size": [15, 3.6, 5.2]},
        sel={"origin": [-7.5, 0, -2.6], "size": [15, 4, 5.2]}, categoria="construction", seg=1.0))
    SONIDOS["fnaf1:tope_estacionamiento"] = "stone"
    _registrar_nombre("fnaf1:tope_estacionamiento", "Concrete Parking Bumper", "Tope de Estacionamiento")

    # 2) Jardinera de ladrillo + arbusto podado 3D (altura <=15.4 px para nunca tapar vitrinas/ventanas!)
    A = Atlas(64, 64)
    A.reg("lad", 0, 0, 32, 32, _ladrillo_ext(8410, 0))
    A.reg("borde", 32, 0, 16, 16, _cornisa_ext(8411, 0))
    hoja = T.Lienzo(32, 32, (42, 88, 38))
    hoja.mult(0.76 + 0.42 * T.fbm(32, 32, 8412, base=5, octavas=3))
    hoja.ruido(5.5, 8413)
    # pequeños brotes claros estilo seto podado
    rng_h = np.random.default_rng(8415)
    for _ in range(18):
        hoja.pix(int(rng_h.integers(1, 31)), int(rng_h.integers(1, 31)), (78, 134, 62), t=0.8)
    A.reg("hoja", 0, 32, 32, 32, hoja)
    A.reg("tierra", 32, 32, 16, 16, T.Lienzo(16, 16, (68, 48, 34)))
    cl_j = R.tex("jardinera_ext", A.imagen())
    cub_j = [
        C([-7.8, 0.0, -7.8], [15.6, 6.2, 15.6], todas(A["lad"])),
        C([-8.0, 6.2, -8.0], [16.0, 1.3, 16.0], todas(A["borde"])),
        C([-6.8, 7.3, -6.8], [13.6, 0.4, 13.6], caras(u=A["tierra"])),
        # seto podado compacto y limpio (tope en y=15.4 px, debajo de Y=2!)
        C([-6.6, 7.5, -6.6], [13.2, 6.4, 13.2], todas(A["hoja"])),
        C([-5.4, 13.6, -5.4], [10.8, 1.8, 10.8], todas(A["hoja"])),
        C([-7.1, 8.8, -5.2], [14.2, 4.2, 10.4], todas(A["hoja"])),
    ]
    R.geo("fnaf1_jardinera_ext", geometria("geometry.fnaf1_jardinera_ext", 64, 64, [hueso("j", cub_j)]))
    R.bloque("jardinera_ext", bloque(
        "fnaf1:jardinera_ext", "Jardinera Exterior con Arbusto", "geometry.fnaf1_jardinera_ext",
        {"*": mat(cl_j)}, coll={"origin": [-8, 0, -8], "size": [16, 16, 16]},
        sel={"origin": [-8, 0, -8], "size": [16, 16, 16]}, rotar=False, categoria="construction", seg=0.8))
    SONIDOS["fnaf1:jardinera_ext"] = "grass"
    _registrar_nombre("fnaf1:jardinera_ext", "Brick Planter & Shrub", "Jardinera Exterior con Arbusto")

    # 3) Tapete comercial de entrada ("WELCOME TO FREDDY'S")
    mat_im = Image.new("RGBA", (64, 64), (36, 32, 34, 255))
    dr = ImageDraw.Draw(mat_im)
    dr.rectangle([2, 2, 61, 61], fill=(56, 36, 36, 255), outline=(22, 20, 22, 255), width=3)
    dr.rectangle([6, 6, 57, 57], outline=(218, 168, 52, 255), width=2)
    for y in range(10, 54, 4):
        dr.line([(9, y), (54, y)], fill=(72, 44, 42, 255), width=1)
    cl_tap = R.tex("tapete_entrada", mat_im)
    cub_tap = [C([-8.0, 0.0, -6.8], [16.0, 0.35, 13.6], todas([[0, 0, 64, 64], "*"]))]
    R.geo("fnaf1_tapete_entrada", geometria("geometry.fnaf1_tapete_entrada", 64, 64, [hueso("m", cub_tap)]))
    R.bloque("tapete_entrada", bloque(
        "fnaf1:tapete_entrada", "Tapete de Entrada Fazbear", "geometry.fnaf1_tapete_entrada",
        {"*": mat(cl_tap)}, coll=False, sel={"origin": [-8, 0, -7], "size": [16, 1, 14]},
        categoria="construction", seg=0.2))
    SONIDOS["fnaf1:tapete_entrada"] = "cloth"
    _registrar_nombre("fnaf1:tapete_entrada", "Fazbear Welcome Mat", "Tapete de Entrada Fazbear")

    # 4) Mobiliario de banqueta: var=0 Basurero Fazbear con capucha | var=1 Hidrante rojo | var=2 Caja de periódico | var=3 Banca exterior
    A3 = Atlas(64, 64)
    A3.reg("rojo", 0, 0, 16, 16, l_plastico(16, 16, 8420, (168, 34, 30)))
    A3.reg("osc", 16, 0, 16, 16, l_acero(16, 16, 8421, (44, 46, 52)))
    A3.reg("mad", 32, 0, 16, 16, l_plastico(16, 16, 8422, (124, 78, 44)))
    A3.reg("cromo", 48, 0, 16, 16, l_cromo(16, 16, 8423))
    prensa = T.Lienzo(16, 16, (232, 224, 202))
    prensa.rect(1, 1, 14, 4, (168, 30, 28))
    for y in (6, 8, 10, 12):
        prensa.rect(2, y, 13, y, (68, 66, 62))
    A3.reg("prensa", 0, 16, 16, 16, prensa)
    A3.reg("crema", 16, 16, 16, 16, l_plastico(16, 16, 8424, (226, 212, 182)))
    A3.reg("amar", 32, 16, 16, 16, l_plastico(16, 16, 8425, (232, 182, 34)))
    cl_mob = R.tex("mobiliario_ext", A3.imagen())

    # var=0: Basurero comercial Fazbear rojo/negro con capucha
    c_bas = [
        C([-5.0, 0.0, -5.0], [10.0, 13.0, 10.0], todas(A3["rojo"])),
        C([-5.4, 0.0, -5.4], [10.8, 1.5, 10.8], todas(A3["osc"])),
        C([-5.4, 13.0, -5.4], [10.8, 1.4, 10.8], todas(A3["osc"])),
        C([-4.8, 14.4, -4.8], [9.6, 5.2, 9.6], todas(A3["osc"])),
        C([-3.6, 15.0, -5.1], [7.2, 3.6, 0.6], todas(A3["crema"])),  # boca basurero
    ]
    # var=1: Hidrante rojo clásico de hierro fundido
    c_hid = [
        C([-3.2, 0.0, -3.2], [6.4, 2.0, 6.4], todas(A3["rojo"])),
        C([-2.5, 2.0, -2.5], [5.0, 9.2, 5.0], todas(A3["rojo"])),
        C([-3.2, 11.0, -3.2], [6.4, 1.4, 6.4], todas(A3["rojo"])),
        C([-2.2, 12.4, -2.2], [4.4, 1.8, 4.4], todas(A3["rojo"])),
        C([-0.9, 14.2, -0.9], [1.8, 1.2, 1.8], todas(A3["cromo"])),
        C([-4.2, 6.8, -1.2], [8.4, 2.4, 2.4], todas(A3["cromo"])),  # boquillas laterales
        C([-1.3, 6.4, -3.6], [2.6, 2.6, 1.4], todas(A3["cromo"])),  # boquilla frontal
    ]
    # var=2: Caja dispensadora de periódico "FAZBEAR GAZETTE"
    c_pre = [
        C([-4.4, 0.0, -4.4], [8.8, 5.0, 8.8], todas(A3["osc"])),
        C([-5.0, 5.0, -4.8], [10.0, 12.5, 9.6], todas(A3["rojo"])),
        C([-3.8, 9.2, -5.1], [7.6, 6.8, 0.5], caras(n=A3["prensa"])),
        C([-2.6, 16.0, -5.2], [5.2, 1.0, 0.8], todas(A3["cromo"])),  # manija
    ]
    # var=3: Banca de madera y hierro fundido (1 bloque, modulable en par!)
    c_ban = [
        C([-7.5, 0.0, -4.6], [1.6, 7.0, 9.2], todas(A3["osc"])),
        C([5.9, 0.0, -4.6], [1.6, 7.0, 9.2], todas(A3["osc"])),
        C([-8.0, 6.8, -5.2], [16.0, 1.3, 4.2], todas(A3["mad"])),
        C([-8.0, 6.8, -0.4], [16.0, 1.3, 4.2], todas(A3["mad"])),
        C([-7.5, 7.0, 3.6], [1.4, 8.4, 1.4], todas(A3["osc"]), rot=[-12, 0, 0], piv=[0, 7.0, 3.6]),
        C([6.1, 7.0, 3.6], [1.4, 8.4, 1.4], todas(A3["osc"]), rot=[-12, 0, 0], piv=[0, 7.0, 3.6]),
        C([-8.0, 9.8, 3.8], [16.0, 2.0, 1.2], todas(A3["mad"]), rot=[-12, 0, 0], piv=[0, 9.8, 3.8]),
        C([-8.0, 12.6, 4.4], [16.0, 2.0, 1.2], todas(A3["mad"]), rot=[-12, 0, 0], piv=[0, 12.6, 4.4]),
    ]
    # var=4: Bolardo industrial amarillo de seguridad (para puerta de servicio y contenedores)
    c_bol = [
        C([-2.6, 0.0, -2.6], [5.2, 1.4, 5.2], todas(A3["osc"])),
        C([-2.0, 1.4, -2.0], [4.0, 12.0, 4.0], todas(A3["amar"])),
        C([-2.1, 10.6, -2.1], [4.2, 1.4, 4.2], todas(A3["osc"])),
        C([-1.8, 13.4, -1.8], [3.6, 1.2, 3.6], todas(A3["amar"])),
    ]
    for nm, cb in (("basurero", c_bas), ("hidrante", c_hid), ("prensa", c_pre), ("banca", c_ban), ("bolardo", c_bol)):
        R.geo(f"fnaf1_mob_{nm}", geometria(f"geometry.fnaf1_mob_{nm}", 64, 64, [hueso("m", cb)]))
    geos_m = {0: "geometry.fnaf1_mob_basurero", 1: "geometry.fnaf1_mob_hidrante",
              2: "geometry.fnaf1_mob_prensa", 3: "geometry.fnaf1_mob_banca", 4: "geometry.fnaf1_mob_bolardo"}
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}", "components": {"minecraft:geometry": g}}
             for v, g in geos_m.items()]
    R.bloque("mobiliario_ext", bloque(
        "fnaf1:mobiliario_ext", "Mobiliario Exterior Fazbear", geos_m[0], {"*": mat(cl_mob)},
        coll={"origin": [-6, 0, -6], "size": [12, 15, 12]},
        sel={"origin": [-7, 0, -6], "size": [14, 16, 12]},
        estados={"fnaf1:var": [0, 1, 2, 3, 4]}, perms=perms, categoria="construction", seg=0.8))
    SONIDOS["fnaf1:mobiliario_ext"] = "metal"
    _registrar_nombre("fnaf1:mobiliario_ext", "Fazbear Street Furniture", "Mobiliario Exterior Fazbear")

    # 5) Contenedor comercial de basura 3D (verde oscuro acanalado + tapa negra bisagrada + bolsas)
    A4 = Atlas(64, 64)
    verde = l_acero(32, 32, 8430, (44, 88, 52))
    for y in (6, 14, 22):
        verde.rect(0, y, 31, y + 1, (32, 66, 38))
        verde.rect(0, y + 2, 31, y + 2, (58, 108, 66))
    verde.manchas(8431, 4, (78, 52, 32), 0.30, radio=(3, 6))  # óxido realista
    A4.reg("verde", 0, 0, 32, 32, verde)
    A4.reg("tapa", 32, 0, 32, 32, l_plastico(32, 32, 8432, (26, 28, 32)))
    A4.reg("bolsa", 0, 32, 16, 16, l_plastico(16, 16, 8433, (22, 24, 28)))
    A4.reg("caja", 16, 32, 16, 16, l_plastico(16, 16, 8434, (176, 142, 96)))
    cl_cont = R.tex("contenedor_ext", A4.imagen())
    # var=0: contenedor cerrado | var=1: contenedor semiabierto con bolsas adentro | var=2: bolsas y cajas al lado
    c_c0 = [
        C([-8.0, 0.8, -7.8], [16.0, 15.2, 15.6], todas(A4["verde"])),
        C([-7.2, 0.0, -7.2], [2.4, 1.0, 2.4], todas(A4["tapa"])),
        C([4.8, 0.0, -7.2], [2.4, 1.0, 2.4], todas(A4["tapa"])),
        C([-8.2, 15.8, -8.0], [16.4, 1.8, 16.0], todas(A4["tapa"]), rot=[6, 0, 0], piv=[0, 15.8, 7.6]),
        C([-8.0, 11.4, -8.3], [16.0, 1.8, 0.7], todas(A4["verde"])),  # refuerzo lateral
    ]
    c_c1 = c_c0[:-2] + [
        C([-6.0, 14.5, -5.0], [6.5, 4.2, 6.0], todas(A4["bolsa"])),
        C([0.5, 14.2, -3.5], [5.8, 3.8, 5.5], todas(A4["bolsa"])),
        C([-8.2, 16.0, -7.8], [16.4, 1.8, 15.8], todas(A4["tapa"]), rot=[28, 0, 0], piv=[0, 16.0, 7.6]),
    ]
    c_c2 = [
        C([-6.0, 0.0, -5.0], [7.2, 6.4, 6.8], todas(A4["bolsa"])),
        C([1.0, 0.0, -2.5], [6.2, 5.2, 6.0], todas(A4["bolsa"])),
        C([-5.5, 0.0, 2.4], [11.0, 1.8, 5.0], todas(A4["caja"])),
        C([-4.2, 1.8, 2.6], [10.0, 1.8, 4.8], todas(A4["caja"]), rot=[0, 8, 0], piv=[0, 1.8, 5.0]),
    ]
    R.geo("fnaf1_contenedor_0", geometria("geometry.fnaf1_contenedor_0", 64, 64, [hueso("c", c_c0)]))
    R.geo("fnaf1_contenedor_1", geometria("geometry.fnaf1_contenedor_1", 64, 64, [hueso("c", c_c1)]))
    R.geo("fnaf1_contenedor_2", geometria("geometry.fnaf1_contenedor_2", 64, 64, [hueso("c", c_c2)]))
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:geometry": f"geometry.fnaf1_contenedor_{v}",
                             "minecraft:collision_box": (False if v == 2 else True)}} for v in range(3)]
    R.bloque("contenedor_ext", bloque(
        "fnaf1:contenedor_ext", "Contenedor Comercial de Basura", "geometry.fnaf1_contenedor_0",
        {"*": mat(cl_cont)}, coll=True, estados={"fnaf1:var": [0, 1, 2]}, perms=perms, categoria="construction", seg=1.2))
    SONIDOS["fnaf1:contenedor_ext"] = "metal"
    _registrar_nombre("fnaf1:contenedor_ext", "Commercial Dumpster", "Contenedor Comercial de Basura")

    # 6) Detalles industriales de pared trasera/servicio: var=0 Medidor eléctrico + tubos | var=1 Rejilla extractor | var=2 Bajante agua pluvial | var=3 Puerta acero servicio
    A5 = Atlas(64, 64)
    A5.reg("acero", 0, 0, 16, 16, l_acero(16, 16, 8440, (98, 102, 108)))
    A5.reg("osc", 16, 0, 16, 16, l_acero(16, 16, 8441, (54, 58, 64)))
    rej = l_acero(16, 16, 8442, (88, 92, 98))
    for y in range(2, 15, 2):
        rej.rect(1, y, 14, y, (30, 32, 36))
    A5.reg("rej", 32, 0, 16, 16, rej)
    med = l_acero(16, 16, 8443, (110, 114, 118))
    med.elipse(7.5, 6.5, 4.2, 4.2, (186, 212, 220))
    med.rect(5, 6, 10, 7, (36, 38, 42))
    A5.reg("med", 48, 0, 16, 16, med)
    emp = T.Lienzo(32, 16, (176, 30, 28))
    emp.rect(1, 1, 30, 14, (236, 234, 228))
    emp.rect(2, 2, 29, 7, (176, 30, 28))
    emp.texto("STAFF", 5, 2, (250, 250, 246))
    emp.texto("ONLY", 7, 9, (40, 38, 38))
    A5.reg("emp", 0, 16, 32, 16, emp)
    cl_srv = R.tex("servicio_pared", A5.imagen())

    c_s0 = [  # medidor eléctrico + conduit vertical
        C([-4.5, 3.0, 4.6], [9.0, 10.0, 3.4], caras(n=A5["med"], s=A5["acero"], e=A5["acero"], w=A5["acero"], u=A5["acero"], d=A5["acero"])),
        C([-1.0, 0.0, 6.4], [1.4, 16.0, 1.4], todas(A5["osc"])),
        C([1.8, 0.0, 6.6], [1.0, 16.0, 1.0], todas(A5["osc"])),
    ]
    c_s1 = [  # rejilla extractora metálica con visera
        C([-6.5, 2.0, 5.8], [13.0, 12.0, 2.2], caras(n=A5["rej"], s=A5["acero"], e=A5["acero"], w=A5["acero"], u=A5["acero"], d=A5["acero"])),
        C([-7.0, 13.4, 4.4], [14.0, 1.2, 3.6], todas(A5["osc"])),
    ]
    c_s2 = [  # bajante vertical de lluvia con abrazaderas
        C([-1.6, 0.0, 5.4], [3.2, 16.0, 2.6], todas(A5["osc"])),
        C([-2.2, 3.0, 5.2], [4.4, 1.0, 2.8], todas(A5["acero"])),
        C([-2.2, 12.0, 5.2], [4.4, 1.0, 2.8], todas(A5["acero"])),
    ]
    c_s3 = [  # puerta de servicio metálica "STAFF ONLY" (mitad superior)
        C([-7.6, 0.0, 6.2], [15.2, 16.0, 1.8], todas(A5["osc"])),
        C([-6.4, 0.0, 5.8], [12.8, 15.0, 0.6], todas(A5["acero"])),
        C([-4.8, 6.4, 5.4], [9.6, 4.8, 0.5], caras(n=A5["emp"])),
        C([-5.0, 12.2, 5.5], [10.0, 2.2, 0.5], todas(A5["rej"])),  # mirilla de seguridad
    ]
    c_s4 = [  # puerta de servicio metálica (mitad inferior con rodapié y manija de palanca)
        C([-7.6, 0.0, 6.2], [15.2, 16.0, 1.8], todas(A5["osc"])),
        C([-6.4, 0.8, 5.8], [12.8, 15.2, 0.6], todas(A5["acero"])),
        C([-6.0, 0.8, 5.5], [12.0, 4.2, 0.4], todas(A5["osc"])),   # rodapié de acero
        C([3.6, 13.0, 4.9], [2.2, 1.0, 1.1], todas(A5["osc"])),    # manija de palanca
    ]
    for i, cb in enumerate((c_s0, c_s1, c_s2, c_s3, c_s4)):
        R.geo(f"fnaf1_servicio_{i}", geometria(f"geometry.fnaf1_servicio_{i}", 64, 64, [hueso("s", cb)]))
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:geometry": f"geometry.fnaf1_servicio_{v}"}} for v in range(5)]
    R.bloque("servicio_pared", bloque(
        "fnaf1:servicio_pared", "Equipo Industrial de Fachada", "geometry.fnaf1_servicio_0",
        {"*": mat(cl_srv)}, coll=False, sel=_pared([-7.5, 0, 4.4], [15, 16, 3.6]),
        estados={"fnaf1:var": [0, 1, 2, 3, 4]}, perms=perms, categoria="construction", seg=0.8))
    SONIDOS["fnaf1:servicio_pared"] = "metal"
    _registrar_nombre("fnaf1:servicio_pared", "Exterior Utility Hardware", "Equipo Industrial de Fachada")

    # 7) Unidad industrial HVAC / Aire acondicionado de azotea + ducto + campana extractora + escotilla + membrana azotea
    A6 = Atlas(64, 64)
    A6.reg("chapa", 0, 0, 32, 32, l_acero(32, 32, 8450, (132, 136, 140)))
    A6.reg("rej", 32, 0, 32, 32, rej)
    fan = l_acero(32, 32, 8451, (64, 68, 72))
    fan.elipse(15.5, 15.5, 12.5, 12.5, (28, 30, 34))
    for ang in range(0, 360, 60):
        r = math.radians(ang)
        fan.linea(15.5, 15.5, 15.5 + 11 * math.cos(r), 15.5 + 11 * math.sin(r), (98, 102, 108), t=0.95)
    A6.reg("fan", 0, 32, 32, 32, fan)
    A6.reg("osc", 32, 32, 32, 32, l_acero(32, 32, 8452, (62, 66, 72)))
    cl_ac = R.tex("unidad_ac", A6.imagen())
    c_ac = [
        C([-7.6, 1.5, -7.6], [15.2, 14.5, 15.2],
          caras(u=A6["fan"], d=A6["chapa"], n=A6["rej"], s=A6["chapa"], e=A6["rej"], w=A6["chapa"])),
        C([-8.0, 0.0, -8.0], [16.0, 1.6, 2.4], todas(A6["osc"])),
        C([-8.0, 0.0, 5.6], [16.0, 1.6, 2.4], todas(A6["osc"])),
        C([-7.8, 15.6, -7.8], [15.6, 1.0, 15.6], todas(A6["osc"])),
    ]
    c_duc = [
        C([-5.2, 2.0, -8.0], [10.4, 7.6, 16.0], todas(A6["chapa"])),
        C([-5.6, 1.6, -1.0], [11.2, 8.4, 2.0], todas(A6["osc"])),
    ]
    c_chim = [  # campana extractora de cocina estilo hongo galvanizado
        C([-4.2, 0.0, -4.2], [8.4, 11.0, 8.4], todas(A6["chapa"])),
        C([-6.8, 11.0, -6.8], [13.6, 5.4, 13.6], caras(u=A6["chapa"], d=A6["osc"], n=A6["rej"], s=A6["rej"], e=A6["rej"], w=A6["rej"])),
        C([-7.4, 16.2, -7.4], [14.8, 1.8, 14.8], todas(A6["osc"])),
    ]
    c_esc = [   # escotilla de acceso a la azotea
        C([-7.5, 0.0, -7.5], [15.0, 6.0, 15.0], todas(A6["osc"])),
        C([-8.0, 6.0, -8.0], [16.0, 1.8, 16.0], todas(A6["chapa"])),
    ]
    for i, cb in enumerate((c_ac, c_duc, c_chim, c_esc)):
        R.geo(f"fnaf1_unidad_ac_{i}", geometria(f"geometry.fnaf1_unidad_ac_{i}", 64, 64, [hueso("a", cb)]))
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:geometry": f"geometry.fnaf1_unidad_ac_{v}"}} for v in range(4)]
    R.bloque("unidad_ac", bloque(
        "fnaf1:unidad_ac", "Unidad de Aire Acondicionado", "geometry.fnaf1_unidad_ac_0",
        {"*": mat(cl_ac)}, coll=True, estados={"fnaf1:var": [0, 1, 2, 3]}, perms=perms, categoria="construction", seg=1.2))
    SONIDOS["fnaf1:unidad_ac"] = "metal"
    _registrar_nombre("fnaf1:unidad_ac", "Rooftop HVAC Unit", "Unidad de Aire Acondicionado")

    # Membrana comercial de grava/alquitrán para la azotea (adiós concrete liso!)
    cl_az = []
    for v in range(2):
        tz = T.Lienzo(32, 32, (98, 98, 96))
        tz.mult(0.88 + 0.24 * T.fbm(32, 32, 8456 + v, base=4, octavas=4))
        tz.ruido(4.5, 8458 + v)
        tz.rect(0, 0, 31, 1, (68, 68, 70))  # junta de membrana asfáltica
        if v == 1:
            tz.manchas(8459, 3, (64, 66, 62), 0.25, radio=(4, 7))
        cl_az.append(R.tex(f"techo_azotea_{v}", tz.imagen()))
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(k)}}} for v, k in enumerate(cl_az)]
    R.bloque("techo_azotea", bloque(
        "fnaf1:techo_azotea", "Azotea Comercial de Grava", "minecraft:geometry.full_block",
        {"*": mat(cl_az[0])}, coll=True, damp=15, rotar=False,
        estados={"fnaf1:var": [0, 1]}, perms=perms, categoria="construction", seg=1.5))
    SONIDOS["fnaf1:techo_azotea"] = "stone"
    _registrar_nombre("fnaf1:techo_azotea", "Commercial Gravel Roof", "Azotea Comercial de Grava")

    # 8) Tótem / Monumento vial pixel-art con rieles de letras intercambiables + focos + cabecera neón!
    tot_im = Image.new("RGBA", (256, 256), (24, 16, 36, 255))
    dr = ImageDraw.Draw(tot_im)
    # Borde metálico rojo + focos dorados pixel-art
    dr.rectangle([0, 0, 255, 255], fill=(168, 28, 30, 255))
    dr.rectangle([8, 8, 247, 247], fill=(240, 232, 210, 255), outline=(28, 22, 32, 255), width=3)
    for k in range(12, 248, 16):
        dr.rectangle([k - 2, 2, k + 2, 6], fill=(255, 226, 92, 255))
        dr.rectangle([k - 2, 249, k + 2, 253], fill=(255, 226, 92, 255))
    # Cabecera oscura neón "FREDDY'S / PIZZA" con ajedrezado abajo
    dr.rectangle([12, 12, 243, 114], fill=(20, 14, 34, 255), outline=(248, 198, 56, 255), width=4)
    PX.px_text_center(tot_im, "FREDDY'S", 24, (255, 222, 188, 255), scale=4, gap=1,
                      shadow=(26, 8, 12, 255), glow=(255, 52, 48, 255))
    PX.px_text_center(tot_im, "PIZZA", 66, (224, 255, 216, 255), scale=5, gap=1,
                      shadow=(8, 28, 14, 255), glow=(56, 244, 122, 255))
    # Franja ajedrezada separadora
    for c in range(29):
        col = (242, 236, 220, 255) if c % 2 == 0 else (20, 18, 24, 255)
        dr.rectangle([12 + c * 8, 116, 19 + c * 8, 124], fill=col)
    # Rieles de tablero intercambiable retro 1980s (trazo bold nítido incluso en ángulo oblicuo!)
    for ry in (154, 186, 218):
        dr.line([(16, ry), (239, ry)], fill=(186, 178, 160, 255), width=2)
    PX.px_text_center(tot_im, "WHERE FANTASY", 132, (28, 24, 32, 255), scale=2, gap=1, bold=True)
    PX.px_text_center(tot_im, "& FUN COME", 164, (176, 28, 28, 255), scale=2, gap=1, bold=True)
    PX.px_text_center(tot_im, "TO LIFE! 1987", 196, (28, 24, 32, 255), scale=2, gap=1, bold=True)
    PX.px_text_center(tot_im, "ARCADE · PIZZA", 226, (26, 86, 152, 255), scale=2, gap=1, bold=True)
    cl_tot_m = R.tex("totem_marco", l_acero(16, 16, 8371, (48, 52, 58)).imagen())
    # Reverso del tótem en acero gris texturizado igual al diseño de las patas (`poste_luz`) con bisel metálico sutil
    atras_lz = l_acero(32, 32, 8371, (48, 52, 58))
    atras_lz.bisel(0, 0, 31, 31, 1.10, 0.78)
    cl_tot_atras = R.tex("totem_atras_metal", atras_lz.imagen())
    cl_tot = [
        R.tex("totem_0", tot_im.crop((0, 0, 128, 128))),
        R.tex("totem_1", tot_im.crop((128, 0, 256, 128))),
        R.tex("totem_2", tot_im.crop((0, 128, 128, 256))),
        R.tex("totem_3", tot_im.crop((128, 128, 256, 256))),
    ]
    c_tot = [
        C([-8.0, 0.0, -3.5], [16.0, 16.0, 7.0],
          caras(n=[[0, 0, 16, 16], "cara"], s=[[0, 0, 16, 16], "atras"],
                e=[[0, 0, 16, 16], "met"], w=[[0, 0, 16, 16], "met"],
                u=[[0, 0, 16, 16], "met"], d=[[0, 0, 16, 16], "met"])),
    ]
    R.geo("fnaf1_totem_entrada", geometria("geometry.fnaf1_totem_entrada", 16, 16, [hueso("t", c_tot)]))
    perms = [{"condition": f"q.block_state('fnaf1:pieza') == {i}",
              "components": {"minecraft:material_instances": {
                  "*": mat(cl_tot_m), "met": mat(cl_tot_m), "atras": mat(cl_tot_atras),
                  "cara": mat(cl_tot[i], fd=False, ao=False)}}} for i in range(4)]
    R.bloque("totem_entrada", bloque(
        "fnaf1:totem_entrada", "Anuncio de Estacionamiento Fazbear", "geometry.fnaf1_totem_entrada",
        {"*": mat(cl_tot_m), "met": mat(cl_tot_m), "atras": mat(cl_tot_atras),
         "cara": mat(cl_tot[0], fd=False, ao=False)},
        coll={"origin": [-8, 0, -3.5], "size": [16, 16, 7]},
        sel={"origin": [-8, 0, -4], "size": [16, 16, 8]}, luz=11,
        estados={"fnaf1:pieza": [0, 1, 2, 3]}, perms=perms, categoria="construction", seg=1.0))
    SONIDOS["fnaf1:totem_entrada"] = "metal"
    _registrar_nombre("fnaf1:totem_entrada", "Roadside Pylon Sign", "Anuncio de Estacionamiento Fazbear")


# ─────────────────────────────────────────────────────────────────────────────
# 8. PUERTA DOBLE COMERCIAL ANIMADA DE ENTRADA (`fnaf1:puerta_entrada` + `fnaf1:tope_entrada`)
# ─────────────────────────────────────────────────────────────────────────────

def puerta_entrada_animada(R):
    """
    Puerta doble comercial de vidrio y aluminio anodizado (2 bloques ancho x 3 bloques alto).
    - Marco fijo comercial SIN traslapes coplanares (cero Z-fighting) + tragaluz con placa sólida 3D
      'FAZBEAR'S' legible de frente y desde el interior + cierra-puertas hidráulicos.
    - Dos hojas 3D independientes (`hoja_izq` y `hoja_der`) con largueros, travesaños y rodapié
      sólidos de aluminio, vidrio plano único (cero doble imagen/ghosting con entity_alphatest),
      calcomanía sólida de Freddy, plaquita 'PUSH', cerradura en el borde central de cada hoja,
      manijas verticales exteriores de latón y barras antipánico interiores.
    - Abre 86° hacia afuera (cero colisión con jambas ni columnas del pórtico) con hitbox compacto
      (0.86 x 2.25) para poder abrir/cerrar incluso pegado al vidrio.
    """
    # Atlas HD 256x256 (entity_alphatest) con regiones limpias y separadas para evitar ghosting
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    alu = (58, 64, 72, 255)
    alu_l = (122, 130, 142, 255)
    alu_d = (34, 38, 44, 255)

    # 1) Vidrio superior (0..64 x 0..80): transparente con reflejos diagonales nítidos (1 solo plano!)
    for d in range(3):
        dr.line([(6 + d, 10), (24 + d, 28)], fill=(214, 238, 252, 255))
        dr.line([(14 + d, 8), (22 + d, 16)], fill=(242, 250, 255, 255))
        dr.line([(40 + d, 58), (54 + d, 72)], fill=(204, 230, 248, 255))

    # 2) Vidrio inferior (0..64 x 80..128): transparente con reflejo diagonal inferior
    for d in range(3):
        dr.line([(36 + d, 88), (56 + d, 108)], fill=(208, 232, 248, 255))
        dr.line([(10 + d, 112), (22 + d, 124)], fill=(224, 244, 255, 255))

    # 3) Espacio libre (sin calcomanía de Freddy en el cristal de la puerta)

    # 4) Rodapié metálico cepillado con remaches (0..96 x 192..256)
    dr.rectangle([0, 192, 95, 255], fill=(78, 84, 92, 255))
    for yy in range(198, 252, 4):
        dr.line([(4, yy), (91, yy)], fill=(90, 96, 104, 255))
    dr.rectangle([0, 192, 95, 194], fill=alu_l)
    dr.rectangle([0, 253, 95, 255], fill=alu_d)
    dr.rectangle([0, 192, 95, 255], outline=alu_d, width=2)
    for rx, ry in ((6, 198), (47, 198), (87, 198), (6, 248), (47, 248), (87, 248)):
        dr.rectangle([rx, ry, rx + 2, ry + 2], fill=(148, 156, 168, 255))
        dr.point((rx + 2, ry + 2), fill=(26, 28, 34, 255))

    # 5) Aluminio anodizado del marco y largueros (96..160 x 0..64)
    dr.rectangle([96, 0, 159, 63], fill=(48, 52, 60, 255))
    for y in range(0, 64, 6):
        dr.line([(96, y), (159, y)], fill=(60, 66, 74, 255))
    dr.rectangle([96, 0, 159, 63], outline=(32, 36, 42, 255), width=2)

    # 6) Latón / cromo de manijas, barras antipánico y umbral (160..224 x 0..64)
    dr.rectangle([160, 0, 223, 63], fill=(216, 186, 104, 255))
    dr.rectangle([160, 0, 223, 16], fill=(248, 230, 164, 255))
    dr.rectangle([160, 48, 223, 63], fill=(150, 122, 58, 255))

    # 7) Plaquita metálica "PUSH" para el travesaño medio de la hoja (224..256? mejor 96..160 x 192..224!)
    dr.rectangle([96, 192, 159, 223], fill=alu)
    dr.rectangle([104, 198, 151, 217], fill=(228, 230, 234, 255), outline=(34, 38, 44, 255), width=2)
    PX.px_text_center(im, "PUSH", 204, (176, 26, 28, 255), scale=1, gap=1, x0=104, x1=151, bold=True)

    # 8) Plaquita interior limpia del travesaño medio + cerradura de latón (160..224 x 192..224 y 224..256 x 0..32)
    dr.rectangle([160, 192, 223, 223], fill=alu)
    dr.rectangle([160, 192, 223, 194], fill=alu_l)
    dr.rectangle([224, 0, 255, 31], fill=alu)
    dr.ellipse([232, 8, 247, 23], fill=(214, 184, 98, 255), outline=(34, 30, 20, 255), width=2)
    dr.line([(240, 12), (240, 20)], fill=(20, 20, 24, 255), width=2)

    # 9) Placa sólida del tragaluz "FAZBEAR'S" (96..255 x 64..127, 100% OPACA — cero texto espejo atrás!)
    dr.rectangle([96, 64, 255, 127], fill=(22, 14, 34, 255))
    dr.rectangle([96, 64, 255, 127], outline=(248, 202, 62, 255), width=4)
    dr.rectangle([101, 69, 250, 122], outline=(112, 34, 48, 255), width=1)
    PX.px_text_center(im, "FAZBEAR'S", 84, (255, 224, 92, 255), scale=2, gap=1,
                      shadow=(10, 6, 18, 255), x0=102, x1=249, bold=True)
    for sx in (110, 241):
        dr.rectangle([sx - 3, 94, sx + 3, 96], fill=(96, 246, 164, 255))
        dr.rectangle([sx - 1, 92, sx + 1, 98], fill=(96, 246, 164, 255))

    # 10) Cierra-puertas hidráulico gris oscuro (96..160 x 128..192)
    dr.rectangle([96, 128, 159, 191], fill=(82, 86, 94, 255), outline=(42, 44, 50, 255), width=2)
    dr.rectangle([100, 132, 155, 144], fill=(116, 120, 128, 255))

    tex = "textures/fnaf1/entity/puerta_entrada"
    R.png[tex + ".png"] = im

    uv_vid_hi = (0, 0, 64, 80)
    uv_vid_lo = (0, 80, 64, 48)
    uv_med = (0, 128, 64, 64)
    uv_rod = (0, 192, 96, 64)
    uv_mar = (96, 0, 64, 64)
    uv_cro = (160, 0, 64, 64)
    uv_push = (96, 192, 64, 32)
    uv_tr_in = (160, 192, 64, 32)
    uv_cerr = (224, 0, 32, 32)
    uv_tra = (96, 64, 160, 64)
    uv_hid = (96, 128, 64, 64)

    # Marco fijo 2 bloques ancho (-16..+16) x 3 bloques alto (0..48) SIN caras coplanares (cero Z-fighting!)
    cub_marco = [
        C([-16.0, 0.0, -2.4], [32.0, 0.5, 4.8], todas(uv_cro)),      # umbral de aluminio al piso (0..0.5)
        C([-16.0, 0.5, -2.2], [1.4, 45.9, 4.4], todas(uv_mar)),      # jamba izq (0.5..46.4)
        C([14.6, 0.5, -2.2], [1.4, 45.9, 4.4], todas(uv_mar)),       # jamba der (0.5..46.4)
        C([-16.0, 46.4, -2.4], [32.0, 1.6, 4.8], todas(uv_mar)),     # dintel superior (46.4..48.0)
        C([-14.6, 34.4, -2.2], [29.2, 1.4, 4.4], todas(uv_mar)),     # travesaño del tragaluz entre jambas
        # Soportes metálicos verticales sosteniendo la placa del tragaluz dentro del vidrio abierto
        C([-11.6, 35.8, -0.4], [0.8, 10.6, 0.8], todas(uv_mar)),
        C([10.8, 35.8, -0.4], [0.8, 10.6, 0.8], todas(uv_mar)),
        # Placa opaca 3D "FAZBEAR'S" centrada en el tragaluz (cara N afuera, cara S adentro -> cero transparencia atrás!)
        C([-12.4, 37.2, -0.5], [24.8, 7.8, 1.0],
          caras(n=uv_tra, s=uv_tra, e=uv_mar, w=uv_mar, u=uv_mar, d=uv_mar)),
        # Dos cajas hidráulicas cierra-puertas pegadas bajo el travesaño superior (lado interior +Z)
        C([-13.2, 33.4, 0.4], [3.6, 1.0, 1.1], todas(uv_hid)),
        C([9.6, 33.4, 0.4], [3.6, 1.0, 1.1], todas(uv_hid)),
    ]

    def _construir_hoja(x0, lado):
        """Hoja comercial 3D con marco sólido real de aluminio, vidrio plano único (sin doble-visión)
        y calcomanía sólida de Freddy. lado='izq' -> borde central a la derecha (x0+14.4);
        lado='der' -> borde central a la izquierda (x0)."""
        x_in_0 = x0 + 1.5
        x_in_1 = x0 + 12.9
        w_in = 11.4
        # Posición de manija exterior, cerradura y soportes según lado
        x_man = (x0 + 12.0) if lado == "izq" else (x0 + 1.5)
        x_cer = (x0 + 13.0) if lado == "izq" else (x0 + 0.2)
        x_bar = (x0 + 1.4) if lado == "izq" else (x0 + 1.4)
        return [
            # Largueros verticales sólidos de aluminio (izq y der)
            C([x0, 0.5, -0.8], [1.5, 33.8, 1.6], todas(uv_mar)),
            C([x_in_1, 0.5, -0.8], [1.5, 33.8, 1.6], todas(uv_mar)),
            # Cabezal superior sólido de aluminio
            C([x_in_0, 32.5, -0.8], [w_in, 1.8, 1.6], todas(uv_mar)),
            # Rodapié inferior sólido de aluminio cepillado con remaches (0.5..8.1)
            C([x_in_0, 0.5, -0.8], [w_in, 7.6, 1.6],
              caras(n=uv_rod, s=uv_rod, e=uv_mar, w=uv_mar, u=uv_mar, d=uv_mar)),
            # Travesaño medio sólido con placa "PUSH" en cara exterior (-Z) y aluminio limpio adentro (+Z)
            C([x_in_0, 15.4, -0.8], [w_in, 2.0, 1.6],
              caras(n=uv_push, s=uv_tr_in, e=uv_mar, w=uv_mar, u=uv_mar, d=uv_mar)),
            # Vidrio superior plano único (SOLO cara north: entity_alphatest es doble cara -> cero ghosting!)
            C([x_in_0, 17.4, -0.05], [w_in, 15.1, 0.1], caras(n=uv_vid_hi)),
            # Vidrio inferior plano único (SOLO cara north -> cero doble reflejo!)
            C([x_in_0, 8.1, -0.05], [w_in, 7.3, 0.1], caras(n=uv_vid_lo)),
            # Cilindro de cerradura de latón en el larguero CENTRAL (junto al encuentro de las hojas)
            C([x_cer, 13.0, -0.9], [1.2, 1.2, 0.15], caras(n=uv_cerr)),
            # Manija vertical exterior de latón/cromo (cara -Z = afuera)
            C([x_man, 12.0, -2.4], [0.9, 9.2, 0.9], todas(uv_cro)),
            C([x_man, 12.2, -1.5], [0.9, 0.9, 0.75], todas(uv_cro)),
            C([x_man, 20.1, -1.5], [0.9, 0.9, 0.75], todas(uv_cro)),
            # Barra antipánico horizontal interior (cara +Z = vestíbulo)
            C([x_bar, 15.7, 1.4], [11.6, 1.4, 0.9], todas(uv_cro)),
            C([x_bar + 0.2, 15.8, 0.8], [1.0, 1.2, 0.7], todas(uv_mar)),
            C([x_bar + 10.4, 15.8, 0.8], [1.0, 1.2, 0.7], todas(uv_mar)),
        ]

    # Hoja izquierda (bisagra en x = -14.6, llega hasta x = -0.2) y hoja derecha (bisagra en x = +14.6)
    cub_izq = _construir_hoja(-14.6, "izq")
    cub_der = _construir_hoja(0.2, "der")

    huesos = [
        hueso("orient", piv=(0, 0, 0)),
        hueso("marco", cub_marco, piv=(0, 0, 0), padre="orient"),
        hueso("hoja_izq", cub_izq, piv=(-14.6, 0, 0), padre="orient"),
        hueso("hoja_der", cub_der, piv=(14.6, 0, 0), padre="orient"),
    ]
    R.geo("fnaf1_puerta_entrada", geometria(
        "geometry.fnaf1_puerta_entrada", 256, 256, huesos,
        extra={"visible_bounds_width": 5, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.8, 0]},
    ), entidad=True)

    # Animaciones suaves con inercia de cierra-puertas hidráulico comercial (86° abierto -> cero choque con pilares!)
    ang = 86
    R.rp["animations/fnaf1_puerta_entrada.animation.json"] = {
        "format_version": "1.10.0",
        "animations": {
            "animation.fnaf1.entrada_orientar": {
                "loop": True,
                "bones": {"orient": {"rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0]}},
            },
            "animation.fnaf1.entrada_cerrada": {
                "loop": True,
                "bones": {"hoja_izq": {"rotation": [0, 0, 0]}, "hoja_der": {"rotation": [0, 0, 0]}},
            },
            "animation.fnaf1.entrada_abierta": {
                "loop": True,
                "bones": {"hoja_izq": {"rotation": [0, ang, 0]}, "hoja_der": {"rotation": [0, -ang, 0]}},
            },
            "animation.fnaf1.entrada_abrir": {
                "loop": "hold_on_last_frame",
                "animation_length": 0.72,
                "bones": {
                    "hoja_izq": {"rotation": {
                        "0.0": [0, 0, 0], "0.10": [0, 20, 0], "0.28": [0, 68, 0],
                        "0.44": [0, 89, 0], "0.56": [0, 84, 0], "0.65": [0, 87, 0], "0.72": [0, ang, 0],
                    }},
                    "hoja_der": {"rotation": {
                        "0.0": [0, 0, 0], "0.12": [0, -17, 0], "0.30": [0, -65, 0],
                        "0.46": [0, -89, 0], "0.58": [0, -84, 0], "0.66": [0, -87, 0], "0.72": [0, -ang, 0],
                    }},
                },
            },
            "animation.fnaf1.entrada_cerrar": {
                "loop": "hold_on_last_frame",
                "animation_length": 0.85,
                "bones": {
                    "hoja_izq": {"rotation": {
                        "0.0": [0, ang, 0], "0.28": [0, 52, 0], "0.54": [0, 16, 0],
                        "0.72": [0, -1.5, 0], "0.80": [0, 1.0, 0], "0.85": [0, 0, 0],
                    }},
                    "hoja_der": {"rotation": {
                        "0.0": [0, -ang, 0], "0.30": [0, -49, 0], "0.56": [0, -14, 0],
                        "0.74": [0, 1.5, 0], "0.81": [0, -1.0, 0], "0.85": [0, 0, 0],
                    }},
                },
            },
        },
    }
    R.rp["animation_controllers/fnaf1_puerta_entrada.ac.json"] = {
        "format_version": "1.10.0",
        "animation_controllers": {
            "controller.animation.fnaf1.puerta_entrada": {
                "initial_state": "cerrada",
                "states": {
                    "cerrada": {"animations": ["cerrada"], "transitions": [{"abriendo": "q.property('fnaf1:abierta')"}]},
                    "abriendo": {"animations": ["abrir"], "transitions": [
                        {"cerrando": "!q.property('fnaf1:abierta')"},
                        {"abierta": "q.any_animation_finished"},
                    ]},
                    "abierta": {"animations": ["abierta"], "transitions": [{"cerrando": "!q.property('fnaf1:abierta')"}]},
                    "cerrando": {"animations": ["cerrar"], "transitions": [
                        {"abriendo": "q.property('fnaf1:abierta')"},
                        {"cerrada": "q.any_animation_finished"},
                    ]},
                },
            }
        },
    }
    R.rp["entity/puerta_entrada.entity.json"] = {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:puerta_entrada",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": tex},
                "geometry": {"default": "geometry.fnaf1_puerta_entrada"},
                "animations": {
                    "orientar": "animation.fnaf1.entrada_orientar",
                    "cerrada": "animation.fnaf1.entrada_cerrada",
                    "abierta": "animation.fnaf1.entrada_abierta",
                    "abrir": "animation.fnaf1.entrada_abrir",
                    "cerrar": "animation.fnaf1.entrada_cerrar",
                    "ctrl": "controller.animation.fnaf1.puerta_entrada",
                },
                "scripts": {"animate": ["orientar", "ctrl"]},
                "render_controllers": ["controller.render.fnaf1_puerta"],
            }
        },
    }
    R.bp["entities/puerta_entrada.json"] = {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:puerta_entrada",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:abierta": {"type": "bool", "default": False, "client_sync": True},
                    "fnaf1:yaw": {"type": "float", "range": [-180.0, 180.0], "default": -90.0, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_prop", "inanimate"]},
                # Hitbox compacto (0.86 -> semiancho 0.43 < 0.45 de distancia mínima al tope):
                # NUNCA encierra la cámara del jugador al pararse en el tapete ni bloquea el paso!
                "minecraft:collision_box": {"width": 0.86, "height": 2.25},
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
    }

    # Bloque tope invisible e INDESTRUCTIBLE para la puerta principal (selection_box=false -> clic pasa directo a la puerta!)
    R.bp["blocks/tope_entrada.json"] = {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:tope_entrada",
                "menu_category": {"category": "none"},
            },
            "components": {
                "minecraft:display_name": "Tope de Puerta Principal",
                "minecraft:geometry": "geometry.fnaf1_colision",
                "minecraft:material_instances": {
                    "*": {
                        "texture": "fnaf1_invisible",
                        "render_method": "alpha_test",
                        "face_dimming": False,
                        "ambient_occlusion": False,
                    }
                },
                "minecraft:collision_box": {"origin": [-2.4, 0, -8], "size": [4.8, 16, 16]},
                "minecraft:selection_box": False,
                "minecraft:destructible_by_mining": False,
                "minecraft:destructible_by_explosion": False,
                "minecraft:light_dampening": 0,
            },
        },
    }
    SONIDOS["fnaf1:tope_entrada"] = "glass"
    _registrar_nombre("fnaf1:tope_entrada", "Main Entrance Door Stopper", "Tope de Puerta Principal")


# ─────────────────────────────────────────────────────────────────────────────
# 9. SONIDOS SINTETIZADOS DE LA PUERTA PRINCIPAL (Timbre de tienda + cierre hidráulico)
# ─────────────────────────────────────────────────────────────────────────────

def _sonidos_exterior(rp):
    import fnaf1_pasos_metal as PM
    SR = PM.SR
    rng = np.random.default_rng(8600)

    def _campana(t, f0, dur):
        # Timbre clásico de puerta de pizzería de los 80s (dos campanillas de latón "ding-ding!")
        x = (np.sin(2 * np.pi * f0 * t) * 1.0 +
             np.sin(2 * np.pi * (f0 * 2.02) * t) * 0.42 +
             np.sin(2 * np.pi * (f0 * 3.11) * t) * 0.18 +
             np.sin(2 * np.pi * (f0 * 4.78) * t) * 0.08)
        return x * np.exp(-t / dur)

    def abrir_entrada():
        n = int(1.65 * SR)
        t = np.arange(n) / SR
        out = np.zeros(n)
        # 1) Clic del pestillo metálico + empuje hidráulico (0.0..0.45s)
        clic = int(0.06 * SR)
        out[:clic] += PM._banda(rng.normal(0, 1, clic), 2200, 1.4) * np.exp(-np.arange(clic) / (0.012 * SR)) * 0.8
        whoosh = PM._banda(rng.normal(0, 1, n), 720, 0.8) * np.exp(-((t - 0.22) ** 2) / 0.025) * 0.35
        out += whoosh
        # 2) Campanilla doble de entrada "ding-a-ling!" a los 0.14s y 0.30s
        for delay, f0 in ((0.14, 1568.0), (0.30, 1975.5)):
            i0 = int(delay * SR)
            tt = np.arange(n - i0) / SR
            out[i0:] += _campana(tt, f0, 0.38) * 0.52
        return out

    def cerrar_entrada():
        n = int(1.15 * SR)
        t = np.arange(n) / SR
        out = np.zeros(n)
        # 1) Silbido suave del pistón hidráulico cerrando (0.0..0.72s)
        hiss = PM._banda(rng.normal(0, 1, n), 1650, 0.7) * np.exp(-((t - 0.36) ** 2) / 0.065) * 0.24
        out += hiss
        # 2) Golpe amortiguado de marco de aluminio + cristal al cerrar (0.72s)
        i0 = int(0.72 * SR)
        tt = np.arange(n - i0) / SR
        thud = (np.sin(2 * np.pi * 92 * tt) * np.exp(-tt * 28) * 0.95 +
                np.sin(2 * np.pi * 240 * tt) * np.exp(-tt * 45) * 0.40 +
                PM._banda(rng.normal(0, 1, len(tt)), 1100, 1.2) * np.exp(-tt * 38) * 0.45)
        out[i0:] += thud
        # 3) Clic final del pestillo (0.76s)
        i1 = int(0.76 * SR)
        l2 = min(int(0.05 * SR), n - i1)
        out[i1:i1 + l2] += PM._banda(rng.normal(0, 1, l2), 2800, 1.5) * np.exp(-np.arange(l2) / (0.008 * SR)) * 0.6
        return out

    defs = {}
    carpeta = "sounds/fnaf1/exterior"
    with tempfile.TemporaryDirectory() as tmp:
        for nombre, fn, vol, dmax in (
            ("puerta_entrada_abrir", abrir_entrada, 0.95, 22),
            ("puerta_entrada_cerrar", cerrar_entrada, 0.9, 20),
        ):
            x = fn()
            x = x / (np.max(np.abs(x)) + 1e-9) * 0.90
            PM._a_ogg(x.astype(np.float32), os.path.join(rp, carpeta, nombre + ".ogg"), tmp)
            defs["fnaf1." + nombre] = {
                "category": "block", "min_distance": 3.0, "max_distance": float(dmax),
                "sounds": [{"name": f"{carpeta}/{nombre}", "volume": vol, "load_on_low_memory": True}],
            }
    ruta = os.path.join(rp, "sounds", "sound_definitions.json")
    sd = json.load(open(ruta, encoding="utf-8"))
    sd.setdefault("sound_definitions", {}).update(defs)
    json.dump(sd, open(ruta, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    return sorted(defs)


def _actualizar_lang():
    textos = os.path.join(RP, "texts")
    for fname, es in (("en_US.lang", False), ("es_MX.lang", True), ("es_ES.lang", True)):
        p = os.path.join(textos, fname)
        if not os.path.isfile(p):
            continue
        lines = open(p, encoding="utf-8").read().splitlines()
        mapa = {}
        for ln in lines:
            if "=" in ln and not ln.strip().startswith("#"):
                k, _ = ln.split("=", 1)
                mapa[k.strip()] = True
        nuevas = []
        for ident, (en_v, es_v) in NOMBRES_LANG.items():
            key = f"tile.{ident}.name"
            if key not in mapa:
                nuevas.append(f"{key}={es_v if es else en_v}")
        ent_key = "entity.fnaf1:puerta_entrada.name"
        if ent_key not in mapa:
            nuevas.append(f"{ent_key}={'Puerta Principal Fazbear' if es else 'Fazbear Main Entrance Door'}")
        if nuevas:
            with open(p, "a", encoding="utf-8") as f:
                f.write("\n" + "\n".join(nuevas) + "\n")


def construir(R):
    superficies_exterior(R)
    ventanas_fachada(R)
    toldo_pizzeria(R)
    letrero_fachada(R)
    vitrina_poster_ext(R)
    letrero_blade_pizza(R)
    luminarias_exterior(R)
    mobiliario_y_servicio(R)
    puerta_entrada_animada(R)
    PX.construir_pixelart_extra(R, SONIDOS, _registrar_nombre)


def main():
    import fnaf1_oficina_v9 as OF
    R = Registro()
    construir(R)
    OF.SONIDO_BLOQUE.update(SONIDOS)
    OF.escribir(R)
    _actualizar_lang()
    son = _sonidos_exterior(RP)
    print("Sonidos exterior:", ", ".join(son))
    print(f"Exterior v5 listo: {len(R.bp)} archivos BP | {len([k for k in R.rp if k.startswith('models/')])} geometrías | "
          f"{len(R.terrain)} texturas | {len(R.flip)} flipbooks")


if __name__ == "__main__":
    main()
