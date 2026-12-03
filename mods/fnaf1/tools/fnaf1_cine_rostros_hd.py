"""
Genera las 4 texturas de terror detalladas con sombreado claroscuro estilo FNAF 1 original
para las cinemáticas #1 y #2 de la tele CRT (usando nuestros propios animatrónicos pixel-art):

  Tele #1 (`creepy_start` — Bonnie sin ojos):
    - `RP/textures/fnaf1/ui/cine/eyeless_bonnie_0.png` (640x360, cuencas completamente huecas en negro puro)
    - `RP/textures/fnaf1/ui/cine/eyeless_bonnie_1.png` (640x360, idéntico pero con pupilas blancas punzantes!)

  Tele #2 (`creepy_end` — Golden Freddy / 1-9-8-7):
    - `RP/textures/fnaf1/ui/cine/golden_freddy_face.png` (640x360, primer plano sofocante en dorado envejecido y sombras)
    - `RP/textures/fnaf1/ui/cine/golden_freddy_face_glitch.png` (640x360, corrupción VHS oscura/ámbar durante el grito)

Uso:
    python tools/fnaf1_cine_rostros_hd.py
"""

from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "referencia" / "custom_night_portraits_ai.png"
OUT = ROOT / "mod-fnaf1" / "RP" / "textures" / "fnaf1" / "ui" / "cine"
W, H = 640, 360


