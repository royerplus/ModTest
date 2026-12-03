"""
Generador de Diseño Visual Mejorado, Fachada Exterior e Ítems/Props Interactivos Adictivos
para Freddy Fazbear's Pizza (`mod-fnaf1`) — sin tocar ni un píxel de la Oficina del Guardia.

Incluye:
  1. Mejora a resolución 32x32 con ruido fractal y sombreado v9 de las superficies de la pizzería:
     - `pared_pizzeria`, `pared_oscura`, `piso_ajedrez`, `cortina_estrellas`
  2. Nuevos bloques arquitectónicos interiores y exteriores 32x32:
     - `fnaf1:zocalo_pizzeria`, `fnaf1:techo_pizzeria`, `fnaf1:alfombra_confetti`,
       `fnaf1:azulejo_bano`, `fnaf1:piso_cocina`, `fnaf1:ladrillo_exterior`,
       `fnaf1:zocalo_exterior`, `fnaf1:friso_ajedrez`, `fnaf1:estuco_fachada`,
       `fnaf1:toldo_entrada`, `fnaf1:acera_concreto`, `fnaf1:asfalto_calle`, `fnaf1:asfalto_linea`
  3. Props 3D decorativos e interactivos:
     - `fnaf1:puerta_entrada`      Puerta doble comercial aluminio + vidrio con campanita (`fnaf1:puerta_entrada_cc`)
     - `fnaf1:letrero_neon_fazbear` Letrero 3D gigante luminoso "FREDDY FAZBEAR'S PIZZA" + medallón Freddy (3 piezas)
     - `fnaf1:tubo_neon`           Tubo de neón ochentero luminoso (rojo, cian, dorado, morado)
     - `fnaf1:letrero_salida`      Letrero luminoso "EXIT" sobre accesos al vestíbulo
     - `fnaf1:aplique_pared`       Aplique cálido ochentero de pared para pasillos y comedor
     - `fnaf1:foco_escenario`      Reflector 3D de escenario
     - `fnaf1:nube_escenario`      Nube blanca y sol ochentero 3D del Show Stage real de FNAF 1
     - `fnaf1:globos_fiesta`       Racimo 3D de globos festivos interactivos (`fnaf1:globos_cc`)
     - `fnaf1:farola_poste` / `fnaf1:farola_cabeza` Farolas altas del estacionamiento exterior
     - `fnaf1:arcade`              Maquinita Arcade 80s jugable en 3 títulos (`fnaf1:arcade_cc`)
     - `fnaf1:maquina_refrescos`   Fuente de sodas Fizzy-Faz interactiva (`fnaf1:refrescos_cc`)
     - `fnaf1:maquina_chicles`     Máquina retro de chicles y Faz-Tokens (`fnaf1:chicles_cc`)
     - `fnaf1:mostrador_premios`   Caja de canje del Prize Corner (`fnaf1:premios_cc`)
     - `fnaf1:caja_regalo`         Cajas de regalo con listón del Prize Corner
     - `fnaf1:peluche_freddy`, `fnaf1:peluche_bonnie`, `fnaf1:peluche_chica`, `fnaf1:peluche_foxy` (`fnaf1:peluche_cc`)
  4. Ítems portátiles interactivos (`BP/items/`):
     - `fnaf1:faz_token`, `fnaf1:soda_fazbear`, `fnaf1:rebanada_pizza`, `fnaf1:linterna_guardia`
  5. Sonidos `.ogg` sintetizados y partículas atmosféricas exteriores (`fnaf1:halo_farola`, `fnaf1:chispa_neon`).
"""

import json
import math
import os
import subprocess
import sys
import tempfile
import wave

import imageio_ffmpeg
import numpy as np
from PIL import Image

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import fnaf1_v9_tex as T
from fnaf1_v9_modelos import (
    Atlas, C, todas, caras, hueso, geometria, bloque, mat, caja,
    perms_cardinales, l_acero, l_plastico, l_cromo, l_cuero,
)

BASE = os.path.dirname(TOOLS_DIR)
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR = 22050


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def save_png(rel_rp, img):
    p = os.path.join(RP, rel_rp)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p)


# ─────────────────────────────────────────────────────────────
# 1. TEXTURAS ARQUITECTÓNICAS 32x32 (INTERIOR + EXTERIOR)
# ─────────────────────────────────────────────────────────────

def _bloques_concreto(w, h, seed, rgb_base, junta_oscura=0.76):
    t = T.Lienzo(w, h, rgb_base)
    n = T.fbm(w, h, seed, base=4, octavas=4)
    t.mult(0.88 + 0.24 * n)
    t.ruido(2.2, seed + 1)
    # Hiladas 16x8 escalonadas estilo muro pintado comercial de los 80s
    for fila, y0 in enumerate(range(0, h, 8)):
        t.mult(junta_oscura, 0, y0, w - 1, y0)
        if y0 + 1 < h:
            t.mult(1.08, 0, y0 + 1, w - 1, y0 + 1)
        off = 8 if (fila % 2) else 0
        for x0 in range(off, w, 16):
            t.mult(junta_oscura, x0, y0, x0, min(h - 1, y0 + 7))
            if x0 + 1 < w:
                t.mult(1.06, x0 + 1, y0 + 1, x0 + 1, min(h - 1, y0 + 7))
    return t


def tex_pared_oscura():
    t = _bloques_concreto(32, 32, 810, (46, 44, 52), junta_oscura=0.75)
    t.manchas(811, 5, (30, 28, 35), 0.25, radio=(2.0, 4.5))
    return t.imagen()


def tex_pared_pizzeria():
    """Pared icónica real de FNAF 1: bloques oscuros + doble cenefa roja + damero B/N + chispitas confetti 80s."""
    t = _bloques_concreto(32, 32, 820, (52, 49, 58), junta_oscura=0.77)
    # Sombra bajo la moldura
    t.mult(0.72, 0, 9, 31, 9)
    t.mult(0.68, 0, 22, 31, 22)
    # Molduras rojas vibrantes superior e inferior
    t.rect(0, 10, 31, 11, (172, 30, 34))
    t.mult(1.18, 0, 10, 31, 10)
    t.rect(0, 20, 31, 21, (162, 26, 30))
    t.mult(0.82, 0, 21, 31, 21)
    # Dos filas de cuadros 4x4 blanco marfil / negro carbón
    for fila, py in enumerate((12, 16)):
        for col in range(8):
            x0 = col * 4
            blanco = ((fila + col) % 2 == 0)
            rgb = (232, 228, 218) if blanco else (24, 24, 28)
            t.rect(x0, py, x0 + 3, py + 3, rgb)
            t.bisel(x0, py, x0 + 3, py + 3, 1.07 if blanco else 1.18, 0.84)
    # Pequeños destellos de confetti festivo ochentero sobre la cenefa (fiel al comedor de FNAF 1!)
    confetti = [
        (3, 7, (76, 150, 235)), (11, 8, (235, 195, 52)), (19, 6, (186, 82, 214)), (27, 8, (228, 72, 86)),
        (6, 24, (235, 195, 52)), (15, 23, (76, 150, 235)), (24, 24, (186, 82, 214)), (29, 23, (82, 196, 118)),
    ]
    for cx, cy, col in confetti:
        t.pix(cx, cy, col, t=0.78)
        t.pix((cx + 1) % 32, cy, col, t=0.45)
    t.ruido(1.8, 822)
    return t.imagen()


def tex_zocalo_pizzeria():
    """Muro bajo (Y=1) con lambrín oscuro + rodapié de caucho negro biselado en la base."""
    t = _bloques_concreto(32, 32, 830, (42, 40, 48), junta_oscura=0.74)
    # Panel vertical sutil tipo wainscoting comercial
    for x in range(0, 32, 8):
        t.mult(0.84, x, 2, x, 25)
        t.mult(1.07, x + 1, 2, x + 1, 25)
    t.rect(0, 0, 31, 1, (68, 64, 74))
    t.mult(1.12, 0, 0, 31, 0)
    # Zoclo inferior de hule negro (y=26..31)
    t.rect(0, 26, 31, 31, (22, 22, 26))
    t.mult(1.25, 0, 26, 31, 26)
    t.manchas(831, 4, (32, 30, 34), 0.25, zona=(0, 24, 31, 31))
    t.ruido(1.6, 832)
    return t.imagen()


def tex_piso_ajedrez():
    """Baldosas de linóleo ajedrezado B/N 32x32 con brillo encerado sutil, bisel y micro-rayones."""
    t = T.Lienzo(32, 32, (24, 24, 28))
    n = T.fbm(32, 32, 840, base=4, octavas=3)
    for gy in range(2):
        for gx in range(2):
            x0, y0 = gx * 16, gy * 16
            blanco = ((gx + gy) % 2 == 0)
            base = (224, 221, 214) if blanco else (25, 26, 31)
            sub = T.Lienzo(16, 16, base)
            sub_n = n[y0:y0 + 16, x0:x0 + 16]
            sub.mult((0.93 + 0.13 * sub_n) if blanco else (0.86 + 0.28 * sub_n))
            sub.bisel(0, 0, 15, 15, 1.06 if blanco else 1.20, 0.82 if blanco else 0.72)
            # Reflejo diagonal sutil de cera
            for k in range(4, 12):
                sub.pix(k, k - 1, (245, 244, 240) if blanco else (48, 50, 58), t=0.22)
            t.pegar(sub, x0, y0)
    t.rayones(841, 5, f=0.92, largo=(3, 7))
    t.ruido(1.5, 842)
    return t.imagen()


def tex_techo_pizzeria():
    """Plafón comercial acústico 80s (retícula metálica en T + losetas porosas)."""
    t = T.Lienzo(32, 32, (62, 62, 68))
    n = T.fbm(32, 32, 850, base=4, octavas=4)
    t.mult(0.88 + 0.22 * n)
    # Puntos acústicos
    rng = np.random.default_rng(851)
    for _ in range(95):
        t.pixmul(rng.integers(0, 32), rng.integers(0, 32), 0.76)
    # Perfiles metálicos en cruz (16x16)
    for k in (0, 16):
        t.rect(k, 0, k + 1, 31, (42, 44, 49))
        t.mult(1.18, k, 0, k, 31)
        t.rect(0, k, 31, k + 1, (42, 44, 49))
        t.mult(1.18, 0, k, 31, k)
    t.manchas(852, 2, (48, 45, 40), 0.22, radio=(2.5, 4.5))
    return t.imagen()


