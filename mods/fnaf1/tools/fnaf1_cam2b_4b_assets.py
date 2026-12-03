"""
Generador oficial Bedrock 1.21.90 de aditivos 3D y carteles/easter eggs HD (128x128)
para CAM 2B (West Hall Corner) y CAM 4B (East Hall Corner).

Respeta al 100% las convenciones oficiales de Minecraft Bedrock (bedrock-samples / MCC x Noxcrew):
  - format_version 1.21.90 en bloques BP, 1.12.0 en geometrías RP con visible_bounds
  - minecraft:placement_direction (cardinal_direction) + minecraft:transformation
  - minecraft:collision_box: false y minecraft:light_dampening: 0 en props decorativos
  - selection_box estrictamente dentro de [-8,0,-8]..[8,16,8]
  - cubos de geometría estrictamente dentro de [-30..30] y <= 30 px por eje
  - ZERO cambios a la Oficina del Guardia (`fnaf1:grande == 0` y `fnaf1:estilo == 0` por defecto).

Genera:
  1. 8 texturas 128x128 pixel-art HD para los carteles y easter eggs de CAM 2B y CAM 4B:
       - poster_cam2b_freddy.png   (CAM 2B normal: Freddy Fazbear "LET'S PARTY!")
       - poster_headrip.png        (CAM 2B egg 1: Freddy arrancándose la cabeza en 3D + rostro IA)
       - poster_golden.png         (CAM 2B egg 2: Primer plano tétrico de Golden Freddy)
       - poster_reglas.png         (CAM 4B normal: "RULES FOR SAFETY" con las 6 reglas reales)
       - poster_news_1..4.png      (CAM 4B eggs 1..4: 4 recortes de periódico con fotos B&N de la pizzería 3D)
       - cinta_poster.png          (cinta adhesiva envejecida para esquinas de carteles de pasillo)
  2. Geometrías de cartel de pasillo sin marco (`geometry.fnaf1_poster_pasillo_izq` y `_der`, 19x23 px con cinta)
     y permisos en `poster_celebrate.json` y `poster_reglas.json`.
  3. 4 bloques aditivos 3D completamente nuevos:
       - fnaf1:papeles_suelo      (4 variantes: bolitas de papel 3D facetadas a mano, hojas en el piso, vaso rayado Fazbear)
       - fnaf1:notas_pared        (4 variantes: hojas y notas inclinadas pegadas con cinta en la pared)
       - fnaf1:estrellas_esquina  (2 variantes: racimos de estrellas colgantes de papel con hilos del techo)
       - fnaf1:cables_colgantes   (2 variantes: mazos 3D de cables eléctricos negros colgando en la esquina)

Uso:
    python tools/fnaf1_cam2b_4b_assets.py [--preview RUTA.png]
"""

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parent
sys.path.insert(0, str(AQUI))

import fnaf1_v9_tex as T  # noqa: E402
from fnaf1_v9_modelos import (  # noqa: E402
    Atlas, C, todas, caras, hueso, geometria, bloque, mat, l_plastico, l_papel, l_acero,
)
import fnaf1_v9_preview as PV  # noqa: E402
import fnaf1_posar as POS  # noqa: E402
import fnaf1_estructura_v5 as PL  # noqa: E402

MOD = ROOT / "mod-fnaf1"
BP = MOD / "BP"
RP = MOD / "RP"
TEX_BLK = RP / "textures" / "fnaf1" / "blocks"
REF_AI = ROOT / "referencia" / "custom_night_portraits_ai.png"
REF_POSTER_2B_AI = ROOT / "referencia" / "poster_cam2b_freddy_ai.png"


# ─────────────────────────────────────────────────────────────
# 0. Helpers pixel-art y tipografía nítida 3x5 / 4x5
# ─────────────────────────────────────────────────────────────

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
    "N": ["110", "101", "101", "101", "101"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "111", "011"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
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
    ":": ["000", "010", "000", "010", "000"],
    " ": ["00", "00", "00", "00", "00"],
}


def draw_px_text(draw, text, x, y, fill, scale=1, spacing=1, shadow=None):
    cx = x
    for ch in text.upper():
        glyph = FONT_3X5.get(ch, FONT_3X5[" "])
        gw = len(glyph[0])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px = cx + rx * scale
                    py = y + ry * scale
                    if shadow is not None:
                        draw.rectangle([px + scale, py + scale, px + 2 * scale - 1, py + 2 * scale - 1], fill=shadow)
                    draw.rectangle([px, py, px + scale - 1, py + scale - 1], fill=fill)
        cx += (gw + spacing) * scale
    return cx - x


def measure_px_text(text, scale=1, spacing=1):
    w = 0
    for i, ch in enumerate(text.upper()):
        glyph = FONT_3X5.get(ch, FONT_3X5[" "])
        w += len(glyph[0]) * scale
        if i + 1 < len(text):
            w += spacing * scale
    return w


def draw_px_text_centered(draw, text, cx, y, fill, scale=1, spacing=1, shadow=None):
    w = measure_px_text(text, scale, spacing)
    return draw_px_text(draw, text, int(round(cx - w / 2)), y, fill, scale, spacing, shadow)