def _rgb_to_hsv(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    df = mx - mn
    h = np.zeros_like(mx)
    m_r = (df > 1e-6) & (mx == r)
    m_g = (df > 1e-6) & (mx == g) & (~m_r)
    m_b = (df > 1e-6) & (~m_r) & (~m_g)
    h[m_r] = ((g[m_r] - b[m_r]) / df[m_r]) % 6.0
    h[m_g] = ((b[m_g] - r[m_g]) / df[m_g]) + 2.0
    h[m_b] = ((r[m_b] - g[m_b]) / df[m_b]) + 4.0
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
    """Vacía una cuenca ocular a negro absoluto #000000 con borde interno sombreado suave."""
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    # Rectángulo ligeramente redondeado ajustado exactamente a la cavidad del ojo blocky
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    rx, ry = 0.5 * (x1 - x0), 0.5 * (y1 - y0)
    dx = np.maximum(0.0, np.abs(xx - cx) - (rx - 4.0))
    dy = np.maximum(0.0, np.abs(yy - cy) - (ry - 4.0))
    dist = np.hypot(dx, dy) - 4.0
    # Dentro de la cuenca (dist <= 0): negro puro absoluto; alrededor (0..rim): sombra honda de cuenca
    factor = np.clip(dist / float(rim), 0.0, 1.0)
    factor = factor ** 1.35
    arr *= factor[..., None]
    return arr


def _apply_crt_horror(arr, seed=1987, scan_strength=0.14, grain_strength=7.5):
    """Agrega sombreado CRT/VHS sutil estilo FNAF 1 sin tapar el detalle del rostro."""
    rng = np.random.default_rng(seed)
    h, w, _ = arr.shape
    out = arr.copy()
    # Scanlines CRT sutiles (cada 2 píxeles)
    scan = np.ones((h, 1, 1), dtype=np.float64)
    scan[::2, :, :] = 1.0 - scan_strength
    out *= scan
    # Grano analógico de cámara de seguridad 1993 (más sutil en el negro absoluto para no lavar el vacío)
    lum = out.mean(axis=-1, keepdims=True)
    noise = rng.normal(0.0, grain_strength, (h, w, 1))
    out += noise * np.clip(0.18 + lum / 95.0, 0.18, 1.0)
    # Viñeta periférica hacia negro absoluto
    yy, xx = np.mgrid[0:h, 0:w]
    nx = (xx - w * 0.5) / (w * 0.42)
    ny = (yy - h * 0.5) / (h * 0.52)
    vig = np.clip(1.18 - 0.52 * (nx * nx + ny * ny), 0.0, 1.0)
    out *= vig[..., None]
    # Clamping limpio de negros profundos (evita gris lavado en los costados)
    out[out < 4.5] = 0.0
    return np.clip(out, 0, 255).astype(np.uint8)


def _chiaroscuro_face(arr, spot_cx, spot_cy, rx, ry, min_dark=0.10, gamma=1.18):
    """Iluminación claroscuro tétrica de FNAF 1: foco frío cenital estrecho + sombras aplastantes a los lados."""
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    # Foco principal (frente/hocico/dientes) + sombra lateral fuerte
    d2 = ((xx - spot_cx) / rx) ** 2 + ((yy - spot_cy) / ry) ** 2
    spot = np.exp(-0.92 * (d2 ** 1.15))
    # Caída adicional hacia arriba (orejas/sombrero) y abajo (barbilla) para ambiente opresivo
    top_fade = np.clip((yy + 18.0) / (h * 0.34), 0.22, 1.0)
    bot_fade = np.clip((h - yy + 28.0) / (h * 0.26), 0.28, 1.0)
    light = min_dark + (1.0 - min_dark) * spot * top_fade * bot_fade
    # Contraste dramático (sombras hondas, luces frías marcadas)
    norm = np.clip(arr / 255.0, 0.0, 1.0)
    norm = (norm ** gamma) * light[..., None] * 1.12
    return np.clip(norm * 255.0, 0.0, 255.0)


def build_eyeless_bonnie(src_im):
    sw, sh = src_im.size
    # Bonnie = cuadrante superior derecho (512x512)
    bon = src_im.crop((sw // 2, 0, sw, sh // 2)).resize((512, 512), Image.Resampling.NEAREST)
    arr = np.array(bon, dtype=np.float64)

    # Limpiar fondo casi-negro a negro absoluto
    bg = (arr[..., 0] < 16) & (arr[..., 1] < 16) & (arr[..., 2] < 22)
    arr[bg] = 0.0

    # Vaciar AMBAS cuencas oculares con precisión quirúrgica (coordenadas verificadas en grid_bonnie.png)
    arr = _hollow_socket(arr, 177, 303, 245, 347, rim=7)
    arr = _hollow_socket(arr, 268, 303, 336, 347, rim=7)

    # Profundizar sombras dentro de la boca abierta entre los dientes (sin borrar los dientes!)
    mouth_zone = arr[385:416, 172:340]
    dark_m = mouth_zone.mean(axis=-1) < 55
    mouth_zone[dark_m] *= 0.25
    arr[385:416, 172:340] = mouth_zone

    # Enfriar y desaturar ligeramente hacia índigo cadavérico de terror FNAF 1
    h, s, v = _rgb_to_hsv(arr / 255.0)
    s *= 0.72
    v = np.clip(v ** 1.14, 0.0, 1.0)
    arr = _hsv_to_rgb(h, s, v) * 255.0
    # Tinte frío de luz de cámara nocturna
    arr[..., 0] *= 0.90
    arr[..., 1] *= 0.92
    arr[..., 2] *= 1.06

    # Encuadre primer plano centrado un poco más arriba en 640x360 (ojos en el centro visual y mentón con aire!)
    crop_y0, crop_y1 = 168, 498
    crop = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).crop((82, crop_y0, 430, crop_y1))
    # Mantener proporción natural (348 x 330) escalada a 372 x 352 centrada en 640x360
    face_w, face_h = 372, 352
    face_im = crop.resize((face_w, face_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    ox = (W - face_w) // 2
    oy = 0
    canvas.paste(face_im, (ox, oy))

    base = np.array(canvas, dtype=np.float64)
    # Claroscuro opresivo centrado en el rostro elevado
    base = _chiaroscuro_face(base, spot_cx=W * 0.50, spot_cy=H * 0.47, rx=142.0, ry=148.0, min_dark=0.06, gamma=1.22)

    # Reasegurar cuencas 100% negras tras el reescalado
    sx = face_w / 348.0
    sy = face_h / 330.0
    l_eye = (ox + (182 - 82) * sx, oy + (307 - crop_y0) * sy, ox + (241 - 82) * sx, oy + (343 - crop_y0) * sy)
    r_eye = (ox + (273 - 82) * sx, oy + (307 - crop_y0) * sy, ox + (331 - 82) * sx, oy + (343 - crop_y0) * sy)
    base = _hollow_socket(base, *l_eye, rim=5)
    base = _hollow_socket(base, *r_eye, rim=5)

    # FRAME 0: Cuencas vacías negras (`eyeless_bonnie_0.png`)
    f0 = _apply_crt_horror(base, seed=19871, scan_strength=0.14, grain_strength=6.5)
    Image.fromarray(f0).save(OUT / "eyeless_bonnie_0.png")

    # FRAME 1: Idéntico píxel a píxel + dos diminutas pupilas blancas punzantes clavando la mirada (`eyeless_bonnie_1.png`)!
    f1_base = base.copy()
    yy, xx = np.mgrid[0:H, 0:W]
    for ex0, ey0, ex1, ey1 in (l_eye, r_eye):
        pcx, pcy = 0.5 * (ex0 + ex1), 0.5 * (ey0 + ey1) + 1.0
        dist = np.hypot(xx - pcx, yy - pcy)
        # Halo frío fantasmal muy pequeño + núcleo blanco puro tipo punto de alfiler FNAF 1
        halo = np.exp(-0.5 * (dist / 4.2) ** 2) * 88.0
        core = np.clip((3.1 - dist) / 1.4, 0.0, 1.0) * 255.0
        f1_base[..., 0] = np.clip(f1_base[..., 0] + halo * 0.85 + core, 0, 255)
        f1_base[..., 1] = np.clip(f1_base[..., 1] + halo * 0.92 + core, 0, 255)
        f1_base[..., 2] = np.clip(f1_base[..., 2] + halo * 1.05 + core, 0, 255)
    f1 = _apply_crt_horror(f1_base, seed=19871, scan_strength=0.14, grain_strength=6.5)
    Image.fromarray(f1).save(OUT / "eyeless_bonnie_1.png")
    print("OK: eyeless_bonnie_0.png + eyeless_bonnie_1.png")


def build_golden_freddy(src_im):
    sw, sh = src_im.size
    # Freddy = cuadrante superior izquierdo (512x512) -> convertir en Golden Freddy envejecido y tétrico!
    fr = src_im.crop((0, 0, sw // 2, sh // 2)).resize((512, 512), Image.Resampling.NEAREST)
    arr = np.array(fr, dtype=np.float64)

    bg = (arr[..., 0] < 16) & (arr[..., 1] < 16) & (arr[..., 2] < 20)
    arr[bg] = 0.0

    # Recolorear pelaje marrón de Freddy -> dorado mostaza envejecido / sucio de Golden Freddy
    # (respetando el sombrero negro, cejas negras, nariz negra y dientes grises!)
    h, s, v = _rgb_to_hsv(arr / 255.0)
    es_pelaje = (s > 0.16) & (v > 0.06) & (h < 0.20)
    # Desplazar tono café (~0.07) a oro mostaza enfermizo (~0.128) + textura ligeramente desgastada
    h_new = np.where(es_pelaje, 0.126 + (h - 0.075) * 0.35, h)
    s_new = np.where(es_pelaje, np.clip(s * 1.12, 0.0, 0.86), s * 0.55)
    v_new = np.where(es_pelaje, np.clip((v ** 0.92) * 1.08, 0.0, 1.0), v)
    arr = _hsv_to_rgb(h_new, s_new, v_new) * 255.0

    # Manchas sutiles de suciedad/aceite envejecido sobre el traje dorado
    rng = np.random.default_rng(19872)
    grime = Image.fromarray(rng.integers(0, 255, (32, 32), dtype=np.uint8)).resize((512, 512), Image.Resampling.BILINEAR)
    grime_f = 0.78 + 0.28 * (np.array(grime, dtype=np.float64) / 255.0)
    arr *= grime_f[..., None]

    # Vaciar AMBAS cuencas oculares a negro absoluto sin ojos (coordenadas verificadas en grid_freddy.png)
    arr = _hollow_socket(arr, 158, 245, 231, 289, rim=8)
    arr = _hollow_socket(arr, 285, 245, 358, 289, rim=8)

    # Profundizar la boca abierta y oscurecer aún más el fondo detrás de los dientes
    mouth = arr[348:384, 150:366]
    dm = mouth.mean(axis=-1) < 62
    mouth[dm] *= 0.20
    arr[348:384, 150:366] = mouth

    # Primer plano sofocante en 640x360 (rostro casi de borde superior a borde inferior, como en el 1-9-8-7 original!)
    crop = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).crop((46, 74, 466, 434))
    face_w, face_h = 416, 356
    face_im = crop.resize((face_w, face_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    ox = (W - face_w) // 2
    oy = 2
    canvas.paste(face_im, (ox, oy))

    base = np.array(canvas, dtype=np.float64)
    # Claroscuro opresivo: luz macabra sobre hocico, puente nasal y dientes; sombrero, orejas y bordes en sombra honda!
    base = _chiaroscuro_face(base, spot_cx=W * 0.50, spot_cy=H * 0.54, rx=165.0, ry=152.0, min_dark=0.05, gamma=1.24)

    # Reasegurar cuencas 100% huecas en negro puro
    sx = face_w / 420.0
    sy = face_h / 360.0
    l_eye = (ox + (162 - 46) * sx, oy + (248 - 74) * sy, ox + (227 - 46) * sx, oy + (286 - 74) * sy)
    r_eye = (ox + (289 - 46) * sx, oy + (248 - 74) * sy, ox + (354 - 46) * sx, oy + (286 - 74) * sy)
    base = _hollow_socket(base, *l_eye, rim=6)
    base = _hollow_socket(base, *r_eye, rim=6)

    # FRAME 0: Golden Freddy normal sombreado (`golden_freddy_face.png`)
    f0 = _apply_crt_horror(base, seed=19873, scan_strength=0.14, grain_strength=7.0)
    Image.fromarray(f0).save(OUT / "golden_freddy_face.png")

    # FRAME 1: Corrupción VHS de terror real durante el grito (`golden_freddy_face_glitch.png`)
    #   - Ligero zoom agresivo + sacudida + rasgones horizontales + aberración cromática oscura (CERO arcoíris!)
    im0 = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    zw, zh = int(W * 1.05), int(H * 1.05)
    zoomed = im0.resize((zw, zh), Image.Resampling.BILINEAR)
    gx0 = (zw - W) // 2 + 5
    gy0 = (zh - H) // 2 - 2
    g_arr = np.array(zoomed.crop((gx0, gy0, gx0 + W, gy0 + H)), dtype=np.float64)

    # Aberración cromática macabra (rojo desplazado izq, azul desplazado der)
    gl = np.zeros_like(g_arr)
    gl[:, :-4, 0] = g_arr[:, 4:, 0] * 1.18
    gl[:, :, 1]   = g_arr[:, :, 1] * 0.94
    gl[:, 4:, 2]  = g_arr[:, :-4, 2] * 1.10

    # 9 bandas horizontales de rasgón VHS cortando ojos, hocico y mandíbula
    rng_g = np.random.default_rng(19879)
    for y0, bh, shift in (
        (58, 10, -18), (112, 14, 24), (156, 18, -28), (186, 11, 19),
        (222, 16, -22), (254, 12, 26), (288, 15, -16), (318, 9, 14),
    ):
        sl = gl[y0:y0 + bh].copy()
        gl[y0:y0 + bh] = np.roll(sl, shift, axis=1)
        # Estática oscura sobre la línea del rasgón
        gl[y0:y0 + 2] = rng_g.uniform(18, 95, (2, W, 3)) * np.array([1.0, 0.88, 0.65])

    # Contraste más duro y estática fría durante el alarido
    gl = np.clip((gl / 255.0) ** 1.08 * 270.0, 0, 255)
    f1 = _apply_crt_horror(gl, seed=19874, scan_strength=0.22, grain_strength=13.0)
    Image.fromarray(f1).save(OUT / "golden_freddy_face_glitch.png")
    print("OK: golden_freddy_face.png + golden_freddy_face_glitch.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    src = Image.open(REF).convert("RGB")
    build_eyeless_bonnie(src)
    build_golden_freddy(src)


if __name__ == "__main__":
    main()