def tex_alfombra_confetti():
    """Alfombra icónica de arcade y pizzería de los años 80 (fondo índigo oscuro + figuras neón tejidas)."""
    t = T.Lienzo(32, 32, (24, 20, 38))
    n = T.fbm(32, 32, 860, base=4, octavas=4)
    t.mult(0.86 + 0.28 * n)
    t.ruido(2.6, 861, color=True)
    rng = np.random.default_rng(862)
    pal = [
        (236, 64, 122),  # magenta neón
        (46, 198, 228),  # cian eléctrico
        (246, 202, 56),  # amarillo dorado
        (162, 88, 236),  # violeta
        (82, 214, 126),  # verde menta
    ]
    # Pequeños triángulos, zigzags y chispas sin saturar
    pts = [
        (4, 5, 0), (14, 3, 1), (25, 6, 2), (9, 12, 3), (20, 13, 4), (29, 15, 0),
        (3, 21, 2), (12, 20, 1), (22, 23, 3), (7, 28, 4), (18, 29, 0), (27, 27, 1),
    ]
    for x, y, ci in pts:
        col = pal[ci]
        modo = (x + y) % 3
        if modo == 0:
            t.pix(x, y, col, t=0.88)
            t.pix((x + 1) % 32, y, col, t=0.75)
            t.pix(x, (y + 1) % 32, col, t=0.75)
        elif modo == 1:
            t.pix(x, y, col, t=0.85)
            t.pix((x + 1) % 32, (y + 1) % 32, col, t=0.82)
            t.pix((x + 2) % 32, y, col, t=0.72)
        else:
            t.pix(x, y, col, t=0.90)
    return t.imagen()