def _rgb_to_hsv(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    df = mx - mn
    h = np.zeros_like(mx)
    mr = (df > 1e-6) & (mx == r)
    mg = (df > 1e-6) & (mx == g) & (~mr)
    mb = (df > 1e-6) & (~mr) & (~mg)
    h[mr] = ((g[mr] - b[mr]) / df[mr]) % 6.0
    h[mg] = ((b[mg] - r[mg]) / df[mg]) + 2.0
    h[mb] = ((r[mb] - g[mb]) / df[mb]) + 4.0
    h = h / 6.0
    s = np.where(mx > 1e-6, df / np.maximum(mx, 1e-6), 0.0)
    return h, s, mx


def _hsv_to_rgb(h, s, v):
    h6 = (h % 1.0) * 6.0
    i = np.floor(h6).astype(np.int32)
    f = h6 - i
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    r = np.choose(i % 6, [v, q, p, p, t, v])
    g = np.choose(i % 6, [t, v, v, q, p, p])
    b = np.choose(i % 6, [p, p, t, v, v, q])
    return np.stack([r, g, b], axis=-1)


def _hollow_socket(arr, x0, y0, x1, y1, rim=6):
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    rx, ry = 0.5 * (x1 - x0), 0.5 * (y1 - y0)
    dx = np.maximum(0.0, np.abs(xx - cx) - max(1.0, rx - 3.0))
    dy = np.maximum(0.0, np.abs(yy - cy) - max(1.0, ry - 3.0))
    dist = np.hypot(dx, dy) - 3.0
    factor = np.clip(dist / float(rim), 0.0, 1.0) ** 1.35
    arr[..., :3] *= factor[..., None]
    return arr


def _weather_paper(im, seed=101, grain=7.0, vig=0.22, creases=True):
    """Envejecimiento realista de papel/póster de 1987 (grano fino, dobleces y viñeta)."""
    rng = np.random.default_rng(seed)
    arr = np.array(im.convert("RGB"), dtype=np.float64)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    # Grano de papel
    arr += rng.normal(0.0, grain, (h, w, 1))
    # Suciedad suave baja frecuencia
    grime = T.fbm(w, h, seed + 7, base=3, octavas=3)
    arr *= (0.90 + 0.16 * grime)[..., None]
    if creases:
        # Doblez horizontal suave y arruga diagonal sutil
        cy = h // 2 + int(rng.integers(-6, 7))
        arr[cy:cy + 1, :] *= 0.84
        arr[cy + 1:cy + 2, :] *= 1.05
    # Viñeta de borde quemado por humedad
    nx = (xx - w * 0.5) / (w * 0.54)
    ny = (yy - h * 0.5) / (h * 0.54)
    v = np.clip(1.05 - vig * (nx * nx + ny * ny), 0.45, 1.0)
    arr *= v[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _render_freddy_custom_pose(rec, freddy, bone_rot, bone_pos, cam, target, size=(256, 256), fov=42, fondo=(0, 0, 0),
                               oscuro=None, filtro=None):
    """Renderiza nuestro Freddy 3D real con una pose personalizada de huesos."""
    g0 = freddy.geos[0]
    huesos = {b["name"]: b for b in g0["bones"]}
    tw, th_ = g0["description"]["texture_width"], g0["description"]["texture_height"]
    caras_list = []

    def tr(p, nombre):
        q = p
        while nombre:
            b = huesos[nombre]
            if nombre in bone_rot and any(bone_rot[nombre]):
                q = PV._rot_eje(q, b["pivot"], bone_rot[nombre])
            if nombre in bone_pos:
                d = bone_pos[nombre]
                q = (q[0] + d[0], q[1] + d[1], q[2] + d[2])
            nombre = b.get("parent")
        return q

    for b in g0["bones"]:
        if filtro is not None and b["name"] not in filtro:
            continue
        for c in b.get("cubes", []):
            for cara, f in c["uv"].items():
                esq = PV._esquinas(c["origin"], c["size"], cara)
                if c.get("rotation"):
                    esq = [PV._rot_eje(p, c["pivot"], c["rotation"]) for p in esq]
                esq = [tr(p, b["name"]) for p in esq]
                # yaw=0 -> frente mira hacia +Z (th=180 => x'=-x, z'=-z)
                vw = [(-x / 16.0, y / 16.0, -z / 16.0) for x, y, z in esq]
                u, v = f["uv"]
                w, h = f["uv_size"]
                caras_list.append(dict(
                    v=vw, uv=(u / tw, v / th_, (u + w) / tw, (v + h) / th_),
                    tex=freddy.key, cara=cara, metodo="alpha_test", fd=True, pos=POS.LEJOS,
                ))

    yaw, pitch = POS.mirar(cam, target)
    img = POS.dibujar(rec, [(caras_list, [])], cam, yaw, pitch, size, fov=fov, fondo=fondo, oscuro=oscuro)
    return img


def _render_scene_photo(esc, region, cam, target, size=(72, 48), fov=56, sepia=True):
    """Toma una fotografía B&N/sepia con grano halftone de nuestra propia pizzería 3D."""
    yaw, pitch = POS.mirar(cam, target)
    raw = esc.render(cam, yaw, pitch, size=(size[0] * 2, size[1] * 2), luz=True, ambiente=0.22,
                     fov=fov, fondo=(8, 8, 10), region=region)
    im = raw.resize(size, Image.Resampling.LANCZOS).convert("L")
    arr = np.array(im, dtype=np.float64)
    # Estirar contraste tipo foto de periódico 1987
    p5, p95 = np.percentile(arr, [6, 96])
    if p95 > p5 + 5:
        arr = np.clip((arr - p5) / (p95 - p5) * 235.0, 0, 255)
    # Trama halftone sutil (Bayer 2x2)
    h, w = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    bayer = (((yy & 1) * 2 + (xx & 1)) - 1.5) * 14.0
    arr = np.clip(arr + bayer, 12, 232)
    if sepia:
        rgb = np.stack([arr * 0.96, arr * 0.91, arr * 0.78], axis=-1)
    else:
        rgb = np.stack([arr, arr, arr], axis=-1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


# ─────────────────────────────────────────────────────────────
# 1. CARTELES Y EASTER EGGS HD (128x128) — CAM 2B y CAM 4B
# ─────────────────────────────────────────────────────────────

def generar_poster_cam2b_freddy(rec=None, freddy_3d=None, fr_crop=None):
    """Genera `poster_cam2b_freddy.png` (128x128) usando el retrato voxel-pixel unificado IA."""
    W, H = 128, 128
    if REF_POSTER_2B_AI.is_file():
        im_raw = Image.open(REF_POSTER_2B_AI).convert("RGB")
        # Encaje uniforme 120x120 en (4, 1): deja ~2 px de cortina sobre el sombrero y
        # ambos botones negros completamente visibles sobre la franja inferior (y=114).
        art_120 = im_raw.resize((120, 120), Image.Resampling.LANCZOS)
        art_120 = ImageEnhance.Sharpness(art_120).enhance(1.18)
        im_2b = Image.new("RGB", (W, H), (22, 10, 36))
        im_2b.paste(art_120, (4, 1))
        d = ImageDraw.Draw(im_2b)
        # Estrellas doradas solo en las zonas libres de la cortina (sin tocar orejas ni micrófono)
        for sx, sy, sr in ((15, 34, 3), (112, 36, 3), (20, 56, 2), (109, 55, 2)):
            d.line([(sx - sr, sy), (sx + sr, sy)], fill=(238, 206, 98))
            d.line([(sx, sy - sr), (sx, sy + sr)], fill=(238, 206, 98))
            d.point((sx, sy), fill=(255, 245, 190))
        grain, vig = 4.2, 0.20
    else:
        # Fallback legado (3D + cabeza IA) si faltara la referencia unificada
        bg = np.zeros((H, W, 3), dtype=np.float64)
        for x in range(W):
            fold = 0.65 + 0.35 * math.sin(x * 0.48)
            bg[:, x, 0] = 36 * fold
            bg[:, x, 1] = 16 * fold
            bg[:, x, 2] = 62 * fold
        yy, xx = np.mgrid[0:H, 0:W]
        spot = np.exp(-(((xx - 64) / 48.0) ** 2 + ((yy - 68) / 52.0) ** 2))
        bg += spot[..., None] * np.array([52.0, 28.0, 62.0])
        im_2b = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im_2b)
        for sx, sy, sr in ((14, 34, 3), (112, 38, 3), (22, 62, 2), (108, 68, 2)):
            d.line([(sx - sr, sy), (sx + sr, sy)], fill=(238, 206, 98))
            d.line([(sx, sy - sr), (sx, sy + sr)], fill=(238, 206, 98))
            d.point((sx, sy), fill=(255, 245, 190))
        if rec is None:
            rec = PV.Recursos(str(MOD))
        if freddy_3d is None:
            freddy_3d = POS.Actor(str(MOD), "freddy", rec)
        body_stage = _render_freddy_custom_pose(
            rec, freddy_3d,
            bone_rot={
                "torso": [4, -12, 0], "head": [-5, 10, 4], "jaw": [6, 0, 0],
                "arm_r": [-42, 10, 18], "forearm_r": [-48, -18, 0], "hand_r": [0, 0, -10],
                "arm_l": [-14, -8, -16], "forearm_l": [-20, 8, 0],
            },
            bone_pos={}, cam=(0.15, 2.22, 2.55), target=(0.0, 2.02, 0.0),
            size=(128, 128), fov=45, fondo=(0, 255, 0),
        )
        b_arr = np.array(body_stage)
        mask_3d = ~((b_arr[..., 0] < 12) & (b_arr[..., 1] > 240) & (b_arr[..., 2] < 12))
        canvas_2b = np.array(im_2b)
        shift_y = 14
        for y in range(H):
            sy = y - shift_y
            if 0 <= sy < H:
                m = mask_3d[sy]
                canvas_2b[y, m] = b_arr[sy, m]
        im_2b = Image.fromarray(canvas_2b)
        if fr_crop is not None:
            fr_head_sz = fr_crop.resize((66, 62), Image.Resampling.LANCZOS)
            im_2b.paste(fr_head_sz, (31, 22), fr_head_sz)
        grain, vig = 6.0, 0.26

    # Banner superior "LET'S PARTY!" + borde retro envejecido
    d = ImageDraw.Draw(im_2b)
    d.rectangle([4, 4, 123, 21], fill=(134, 22, 26))
    d.rectangle([4, 21, 123, 22], fill=(224, 182, 74))
    d.rectangle([4, 4, 123, 5], fill=(224, 182, 74))
    draw_px_text_centered(d, "LET'S PARTY!", 64, 8, fill=(252, 224, 102), scale=2, spacing=1, shadow=(54, 12, 14))
    # Franja inferior discreta
    d.rectangle([4, 114, 123, 123], fill=(22, 14, 28))
    draw_px_text_centered(d, "FREDDY FAZBEAR'S", 64, 117, fill=(224, 188, 108), scale=1, spacing=1)
    # Borde exterior del póster
    d.rectangle([0, 0, 127, 127], outline=(206, 194, 166), width=3)
    d.rectangle([3, 3, 124, 124], outline=(42, 26, 22), width=1)
    im_2b = _weather_paper(im_2b, seed=2001, grain=grain, vig=vig, creases=False)
    im_2b.save(TEX_BLK / "poster_cam2b_freddy.png")
    return im_2b


def generar_carteles_hd():
    """Genera los 8 carteles HD (128x128) + cinta adhesiva en RP/textures/fnaf1/blocks/."""
    assert REF_AI.is_file(), f"Falta retrato IA: {REF_AI}"
    ai_sheet = Image.open(REF_AI).convert("RGB")
    sw, sh = ai_sheet.size
    ai_freddy = ai_sheet.crop((0, 0, sw // 2, sh // 2)).resize((512, 512), Image.Resampling.NEAREST)

    rec = PV.Recursos(str(MOD))
    freddy_3d = POS.Actor(str(MOD), "freddy", rec)

    # ── 1A. `poster_cam2b_freddy.png` (CAM 2B Normal: Freddy "LET'S PARTY!") ──
    W, H = 128, 128
    yy, xx = np.mgrid[0:H, 0:W]
    # Extraer recorte de cabeza IA (usado también en poster_reglas y poster_news_1)
    fr_arr = np.array(ai_freddy)
    fr_mask = ~((fr_arr[..., 0] < 15) & (fr_arr[..., 1] < 15) & (fr_arr[..., 2] < 18))
    fr_rgba = np.dstack([fr_arr, (fr_mask.astype(np.uint8) * 255)])
    ys, xs = np.where(fr_mask)
    fr_crop = Image.fromarray(fr_rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1], "RGBA")

    generar_poster_cam2b_freddy(rec=rec, freddy_3d=freddy_3d, fr_crop=fr_crop)

    # ── 1B. `poster_headrip.png` (CAM 2B Egg 1: Freddy arrancándose la cabeza!) ──
    # Fondo tétrico negro-violáceo de pasillo oscuro con haz de luz cenital angosto
    hr_bg = np.zeros((H, W, 3), dtype=np.float64)
    hr_spot = np.exp(-(((xx - 64) / 40.0) ** 2 + ((yy - 56) / 48.0) ** 2))
    hr_bg[..., 0] = 10 + 26 * hr_spot
    hr_bg[..., 1] = 8 + 18 * hr_spot
    hr_bg[..., 2] = 16 + 30 * hr_spot
    im_hr = Image.fromarray(np.clip(hr_bg, 0, 255).astype(np.uint8))

    # Renderizar cuerpo + cuello metálico + AMBOS BRAZOS DE FREDDY 3D abiertos agarrando los costados externos de su cabeza!!
    rip_pose = {
        "torso": [6, 0, 0],
        "head": [-12, 4, 10],
        "jaw": [34, 0, 0],
        # Codos abiertos hacia afuera (-Z en arm_r / +Z en arm_l) y manos cerrándose en los costados de la máscara!
        "arm_r": [-124, -18, 12],
        "forearm_r": [-42, 44, -22],
        "hand_r": [12, 24, -18],
        "fingers_r": [-32, 0, 0],
        "arm_l": [-122, 18, -12],
        "forearm_l": [-42, -44, 22],
        "hand_l": [12, -24, 18],
        "fingers_l": [-32, 0, 0],
    }
    rip_3d = _render_freddy_custom_pose(
        rec, freddy_3d,
        bone_rot=rip_pose,
        bone_pos={
            "head": [0.0, 3.6, 0.0],  # Cabeza separada hacia arriba revelando el cuello/endo!
        },
        cam=(0.0, 2.38, 2.42), target=(0.0, 2.28, 0.0),
        size=(128, 128), fov=46, fondo=(0, 255, 0), oscuro=0.58,
    )
    r3_arr = np.array(rip_3d)
    r3_mask = ~((r3_arr[..., 0] < 12) & (r3_arr[..., 1] > 240) & (r3_arr[..., 2] < 12))

    # Primero pegamos torso + cuello + hombros + brazos traseros
    hr_canvas = np.array(im_hr, dtype=np.float64)
    # Oscurecer un poco el render 3D para atmósfera opresiva
    r3_dark = np.clip((r3_arr.astype(np.float64) / 255.0) ** 1.18 * 255.0, 0, 255)
    hr_canvas[r3_mask] = r3_dark[r3_mask]

    # Preparar cabeza IA de Freddy en modo TERROR: cuencas vacías + pupilas blancas punzantes + inclinada!
    f_arr = np.array(ai_freddy, dtype=np.float64)
    f_bg = (f_arr[..., 0] < 15) & (f_arr[..., 1] < 15) & (f_arr[..., 2] < 18)
    f_arr[f_bg] = 0.0
    # Vaciar ojos y oscurecer mandíbula
    f_arr = _hollow_socket(f_arr, 158, 245, 231, 289, rim=8)
    f_arr = _hollow_socket(f_arr, 285, 245, 358, 289, rim=8)
    # Pupilas blancas diminutas y siniestras clavando la mirada
    hy, hx = np.mgrid[0:512, 0:512]
    for pcx, pcy in ((195, 268), (321, 268)):
        dist = np.hypot(hx - pcx, hy - pcy)
        glow = np.exp(-0.5 * (dist / 8.5) ** 2) * 120.0
        core = np.clip((5.5 - dist) / 2.0, 0.0, 1.0) * 255.0
        f_arr[..., 0] = np.clip(f_arr[..., 0] + glow + core, 0, 255)
        f_arr[..., 1] = np.clip(f_arr[..., 1] + glow + core, 0, 255)
        f_arr[..., 2] = np.clip(f_arr[..., 2] + glow * 1.1 + core, 0, 255)
    # Desaturar y oscurecer ligeramente para horror FNAF 1
    fh, fs, fv = _rgb_to_hsv(f_arr / 255.0)
    f_arr = _hsv_to_rgb(fh, fs * 0.80, np.clip(fv ** 1.18 * 0.96, 0, 1)) * 255.0
    f_rgba = np.dstack([np.clip(f_arr, 0, 255).astype(np.uint8), ((~f_bg).astype(np.uint8) * 255)])
    fy, fx_ = np.where(~f_bg)
    f_head_im = Image.fromarray(f_rgba[fy.min():fy.max() + 1, fx_.min():fx_.max() + 1], "RGBA")
    # Rotar ligeramente la cabeza (como si la estuviera desgarrando hacia un lado)
    f_head_rot = f_head_im.resize((72, 68), Image.Resampling.LANCZOS).rotate(9, resample=Image.Resampling.BICUBIC, expand=True)

    # Antes de pegar la cabeza, dibujar el hueco negro y cables metálicos saliendo del cuello desgarrado!
    im_hr = Image.fromarray(np.clip(hr_canvas, 0, 255).astype(np.uint8))
    d_hr = ImageDraw.Draw(im_hr)
    d_hr.rectangle([42, 74, 86, 98], fill=(8, 6, 8))
    # Columna metálica del endoesqueleto y cables tensos estirándose al arrancar la máscara
    d_hr.rectangle([58, 72, 70, 99], fill=(56, 58, 64))
    d_hr.rectangle([61, 72, 65, 99], fill=(92, 94, 102))
    for wx0, wx1, col in ((47, 51, (36, 36, 40)), (52, 55, (118, 28, 28)), (73, 76, (38, 42, 48)), (78, 82, (98, 24, 24))):
        d_hr.line([(wx0, 74), (wx1, 98)], fill=col, width=2)
    # Pegar la cabeza desgarrada arriba
    im_hr.paste(f_head_rot, (64 - f_head_rot.width // 2, 10), f_head_rot)

    # Renderizar SOLO los antebrazos/manos 3D ENCIMA de los bordes de la cabeza para que realmente la AGARREN!
    hands_3d = _render_freddy_custom_pose(
        rec, freddy_3d,
        bone_rot=rip_pose,
        bone_pos={},
        cam=(0.0, 2.38, 2.42), target=(0.0, 2.28, 0.0),
        size=(128, 128), fov=46, fondo=(0, 255, 0), oscuro=0.58,
        filtro={"forearm_r", "hand_r", "fingers_r", "thumb_r", "forearm_l", "hand_l", "fingers_l", "thumb_l"},
    )
    h3_arr = np.array(hands_3d)
    h3_mask = ~((h3_arr[..., 0] < 12) & (h3_arr[..., 1] > 240) & (h3_arr[..., 2] < 12))
    hr_final = np.array(im_hr, dtype=np.float64)
    # Aplicar sombra dura a las manos agarrando la máscara
    h3_dark = np.clip((h3_arr.astype(np.float64) / 255.0) ** 1.15 * 245.0, 0, 255)
    hr_final[h3_mask] = h3_dark[h3_mask]
    # Oscurecimiento periférico dramático (claroscuro FNAF 1)
    vig_hr = np.clip(1.16 - 0.58 * (((xx - 64) / 56.0) ** 2 + ((yy - 56) / 60.0) ** 2), 0.14, 1.0)
    hr_final *= vig_hr[..., None]
    im_hr = Image.fromarray(np.clip(hr_final, 0, 255).astype(np.uint8))
    d_hr = ImageDraw.Draw(im_hr)
    d_hr.rectangle([0, 0, 127, 127], outline=(112, 104, 92), width=3)
    d_hr.rectangle([3, 3, 124, 124], outline=(20, 16, 18), width=1)
    im_hr = _weather_paper(im_hr, seed=2002, grain=8.5, vig=0.35, creases=True)
    im_hr.save(TEX_BLK / "poster_headrip.png")

    # ── 1C. `poster_golden.png` (CAM 2B Egg 2: Golden Freddy Primer Plano Tétrico!) ──
    # Igual que la captura real que subió el usuario: cara ENORME de Golden Freddy en amarillo mostaza enfermizo,
    # cuencas negras absolutas, mandíbula abierta enseñando dientes blancos sobre vacío negro!
    gf = np.array(ai_freddy, dtype=np.float64)
    gf_bg = (gf[..., 0] < 15) & (gf[..., 1] < 15) & (gf[..., 2] < 18)
    gf[gf_bg] = 0.0
    gh, gs, gv = _rgb_to_hsv(gf / 255.0)
    pelaje = (gs > 0.16) & (gv > 0.06) & (gh < 0.20)
    gh_new = np.where(pelaje, 0.132 + (gh - 0.075) * 0.30, gh)
    gs_new = np.where(pelaje, np.clip(gs * 1.18, 0.0, 0.88), gs * 0.45)
    gv_new = np.where(pelaje, np.clip((gv ** 0.90) * 1.12, 0.0, 1.0), gv)
    gf = _hsv_to_rgb(gh_new, gs_new, gv_new) * 255.0
    # Vaciar cuencas oculares a negro absoluto
    gf = _hollow_socket(gf, 154, 242, 234, 294, rim=9)
    gf = _hollow_socket(gf, 282, 242, 362, 294, rim=9)
    # Profundizar interior de boca
    mouth = gf[345:392, 145:370]
    mouth[mouth.mean(axis=-1) < 68] *= 0.12
    gf[345:392, 145:370] = mouth
    # Enfoque sofocante (zoom fuerte a la cabeza de Golden Freddy llenando todo el póster!)
    gf_im = Image.fromarray(np.clip(gf, 0, 255).astype(np.uint8)).crop((34, 46, 478, 460))
    gf_im = gf_im.resize((126, 126), Image.Resampling.LANCZOS).rotate(-4, resample=Image.Resampling.BICUBIC, fillcolor=(8, 8, 6))
    im_gf = Image.new("RGB", (W, H), (6, 6, 4))
    im_gf.paste(gf_im, (1, 1))
    gf_arr = np.array(im_gf, dtype=np.float64)
    # Tinte mostaza-oliva de la cámara 2B + sombras laterales opresivas
    gf_spot = np.exp(-(((xx - 64) / 56.0) ** 2 + ((yy - 68) / 58.0) ** 2))
    gf_arr *= (0.20 + 0.92 * gf_spot)[..., None]
    gf_arr[..., 0] *= 1.02
    gf_arr[..., 1] *= 1.04
    gf_arr[..., 2] *= 0.72
    im_gf = Image.fromarray(np.clip(gf_arr, 0, 255).astype(np.uint8))
    d_gf = ImageDraw.Draw(im_gf)
    d_gf.rectangle([0, 0, 127, 127], outline=(94, 88, 52), width=3)
    d_gf.rectangle([3, 3, 124, 124], outline=(16, 15, 10), width=1)
    im_gf = _weather_paper(im_gf, seed=2003, grain=9.0, vig=0.38, creases=True)
    im_gf.save(TEX_BLK / "poster_golden.png")

    # ── 1D. `poster_reglas.png` (CAM 4B Normal: "RULES FOR SAFETY" con las 6 reglas reales!) ──
    im_reg = Image.new("RGB", (W, H), (226, 220, 200))
    d = ImageDraw.Draw(im_reg)
    # Borde vintage negro + doble línea roja
    d.rectangle([0, 0, 127, 127], outline=(26, 22, 20), width=4)
    d.rectangle([5, 5, 122, 122], outline=(142, 30, 32), width=2)
    # Encabezado carmesí con título nítido
    d.rectangle([7, 7, 120, 28], fill=(138, 24, 28))
    draw_px_text_centered(d, "RULES FOR", 56, 10, fill=(250, 232, 148), scale=1, spacing=1, shadow=(56, 10, 12))
    draw_px_text_centered(d, "SAFETY", 56, 19, fill=(255, 246, 205), scale=1, spacing=2, shadow=(56, 10, 12))
    # Mini cabeza IA de Freddy en el sello superior derecho del cartel de reglas!
    mini_fr = fr_crop.resize((18, 17), Image.Resampling.LANCZOS)
    im_reg.paste(mini_fr, (100, 9), mini_fr)
    # Las 6 reglas reales de FNAF 1, perfectamente legibles en 128x128!
    reglas = [
        "1. DON'T RUN",
        "2. DON'T YELL",
        "3. DON'T SCREAM",
        "4. DON'T POOP ON FLOOR",
        "5. STAY CLOSE TO MOM",
        "6. DON'T TOUCH FREDDY",
    ]
    y_r = 35
    for idx, linea in enumerate(reglas):
        # Viñeta roja pequeña
        d.rectangle([10, y_r + 1, 12, y_r + 3], fill=(158, 28, 30))
        # Regla #6 ligeramente más remarcada (guiño clásico de FNAF 1!)
        col = (128, 18, 20) if idx == 5 else (32, 28, 26)
        draw_px_text(d, linea, 16, y_r, fill=col, scale=1, spacing=1)
        # Línea divisoria tenue
        d.line([(10, y_r + 9), (117, y_r + 9)], fill=(196, 188, 168))
        y_r += 12
    # Pie del cartel + mancha de café sutil
    d.rectangle([8, 109, 119, 120], fill=(34, 30, 32))
    draw_px_text_centered(d, "FREDDY FAZBEAR'S PIZZA", 64, 112, fill=(238, 214, 148), scale=1, spacing=1)
    # Anillo de mancha vieja en esquina vacía (sin tapar la regla #6!)
    d.ellipse([94, 34, 114, 54], outline=(188, 168, 134), width=2)
    im_reg = _weather_paper(im_reg, seed=2004, grain=5.5, vig=0.20, creases=True)
    im_reg.save(TEX_BLK / "poster_reglas.png")

    # ── 1E. `poster_news_1..4.png` (CAM 4B Eggs 1..4: 4 Periódicos con FOTOS REALES de nuestra Pizzería 3D!) ──
    esc_foto, _ = PV.Escena(rec), None
    g_map, luces_of = PL.construir_grid()
    for pos_c, (ident, st) in g_map.items():
        if ident != "minecraft:air":
            esc_foto.poner(pos_c, ident, dict(st))
    for x, y, z, dia, noche, _ in PL.LUCES:
        lv = max(5, dia // 2)
        esc_foto.poner((x, y, z), f"minecraft:light_block_{lv}")
    lx0, ly0, lz0, lx1, ly1, lz1 = PL.LOTE
    reg_all = ((lx0, ly0, lz0), (lx1, ly1, lz1))
    esc_foto.calcular_luz(reg_all)

    # Foto 1: Pasillo oscuro con silueta de Freddy al fondo!
    foto_1 = _render_scene_photo(esc_foto, reg_all, (16.5, 2.5, 43.0), (16.5, 2.1, 51.0), size=(56, 44), fov=52)
    # Superponer silueta oscura del cuerpo 3D de Freddy al fondo de la foto 1
    d_f1 = ImageDraw.Draw(foto_1)
    fr_sil = fr_crop.resize((22, 21), Image.Resampling.LANCZOS).convert("L")
    fr_sil_arr = np.array(fr_sil, dtype=np.float64) * 0.42
    fr_sil_rgb = np.stack([fr_sil_arr * 0.95, fr_sil_arr * 0.90, fr_sil_arr * 0.78], axis=-1).astype(np.uint8)
    foto_1.paste(Image.fromarray(fr_sil_rgb), (18, 10), fr_crop.resize((22, 21), Image.Resampling.LANCZOS))
    d_f1.rectangle([23, 29, 34, 43], fill=(22, 20, 18))

    # Foto 2: Puerta del Backstage con 5 siluetas pequeñas de niños!
    foto_2 = _render_scene_photo(esc_foto, reg_all, (14.8, 2.6, 8.2), (9.0, 2.0, 3.0), size=(56, 44), fov=56)
    d_f2 = ImageDraw.Draw(foto_2)
    for k, sx in enumerate((10, 18, 26, 34, 42)):
        sy = 24 + (k % 2) * 2
        d_f2.ellipse([sx - 3, sy - 6, sx + 3, sy], fill=(18, 17, 15))
        d_f2.rectangle([sx - 3, sy, sx + 3, sy + 12], fill=(18, 17, 15))
        # Lágrimas tenues
        d_f2.point((sx - 1, sy - 2), fill=(195, 190, 170))
        d_f2.point((sx + 1, sy - 2), fill=(195, 190, 170))

    # Foto 3: Primer plano B&N siniestro de Freddy con manchas oscuras bajo los ojos (Sanitation!)
    f3_gray = im_hr.crop((18, 8, 110, 80)).resize((56, 44), Image.Resampling.LANCZOS).convert("L")
    f3_arr = np.array(f3_gray, dtype=np.float64)
    f3_rgb = np.stack([f3_arr * 0.96, f3_arr * 0.90, f3_arr * 0.78], axis=-1).astype(np.uint8)
    foto_3 = Image.fromarray(f3_rgb)

    # Foto 4: Show Stage (CAM 1A) abandonado y penumbroso!
    foto_4 = _render_scene_photo(esc_foto, reg_all, (31.5, 4.8, 15.5), (27.5, 3.0, 4.5), size=(56, 44), fov=54)

    newspapers = [
        (
            "poster_news_1.png",
            "KIDS VANISH AT",
            "LOCAL PIZZERIA",
            "BODIES NOT FOUND",
            foto_1,
            ["TWO LOCAL KIDS", "LURED TO BACK", "ROOM LATE AT", "NIGHT. SUSPECT", "CAPTURED ON", "VIDEO CAMERA."],
            2011,
        ),
        (
            "poster_news_2.png",
            "FIVE CHILDREN",
            "REPORTED MISSING",
            "SUSPECT CONVICTED",
            foto_2,
            ["FIVE KIDS NOW", "LINKED TO THE", "INCIDENT AT", "FREDDY'S. THE", "BODIES WERE", "NEVER FOUND."],
            2012,
        ),
        (
            "poster_news_3.png",
            "PIZZERIA FACES",
            "SHUTDOWN THREAT",
            "SANITATION ALERT",
            foto_3,
            ["FOUL ODOR AND", "BLOOD AROUND", "MASCOT EYES", "AND MOUTHS", "REPORTED BY", "LOCAL PARENTS."],
            2013,
        ),
        (
            "poster_news_4.png",
            "LOCAL PIZZERIA",
            "TO CLOSE SOON",
            "BY YEAR'S END",
            foto_4,
            ["AFTER YEARS OF", "STRUGGLE SINCE", "THE TRAGEDY,", "FREDDY'S WILL", "CLOSE DOORS", "PERMANENTLY."],
            2014,
        ),
    ]

    for fname, hl1, hl2, sub, foto, lines, seed in newspapers:
        im_n = Image.new("RGB", (W, H), (206, 196, 168))
        dn = ImageDraw.Draw(im_n)
        # Borde de recorte de periódico envejecido
        dn.rectangle([0, 0, 127, 127], outline=(48, 42, 34), width=3)
        dn.rectangle([4, 4, 123, 123], outline=(78, 68, 56), width=1)
        # Cabecera tipo periódico de 1987
        dn.rectangle([6, 6, 121, 13], fill=(42, 38, 32))
        draw_px_text_centered(dn, "DAILY GAZETTE  1987", 64, 7, fill=(216, 206, 178), scale=1, spacing=1)
        # Titular grande en negro
        draw_px_text_centered(dn, hl1, 64, 17, fill=(24, 20, 18), scale=1, spacing=1)
        draw_px_text_centered(dn, hl2, 64, 24, fill=(24, 20, 18), scale=1, spacing=1)
        dn.line([(8, 31), (119, 31)], fill=(38, 34, 28), width=2)
        draw_px_text_centered(dn, sub, 64, 35, fill=(96, 24, 22), scale=1, spacing=1)
        dn.line([(8, 42), (119, 42)], fill=(90, 82, 68), width=1)

        # Foto B&N halftone en caja izquierda + columna de texto a la derecha
        dn.rectangle([7, 46, 64, 91], fill=(24, 22, 18))
        im_n.paste(foto, (8, 47))
        # Columna derecha de texto legible pixelado
        ty = 47
        for ln in lines:
            draw_px_text(dn, ln, 68, ty, fill=(36, 32, 26), scale=1, spacing=1)
            ty += 7
        # Columnas inferiores de texto de periódico (líneas finas realistas)
        dn.line([(8, 95), (119, 95)], fill=(86, 78, 66), width=1)
        rng_n = np.random.default_rng(seed + 50)
        for col_x in (8, 46, 84):
            for row_i in range(4):
                ry = 99 + row_i * 5
                seg_w = int(rng_n.integers(24, 34))
                dn.rectangle([col_x, ry, col_x + seg_w, ry + 1], fill=(48, 44, 38))
                dn.rectangle([col_x, ry + 2, col_x + max(10, seg_w - 6), ry + 2], fill=(92, 84, 72))
        im_n = _weather_paper(im_n, seed=seed, grain=7.5, vig=0.28, creases=True)
        im_n.save(TEX_BLK / fname)

    # ── 1F. `cinta_poster.png` (16x16 cinta masking tape para esquinas de carteles) ──
    cinta = T.Lienzo(16, 16, (214, 198, 152))
    cinta.mult(0.92 + 0.14 * T.fbm(16, 16, 2099, base=3, octavas=2))
    cinta.ruido(3.5, 2100)
    cinta.bisel(0, 0, 15, 15, 1.06, 0.86)
    cinta.imagen().save(TEX_BLK / "cinta_poster.png")

    print("OK: 8 carteles HD (128x128) + cinta_poster.png generados")


# ─────────────────────────────────────────────────────────────
# 2. GEOMETRÍAS DE CARTEL DE PASILLO (19x23 px con cinta 3D)
# ─────────────────────────────────────────────────────────────

def _geo_poster_pasillo(ident, ox):
    """Cartel vertical de pasillo sin marco (18x22 px) separado limpiamente de las paredes, con 4 cintas 3D."""
    w, h = 18.0, 22.0
    oy = -2.5
    oz = 7.15
    cubos = [
        # Hoja del cartel separada 0.40 px de la pared trasera (z=7.15..7.60 -> cero Z-fighting!)
        C([ox, oy, oz], [w, h, 0.45], caras(
            n=(0, 0, 64, 64),
            s=(0, 0, 4, 4),
            e=(0, 0, 2, 64),
            w=(62, 0, 2, 64),
            u=(0, 0, 64, 2),
            d=(0, 62, 64, 2),
        )),
        # 4 tiras diagonales de cinta adhesiva contenidas dentro de las esquinas del cartel (jamás tocan la pared!)
        C([ox + 0.1, oy + h - 1.4, oz - 0.12], [2.6, 0.9, 0.2], todas([(0, 0, 16, 16), "cinta"]),
          rot=[0, 0, 28], piv=[ox + 1.4, oy + h - 0.95, oz]),
        C([ox + w - 2.7, oy + h - 1.4, oz - 0.12], [2.6, 0.9, 0.2], todas([(0, 0, 16, 16), "cinta"]),
          rot=[0, 0, -26], piv=[ox + w - 1.4, oy + h - 0.95, oz]),
        C([ox + 0.1, oy + 0.4, oz - 0.12], [2.4, 0.85, 0.2], todas([(0, 0, 16, 16), "cinta"]),
          rot=[0, 0, -24], piv=[ox + 1.3, oy + 0.8, oz]),
        C([ox + w - 2.5, oy + 0.4, oz - 0.12], [2.4, 0.85, 0.2], todas([(0, 0, 16, 16), "cinta"]),
          rot=[0, 0, 24], piv=[ox + w - 1.3, oy + 0.8, oz]),
    ]
    return geometria(ident, 64, 64, [hueso("poster", cubos, piv=(0, 8, 7.4))],
                     extra={"visible_bounds_width": 2.5, "visible_bounds_height": 2.5, "visible_bounds_offset": [0, 0.5, 0]})


def actualizar_bloques_poster():
    """Actualiza poster_celebrate.json y poster_reglas.json manteniendo 100% compatibilidad con la oficina."""
    # IMPORTANTE (verificado empíricamente en Bedrock 1.26 con archivador_oficina):
    # En geometría de bloque Bedrock con north (rot_y=0): JSON +X = Mundo -X (Oeste), JSON -X = Mundo +X (Este).
    # - CAM 2B en (15,3,51): muro Oeste en X=14 está en JSON +X=+8.0 -> dejar margen libre (+6.5 max) y abrir hacia -X (-11.5)!
    # - CAM 4B en (39,3,51): muro Este en X=40 está en JSON -X=-8.0 -> dejar margen libre (-6.5 min) y abrir hacia +X (+11.5)!
    g_izq = _geo_poster_pasillo("geometry.fnaf1_poster_pasillo_izq", -11.5)  # JSON X: -11.5 .. +6.5 (1.5 px libre de X=14!)
    g_der = _geo_poster_pasillo("geometry.fnaf1_poster_pasillo_der", -6.5)   # JSON X:  -6.5 .. +11.5 (1.5 px libre de X=40!)
    (RP / "models" / "blocks" / "fnaf1_poster_pasillo_izq.geo.json").write_text(json.dumps(g_izq, indent=2), encoding="utf-8")
    (RP / "models" / "blocks" / "fnaf1_poster_pasillo_der.geo.json").write_text(json.dumps(g_der, indent=2), encoding="utf-8")

    # 1) BP/blocks/poster_celebrate.json
    pc_path = BP / "blocks" / "poster_celebrate.json"
    pc = json.loads(pc_path.read_text(encoding="utf-8"))
    pc["minecraft:block"]["description"]["states"] = {
        "fnaf1:variante": [0, 1, 2],
        "fnaf1:grande": [0, 1, 2],
        "fnaf1:estilo": [0, 1],
    }
    pc["minecraft:block"]["components"]["minecraft:material_instances"] = {
        "*": {"texture": "fnaf1_poster_celebrate", "render_method": "opaque"},
        "cinta": {"texture": "fnaf1_cinta_poster", "render_method": "opaque"},
    }
    perms_pc = [
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'north'",
         "components": {"minecraft:transformation": {"rotation": [0, 0, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'east'",
         "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'south'",
         "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'west'",
         "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
        {"condition": "q.block_state('fnaf1:grande') == 0",
         "components": {"minecraft:geometry": "geometry.fnaf1_poster"}},
        {"condition": "q.block_state('fnaf1:grande') == 1",
         "components": {"minecraft:geometry": "geometry.fnaf1_poster_pasillo_izq"}},
        {"condition": "q.block_state('fnaf1:grande') == 2",
         "components": {"minecraft:geometry": "geometry.fnaf1_poster_pasillo_der"}},
        {"condition": "q.block_state('fnaf1:variante') == 0 && q.block_state('fnaf1:estilo') == 0",
         "components": {"minecraft:material_instances": {
             "*": {"texture": "fnaf1_poster_celebrate", "render_method": "opaque"},
             "cinta": {"texture": "fnaf1_cinta_poster", "render_method": "opaque"},
         }}},
        {"condition": "q.block_state('fnaf1:variante') == 0 && q.block_state('fnaf1:estilo') == 1",
         "components": {"minecraft:material_instances": {
             "*": {"texture": "fnaf1_poster_cam2b_freddy", "render_method": "opaque"},
             "cinta": {"texture": "fnaf1_cinta_poster", "render_method": "opaque"},
         }}},
        {"condition": "q.block_state('fnaf1:variante') == 1",
         "components": {"minecraft:material_instances": {
             "*": {"texture": "fnaf1_poster_headrip", "render_method": "opaque"},
             "cinta": {"texture": "fnaf1_cinta_poster", "render_method": "opaque"},
         }}},
        {"condition": "q.block_state('fnaf1:variante') == 2",
         "components": {"minecraft:material_instances": {
             "*": {"texture": "fnaf1_poster_golden", "render_method": "opaque"},
             "cinta": {"texture": "fnaf1_cinta_poster", "render_method": "opaque"},
         }}},
    ]
    pc["minecraft:block"]["permutations"] = perms_pc
    pc_path.write_text(json.dumps(pc, indent=2), encoding="utf-8")

    # 2) BP/blocks/poster_reglas.json
    pr_path = BP / "blocks" / "poster_reglas.json"
    pr = json.loads(pr_path.read_text(encoding="utf-8"))
    pr["minecraft:block"]["description"]["states"] = {
        "fnaf1:variante": [0, 1, 2, 3, 4, 5, 6],
        "fnaf1:grande": [0, 1, 2],
    }
    pr["minecraft:block"]["components"]["minecraft:material_instances"] = {
        "*": {"texture": "fnaf1_poster_reglas", "render_method": "opaque"},
        "cinta": {"texture": "fnaf1_cinta_poster", "render_method": "opaque"},
    }
    perms_pr = [
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'north'",
         "components": {"minecraft:transformation": {"rotation": [0, 0, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'east'",
         "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'south'",
         "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'west'",
         "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
        {"condition": "q.block_state('fnaf1:grande') == 0",
         "components": {"minecraft:geometry": "geometry.fnaf1_poster"}},
        {"condition": "q.block_state('fnaf1:grande') == 1",
         "components": {"minecraft:geometry": "geometry.fnaf1_poster_pasillo_izq"}},
        {"condition": "q.block_state('fnaf1:grande') == 2",
         "components": {"minecraft:geometry": "geometry.fnaf1_poster_pasillo_der"}},
    ]
    var_tex = [
        (0, "fnaf1_poster_reglas"),
        (1, "fnaf1_poster_news_1"),
        (2, "fnaf1_poster_news_2"),
        (3, "fnaf1_poster_news_3"),
        (4, "fnaf1_poster_news_4"),
        (5, "fnaf1_poster_crying"),
        (6, "fnaf1_poster_itsme"),
    ]
    for v, tx in var_tex:
        perms_pr.append({
            "condition": f"q.block_state('fnaf1:variante') == {v}",
            "components": {"minecraft:material_instances": {
                "*": {"texture": tx, "render_method": "opaque"},
                "cinta": {"texture": "fnaf1_cinta_poster", "render_method": "opaque"},
            }},
        })
    pr["minecraft:block"]["permutations"] = perms_pr
    pr_path.write_text(json.dumps(pr, indent=2), encoding="utf-8")
    print("OK: Geometrías de cartel de pasillo y estados actualizados")


# ─────────────────────────────────────────────────────────────
# 3. PROPS 3D ADITIVOS (Bedrock 1.21.90) PARA CAM 2B Y CAM 4B
# ─────────────────────────────────────────────────────────────

def _bolita_papel_3d(cx, cz, escala, uv_claro, uv_oscuro, seed=0):
    """
    Construye UNA bolita de papel arrugado 3D a mano usando 3 sub-cubos facetados y rotados
    a ángulos orgánicos distintos para que tenga silueta irregular y arrugada real en Minecraft!
    """
    rng = np.random.default_rng(seed)
    s = escala
    ry = float(rng.uniform(-45, 45))
    # Núcleo principal levemente achatado apoyado en el suelo
    c1 = C([cx - 1.35 * s, 0.0, cz - 1.30 * s], [2.70 * s, 2.20 * s, 2.60 * s],
           todas(uv_claro), rot=[float(rng.uniform(-10, 10)), ry, float(rng.uniform(-10, 10))],
           piv=[cx, 1.1 * s, cz])
    # Pliegue lateral angular (da las facetas arrugadas que atrapan la luz de la cámara!)
    c2 = C([cx - 1.48 * s, 0.30 * s, cz - 1.05 * s], [2.96 * s, 1.75 * s, 2.10 * s],
           todas(uv_oscuro), rot=[float(rng.uniform(18, 34)), ry + 38.0, float(rng.uniform(-24, -12))],
           piv=[cx, 1.15 * s, cz])
    # Cresta arrugada superior
    c3 = C([cx - 1.02 * s, 0.45 * s, cz - 1.12 * s], [2.04 * s, 2.10 * s, 2.24 * s],
           todas(uv_claro), rot=[float(rng.uniform(-28, -16)), ry - 41.0, float(rng.uniform(18, 32))],
           piv=[cx, 1.35 * s, cz])
    return [c1, c2, c3]


def _vaso_fiesta_3d(cx, cz, uv_vaso, uv_tapa, uv_popote, tumbado=False, yaw_deg=0):
    """Vaso rayado rojo-y-blanco clásico de Freddy Fazbear's (de pie o tumbado de lado en el piso)."""
    if not tumbado:
        return [
            # Base ligeramente más angosta
            C([cx - 1.45, 0.0, cz - 1.45], [2.9, 2.4, 2.9], caras(
                n=uv_vaso, s=uv_vaso, e=uv_vaso, w=uv_vaso, d=uv_tapa),
              rot=[0, yaw_deg, 0], piv=[cx, 0.0, cz]),
            # Cuerpo superior acampanado
            C([cx - 1.75, 2.35, cz - 1.75], [3.5, 3.3, 3.5], caras(
                n=uv_vaso, s=uv_vaso, e=uv_vaso, w=uv_vaso),
              rot=[0, yaw_deg, 0], piv=[cx, 0.0, cz]),
            # Tapa blanca sobresaliente
            C([cx - 1.95, 5.6, cz - 1.95], [3.9, 0.55, 3.9], todas(uv_tapa),
              rot=[0, yaw_deg, 0], piv=[cx, 0.0, cz]),
            # Popote rayado inclinado
            C([cx - 0.28, 6.0, cz - 0.28], [0.56, 3.0, 0.56], todas(uv_popote),
              rot=[12, yaw_deg + 15, -16], piv=[cx, 6.0, cz]),
        ]
    # Tumbado de costado sobre el piso ajedrezado
    piv = [cx, 1.75, cz]
    rot = [0, yaw_deg, 86]
    return [
        C([cx - 1.45, 0.0, cz - 1.45], [2.9, 2.4, 2.9], caras(
            n=uv_vaso, s=uv_vaso, e=uv_vaso, w=uv_vaso, d=uv_tapa), rot=rot, piv=piv),
        C([cx - 1.75, 2.35, cz - 1.75], [3.5, 3.3, 3.5], caras(
            n=uv_vaso, s=uv_vaso, e=uv_vaso, w=uv_vaso), rot=rot, piv=piv),
        C([cx - 1.95, 5.6, cz - 1.95], [3.9, 0.55, 3.9], todas(uv_tapa), rot=rot, piv=piv),
        C([cx - 0.28, 6.0, cz - 0.28], [0.56, 2.6, 0.56], todas(uv_popote), rot=[8, yaw_deg, 78], piv=piv),
    ]


def crear_papeles_suelo():
    """
    Bloque `fnaf1:papeles_suelo` (4 variantes vía bone_visibility):
      var=0: 3 bolitas de papel 3D facetadas + 3 hojas/volantes tirados en el piso (como CAM 2B!)
      var=1: Hojas dispersas + vaso rayado Fazbear de pie + bolita de papel (esquina CAM 2B!)
      var=2: Racimo de 4 bolitas de papel arrugado 3D + hoja arrugada doblada
      var=3: Recortes de periódico en el piso + dibujo infantil + vaso tumbado + 2 bolitas 3D
    """
    A = Atlas(128, 128)
    # 1) Hoja impresa / volante Fazbear (32x40)
    h1 = l_papel(32, 40, 9101, rgb=(224, 220, 206), lineas=True, garabatos=9, color_tinta=(48, 52, 66))
    h1.rect(3, 3, 28, 8, (152, 34, 34))
    h1.rect(5, 5, 24, 6, (238, 212, 120))
    h1.manchas(9102, 4, (172, 158, 128), 0.35, radio=(2, 4))
    A.reg("hoja1", 0, 0, 32, 40, h1)

    # 2) Recorte de periódico tirado en el piso (32x40)
    h2 = l_papel(32, 40, 9103, rgb=(202, 194, 172), lineas=False, garabatos=0)
    h2.rect(2, 2, 29, 7, (38, 34, 30))
    h2.rect(4, 4, 26, 5, (212, 204, 182))
    h2.rect(3, 10, 15, 21, (44, 40, 36))   # fotito B&N
    h2.rect(5, 12, 13, 19, (112, 106, 94))
    for y in range(10, 36, 3):
        x0 = 18 if y < 23 else 3
        h2.rect(x0, y, 28, y, (56, 52, 46))
    h2.manchas(9104, 3, (148, 136, 110), 0.4, radio=(2, 5))
    A.reg("hoja2", 32, 0, 32, 40, h2)

    # 3) Hoja con garabato de crayón / nota (32x40)
    h3 = l_papel(32, 40, 9105, rgb=(232, 228, 214), lineas=False, garabatos=3, color_tinta=(60, 66, 86))
    h3.elipse(10, 11, 4, 4, (226, 186, 46))
    h3.rect(18, 16, 26, 28, (168, 48, 44))
    h3.rect(4, 28, 27, 32, (64, 132, 62))
    h3.manchas(9106, 3, (180, 166, 140), 0.3, radio=(2, 4))
    A.reg("hoja3", 64, 0, 32, 40, h3)

    # 4) Textura de papel arrugado 3D (claro y con pliegues oscuros marcados!)
    bol_cl = T.Lienzo(32, 32, (228, 226, 218))
    bol_cl.mult(0.84 + 0.24 * T.fbm(32, 32, 9110, base=4, octavas=3))
    for (x0, y0, x1, y1) in ((2, 6, 16, 14), (10, 20, 28, 11), (5, 27, 21, 22), (18, 2, 29, 25), (3, 16, 14, 29)):
        bol_cl.linea(x0, y0, x1, y1, (118, 116, 108), t=0.85)
        bol_cl.linea(x0 + 1, y0, x1 + 1, y1, (248, 246, 240), t=0.65)
    bol_cl.ruido(4.0, 9111)
    A.reg("bola_cl", 0, 40, 32, 32, bol_cl)

    bol_os = T.Lienzo(32, 32, (194, 192, 184))
    bol_os.mult(0.78 + 0.28 * T.fbm(32, 32, 9112, base=5, octavas=3))
    for (x0, y0, x1, y1) in ((4, 3, 25, 19), (26, 5, 8, 28), (2, 18, 30, 14), (12, 2, 19, 30)):
        bol_os.linea(x0, y0, x1, y1, (96, 94, 88), t=0.90)
        bol_os.linea(x0, y0 + 1, x1, y1 + 1, (230, 228, 220), t=0.55)
    bol_os.ruido(4.5, 9113)
    A.reg("bola_os", 32, 40, 32, 32, bol_os)

    # 5) Vaso rayado rojo-y-blanco clásico de Fazbear's (32x32)
    vaso = T.Lienzo(32, 32, (238, 234, 224))
    for x in range(0, 32, 8):
        vaso.rect(x, 0, x + 3, 31, (176, 30, 34))
    vaso.mult(0.90 + 0.14 * T.fbm(32, 32, 9120, base=2, octavas=2))
    vaso.ruido(2.5, 9121)
    vaso.bisel(0, 0, 31, 31, 1.06, 0.78)
    A.reg("vaso", 64, 40, 32, 32, vaso)

    tapa = l_plastico(16, 16, 9122, (236, 234, 228))
    A.reg("tapa", 96, 40, 16, 16, tapa)

    popote = T.Lienzo(8, 16, (240, 238, 234))
    for y in range(0, 16, 4):
        popote.rect(0, y, 7, y + 1, (188, 32, 36))
    A.reg("popote", 112, 40, 8, 16, popote)

    A.imagen().save(TEX_BLK / "papeles_suelo.png")

    def hoja_piso(ox, oz, w, d, y_h, rot_y, reg):
        return C([ox, y_h, oz], [w, 0.14, d], caras(u=reg, n=reg, s=reg, e=reg, w=reg),
                 rot=[0, rot_y, 0], piv=[ox + w * 0.5, y_h, oz + d * 0.5])

    # Variante 0: 3 bolitas 3D + 3 hojas solapadas (escena central de CAM 2B!)
    v0 = [
        hoja_piso(-5.6, -4.4, 6.2, 7.6, 0.06, -16, A["hoja1"]),
        hoja_piso(-1.2, -3.2, 5.8, 7.2, 0.22, 12, A["hoja2"]),
        hoja_piso(-4.2, 0.6, 5.4, 6.4, 0.38, 34, A["hoja3"]),
    ]
    v0 += _bolita_papel_3d(-5.0, 4.2, 1.05, A["bola_cl"], A["bola_os"], 9201)
    v0 += _bolita_papel_3d(4.6, -4.6, 0.92, A["bola_cl"], A["bola_os"], 9202)
    v0 += _bolita_papel_3d(3.8, 3.4, 0.72, A["bola_cl"], A["bola_os"], 9203)

    # Variante 1: Hojas + vaso rayado Fazbear de pie + bolita 3D (esquina del piso CAM 2B!)
    v1 = [
        hoja_piso(-6.2, -5.2, 6.4, 7.8, 0.06, 22, A["hoja2"]),
        hoja_piso(-3.0, -0.4, 6.0, 7.2, 0.22, -14, A["hoja1"]),
        hoja_piso(1.0, -5.8, 5.2, 6.2, 0.12, -31, A["hoja3"]),
    ]
    v1 += _vaso_fiesta_3d(4.1, 2.8, A["vaso"], A["tapa"], A["popote"], tumbado=False, yaw_deg=18)
    v1 += _bolita_papel_3d(-4.4, 4.6, 0.85, A["bola_cl"], A["bola_os"], 9211)

    # Variante 2: Montículo de 4 bolitas de papel 3D variadas + 1 hoja torcida
    v2 = [
        hoja_piso(-3.6, -3.4, 6.6, 7.6, 0.06, -24, A["hoja1"]),
    ]
    v2 += _bolita_papel_3d(-4.8, -3.6, 1.10, A["bola_cl"], A["bola_os"], 9221)
    v2 += _bolita_papel_3d(3.6, -2.4, 0.95, A["bola_cl"], A["bola_os"], 9222)
    v2 += _bolita_papel_3d(-1.4, 4.4, 0.88, A["bola_cl"], A["bola_os"], 9223)
    v2 += _bolita_papel_3d(4.8, 4.0, 0.68, A["bola_cl"], A["bola_os"], 9224)

    # Variante 3: Periódicos + dibujo + vaso tumbado de costado + 2 bolitas 3D
    v3 = [
        hoja_piso(-6.0, -2.8, 6.4, 7.6, 0.06, 14, A["hoja2"]),
        hoja_piso(-2.2, -5.8, 5.6, 6.8, 0.22, -26, A["hoja3"]),
    ]
    v3 += _vaso_fiesta_3d(2.8, 2.2, A["vaso"], A["tapa"], A["popote"], tumbado=True, yaw_deg=-28)
    v3 += _bolita_papel_3d(-4.2, 4.4, 0.96, A["bola_cl"], A["bola_os"], 9231)
    v3 += _bolita_papel_3d(5.2, -4.2, 0.78, A["bola_cl"], A["bola_os"], 9232)

    geo = geometria(
        "geometry.fnaf1_papeles_suelo", 128, 128,
        [hueso("v0", v0), hueso("v1", v1), hueso("v2", v2), hueso("v3", v3)],
        extra={"visible_bounds_width": 1.6, "visible_bounds_height": 1.0, "visible_bounds_offset": [0, 0.3, 0]},
    )
    (RP / "models" / "blocks" / "fnaf1_papeles_suelo.geo.json").write_text(json.dumps(geo, indent=2), encoding="utf-8")

    perms = []
    for i in range(4):
        perms.append({
            "condition": f"q.block_state('fnaf1:var') == {i}",
            "components": {
                "minecraft:geometry": {
                    "identifier": "geometry.fnaf1_papeles_suelo",
                    "bone_visibility": {f"v{j}": (j == i) for j in range(4)},
                },
            },
        })
    blk = bloque(
        "fnaf1:papeles_suelo", "Papeles y Bolas 3D en el Piso",
        {"identifier": "geometry.fnaf1_papeles_suelo", "bone_visibility": {"v0": True, "v1": False, "v2": False, "v3": False}},
        {"*": mat("fnaf1_papeles_suelo", "opaque")},
        coll=False, sel={"origin": [-7, 0, -7], "size": [14, 4, 14]},
        estados={"fnaf1:var": [0, 1, 2, 3]}, perms=perms, seg=0.2,
    )
    (BP / "blocks" / "papeles_suelo.json").write_text(json.dumps(blk, indent=2), encoding="utf-8")
    print("OK: fnaf1:papeles_suelo (4 variantes 3D)")


def crear_notas_pared():
    """
    Bloque `fnaf1:notas_pared` (4 variantes 3D con hojas rotadas + cinta adhesiva):
      var=0: 3 hojas blancas/crema inclinadas escalonadas (como las 3 hojas a la izq. del póster en CAM 2B!)
      var=1: 2 memorandos altos + nota amarilla adhesiva (pared lateral junto a cables en CAM 2B)
      var=2: Aviso de mantenimiento + hoja rayada + recorte desgastado (pared de CAM 4B!)
      var=3: 3 dibujos/volantes envejecidos pegados con cinta en ángulos dispares
    """
    A = Atlas(128, 128)
    # Nota 1: Hoja blanca arrugada con texto sutil de oficina/pizzería (32x40)
    n1 = l_papel(32, 40, 9301, rgb=(220, 218, 208), lineas=True, garabatos=10, color_tinta=(66, 68, 74))
    n1.manchas(9302, 4, (166, 156, 134), 0.35, radio=(2, 5))
    A.reg("n1", 0, 0, 32, 40, n1)

    # Nota 2: Hoja rayada con encabezado rojo "NOTICE" (32x40)
    n2 = l_papel(32, 40, 9303, rgb=(226, 220, 202), lineas=True, garabatos=8, color_tinta=(50, 52, 62))
    n2.rect(3, 3, 28, 8, (146, 32, 34))
    n2.rect(6, 5, 25, 6, (242, 224, 152))
    n2.manchas(9304, 3, (162, 146, 120), 0.35, radio=(2, 4))
    A.reg("n2", 32, 0, 32, 40, n2)

    # Nota 3: Volante de cumpleaños descolorido con globos y estrellas (32x40)
    n3 = l_papel(32, 40, 9305, rgb=(228, 224, 210), lineas=False, garabatos=4, color_tinta=(54, 62, 92))
    n3.elipse(9, 12, 3.2, 4.0, (192, 46, 48))
    n3.elipse(17, 10, 3.2, 4.0, (54, 98, 190))
    n3.elipse(24, 14, 3.0, 3.6, (226, 182, 48))
    n3.linea(9, 16, 16, 26, (70, 70, 70))
    n3.linea(17, 14, 16, 26, (70, 70, 70))
    n3.linea(24, 18, 16, 26, (70, 70, 70))
    n3.rect(4, 30, 27, 34, (132, 34, 38))
    A.reg("n3", 64, 0, 32, 40, n3)

    # Nota 4: Hoja de horario / checklist amarillenta (32x40)
    n4 = l_papel(32, 40, 9307, rgb=(214, 206, 180), lineas=False)
    for y in range(6, 36, 5):
        n4.rect(4, y, 27, y, (104, 98, 86))
        n4.rect(5, y - 3, 7, y - 1, (162, 38, 36))
    for x in (11, 20):
        n4.rect(x, 6, x, 35, (112, 106, 94))
    A.reg("n4", 96, 0, 32, 40, n4)

    # Nota 5: Post-it amarillo viejo con garabatos (24x24)
    n5 = l_papel(24, 24, 9309, rgb=(234, 210, 102), lineas=False, garabatos=4, color_tinta=(58, 48, 32))
    A.reg("n5", 0, 44, 24, 24, n5)

    # Nota 6: Dibujo infantil envejecido (sol + Freddy + pasto) (32x40)
    n6 = l_papel(32, 40, 9311, rgb=(230, 224, 208), lineas=False)
    n6.rect(2, 31, 29, 37, (68, 134, 62))
    n6.elipse(7, 8, 3.2, 3.2, (236, 194, 48))
    n6.rect(14, 16, 23, 30, (124, 76, 44))  # oso
    n6.rect(16, 12, 21, 16, (30, 28, 30))   # sombrero
    n6.pix(16, 20, (240, 240, 240)); n6.pix(21, 20, (240, 240, 240))
    A.reg("n6", 32, 44, 32, 40, n6)

    # Cinta adhesiva envejecida (16x16)
    cinta = T.Lienzo(16, 16, (214, 198, 152))
    cinta.mult(0.92 + 0.14 * T.fbm(16, 16, 9315, base=3, octavas=2))
    cinta.ruido(3.0, 9316)
    A.reg("cinta", 64, 44, 16, 16, cinta)

    A.imagen().save(TEX_BLK / "notas_pared.png")

    def hoja_pared(ox, oy, w, h, z_front, rot_z, reg):
        piv = [ox + w * 0.5, oy + h * 0.5, z_front]
        return [
            C([ox, oy, z_front], [w, h, 0.28], caras(n=reg, e=reg, w=reg, u=reg, d=reg),
              rot=[0, 0, rot_z], piv=piv),
            # Tira de cinta adhesiva arriba de la hoja
            C([ox + w * 0.5 - 1.3, oy + h - 0.7, z_front - 0.12], [2.6, 0.9, 0.2], todas(A["cinta"]),
              rot=[0, 0, rot_z + 6], piv=piv),
        ]

    # var=0: 3 hojas escalonadas e inclinadas con margen seguro (ninguna esquina toca paredes perpendiculares!)
    b0 = []
    b0 += hoja_pared(-6.2, 6.2, 5.6, 7.2, 7.55, -10, A["n1"])
    b0 += hoja_pared(0.6, 4.4, 5.6, 7.4, 7.42, 8, A["n2"])
    b0 += hoja_pared(-4.6, -1.0, 6.0, 7.0, 7.30, 11, A["n1"])

    # var=1: 2 memorandos altos + nota amarilla adhesiva (margen limpio en ambos bordes)
    b1 = []
    b1 += hoja_pared(-6.0, 3.4, 6.0, 8.8, 7.54, -5, A["n4"])
    b1 += hoja_pared(0.4, 1.8, 5.8, 8.2, 7.40, 6, A["n1"])
    b1 += hoja_pared(-1.8, 9.6, 4.2, 4.2, 7.26, -12, A["n5"])

    # var=2: Notas y avisos de seguridad para CAM 4B
    b2 = []
    b2 += hoja_pared(-6.2, 5.2, 6.0, 8.0, 7.54, 6, A["n2"])
    b2 += hoja_pared(0.4, 3.2, 5.8, 8.2, 7.40, -9, A["n4"])
    b2 += hoja_pared(-3.0, -1.2, 5.8, 7.0, 7.26, 5, A["n3"])

    # var=3: Dibujos infantiles y volantes viejos torcidos
    b3 = []
    b3 += hoja_pared(-6.0, 4.8, 6.0, 8.0, 7.54, -8, A["n6"])
    b3 += hoja_pared(0.5, 5.4, 5.6, 7.6, 7.42, 9, A["n3"])
    b3 += hoja_pared(-2.4, -0.8, 5.6, 6.8, 7.28, -6, A["n5"])

    geo = geometria(
        "geometry.fnaf1_notas_pared", 128, 128,
        [hueso("v0", b0), hueso("v1", b1), hueso("v2", b2), hueso("v3", b3)],
        extra={"visible_bounds_width": 1.6, "visible_bounds_height": 1.8, "visible_bounds_offset": [0, 0.5, 0]},
    )
    (RP / "models" / "blocks" / "fnaf1_notas_pared.geo.json").write_text(json.dumps(geo, indent=2), encoding="utf-8")

    perms = []
    for i in range(4):
        perms.append({
            "condition": f"q.block_state('fnaf1:var') == {i}",
            "components": {
                "minecraft:geometry": {
                    "identifier": "geometry.fnaf1_notas_pared",
                    "bone_visibility": {f"v{j}": (j == i) for j in range(4)},
                },
            },
        })
    blk = bloque(
        "fnaf1:notas_pared", "Notas y Hojas Pegadas en la Pared",
        {"identifier": "geometry.fnaf1_notas_pared", "bone_visibility": {"v0": True, "v1": False, "v2": False, "v3": False}},
        {"*": mat("fnaf1_notas_pared", "opaque")},
        coll=False, sel={"origin": [-7.5, 0, 6.8], "size": [15, 15, 1.2]},
        estados={"fnaf1:var": [0, 1, 2, 3]}, perms=perms, seg=0.2,
    )
    (BP / "blocks" / "notas_pared.json").write_text(json.dumps(blk, indent=2), encoding="utf-8")
    print("OK: fnaf1:notas_pared (4 variantes 3D)")


def crear_estrellas_esquina():
    """
    Bloque `fnaf1:estrellas_esquina` (2 variantes):
    Racimo de estrellas de papel blancas/plateadas (huecas con contorno negro y sólidas de cartón)
    colgando del techo con hilos negros finos a alturas escalonadas — exacto como CAM 2B y CAM 4B!
    """
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def estrella_5p(cx, cy, r_out, r_in, fill, outline, width=2, hueca=False):
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            r = r_out if k % 2 == 0 else r_in
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        if not hueca:
            d.polygon(pts, fill=fill, outline=outline)
        else:
            # Estrella calada limpia: polígono exterior con borde oscuro + recorte interior transparente nítido!
            pts_mid = []
            pts_in = []
            for k in range(10):
                ang = -math.pi / 2 + k * math.pi / 5
                rm = (r_out - 1.1) if k % 2 == 0 else (r_in - 0.6)
                ri = (r_out - 3.9) if k % 2 == 0 else (r_in - 1.7)
                pts_mid.append((cx + rm * math.cos(ang), cy + rm * math.sin(ang)))
                pts_in.append((cx + max(1.0, ri) * math.cos(ang), cy + max(1.0, ri) * math.sin(ang)))
            d.polygon(pts, fill=outline, outline=outline)
            d.polygon(pts_mid, fill=fill)
            d.polygon(pts_in, fill=(0, 0, 0, 0), outline=outline)

    # Cuadrante TL (0..31, 0..31): Estrella blanca sólida con borde gris oscuro + hilo negro arriba
    d.line([(16, 0), (16, 10)], fill=(26, 26, 30, 255), width=1)
    estrella_5p(16, 20, 10.5, 4.4, fill=(236, 236, 232, 255), outline=(42, 42, 48, 255))
    # Cuadrante TR (32..63, 0..31): Estrella blanca CALADA (contorno blanco/negro, exacto a CAM 2B!)
    d.line([(48, 0), (48, 9)], fill=(24, 24, 28, 255), width=1)
    estrella_5p(48, 20, 10.8, 4.6, fill=(242, 244, 248, 255), outline=(22, 22, 26, 255), width=2, hueca=True)
    # Cuadrante BL (0..31, 32..63): Estrella crema/dorada suave envejecida
    d.line([(16, 32), (16, 42)], fill=(26, 26, 30, 255), width=1)
    estrella_5p(16, 51, 9.8, 4.0, fill=(232, 224, 186, 255), outline=(46, 42, 34, 255))
    # Cuadrante BR (32..63, 32..63): Hilo delgado repetible (32x32)
    d.line([(48, 32), (48, 63)], fill=(26, 26, 30, 255), width=1)

    im.save(TEX_BLK / "estrellas_esquina.png")

    def colgante(cx, y_bot, cz, tam, rot_y, reg_star):
        """Estrella doble-cara colgada por hilo desde el techo (y=16) hasta y_bot."""
        cubos = []
        # Hilo negro desde y=16 hasta la punta superior de la estrella
        y_top_star = y_bot + tam * 0.72
        if y_top_star < 16.0:
            cubos.append(C([cx - 0.14, y_top_star, cz - 0.14], [0.28, 16.0 - y_top_star, 0.28],
                           caras(n=(47, 32, 3, 32), s=(47, 32, 3, 32), e=(47, 32, 3, 32), w=(47, 32, 3, 32))))
        # Plano de la estrella (visible por ambos lados)
        cubos.append(C([cx - tam * 0.5, y_bot, cz - 0.05], [tam, tam, 0.1],
                       caras(n=reg_star, s=reg_star), rot=[0, rot_y, 0], piv=[cx, y_bot + tam * 0.5, cz]))
        return cubos

    R_SOL = (0, 0, 32, 32)
    R_CAL = (32, 0, 32, 32)
    R_CRE = (0, 32, 32, 32)

    # var=0: Racimo de 4 estrellas escalonadas bajando con hilos desde y=16 hasta y=-13.5 (span 29.5 px <= 30 px!)
    # Así al colocarse en Y=5 cuelgan justo a Y=4.15..4.85, perfectamente visibles en CAM 2B y CAM 4B!
    v0 = []
    v0 += colgante(-3.2, -13.2, 2.0, 8.6, -18, R_CAL)
    v0 += colgante(2.8, -8.5, 0.6, 8.2, 26, R_SOL)
    v0 += colgante(-1.0, -4.0, -3.4, 7.6, -34, R_CRE)
    v0 += colgante(4.4, -11.0, -2.0, 7.2, 14, R_CAL)

    # var=1: Racimo secundario escalonado en espejo
    v1 = []
    v1 += colgante(2.6, -12.5, 2.4, 8.4, 22, R_SOL)
    v1 += colgante(-3.6, -7.8, -0.8, 8.0, -28, R_CAL)
    v1 += colgante(0.4, -3.5, -3.0, 7.4, 12, R_CRE)

    geo = geometria(
        "geometry.fnaf1_estrellas_esquina", 64, 64,
        [hueso("v0", v0, piv=(0, 16, 0)), hueso("v1", v1, piv=(0, 16, 0))],
        extra={"visible_bounds_width": 2.0, "visible_bounds_height": 2.6, "visible_bounds_offset": [0, 0.2, 0]},
    )
    (RP / "models" / "blocks" / "fnaf1_estrellas_esquina.geo.json").write_text(json.dumps(geo, indent=2), encoding="utf-8")

    perms = [
        {"condition": f"q.block_state('fnaf1:var') == {i}",
         "components": {"minecraft:geometry": {
             "identifier": "geometry.fnaf1_estrellas_esquina",
             "bone_visibility": {"v0": (i == 0), "v1": (i == 1)},
         }}}
        for i in range(2)
    ]
    blk = bloque(
        "fnaf1:estrellas_esquina", "Estrellas Colgantes de Esquina",
        {"identifier": "geometry.fnaf1_estrellas_esquina", "bone_visibility": {"v0": True, "v1": False}},
        {"*": mat("fnaf1_estrellas_esquina", "alpha_test", fd=False)},
        coll=False, sel={"origin": [-6, 0, -6], "size": [12, 16, 12]},
        estados={"fnaf1:var": [0, 1]}, perms=perms, seg=0.2,
    )
    (BP / "blocks" / "estrellas_esquina.json").write_text(json.dumps(blk, indent=2), encoding="utf-8")
    print("OK: fnaf1:estrellas_esquina (2 variantes 3D)")


def crear_cables_colgantes():
    """
    Bloque `fnaf1:cables_colgantes` (2 variantes):
    Mazos espesos de cables eléctricos negros/grises y puntas cortadas de cobre colgando por la pared/esquina
    (fiel a los manojos de cables que caen desde el techo en CAM 2B y CAM 4B de FNAF 1!).
    """
    A = Atlas(64, 64)
    A.reg("negro", 0, 0, 16, 16, l_plastico(16, 16, 9401, (20, 20, 24), bisel=False))
    A.reg("gris", 16, 0, 16, 16, l_plastico(16, 16, 9402, (46, 48, 54), bisel=False))
    A.reg("rojo", 32, 0, 16, 16, l_plastico(16, 16, 9403, (118, 28, 28), bisel=False))
    A.reg("cobre", 48, 0, 16, 16, l_plastico(16, 16, 9404, (196, 128, 64), bisel=False))
    A.reg("caja", 0, 16, 32, 16, l_acero(32, 16, 9405, rgb=(56, 60, 66), remaches=((4, 4), (27, 4), (4, 11), (27, 11))))

    # Cortina alpha_test de hilos finos y lazos colgantes para añadir densidad orgánica detrás de los cables 3D!
    cort = T.Lienzo(64, 32, (0, 0, 0), a=0)
    # 7 cables negros y oscuros colgando en arcos parabólicos desordenados
    for x0, x1, sag, col in (
        (4, 18, 22, (16, 16, 20)),
        (10, 28, 27, (28, 30, 34)),
        (22, 42, 24, (14, 14, 18)),
        (34, 58, 28, (24, 24, 28)),
        (46, 61, 20, (96, 24, 24)),
        (8, 36, 16, (20, 22, 26)),
        (28, 52, 18, (40, 42, 48)),
    ):
        for k in range(48):
            t = k / 47.0
            px = x0 + (x1 - x0) * t
            py = sag * (4.0 * t * (1.0 - t))
            cort.rect(int(px), int(py), int(px) + 1, int(py) + 1, col, a=255)
    # 4 cabos sueltos verticales colgando
    for sx, largo, col in ((14, 26, (18, 18, 22)), (30, 30, (24, 24, 28)), (44, 24, (108, 26, 26)), (55, 29, (18, 18, 22))):
        for y in range(largo):
            dx = int(round(math.sin(y * 0.25 + sx) * 1.1))
            cort.rect(sx + dx, y, sx + dx + 1, y, col, a=255)
        cort.pix(sx, largo, (204, 134, 68), a=255)  # punta de cobre!
    A.reg("cortina", 0, 32, 64, 32, cort)
    A.imagen().save(TEX_BLK / "cables_colgantes.png")

    def cabo_3d(x, y0, h, z, grosor, rot_z, uv_reg, cobre=True):
        """Cable plano en bajorrelieve pegado a la pared (espesor Z ultra fino para jamás estorbar)."""
        dz = min(0.32, grosor * 0.75)
        out = [C([x, y0, z], [grosor, h, dz], todas(uv_reg), rot=[0, 0, rot_z], piv=[x + grosor * 0.5, y0 + h, z + dz * 0.5])]
        if cobre:
            out.append(C([x + grosor * 0.2, y0 - 0.45, z + dz * 0.15], [grosor * 0.6, 0.45, dz * 0.7],
                         todas(A["cobre"]), rot=[0, 0, rot_z], piv=[x + grosor * 0.5, y0 + h, z + dz * 0.5]))
        return out

    # var=0: Cables MUY planos con bajorrelieve pegados al muro (relieve total <= 0.60 px, cero estorbo!)
    v0 = [
        # Abrazadera/canaleta delgada pegada al borde superior del muro (0.45 px de profundidad)
        C([-5.2, 14.5, 7.55], [10.4, 1.5, 0.45], todas(A["caja"])),
        # Cortina plana calada de arcos finos pegada casi a ras de la pared (z=7.78)
        C([-7.0, 1.0, 7.78], [14.0, 14.0, 0.06], caras(n=[A["cortina"], "hilos"], s=[A["cortina"], "hilos"])),
    ]
    v0 += cabo_3d(-5.4, 1.5, 13.5, 7.50, 0.42, -4, A["negro"])
    v0 += cabo_3d(-2.6, -1.5, 16.5, 7.42, 0.46, 3, A["negro"])
    v0 += cabo_3d(-0.3, 3.0, 12.0, 7.52, 0.38, -6, A["rojo"])
    v0 += cabo_3d(2.0, 0.0, 15.0, 7.46, 0.44, 5, A["gris"])
    v0 += cabo_3d(4.4, 2.5, 12.5, 7.50, 0.40, -3, A["negro"])
    # Arco fino plano en relieve entre dos cables
    v0.append(C([-4.2, 8.6, 7.44], [8.4, 0.42, 0.28], todas(A["negro"]), rot=[0, 0, -11], piv=[0, 8.8, 7.58]))

    # var=1: Mazo plano de esquina (sin planos salientes, relieve máximo 0.65 px pegado a la pared!)
    v1 = [
        C([-4.4, 14.6, 7.52], [8.8, 1.4, 0.48], todas(A["caja"])),
        C([-7.0, -1.0, 7.78], [14.0, 16.0, 0.06], caras(n=[A["cortina"], "hilos"], s=[A["cortina"], "hilos"])),
    ]
    v1 += cabo_3d(-4.6, -2.5, 17.5, 7.42, 0.46, -5, A["negro"])
    v1 += cabo_3d(-1.4, -0.8, 15.8, 7.48, 0.40, 6, A["gris"])
    v1 += cabo_3d(1.6, -3.2, 18.2, 7.40, 0.48, -4, A["negro"])
    v1 += cabo_3d(4.2, 1.2, 13.8, 7.50, 0.38, 7, A["rojo"])
    v1.append(C([-3.6, 6.2, 7.44], [7.6, 0.40, 0.28], todas(A["gris"]), rot=[0, 0, 12], piv=[0.2, 6.4, 7.58]))

    geo = geometria(
        "geometry.fnaf1_cables_colgantes", 64, 64,
        [hueso("v0", v0, piv=(0, 16, 7.6)), hueso("v1", v1, piv=(0, 16, 7.6))],
        extra={"visible_bounds_width": 1.6, "visible_bounds_height": 2.0, "visible_bounds_offset": [0, 0.5, 0]},
    )
    (RP / "models" / "blocks" / "fnaf1_cables_colgantes.geo.json").write_text(json.dumps(geo, indent=2), encoding="utf-8")

    perms = [
        {"condition": f"q.block_state('fnaf1:var') == {i}",
         "components": {"minecraft:geometry": {
             "identifier": "geometry.fnaf1_cables_colgantes",
             "bone_visibility": {"v0": (i == 0), "v1": (i == 1)},
         }}}
        for i in range(2)
    ]
    blk = bloque(
        "fnaf1:cables_colgantes", "Cables Eléctricos Colgantes de Esquina",
        {"identifier": "geometry.fnaf1_cables_colgantes", "bone_visibility": {"v0": True, "v1": False}},
        {"*": mat("fnaf1_cables_colgantes", "opaque"), "hilos": mat("fnaf1_cables_colgantes", "alpha_test", fd=False)},
        coll=False, sel={"origin": [-7, 2, 7.0], "size": [14, 14, 1.0]},
        estados={"fnaf1:var": [0, 1]}, perms=perms, seg=0.3,
    )
    (BP / "blocks" / "cables_colgantes.json").write_text(json.dumps(blk, indent=2), encoding="utf-8")
    print("OK: fnaf1:cables_colgantes (2 variantes 3D)")


# ─────────────────────────────────────────────────────────────
# 4. REGISTRO EN terrain_texture.json, blocks.json Y texts/*.lang
# ─────────────────────────────────────────────────────────────

def registrar_recursos():
    # terrain_texture.json
    tt_path = RP / "textures" / "terrain_texture.json"
    tt = json.loads(tt_path.read_text(encoding="utf-8"))
    nuevas_tex = {
        "fnaf1_poster_cam2b_freddy": "textures/fnaf1/blocks/poster_cam2b_freddy",
        "fnaf1_cinta_poster": "textures/fnaf1/blocks/cinta_poster",
        "fnaf1_papeles_suelo": "textures/fnaf1/blocks/papeles_suelo",
        "fnaf1_notas_pared": "textures/fnaf1/blocks/notas_pared",
        "fnaf1_estrellas_esquina": "textures/fnaf1/blocks/estrellas_esquina",
        "fnaf1_cables_colgantes": "textures/fnaf1/blocks/cables_colgantes",
    }
    for k, v in nuevas_tex.items():
        tt["texture_data"][k] = {"textures": v}
    tt_path.write_text(json.dumps(tt, indent=2), encoding="utf-8")

    # blocks.json
    bj_path = RP / "blocks.json"
    bj = json.loads(bj_path.read_text(encoding="utf-8"))
    for k, snd in (
        ("fnaf1:papeles_suelo", "cloth"),
        ("fnaf1:notas_pared", "cloth"),
        ("fnaf1:estrellas_esquina", "cloth"),
        ("fnaf1:cables_colgantes", "metal"),
    ):
        bj[k] = {"sound": snd}
    bj_path.write_text(json.dumps(bj, indent=2), encoding="utf-8")

    # texts/*.lang
    lang_entries = {
        "es": {
            "tile.fnaf1:papeles_suelo.name": "Papeles y Bolas 3D en el Piso",
            "tile.fnaf1:notas_pared.name": "Notas Pegadas en la Pared",
            "tile.fnaf1:estrellas_esquina.name": "Estrellas Colgantes de Esquina",
            "tile.fnaf1:cables_colgantes.name": "Cables Colgantes de Esquina",
        },
        "en": {
            "tile.fnaf1:papeles_suelo.name": "Floor Papers & 3D Paper Balls",
            "tile.fnaf1:notas_pared.name": "Taped Wall Notes & Flyers",
            "tile.fnaf1:estrellas_esquina.name": "Hanging Corner Paper Stars",
            "tile.fnaf1:cables_colgantes.name": "Drooping Corner Cable Bundle",
        },
    }
    for lf in ("en_US.lang", "es_MX.lang", "es_ES.lang"):
        p = RP / "texts" / lf
        if not p.is_file():
            continue
        lines = p.read_text(encoding="utf-8").splitlines()
        exist = {ln.split("=", 1)[0] for ln in lines if "=" in ln}
        tabla = lang_entries["en"] if lf.startswith("en") else lang_entries["es"]
        for k, v in tabla.items():
            if k not in exist:
                lines.append(f"{k}={v}")
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("OK: terrain_texture.json, blocks.json y texts/*.lang actualizados")


def guardar_hoja_carteles(ruta):
    nombres = [
        ("CAM 2B: Normal", "poster_cam2b_freddy.png"),
        ("CAM 2B: Head Rip", "poster_headrip.png"),
        ("CAM 2B: Golden Freddy", "poster_golden.png"),
        ("CAM 4B: Rules for Safety", "poster_reglas.png"),
        ("CAM 4B: News #1", "poster_news_1.png"),
        ("CAM 4B: News #2", "poster_news_2.png"),
        ("CAM 4B: News #3", "poster_news_3.png"),
        ("CAM 4B: News #4", "poster_news_4.png"),
    ]
    cw, ch = 256, 286
    hoja = Image.new("RGB", (cw * 4, ch * 2), (18, 18, 22))
    d = ImageDraw.Draw(hoja)
    for i, (tit, fn) in enumerate(nombres):
        im = Image.open(TEX_BLK / fn).convert("RGB").resize((240, 240), Image.Resampling.NEAREST)
        gx, gy = (i % 4) * cw, (i // 4) * ch
        hoja.paste(im, (gx + 8, gy + 36))
        d.text((gx + 10, gy + 12), tit, fill=(246, 224, 128))
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    hoja.save(ruta)
    print("OK: hoja de carteles ->", ruta)


def main():
    generar_carteles_hd()
    actualizar_bloques_poster()
    crear_papeles_suelo()
    crear_notas_pared()
    crear_estrellas_esquina()
    crear_cables_colgantes()
    registrar_recursos()
    if "--preview" in sys.argv:
        idx = sys.argv.index("--preview")
        guardar_hoja_carteles(sys.argv[idx + 1])


if __name__ == "__main__":
    main()
