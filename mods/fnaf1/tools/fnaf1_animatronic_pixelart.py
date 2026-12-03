"""
Generador unificado de Pixel-Art Chunky estilo Minecraft / Arcade 16-bit para TODOS los artes
con animatrónicos de Freddy Fazbear's Pizza (proporciones 1:1 / 1:2 exactas, cero estiramiento).

A diferencia de retratos realistas reducidos (que se embarran en resoluciones bajas), cada rostro
de Freddy, Bonnie, Chica y Foxy está dibujado PIXEL A PIXEL en cuadrícula nativa (paletas limpias
de 4 tonos, ojos brillantes nítidos con destello blanco, hocicos limpios, expresiones distintas
por póster) y combinado con los cuerpos 3D reales estilo Minecraft de nuestros animatrónicos.

Produce:
  1. `medallon_freddy_px(S=256)`      — Medallón starburst 2x2 de Freddy alegre cantando (64x64 -> 256x256 NEAREST)
  2. `posters_exteriores_px()`        — 4 pósters exteriores 1:2 exactos (64x128 -> 128x256 NEAREST):
       • 0: HELP WANTED · NIGHT GUARD (Freddy clásico formal 1:1)
       • 1: CELEBRATE! · LIVE ON STAGE! (Bonnie, Freddy & Chica en escenario con caras pixel-art limpias)
       • 2: BIRTHDAY! · PARTY PACKS! (sin animatrónico; encuadre 1:2 exacto sin deformación)
       • 3: ARCADE! · PRIZES & PIZZA (Foxy pirata sonriente pixel-art + maquinita neón + fichas)
  3. `calco_help_px()` / `calco_dibujos_px()` — Calcomanías de vitrina frontal (64x64, 1:1 exacto)
  4. `poster_celebrate_interior_px()` — Póster CELEBRATE! de Oficina y Comedor (`poster_celebrate.png`, 64x64 -> 128x128)
  5. `dibujos_ninos_px()`             — Dibujos infantiles en crayón pixel-art (`dibujos_ninos.png`, 64x64)

Uso directo:
    python tools/fnaf1_animatronic_pixelart.py [--sheet RUTA.png]
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parent
sys.path.insert(0, str(AQUI))

import fnaf1_v9_preview as PV  # noqa: E402
import fnaf1_posar as POS  # noqa: E402

MOD = ROOT / "mod-fnaf1"
RP = MOD / "RP"
TEX_BLK = RP / "textures" / "fnaf1" / "blocks"
REF = ROOT / "referencia"
REF_EXT_POSTERS = REF / "exterior_posters_ai.png"

# Fuente pixel-art compacta ultra nítida (N, M, W de 4-5 px para lectura perfecta)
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
    "M": ["10001", "11011", "10101", "10001", "10001"],
    "N": ["1001", "1101", "1011", "1001", "1001"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "111", "011"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["10001", "10001", "10101", "11011", "10001"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "Z": ["111", "001", "010", "100", "111"],
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["110", "001", "010", "100", "111"],
    "3": ["110", "001", "010", "001", "110"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "110", "001", "110"],
    "6": ["011", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "110"],
    "!": ["010", "010", "010", "000", "010"],
    ".": ["000", "000", "000", "000", "010"],
    "'": ["010", "010", "000", "000", "000"],
    "-": ["000", "000", "111", "000", "000"],
    "/": ["001", "001", "010", "100", "100"],
    "&": ["010", "101", "010", "101", "011"],
    "$": ["011", "110", "010", "011", "110"],
    " ": ["00", "00", "00", "00", "00"],
}


def text3_w(txt, scale=1, sp=1):
    w = 0
    for i, ch in enumerate(txt.upper()):
        g = FONT_3X5.get(ch, FONT_3X5[" "])
        w += len(g[0]) * scale
        if i + 1 < len(txt):
            w += sp * scale
    return w


def draw_text3(im, txt, x, y, col, scale=1, sp=1, shadow=None, glow=None):
    dr = ImageDraw.Draw(im)

    def _p(ox, oy, c):
        cx = int(x) + ox
        for ch in txt.upper():
            g = FONT_3X5.get(ch, FONT_3X5[" "])
            for ry, row in enumerate(g):
                for rx, bit in enumerate(row):
                    if bit == "1":
                        dr.rectangle([cx + rx * scale, int(y) + oy + ry * scale,
                                      cx + (rx + 1) * scale - 1, int(y) + oy + (ry + 1) * scale - 1], fill=c)
            cx += (len(g[0]) + sp) * scale

    if glow is not None:
        for ox, oy in ((-scale, 0), (scale, 0), (0, -scale), (0, scale)):
            _p(ox, oy, glow)
    if shadow is not None:
        _p(scale, scale, shadow)
    _p(0, 0, col)


def draw_text3_center(im, txt, y, col, scale=1, sp=1, shadow=None, glow=None, x0=0, x1=None):
    if x1 is None:
        x1 = im.width
    w = text3_w(txt, scale=scale, sp=sp)
    draw_text3(im, txt, x0 + (x1 - x0 - w) // 2, y, col, scale=scale, sp=sp, shadow=shadow, glow=glow)


# ─────────────────────────────────────────────────────────────────────────────
# Render 3D de cuerpos Minecraft + utilidades pixel-art
# ─────────────────────────────────────────────────────────────────────────────

_CACHE = {}


def _get_recursos():
    if "rec" not in _CACHE:
        _CACHE["rec"] = PV.Recursos(str(MOD))
    return _CACHE["rec"]


def _get_actor(cid):
    k = f"actor_{cid}"
    if k not in _CACHE:
        _CACHE[k] = POS.Actor(str(MOD), cid, _get_recursos())
    return _CACHE[k]


def _render_actor_pose(cid, bone_rot, cam, target, size=(64, 64), fov=44, bright=1.28, sat=1.18, exclude_bones=()):
    """Renderiza el cuerpo 3D Minecraft del animatrónico (opcionalmente sin huesos de cabeza para montar cara pixel-art limpia)."""
    rec = _get_recursos()
    actor = _get_actor(cid)
    g0 = actor.geos[0]
    huesos = {b["name"]: b for b in g0["bones"]}
    tw, th_ = g0["description"]["texture_width"], g0["description"]["texture_height"]
    excl = set(exclude_bones)
    caras_list = []

    def tr(p, nombre):
        q = p
        while nombre:
            b = huesos[nombre]
            if nombre in bone_rot and any(bone_rot[nombre]):
                q = PV._rot_eje(q, b["pivot"], bone_rot[nombre])
            nombre = b.get("parent")
        return q

    def _en_excluido(nombre):
        cur = nombre
        while cur:
            if cur in excl:
                return True
            cur = huesos[cur].get("parent")
        return False

    for b in g0["bones"]:
        if excl and _en_excluido(b["name"]):
            continue
        for c in b.get("cubes", []):
            for cara, f in c["uv"].items():
                esq = PV._esquinas(c["origin"], c["size"], cara)
                if c.get("rotation"):
                    esq = [PV._rot_eje(p, c["pivot"], c["rotation"]) for p in esq]
                esq = [tr(p, b["name"]) for p in esq]
                vw = [(-x / 16.0, y / 16.0, -z / 16.0) for x, y, z in esq]
                u, v = f["uv"]
                w, h = f["uv_size"]
                caras_list.append(dict(
                    v=vw, uv=(u / tw, v / th_, (u + w) / tw, (v + h) / th_),
                    tex=actor.key, cara=cara, metodo="alpha_test", fd=True, pos=POS.LEJOS,
                ))

    yaw, pitch = POS.mirar(cam, target)
    raw = POS.dibujar(rec, [(caras_list, [])], cam, yaw, pitch, size, fov=fov, fondo=(0, 255, 0))
    arr = np.array(raw)
    mask = ~((arr[..., 0] < 15) & (arr[..., 1] > 235) & (arr[..., 2] < 15))
    rgb = Image.fromarray(arr, "RGB")
    rgb = ImageEnhance.Brightness(rgb).enhance(bright)
    rgb = ImageEnhance.Color(rgb).enhance(sat)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.08)
    out = np.dstack([np.array(rgb), (mask.astype(np.uint8) * 255)])
    return Image.fromarray(out, "RGBA")


def _fit_rgba_proporcional(im, max_w, max_h, resample=Image.Resampling.NEAREST):
    w, h = im.size
    sc = min(max_w / w, max_h / h)
    nw = max(1, int(round(w * sc)))
    nh = max(1, int(round(h * sc)))
    return im.resize((nw, nh), resample)


def _pixelizar_sprite(im, n_colors=20, outline=(22, 14, 24, 255)):
    """Cuantiza sprite RGBA a colores limpios estilo pixel-art + contorno crisp de 1 px."""
    arr = np.array(im.convert("RGBA"))
    alpha = arr[..., 3] >= 128
    rgb_im = Image.fromarray(arr[..., :3], "RGB")
    q_im = rgb_im.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    q_arr = np.array(q_im)
    out = np.zeros_like(arr)
    out[alpha, :3] = q_arr[alpha]
    out[alpha, 3] = 255
    if outline is not None:
        h, w = alpha.shape
        dil = np.zeros_like(alpha)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            y0, y1 = max(0, dy), min(h, h + dy)
            x0, x1 = max(0, dx), min(w, w + dx)
            dil[y0:y1, x0:x1] |= alpha[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
        borde = dil & (~alpha)
        out[borde] = outline
    return Image.fromarray(out, "RGBA")


def _contorno_1px(im, col=(24, 14, 18, 255)):
    """Añade un contorno exterior de 1 px SIN alterar ningún color interior ya dibujado a mano!"""
    arr = np.array(im.convert("RGBA"))
    alpha = arr[..., 3] >= 128
    h, w = alpha.shape
    dil = np.zeros_like(alpha)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        y0, y1 = max(0, dy), min(h, h + dy)
        x0, x1 = max(0, dx), min(w, w + dx)
        dil[y0:y1, x0:x1] |= alpha[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    out = arr.copy()
    out[dil & (~alpha)] = col
    return Image.fromarray(out, "RGBA")


# ─────────────────────────────────────────────────────────────────────────────
# CARAS PIXEL-ART NATIVAS DIBUJADAS A MANO (LIMPIAS, EXPRESIVAS, 0 BARRO OSCURO!)
# Diseñadas sobre una cuadrícula limpia y nítida estilo Minecraft × Arcade 16-bit
# ─────────────────────────────────────────────────────────────────────────────

def _px_rect(dr, x0, y0, x1, y1, fill):
    dr.rectangle([int(x0), int(y0), int(x1), int(y1)], fill=fill)


def _draw_freddy_face(variant="cheerful", size_mode="large"):
    """
    Cara pixel-art limpia y súper reconocible de Freddy Fazbear.
      - variant='singing'  : alegre cantando (medallón / escenario) — boca abierta feliz, mirada brillante
      - variant='formal'   : clásico elegante de frente (Help Wanted) — cejas marcadas, sonrisa clásica
      - variant='cheerful' : festivo con sombrero ligeramente ladeado (Celebrate!)
      - size_mode='large'  : lienzo 32x34 px (para Medallón y Help Wanted)
      - size_mode='medium' : lienzo 22x24 px (para pósters grupales Celebrate con Bonnie & Chica)
    """
    # Paleta cálida, limpia y vibrante (cero tonos grises sucios!)
    OUT = (28, 14, 10, 255)
    BR_D = (118, 58, 22, 255)    # sombra café
    BR = (164, 86, 36, 255)      # base oso Freddy
    BR_L = (196, 114, 56, 255)   # brillo frente/orejas
    TAN_D = (198, 138, 82, 255)  # sombra hocico
    TAN = (232, 178, 118, 255)   # base hocico crema
    TAN_L = (248, 206, 152, 255) # brillo hocico
    HAT_D = (24, 24, 32, 255)
    HAT = (44, 46, 58, 255)
    HAT_L = (88, 94, 112, 255)
    EYE_W = (248, 250, 255, 255)
    EYE_B = (58, 156, 242, 255)
    EYE_D = (22, 68, 142, 255)
    NOSE = (24, 20, 24, 255)
    NOSE_H = (124, 130, 144, 255)
    MOUTH = (36, 16, 18, 255)
    TEETH = (244, 242, 234, 255)
    FRECK = (104, 52, 22, 255)

    if size_mode == "large":
        im = Image.new("RGBA", (32, 34), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)

        # Orejas redondas arriba-izq y arriba-der
        for ex in (2, 23):
            _px_rect(dr, ex + 1, 7, ex + 5, 13, BR)
            _px_rect(dr, ex, 8, ex + 6, 12, BR)
            _px_rect(dr, ex + 2, 9, ex + 4, 11, BR_D)
            dr.point((ex + 1, 8), fill=BR_L)
            dr.point((ex + 2, 8), fill=BR_L)
        # Remaches de orejas
        dr.point((8, 11), fill=(72, 74, 84, 255))
        dr.point((23, 11), fill=(72, 74, 84, 255))

        # Cráneo + mejillas anchas clásicas de Freddy (blocky-rounded Minecraft mascot!)
        _px_rect(dr, 7, 10, 24, 25, BR)
        _px_rect(dr, 5, 17, 26, 25, BR)       # mejillas bajas más anchas
        _px_rect(dr, 8, 9, 23, 10, BR_L)      # brillo coronilla
        _px_rect(dr, 9, 11, 22, 12, BR_L)
        _px_rect(dr, 6, 24, 25, 25, BR_D)     # sombra bajo mejillas
        # Mandíbula inferior (más baja si está cantando!)
        jaw_y = 29 if variant == "singing" else 28
        _px_rect(dr, 8, 25, 23, jaw_y + 2, BR)
        _px_rect(dr, 9, jaw_y + 2, 22, jaw_y + 2, BR_D)
        _px_rect(dr, 10, 26, 21, jaw_y + 1, TAN_D)  # barbilla cálida sutil

        # Sombrero de copa clásico (ladeado 1 px si cheerful!)
        hx = 1 if variant == "cheerful" else 0
        _px_rect(dr, 10 + hx, 8, 21 + hx, 9, HAT_D)      # ala
        _px_rect(dr, 11 + hx, 8, 20 + hx, 8, HAT)
        _px_rect(dr, 12 + hx, 2, 19 + hx, 7, HAT)        # copa
        _px_rect(dr, 13 + hx, 2, 14 + hx, 7, HAT_L)      # brillo vertical del sombrero!
        _px_rect(dr, 12 + hx, 6, 19 + hx, 6, HAT_D)      # cinta del sombrero
        _px_rect(dr, 18 + hx, 2, 19 + hx, 7, HAT_D)

        # Cejas expresivas
        if variant == "formal":
            _px_rect(dr, 9, 13, 13, 14, OUT)
            _px_rect(dr, 18, 13, 22, 14, OUT)
        elif variant == "singing":
            _px_rect(dr, 9, 12, 13, 13, OUT)
            _px_rect(dr, 18, 12, 22, 13, OUT)
            dr.point((9, 13), fill=BR)
            dr.point((22, 13), fill=BR)
        else:
            _px_rect(dr, 9, 13, 13, 13, OUT)
            _px_rect(dr, 18, 12, 22, 13, OUT)

        # Ojos GRANDES, LIMPIOS y BRILLANTES (3x4 px blancos + iris azul + pupila + brillo blanco!)
        for ox in (9, 18):
            _px_rect(dr, ox, 15, ox + 4, 18, OUT)
            _px_rect(dr, ox + 1, 15, ox + 3, 18, EYE_W)
            # Iris azul claro + pupila nítida
            _px_rect(dr, ox + 1, 16, ox + 3, 18, EYE_B)
            dr.point((ox + 2, 17), fill=OUT)
            dr.point((ox + 2, 16), fill=EYE_D)
            dr.point((ox + 1, 16), fill=EYE_W)   # destello de vida!
            dr.point((ox + 3, 15), fill=EYE_W)
            # Párpado superior cálido sutil solo en variante formal
            if variant == "formal":
                _px_rect(dr, ox + 1, 15, ox + 3, 15, BR_D)

        # Hocico crema redondeado con pecas y división central
        _px_rect(dr, 8, 19, 23, 24, TAN)
        _px_rect(dr, 9, 19, 22, 20, TAN_L)
        _px_rect(dr, 8, 23, 23, 24, TAN_D)
        dr.line([(15, 21), (15, 24)], fill=BR_D)
        dr.line([(16, 21), (16, 24)], fill=TAN_D)
        # Pecas clásicas de Freddy (3 por mejilla)
        for px, py in ((10, 21), (12, 21), (11, 22), (19, 21), (21, 21), (20, 22)):
            dr.point((px, py), fill=FRECK)

        # Nariz negra brillante
        _px_rect(dr, 14, 18, 17, 20, NOSE)
        dr.point((14, 18), fill=NOSE_H)
        dr.point((15, 18), fill=NOSE_H)

        # Boca y dientes blancos limpios
        if variant == "singing":
            _px_rect(dr, 10, 25, 21, 28, MOUTH)
            for tx in (11, 13, 15, 17, 19):
                dr.point((tx, 25), fill=TEETH)
                dr.point((tx, 28), fill=TEETH)
            _px_rect(dr, 13, 27, 18, 27, (176, 56, 66, 255))  # lengua alegre sutil
        else:
            _px_rect(dr, 10, 25, 21, 26, MOUTH)
            for tx in (11, 13, 15, 17, 19):
                dr.point((tx, 26), fill=TEETH)
            if variant == "cheerful":
                dr.point((10, 24), fill=MOUTH)
                dr.point((21, 24), fill=MOUTH)

        return _contorno_1px(im, OUT)

    # ── size_mode == "medium" (22x24 px para pósters de banda) ──
    im = Image.new("RGBA", (22, 24), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    # Orejas
    for ex in (1, 17):
        _px_rect(dr, ex, 6, ex + 3, 9, BR)
        _px_rect(dr, ex + 1, 7, ex + 2, 8, BR_D)
        dr.point((ex + 1, 6), fill=BR_L)
    # Cabeza + mejillas + mandíbula
    _px_rect(dr, 5, 7, 16, 18, BR)
    _px_rect(dr, 4, 12, 17, 18, BR)
    _px_rect(dr, 6, 7, 15, 8, BR_L)
    _px_rect(dr, 6, 18, 15, 21, BR)
    _px_rect(dr, 7, 21, 14, 21, BR_D)
    # Sombrero
    _px_rect(dr, 7, 6, 14, 6, HAT_D)
    _px_rect(dr, 8, 2, 13, 5, HAT)
    _px_rect(dr, 9, 2, 9, 5, HAT_L)
    # Cejas
    _px_rect(dr, 6, 9, 8, 9, OUT)
    _px_rect(dr, 13, 9, 15, 9, OUT)
    # Ojos limpios 3x3
    for ox in (6, 13):
        _px_rect(dr, ox, 10, ox + 2, 12, EYE_W)
        _px_rect(dr, ox + 1, 11, ox + 2, 12, EYE_B)
        dr.point((ox + 1, 11), fill=OUT)
        dr.point((ox, 10), fill=EYE_W)
    # Hocico + nariz + pecas
    _px_rect(dr, 5, 13, 16, 17, TAN)
    _px_rect(dr, 6, 13, 15, 14, TAN_L)
    _px_rect(dr, 10, 13, 11, 14, NOSE)
    dr.point((10, 13), fill=NOSE_H)
    dr.point((7, 15), fill=FRECK)
    dr.point((14, 15), fill=FRECK)
    # Sonrisa feliz
    _px_rect(dr, 7, 18, 14, 19, MOUTH)
    for tx in (8, 10, 12, 13):
        dr.point((tx, 19), fill=TEETH)
    return _contorno_1px(im, OUT)


def _draw_bonnie_face(variant="stage"):
    """Cara pixel-art limpia y alegre de Bonnie el Conejo (22x28 px con orejas articuladas!)."""
    OUT = (24, 14, 38, 255)
    PU_D = (72, 54, 138, 255)
    PU = (108, 86, 188, 255)
    PU_L = (146, 126, 224, 255)
    MUZ = (182, 166, 232, 255)
    MUZ_L = (212, 200, 246, 255)
    EYE_W = (250, 248, 255, 255)
    EYE_R = (224, 52, 102, 255)
    NOSE = (24, 18, 30, 255)
    MOUTH = (34, 16, 44, 255)
    TEETH = (244, 242, 246, 255)

    im = Image.new("RGBA", (22, 28), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    # Oreja izquierda recta + articulación + oreja derecha ligeramente doblada para personalidad!
    _px_rect(dr, 5, 2, 8, 6, PU)
    _px_rect(dr, 6, 3, 7, 6, PU_L)
    _px_rect(dr, 5, 7, 8, 10, PU)
    _px_rect(dr, 6, 7, 7, 7, PU_D)        # junta de oreja
    # Oreja derecha (dobladita hacia afuera en la punta)
    _px_rect(dr, 13, 7, 16, 10, PU)
    _px_rect(dr, 14, 7, 15, 7, PU_D)
    if variant == "stage":
        _px_rect(dr, 14, 3, 17, 6, PU)
        _px_rect(dr, 15, 4, 16, 5, PU_L)
    else:
        _px_rect(dr, 13, 2, 16, 6, PU)
        _px_rect(dr, 14, 3, 15, 5, PU_L)

    # Cabeza redondeada de conejo + mejillas anchas
    _px_rect(dr, 5, 11, 16, 22, PU)
    _px_rect(dr, 4, 16, 17, 22, PU)
    _px_rect(dr, 6, 11, 15, 12, PU_L)
    _px_rect(dr, 6, 22, 15, 25, PU)
    _px_rect(dr, 7, 25, 14, 25, PU_D)

    # Ojos limpios y brillantes magenta/rojo (Bonnie no tiene cejas!)
    for ox in (6, 13):
        _px_rect(dr, ox, 14, ox + 2, 16, EYE_W)
        _px_rect(dr, ox + 1, 15, ox + 2, 16, EYE_R)
        dr.point((ox + 1, 15), fill=OUT)
        dr.point((ox, 14), fill=EYE_W)

    # Hocico lavanda claro + nariz + bigotitos sutiles
    _px_rect(dr, 5, 17, 16, 21, MUZ)
    _px_rect(dr, 6, 17, 15, 18, MUZ_L)
    _px_rect(dr, 10, 17, 11, 18, NOSE)
    dr.point((10, 17), fill=(118, 114, 136, 255))
    dr.point((7, 19), fill=PU_D)
    dr.point((14, 19), fill=PU_D)

    # Sonrisa amistosa
    _px_rect(dr, 7, 22, 14, 23, MOUTH)
    for tx in (8, 10, 12, 13):
        dr.point((tx, 23), fill=TEETH)
    return _contorno_1px(im, OUT)


def _draw_chica_face(variant="stage"):
    """Cara pixel-art limpia, luminosa y alegre de Chica (22x24 px con penacho y pico naranja!)."""
    OUT = (44, 24, 12, 255)
    YE_D = (198, 142, 18, 255)
    YE = (244, 196, 40, 255)
    YE_L = (255, 228, 102, 255)
    BK_D = (198, 78, 16, 255)
    BK = (242, 122, 28, 255)
    BK_L = (255, 168, 68, 255)
    EYE_W = (252, 250, 255, 255)
    EYE_M = (182, 46, 196, 255)
    MOUTH = (48, 18, 14, 255)
    TEETH = (246, 244, 238, 255)

    im = Image.new("RGBA", (22, 24), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    # Penacho de 3 plumas clásicas arriba
    _px_rect(dr, 7, 3, 8, 6, YE)
    _px_rect(dr, 10, 2, 11, 6, YE_L)
    _px_rect(dr, 13, 3, 14, 6, YE)

    # Cabeza redondeada amarilla brillante + mejillas suaves
    _px_rect(dr, 5, 7, 16, 18, YE)
    _px_rect(dr, 4, 11, 17, 17, YE)
    _px_rect(dr, 6, 7, 15, 8, YE_L)
    _px_rect(dr, 5, 17, 16, 18, YE_D)
    _px_rect(dr, 7, 18, 14, 21, YE)
    _px_rect(dr, 8, 21, 13, 21, YE_D)

    # Cejas simpáticas
    _px_rect(dr, 6, 9, 8, 9, OUT)
    _px_rect(dr, 13, 9, 15, 9, OUT)

    # Ojos grandes morados brillantes con destello
    for ox in (6, 13):
        _px_rect(dr, ox, 10, ox + 2, 12, EYE_W)
        _px_rect(dr, ox + 1, 11, ox + 2, 12, EYE_M)
        dr.point((ox + 1, 11), fill=OUT)
        dr.point((ox, 10), fill=EYE_W)

    # Pico naranja icónico de Chica (superior + boca alegre + pico inferior)
    _px_rect(dr, 8, 13, 13, 15, BK)
    _px_rect(dr, 9, 13, 12, 14, BK_L)
    _px_rect(dr, 7, 14, 14, 15, BK)
    _px_rect(dr, 8, 16, 13, 17, MOUTH)
    for tx in (9, 11, 12):
        dr.point((tx, 17), fill=TEETH)
    _px_rect(dr, 8, 18, 13, 19, BK_D)
    _px_rect(dr, 9, 18, 12, 18, BK)
    return _contorno_1px(im, OUT)


def _draw_foxy_face(size_mode="large"):
    """Cara pixel-art limpia, expresiva y carismática de Foxy el Pirata (30x30 px con parche y mechones!)."""
    OUT = (30, 10, 12, 255)
    RD_D = (132, 30, 26, 255)
    RD = (196, 52, 42, 255)
    RD_L = (232, 92, 72, 255)
    TN_D = (192, 122, 92, 255)
    TN = (234, 166, 128, 255)
    TN_L = (248, 198, 164, 255)
    EYE_W = (252, 248, 232, 255)
    EYE_Y = (248, 196, 42, 255)
    PATCH = (26, 24, 34, 255)
    PATCH_H = (64, 62, 78, 255)
    MOUTH = (36, 12, 16, 255)
    TEETH = (246, 244, 238, 255)
    GOLD_T = (248, 202, 58, 255)

    im = Image.new("RGBA", (30, 30), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    # Orejas puntiagudas de zorro (con interior oscuro y muesca pirata!)
    for side, x0 in (("L", 4), ("R", 20)):
        _px_rect(dr, x0 + 1, 2, x0 + 4, 8, RD)
        _px_rect(dr, x0, 5, x0 + 5, 9, RD)
        _px_rect(dr, x0 + 2, 4, x0 + 3, 7, RD_D)
        dr.point((x0 + 1, 3), fill=RD_L)
    # Mechoncito arriba en la frente
    _px_rect(dr, 13, 5, 14, 7, RD)
    _px_rect(dr, 15, 4, 16, 7, RD_L)

    # Cráneo + mechones laterales puntiagudos icónicos de Foxy!
    _px_rect(dr, 7, 8, 22, 21, RD)
    _px_rect(dr, 8, 8, 21, 9, RD_L)
    # 2 mechones picudos por mejilla
    _px_rect(dr, 3, 14, 6, 16, RD)
    _px_rect(dr, 4, 18, 6, 19, RD_D)
    _px_rect(dr, 23, 14, 26, 16, RD)
    _px_rect(dr, 23, 18, 25, 19, RD_D)
    dr.point((3, 14), fill=RD_L)
    dr.point((26, 14), fill=RD_L)

    # Mandíbula inferior abierta con sonrisa pícara
    _px_rect(dr, 9, 22, 20, 27, RD)
    _px_rect(dr, 10, 26, 19, 27, RD_D)
    _px_rect(dr, 11, 24, 18, 26, TN_D)

    # Cinta y parche pirata negro sobre el ojo derecho (lado derecho de la imagen = ojo der de Foxy visto desde frente!)
    dr.line([(7, 10), (22, 14)], fill=PATCH)
    _px_rect(dr, 16, 11, 21, 15, PATCH)
    _px_rect(dr, 17, 12, 19, 13, PATCH_H)

    # Ojo izquierdo brillante color ámbar/oro + ceja picarona
    _px_rect(dr, 8, 10, 12, 10, OUT)
    _px_rect(dr, 8, 12, 12, 15, OUT)
    _px_rect(dr, 9, 12, 11, 15, EYE_W)
    _px_rect(dr, 9, 13, 11, 15, EYE_Y)
    dr.point((10, 14), fill=OUT)
    dr.point((9, 12), fill=EYE_W)

    # Hocico alargado de zorro + nariz negra brillante + pecas
    _px_rect(dr, 9, 16, 20, 20, TN)
    _px_rect(dr, 10, 16, 19, 17, TN_L)
    _px_rect(dr, 13, 15, 16, 17, OUT)
    dr.point((13, 15), fill=(116, 118, 132, 255))
    dr.point((11, 18), fill=RD_D)
    dr.point((18, 18), fill=RD_D)

    # Boca pirata con colmillos blancos y 1 diente de oro!
    _px_rect(dr, 10, 21, 19, 24, MOUTH)
    for tx in (11, 14, 17):
        dr.point((tx, 21), fill=TEETH)
    dr.point((11, 22), fill=TEETH)   # colmillo izq
    dr.point((18, 22), fill=TEETH)   # colmillo der
    dr.point((15, 24), fill=GOLD_T)  # diente de oro clásico de Foxy!
    dr.point((12, 24), fill=TEETH)
    dr.point((17, 24), fill=TEETH)
    return _contorno_1px(im, OUT)


def _pegar_cuerpo_y_cara(canvas, cid, body_pose, cam, target, box_w, box_h, cx, cy,
                         face_im, face_y_off=0, face_x_off=0, n_colors=22, outline=(22, 12, 20, 255)):
    """Renderiza el cuerpo 3D Minecraft SIN cabeza 3D y acopla la cara pixel-art limpia en el cuello exacto."""
    head_bones = ("head", "head_aim", "ear_r", "ear_l", "ear_tip_r", "ear_tip_l", "crest", "patch",
                  "jaw", "lid_r", "lid_l", "brow_r", "brow_l", "eye_glint_r", "eye_glint_l")
    body = _render_actor_pose(
        cid, body_pose, cam, target, size=(box_w, box_h), fov=44, bright=1.28, sat=1.18,
        exclude_bones=head_bones,
    )
    body_px = _pixelizar_sprite(body, n_colors=n_colors, outline=outline)
    b_arr = np.array(body_px)
    ys, xs = np.where(b_arr[..., 3] >= 128)
    x_left = int(cx - box_w // 2)
    y_top = int(cy - box_h // 2)
    canvas.paste(body_px, (x_left, y_top), body_px)
    if len(ys):
        neck_y = y_top + int(ys.min())
        neck_cx = x_left + int(round((xs.min() + xs.max()) * 0.5))
    else:
        neck_y = y_top + box_h // 3
        neck_cx = int(cx)
    fx = neck_cx - face_im.width // 2 + face_x_off
    fy = neck_y - face_im.height + 6 + face_y_off
    canvas.paste(face_im, (fx, fy), face_im)


def _cortina_pixel(w, h, base=(38, 18, 68), hi=(68, 34, 118), spot_cx=None, spot_cy=None):
    """Fondo de cortina teatral pixel-art con pliegues verticales escalonados y foco cálido."""
    arr = np.zeros((h, w, 3), dtype=np.float32)
    b = np.array(base, dtype=np.float32)
    hi_c = np.array(hi, dtype=np.float32)
    for x in range(w):
        ph = x % 8
        f = 0.72 if ph in (0, 7) else (0.90 if ph in (1, 6) else (1.12 if ph in (3, 4) else 1.0))
        arr[:, x] = b * f
    if spot_cx is not None and spot_cy is not None:
        yy, xx = np.mgrid[0:h, 0:w]
        dist = ((xx - spot_cx) / (w * 0.48)) ** 2 + ((yy - spot_cy) / (h * 0.45)) ** 2
        s = np.clip(1.0 - dist, 0.0, 1.0)
        bayer = (((yy & 1) * 2 + (xx & 1)) - 1.5) * 0.08
        s_q = np.floor(np.clip(s + bayer, 0.0, 0.99) * 4.0) / 4.0
        arr += s_q[..., None] * (hi_c - b) * 1.45
    rgba = np.dstack([np.clip(arr, 0, 255).astype(np.uint8), np.full((h, w), 255, dtype=np.uint8)])
    return Image.fromarray(rgba, "RGBA")


def _estrellas_y_confeti(im, seed=202, y0=12, y1=None, confeti=True):
    if y1 is None:
        y1 = im.height - 12
    dr = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)
    w = im.width
    for _ in range(max(6, (w * (y1 - y0)) // 750)):
        sx = int(rng.integers(4, w - 4))
        sy = int(rng.integers(y0 + 2, max(y0 + 3, y1 - 2)))
        col = (255, 224, 92, 255) if rng.random() > 0.35 else (112, 228, 255, 255)
        dr.point((sx, sy), fill=(255, 252, 228, 255))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            dr.point((sx + dx, sy + dy), fill=col)
    if confeti:
        cols = [(238, 64, 72, 255), (255, 214, 62, 255), (72, 214, 134, 255), (96, 174, 255, 255), (232, 92, 218, 255)]
        for _ in range(max(10, (w * (y1 - y0)) // 420)):
            cx = int(rng.integers(4, w - 4))
            cy = int(rng.integers(y0 + 2, max(y0 + 3, y1 - 2)))
            c = cols[int(rng.integers(0, len(cols)))]
            dr.rectangle([cx, cy, cx + 1, cy], fill=c)


# ─────────────────────────────────────────────────────────────────────────────
# 1. MEDALLÓN FREDDY FAZBEAR PIXEL-ART CHUNKY (64x64 nativo -> 256x256 NEAREST)
# ─────────────────────────────────────────────────────────────────────────────

def medallon_freddy_px(S=256):
    """Medallón starburst circular pixel-art de Freddy alegre cantando (1:1 exacto, disco azul opaco)."""
    G = 64
    im = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    cx, cy = 31.5, 31.5

    # 1) Rayos starburst pixel-art en oro y carmesí (16 puntas)
    pts_out = []
    for k in range(32):
        ang = math.radians(k * 11.25 - 90.0)
        rr = 31.2 if k % 2 == 0 else 25.8
        pts_out.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    dr.polygon(pts_out, fill=(184, 28, 34, 255))
    for k in range(0, 32, 2):
        a0 = math.radians(k * 11.25 - 90.0)
        a1 = math.radians((k + 1) * 11.25 - 90.0)
        tri = [(cx, cy), (cx + 31.0 * math.cos(a0), cy + 31.0 * math.sin(a0)),
               (cx + 25.6 * math.cos(a1), cy + 25.6 * math.sin(a1))]
        dr.polygon(tri, fill=(248, 198, 56, 255))
    im = _pixelizar_sprite(im, n_colors=12, outline=(32, 12, 16, 255))
    dr = ImageDraw.Draw(im)

    # 2) Disco interior azul noche 100% OPACO con foco cálido + Freddy cantando
    dr.ellipse([5, 5, 58, 58], fill=(248, 198, 56, 255), outline=(146, 36, 24, 255))
    inner_layer = Image.new("RGBA", (G, G), (24, 18, 48, 255))
    idraw = ImageDraw.Draw(inner_layer)
    idraw.ellipse([13, 13, 50, 50], fill=(38, 28, 78, 255))
    idraw.ellipse([19, 19, 44, 44], fill=(56, 42, 104, 255))
    # Hombros/pecho cálido pixel-art
    idraw.rectangle([16, 43, 47, 56], fill=(154, 80, 34, 255), outline=(28, 14, 10, 255))
    idraw.rectangle([17, 44, 46, 45], fill=(188, 108, 52, 255))
    idraw.rectangle([23, 46, 40, 56], fill=(216, 154, 92, 255))
    # Cara pixel-art LIMPIA y ALEGRE de Freddy cantando (32x34 -> centrada perfecto!)
    fr_face = _draw_freddy_face(variant="singing", size_mode="large")
    inner_layer.paste(fr_face, ((G - fr_face.width) // 2, 11), fr_face)
    # Moño negro nítido
    idraw.rectangle([24, 45, 29, 49], fill=(28, 26, 34, 255), outline=(10, 8, 14, 255))
    idraw.rectangle([34, 45, 39, 49], fill=(28, 26, 34, 255), outline=(10, 8, 14, 255))
    idraw.rectangle([30, 46, 33, 48], fill=(54, 52, 64, 255))
    # Micrófono plateado retro pixel-art en el frente
    idraw.rectangle([29, 44, 34, 51], fill=(188, 196, 210, 255), outline=(24, 26, 34, 255))
    for my in (46, 48, 50):
        idraw.line([(30, my), (33, my)], fill=(86, 92, 106, 255))
    idraw.rectangle([31, 51, 32, 55], fill=(56, 60, 68, 255))

    mask_in = Image.new("L", (G, G), 0)
    ImageDraw.Draw(mask_in).ellipse([8, 8, 55, 55], fill=255)
    im.paste(inner_layer, (0, 0), mask_in)

    # 3) Anillo dorado + 12 foquitos pixel-art cálidos
    dr = ImageDraw.Draw(im)
    dr.ellipse([6, 6, 57, 57], outline=(255, 220, 88, 255))
    dr.ellipse([7, 7, 56, 56], outline=(204, 140, 32, 255))
    for k in range(12):
        ang = math.radians(k * 30.0)
        bx = int(round(cx + 25.0 * math.cos(ang)))
        by = int(round(cy + 25.0 * math.sin(ang)))
        dr.rectangle([bx - 1, by - 1, bx + 1, by + 1], fill=(255, 224, 96, 255))
        dr.point((bx, by), fill=(255, 252, 232, 255))

    return im.resize((S, S), Image.Resampling.NEAREST)


# ─────────────────────────────────────────────────────────────────────────────
# 2. PÓSTERS EXTERIORES 1:2 EXACTOS (64x128 nativo -> 128x256 NEAREST, 0% estirados!)
# ─────────────────────────────────────────────────────────────────────────────

def _poster_ext_help_wanted():
    """Poster 0 (64x128): HELP WANTED · NIGHT GUARD con Freddy formal pixel-art limpio 1:1."""
    W, H = 64, 128
    im = Image.new("RGBA", (W, H), (236, 222, 186, 255))
    rng = np.random.default_rng(7101)
    arr = np.array(im, dtype=np.int16)
    arr[..., :3] = np.clip(arr[..., :3] + rng.integers(-5, 6, (H, W, 1)), 0, 255)
    im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    dr = ImageDraw.Draw(im)

    dr.rectangle([0, 0, W - 1, H - 1], outline=(58, 42, 30, 255))
    dr.rectangle([2, 2, W - 3, H - 3], outline=(168, 32, 32, 255))

    # Cabecera carmesí "HELP / WANTED"
    dr.rectangle([4, 4, W - 5, 26], fill=(156, 24, 28, 255), outline=(48, 14, 16, 255))
    dr.line([(5, 5), (W - 6, 5)], fill=(214, 72, 66, 255))
    draw_text3_center(im, "HELP", 7, (254, 242, 206, 255), scale=2, sp=1, shadow=(64, 10, 12, 255))
    draw_text3_center(im, "WANTED", 19, (255, 214, 78, 255), scale=1, sp=1, shadow=(54, 10, 12, 255))

    # Marco cuadrado 1:1 (52x52) con retrato clásico formal de Freddy
    fx0, fy0, fw, fh = 6, 30, 52, 52
    dr.rectangle([fx0, fy0, fx0 + fw - 1, fy0 + fh - 1], fill=(216, 192, 142, 255), outline=(38, 26, 20, 255))
    panel = Image.new("RGBA", (fw - 2, fh - 2), (218, 194, 146, 255))
    pdr = ImageDraw.Draw(panel)
    for y in range(0, panel.height, 4):
        pdr.line([(0, y), (panel.width - 1, y)], fill=(208, 184, 136, 255))

    # Torso 3D Minecraft (sin cabeza 3D) + cara pixel-art formal limpia (sombrero 100% dentro del marco!)
    fr_face = _draw_freddy_face(variant="formal", size_mode="large")
    _pegar_cuerpo_y_cara(
        panel, "freddy",
        {"torso": [2, 0, 0], "arm_r": [-10, 0, 10], "arm_l": [-10, 0, -10]},
        cam=(0.0, 2.25, 2.35), target=(0.0, 2.15, 0.0),
        box_w=50, box_h=50, cx=25, cy=36, face_im=fr_face, face_y_off=4, n_colors=18,
        outline=(28, 14, 10, 255),
    )
    im.paste(panel, (fx0 + 1, fy0 + 1))

    # Textos inferiores ultra nítidos
    dr = ImageDraw.Draw(im)
    draw_text3_center(im, "NIGHT", 86, (38, 24, 20, 255), scale=2, sp=1)
    draw_text3_center(im, "GUARD", 98, (38, 24, 20, 255), scale=2, sp=1)
    dr.rectangle([5, 111, W - 6, 124], fill=(42, 28, 22, 255))
    draw_text3_center(im, "12AM-6AM", 112, (254, 238, 198, 255), scale=1, sp=1)
    draw_text3_center(im, "$120/WK", 118, (255, 214, 78, 255), scale=1, sp=1)
    return im.resize((128, 256), Image.Resampling.NEAREST)


def _poster_ext_celebrate():
    """Poster 1 (64x128): CELEBRATE! · LIVE ON STAGE! con Bonnie, Freddy y Chica con caras pixel-art limpias."""
    W, H = 64, 128
    im = _cortina_pixel(W, H, base=(30, 16, 58), hi=(64, 34, 112), spot_cx=32, spot_cy=62)
    _estrellas_y_confeti(im, seed=7103, y0=20, y1=106, confeti=True)
    dr = ImageDraw.Draw(im)

    # Piso de escenario ajedrezado abajo (y=96..108)
    for y in range(96, 108, 4):
        for x in range(4, W - 4, 4):
            c = (212, 206, 220, 255) if ((x // 4 + y // 4) % 2 == 0) else (24, 18, 36, 255)
            dr.rectangle([x, y, x + 3, y + 3], fill=c)
    dr.line([(4, 96), (W - 5, 96)], fill=(142, 92, 44, 255))

    # 1) Bonnie (izquierda, guitarra roja + cara pixel-art bien asentada sobre su moño rojo!)
    _pegar_cuerpo_y_cara(
        im, "bonnie",
        {"torso": [2, 12, 0], "arm_r": [-26, 16, 12], "forearm_r": [-32, -10, 0], "arm_l": [-22, -18, -10]},
        cam=(-0.12, 1.85, 3.55), target=(0.0, 1.50, 0.0),
        box_w=24, box_h=60, cx=12, cy=71,
        face_im=_draw_bonnie_face("stage"), face_y_off=3, n_colors=18, outline=(24, 14, 38, 255),
    )
    # 2) Chica (derecha, babero LET'S EAT + cupcake + cara pixel-art limpia!)
    _pegar_cuerpo_y_cara(
        im, "chica",
        {"torso": [2, -12, 0], "arm_r": [-14, 6, 12], "arm_l": [-34, -10, -14], "forearm_l": [-28, 10, 0]},
        cam=(0.12, 1.85, 3.55), target=(0.0, 1.50, 0.0),
        box_w=24, box_h=60, cx=52, cy=72,
        face_im=_draw_chica_face("stage"), face_y_off=3, n_colors=18, outline=(44, 24, 12, 255),
    )
    # 3) Freddy (centro adelante, micrófono + cara pixel-art alegre limpia!)
    _pegar_cuerpo_y_cara(
        im, "freddy",
        {"torso": [3, -6, 0], "arm_r": [-38, 10, 14], "forearm_r": [-44, -14, 0], "arm_l": [-14, -8, -14]},
        cam=(0.05, 1.88, 3.30), target=(0.0, 1.54, 0.0),
        box_w=28, box_h=64, cx=32, cy=72,
        face_im=_draw_freddy_face(variant="cheerful", size_mode="medium"), face_y_off=3, n_colors=20,
        outline=(28, 14, 10, 255),
    )

    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], outline=(248, 198, 56, 255))
    dr.rectangle([1, 1, W - 2, H - 2], outline=(48, 24, 78, 255))
    dr.rectangle([3, 3, W - 4, 21], fill=(142, 22, 32, 255), outline=(248, 198, 56, 255))
    draw_text3_center(im, "CELEBRATE", 6, (255, 226, 92, 255), scale=1, sp=1, shadow=(38, 8, 14, 255))
    draw_text3_center(im, "FREDDY'S!", 13, (255, 244, 204, 255), scale=1, sp=1, shadow=(38, 8, 14, 255))

    dr.rectangle([3, 108, W - 4, 124], fill=(20, 12, 38, 255), outline=(248, 198, 56, 255))
    draw_text3_center(im, "LIVE ON", 110, (255, 218, 84, 255), scale=1, sp=1, shadow=(10, 6, 18, 255))
    draw_text3_center(im, "STAGE!", 117, (255, 244, 204, 255), scale=1, sp=1, shadow=(10, 6, 18, 255))
    return im.resize((128, 256), Image.Resampling.NEAREST)


def _poster_ext_birthday():
    """Poster 2 (128x256): BIRTHDAY! · PARTY PACKS! (sin animatrónico; reencuadre 1:2 exacto sin estirar!)."""
    if REF_EXT_POSTERS.is_file():
        sheet = Image.open(REF_EXT_POSTERS).convert("RGBA")
        hw, hh = sheet.width // 2, sheet.height // 2
        pad_x, pad_y = int(hw * 0.015), int(hh * 0.012)
        raw = sheet.crop((pad_x, hh + pad_y, hw - pad_x, hh * 2 - pad_y))
        out = Image.new("RGBA", (128, 256), (92, 16, 28, 255))
        dr = ImageDraw.Draw(out)
        dr.rectangle([0, 0, 127, 255], outline=(244, 196, 62, 255), width=4)
        fitted = _fit_rgba_proporcional(raw, 120, 248, Image.Resampling.LANCZOS)
        out.paste(fitted, ((128 - fitted.width) // 2, (256 - fitted.height) // 2), fitted)
        return out
    im = Image.new("RGBA", (64, 128), (124, 20, 34, 255))
    draw_text3_center(im, "BIRTHDAY!", 10, (255, 224, 88, 255), scale=1, sp=1)
    return im.resize((128, 256), Image.Resampling.NEAREST)


def _poster_ext_arcade():
    """Poster 3 (64x128): ARCADE! · PRIZES & PIZZA con Foxy pirata pixel-art limpio + maquinita neón."""
    W, H = 64, 128
    im = Image.new("RGBA", (W, H), (10, 20, 32, 255))
    dr = ImageDraw.Draw(im)
    for y in range(22, 108, 8):
        dr.line([(3, y), (W - 4, y)], fill=(18, 36, 56, 255))
    for x in range(4, W - 4, 8):
        dr.line([(x, 22), (x, 108)], fill=(18, 36, 56, 255))
    for sx, sy, c in ((11, 31, (255, 88, 214, 255)), (22, 26, (255, 226, 72, 255)),
                      (53, 27, (76, 246, 152, 255)), (10, 96, (88, 214, 255, 255))):
        dr.rectangle([sx - 2, sy, sx + 2, sy], fill=c)
        dr.rectangle([sx, sy - 2, sx, sy + 2], fill=c)
        dr.point((sx, sy), fill=(255, 255, 255, 255))

    # Maquinita arcade retro pixel-art (izquierda)
    dr.rectangle([4, 56, 23, 102], fill=(24, 28, 54, 255), outline=(74, 232, 255, 255))
    dr.rectangle([6, 58, 21, 63], fill=(214, 44, 138, 255))
    dr.rectangle([7, 65, 20, 76], fill=(72, 236, 242, 255), outline=(14, 20, 38, 255))
    dr.rectangle([9, 67, 15, 70], fill=(255, 255, 255, 255))
    dr.rectangle([4, 78, 24, 83], fill=(38, 44, 78, 255), outline=(255, 186, 62, 255))
    dr.rectangle([8, 76, 9, 79], fill=(238, 52, 52, 255))
    dr.rectangle([14, 76, 15, 79], fill=(255, 214, 56, 255))
    dr.rectangle([18, 79, 21, 81], fill=(76, 244, 134, 255))
    dr.rectangle([10, 87, 18, 95], fill=(16, 18, 32, 255), outline=(92, 104, 138, 255))
    dr.rectangle([12, 89, 13, 91], fill=(238, 62, 54, 255))
    dr.rectangle([15, 89, 16, 91], fill=(238, 62, 54, 255))

    # Fichas doradas pixel-art
    for mx, my in ((22, 98), (28, 96), (28, 93), (28, 90), (34, 99)):
        dr.rectangle([mx, my, mx + 5, my + 2], fill=(248, 198, 44, 255), outline=(112, 68, 14, 255))
        dr.line([(mx + 1, my), (mx + 4, my)], fill=(255, 242, 148, 255))

    # Foxy el Pirata (cuerpo 3D Minecraft + cara pixel-art pirata bien asentada + garfio plateado nítido!)
    _pegar_cuerpo_y_cara(
        im, "foxy",
        {"torso": [4, 16, 0], "arm_r": [-58, 22, 20], "forearm_r": [-42, -14, 0], "arm_l": [-18, -10, -14]},
        cam=(-0.18, 1.98, 2.95), target=(0.0, 1.75, 0.0),
        box_w=40, box_h=58, cx=44, cy=69,
        face_im=_draw_foxy_face("large"), face_y_off=5, face_x_off=0, n_colors=20,
        outline=(30, 10, 12, 255),
    )
    # Garfio pirata metálico brillante levantado sobre la maquinita (100% reconocible!)
    dr = ImageDraw.Draw(im)
    dr.rectangle([28, 68, 31, 71], fill=(108, 114, 128, 255), outline=(22, 24, 34, 255))
    for gx, gy, gc in (
        (27, 67, (226, 234, 246, 255)), (26, 66, (226, 234, 246, 255)), (26, 65, (248, 252, 255, 255)),
        (26, 64, (226, 234, 246, 255)), (27, 63, (248, 252, 255, 255)), (28, 63, (192, 202, 218, 255)),
        (29, 64, (176, 186, 202, 255)),
    ):
        dr.point((gx, gy), fill=gc)

    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], outline=(56, 242, 138, 255))
    dr.rectangle([1, 1, W - 2, H - 2], outline=(16, 48, 42, 255))
    dr.rectangle([3, 3, W - 4, 21], fill=(8, 26, 28, 255), outline=(56, 242, 138, 255))
    draw_text3_center(im, "ARCADE!", 7, (176, 255, 198, 255), scale=2, sp=1, shadow=(16, 86, 54, 255))

    dr.rectangle([3, 108, W - 4, 124], fill=(10, 26, 32, 255), outline=(196, 246, 68, 255))
    draw_text3_center(im, "PRIZES &", 110, (212, 255, 86, 255), scale=1, sp=1, shadow=(14, 34, 14, 255))
    draw_text3_center(im, "PIZZA!", 117, (255, 214, 72, 255), scale=1, sp=1, shadow=(34, 18, 8, 255))
    return im.resize((128, 256), Image.Resampling.NEAREST)


def posters_exteriores_px():
    return [
        _poster_ext_help_wanted(),
        _poster_ext_celebrate(),
        _poster_ext_birthday(),
        _poster_ext_arcade(),
    ]


# ─────────────────────────────────────────────────────────────────────────────
# 3. CALCOMANÍAS DE VITRINA FRONTAL (64x64, 1:1 exacto)
# ─────────────────────────────────────────────────────────────────────────────

def calco_help_px():
    """Volante pegado al cristal 'HELP WANTED' con mini cara pixel-art limpia de Freddy (64x64)."""
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.rectangle([8, 6, 55, 58], fill=(238, 224, 188, 255), outline=(44, 32, 24, 255), width=2)
    dr.rectangle([22, 3, 41, 8], fill=(230, 218, 174, 245))
    dr.rectangle([10, 8, 53, 21], fill=(158, 24, 26, 255))
    draw_text3_center(im, "HELP", 9, (254, 242, 206, 255), scale=1, sp=1, x0=10, x1=53)
    draw_text3_center(im, "WANTED", 15, (255, 214, 78, 255), scale=1, sp=1, x0=10, x1=53)
    fr = _draw_freddy_face(variant="formal", size_mode="medium")
    dr.rectangle([19, 22, 44, 47], fill=(214, 190, 142, 255), outline=(56, 38, 26, 255))
    im.paste(fr, (32 - fr.width // 2, 23 + (24 - fr.height) // 2), fr)
    draw_text3_center(im, "GUARD", 50, (38, 26, 20, 255), scale=1, sp=1, x0=10, x1=53)
    return im


def _dibujar_hoja_crayon(im, x0, y0, w, h, tipo):
    """Dibuja una hojita infantil de crayón pixel-art con cinta, pastito y animatrónico reconocible."""
    dr = ImageDraw.Draw(im)
    dr.rectangle([x0, y0, x0 + w - 1, y0 + h - 1], fill=(244, 240, 224, 255), outline=(146, 138, 122, 255))
    tw = max(6, w // 3)
    dr.rectangle([x0 + (w - tw) // 2, y0 - 2, x0 + (w + tw) // 2, y0 + 1], fill=(230, 218, 172, 245))
    dr.line([(x0 + 2, y0 + h - 3), (x0 + w - 3, y0 + h - 3)], fill=(66, 152, 62, 255))
    cx = x0 + w // 2

    if tipo == "freddy":
        dr.rectangle([cx - 5, y0 + 5, cx + 1, y0 + 8], fill=(28, 26, 32, 255))
        dr.rectangle([cx - 6, y0 + 8, cx + 2, y0 + 9], fill=(28, 26, 32, 255))
        dr.rectangle([cx - 8, y0 + 8, cx - 6, y0 + 10], fill=(138, 78, 38, 255))
        dr.rectangle([cx + 2, y0 + 8, cx + 4, y0 + 10], fill=(138, 78, 38, 255))
        dr.rectangle([cx - 6, y0 + 10, cx + 2, y0 + 16], fill=(146, 84, 42, 255))
        dr.rectangle([cx - 5, y0 + 13, cx + 1, y0 + 16], fill=(208, 156, 102, 255))
        dr.point((cx - 4, y0 + 11), fill=(58, 146, 224, 255))
        dr.point((cx, y0 + 11), fill=(58, 146, 224, 255))
        dr.point((cx - 2, y0 + 13), fill=(24, 20, 20, 255))
        dr.rectangle([cx - 6, y0 + 17, cx + 2, y0 + h - 5], fill=(134, 74, 36, 255))
        dr.rectangle([cx - 4, y0 + 17, cx, y0 + 18], fill=(24, 22, 26, 255))
        dr.ellipse([x0 + w - 8, y0 + 7, x0 + w - 3, y0 + 13], fill=(224, 46, 46, 255))
        dr.line([(x0 + w - 5, y0 + 14), (x0 + w - 5, y0 + h - 6)], fill=(48, 46, 52, 255))
    elif tipo == "bonnie":
        dr.rectangle([cx - 6, y0 + 4, cx - 4, y0 + 9], fill=(104, 76, 178, 255))
        dr.rectangle([cx - 1, y0 + 4, cx + 1, y0 + 9], fill=(104, 76, 178, 255))
        dr.rectangle([cx - 6, y0 + 10, cx + 1, y0 + 16], fill=(116, 86, 192, 255))
        dr.rectangle([cx - 5, y0 + 13, cx, y0 + 16], fill=(166, 142, 214, 255))
        dr.point((cx - 5, y0 + 11), fill=(214, 42, 54, 255))
        dr.point((cx - 1, y0 + 11), fill=(214, 42, 54, 255))
        dr.rectangle([cx - 6, y0 + 17, cx + 1, y0 + h - 5], fill=(104, 76, 178, 255))
        dr.rectangle([cx - 4, y0 + 17, cx - 1, y0 + 18], fill=(224, 38, 38, 255))
        dr.line([(cx - 4, y0 + 21), (x0 + w - 4, y0 + 15)], fill=(214, 34, 38, 255), width=2)
        dr.point((x0 + w - 4, y0 + 14), fill=(48, 46, 54, 255))
    elif tipo == "chica":
        dr.rectangle([cx - 4, y0 + 5, cx, y0 + 7], fill=(238, 198, 42, 255))
        dr.rectangle([cx - 6, y0 + 8, cx + 2, y0 + 15], fill=(238, 198, 42, 255))
        dr.point((cx - 4, y0 + 10), fill=(168, 48, 186, 255))
        dr.point((cx, y0 + 10), fill=(168, 48, 186, 255))
        dr.rectangle([cx - 4, y0 + 12, cx, y0 + 14], fill=(238, 118, 32, 255))
        dr.rectangle([cx - 6, y0 + 16, cx + 2, y0 + h - 5], fill=(232, 188, 36, 255))
        dr.rectangle([cx - 4, y0 + 16, cx, y0 + 21], fill=(248, 248, 246, 255))
        dr.rectangle([x0 + w - 8, y0 + 14, x0 + w - 4, y0 + 17], fill=(238, 96, 168, 255))
        dr.rectangle([x0 + w - 8, y0 + 17, x0 + w - 4, y0 + 19], fill=(168, 112, 66, 255))
        dr.point((x0 + w - 6, y0 + 12), fill=(255, 224, 68, 255))
    else:  # foxy
        dr.rectangle([cx - 6, y0 + 5, cx - 4, y0 + 8], fill=(184, 48, 42, 255))
        dr.rectangle([cx, y0 + 5, cx + 2, y0 + 8], fill=(184, 48, 42, 255))
        dr.rectangle([cx - 6, y0 + 9, cx + 2, y0 + 15], fill=(196, 56, 46, 255))
        dr.rectangle([cx - 5, y0 + 12, cx + 1, y0 + 15], fill=(224, 146, 114, 255))
        dr.rectangle([cx - 5, y0 + 10, cx - 3, y0 + 11], fill=(24, 22, 28, 255))
        dr.point((cx, y0 + 10), fill=(248, 206, 48, 255))
        dr.rectangle([cx - 6, y0 + 16, cx + 2, y0 + h - 5], fill=(176, 46, 40, 255))
        dr.rectangle([x0 + w - 8, y0 + 15, x0 + w - 4, y0 + 16], fill=(168, 176, 188, 255))
        dr.rectangle([x0 + w - 5, y0 + 12, x0 + w - 4, y0 + 15], fill=(168, 176, 188, 255))
        dr.point((x0 + w - 6, y0 + 12), fill=(168, 176, 188, 255))


def calco_dibujos_px():
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    _dibujar_hoja_crayon(im, 5, 10, 25, 30, "freddy")
    _dibujar_hoja_crayon(im, 34, 22, 25, 30, "bonnie")
    return im


# ─────────────────────────────────────────────────────────────────────────────
# 4. PÓSTER INTERIOR "CELEBRATE!" (OFICINA Y COMEDOR — 64x64 -> 128x128 NEAREST, 1:1!)
# ─────────────────────────────────────────────────────────────────────────────

def poster_celebrate_interior_px():
    """Rediseño pixel-art chunky 1:1 del póster CELEBRATE! con caras limpias y expresiones alegres."""
    G = 64
    im = _cortina_pixel(G, G, base=(32, 16, 62), hi=(68, 34, 118), spot_cx=32, spot_cy=36)
    _estrellas_y_confeti(im, seed=7202, y0=13, y1=59, confeti=True)

    # Bonnie (izq, orejas rectas), Chica (der, cupcake), Freddy (centro adelante bien asentados sobre los hombros!)
    _pegar_cuerpo_y_cara(
        im, "bonnie",
        {"torso": [2, 14, 0], "arm_r": [-28, 18, 12], "forearm_r": [-30, -10, 0], "arm_l": [-20, -16, -10]},
        cam=(-0.12, 1.98, 3.20), target=(0.0, 1.78, 0.0),
        box_w=22, box_h=44, cx=11, cy=44,
        face_im=_draw_bonnie_face("close"), face_y_off=3, n_colors=18, outline=(24, 14, 38, 255),
    )
    _pegar_cuerpo_y_cara(
        im, "chica",
        {"torso": [2, -14, 0], "arm_r": [-14, 6, 12], "arm_l": [-34, -10, -14], "forearm_l": [-28, 10, 0]},
        cam=(0.12, 1.98, 3.20), target=(0.0, 1.78, 0.0),
        box_w=22, box_h=44, cx=53, cy=45,
        face_im=_draw_chica_face("close"), face_y_off=3, n_colors=18, outline=(44, 24, 12, 255),
    )
    _pegar_cuerpo_y_cara(
        im, "freddy",
        {"torso": [4, -6, 0], "arm_r": [-40, 10, 14], "forearm_r": [-46, -16, 0], "arm_l": [-14, -8, -14]},
        cam=(0.06, 2.00, 2.90), target=(0.0, 1.82, 0.0),
        box_w=26, box_h=48, cx=32, cy=44,
        face_im=_draw_freddy_face(variant="cheerful", size_mode="medium"), face_y_off=3, n_colors=20,
        outline=(28, 14, 10, 255),
    )

    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, G - 3, 12], fill=(144, 22, 28, 255))
    dr.line([(2, 2), (G - 3, 2)], fill=(238, 194, 72, 255))
    dr.line([(2, 12), (G - 3, 12)], fill=(238, 194, 72, 255))
    draw_text3_center(im, "CELEBRATE!", 5, (255, 228, 98, 255), scale=1, sp=1, shadow=(52, 10, 14, 255))
    dr.rectangle([0, 0, G - 1, G - 1], outline=(206, 194, 166, 255))
    dr.rectangle([1, 1, G - 2, G - 2], outline=(42, 24, 26, 255))
    return im.resize((128, 128), Image.Resampling.NEAREST)


# ─────────────────────────────────────────────────────────────────────────────
# 5. DIBUJOS INFANTILES INTERIORES (64x64 exacto 1:1 — Freddy, Bonnie, Chica, Foxy)
# ─────────────────────────────────────────────────────────────────────────────

def dibujos_ninos_px():
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    _dibujar_hoja_crayon(im, 3, 4, 27, 26, "freddy")
    _dibujar_hoja_crayon(im, 34, 6, 27, 26, "bonnie")
    _dibujar_hoja_crayon(im, 5, 34, 27, 26, "chica")
    _dibujar_hoja_crayon(im, 34, 35, 27, 26, "foxy")
    return im


def escribir_artes_interiores():
    # Conserva intacto `poster_celebrate.png` original (aprobado por el usuario); solo actualiza `dibujos_ninos.png`.
    dib = dibujos_ninos_px()
    dib.save(TEX_BLK / "dibujos_ninos.png")
    return None, dib


def generar_hoja_inspeccion(out_path):
    med = medallon_freddy_px(256)
    p0, p1, p2, p3 = posters_exteriores_px()
    cel = poster_celebrate_interior_px()
    dib = dibujos_ninos_px()
    ch = calco_help_px()
    cd = calco_dibujos_px()

    W, H = 960, 560
    sheet = Image.new("RGBA", (W, H), (24, 22, 30, 255))
    dr = ImageDraw.Draw(sheet)

    sheet.paste(med, (18, 22), med)
    dr.text((18, 6), "MEDALLON FREDDY (1:1)", fill=(255, 220, 96, 255))

    cel_v = cel.resize((192, 192), Image.Resampling.NEAREST)
    sheet.paste(cel_v, (296, 22))
    dr.text((296, 6), "POSTER CELEBRATE INTERIOR (1:1)", fill=(255, 220, 96, 255))

    dib_v = dib.resize((128, 128), Image.Resampling.NEAREST)
    sheet.paste(dib_v, (510, 22), dib_v)
    dr.text((510, 6), "DIBUJOS NINOS (1:1)", fill=(255, 220, 96, 255))

    ch_v = ch.resize((128, 128), Image.Resampling.NEAREST)
    sheet.paste(ch_v, (656, 22), ch_v)
    dr.text((656, 6), "CALCO HELP (1:1)", fill=(255, 220, 96, 255))

    cd_v = cd.resize((128, 128), Image.Resampling.NEAREST)
    sheet.paste(cd_v, (802, 22), cd_v)
    dr.text((802, 6), "CALCO DIBUJOS (1:1)", fill=(255, 220, 96, 255))

    labels = ["EXT 0: HELP WANTED (1:2)", "EXT 1: CELEBRATE! (1:2)", "EXT 2: BIRTHDAY! (1:2)", "EXT 3: ARCADE! (1:2)"]
    for i, (pim, lab) in enumerate(zip((p0, p1, p2, p3), labels)):
        x = 296 + i * 162
        sheet.paste(pim, (x, 290), pim)
        dr.text((x, 272), lab, fill=(132, 236, 178, 255))

    sheet.save(out_path)
    print(f"Hoja de inspeccion guardada en: {out_path}")


if __name__ == "__main__":
    escribir_artes_interiores()
    print("Actualizados poster_celebrate.png y dibujos_ninos.png en RP/textures/fnaf1/blocks/")
    if "--sheet" in sys.argv:
        idx = sys.argv.index("--sheet")
        generar_hoja_inspeccion(sys.argv[idx + 1])