def tex_cortina_estrellas():
    """Terciopelo morado plisado rico con estrellas bordadas en hilo de oro."""
    t = T.Lienzo(32, 32, (74, 26, 108))
    xs = np.arange(32)
    onda = 0.74 + 0.36 * (0.5 + 0.5 * np.sin(xs * 2 * math.pi / 8.0))
    t.mult(onda[None, :])
    n = T.fbm(32, 32, 870, base=4, octavas=3)
    t.mult(0.92 + 0.16 * n)
    # Cenefa dorada inferior sutil
    for x in range(32):
        if (x // 2) % 2 == 0:
            t.pix(x, 30, (218, 174, 54), t=0.55)
    # Estrellas doradas de 5px y 3px
    for sx, sy, grande in [(6, 7, True), (22, 5, False), (14, 17, False), (26, 19, True), (8, 25, False)]:
        t.pix(sx, sy, (255, 232, 120))
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            t.pix((sx + dx) % 32, (sy + dy) % 32, (238, 192, 58))
        if grande:
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                t.pix((sx + dx) % 32, (sy + dy) % 32, (206, 156, 44), t=0.75)
    t.ruido(1.6, 871)
    return t.imagen()


def tex_azulejo_bano():
    t = T.Lienzo(32, 32, (206, 210, 214))
    n = T.fbm(32, 32, 880, base=4, octavas=3)
    t.mult(0.94 + 0.11 * n)
    for y in range(0, 32, 8):
        for x in range(0, 32, 8):
            t.bisel(x, y, x + 7, y + 7, 1.05, 0.86)
            t.rect(x, y, x + 7, y, (154, 160, 166))
            t.rect(x, y, x, y + 7, (154, 160, 166))
    t.ruido(1.4, 881)
    return t.imagen()


def tex_piso_cocina():
    """Loseta cerámica terracota antideslizante de cocina industrial."""
    t = T.Lienzo(32, 32, (136, 66, 52))
    n = T.fbm(32, 32, 885, base=4, octavas=3)
    t.mult(0.90 + 0.18 * n)
    for y in range(0, 32, 16):
        for x in range(0, 32, 16):
            t.bisel(x, y, x + 15, y + 15, 1.07, 0.84)
            t.rect(x, y, x + 15, y, (58, 52, 50))
            t.rect(x, y, x, y + 15, (58, 52, 50))
    t.manchas(886, 4, (72, 46, 40), 0.22)
    t.ruido(1.8, 887)
    return t.imagen()


def tex_ladrillo_exterior():
    """Ladrillo comercial marrón-rojizo ochentero (inspirado en la fachada real de Freddy Fazbear's Pizza)."""
    t = T.Lienzo(32, 32, (108, 98, 92))  # mortero cemento gris cálido
    rng = np.random.default_rng(890)
    n = T.fbm(32, 32, 891, base=4, octavas=3)
    for fila, y0 in enumerate(range(0, 32, 8)):
        off = 8 if (fila % 2) else 0
        for col in range(-1, 3):
            bx0 = col * 16 + off
            bx1 = bx0 + 14
            v = rng.uniform(0.86, 1.14)
            tono = (
                min(255, 138 * v + rng.uniform(-8, 8)),
                min(255, 68 * v + rng.uniform(-5, 5)),
                min(255, 54 * v + rng.uniform(-4, 4)),
            )
            # Pintar con wrap horizontal limpio
            for py in range(y0 + 1, min(32, y0 + 7)):
                for px in range(bx0, bx1 + 1):
                    wx = px % 32
                    f = 0.90 + 0.20 * n[py, wx]
                    rgb = (tono[0] * f, tono[1] * f, tono[2] * f)
                    t.pix(wx, py, rgb)
                    if py == y0 + 1:
                        t.pixmul(wx, py, 1.12)
                    elif py == y0 + 6:
                        t.pixmul(wx, py, 0.80)
    t.manchas(892, 4, (74, 44, 38), 0.20, radio=(2.0, 5.0))
    t.ruido(2.0, 893)
    return t.imagen()


def tex_zocalo_exterior():
    """Base de concreto arquitectónico + hiladas inferiores de ladrillo."""
    lad = T.Lienzo(32, 32)
    lad.c[:] = np.asarray(tex_ladrillo_exterior().convert("RGB"), dtype=np.float64)
    # Concreto inferior y=18..31
    conc = _bloques_concreto(32, 14, 895, (118, 114, 108), junta_oscura=0.82)
    conc.bisel(0, 0, 31, 13, 1.14, 0.78)
    lad.pegar(conc, 0, 18)
    lad.mult(0.72, 0, 17, 31, 17)
    lad.manchas(896, 5, (64, 62, 58), 0.28, zona=(0, 22, 31, 31))
    return lad.imagen()


def tex_friso_ajedrez():
    """Friso arquitectónico exterior: ladrillo + cornisa crema + franja roja/blanca ajedrezada."""
    t = T.Lienzo(32, 32)
    t.c[:] = np.asarray(tex_ladrillo_exterior().convert("RGB"), dtype=np.float64)
    t.rect(0, 6, 31, 8, (214, 198, 172))
    t.bisel(0, 6, 31, 8, 1.12, 0.80)
    t.rect(0, 9, 31, 10, (176, 32, 34))
    for fila, py in enumerate((11, 15)):
        for col in range(8):
            x0 = col * 4
            es_rojo = ((fila + col) % 2 == 0)
            rgb = (186, 36, 38) if es_rojo else (236, 230, 218)
            t.rect(x0, py, x0 + 3, py + 3, rgb)
            t.bisel(x0, py, x0 + 3, py + 3, 1.08, 0.84)
    t.rect(0, 19, 31, 20, (176, 32, 34))
    t.rect(0, 21, 31, 23, (214, 198, 172))
    t.bisel(0, 21, 31, 23, 1.10, 0.78)
    t.ruido(1.6, 897)
    return t.imagen()


def tex_estuco_fachada():
    """Estuco crema cálido ochentero para el arco frontal de Freddy Fazbear's Pizza."""
    t = T.Lienzo(32, 32, (222, 204, 174))
    n = T.fbm(32, 32, 898, base=4, octavas=4)
    t.mult(0.92 + 0.15 * n)
    # Líneas arquitectónicas sutiles cada 16px
    for y in (0, 16):
        t.mult(0.88, 0, y, 31, y)
        t.mult(1.06, 0, y + 1, 31, y + 1)
    t.manchas(899, 3, (186, 166, 138), 0.18, radio=(2.5, 5.0))
    t.ruido(2.2, 900)
    return t.imagen()


def tex_toldo_entrada():
    """Toldo comercial a franjas rojas y crema de pizzería clásica."""
    t = T.Lienzo(32, 32, (232, 224, 208))
    for col in range(4):
        x0 = col * 8
        es_rojo = (col % 2 == 0)
        rgb = (184, 32, 36) if es_rojo else (238, 232, 218)
        t.rect(x0, 0, x0 + 7, 31, rgb)
        t.mult(1.08, x0 + 1, 0, x0 + 2, 31)
        t.mult(0.84, x0 + 7, 0, x0 + 7, 31)
    n = T.fbm(32, 32, 902, base=4, octavas=3)
    t.mult(0.93 + 0.12 * n)
    t.mult(0.76, 0, 30, 31, 31)
    t.ruido(1.8, 903)
    return t.imagen()


def tex_acera_concreto():
    t = T.Lienzo(32, 32, (158, 156, 150))
    n = T.fbm(32, 32, 905, base=4, octavas=4)
    t.mult(0.90 + 0.18 * n)
    t.bisel(0, 0, 31, 31, 1.08, 0.82)
    t.mult(0.84, 16, 0, 16, 31)
    t.mult(1.06, 17, 0, 17, 31)
    t.ruido(2.4, 906)
    return t.imagen()


def tex_asfalto(con_linea=False):
    t = T.Lienzo(32, 32, (38, 40, 45))
    n = T.fbm(32, 32, 910, base=4, octavas=4)
    t.mult(0.82 + 0.34 * n)
    t.ruido(3.6, 911)
    # Gravilla clara ocasional
    rng = np.random.default_rng(912)
    for _ in range(38):
        t.pix(rng.integers(0, 32), rng.integers(0, 32), (76, 78, 84), t=0.55)
    if con_linea:
        # Franja amarilla reflectante de cajón de estacionamiento a lo largo de Z (x=13..18)
        for py in range(32):
            for px in range(13, 19):
                desgaste = 0.85 + 0.15 * n[py, px]
                t.pix(px, py, (232 * desgaste, 184 * desgaste, 42 * desgaste), t=0.92)
    return t.imagen()


# ─────────────────────────────────────────────────────────────
# 2. PROPS 3D DECORATIVOS E INTERACTIVOS
# ─────────────────────────────────────────────────────────────

def build_puerta_entrada(reg_png, reg_terrain, reg_geo, reg_bp):
    """Puerta comercial 80s de aluminio anodizado bronce/plata + vidrio templado + barra PUSH."""
    a = Atlas(64, 64)
    a.reg("marco", 0, 0, 16, 32, l_acero(16, 32, 920, (164, 170, 178), luz=1.22, sombra=0.68))
    a.reg("zocalo", 16, 0, 16, 12, l_acero(16, 12, 921, (118, 124, 132)))
    # Barra PUSH dorada con letrero rojo/blanco
    push = l_acero(16, 6, 922, (206, 168, 68))
    push.rect(3, 1, 12, 4, (176, 32, 36))
    push.texto("PUSH", 4, 1, (245, 242, 232))
    a.reg("push", 32, 0, 16, 6, push)
    # Vidrio ligeramente azulado translúcido simulado en blend/opaque oscuro elegante con reflejo diagonal
    vid = T.Lienzo(16, 24, (36, 52, 68), a=155.0)
    for k in range(20):
        vid.linea(2, k, min(14, 2 + k // 2), max(1, k - 5), (170, 210, 238), t=0.35, a=185.0)
    vid.bisel(0, 0, 15, 23, 1.18, 0.78)
    a.reg("vidrio", 0, 32, 16, 24, vid)
    # Calcomanía "WELCOME! FREDDY'S" en mitad superior
    cal = T.Lienzo(16, 24, (36, 52, 68), a=155.0)
    for k in range(18):
        cal.linea(2, k, min(14, 2 + k // 2), max(1, k - 5), (170, 210, 238), t=0.32, a=180.0)
    cal.rect(2, 14, 13, 20, (186, 34, 38), a=245.0)
    cal.rect(3, 15, 12, 19, (242, 234, 214), a=245.0)
    cal.texto("OPEN", 3, 15, (182, 30, 34))
    a.reg("vidrio_top", 16, 32, 16, 24, cal)

    save_png("textures/fnaf1/blocks/puerta_entrada.png", a.imagen())
    reg_terrain["fnaf1_puerta_entrada"] = "textures/fnaf1/blocks/puerta_entrada"

    def _hoja_cubos(es_alta, abierta, der):
        # Cerrada: en el plano Z=-1..1; Abierta: girada 90 grados hacia adentro/afuera pegada al borde X
        cubos = []
        v_key = "vidrio_top" if es_alta else "vidrio"
        if not abierta:
            # Postes laterales de aluminio
            cubos.append(C([-8, 0, -1.2], [2.2, 16, 2.4], todas(a["marco"])))
            cubos.append(C([5.8, 0, -1.2], [2.2, 16, 2.4], todas(a["marco"])))
            if not es_alta:
                cubos.append(C([-5.8, 0, -1.1], [11.6, 5, 2.2], todas(a["zocalo"])))
                cubos.append(C([-5.8, 5, -0.5], [11.6, 11, 1.0], todas(a[v_key], mat="vidrio")))
                cubos.append(C([-6.0, 12.5, -1.9], [12.0, 2.2, 3.8], todas(a["push"])))
            else:
                cubos.append(C([-5.8, 13.5, -1.2], [11.6, 2.5, 2.4], todas(a["marco"])))
                cubos.append(C([-5.8, 0, -0.5], [11.6, 13.5, 1.0], todas(a[v_key], mat="vidrio")))
        else:
            # Hoja abatida 90° en el costado izquierdo (-8..-5.6) o derecho (5.6..8) hacia +Z (0..15)
            x0 = 5.6 if der else -8.0
            cubos.append(C([x0, 0, -1.0], [2.4, 16, 2.2], todas(a["marco"])))
            cubos.append(C([x0, 0, 13.8], [2.4, 16, 2.2], todas(a["marco"])))
            if not es_alta:
                cubos.append(C([x0 + 0.1, 0, 1.2], [2.2, 5, 12.6], todas(a["zocalo"])))
                cubos.append(C([x0 + 0.7, 5, 1.2], [1.0, 11, 12.6], todas(a[v_key], mat="vidrio")))
                cubos.append(C([x0 - 0.6, 12.5, 1.0], [3.6, 2.2, 12.8], todas(a["push"])))
            else:
                cubos.append(C([x0, 13.5, 1.2], [2.4, 2.5, 12.6], todas(a["marco"])))
                cubos.append(C([x0 + 0.7, 0, 1.2], [1.0, 13.5, 12.6], todas(a[v_key], mat="vidrio")))
        return cubos

    perms = list(perms_cardinales())
    for mitad in (0, 1):
        for abierta in (0, 1):
            for bisagra in (0, 1):
                gname = f"fnaf1_puerta_entrada_{mitad}_{abierta}_{bisagra}"
                gid = f"geometry.{gname}"
                reg_geo[gname] = geometria(gid, 64, 64, [hueso("root", _hoja_cubos(mitad == 1, abierta == 1, bisagra == 1))])
                p_comp = {
                    "minecraft:geometry": gid,
                    "minecraft:collision_box": False if abierta == 1 else caja([-8, 0, -1.5], [16, 16, 3.0]),
                    "minecraft:selection_box": caja([5.4 if bisagra else -8, 0, -1.5], [2.6, 16, 17.5]) if abierta == 1 else caja([-8, 0, -2.0], [16, 16, 4.0]),
                }
                perms.append({
                    "condition": f"q.block_state('fnaf1:mitad') == {mitad} && q.block_state('fnaf1:abierta') == {abierta} && q.block_state('fnaf1:bisagra') == {bisagra}",
                    "components": p_comp,
                })

    reg_bp["puerta_entrada"] = bloque(
        "fnaf1:puerta_entrada",
        "Puerta Comercial de Entrada FNAF",
        "geometry.fnaf1_puerta_entrada_0_0_0",
        {"*": mat("fnaf1_puerta_entrada", "opaque"), "vidrio": mat("fnaf1_puerta_entrada", "blend")},
        coll=caja([-8, 0, -1.5], [16, 16, 3.0]),
        sel=caja([-8, 0, -2.0], [16, 16, 4.0]),
        estados={"fnaf1:mitad": [0, 1], "fnaf1:abierta": [0, 1], "fnaf1:bisagra": [0, 1]},
        perms=perms[4:],  # perms_cardinales() ya las agrega bloque()
        extra={"fnaf1:puerta_entrada_cc": {}},
        categoria="construction",
    )


def build_letrero_neon_fazbear(reg_png, reg_terrain, reg_geo, reg_bp):
    """Letrero 3D gigante luminoso de 3 bloques de ancho: [0='FREDDY'] [1=Medallón Freddy + 'FAZBEAR'] [2='PIZZA']."""
    a = Atlas(128, 64)
    caja_metal = l_acero(32, 24, 930, (34, 32, 38), luz=1.2, sombra=0.65)
    a.reg("caja", 0, 0, 32, 24, caja_metal)

    def panel_neon(txt1, txt2, col_borde, col_txt1, col_txt2):
        p = T.Lienzo(32, 22, (24, 14, 20))
        p.rect(1, 1, 30, 20, col_borde)
        p.rect(3, 3, 28, 18, (32, 16, 22))
        w1 = T.ancho_texto(txt1, 1, 1)
        p.texto(txt1, max(3, (32 - w1) // 2), 5, col_txt1)
        if txt2:
            w2 = T.ancho_texto(txt2, 1, 1)
            p.texto(txt2, max(3, (32 - w2) // 2), 12, col_txt2)
        return p

    a.reg("izq", 32, 0, 32, 22, panel_neon("FREDDY", "FUN!", (236, 56, 56), (255, 226, 92), (108, 228, 255)))
    a.reg("der", 64, 0, 32, 22, panel_neon("PIZZA", "SHOW", (236, 56, 56), (255, 92, 82), (255, 232, 110)))

    # Panel central con cara pixel-art luminosa de Freddy Fazbear + "FAZBEAR"
    cen = T.Lienzo(32, 28, (26, 14, 18))
    cen.rect(1, 1, 30, 26, (250, 196, 56))
    cen.rect(3, 3, 28, 24, (38, 20, 24))
    # Sombrero de copa negro + cinta roja
    cen.rect(12, 3, 19, 6, (26, 26, 32))
    cen.rect(10, 6, 21, 7, (32, 32, 38))
    cen.rect(12, 5, 19, 5, (214, 42, 46))
    # Orejas + cabeza de Freddy
    cen.elipse(9.5, 8.5, 2.4, 2.4, (168, 106, 52))
    cen.elipse(21.5, 8.5, 2.4, 2.4, (168, 106, 52))
    cen.elipse(15.5, 12.0, 6.0, 5.2, (182, 116, 58))
    cen.elipse(15.5, 14.0, 4.4, 2.6, (218, 158, 96))
    # Ojos celestes brillantes + nariz negra + moño
    cen.rect(12, 10, 13, 11, (112, 226, 255))
    cen.rect(18, 10, 19, 11, (112, 226, 255))
    cen.rect(14, 12, 17, 13, (22, 20, 24))
    cen.rect(13, 17, 18, 18, (218, 38, 42))
    w_f = T.ancho_texto("FAZBEAR", 1, 1)
    cen.texto("FAZBEAR", max(2, (32 - w_f) // 2), 20, (255, 232, 108))
    a.reg("cen", 96, 0, 32, 28, cen)

    save_png("textures/fnaf1/blocks/letrero_neon_fazbear.png", a.imagen())
    reg_terrain["fnaf1_letrero_neon_fazbear"] = "textures/fnaf1/blocks/letrero_neon_fazbear"

    # Pieza 0 (izq), Pieza 1 (centro más alto con medallón), Pieza 2 (der)
    for idx, key, h_px in [(0, "izq", 18), (1, "cen", 24), (2, "der", 18)]:
        gname = f"fnaf1_letrero_neon_{idx}"
        cubos = [
            C([-8, 0, 4.5], [16, h_px, 3.5], todas(a["caja"])),
            C([-8, 1, 3.6], [16, h_px - 2, 1.0], caras(
                n=[a[key], "emissive"], s=a["caja"], e=a["caja"], w=a["caja"], u=a["caja"], d=a["caja"]
            )),
        ]
        reg_geo[gname] = geometria(f"geometry.{gname}", 128, 64, [hueso("root", cubos)])

    perms = [
        {"condition": f"q.block_state('fnaf1:pieza') == {i}", "components": {"minecraft:geometry": f"geometry.fnaf1_letrero_neon_{i}"}}
        for i in (0, 1, 2)
    ]
    reg_bp["letrero_neon_fazbear"] = bloque(
        "fnaf1:letrero_neon_fazbear",
        "Letrero Neon Freddy Fazbear's Pizza",
        "geometry.fnaf1_letrero_neon_1",
        {
            "*": mat("fnaf1_letrero_neon_fazbear", "opaque"),
            "emissive": mat("fnaf1_letrero_neon_fazbear", "opaque", fd=False, ao=False),
        },
        coll=False,
        sel=caja([-8, 0, 3.5], [16, 16, 4.5]),
        luz=15,
        estados={"fnaf1:pieza": [0, 1, 2]},
        perms=perms,
    )


def build_luces_y_escenario(reg_png, reg_terrain, reg_geo, reg_bp):
    """Tubos de neón, letrero EXIT, apliques cálidos de pared, reflectores, nubes del escenario y farolas."""
    a = Atlas(64, 64)
    a.reg("metal", 0, 0, 16, 16, l_acero(16, 16, 940, (48, 50, 56)))
    a.reg("laton", 16, 0, 16, 16, l_acero(16, 16, 941, (196, 156, 66)))
    # 4 colores de tubo neón
    neon_cols = [(255, 72, 82), (76, 224, 255), (255, 214, 84), (206, 96, 255)]
    for i, rgb in enumerate(neon_cols):
        n_l = T.Lienzo(16, 4, rgb)
        n_l.rect(0, 1, 15, 2, (min(255, rgb[0] + 45), min(255, rgb[1] + 45), min(255, rgb[2] + 45)))
        a.reg(f"neon_{i}", 32, i * 4, 16, 4, n_l)
    # Letrero EXIT luminoso
    ex = T.Lienzo(20, 10, (226, 224, 218))
    ex.rect(1, 1, 18, 8, (198, 28, 32))
    ex.texto("EXIT", 3, 3, (255, 246, 240))
    a.reg("exit", 0, 16, 20, 10, ex)
    # Pantalla cálida de aplique / farola
    luz_cal = T.Lienzo(16, 16, (255, 228, 156))
    luz_cal.elipse(7.5, 7.5, 6.0, 6.0, (255, 246, 208))
    luz_cal.bisel(0, 0, 15, 15, 1.06, 0.86)
    a.reg("luz_calida", 20, 16, 16, 16, luz_cal)
    # Nube blanca FNAF 1 + Sol sonriente ochentero
    nube = l_plastico(24, 16, 942, (242, 244, 248))
    a.reg("nube", 0, 32, 24, 16, nube)
    sol = l_plastico(20, 20, 943, (248, 198, 52))
    sol.elipse(9.5, 9.5, 6.5, 6.5, (255, 224, 88))
    sol.rect(7, 7, 8, 8, (48, 34, 22))
    sol.rect(11, 7, 12, 8, (48, 34, 22))
    sol.linea(7, 12, 12, 12, (186, 62, 36))
    a.reg("sol", 24, 32, 20, 20, sol)

    save_png("textures/fnaf1/blocks/luces_pizzeria.png", a.imagen())
    reg_terrain["fnaf1_luces_pizzeria"] = "textures/fnaf1/blocks/luces_pizzeria"

    mats_em = {
        "*": mat("fnaf1_luces_pizzeria", "opaque"),
        "emissive": mat("fnaf1_luces_pizzeria", "opaque", fd=False, ao=False),
    }

    # 1. Tubo de neón (4 colores)
    for i in range(4):
        gname = f"fnaf1_tubo_neon_{i}"
        cubos = [
            C([-7, 7, 6.8], [2, 2, 1.2], todas(a["metal"])),
            C([5, 7, 6.8], [2, 2, 1.2], todas(a["metal"])),
            C([-8, 7.2, 5.8], [16, 1.6, 1.4], todas(a[f"neon_{i}"], mat="emissive")),
        ]
        reg_geo[gname] = geometria(f"geometry.{gname}", 64, 64, [hueso("root", cubos)])
    reg_bp["tubo_neon"] = bloque(
        "fnaf1:tubo_neon", "Tubo de Neon Ochentero", "geometry.fnaf1_tubo_neon_0", mats_em,
        coll=False, sel=caja([-8, 6, 5.5], [16, 4, 2.5]), luz=14,
        estados={"fnaf1:color": [0, 1, 2, 3]},
        perms=[{"condition": f"q.block_state('fnaf1:color') == {i}", "components": {"minecraft:geometry": f"geometry.fnaf1_tubo_neon_{i}"}} for i in range(4)],
    )

    # 2. Letrero EXIT
    reg_geo["fnaf1_letrero_salida"] = geometria("geometry.fnaf1_letrero_salida", 64, 64, [hueso("root", [
        C([-5.5, 9, 6.2], [11, 5.5, 1.8], caras(n=[a["exit"], "emissive"], s=a["metal"], e=a["metal"], w=a["metal"], u=a["metal"], d=a["metal"])),
    ])])
    reg_bp["letrero_salida"] = bloque(
        "fnaf1:letrero_salida", "Letrero Luminoso EXIT", "geometry.fnaf1_letrero_salida", mats_em,
        coll=False, sel=caja([-6, 8.5, 6.0], [12, 6.5, 2.0]), luz=12,
    )

    # 3. Aplique cálido de pared
    reg_geo["fnaf1_aplique_pared"] = geometria("geometry.fnaf1_aplique_pared", 64, 64, [hueso("root", [
        C([-2.5, 4, 6.5], [5, 7, 1.5], todas(a["laton"])),
        C([-1.0, 6, 4.5], [2, 1.5, 2.2], todas(a["laton"])),
        C([-3.0, 7.2, 3.2], [6, 5.5, 3.5], todas(a["luz_calida"], mat="emissive")),
    ])])
    reg_bp["aplique_pared"] = bloque(
        "fnaf1:aplique_pared", "Aplique Calido de Pared FNAF", "geometry.fnaf1_aplique_pared", mats_em,
        coll=False, sel=caja([-3.5, 4, 3.0], [7, 9, 5.0]), luz=13,
    )

    # 4. Reflector de escenario (techo)
    reg_geo["fnaf1_foco_escenario"] = geometria("geometry.fnaf1_foco_escenario", 64, 64, [hueso("root", [
        C([-1.5, 11, -1.5], [3, 5, 3], todas(a["metal"])),
        C([-3.0, 5.5, -3.5], [6, 6, 7], caras(n=[a["luz_calida"], "emissive"], s=a["metal"], e=a["metal"], w=a["metal"], u=a["metal"], d=[a["luz_calida"], "emissive"]), rot=[22, 0, 0], piv=[0, 8.5, 0]),
    ])])
    reg_bp["foco_escenario"] = bloque(
        "fnaf1:foco_escenario", "Reflector de Escenario FNAF", "geometry.fnaf1_foco_escenario", mats_em,
        coll=False, sel=caja([-3.5, 5, -3.5], [7, 11, 7]), luz=13,
    )

    # 5. Nube blanca / Sol de escenario FNAF 1
    reg_geo["fnaf1_nube_escenario_0"] = geometria("geometry.fnaf1_nube_escenario_0", 64, 64, [hueso("root", [
        C([-7.5, 3, 6.0], [15, 7, 2.0], todas(a["nube"])),
        C([-5.0, 9.5, 5.8], [6.5, 4.5, 2.2], todas(a["nube"])),
        C([0.5, 8.5, 5.9], [5.5, 3.8, 2.1], todas(a["nube"])),
    ])])
    reg_geo["fnaf1_nube_escenario_1"] = geometria("geometry.fnaf1_nube_escenario_1", 64, 64, [hueso("root", [
        C([-5.5, 2.5, 5.8], [11, 11, 2.2], caras(n=a["sol"], s=a["laton"], e=a["laton"], w=a["laton"], u=a["laton"], d=a["laton"])),
        C([-7.5, 6.5, 6.3], [15, 3, 1.5], todas(a["laton"])),
        C([-1.5, 0.5, 6.3], [3, 15, 1.5], todas(a["laton"])),
    ])])
    reg_bp["nube_escenario"] = bloque(
        "fnaf1:nube_escenario", "Decorado de Nube / Sol de Escenario", "geometry.fnaf1_nube_escenario_0", mats_em,
        coll=False, sel=caja([-7.5, 2, 5.5], [15, 12, 2.5]),
        estados={"fnaf1:tipo": [0, 1]},
        perms=[
            {"condition": "q.block_state('fnaf1:tipo') == 0", "components": {"minecraft:geometry": "geometry.fnaf1_nube_escenario_0"}},
            {"condition": "q.block_state('fnaf1:tipo') == 1", "components": {"minecraft:geometry": "geometry.fnaf1_nube_escenario_1"}},
        ],
    )

    # 6. Farola exterior de estacionamiento (poste + cabeza doble de vapor de sodio)
    reg_geo["fnaf1_farola_poste"] = geometria("geometry.fnaf1_farola_poste", 64, 64, [hueso("root", [
        C([-1.8, 0, -1.8], [3.6, 16, 3.6], todas(a["metal"])),
    ])])
    reg_bp["farola_poste"] = bloque(
        "fnaf1:farola_poste", "Poste de Farola Exterior", "geometry.fnaf1_farola_poste", mats_em,
        coll=caja([-2, 0, -2], [4, 16, 4]), sel=caja([-2.5, 0, -2.5], [5, 16, 5]), rotar=False, categoria="construction",
    )

    reg_geo["fnaf1_farola_cabeza"] = geometria("geometry.fnaf1_farola_cabeza", 64, 64, [hueso("root", [
        C([-2.0, 0, -2.0], [4.0, 12, 4.0], todas(a["metal"])),
        C([-13.0, 10.5, -1.5], [26.0, 2.2, 3.0], todas(a["metal"])),
        C([-14.0, 8.2, -3.5], [6.5, 2.8, 7.0], caras(d=[a["luz_calida"], "emissive"], n=a["metal"], s=a["metal"], e=a["metal"], w=a["metal"], u=a["metal"])),
        C([7.5, 8.2, -3.5], [6.5, 2.8, 7.0], caras(d=[a["luz_calida"], "emissive"], n=a["metal"], s=a["metal"], e=a["metal"], w=a["metal"], u=a["metal"])),
    ])])
    reg_bp["farola_cabeza"] = bloque(
        "fnaf1:farola_cabeza", "Luminaria Doble de Estacionamiento", "geometry.fnaf1_farola_cabeza", mats_em,
        coll=caja([-2, 0, -2], [4, 13, 4]), sel=caja([-8, 6, -4], [16, 8, 8]), luz=15, categoria="construction",
    )


def build_arcade_y_maquinas(reg_png, reg_terrain, reg_geo, reg_bp):
    """Maquinita Arcade 80s (3 juegos!), Fuente de Sodas Fizzy-Faz, Máquina de Chicles, Mostrador de Premios, Globos y Regalos."""
    # --- A. ARCADE 80S (3 variantes de gabinete!) ---
    a = Atlas(128, 64)
    # 3 juegos: 0=Freddy's Pizza Run (rojo/dorado), 1=Bonnie's Space Jam (índigo/cian), 2=Foxy's Pirate Cove (carmesí/ámbar)
    temas = [
        ("FAZ", (152, 32, 38), (255, 206, 62), (42, 22, 18), (236, 136, 56)),
        ("JAM", (48, 38, 132), (82, 228, 255), (16, 20, 48), (166, 98, 255)),
        ("FOX", (126, 28, 32), (255, 168, 54), (18, 36, 52), (238, 74, 62)),
    ]
    a.reg("back", 96, 0, 24, 32, l_acero(24, 32, 950, (28, 28, 34)))
    coin = l_acero(20, 16, 951, (36, 38, 44))
    coin.rect(5, 4, 8, 9, (214, 52, 42))
    coin.rect(11, 4, 14, 9, (214, 52, 42))
    coin.rect(7, 11, 12, 14, (18, 18, 22))
    a.reg("coin", 96, 32, 20, 16, coin)

    ctrl = l_plastico(20, 10, 952, (32, 32, 40))
    ctrl.elipse(5, 5, 2.2, 2.2, (228, 42, 46))
    ctrl.elipse(12, 4, 1.3, 1.3, (248, 206, 54))
    ctrl.elipse(15, 6, 1.3, 1.3, (66, 206, 255))
    ctrl.elipse(16, 3, 1.3, 1.3, (92, 224, 112))
    a.reg("ctrl", 96, 48, 20, 10, ctrl)

    for idx, (titulo, col_lat, col_marq, col_bg, col_spr) in enumerate(temas):
        ox = idx * 32
        lat = l_plastico(16, 32, 960 + idx, col_lat)
        lat.linea(2, 4, 13, 16, col_marq)
        lat.linea(13, 16, 3, 28, col_marq)
        a.reg(f"lat_{idx}", ox, 0, 16, 32, lat)

        marq = T.Lienzo(16, 8, (22, 16, 28))
        marq.rect(0, 0, 15, 7, col_marq)
        marq.rect(1, 1, 14, 6, (32, 20, 38))
        mw = T.ancho_texto(titulo, 1, 1)
        marq.texto(titulo, max(2, (16 - mw) // 2), 2, col_marq)
        a.reg(f"marq_{idx}", ox + 16, 0, 16, 8, marq)

        scr = T.Lienzo(16, 16, col_bg)
        # Escena pixel-art retro en pantalla CRT!
        scr.rect(1, 13, 14, 14, (78, 186, 88) if idx == 0 else ((76, 98, 196) if idx == 1 else (212, 174, 92)))
        scr.rect(6, 7, 9, 12, col_spr)
        scr.rect(7, 5, 8, 6, col_marq)
        scr.pix(3, 4, (255, 240, 120))
        scr.pix(12, 6, (255, 92, 92))
        scr.pix(11, 3, (120, 235, 255))
        for sy in range(0, 16, 2):
            scr.mult(0.86, 0, sy, 15, sy)
        scr.bisel(0, 0, 15, 15, 0.75, 0.75)
        a.reg(f"scr_{idx}", ox + 16, 8, 16, 16, scr)

    save_png("textures/fnaf1/blocks/arcade_80s.png", a.imagen())
    reg_terrain["fnaf1_arcade_80s"] = "textures/fnaf1/blocks/arcade_80s"

    for idx in range(3):
        gname = f"fnaf1_arcade_{idx}"
        cubos = [
            # Base inferior y monedero (y=0..12)
            C([-6.5, 0, -6.0], [13, 12, 13.0], caras(
                n=a["coin"], s=a["back"], e=a[f"lat_{idx}"], w=a[f"lat_{idx}"], u=a["back"], d=a["back"]
            )),
            # Panel de joystick y botones sobresaliente (y=11.5..14, z=-7.5..-3)
            C([-6.5, 11.5, -7.5], [13, 2.5, 5.5], caras(
                u=a["ctrl"], n=a[f"lat_{idx}"], s=a["back"], e=a[f"lat_{idx}"], w=a[f"lat_{idx}"], d=a["back"]
            )),
            # Cuerpo superior + pantalla CRT luminosa (y=12..23)
            C([-6.5, 12, -4.2], [13, 11, 11.2], caras(
                n=[a[f"scr_{idx}"], "emissive"], s=a["back"], e=a[f"lat_{idx}"], w=a[f"lat_{idx}"], u=a["back"], d=a["back"]
            )),
            # Marquesina superior iluminada (y=23..27.5, ligeramente adelantada!)
            C([-6.5, 23, -6.2], [13, 4.5, 13.2], caras(
                n=[a[f"marq_{idx}"], "emissive"], s=a["back"], e=a[f"lat_{idx}"], w=a[f"lat_{idx}"], u=a[f"lat_{idx}"], d=a["back"]
            )),
        ]
        reg_geo[gname] = geometria(f"geometry.{gname}", 128, 64, [hueso("root", cubos)])

    reg_bp["arcade"] = bloque(
        "fnaf1:arcade",
        "Maquinita Arcade 80s Jugable",
        "geometry.fnaf1_arcade_0",
        {
            "*": mat("fnaf1_arcade_80s", "opaque"),
            "emissive": mat("fnaf1_arcade_80s", "opaque", fd=False, ao=False),
        },
        coll=caja([-6.5, 0, -6.5], [13, 16, 13.5]),
        sel=caja([-6.5, 0, -7.5], [13, 16, 14.5]),
        luz=10,
        estados={"fnaf1:juego": [0, 1, 2]},
        perms=[{"condition": f"q.block_state('fnaf1:juego') == {i}", "components": {"minecraft:geometry": f"geometry.fnaf1_arcade_{i}"}} for i in range(3)],
        extra={"fnaf1:arcade_cc": {}},
    )

    # --- B. FUENTE DE SODAS FIZZY-FAZ + MÁQUINA DE CHICLES + MOSTRADOR PREMIOS + GLOBOS + REGALOS ---
    b = Atlas(128, 64)
    b.reg("inox", 0, 0, 20, 24, l_acero(20, 24, 970, (176, 182, 190), luz=1.22, sombra=0.70))
    b.reg("rojo_m", 20, 0, 20, 24, l_plastico(20, 24, 971, (196, 34, 38)))
    # Frente luminoso Fizzy-Faz
    soda_f = T.Lienzo(20, 14, (28, 24, 36))
    soda_f.rect(1, 1, 18, 6, (226, 44, 52))
    soda_f.texto("SODA", 3, 2, (255, 236, 120))
    for k, col in enumerate([(236, 56, 56), (248, 168, 42), (72, 196, 255), (182, 84, 238)]):
        soda_f.rect(2 + k * 4, 8, 4 + k * 4, 12, col)
    b.reg("soda_f", 40, 0, 20, 14, soda_f)

    # Globo de chicles de colores
    chicles = T.Lienzo(16, 16, (214, 232, 246))
    rng = np.random.default_rng(972)
    gcols = [(236, 54, 62), (248, 204, 48), (66, 182, 246), (92, 214, 108), (214, 88, 228)]
    for py in range(5, 15):
        for px in range(1, 15):
            chicles.pix(px, py, gcols[rng.integers(0, len(gcols))])
    chicles.bisel(0, 0, 15, 15, 1.12, 0.80)
    b.reg("chicles", 60, 0, 16, 16, chicles)

    # Mostrador / Caja de canje del Prize Corner
    prem_f = l_plastico(24, 16, 973, (96, 42, 132))
    prem_f.rect(1, 2, 22, 7, (248, 202, 58))
    prem_f.texto("PRIZE", 3, 2, (88, 24, 112))
    prem_f.rect(2, 9, 21, 14, (36, 28, 48))
    prem_f.texto("3 TOK", 3, 9, (112, 236, 255))
    b.reg("prem_f", 76, 0, 24, 16, prem_f)

    # Colores brillantes para globos y cajas de regalo
    for idx, rgb in enumerate([(232, 48, 58), (248, 198, 46), (64, 168, 246), (178, 76, 236), (82, 208, 112)]):
        gl = l_plastico(12, 12, 980 + idx, rgb)
        gl.pix(3, 3, (255, 255, 255), t=0.75)
        gl.pix(4, 3, (255, 255, 255), t=0.55)
        b.reg(f"col_{idx}", idx * 16, 32, 12, 12, gl)
        # Textura de regalo con listón cruzado dorado/blanco
        rg = l_plastico(16, 16, 990 + idx, rgb)
        cinta = (252, 224, 92) if idx != 1 else (232, 46, 56)
        rg.rect(7, 0, 8, 15, cinta)
        rg.rect(0, 7, 15, 8, cinta)
        b.reg(f"reg_{idx}", idx * 16, 48, 16, 16, rg)

    save_png("textures/fnaf1/blocks/props_interactivos.png", b.imagen())
    reg_terrain["fnaf1_props_interactivos"] = "textures/fnaf1/blocks/props_interactivos"
    mats_props = {
        "*": mat("fnaf1_props_interactivos", "opaque"),
        "emissive": mat("fnaf1_props_interactivos", "opaque", fd=False, ao=False),
    }

    # 1. Máquina de Refrescos Fizzy-Faz
    reg_geo["fnaf1_maquina_refrescos"] = geometria("geometry.fnaf1_maquina_refrescos", 128, 64, [hueso("root", [
        C([-6, 0, -5], [12, 9, 11], todas(b["inox"])),
        C([-5.5, 0.5, -5.4], [11, 2, 2.5], todas(b["rojo_m"])),  # bandeja goteo
        C([-6, 9, -2], [12, 13, 8], caras(n=[b["soda_f"], "emissive"], s=b["inox"], e=b["rojo_m"], w=b["rojo_m"], u=b["rojo_m"], d=b["inox"])),
        C([3.5, 9, -5.2], [2.2, 9, 2.5], todas(b["col_1"])),      # torre de vasos
    ])])
    reg_bp["maquina_refrescos"] = bloque(
        "fnaf1:maquina_refrescos", "Fuente de Sodas Fizzy-Faz", "geometry.fnaf1_maquina_refrescos", mats_props,
        coll=caja([-6, 0, -5.5], [12, 16, 11.5]), sel=caja([-6, 0, -5.5], [12, 16, 11.5]), luz=8,
        extra={"fnaf1:refrescos_cc": {}},
    )

    # 2. Máquina de Chicles y Faz-Tokens
    reg_geo["fnaf1_maquina_chicles"] = geometria("geometry.fnaf1_maquina_chicles", 128, 64, [hueso("root", [
        C([-4.5, 0, -4.5], [9, 2, 9], todas(b["inox"])),
        C([-1.5, 2, -1.5], [3, 7, 3], todas(b["inox"])),
        C([-4.0, 9, -4.0], [8, 6, 8], todas(b["rojo_m"])),
        C([-1.5, 11, -4.8], [3, 2.5, 1], todas(b["inox"])),
        C([-4.5, 15, -4.5], [9, 8.5, 9], todas(b["chicles"])),
        C([-2.5, 23.5, -2.5], [5, 1.5, 5], todas(b["rojo_m"])),
    ])])
    reg_bp["maquina_chicles"] = bloque(
        "fnaf1:maquina_chicles", "Maquina de Chicles y Faz-Tokens", "geometry.fnaf1_maquina_chicles", mats_props,
        coll=caja([-4.5, 0, -4.5], [9, 16, 9]), sel=caja([-4.5, 0, -4.5], [9, 16, 9]),
        extra={"fnaf1:chicles_cc": {}},
    )

    # 3. Mostrador / Caja de Canje del Prize Corner
    reg_geo["fnaf1_mostrador_premios"] = geometria("geometry.fnaf1_mostrador_premios", 128, 64, [hueso("root", [
        C([-7, 0, -5], [14, 8, 10], caras(n=[b["prem_f"], "emissive"], s=b["inox"], e=b["inox"], w=b["inox"], u=b["inox"], d=b["inox"])),
        C([-5, 8, -2], [10, 5, 6], caras(n=[b["prem_f"], "emissive"], s=b["inox"], e=b["inox"], w=b["inox"], u=b["col_1"], d=b["inox"])),
    ])])
    reg_bp["mostrador_premios"] = bloque(
        "fnaf1:mostrador_premios", "Caja de Canje del Prize Corner", "geometry.fnaf1_mostrador_premios", mats_props,
        coll=caja([-7, 0, -5], [14, 13, 10]), sel=caja([-7, 0, -5], [14, 13, 10]), luz=9,
        extra={"fnaf1:premios_cc": {}},
    )

    # 4. Racimo 3D de Globos de Fiesta (interactivos!)
    reg_geo["fnaf1_globos_fiesta"] = geometria("geometry.fnaf1_globos_fiesta", 128, 64, [hueso("root", [
        C([-2.5, 0, -2.5], [5, 1.8, 5], todas(b["col_1"])),  # pesa dorada en forma de base
        C([-0.4, 1.8, -0.4], [0.8, 17, 0.8], todas(b["inox"])),
        C([-5.5, 17, -2.5], [5.5, 7, 5.5], todas(b["col_0"])),   # globo rojo
        C([0.2, 19, -3.0], [5.5, 7, 5.5], todas(b["col_2"])),    # globo azul
        C([-2.8, 21.5, 0.5], [5.5, 7, 5.5], todas(b["col_3"])),  # globo morado
        C([-1.5, 15.5, -4.8], [4.8, 6, 4.8], todas(b["col_1"])), # globo amarillo
    ])])
    reg_bp["globos_fiesta"] = bloque(
        "fnaf1:globos_fiesta", "Racimo de Globos de Fiesta FNAF", "geometry.fnaf1_globos_fiesta", mats_props,
        coll=False, sel=caja([-5.5, 0, -5.0], [11, 16, 10.5]),
        extra={"fnaf1:globos_cc": {}},
    )

    # 5. Cajas de Regalo con Listón (Prize Corner)
    for i in range(3):
        gname = f"fnaf1_caja_regalo_{i}"
        reg_geo[gname] = geometria(f"geometry.{gname}", 128, 64, [hueso("root", [
            C([-5.5, 0, -5.5], [8.5, 8, 8.5], todas(b[f"reg_{i}"])),
            C([-6.0, 7.5, -6.0], [9.5, 2, 9.5], todas(b[f"reg_{i}"])),
            C([0.5, 0, -1.0], [6.0, 6, 6.0], todas(b[f"reg_{(i + 1) % 5}"])),
        ])])
    reg_bp["caja_regalo"] = bloque(
        "fnaf1:caja_regalo", "Cajas de Regalo Prize Corner", "geometry.fnaf1_caja_regalo_0", mats_props,
        coll=caja([-6, 0, -6], [12.5, 9.5, 12]), sel=caja([-6, 0, -6], [12.5, 9.5, 12]),
        estados={"fnaf1:color": [0, 1, 2]},
        perms=[{"condition": f"q.block_state('fnaf1:color') == {i}", "components": {"minecraft:geometry": f"geometry.fnaf1_caja_regalo_{i}"}} for i in range(3)],
    )


def build_peluches_3d(reg_png, reg_terrain, reg_geo, reg_bp):
    """Los 4 peluches coleccionables oficiales de FNAF 1 (Freddy, Bonnie, Chica, Foxy) con *Honk!* al tocarlos!"""
    specs = [
        ("freddy", "Peluche de Freddy Fazbear", (148, 92, 46), (196, 138, 82), (76, 198, 248), (24, 24, 28)),
        ("bonnie", "Peluche de Bonnie",         (88, 76, 168), (154, 144, 214), (224, 62, 118), (212, 34, 38)),
        ("chica",  "Peluche de Chica",          (236, 192, 44), (242, 132, 34), (196, 72, 224), (242, 240, 234)),
        ("foxy",   "Peluche de Foxy el Pirata", (178, 52, 42), (218, 134, 96), (246, 196, 52), (32, 32, 36)),
    ]
    a = Atlas(128, 64)
    for idx, (cid, _, c_main, c_sec, c_eye, c_acc) in enumerate(specs):
        ox = idx * 32
        body = l_plastico(16, 16, 1010 + idx, c_main, grano_amp=2.8)
        body.elipse(7.5, 9.0, 4.8, 5.2, c_sec if cid != "chica" else (245, 242, 234))
        if cid == "chica":
            body.texto("EAT", 4, 7, (226, 62, 146))
        elif cid in ("freddy", "bonnie"):
            body.rect(5, 2, 10, 4, (214, 32, 36) if cid == "bonnie" else (24, 24, 28))
        a.reg(f"{cid}_body", ox, 0, 16, 16, body)

        face = l_plastico(16, 16, 1020 + idx, c_main, grano_amp=2.8)
        # Ojos de botón tiernos
        face.rect(3, 5, 5, 7, (245, 245, 248))
        face.rect(4, 6, 5, 7, c_eye)
        if cid == "foxy":
            # Parche pirata en ojo derecho
            face.rect(10, 4, 13, 7, (22, 22, 26))
            face.linea(0, 3, 15, 6, (22, 22, 26))
        else:
            face.rect(10, 5, 12, 7, (245, 245, 248))
            face.rect(10, 6, 11, 7, c_eye)
        # Hocico / pico
        face.elipse(7.5, 11.0, 4.5, 3.0, c_sec)
        face.rect(6, 9, 9, 10, (22, 20, 24) if cid != "chica" else (238, 122, 28))
        a.reg(f"{cid}_face", ox + 16, 0, 16, 16, face)

        plain = l_plastico(16, 16, 1030 + idx, c_main, grano_amp=2.8)
        a.reg(f"{cid}_fur", ox, 16, 16, 16, plain)
        acc = l_plastico(16, 16, 1040 + idx, c_acc)
        a.reg(f"{cid}_acc", ox + 16, 16, 16, 16, acc)

    save_png("textures/fnaf1/blocks/peluches_fnaf1.png", a.imagen())
    reg_terrain["fnaf1_peluches_fnaf1"] = "textures/fnaf1/blocks/peluches_fnaf1"
    mats_p = {"*": mat("fnaf1_peluches_fnaf1", "opaque")}

    for cid, nombre, _, _, _, _ in specs:
        cubos = [
            # Pancita sentada
            C([-3.5, 0, -2.5], [7, 6.2, 5.5], caras(n=a[f"{cid}_body"], s=a[f"{cid}_fur"], e=a[f"{cid}_fur"], w=a[f"{cid}_fur"], u=a[f"{cid}_fur"], d=a[f"{cid}_fur"])),
            # Patitas sentadas hacia el frente
            C([-3.8, 0, -5.2], [3.0, 2.6, 3.5], todas(a[f"{cid}_fur"])),
            C([0.8, 0, -5.2], [3.0, 2.6, 3.5], todas(a[f"{cid}_fur"])),
            # Bracitos abiertos adorables
            C([-5.6, 2.6, -2.0], [2.3, 3.5, 2.8], todas(a[f"{cid}_fur"]), rot=[0, 0, 14], piv=[-3.5, 5.5, -0.5]),
            C([3.3, 2.6, -2.0], [2.3, 3.5, 2.8], todas(a[f"{cid}_acc" if cid == "foxy" else f"{cid}_fur"]), rot=[0, 0, -14], piv=[3.5, 5.5, -0.5]),
            # Cabeza grande de peluche
            C([-4.0, 6.0, -3.5], [8.0, 6.8, 6.8], caras(n=a[f"{cid}_face"], s=a[f"{cid}_fur"], e=a[f"{cid}_fur"], w=a[f"{cid}_fur"], u=a[f"{cid}_fur"], d=a[f"{cid}_fur"])),
        ]
        if cid == "freddy":
            cubos.append(C([-5.2, 11.2, -1.0], [2.6, 2.6, 1.8], todas(a["freddy_fur"])))
            cubos.append(C([2.6, 11.2, -1.0], [2.6, 2.6, 1.8], todas(a["freddy_fur"])))
            cubos.append(C([-2.2, 12.6, -2.2], [4.4, 0.8, 4.4], todas(a["freddy_acc"])))
            cubos.append(C([-1.6, 13.4, -1.6], [3.2, 2.4, 3.2], todas(a["freddy_acc"])))
        elif cid == "bonnie":
            cubos.append(C([-3.4, 12.6, -1.0], [2.4, 5.2, 1.8], todas(a["bonnie_fur"])))
            cubos.append(C([1.0, 12.6, -1.0], [2.4, 5.2, 1.8], todas(a["bonnie_fur"])))
        elif cid == "chica":
            cubos.append(C([-1.5, 7.2, -5.0], [3.0, 2.0, 1.8], todas(a["chica_acc"])))
            cubos.append(C([-1.2, 12.6, -1.2], [2.4, 2.2, 2.4], todas(a["chica_fur"])))
        elif cid == "foxy":
            cubos.append(C([-5.2, 11.4, -1.0], [2.8, 3.2, 1.8], todas(a["foxy_fur"]), rot=[0, 0, 15], piv=[-3.8, 11.4, 0]))
            cubos.append(C([2.4, 11.4, -1.0], [2.8, 3.2, 1.8], todas(a["foxy_fur"]), rot=[0, 0, -15], piv=[3.8, 11.4, 0]))
            cubos.append(C([-1.8, 7.0, -5.4], [3.6, 2.2, 2.0], todas(a["foxy_fur"])))

        gname = f"fnaf1_peluche_{cid}"
        reg_geo[gname] = geometria(f"geometry.{gname}", 128, 64, [hueso("root", cubos)])
        reg_bp[f"peluche_{cid}"] = bloque(
            f"fnaf1:peluche_{cid}", nombre, f"geometry.{gname}", mats_p,
            coll=False, sel=caja([-4.8, 0, -5.2], [9.6, 14, 9.2]),
            extra={"fnaf1:peluche_cc": {}},
        )


# ─────────────────────────────────────────────────────────────
# 3. ÍTEMS PORTÁTILES INTERACTIVOS (32x32 PIXEL-ART)
# ─────────────────────────────────────────────────────────────

def build_items_interactivos(reg_item_tex):
    items_dir = os.path.join(BP, "items")
    os.makedirs(items_dir, exist_ok=True)

    # 1. Faz-Token Dorado (`fnaf1:faz_token`)
    tok = T.Lienzo(32, 32, (0, 0, 0), a=0.0)
    tok.elipse(15.5, 15.5, 12.5, 12.5, (186, 134, 28), a=255.0)
    tok.elipse(15.5, 15.5, 10.8, 10.8, (248, 204, 62), a=255.0)
    tok.elipse(15.5, 15.5, 8.6, 8.6, (218, 164, 42), a=255.0)
    # Silueta de Freddy grabada en oro
    tok.elipse(15.5, 17.0, 4.2, 4.0, (255, 226, 98), a=255.0)
    tok.elipse(11.5, 13.0, 1.8, 1.8, (255, 226, 98), a=255.0)
    tok.elipse(19.5, 13.0, 1.8, 1.8, (255, 226, 98), a=255.0)
    tok.rect(13, 9, 18, 12, (162, 112, 22), a=255.0)
    tok.pix(10, 9, (255, 252, 210), a=255.0)
    save_png("textures/fnaf1/items/faz_token.png", tok.imagen())
    reg_item_tex["fnaf1_faz_token"] = "textures/fnaf1/items/faz_token"

    # 2. Vaso Fizzy-Faz (`fnaf1:soda_fazbear`)
    soda = T.Lienzo(32, 32, (0, 0, 0), a=0.0)
    # Popote doblado rojo/blanco
    for k in range(4, 11):
        soda.rect(16, k, 18, k, (232, 48, 52) if k % 2 == 0 else (246, 246, 248), a=255.0)
    soda.rect(17, 3, 22, 5, (232, 48, 52), a=255.0)
    # Vaso cónico con franjas festivas + tapa plástica
    for py in range(11, 29):
        hw = 7 - (py - 11) // 6
        for px in range(16 - hw, 16 + hw + 1):
            franja = ((px + py // 3) % 4 < 2)
            col = (244, 240, 232) if py < 14 else ((226, 46, 54) if franja else (248, 244, 236))
            if px > 16 + hw - 2:
                col = (col[0] * 0.78, col[1] * 0.78, col[2] * 0.78)
            soda.pix(px, py, col, a=255.0)
    soda.rect(8, 10, 24, 12, (238, 242, 248), a=255.0)
    save_png("textures/fnaf1/items/soda_fazbear.png", soda.imagen())
    reg_item_tex["fnaf1_soda_fazbear"] = "textures/fnaf1/items/soda_fazbear"

    # 3. Rebanada de Pizza (`fnaf1:rebanada_pizza`)
    piz = T.Lienzo(32, 32, (0, 0, 0), a=0.0)
    for py in range(6, 28):
        prog = (py - 6) / 22.0
        hw = int(round(1 + prog * 9))
        for px in range(16 - hw, 16 + hw + 1):
            es_orilla = py >= 24
            col = (196, 128, 58) if es_orilla else (248, 202, 66)
            piz.pix(px, py, col, a=255.0)
    for cx, cy in [(15, 13), (13, 19), (19, 18), (16, 22)]:
        piz.elipse(cx, cy, 2.1, 2.1, (192, 38, 36), a=255.0)
    save_png("textures/fnaf1/items/rebanada_pizza.png", piz.imagen())
    reg_item_tex["fnaf1_rebanada_pizza"] = "textures/fnaf1/items/rebanada_pizza"

    # 4. Linterna Táctica del Guardia (`fnaf1:linterna_guardia`)
    lin = T.Lienzo(32, 32, (0, 0, 0), a=0.0)
    for i in range(18):
        cx, cy = 8 + i * 0.85, 24 - i * 0.85
        r = 3.6 if i > 13 else 2.4
        col = (248, 214, 78) if i > 15 else ((196, 158, 52) if i == 13 else (52, 56, 64))
        lin.elipse(cx, cy, r, r, col, a=255.0)
    lin.elipse(14, 18, 1.3, 1.3, (218, 48, 48), a=255.0)  # botón rojo de encendido
    save_png("textures/fnaf1/items/linterna_guardia.png", lin.imagen())
    reg_item_tex["fnaf1_linterna_guardia"] = "textures/fnaf1/items/linterna_guardia"

    defs = [
        ("faz_token",        "fnaf1:faz_token",        "fnaf1_faz_token",        "Faz-Token Dorado",          64, True),
        ("soda_fazbear",     "fnaf1:soda_fazbear",     "fnaf1_soda_fazbear",     "Refresco Fizzy-Faz",        16, True),
        ("rebanada_pizza",   "fnaf1:rebanada_pizza",   "fnaf1_rebanada_pizza",   "Rebanada de Pizza Fazbear", 16, True),
        ("linterna_guardia", "fnaf1:linterna_guardia", "fnaf1_linterna_guardia", "Linterna Tactica Fazbear",   1, False),
    ]
    for fname, ident, icon, dname, stack, destroy in defs:
        save_json(os.path.join(items_dir, f"{fname}.json"), {
            "format_version": "1.21.50",
            "minecraft:item": {
                "description": {"identifier": ident, "menu_category": {"category": "items"}},
                "components": {
                    "minecraft:icon": icon,
                    "minecraft:display_name": {"value": dname},
                    "minecraft:max_stack_size": stack,
                    "minecraft:can_destroy_in_creative": destroy,
                },
            },
        })


# ─────────────────────────────────────────────────────────────
# 4. SONIDOS SINTETIZADOS (.OGG) + PARTÍCULAS EXTERIORES
# ─────────────────────────────────────────────────────────────

def _write_ogg(rel_sound, samples):
    peak = float(np.max(np.abs(samples))) + 1e-9
    pcm = np.clip((samples / peak) * 0.82 * 32767.0, -32768, 32767).astype(np.int16)
    out_ogg = os.path.join(RP, rel_sound + ".ogg")
    os.makedirs(os.path.dirname(out_ogg), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav_p = os.path.join(tmp, "s.wav")
        with wave.open(wav_p, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", wav_p, "-c:a", "libvorbis", "-q:a", "4", out_ogg], check=True)


def _sq(freq, dur):
    tt = np.arange(int(dur * SR)) / SR
    sig = np.sign(np.sin(2 * np.pi * freq * tt)) * 0.6 + 0.4 * np.sin(2 * np.pi * freq * tt)
    env = (1.0 - np.exp(-tt / 0.004)) * np.exp(-tt / max(0.05, dur * 0.85))
    return sig * env


def build_sounds_and_particles():
    # 1. `fnaf1.arcade_play` — Jingle 8-bit retro al insertar moneda / jugar
    notas_play = [523.25, 659.25, 783.99, 1046.50, 783.99, 1046.50]
    durs_play  = [0.065,  0.065,  0.065,  0.095,   0.060,  0.14]
    _write_ogg("sounds/fnaf1/props/arcade_play", np.concatenate([_sq(f, d) for f, d in zip(notas_play, durs_play)]))

    # 2. `fnaf1.arcade_win` — Fanfarria 8-bit de Jackpot!
    notas_win = [523.25, 659.25, 783.99, 1046.5, 987.77, 1046.5, 1318.5, 1567.98]
    durs_win  = [0.07,   0.07,   0.07,   0.11,   0.07,   0.09,   0.11,   0.26]
    _write_ogg("sounds/fnaf1/props/arcade_win", np.concatenate([_sq(f, d) for f, d in zip(notas_win, durs_win)]))

    # 3. `fnaf1.plush_honk` — Clásico *Honk!* agudo de nariz de peluche FNAF!
    tt = np.arange(int(0.24 * SR)) / SR
    f_honk = 590.0 + 45.0 * np.sin(2 * np.pi * 16.0 * tt) - 110.0 * (tt / 0.24)
    ph = 2 * np.pi * np.cumsum(f_honk) / SR
    honk = (np.sin(ph) + 0.48 * np.sin(2 * ph) + 0.26 * np.sin(3 * ph) + 0.14 * np.sin(4 * ph))
    env_h = np.sin(np.pi * np.clip(tt / 0.22, 0, 1)) ** 0.55
    _write_ogg("sounds/fnaf1/props/plush_honk", honk * env_h)

    # 4. `fnaf1.door_chime` — Campanita cálida de tienda ochentera (*Ding-Dong!*)
    t1 = np.arange(int(0.32 * SR)) / SR
    t2 = np.arange(int(0.55 * SR)) / SR
    c1 = (np.sin(2 * np.pi * 987.77 * t1) + 0.35 * np.sin(2 * np.pi * 1975.5 * t1) * np.exp(-t1 / 0.08)) * np.exp(-t1 / 0.22)
    c2 = (np.sin(2 * np.pi * 783.99 * t2) + 0.35 * np.sin(2 * np.pi * 1568.0 * t2) * np.exp(-t2 / 0.10)) * np.exp(-t2 / 0.34)
    chime = np.zeros(int(0.82 * SR))
    chime[:len(c1)] += c1
    chime[int(0.24 * SR):int(0.24 * SR) + len(c2)] += c2
    _write_ogg("sounds/fnaf1/props/door_chime", chime)

    # 5. `fnaf1.soda_pour` — Gas burbujeante + hielos
    rng = np.random.default_rng(1100)
    tt_s = np.arange(int(0.55 * SR)) / SR
    fizz = rng.normal(0, 1, len(tt_s))
    fizz = np.diff(fizz, prepend=0) * (0.4 + 0.6 * np.exp(-tt_s / 0.35))
    ice = np.exp(-np.maximum(0, tt_s - 0.08) / 0.025) * np.sin(2 * np.pi * 2450 * tt_s) * (tt_s >= 0.08)
    _write_ogg("sounds/fnaf1/props/soda_pour", fizz * 0.55 + ice * 0.65)

    # 6. `fnaf1.gumball_turn` — Giro mecánico + caída de chicle/ficha
    tt_g = np.arange(int(0.42 * SR)) / SR
    crank = np.zeros_like(tt_g)
    for t_click in (0.02, 0.07, 0.12, 0.17):
        dt = np.maximum(0, tt_g - t_click)
        crank += (tt_g >= t_click) * np.exp(-dt / 0.012) * np.sin(2 * np.pi * 420 * dt)
    drop_dt = np.maximum(0, tt_g - 0.26)
    drop = (tt_g >= 0.26) * np.exp(-drop_dt / 0.08) * np.sin(2 * np.pi * 1320 * drop_dt)
    _write_ogg("sounds/fnaf1/props/gumball_turn", crank + drop * 0.9)

    # 7. `fnaf1.flashlight_click` — Interruptor metálico nítido de linterna
    tt_f = np.arange(int(0.11 * SR)) / SR
    clk = np.exp(-tt_f / 0.008) * np.sin(2 * np.pi * 1850 * tt_f) + 0.7 * (tt_f >= 0.035) * np.exp(-np.maximum(0, tt_f - 0.035) / 0.01) * np.sin(2 * np.pi * 1240 * tt_f)
    _write_ogg("sounds/fnaf1/props/flashlight_click", clk)

    sd_path = os.path.join(RP, "sounds", "sound_definitions.json")
    sd = json.load(open(sd_path, "r", encoding="utf-8"))
    defs = sd.setdefault("sound_definitions", {})
    nuevos_snd = {
        "fnaf1.arcade_play":      ("sounds/fnaf1/props/arcade_play", 0.80),
        "fnaf1.arcade_win":       ("sounds/fnaf1/props/arcade_win", 0.90),
        "fnaf1.plush_honk":       ("sounds/fnaf1/props/plush_honk", 0.85),
        "fnaf1.door_chime":       ("sounds/fnaf1/props/door_chime", 0.85),
        "fnaf1.soda_pour":        ("sounds/fnaf1/props/soda_pour", 0.80),
        "fnaf1.gumball_turn":     ("sounds/fnaf1/props/gumball_turn", 0.82),
        "fnaf1.flashlight_click": ("sounds/fnaf1/props/flashlight_click", 0.85),
    }
    for sid, (sname, vol) in nuevos_snd.items():
        defs[sid] = {"category": "block", "sounds": [{"name": sname, "volume": vol}]}
    save_json(sd_path, sd)

    # Partículas atmosféricas exteriores: `fnaf1:halo_farola` y `fnaf1:chispa_neon`
    part_dir = os.path.join(RP, "particles")
    save_json(os.path.join(part_dir, "fnaf1_halo_farola.particle.json"), {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "fnaf1:halo_farola",
                "basic_render_parameters": {
                    "material": "particles_blend",
                    "texture": "textures/fnaf1/particles/luz_alegre",
                },
            },
            "components": {
                "minecraft:emitter_rate_steady": {"spawn_rate": 5, "max_particles": 20},
                "minecraft:emitter_lifetime_once": {"active_time": 2.4},
                "minecraft:emitter_shape_box": {
                    "offset": [0, -0.4, 0],
                    "half_dimensions": [1.4, 0.8, 1.4],
                    "direction": [0, -0.2, 0],
                },
                "minecraft:particle_lifetime_expression": {"max_lifetime": "1.5 + v.particle_random_1 * 1.0"},
                "minecraft:particle_initial_speed": "0.10 + v.particle_random_2 * 0.10",
                "minecraft:particle_motion_dynamic": {
                    "linear_acceleration": [
                        "math.sin(v.particle_age * 260 + v.particle_random_3 * 360) * 0.22",
                        -0.04,
                        "math.cos(v.particle_age * 240 + v.particle_random_4 * 360) * 0.22",
                    ],
                    "linear_drag_coefficient": 1.4,
                },
                "minecraft:particle_appearance_billboard": {
                    "size": [
                        "(0.075 + v.particle_random_2 * 0.05) * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                        "(0.075 + v.particle_random_2 * 0.05) * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                    ],
                    "facing_camera_mode": "rotate_xyz",
                },
                "minecraft:particle_appearance_tinting": {
                    "color": [1.0, 0.86, 0.48, "0.65 * math.sin((v.particle_age / v.particle_lifetime) * 180)"]
                },
            },
        },
    })

    save_json(os.path.join(part_dir, "fnaf1_chispa_neon.particle.json"), {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "fnaf1:chispa_neon",
                "basic_render_parameters": {
                    "material": "particles_blend",
                    "texture": "textures/fnaf1/particles/luz_alegre",
                },
            },
            "components": {
                "minecraft:emitter_rate_steady": {"spawn_rate": 6, "max_particles": 24},
                "minecraft:emitter_lifetime_once": {"active_time": 2.4},
                "minecraft:emitter_shape_box": {
                    "offset": [0, 0, 0.3],
                    "half_dimensions": [2.2, 0.9, 0.4],
                    "direction": [0, 0.15, 0.2],
                },
                "minecraft:particle_lifetime_expression": {"max_lifetime": "1.2 + v.particle_random_1 * 0.8"},
                "minecraft:particle_initial_speed": "0.08 + v.particle_random_2 * 0.08",
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.05, 0], "linear_drag_coefficient": 1.5},
                "minecraft:particle_appearance_billboard": {
                    "size": [
                        "(0.065 + v.particle_random_2 * 0.04) * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                        "(0.065 + v.particle_random_2 * 0.04) * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                    ],
                    "facing_camera_mode": "rotate_xyz",
                },
                "minecraft:particle_appearance_tinting": {
                    "color": [
                        1.0,
                        "v.particle_random_3 < 0.5 ? 0.38 : 0.85",
                        "v.particle_random_3 < 0.5 ? 0.36 : 0.35",
                        "0.70 * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                    ]
                },
            },
        },
    })


# ─────────────────────────────────────────────────────────────
# 5. ENSAMBLAJE COMPLETO Y REGISTRO EN RP / BP
# ─────────────────────────────────────────────────────────────

def main():
    reg_png = {}
    reg_terrain = {}
    reg_geo = {}
    reg_bp = {}
    reg_item_tex = {}

    # A. Actualizar texturas base de la pizzería a 32x32 detalladas (sin alterar ids!)
    save_png("textures/fnaf1/blocks/pared_oscura.png", tex_pared_oscura())
    save_png("textures/fnaf1/blocks/pared_pizzeria.png", tex_pared_pizzeria())
    save_png("textures/fnaf1/blocks/piso_ajedrez.png", tex_piso_ajedrez())
    save_png("textures/fnaf1/blocks/cortina_estrellas.png", tex_cortina_estrellas())

    # B. Nuevos bloques arquitectónicos completos 32x32
    full_blocks = [
        ("zocalo_pizzeria",   "Zocalo de Pizzeria FNAF",          tex_zocalo_pizzeria(),   "#2A2830"),
        ("techo_pizzeria",    "Plafon Acustico de Pizzeria FNAF", tex_techo_pizzeria(),    "#3E3E44"),
        ("alfombra_confetti", "Alfombra Arcade Confetti 80s",     tex_alfombra_confetti(), "#1C162E"),
        ("azulejo_bano",      "Azulejo Ceramico de Banos FNAF",   tex_azulejo_bano(),      "#CED2D6"),
        ("piso_cocina",       "Loseta Antideslizante de Cocina",  tex_piso_cocina(),       "#884234"),
        ("ladrillo_exterior", "Ladrillo Comercial Exterior FNAF", tex_ladrillo_exterior(), "#8A4436"),
        ("zocalo_exterior",   "Cimiento Exterior de Ladrillo",    tex_zocalo_exterior(),   "#76726C"),
        ("friso_ajedrez",     "Friso Exterior Ajedrezado FNAF",   tex_friso_ajedrez(),     "#B82426"),
        ("estuco_fachada",    "Estuco Crema de Fachada FNAF",     tex_estuco_fachada(),    "#DECBA8"),
        ("toldo_entrada",     "Toldo Rayado de Entrada FNAF",     tex_toldo_entrada(),     "#B82024"),
        ("acera_concreto",    "Acera de Concreto Cepillado",      tex_acera_concreto(),    "#9E9C96"),
        ("asfalto_calle",     "Asfalto de Estacionamiento FNAF",  tex_asfalto(False),      "#26282D"),
    ]
    for slug, dname, img, mcol in full_blocks:
        save_png(f"textures/fnaf1/blocks/{slug}.png", img)
        tkey = f"fnaf1_{slug}"
        reg_terrain[tkey] = f"textures/fnaf1/blocks/{slug}"
        reg_bp[slug] = {
            "format_version": "1.21.90",
            "minecraft:block": {
                "description": {"identifier": f"fnaf1:{slug}", "menu_category": {"category": "construction"}},
                "components": {
                    "minecraft:display_name": dname,
                    "minecraft:geometry": "minecraft:geometry.full_block",
                    "minecraft:material_instances": {"*": {"texture": tkey, "render_method": "opaque"}},
                    "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5},
                    "minecraft:destructible_by_explosion": {"explosion_resistance": 10},
                    "minecraft:map_color": mcol,
                },
            },
        }

    # `fnaf1:asfalto_linea` orientable
    save_png("textures/fnaf1/blocks/asfalto_linea.png", tex_asfalto(True))
    reg_terrain["fnaf1_asfalto_linea"] = "textures/fnaf1/blocks/asfalto_linea"
    reg_bp["asfalto_linea"] = bloque(
        "fnaf1:asfalto_linea",
        "Asfalto con Linea de Estacionamiento",
        "minecraft:geometry.full_block",
        {"*": mat("fnaf1_asfalto_calle", "opaque"), "up": mat("fnaf1_asfalto_linea", "opaque")},
        coll=True,
        sel={"origin": [-8, 0, -8], "size": [16, 16, 16]},
        damp=15,
        categoria="construction",
        seg=1.5,
    )

    # C. Props 3D decorativos e interactivos
    build_puerta_entrada(reg_png, reg_terrain, reg_geo, reg_bp)
    build_letrero_neon_fazbear(reg_png, reg_terrain, reg_geo, reg_bp)
    build_luces_y_escenario(reg_png, reg_terrain, reg_geo, reg_bp)
    build_arcade_y_maquinas(reg_png, reg_terrain, reg_geo, reg_bp)
    build_peluches_3d(reg_png, reg_terrain, reg_geo, reg_bp)

    for gname, gobj in reg_geo.items():
        save_json(os.path.join(RP, "models", "blocks", f"{gname}.geo.json"), gobj)
    for bname, bobj in reg_bp.items():
        save_json(os.path.join(BP, "blocks", f"{bname}.json"), bobj)

    # D. Ítems interactivos
    build_items_interactivos(reg_item_tex)

    # E. Actualizar `terrain_texture.json` e `item_texture.json`
    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    tt = json.load(open(tt_path, "r", encoding="utf-8"))
    for k, v in reg_terrain.items():
        tt["texture_data"][k] = {"textures": v}
    save_json(tt_path, tt)

    it_path = os.path.join(RP, "textures", "item_texture.json")
    it = json.load(open(it_path, "r", encoding="utf-8"))
    for k, v in reg_item_tex.items():
        it["texture_data"][k] = {"textures": v}
    save_json(it_path, it)

    # F. Sonidos .ogg + Partículas
    build_sounds_and_particles()

    # G. Actualizar archivos de idioma (`es_MX.lang` y `en_US.lang`)
    nuevas_lineas = {}
    for bobj in reg_bp.values():
        bdesc = bobj["minecraft:block"]["description"]["identifier"]
        bdisp = bobj["minecraft:block"]["components"]["minecraft:display_name"]
        nuevas_lineas[f"tile.{bdesc}.name"] = bdisp
    nuevas_lineas["item.fnaf1:faz_token"] = "Faz-Token Dorado"
    nuevas_lineas["item.fnaf1:soda_fazbear"] = "Refresco Fizzy-Faz"
    nuevas_lineas["item.fnaf1:rebanada_pizza"] = "Rebanada de Pizza Fazbear"
    nuevas_lineas["item.fnaf1:linterna_guardia"] = "Linterna Tactica Fazbear"

    for lang_f in ("es_MX.lang", "en_US.lang"):
        lp = os.path.join(RP, "texts", lang_f)
        if not os.path.isfile(lp):
            continue
        lineas = open(lp, "r", encoding="utf-8").read().splitlines()
        existentes = {ln.split("=", 1)[0]: idx for idx, ln in enumerate(lineas) if "=" in ln and not ln.startswith("#")}
        for k, v in nuevas_lineas.items():
            if k in existentes:
                lineas[existentes[k]] = f"{k}={v}"
            else:
                lineas.append(f"{k}={v}")
        with open(lp, "w", encoding="utf-8") as f:
            f.write("\n".join(lineas) + "\n")

    print(f"OK: {len(reg_bp)} bloques nuevos, {len(reg_geo)} geometrias 3D, {len(reg_item_tex)} items, 7 sonidos .ogg y 2 particulas generados!")


if __name__ == "__main__":
    main()
