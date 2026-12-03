"""
Decoración v5 de la pizzería (fase 2): bloques nuevos con modelo y textura propios, al nivel de la oficina v9.

Diseños originales (nada copiado del juego): maquinitas con juegos inventados, vitrina de premios, estante
de peluches genéricos, máquina de chicles, gorros/platos/pastel/regalos/globos de fiesta, bocinas y luces de
escenario, letrero de SALIDA, baño completo (inodoro, lavabo, espejo, secador), letrero de piso mojado, bote
de basura, estantes metálicos, tablero de herramientas, partes de robot, horno de pizza, refrigerador,
pizarra de menú y lámpara de tubo. Además: piso, paredes y techo de la pizzería con 4 variantes de desgaste
(derivadas de sus texturas actuales).

    python tools/fnaf1_decoracion_v5.py            # genera texturas, modelos y bloques en mod-fnaf1
    python tools/fnaf1_decoracion_v5.py --hoja X   # además guarda una hoja de vista previa en X
"""

import math
import os
import sys

import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import fnaf1_v9_tex as T  # noqa: E402
from fnaf1_v9_modelos import (  # noqa: E402
    Atlas, C, todas, caras, hueso, geometria, bloque, mat, Registro,
    l_acero, l_plastico, l_cromo,
)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RP = os.path.join(BASE, "mod-fnaf1", "RP")
TEX = os.path.join(RP, "textures", "fnaf1", "blocks")

SONIDOS = {}   # ident -> sonido de blocks.json


# Muebles del vestíbulo en negro pizzería: cuerpo negro, línea roja de la franja y ajedrez en el zoclo
NEGRO_MUEBLE = (36, 35, 40)
ROJO_FRANJA = ((205, 38, 43), (172, 30, 34))


def frente_negro(seed):
    """Frente 32x20 de mostrador/vitrina: negro, doble línea roja arriba y una tira de ajedrez abajo."""
    t = T.Lienzo(32, 20, NEGRO_MUEBLE)
    t.mult(0.9 + 0.16 * T.fbm(32, 20, seed, base=2, octavas=3))
    t.rect(0, 3, 31, 3, ROJO_FRANJA[0])
    t.rect(0, 4, 31, 4, ROJO_FRANJA[1])
    for i in range(8):
        t.rect(i * 4, 16, i * 4 + 3, 19, (238, 234, 224) if i % 2 == 0 else (26, 26, 31))
    t.rayones(seed + 1, 6, f=1.3, largo=(2, 6), zona=(0, 6, 31, 15))
    t.bisel(0, 0, 31, 19, 1.14, 0.7)
    return t


def _pared(o, s):
    return {"origin": [round(v, 3) for v in o], "size": [round(v, 3) for v in s]}


# ─────────────────────────────────────────────────────────────
# Pintores comunes
# ─────────────────────────────────────────────────────────────

def l_madera(w, h, seed, rgb=(118, 78, 46), bisel=True):
    t = T.Lienzo(w, h, rgb)
    t.mult(0.8 + 0.34 * T.fbm(w, h, seed, base=2, octavas=4, estirar_x=4.0))
    t.ruido(2.0, seed + 1)
    if bisel and w > 2 and h > 2:
        t.bisel(0, 0, w - 1, h - 1, 1.12, 0.76)
    return t


def l_tela(w, h, seed, rgb):
    t = T.Lienzo(w, h, rgb)
    t.mult(0.86 + 0.24 * T.fbm(w, h, seed, base=4, octavas=3))
    t.ruido(3.5, seed + 1, color=True)
    return t


def l_vidrio(w, h, seed, tinte=(178, 210, 222), alfa=78):
    t = T.Lienzo(w, h, tinte, a=alfa)
    for k in range(-h, w, 7):
        t.linea(k, h - 1, k + h - 1, 0, (240, 248, 252), t=0.5, a=min(255, alfa + 70))
    t.rect(0, 0, w - 1, 0, (230, 238, 242), a=170)
    t.rect(0, h - 1, w - 1, h - 1, (120, 140, 150), a=170)
    t.manchas(seed, 2, (200, 205, 200), 0.25, radio=(1.5, 3))
    return t


def l_ceramica(w, h, seed, rgb=(232, 234, 230)):
    t = T.Lienzo(w, h, rgb)
    t.mult(0.94 + 0.08 * T.fbm(w, h, seed, base=2, octavas=3))
    t.ruido(1.2, seed + 1)
    t.bisel(0, 0, w - 1, h - 1, 1.04, 0.82)
    t.manchas(seed + 2, 2, (196, 190, 168), 0.25, radio=(1.5, 3.0))
    return t


def l_carton(w, h, seed, rgb=(164, 124, 80), cinta=True):
    t = T.Lienzo(w, h, rgb)
    t.mult(0.9 + 0.16 * T.fbm(w, h, seed, base=3, octavas=3))
    t.ruido(2.5, seed + 1)
    if cinta:
        m = w // 2
        t.rect(m - 1, 0, m, h - 1, (196, 172, 120))
    t.bisel(0, 0, w - 1, h - 1, 1.08, 0.72)
    return t


def l_liso(w, h, rgb, seed=0, amp=2.0):
    t = T.Lienzo(w, h, rgb)
    if amp:
        t.ruido(amp, seed)
    return t


def bloque_simple(R, archivo, nombre, geo_obj, ident_geo, mats, coll=False, sel=None, luz=None, sonido="metal",
                  rotar=True, estados=None, perms=None, seg=0.5):
    R.geo("fnaf1_" + archivo, geo_obj)
    blk = bloque("fnaf1:" + archivo, nombre, ident_geo, mats, coll=coll, sel=sel, luz=luz, rotar=rotar,
                 estados=estados, perms=perms, seg=seg)
    R.bloque(archivo, blk)
    SONIDOS["fnaf1:" + archivo] = sonido
    return blk


# ─────────────────────────────────────────────────────────────
# 1. MAQUINITAS (2 piezas; 3 juegos inventados con pantalla animada)
# ─────────────────────────────────────────────────────────────

JUEGOS = [("COHETE", (176, 36, 42), (250, 200, 60)),
          ("PIZZA", (36, 74, 168), (250, 120, 40)),
          ("ESTRELLA", (112, 44, 156), (90, 220, 230))]


def _pantalla_arcade(cuadro, total, var):
    t = T.Lienzo(32, 32, (5, 7, 14))
    rng = np.random.default_rng(4100 + var * 17)
    for i in range(16):          # fondo de estrellitas que bajan
        x = int(rng.integers(0, 32))
        y0 = int(rng.integers(0, 32))
        vel = 1 + (i % 3)
        y = (y0 + cuadro * vel) % 26
        t.pix(x, y, (150, 160, 200) if vel > 1 else (70, 80, 120))
    fase = cuadro / total * 2 * math.pi
    if var == 0:     # COHETE: esquiva bloques que caen
        cx = 15 + int(round(7 * math.sin(fase)))
        for (bx, by0) in ((5, 0), (20, 9), (11, 17), (26, 4)):
            by = (by0 + cuadro * 3) % 24
            t.rect(bx, by, bx + 2, by + 2, (210, 90, 60))
        t.rect(cx, 17, cx + 1, 22, (235, 235, 240))       # cuerpo
        t.pix(cx, 16, (250, 80, 70))
        t.pix(cx + 1, 16, (250, 80, 70))
        t.pix(cx - 1, 21, (250, 80, 70))
        t.pix(cx + 2, 21, (250, 80, 70))
        if cuadro % 2 == 0:
            t.rect(cx, 23, cx + 1, 24, (255, 190, 60))      # fuego
    elif var == 1:   # PIZZA: atrapa rebanadas con una caja
        cx = 14 + int(round(8 * math.sin(fase * 1.5)))
        for (bx, by0) in ((6, 2), (18, 12), (26, 6)):
            by = (by0 + cuadro * 3) % 22
            for k in range(3):
                t.rect(bx + k, by + k, bx + 4 - k, by + k, (245, 190, 70))
            t.pix(bx + 2, by + 1, (200, 50, 40))
        t.rect(cx, 21, cx + 6, 24, (190, 150, 100))
        t.rect(cx + 1, 21, cx + 5, 21, (120, 90, 60))
    else:            # ESTRELLA: estrella que rebota dejando estela
        for k in range(6):
            f = fase - k * 0.35
            x = 15 + 11 * math.sin(f)
            y = 13 + 8 * abs(math.cos(f * 1.3))
            col = (255, 230, 90) if k == 0 else (90, 200, 230)
            tt = 1.0 if k == 0 else 0.6 - k * 0.08
            t.pix(x, y, col, t=tt)
            if k == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    t.pix(x + dx, y + dy, col)
    t.texto("00" + str((cuadro * 37 + var * 50) % 900).zfill(3), 1, 1, (230, 230, 230), t=0.9)
    if cuadro % 4 < 2:
        t.texto("1 FICHA", 3, 26, (255, 230, 120))
    yy = np.arange(32)[:, None]
    t.c *= np.where(yy % 2 == 0, 1.0, 0.78)[..., None]
    return t


def _pantalla_arcade_jugando(cuadro, total, var):
    """Pantalla activa al jugar (16 cuadros rápidos): láseres/explosiones, lluvia de pizzas y estela arcoíris."""
    bg = ((8, 12, 28), (18, 8, 22), (8, 16, 26))[var]
    t = T.Lienzo(32, 32, bg)
    rng = np.random.default_rng(4900 + var * 31)
    for i in range(18):
        x = int(rng.integers(0, 32))
        y0 = int(rng.integers(0, 32))
        vel = 2 + (i % 3)
        y = (y0 + cuadro * vel) % 26
        t.pix(x, y, (190, 220, 255) if vel > 2 else (95, 115, 165))
    fase = cuadro / total * 2 * math.pi
    if var == 0:  # COHETE: dispara rayos láser cian y explota asteroides!
        cx = 15 + int(round(9 * math.sin(fase * 2)))
        # Rayo láser hacia arriba
        ly = 14 - (cuadro % 4) * 3
        t.rect(cx, max(6, ly - 3), cx + 1, ly, (80, 255, 245))
        for idx, (bx, by0) in enumerate(((6, 4), (16, 2), (24, 8), (12, 12))):
            by = (by0 + cuadro * 2) % 18 + 5
            if (cuadro + idx) % 5 == 0:
                # Explosión dorada/naranja
                for dx, dy in ((0, 0), (-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1)):
                    t.pix(bx + dx, by + dy, (255, 220, 70) if (dx == 0 or dy == 0) else (255, 100, 45))
            else:
                t.rect(bx, by, bx + 2, by + 2, (235, 95, 65))
        t.rect(cx, 17, cx + 1, 22, (245, 248, 255))
        t.rect(cx, 16, cx + 1, 16, (255, 75, 75))
        t.pix(cx - 1, 21, (255, 75, 75))
        t.pix(cx + 2, 21, (255, 75, 75))
        t.rect(cx, 23, cx + 1, 24 + (cuadro % 2), (255, 200, 55))
        banner = "PLAY!" if cuadro < 10 else "WIN!!"
        bcol = (95, 255, 240) if cuadro % 2 == 0 else (255, 240, 110)
    elif var == 1:  # PIZZA: atrapa rebanadas con lluvia de confeti y combo!
        cx = 13 + int(round(9 * math.sin(fase * 2)))
        for idx, (bx, by0) in enumerate(((5, 4), (14, 10), (23, 6), (10, 15))):
            by = (by0 + cuadro * 2) % 18 + 4
            for k in range(3):
                t.rect(bx + k, by + k, bx + 4 - k, by + k, (255, 205, 70))
            t.pix(bx + 2, by + 1, (225, 45, 40))
        # Confeti de colores al atrapar
        cols = ((255, 90, 90), (255, 230, 70), (90, 240, 140), (90, 190, 255))
        for k in range(6):
            px = (cx + 3 + int(round(5 * math.cos(fase * 3 + k)))) % 32
            py = 17 + (k * 3 + cuadro) % 6
            t.pix(px, py, cols[(k + cuadro) % 4])
        t.rect(cx, 21, cx + 6, 24, (220, 170, 105))
        t.rect(cx + 1, 21, cx + 5, 21, (255, 235, 170))
        banner = "YUM!!" if cuadro % 4 < 2 else "+100!"
        bcol = (255, 220, 75) if cuadro % 2 == 0 else (255, 130, 80)
    else:  # ESTRELLA: estela arcoíris rápida y destellos!
        arco = ((255, 90, 110), (255, 195, 65), (245, 245, 85), (85, 245, 150), (80, 210, 255), (195, 110, 255))
        for k in range(8):
            f = fase * 2 - k * 0.28
            x = 15 + 11 * math.sin(f)
            y = 14 + 7 * math.cos(f * 1.5)
            col = (255, 255, 220) if k == 0 else arco[k % len(arco)]
            t.pix(x, y, col)
            if k <= 1:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    t.pix(x + dx, y + dy, col)
        for s in range(4):
            sx = (5 + s * 7 + cuadro * 2) % 30 + 1
            sy = (7 + s * 5 + cuadro * 3) % 18 + 5
            t.pix(sx, sy, (255, 255, 190))
        banner = "SCORE" if cuadro % 4 < 2 else "GREAT"
        bcol = (255, 245, 110) if cuadro % 2 == 0 else (120, 245, 255)
    t.texto(str(1000 + cuadro * 125 + var * 250).zfill(5), 1, 1, (255, 250, 180), t=0.95)
    t.texto(banner, 5, 26, bcol)
    # Borde neón pulsante mientras está activa
    if cuadro % 2 == 0:
        t.mezclar(0, 0, 31, 0, bcol, 0.55)
        t.mezclar(0, 31, 31, 31, bcol, 0.55)
    yy = np.arange(32)[:, None]
    t.c *= np.where(yy % 2 == 0, 1.0, 0.84)[..., None]
    return t


def maquinitas(R):
    atlases = []
    for var, (titulo, color, acento) in enumerate(JUEGOS):
        A = Atlas(64, 64)
        lado = T.Lienzo(16, 32, color)
        lado.mult(0.8 + 0.3 * T.fbm(16, 32, 4200 + var, base=2, octavas=3))
        for k in range(-32, 16, 11):              # franjas diagonales
            lado.linea(k, 31, k + 31, 0, acento, t=0.85)
            lado.linea(k + 1, 31, k + 32, 0, acento, t=0.85)
            lado.linea(k + 3, 31, k + 34, 0, (240, 240, 235), t=0.7)
        for (sx, sy) in ((4, 5), (11, 13), (6, 24)):
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                lado.pix(sx + dx, sy + dy, (250, 245, 220))
        lado.ruido(2.5, 4210 + var)
        lado.bisel(0, 0, 15, 31, 1.12, 0.7)
        A.reg("lado_alto", 0, 0, 16, 16, _recorte(lado, 0, 0, 16, 16))
        A.reg("lado_bajo", 0, 16, 16, 16, _recorte(lado, 0, 16, 16, 16))
        frente = l_plastico(16, 16, 4220 + var, (30, 30, 34))
        frente.rect(4, 3, 11, 12, (46, 46, 50))
        frente.bisel(4, 3, 11, 12, 1.25, 0.6)
        for x in (6, 9):
            frente.rect(x, 5, x, 7, (255, 150, 40))       # ranuras de ficha iluminadas
            frente.pix(x, 4, (255, 210, 120))
        frente.texto("25", 6, 9, (220, 200, 120), t=0.8)
        A.reg("frente_bajo", 16, 0, 16, 16, frente)
        panel = l_plastico(16, 8, 4230 + var, (22, 22, 26))
        panel.rect(1, 1, 14, 6, color)
        panel.mult(0.8, 1, 1, 14, 6)
        A.reg("panel", 16, 16, 16, 8, panel)
        marq = T.Lienzo(32, 8, acento)
        marq.mult(0.75 + 0.35 * np.linspace(1, 0, 8)[:, None] * np.ones((8, 32)))
        w = T.ancho_texto(titulo)
        marq.texto(titulo, (32 - w) // 2 + 1, 2, (20, 20, 30))
        marq.texto(titulo, (32 - w) // 2, 1, (255, 255, 250))
        A.reg("marquesina", 32, 0, 32, 8, marq)
        A.reg("negro", 32, 8, 8, 8, l_plastico(8, 8, 4240 + var, (18, 18, 20)))
        A.reg("metal", 40, 8, 8, 8, l_cromo(8, 8, 4241))
        for i, c in enumerate(((220, 40, 40), (240, 200, 40), (50, 120, 230))):
            b = l_plastico(4, 4, 4250 + i, c)
            A.reg(f"boton{i}", 48 + i * 4, 8, 4, 4, b)
        bisel = l_plastico(16, 16, 4260 + var, (26, 26, 30))
        bisel.rect(2, 2, 13, 12, (8, 8, 10))
        A.reg("bisel", 32, 16, 16, 16, bisel)
        atlases.append(R.tex(f"maquinita_{var}", A.imagen()))
    Ar = A  # mismas regiones en las 3 versiones

    pant = [R.tex(f"maquinita_pantalla_{v}", T.tira_flipbook([_pantalla_arcade(i, 8, v) for i in range(8)]),
                  flip={"ticks_per_frame": 3, "blend_frames": False}) for v in range(3)]
    pant_jug = [R.tex(f"maquinita_jugando_{v}", T.tira_flipbook([_pantalla_arcade_jugando(i, 16, v) for i in range(16)]),
                      flip={"ticks_per_frame": 2, "blend_frames": False}) for v in range(3)]
    baja_base = [
        C([-6.5, 0, -5], [13, 11, 12], caras(n=Ar["frente_bajo"], s=Ar["negro"], e=Ar["lado_bajo"], w=Ar["lado_bajo"],
                                             d=Ar["negro"])),
        C([-6.5, 10.5, -8], [13, 2.4, 7.2], caras(u=Ar["panel"], n=Ar["negro"], e=Ar["negro"], w=Ar["negro"],
                                                  d=Ar["negro"]), rot=[-10, 0, 0], piv=[0, 11, -5]),
        C([-6.5, 11, -2], [13, 5, 9], caras(n=Ar["bisel"], s=Ar["negro"], e=Ar["lado_alto"], w=Ar["lado_alto"])),
    ]
    baja = baja_base + [
        C([-4.6, 12.6, -6.6], [0.8, 2.2, 0.8], todas(Ar["metal"])),
        C([-5.0, 14.6, -7.0], [1.6, 1.6, 1.6], todas(Ar["boton0"])),
        C([0.2, 12.7, -6.7], [1.4, 0.7, 1.4], todas(Ar["boton1"])),
        C([2.4, 12.6, -6.3], [1.4, 0.7, 1.4], todas(Ar["boton2"])),
        C([4.5, 12.5, -5.9], [1.4, 0.7, 1.4], todas(Ar["boton0"])),
    ]
    # Palanca inclinada y botón presionado mientras la maquinita está en modo jugando
    baja_jug = baja_base + [
        C([-4.6, 12.6, -6.6], [0.8, 2.2, 0.8], todas(Ar["metal"]), rot=[-16, 0, 14], piv=[-4.2, 12.6, -6.2]),
        C([-4.4, 14.4, -7.4], [1.6, 1.6, 1.6], todas(Ar["boton0"])),
        C([0.2, 12.4, -6.7], [1.4, 0.4, 1.4], todas(Ar["boton1"])),
        C([2.4, 12.6, -6.3], [1.4, 0.7, 1.4], todas(Ar["boton2"])),
        C([4.5, 12.2, -5.9], [1.4, 0.4, 1.4], todas(Ar["boton0"])),
    ]
    alta = [
        C([-6.5, 0, -2], [13, 12, 9], caras(n=Ar["bisel"], s=Ar["negro"], e=Ar["lado_alto"], w=Ar["lado_alto"],
                                            d=Ar["negro"])),
        C([-5, 1.2, -2.3], [10, 9.6, 0.3], caras(n=[[0, 0, 64, 64], "pantalla"])),
        C([-6.5, 12, -3.5], [13, 4, 10.5], caras(n=[Ar["marquesina"], "luz"], s=Ar["negro"], e=Ar["negro"],
                                                 w=Ar["negro"], u=Ar["negro"], d=Ar["negro"])),
    ]
    R.geo("fnaf1_maquinita_baja", geometria("geometry.fnaf1_maquinita_baja", 64, 64, [hueso("m", baja)]))
    R.geo("fnaf1_maquinita_baja_jugando", geometria("geometry.fnaf1_maquinita_baja_jugando", 64, 64, [hueso("m", baja_jug)]))
    R.geo("fnaf1_maquinita_alta", geometria("geometry.fnaf1_maquinita_alta", 64, 64, [hueso("m", alta)]))
    perms = []
    for v in range(3):
        for jug in (0, 1):
            tex_p = pant_jug[v] if jug else pant[v]
            mi = {"*": mat(atlases[v]), "pantalla": mat(tex_p, fd=False, ao=False), "luz": mat(atlases[v], fd=False, ao=False)}
            perms.append({
                "condition": f"q.block_state('fnaf1:pieza') == 0 && q.block_state('fnaf1:var') == {v} && q.block_state('fnaf1:jugando') == {jug}",
                "components": {
                    "minecraft:material_instances": mi,
                    "minecraft:geometry": "geometry.fnaf1_maquinita_baja_jugando" if jug else "geometry.fnaf1_maquinita_baja",
                },
            })
            perms.append({
                "condition": f"q.block_state('fnaf1:pieza') == 1 && q.block_state('fnaf1:var') == {v} && q.block_state('fnaf1:jugando') == {jug}",
                "components": {
                    "minecraft:material_instances": mi,
                    "minecraft:geometry": "geometry.fnaf1_maquinita_alta",
                    "minecraft:light_emission": 10 if jug else 6,
                    "minecraft:collision_box": {"origin": [-6.5, 0, -3.5], "size": [13, 16, 10.5]},
                    "minecraft:selection_box": {"origin": [-6.5, 0, -3.5], "size": [13, 16, 10.5]},
                },
            })
    blk = bloque("fnaf1:maquinita", "Maquinita de Fichas", "geometry.fnaf1_maquinita_baja",
                 {"*": mat(atlases[0]), "pantalla": mat(pant[0], fd=False, ao=False), "luz": mat(atlases[0], fd=False, ao=False)},
                 coll={"origin": [-6.5, 0, -8], "size": [13, 16, 15]}, sel={"origin": [-6.5, 0, -8], "size": [13, 16, 15]},
                 estados={"fnaf1:pieza": [0, 1], "fnaf1:var": [0, 1, 2], "fnaf1:jugando": [0, 1]}, perms=perms,
                 extra={"fnaf1:maquinita_cc": {}}, seg=1.0)
    R.bloque("maquinita", blk)
    SONIDOS["fnaf1:maquinita"] = "wood"


def _recorte(t, x, y, w, h):
    o = T.Lienzo(w, h)
    o.c = t.c[y:y + h, x:x + w].copy()
    o.a = t.a[y:y + h, x:x + w].copy()
    return o


# ─────────────────────────────────────────────────────────────
# 2. VITRINA DE PREMIOS + ESTANTE DE PELUCHES + MÁQUINA DE CHICLES
# ─────────────────────────────────────────────────────────────

def vitrina_premios(R):
    A = Atlas(64, 64)
    A.reg("frente", 0, 0, 32, 20, frente_negro(4301))
    A.reg("lado", 32, 0, 16, 20, l_plastico(16, 20, 4303, (30, 29, 34)))
    A.reg("marco", 48, 0, 8, 8, l_cromo(8, 8, 4304))
    fieltro = l_tela(32, 24, 4305, (30, 30, 36))
    rng = np.random.default_rng(4306)
    for _ in range(9):
        x, y = int(rng.integers(2, 29)), int(rng.integers(2, 21))
        col = [(240, 70, 70), (250, 210, 60), (70, 200, 120), (240, 140, 220), (90, 170, 250)][int(rng.integers(0, 5))]
        fieltro.elipse(x, y, 1.6, 1.6, col)
    A.reg("fieltro", 0, 20, 32, 24, fieltro)
    A.reg("vidrio", 32, 20, 32, 24, l_vidrio(32, 24, 4307))
    for i, c in enumerate(((230, 60, 60), (250, 210, 60), (70, 190, 110), (90, 160, 240))):
        A.reg(f"jg{i}", i * 8, 44, 8, 8, l_plastico(8, 8, 4310 + i, c))
    clave = R.tex("vitrina_premios", A.imagen())
    cub = [
        C([-8, 0, -7], [16, 10, 14], caras(n=A["frente"], s=A["lado"], e=A["lado"], w=A["lado"], d=A["lado"],
                                           u=A["lado"])),
        C([-7.6, 10, -6.6], [15.2, 0.4, 13.2], caras(u=A["fieltro"], n=A["lado"], s=A["lado"], e=A["lado"],
                                                     w=A["lado"])),
        C([-3.0, 10.4, -4.0], [2.2, 2.2, 2.2], todas(A["jg0"]), rot=[0, 20, 0], piv=[-1.9, 10.4, -2.9]),
        C([1.0, 10.4, -3.0], [3.0, 1.4, 1.8], todas(A["jg1"])),
        C([-6.0, 10.4, 0.5], [1.8, 2.6, 1.8], todas(A["jg2"])),
        C([3.5, 10.4, 1.5], [2.4, 2.4, 2.4], todas(A["jg3"]), rot=[0, 35, 0], piv=[4.7, 10.4, 2.7]),
        C([-1.5, 10.4, 2.5], [2.0, 1.2, 2.0], todas(A["jg1"])),
    ]
    for x in (-8, 7.4):
        for z in (-7, 6.4):
            cub.append(C([x, 10, z], [0.6, 5.6, 0.6], todas(A["marco"])))
    cub.append(C([-8, 15.4, -7], [16, 0.4, 14], caras(n=A["marco"], s=A["marco"], e=A["marco"], w=A["marco"], d=A["marco"])))
    cub.append(C([-7.7, 10.2, -6.7], [15.4, 5.2, 13.4],
                 {f: [A["vidrio"], "vidrio"] for f in ("north", "south", "east", "west", "up")}))
    bloque_simple(R, "vitrina_premios", "Vitrina de Premios",
                  geometria("geometry.fnaf1_vitrina_premios", 64, 64, [hueso("v", cub)]),
                  "geometry.fnaf1_vitrina_premios", {"*": mat(clave), "vidrio": mat(clave, "blend")},
                  coll={"origin": [-8, 0, -7], "size": [16, 15.8, 14]}, sel={"origin": [-8, 0, -7], "size": [16, 15.8, 14]},
                  sonido="glass", seg=0.8)


def _hex(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _paleta_peluches():
    """Paleta de cada animatrónico (felpa, orilla, hocico, oreja, iris), la misma que usan sus modelos."""
    try:
        from fnaf1_atlas import SUITS, COLOURS
        suits = {k: tuple(_hex(c) for c in v) for k, v in SUITS.items()}
        extra = {k: _hex(COLOURS[k]) for k in ("hat", "red", "black", "chrome")}
    except Exception:                                  # respaldo con los valores de v10
        suits = {"freddy": ((128, 80, 53), (181, 131, 84), (199, 149, 101), (140, 92, 73), (131, 188, 219)),
                 "bonnie": ((97, 88, 136), (153, 141, 172), (168, 154, 186), (145, 119, 147), (186, 75, 110)),
                 "chica": ((204, 156, 53), (226, 184, 90), (220, 133, 54), (176, 122, 55), (188, 96, 177)),
                 "foxy": ((153, 75, 58), (181, 101, 75), (184, 122, 88), (120, 70, 61), (218, 162, 61))}
        extra = {"hat": (38, 39, 49), "red": (191, 54, 65), "black": (36, 32, 41), "chrome": (163, 172, 172)}
    return suits, extra


def _cara_peluche_animatronico(t, iris, parche=False, mejillas=None):
    """Ojos de botón (2x2) con su brillo y el color del iris; parche opcional sobre un ojo."""
    for ox in (1, 5):
        t.rect(ox, 3, ox + 1, 4, (30, 26, 34))
        t.pix(ox + 1, 4, iris)
        t.pix(ox, 3, (246, 246, 246))
    if mejillas:
        t.pix(0, 5, mejillas, t=0.55)
        t.pix(7, 5, mejillas, t=0.55)
    if parche:
        t.rect(0, 2, 3, 5, (30, 26, 34))
        t.pix(1, 3, (60, 56, 64))
        t.linea(3, 2, 7, 1, (30, 26, 34))


def _peluches(A):
    """Telas de los peluchitos de los animatrónicos (8x8 cada una) en los huecos libres del atlas del estante."""
    suits, extra = _paleta_peluches()
    huecos = iter([(x, y) for y in (48, 56) for x in range(0, 64, 8)] + [(x, y) for y in range(8, 48, 8)
                                                                          for x in (32, 40, 48, 56)])

    def reg(nombre, lienzo):
        x, y = next(huecos)
        A.reg(nombre, x, y, 8, 8, lienzo)

    for k, seed in (("freddy", 4440), ("bonnie", 4450), ("chica", 4460), ("foxy", 4470)):
        felpa, orilla, hocico, oreja, iris = suits[k]
        reg(k + "_tela", l_tela(8, 8, seed, felpa))
        cara = l_tela(8, 8, seed + 1, felpa)
        _cara_peluche_animatronico(cara, iris, parche=(k == "foxy"),
                                   mejillas=(236, 130, 130) if k == "chica" else None)
        reg(k + "_cara", cara)
        boca = l_tela(8, 8, seed + 2, hocico)
        if k == "chica":                                         # pico: línea de la boca
            boca.rect(0, 4, 7, 4, tuple(int(c * 0.62) for c in hocico))
        else:                                                    # nariz y sonrisa cosidas (solo frente)
            boca.rect(3, 1, 4, 2, (40, 30, 34))
            boca.pix(2, 5, (60, 40, 40))
            boca.pix(5, 5, (60, 40, 40))
            boca.rect(3, 6, 4, 6, (60, 40, 40))
            reg(k + "_hocico_liso", l_tela(8, 8, seed + 5, hocico))
        reg(k + "_hocico", boca)
        panza = l_tela(8, 8, seed + 3, felpa)
        if k == "chica":                                         # babero blanco con confeti
            panza.rect(1, 0, 6, 6, (240, 236, 226))
            panza.rect(2, 7, 5, 7, (240, 236, 226))
            for (x, y, c) in ((2, 2, (206, 52, 52)), (5, 1, (80, 150, 230)), (4, 4, (90, 190, 110))):
                panza.pix(x, y, c)
        else:
            panza.elipse(3.5, 4.2, 2.6, 2.9, orilla)
        reg(k + "_panza", panza)
        reg(k + "_oreja", l_tela(8, 8, seed + 4, oreja))
    reg("pico_naranja", l_tela(8, 8, 4465, suits["chica"][2]))
    reg("sombrero", l_tela(8, 8, 4480, extra["hat"]))
    reg("mono_rojo", l_tela(8, 8, 4481, extra["red"]))
    reg("mono_negro", l_tela(8, 8, 4482, extra["black"]))
    reg("gancho", l_cromo(8, 8, 4483))


def _mono(A, x, y, z, color):
    """Moñito al cuello: dos lazos y el nudo."""
    m = A[color]
    return [C([x - 1.0, y, z], [0.8, 0.6, 0.35], todas(m)), C([x + 0.2, y, z], [0.8, 0.6, 0.35], todas(m)),
            C([x - 0.25, y + 0.1, z - 0.1], [0.5, 0.4, 0.4], todas(m))]


def _peluche_animatronico(A, k, x, y, z, entidad=False):
    """Peluchito sentado (~6.4 de alto para caber en el hueco del estante). Cuerpo, patas, bracitos, cabeza con su
    cara y hocico (nariz/sonrisa solo al frente), y lo de cada uno: orejas redondas y sombrero (oso), orejas largas
    (conejo), pico y copete (pollita), orejas en punta, parche y garfio (zorro).
    `entidad=True` ajusta el signo de `rot[2]` al sistema de entidades de Bedrock (brazos y orejas hacia afuera!)."""
    f = A[k + "_tela"]
    cara, hoc, panza, oreja = A[k + "_cara"], A[k + "_hocico"], A[k + "_panza"], A[k + "_oreja"]
    s = 1 if entidad else -1
    out = [
        C([x - 1.5, y + 0.5, z + 0.5], [3.0, 2.3, 2.2], caras(n=panza, s=f, e=f, w=f, u=f, d=f)),
        C([x - 1.6, y, z - 0.4], [1.2, 0.9, 1.6], todas(f)),
        C([x + 0.4, y, z - 0.4], [1.2, 0.9, 1.6], todas(f)),
        C([x - 2.3, y + 1.0, z + 0.9], [0.8, 1.7, 1.1], todas(f), rot=[0, 0, -14 * s], piv=[x - 1.5, y + 2.7, z + 1.4]),
        C([x + 1.5, y + 1.0, z + 0.9], [0.8, 1.7, 1.1], todas(f), rot=[0, 0, 14 * s], piv=[x + 1.5, y + 2.7, z + 1.4]),
        C([x - 1.7, y + 2.7, z + 0.2], [3.4, 2.5, 2.6], caras(n=cara, s=f, e=f, w=f, u=f, d=f)),
    ]
    if k == "chica":
        pico = A["pico_naranja"]
        out.append(C([x - 0.7, y + 3.0, z - 0.6], [1.4, 0.8, 0.9], caras(n=hoc, e=pico, w=pico, u=pico, d=pico)))
        for ang, dx in ((16 * s, -0.55), (-14 * s, 0.05)):
            out.append(C([x + dx, y + 5.1, z + 1.1], [0.5, 0.9, 0.5], todas(pico), rot=[0, 0, ang],
                         piv=[x + dx + 0.25, y + 5.1, z + 1.35]))
    else:
        largo = 0.8 if k == "foxy" else 0.6
        hl = A[k + "_hocico_liso"]
        out.append(C([x - 0.85, y + 2.9, z - largo + 0.25], [1.7, 1.0, largo], caras(n=hoc, e=hl, w=hl, u=hl, d=hl)))
    if k == "freddy":
        for dx in (-1.9, 0.9):
            out.append(C([x + dx, y + 4.6, z + 1.0], [1.0, 1.0, 0.6], caras(n=oreja, s=f, e=f, w=f, u=f, d=f)))
        out.append(C([x - 1.2, y + 5.2, z + 0.6], [2.4, 0.25, 2.0], todas(A["sombrero"])))
        out.append(C([x - 0.8, y + 5.45, z + 0.8], [1.6, 0.95, 1.6], todas(A["sombrero"])))
        out += _mono(A, x, y + 2.45, z + 0.35, "mono_negro")
    elif k == "bonnie":
        for dx, ang in ((-1.3, 8 * s), (0.5, -8 * s)):
            out.append(C([x + dx, y + 4.9, z + 1.0], [0.8, 1.5, 0.5], caras(n=oreja, s=f, e=f, w=f, u=f, d=f),
                         rot=[0, 0, ang], piv=[x + dx + 0.4, y + 4.9, z + 1.25]))
        out += _mono(A, x, y + 2.45, z + 0.35, "mono_rojo")
    elif k == "foxy":
        for dx, ang in ((-1.6, 14 * s), (0.7, -14 * s)):
            out.append(C([x + dx, y + 4.8, z + 1.1], [0.9, 1.2, 0.5], caras(n=oreja, s=f, e=f, w=f, u=f, d=f),
                         rot=[0, 0, ang], piv=[x + dx + 0.45, y + 4.8, z + 1.35]))
        g = A["gancho"]                                          # garfio en la punta del bracito
        out.append(C([x + 1.95, y + 0.55, z + 1.25], [0.3, 0.7, 0.3], todas(g)))
        out.append(C([x + 1.95, y + 0.45, z + 0.95], [0.3, 0.3, 0.6], todas(g)))
    return out


def estante_peluches(R):
    A = Atlas(64, 64)
    A.reg("madera", 0, 0, 32, 8, l_madera(32, 8, 4420, (46, 44, 50)))
    A.reg("fondo", 0, 8, 32, 32, l_madera(32, 32, 4421, (30, 29, 34)))
    A.reg("canto", 32, 0, 16, 8, l_madera(16, 8, 4422, (40, 38, 44)))
    _peluches(A)
    clave = R.tex("estante_peluches", A.imagen())
    marco = [
        C([-8, 0, 1], [16, 1.0, 7], caras(u=A["madera"], n=A["canto"], d=A["madera"])),
        C([-8, 7.6, 1], [16, 0.9, 7], caras(u=A["madera"], n=A["canto"], d=A["madera"])),
        C([-8, 15.0, 1], [16, 1.0, 7], caras(u=A["madera"], n=A["canto"], d=A["madera"])),
        C([-8, 0, 1], [0.8, 16, 7], caras(n=A["canto"], e=A["madera"], w=A["madera"])),
        C([7.2, 0, 1], [0.8, 16, 7], caras(n=A["canto"], e=A["madera"], w=A["madera"])),
        C([-8, 0, 7.6], [16, 16, 0.4], caras(n=A["fondo"])),
    ]
    # Arquitectura AAA sin parpadeo ni cambio de textura:
    # - Bloque `fnaf1:estante_peluches`: 100% sólido. `fnaf1:aplastado == 0` muestra marco+peluches (inventario/respaldo),
    #   y `fnaf1:aplastado == 1` muestra solo `marco` mientras la entidad permanente `fnaf1:peluches_estante_ent`
    #   renderiza los 4 peluches siempre en el mismo pipeline a 60–144 FPS con física elástica Molang 100% spameable!
    slots_v = [
        [("freddy", -3.7, 1.0, 2.6), ("bonnie", 3.5, 1.0, 2.8), ("chica", -3.7, 8.5, 2.8), ("foxy", 3.5, 8.5, 2.6)],
        [("foxy", -3.7, 1.0, 2.6), ("chica", 3.5, 1.0, 2.8), ("bonnie", -3.7, 8.5, 2.8), ("freddy", 3.5, 8.5, 2.6)],
    ]
    bone_vis = {
        "marco": True,
        "peluches": "q.block_state('fnaf1:aplastado') == 0",
    }
    perms = []
    for v_idx, sl in enumerate(slots_v):
        cubs_p = []
        for k, sx, sy, sz in sl:
            cubs_p += _peluche_animatronico(A, k, sx, sy, sz, entidad=False)
        g_id = f"geometry.fnaf1_estante_peluches_{v_idx}"
        R.geo(f"fnaf1_estante_peluches_{v_idx}", geometria(g_id, 64, 64, [
            hueso("marco", list(marco)),
            hueso("peluches", cubs_p),
        ]))
        perms.append({
            "condition": f"q.block_state('fnaf1:var') == {v_idx}",
            "components": {"minecraft:geometry": {"identifier": g_id, "bone_visibility": bone_vis}},
        })
    geo_def = {"identifier": "geometry.fnaf1_estante_peluches_0", "bone_visibility": bone_vis}
    R.bloque("estante_peluches", bloque(
        "fnaf1:estante_peluches", "Estante de Peluches", geo_def, {"*": mat(clave)},
        coll={"origin": [-8, 0, 1], "size": [16, 16, 7]}, sel={"origin": [-8, 0, 1], "size": [16, 16, 7]},
        estados={"fnaf1:var": [0, 1], "fnaf1:aplastado": [0, 1]},
        perms=perms, extra={"fnaf1:peluche_cc": {}}, seg=0.6))
    SONIDOS["fnaf1:estante_peluches"] = "wood"

    # Entidad permanente ultraligera `fnaf1:peluches_estante_ent` (1 sola entidad por estante = 12 en toda la pizzería):
    # - 4 huesos independientes `p0..p3`, cada uno con su pivote en la base de su peluche -> los 4 rebotan en simultáneo!
    # - Física de resorte amortiguado en Molang puro (60–144 FPS nativos, 0 parpadeo, 0 cambio de textura, 100% spameable!)
    for v_idx, sl in enumerate(slots_v):
        huesos_e = [hueso("orient", piv=(0, 0, 0))]
        for s_idx, (k, sx, sy, sz) in enumerate(sl):
            cub_p = _peluche_animatronico(A, k, sx, sy, sz, entidad=True)
            huesos_e.append(hueso(f"p{s_idx}", cub_p, piv=(sx, sy, sz + 1.6), padre="orient"))
        R.geo(f"fnaf1_peluches_estante_v{v_idx}", geometria(
            f"geometry.fnaf1_peluches_estante_v{v_idx}", 64, 64, huesos_e,
            extra={"visible_bounds_width": 1.8, "visible_bounds_height": 1.8, "visible_bounds_offset": [0, 0.5, 0]},
        ), entidad=True)

    bones_anim = {
        "orient": {"rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0]},
    }
    for s_idx in range(4):
        w = f"v.w{s_idx}"
        sgn = f"(math.mod(v.l{s_idx}, 2) == 0 ? 1 : -1)"
        bones_anim[f"p{s_idx}"] = {
            "scale": [
                f"1.0 + ({w} > 0 ? 0.50 : 0.28) * {w}",
                f"1.0 - ({w} > 0 ? 0.66 : 0.16) * {w}",
                f"1.0 + ({w} > 0 ? 0.44 : 0.24) * {w}",
            ],
            "rotation": [f"5.0 * {w}", 0, f"{sgn} * 8.0 * {w}"],
        }
    R.rp["animations/fnaf1_peluches_estante.animation.json"] = {
        "format_version": "1.10.0",
        "animations": {
            "animation.fnaf1.peluches_estante": {
                "loop": True,
                "bones": bones_anim,
            },
        },
    }
    R.rp["render_controllers/fnaf1_peluches_estante.render_controllers.json"] = {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_peluches_estante": {
                "arrays": {
                    "geometries": {"Array.vars": ["Geometry.v0", "Geometry.v1"]},
                },
                "geometry": "Array.vars[q.property('fnaf1:var')]",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
            },
        },
    }
    R.rp["entity/peluches_estante_ent.entity.json"] = {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:peluches_estante_ent",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/fnaf1/blocks/estante_peluches"},
                "geometry": {
                    "v0": "geometry.fnaf1_peluches_estante_v0",
                    "v1": "geometry.fnaf1_peluches_estante_v1",
                },
                "animations": {"anim": "animation.fnaf1.peluches_estante"},
                "scripts": {
                    "initialize": [
                        stmt
                        for i in range(4)
                        for stmt in (f"v.l{i} = -1;", f"v.t{i} = -99;", f"v.w{i} = 0;")
                    ],
                    "pre_animation": [
                        stmt
                        for i in range(4)
                        for stmt in (
                            f"v.c{i} = q.property('fnaf1:c{i}');",
                            f"v.t{i} = (v.l{i} >= 0 && v.c{i} != v.l{i}) ? q.life_time : v.t{i};",
                            f"v.l{i} = v.c{i};",
                            f"v.d{i} = q.life_time - v.t{i};",
                            f"v.w{i} = (v.d{i} >= 0 && v.d{i} < 0.72) ? (math.exp(-6.2 * v.d{i}) * math.sin(v.d{i} * 1440)) : 0;",
                        )
                    ],
                    "animate": ["anim"],
                },
                "render_controllers": ["controller.render.fnaf1_peluches_estante"],
            },
        },
    }
    R.bp["entities/peluches_estante_ent.json"] = {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:peluches_estante_ent",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:var": {"type": "int", "range": [0, 1], "default": 0, "client_sync": True},
                    "fnaf1:yaw": {"type": "int", "range": [-180, 360], "default": 0, "client_sync": True},
                    "fnaf1:c0":  {"type": "int", "range": [0, 15], "default": 0, "client_sync": True},
                    "fnaf1:c1":  {"type": "int", "range": [0, 15], "default": 0, "client_sync": True},
                    "fnaf1:c2":  {"type": "int", "range": [0, 15], "default": 0, "client_sync": True},
                    "fnaf1:c3":  {"type": "int", "range": [0, 15], "default": 0, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_prop", "inanimate"]},
                "minecraft:collision_box": {"width": 0.0, "height": 0.0},
                "minecraft:health": {"value": 1, "max": 1},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
                "minecraft:persistent": {},
            },
            "events": {
                "fnaf1:v0": {"set_property": {"fnaf1:var": 0}},
                "fnaf1:v1": {"set_property": {"fnaf1:var": 1}},
            },
        },
    }


def maquina_chicles(R):
    A = Atlas(32, 32)
    A.reg("rojo", 0, 0, 8, 8, l_plastico(8, 8, 4501, (196, 30, 34)))
    A.reg("cromo", 8, 0, 8, 8, l_cromo(8, 8, 4502))
    mec = l_cromo(16, 8, 4503)
    mec.rect(5, 2, 10, 2, (30, 30, 30))
    mec.texto("25", 5, 3, (60, 60, 64))
    mec.rect(6, 6, 9, 7, (40, 40, 44))
    A.reg("mec", 16, 0, 16, 8, mec)
    globo = l_vidrio(16, 16, 4504, alfa=70)
    rng = np.random.default_rng(4505)
    for _ in range(16):
        x, y = rng.uniform(1.5, 14.5), rng.uniform(4, 15)
        col = [(230, 60, 60), (250, 210, 60), (70, 190, 110), (240, 140, 220), (90, 160, 240), (250, 250, 250)][int(rng.integers(0, 6))]
        globo.elipse(x, y, 1.4, 1.4, col, a=255)
        globo.pix(x - 0.5, y - 0.5, (255, 255, 255), t=0.5)
    A.reg("globo", 0, 8, 16, 16, globo)
    clave = R.tex("maquina_chicles", A.imagen())
    cub = [
        C([-3.5, 0, -3.5], [7, 1, 7], todas(A["rojo"])),
        C([-1.5, 1, -1.5], [3, 7, 3], todas(A["rojo"])),
        C([-3.5, 8, -3.5], [7, 4, 7], caras(n=A["mec"], s=A["rojo"], e=A["rojo"], w=A["rojo"], u=A["rojo"], d=A["rojo"])),
        C([-1.0, 9.0, -4.4], [2, 2, 0.9], todas(A["cromo"])),
        C([-0.8, 8.2, -4.2], [1.6, 0.8, 0.8], todas(A["cromo"])),
        C([-3.4, 12, -3.4], [6.8, 6.4, 6.8], {f: [A["globo"], "vidrio"] for f in ("north", "south", "east", "west", "up")}),
        C([-2.2, 18.4, -2.2], [4.4, 1.2, 4.4], todas(A["rojo"])),
        C([-0.7, 19.6, -0.7], [1.4, 0.8, 1.4], todas(A["cromo"])),
    ]
    bloque_simple(R, "maquina_chicles", "Maquina de Chicles",
                  geometria("geometry.fnaf1_maquina_chicles", 32, 32, [hueso("m", cub)]), "geometry.fnaf1_maquina_chicles",
                  {"*": mat(clave), "vidrio": mat(clave, "blend")},
                  coll={"origin": [-3.5, 0, -3.5], "size": [7, 16, 7]}, sel={"origin": [-3.5, 0, -3.5], "size": [7, 16, 7]},
                  sonido="metal", seg=0.6)


# ─────────────────────────────────────────────────────────────
# 3. FIESTA: gorros, platos, pastel, regalos y globos
# ─────────────────────────────────────────────────────────────

def gorro_fiesta(R):
    A = Atlas(32, 32)
    g1 = T.Lienzo(8, 8, (230, 60, 70))
    for y in range(0, 8, 3):
        g1.rect(0, y, 7, y, (250, 220, 80))
    A.reg("g1", 0, 0, 8, 8, g1)
    g2 = T.Lienzo(8, 8, (70, 120, 230))
    for (x, y) in ((1, 1), (5, 2), (3, 5), (6, 6), (1, 6)):
        g2.pix(x, y, (250, 250, 250))
    A.reg("g2", 8, 0, 8, 8, g2)
    g3 = T.Lienzo(8, 8, (80, 200, 120))
    for x in range(8):
        g3.pix(x, 2 + (x % 2), (240, 120, 200))
        g3.pix(x, 5 + (x % 2), (240, 120, 200))
    A.reg("g3", 16, 0, 8, 8, g3)
    A.reg("pompon", 24, 0, 8, 8, l_tela(8, 8, 4601, (250, 230, 140)))
    corneta = T.Lienzo(16, 4, (240, 200, 60))
    for x in range(0, 16, 3):
        corneta.rect(x, 0, x, 3, (220, 60, 160))
    A.reg("corneta", 0, 8, 16, 4, corneta)
    conf = T.Lienzo(16, 16, (0, 0, 0), a=0)
    rng = np.random.default_rng(4602)
    for _ in range(26):
        conf.pix(rng.integers(0, 16), rng.integers(0, 16),
                 [(240, 70, 70), (250, 210, 60), (70, 200, 120), (90, 160, 240), (240, 140, 220)][int(rng.integers(0, 5))], a=255)
    A.reg("confeti", 16, 8, 16, 16, conf)
    clave = R.tex("gorro_fiesta", A.imagen())
    cub = [C([-7, 0.05, -7], [14, 0.1, 14], caras(u=A["confeti"]))]
    for (x, z, reg, rot) in ((-3.5, -2.0, "g1", 0), (2.8, -3.2, "g2", 15), (1.0, 3.0, "g3", -10)):
        piv = [x, 0, z]
        cub += [
            C([x - 2.2, 0.1, z - 2.2], [4.4, 2.4, 4.4], todas(A[reg]), rot=[0, rot, 0], piv=piv),
            C([x - 1.5, 2.5, z - 1.5], [3.0, 2.4, 3.0], todas(A[reg]), rot=[0, rot, 0], piv=piv),
            C([x - 0.8, 4.9, z - 0.8], [1.6, 2.2, 1.6], todas(A[reg]), rot=[0, rot, 0], piv=piv),
            C([x - 0.7, 7.1, z - 0.7], [1.4, 1.4, 1.4], todas(A["pompon"]), rot=[0, rot, 0], piv=piv),
        ]
    cub.append(C([-6.0, 0.2, 4.0], [5.5, 0.9, 0.9], todas(A["corneta"]), rot=[0, 25, 0], piv=[-6, 0.2, 4.4]))
    bloque_simple(R, "gorro_fiesta", "Gorros de Fiesta", geometria("geometry.fnaf1_gorro_fiesta", 32, 32, [hueso("g", cub)]),
                  "geometry.fnaf1_gorro_fiesta", {"*": mat(clave, "alpha_test")},
                  sel={"origin": [-6, 0, -6], "size": [12, 8, 12]}, sonido="cloth", seg=0.2)


def platos_fiesta(R):
    A = Atlas(32, 32)
    plato = T.Lienzo(8, 8, (240, 238, 228))
    plato.rect(0, 0, 7, 0, (90, 170, 240))
    plato.rect(0, 7, 7, 7, (90, 170, 240))
    plato.rect(0, 0, 0, 7, (90, 170, 240))
    plato.rect(7, 0, 7, 7, (90, 170, 240))
    plato.rect(2, 3, 5, 4, (196, 140, 70))      # orilla de pizza sobrante
    plato.pix(4, 3, (190, 60, 40))
    A.reg("plato", 0, 0, 8, 8, plato)
    vaso = T.Lienzo(8, 8, (240, 240, 236))
    for x in range(0, 8, 2):
        vaso.rect(x, 0, x, 7, (230, 70, 80))
    A.reg("vaso", 8, 0, 8, 8, vaso)
    A.reg("tapa", 16, 0, 8, 8, l_liso(8, 8, (250, 250, 250), 4701))
    pajilla = T.Lienzo(4, 8, (250, 250, 250))
    for y in range(0, 8, 2):
        pajilla.rect(0, y, 3, y, (70, 190, 110))
    A.reg("pajilla", 24, 0, 4, 8, pajilla)
    serv = T.Lienzo(8, 8, (250, 210, 80))
    serv.rect(0, 3, 7, 3, (230, 120, 50))
    A.reg("servilleta", 0, 8, 8, 8, serv)
    clave = R.tex("platos_fiesta", A.imagen())
    cub = []
    for (x, z) in ((-5.0, -4.5), (2.5, -5.0), (-1.0, 3.0)):
        cub.append(C([x, 0.05, z], [4.8, 0.3, 4.8], caras(u=A["plato"], n=A["tapa"], s=A["tapa"], e=A["tapa"], w=A["tapa"])))
    for (x, z) in ((4.6, 1.5), (-6.4, 1.8)):
        cub += [C([x, 0, z], [2.0, 3.0, 2.0], caras(n=A["vaso"], s=A["vaso"], e=A["vaso"], w=A["vaso"], u=A["tapa"])),
                C([x + 0.8, 2.6, z + 0.8], [0.4, 2.6, 0.4], todas(A["pajilla"]), rot=[0, 0, 14], piv=[x + 1, 3, z + 1])]
    cub.append(C([3.0, 0.05, 4.4], [3.6, 0.8, 2.6], todas(A["servilleta"]), rot=[0, -15, 0], piv=[4.8, 0, 5.7]))
    bloque_simple(R, "platos_fiesta", "Platos y Vasos de Fiesta", geometria("geometry.fnaf1_platos_fiesta", 32, 32,
                                                                            [hueso("p", cub)]),
                  "geometry.fnaf1_platos_fiesta", {"*": mat(clave)}, sel={"origin": [-7, 0, -6], "size": [14, 5, 13]},
                  sonido="cloth", seg=0.2)


def pastel(R):
    A = Atlas(32, 32)
    lado = T.Lienzo(16, 8, (246, 214, 222))
    lado.rect(0, 0, 15, 1, (252, 250, 250))
    for x in range(0, 16, 3):
        lado.rect(x, 2, x, 2 + (x % 3), (252, 250, 250))       # chorreado de betún
    lado.rect(0, 6, 15, 7, (150, 90, 60))
    A.reg("lado", 0, 0, 16, 8, lado)
    arriba = T.Lienzo(16, 16, (252, 248, 248))
    rng = np.random.default_rng(4801)
    for _ in range(22):
        arriba.pix(rng.integers(1, 15), rng.integers(1, 15),
                   [(240, 70, 70), (250, 210, 60), (70, 200, 120), (90, 160, 240)][int(rng.integers(0, 4))])
    A.reg("arriba", 16, 0, 16, 16, arriba)
    vela = T.Lienzo(4, 8, (250, 250, 250))
    for y in range(0, 8, 2):
        vela.rect(0, y, 3, y, (90, 160, 240))
    A.reg("vela", 0, 8, 4, 8, vela)
    llama = T.Lienzo(4, 4, (255, 210, 90))
    llama.pix(1, 1, (255, 250, 220))
    llama.pix(2, 1, (255, 250, 220))
    A.reg("llama", 4, 8, 4, 4, llama)
    A.reg("base", 8, 8, 8, 8, l_ceramica(8, 8, 4802))
    clave = R.tex("pastel", A.imagen())
    cub = [
        C([-1.2, 0, -1.2], [2.4, 1.6, 2.4], todas(A["base"])),
        C([-5.5, 1.6, -5.5], [11, 0.5, 11], todas(A["base"])),
        C([-4.5, 2.1, -4.5], [9, 3.6, 9], caras(n=A["lado"], s=A["lado"], e=A["lado"], w=A["lado"], u=A["arriba"])),
        C([-3.0, 5.7, -3.0], [6, 2.4, 6], caras(n=A["lado"], s=A["lado"], e=A["lado"], w=A["lado"], u=A["arriba"])),
    ]
    for (x, z) in ((-1.8, -1.8), (1.2, -1.6), (-1.6, 1.4), (1.4, 1.2)):
        cub += [C([x, 8.1, z], [0.6, 2.0, 0.6], todas(A["vela"])),
                C([x - 0.1, 10.1, z - 0.1], [0.8, 1.0, 0.8], todas([A["llama"], "llama"]))]
    bloque_simple(R, "pastel", "Pastel de Cumpleanos", geometria("geometry.fnaf1_pastel", 32, 32, [hueso("p", cub)]),
                  "geometry.fnaf1_pastel", {"*": mat(clave), "llama": mat(clave, fd=False, ao=False)},
                  coll={"origin": [-5.5, 0, -5.5], "size": [11, 8, 11]}, sel={"origin": [-5.5, 0, -5.5], "size": [11, 11, 11]},
                  sonido="cloth", seg=0.3)


def regalos(R):
    combos = [((214, 50, 60), (250, 210, 70), (70, 140, 230), (250, 250, 250)),
              ((80, 180, 110), (240, 90, 160), (250, 200, 60), (120, 60, 170)),
              ((60, 120, 220), (250, 250, 250), (220, 60, 70), (250, 220, 80))]
    claves = []
    for v, (c1, l1, c2, l2) in enumerate(combos):
        A = Atlas(32, 32)
        for nombre, (col, lazo), x in (("a", (c1, l1), 0), ("b", (c2, l2), 16)):
            t = T.Lienzo(16, 16, col)
            t.mult(0.9 + 0.16 * T.fbm(16, 16, 4900 + v * 3 + x, base=2, octavas=2))
            t.rect(7, 0, 8, 15, lazo)
            t.rect(0, 7, 15, 8, lazo)
            t.bisel(0, 0, 15, 15, 1.08, 0.78)
            A.reg(nombre, x, 0, 16, 16, t)
        A.reg("lazo_a", 0, 16, 8, 8, l_plastico(8, 8, 4910 + v, l1))
        A.reg("lazo_b", 8, 16, 8, 8, l_plastico(8, 8, 4911 + v, l2))
        claves.append(R.tex(f"regalos_{v}", A.imagen()))
    cub = [
        C([-6.5, 0, -5.0], [7, 6, 7], todas(A["a"])),
        C([1.5, 0, -3.0], [5.5, 4.5, 5.5], todas(A["b"])),
        C([-5.5, 6, -4.0], [4.8, 4.0, 4.8], todas(A["b"]), rot=[0, 12, 0], piv=[-3.1, 6, -1.6]),
        C([-4.3, 10.0, -2.8], [2.4, 1.2, 2.4], todas(A["lazo_b"]), rot=[0, 45, 0], piv=[-3.1, 10, -1.6]),
        C([3.2, 4.5, -1.3], [2.0, 1.0, 2.0], todas(A["lazo_b"]), rot=[0, 45, 0], piv=[4.2, 4.5, -0.3]),
    ]
    R.geo("fnaf1_regalos", geometria("geometry.fnaf1_regalos", 32, 32, [hueso("r", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(claves[v])}}} for v in range(3)]
    R.bloque("regalos", bloque("fnaf1:regalos", "Regalos de Cumpleanos", "geometry.fnaf1_regalos", {"*": mat(claves[0])},
                               coll={"origin": [-6.5, 0, -5], "size": [13.5, 10, 8]},
                               sel={"origin": [-6.5, 0, -5], "size": [13.5, 11, 8]},
                               estados={"fnaf1:var": [0, 1, 2]}, perms=perms, seg=0.3))
    SONIDOS["fnaf1:regalos"] = "cloth"


def globos(R):
    claves = []
    for v, (paleta, peso) in enumerate((
            (((220, 40, 50), (60, 120, 230), (250, 205, 50), (80, 190, 100), (150, 70, 200)), (200, 60, 150)),
            (((205, 38, 43), (240, 236, 226), (40, 38, 44), (205, 38, 43), (240, 236, 226)), (40, 38, 44)))):
        A = Atlas(32, 32)
        for i, col in enumerate(paleta):
            b = l_plastico(8, 8, 4950 + i, col, bisel=False)
            b.rect(2, 1, 3, 2, tuple(min(255, c + 90) for c in col))
            b.bisel(0, 0, 7, 7, 1.15, 0.7)
            A.reg(f"b{i}", (i % 4) * 8, (i // 4) * 8, 8, 8, b)
        A.reg("hilo", 8, 8, 4, 8, l_liso(4, 8, (236, 236, 236), 4960, 1.0))
        A.reg("peso", 12, 8, 8, 8, l_plastico(8, 8, 4961, peso))
        claves.append(R.tex("globos" if v == 0 else "globos_negro", A.imagen()))
    cub = [C([-1.3, 0, -1.3], [2.6, 1.8, 2.6], todas(A["peso"]))]
    for (bx, by, bz, reg, ang) in ((-2.6, 15.0, -1.0, "b0", -9), (2.0, 17.0, 0.6, "b1", 7), (-0.6, 20.5, 2.2, "b2", 2),
                                   (2.8, 13.0, -2.6, "b3", 12), (-3.0, 18.8, 2.8, "b4", -11)):
        cub.append(C([bx - 2.3, by, bz - 2.3], [4.6, 5.4, 4.6], todas(A[reg])))
        cub.append(C([bx - 0.4, by - 0.6, bz - 0.4], [0.8, 0.7, 0.8], todas(A[reg])))
        largo = by - 1.0
        cub.append(C([-0.1, 1.6, -0.1], [0.2, largo, 0.2], todas(A["hilo"]),
                     rot=[math.degrees(math.atan2(bz, largo)), 0, -math.degrees(math.atan2(bx, largo))], piv=[0, 1.6, 0]))
    perms = [{"condition": "q.block_state('fnaf1:var') == 1",
              "components": {"minecraft:material_instances": {"*": mat(claves[1])}}}]
    bloque_simple(R, "globos", "Globos de Fiesta", geometria("geometry.fnaf1_globos", 32, 32, [hueso("g", cub)]),
                  "geometry.fnaf1_globos", {"*": mat(claves[0])}, sel={"origin": [-2, 0, -2], "size": [4, 4, 4]},
                  estados={"fnaf1:var": [0, 1]}, perms=perms, sonido="cloth", seg=0.1)


# ─────────────────────────────────────────────────────────────
# 4. ESCENARIO: bocinas y barra de luces
# ─────────────────────────────────────────────────────────────

def _cono(t, cx, cy, r):
    t.elipse(cx, cy, r, r, (40, 40, 44))
    t.elipse(cx, cy, r * 0.82, r * 0.82, (26, 26, 28))
    t.elipse(cx, cy, r * 0.35, r * 0.35, (58, 58, 62))
    t.elipse(cx - r * 0.12, cy - r * 0.12, r * 0.16, r * 0.16, (90, 90, 96))


def bocinas(R):
    A = Atlas(64, 64)
    vinil = l_plastico(16, 16, 5001, (24, 24, 26))
    vinil.ruido(3, 5002)
    A.reg("vinil", 0, 0, 16, 16, vinil)
    w = l_plastico(16, 16, 5003, (20, 20, 22))
    _cono(w, 7.5, 7.5, 6.5)
    A.reg("woofer", 16, 0, 16, 16, w)
    tw = l_plastico(16, 12, 5004, (20, 20, 22))
    tw.rect(3, 2, 12, 6, (34, 34, 38))
    tw.bisel(3, 2, 12, 6, 0.6, 1.3)
    _cono(tw, 7.5, 9.0, 2.2)
    A.reg("tweeter", 32, 0, 16, 12, tw)
    A.reg("esquina", 48, 0, 8, 8, l_cromo(8, 8, 5005))
    clave = R.tex("bocina_escenario", A.imagen())
    esquinas = []
    for x in (-6.3, 5.3):
        for z in (-6.3, 5.3):
            esquinas.append(C([x, -0.1, z], [1.0, 1.4, 1.0], todas(A["esquina"])))
    baja = [C([-6, 0, -6], [12, 16, 12], caras(n=A["woofer"], s=A["vinil"], e=A["vinil"], w=A["vinil"], u=A["vinil"],
                                                d=A["vinil"]))] + esquinas
    alta = [C([-6, 0, -6], [12, 12, 12], caras(n=A["tweeter"], s=A["vinil"], e=A["vinil"], w=A["vinil"], u=A["vinil"],
                                                d=A["vinil"])),
            C([-2.5, 12, -1], [5, 1, 2], todas(A["esquina"]))] + [
        C([x, 10.8, z], [1.0, 1.4, 1.0], todas(A["esquina"])) for x in (-6.3, 5.3) for z in (-6.3, 5.3)]
    R.geo("fnaf1_bocina_baja", geometria("geometry.fnaf1_bocina_baja", 64, 64, [hueso("b", baja)]))
    R.geo("fnaf1_bocina_alta", geometria("geometry.fnaf1_bocina_alta", 64, 64, [hueso("b", alta)]))
    perms = [{"condition": "q.block_state('fnaf1:pieza') == 1",
              "components": {"minecraft:geometry": "geometry.fnaf1_bocina_alta",
                             "minecraft:collision_box": {"origin": [-6, 0, -6], "size": [12, 13, 12]},
                             "minecraft:selection_box": {"origin": [-6, 0, -6], "size": [12, 13, 12]}}}]
    R.bloque("bocina_escenario", bloque(
        "fnaf1:bocina_escenario", "Bocina de Escenario", "geometry.fnaf1_bocina_baja", {"*": mat(clave)},
        coll={"origin": [-6, 0, -6], "size": [12, 16, 12]}, sel={"origin": [-6, 0, -6], "size": [12, 16, 12]},
        estados={"fnaf1:pieza": [0, 1]}, perms=perms, seg=0.8))
    SONIDOS["fnaf1:bocina_escenario"] = "wood"


def luces_escenario(R):
    A = Atlas(32, 32)
    truss = T.Lienzo(16, 4, (150, 154, 160), a=255)
    for x in range(16):
        for y in (1, 2):
            if (x + y) % 3 != 0:
                truss.a[y, x] = 0
    A.reg("truss", 0, 0, 16, 4, truss)
    A.reg("lata", 16, 0, 8, 8, l_plastico(8, 8, 5101, (26, 26, 28)))
    A.reg("abraz", 24, 0, 8, 8, l_cromo(8, 8, 5102))
    clave = R.tex("luces_escenario", A.imagen())
    lentes = {}
    for v, col in enumerate(((240, 70, 70), (80, 140, 250), (250, 190, 60))):
        for enc in (0, 1):
            t = T.Lienzo(8, 8, col if enc else tuple(int(c * 0.28) for c in col))
            if enc:
                t.elipse(3.5, 3.5, 2.6, 2.6, tuple(min(255, c + 80) for c in col))
                t.elipse(3.0, 3.0, 1.0, 1.0, (255, 255, 250))
            else:
                t.ruido(2, 5110 + v)
                t.pix(2, 2, (200, 200, 200), t=0.4)
            lentes[(v, enc)] = R.tex(f"lente_escenario_{v}_{enc}", t.imagen())
    cub = [C([-8, 14.0, -1], [16, 1.6, 2], todas([A["truss"], "truss"])),
           C([-8, 14.0, -1], [16, 1.6, 2], todas([A["truss"], "truss"]), rot=[90, 0, 0], piv=[0, 14.8, 0])]
    for x in (-4.5, 3.0):
        piv = [x + 1.5, 13.4, 0]
        cub += [
            C([x + 1.1, 13.2, -0.4], [0.8, 1.2, 0.8], todas(A["abraz"])),
            C([x, 9.2, -1.6], [3.0, 4.0, 3.0], caras(n=A["lata"], s=A["lata"], e=A["lata"], w=A["lata"], u=A["lata"],
                                                    d=[[0, 0, 32, 32], "lente"]), rot=[32, 0, 0], piv=piv),
        ]
    R.geo("fnaf1_luces_escenario", geometria("geometry.fnaf1_luces_escenario", 32, 32, [hueso("l", cub)]))
    perms = []
    for v in range(3):
        for enc in (0, 1):
            perms.append({"condition": f"q.block_state('fnaf1:var') == {v} && q.block_state('fnaf1:encendida') == {enc}",
                          "components": {"minecraft:material_instances": {
                              "*": mat(clave), "truss": mat(clave, "alpha_test"),
                              "lente": mat(lentes[(v, enc)], fd=False if enc else None, ao=False if enc else None)},
                              "minecraft:light_emission": 7 if enc else 0}})
    R.bloque("luces_escenario", bloque(
        "fnaf1:luces_escenario", "Barra de Luces de Escenario", "geometry.fnaf1_luces_escenario",
        {"*": mat(clave), "truss": mat(clave, "alpha_test"), "lente": mat(lentes[(0, 0)])},
        sel={"origin": [-8, 9, -3], "size": [16, 7, 5]}, estados={"fnaf1:var": [0, 1, 2], "fnaf1:encendida": [0, 1]},
        perms=perms, seg=0.5))
    SONIDOS["fnaf1:luces_escenario"] = "metal"


# ─────────────────────────────────────────────────────────────
# 5. SEÑALIZACIÓN: SALIDA, piso mojado, pizarra de menú
# ─────────────────────────────────────────────────────────────

def letrero_salida(R):
    A = Atlas(32, 32)
    A.reg("caja", 0, 0, 8, 8, l_plastico(8, 8, 5201, (226, 228, 224)))
    caras_t = {}
    for enc in (0, 1):
        t = T.Lienzo(32, 12, (40, 190, 90) if enc else (18, 60, 32))
        texto_col = (250, 255, 250) if enc else (90, 120, 96)
        t.texto("SALIDA", 8, 4, texto_col)
        # monito corriendo (pictograma propio, muy simple)
        for (x, y) in ((3, 2), (3, 3), (2, 4), (3, 4), (4, 4), (3, 5), (2, 6), (4, 6), (1, 7), (5, 7), (5, 3)):
            t.pix(x, y, texto_col)
        t.bisel(0, 0, 31, 11, 1.1, 0.8)
        caras_t[enc] = R.tex(f"letrero_salida_{enc}", t.imagen())
    clave = R.tex("letrero_salida", A.imagen())
    cub = [
        C([-6, 8.6, 5.4], [12, 4.6, 2.2], caras(n=[[0, 0, 32, 32], "cara"], s=A["caja"], e=A["caja"], w=A["caja"],
                                                u=A["caja"], d=A["caja"])),
        C([-1, 13.2, 6.0], [2, 1.6, 2.0], todas(A["caja"])),
    ]
    R.geo("fnaf1_letrero_salida", geometria("geometry.fnaf1_letrero_salida", 32, 32, [hueso("s", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:encendida') == {e}",
              "components": {"minecraft:material_instances": {"*": mat(clave),
                                                              "cara": mat(caras_t[e], fd=False if e else None,
                                                                          ao=False if e else None)},
                             "minecraft:light_emission": 4 if e else 0}} for e in (0, 1)]
    R.bloque("letrero_salida", bloque(
        "fnaf1:letrero_salida", "Letrero de Salida", "geometry.fnaf1_letrero_salida",
        {"*": mat(clave), "cara": mat(caras_t[1], fd=False, ao=False)}, luz=4,
        sel=_pared([-6, 8.6, 5.4], [12, 6.2, 2.6]), estados={"fnaf1:encendida": [1, 0]}, perms=perms, seg=0.3))
    SONIDOS["fnaf1:letrero_salida"] = "metal"


def piso_mojado(R):
    A = Atlas(32, 32)
    cara = T.Lienzo(24, 28, (250, 206, 30))
    cara.rect(0, 0, 23, 1, (30, 30, 30))
    cara.texto("PISO", (24 - T.ancho_texto("PISO")) // 2, 3, (30, 30, 30))
    for k in range(7):                                   # triángulo de aviso con monito resbalando
        cara.rect(11 - k, 10 + k, 12 + k, 10 + k, (30, 30, 30))
    cara.rect(9, 13, 14, 15, (250, 206, 30))
    cara.pix(11, 13, (30, 30, 30))
    cara.pix(12, 14, (30, 30, 30))
    cara.pix(10, 15, (30, 30, 30))
    cara.texto("MOJADO", (24 - T.ancho_texto("MOJADO")) // 2, 20, (30, 30, 30))
    cara.bisel(0, 0, 23, 27, 1.1, 0.75)
    A.reg("cara", 0, 0, 24, 28, cara)
    A.reg("amarillo", 24, 0, 8, 8, l_plastico(8, 8, 5301, (250, 206, 30)))
    clave = R.tex("letrero_piso_mojado", A.imagen())
    cub = [
        C([-4, 0, -2.6], [8, 13, 0.7], caras(n=A["cara"], s=A["amarillo"], e=A["amarillo"], w=A["amarillo"],
                                            u=A["amarillo"], d=A["amarillo"]), rot=[-13, 0, 0], piv=[0, 13, -0.5]),
        C([-4, 0, 1.9], [8, 13, 0.7], caras(s=A["cara"], n=A["amarillo"], e=A["amarillo"], w=A["amarillo"],
                                           u=A["amarillo"], d=A["amarillo"]), rot=[13, 0, 0], piv=[0, 13, 2.3]),
        C([-1.5, 12.8, -1.0], [3, 1.2, 2.0], todas(A["amarillo"])),
    ]
    bloque_simple(R, "letrero_piso_mojado", "Letrero de Piso Mojado",
                  geometria("geometry.fnaf1_letrero_piso_mojado", 32, 32, [hueso("p", cub)]),
                  "geometry.fnaf1_letrero_piso_mojado", {"*": mat(clave)},
                  sel={"origin": [-4, 0, -3], "size": [8, 14, 6]}, sonido="metal", seg=0.2)


def pizarra_menu(R):
    A = Atlas(64, 64)
    piz = T.Lienzo(48, 34, (26, 40, 34))
    piz.mult(0.85 + 0.25 * T.fbm(48, 34, 5401, base=3, octavas=3))
    gis = (226, 230, 220)
    piz.texto("MENU", (48 - T.ancho_texto("MENU")) // 2, 2, (250, 210, 100))
    piz.linea(12, 8, 36, 8, gis, t=0.5)
    filas = [("PIZZA", "8.99"), ("REBANADA", "2.50"), ("REFRESCO", "1.25"), ("PASTEL", "3.00")]
    for i, (a, b) in enumerate(filas):
        y = 11 + i * 6
        piz.texto(a, 2, y, gis, t=0.9)
        piz.texto(b, 46 - T.ancho_texto(b), y, (250, 200, 120), t=0.9)
    piz.manchas(5402, 5, (90, 100, 96), 0.18, radio=(2, 5))        # borrones de gis
    piz.bisel(0, 0, 47, 33, 0.9, 1.1)
    A.reg("pizarra", 0, 0, 48, 34, piz)
    A.reg("marco", 48, 0, 16, 8, l_madera(16, 8, 5403, (120, 80, 46)))
    clave = R.tex("pizarra_menu", A.imagen())
    cub = [
        C([-7, 2.5, 7.2], [14, 10, 0.6], caras(n=A["pizarra"])),
        C([-7.6, 2.0, 7.0], [15.2, 0.8, 1.0], todas(A["marco"])),
        C([-7.6, 12.3, 7.0], [15.2, 0.8, 1.0], todas(A["marco"])),
        C([-7.6, 2.0, 7.0], [0.8, 11.1, 1.0], todas(A["marco"])),
        C([6.8, 2.0, 7.0], [0.8, 11.1, 1.0], todas(A["marco"])),
        C([-5.5, 1.6, 6.0], [11, 0.5, 1.2], todas(A["marco"])),
    ]
    bloque_simple(R, "pizarra_menu", "Pizarra de Menu", geometria("geometry.fnaf1_pizarra_menu", 64, 64, [hueso("p", cub)]),
                  "geometry.fnaf1_pizarra_menu", {"*": mat(clave)}, sel=_pared([-7.6, 1.6, 6], [15.2, 11.8, 2]),
                  sonido="wood", seg=0.4)


# ─────────────────────────────────────────────────────────────
# 6. BAÑOS: inodoro, lavabo, espejo, secador de manos
# ─────────────────────────────────────────────────────────────

def bano(R):
    A = Atlas(32, 32)
    A.reg("ceramica", 0, 0, 16, 16, l_ceramica(16, 16, 5501))
    agua = T.Lienzo(8, 8, (120, 150, 160))
    agua.elipse(3.5, 3.5, 2.5, 2.0, (90, 120, 130))
    A.reg("agua", 16, 0, 8, 8, agua)
    A.reg("cromo", 24, 0, 8, 8, l_cromo(8, 8, 5502))
    tazon = l_ceramica(16, 16, 5503)
    tazon.elipse(7.5, 7.5, 6.0, 5.0, (200, 206, 206))
    tazon.elipse(7.5, 8.5, 2.0, 1.5, (60, 62, 66))
    A.reg("tazon", 0, 16, 16, 16, tazon)
    esp = T.Lienzo(16, 16, (150, 170, 182))
    esp.mult(0.8 + 0.35 * np.linspace(1.2, 0.7, 16)[:, None] * np.ones((16, 16)))
    for k in range(-16, 16, 6):
        esp.linea(k, 15, k + 15, 0, (220, 232, 238), t=0.35)
    esp.manchas(5504, 3, (176, 176, 160), 0.22, radio=(1.5, 3))
    esp.linea(3, 2, 9, 11, (60, 70, 76), t=0.7)                 # cuarteadura
    esp.linea(9, 11, 12, 10, (60, 70, 76), t=0.7)
    A.reg("espejo", 16, 16, 16, 16, esp)
    clave = R.tex("bano", A.imagen())
    cer = A["ceramica"]
    inodoro = [
        C([-3.4, 0, -3.8], [6.8, 6.0, 8.0], caras(n=cer, s=cer, e=cer, w=cer, d=cer)),
        C([-3.0, 5.9, -3.2], [6.0, 0.15, 6.4], caras(u=A["agua"])),
        C([-3.7, 6.0, -4.4], [7.4, 0.8, 8.6], caras(u=A["tazon"], n=cer, s=cer, e=cer, w=cer, d=cer)),
        C([-4.4, 6.0, 4.2], [8.8, 7.4, 3.6], todas(cer)),
        C([-4.6, 13.4, 4.0], [9.2, 0.8, 4.0], todas(cer)),
        C([-3.6, 11.4, 3.8], [1.4, 0.6, 0.8], todas(A["cromo"])),
    ]
    R.geo("fnaf1_inodoro", geometria("geometry.fnaf1_inodoro", 32, 32, [hueso("i", inodoro)]))
    R.bloque("inodoro", bloque("fnaf1:inodoro", "Inodoro", "geometry.fnaf1_inodoro", {"*": mat(clave)},
                               coll={"origin": [-4.6, 0, -4.4], "size": [9.2, 14.2, 12.4]},
                               sel={"origin": [-4.6, 0, -4.4], "size": [9.2, 14.2, 12.4]}, seg=0.6))
    SONIDOS["fnaf1:inodoro"] = "stone"
    espejo = [C([-6, 1.5, 7.2], [12, 11, 0.6], caras(n=A["espejo"], e=A["cromo"], w=A["cromo"], u=A["cromo"], d=A["cromo"]))]
    R.geo("fnaf1_espejo_bano", geometria("geometry.fnaf1_espejo_bano", 32, 32, [hueso("e", espejo)]))
    R.bloque("espejo_bano", bloque("fnaf1:espejo_bano", "Espejo de Bano", "geometry.fnaf1_espejo_bano", {"*": mat(clave)},
                                   sel=_pared([-6, 1.5, 7.0], [12, 11, 1.0]), seg=0.3))
    SONIDOS["fnaf1:espejo_bano"] = "glass"
    # (lavabo y secador de manos v5 con agua y LED: los genera tools/fnaf1_banos_v5.py)


# ─────────────────────────────────────────────────────────────
# 7. SERVICIO: bote de basura, estantes metálicos, tablero de herramientas, partes de robot
# ─────────────────────────────────────────────────────────────

def bote_basura(R):
    claves = []
    for v, col in enumerate(((84, 88, 92), (50, 104, 70), (40, 40, 44))):
        A = Atlas(32, 32)
        cuerpo = l_plastico(16, 16, 5601 + v, col, bisel=False)
        for x in range(1, 16, 4):
            cuerpo.mult(0.78, x, 0, x, 15)
            cuerpo.mult(1.12, x + 1, 0, x + 1, 15)
        cuerpo.manchas(5603 + v, 3, (60, 54, 40), 0.25, radio=(2, 4), zona=(0, 8, 15, 15))
        A.reg("cuerpo", 0, 0, 16, 16, cuerpo)
        tapa = l_plastico(16, 16, 5605 + v, tuple(int(c * 1.1) for c in col))
        tapa.rect(4, 6, 11, 9, (20, 20, 20))
        A.reg("tapa", 16, 0, 16, 16, tapa)
        A.reg("aleta", 0, 16, 8, 8, l_plastico(8, 8, 5607 + v, tuple(int(c * 0.9) for c in col)))
        claves.append(R.tex(f"bote_basura_{v}", A.imagen()))
    cub = [
        C([-3.8, 0, -3.8], [7.6, 11, 7.6], caras(n=A["cuerpo"], s=A["cuerpo"], e=A["cuerpo"], w=A["cuerpo"], d=A["tapa"])),
        C([-3.8, 0.01, -3.8], [7.6, 10.98, 7.6], caras(n=A["cuerpo"], s=A["cuerpo"], e=A["cuerpo"], w=A["cuerpo"]),
          rot=[0, 45, 0], piv=[0, 0, 0]),
        C([-4.2, 11, -4.2], [8.4, 1.6, 8.4], caras(u=A["tapa"], n=A["aleta"], s=A["aleta"], e=A["aleta"], w=A["aleta"],
                                                  d=A["aleta"])),
        C([-2.4, 11.6, -4.6], [4.8, 2.0, 0.5], todas(A["aleta"])),
    ]
    R.geo("fnaf1_bote_basura", geometria("geometry.fnaf1_bote_basura", 32, 32, [hueso("b", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(claves[v])}}} for v in range(3)]
    R.bloque("bote_basura", bloque("fnaf1:bote_basura", "Bote de Basura", "geometry.fnaf1_bote_basura",
                                   {"*": mat(claves[0])}, coll={"origin": [-4.2, 0, -4.2], "size": [8.4, 13, 8.4]},
                                   sel={"origin": [-4.2, 0, -4.2], "size": [8.4, 13.6, 8.4]},
                                   estados={"fnaf1:var": [0, 1, 2]}, perms=perms, seg=0.4))
    SONIDOS["fnaf1:bote_basura"] = "metal"


def estante_metal(R):
    A = Atlas(64, 64)
    poste = l_acero(4, 16, 5701, rgb=(96, 100, 104), bisel=False)
    for y in range(1, 16, 3):
        poste.pix(1, y, (30, 30, 32))
        poste.pix(2, y, (30, 30, 32))
    A.reg("poste", 0, 0, 4, 16, poste)
    A.reg("repisa", 4, 0, 16, 8, l_acero(16, 8, 5702, rgb=(110, 114, 118), oxido_n=2))
    botellas = [(70, 120, 220), (90, 200, 120), (240, 240, 236), (230, 200, 70)]
    for i, col in enumerate(botellas):
        b = l_plastico(4, 8, 5710 + i, col)
        b.rect(0, 3, 3, 5, (250, 250, 246))
        A.reg(f"bot{i}", 20 + i * 4, 0, 4, 8, b)
    A.reg("tapon", 36, 0, 4, 4, l_plastico(4, 4, 5715, (30, 30, 34)))
    A.reg("trapo", 40, 0, 8, 8, l_tela(8, 8, 5716, (170, 60, 60)))
    A.reg("papel", 48, 0, 8, 8, l_liso(8, 8, (244, 244, 240), 5717))
    A.reg("carton", 0, 16, 16, 16, l_carton(16, 16, 5718))
    A.reg("carton2", 16, 16, 16, 16, l_carton(16, 16, 5719, rgb=(142, 104, 66)))
    carrete = l_madera(8, 8, 5720, (130, 96, 60))
    carrete.elipse(3.5, 3.5, 2.6, 2.6, (40, 40, 44))
    A.reg("carrete", 32, 16, 8, 8, carrete)
    lata = l_cromo(8, 8, 5721)
    lata.rect(0, 2, 7, 5, (200, 60, 50))
    A.reg("lata", 40, 16, 8, 8, lata)
    frasco = l_plastico(8, 8, 5722, (190, 40, 36))
    frasco.rect(0, 0, 7, 1, (230, 230, 226))
    A.reg("frasco", 48, 16, 8, 8, frasco)
    harina = l_tela(8, 8, 5723, (238, 234, 222))
    harina.texto("H", 2, 2, (120, 100, 80))
    A.reg("harina", 56, 16, 8, 8, harina)
    clave = R.tex("estante_metal", A.imagen())
    marco = []
    for x in (-7.6, 6.6):
        for z in (0.2, 6.8):
            marco.append(C([x, 0, z], [1.0, 16, 1.0], todas(A["poste"])))
    for y in (0.8, 5.8, 10.8, 15.2):
        marco.append(C([-7.6, y, 0.2], [15.2, 0.6, 7.6], todas(A["repisa"])))

    def botella(x, y, z, i):
        return [C([x, y, z], [1.6, 3.0, 1.6], todas(A[f"bot{i}"])), C([x + 0.4, y + 3.0, z + 0.4], [0.8, 0.8, 0.8],
                                                                      todas(A["tapon"]))]
    v0 = list(marco)
    for i, x in enumerate((-6.0, -3.6, -1.2)):
        v0 += botella(x, 1.4, 2.0, i)
    v0 += [C([2.0, 1.4, 1.5], [4.4, 1.0, 3.6], todas(A["trapo"])), C([2.2, 2.4, 1.8], [4.0, 0.9, 3.2], todas(A["trapo"]))]
    for x in (-6.2, -3.8, -1.4, 1.0):
        v0.append(C([x, 6.4, 2.0], [2.2, 2.4, 2.2], todas(A["papel"])))
    v0 += botella(3.8, 6.4, 2.2, 3)
    v0 += [C([-6.0, 11.4, 1.0], [5.0, 3.4, 5.0], todas(A["carton"])), C([0.5, 11.4, 1.5], [4.4, 2.6, 4.4], todas(A["carton2"]))]
    v1 = list(marco)
    v1 += [C([-6.8, 1.4, 0.8], [6.0, 4.0, 6.2], todas(A["carton"])), C([0.4, 1.4, 1.2], [5.8, 3.2, 5.4], todas(A["carton2"])),
           C([-6.0, 6.4, 1.2], [3.2, 3.2, 2.4], todas(A["carrete"]), rot=[0, 90, 0], piv=[-4.4, 6.4, 2.4]),
           C([-1.6, 6.4, 1.0], [7.0, 3.0, 5.6], todas(A["carton"])),
           C([-6.6, 11.4, 1.4], [4.2, 3.0, 4.2], todas(A["carton2"])), C([-1.2, 11.4, 1.0], [6.4, 2.4, 5.0], todas(A["carton"]))]
    v2 = list(marco)
    for x in (-6.4, -4.2, -2.0, 0.2):
        v2.append(C([x, 1.4, 2.4], [1.8, 2.4, 1.8], todas(A["lata"])))
    v2 += [C([2.8, 1.4, 1.6], [3.6, 3.0, 3.6], todas(A["harina"]))]
    for x in (-6.2, -3.6, -1.0):
        v2.append(C([x, 6.4, 2.2], [2.0, 2.8, 2.0], todas(A["frasco"])))
    v2 += [C([1.8, 6.4, 1.0], [5.0, 3.4, 5.6], todas(A["carton"])),
           C([-6.4, 11.4, 1.2], [5.4, 2.8, 5.2], todas(A["harina"])), C([0.4, 11.4, 1.6], [5.6, 2.4, 4.8], todas(A["carton2"]))]
    for v, cub in enumerate((v0, v1, v2)):
        R.geo(f"fnaf1_estante_metal_{v}", geometria(f"geometry.fnaf1_estante_metal_{v}", 64, 64, [hueso("e", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:geometry": f"geometry.fnaf1_estante_metal_{v}"}} for v in (1, 2)]
    R.bloque("estante_metal", bloque("fnaf1:estante_metal", "Estante Metalico", "geometry.fnaf1_estante_metal_0",
                                     {"*": mat(clave)}, coll={"origin": [-7.6, 0, 0.2], "size": [15.2, 16, 7.6]},
                                     sel={"origin": [-7.6, 0, 0.2], "size": [15.2, 16, 7.6]},
                                     estados={"fnaf1:var": [0, 1, 2]}, perms=perms, seg=0.8))
    SONIDOS["fnaf1:estante_metal"] = "metal"


def panel_herramientas(R):
    A = Atlas(32, 32)
    tab = T.Lienzo(32, 28, (150, 112, 74))
    tab.mult(0.9 + 0.14 * T.fbm(32, 28, 5801, base=3, octavas=3))
    for y in range(1, 28, 3):
        for x in range(1, 32, 3):
            tab.pix(x, y, (70, 50, 34))
    tab.rect(4, 5, 4, 20, (120, 86, 56))
    tab.rect(12, 4, 13, 16, (120, 86, 56))
    tab.bisel(0, 0, 31, 27, 1.08, 0.76)
    A.reg("tablero", 0, 0, 32, 28, tab)
    A.reg("acero", 0, 28, 8, 4, l_cromo(8, 4, 5802))
    A.reg("rojo", 8, 28, 8, 4, l_plastico(8, 4, 5803, (200, 40, 40)))
    A.reg("amarillo", 16, 28, 8, 4, l_plastico(8, 4, 5804, (240, 196, 40)))
    A.reg("negro", 24, 28, 8, 4, l_plastico(8, 4, 5805, (30, 30, 32)))
    clave = R.tex("panel_herramientas", A.imagen())
    cub = [
        C([-7.6, 1.0, 7.2], [15.2, 13.0, 0.8], caras(n=A["tablero"], e=A["negro"], w=A["negro"], u=A["negro"], d=A["negro"])),
        C([-5.8, 4.0, 6.6], [0.8, 7.0, 0.6], todas(A["acero"])),
        C([-6.6, 10.6, 6.6], [2.4, 1.6, 0.6], todas(A["acero"])),
        C([-3.0, 7.0, 6.6], [0.5, 4.6, 0.5], todas(A["acero"])),
        C([-3.4, 3.4, 6.5], [1.3, 3.6, 0.8], todas(A["amarillo"])),
        C([0.4, 4.0, 6.6], [0.8, 6.6, 0.6], todas(A["rojo"])),
        C([-0.6, 10.4, 6.4], [2.8, 1.4, 1.0], todas(A["acero"])),
        C([3.4, 5.0, 6.6], [0.6, 5.0, 0.5], todas(A["rojo"]), rot=[0, 0, 10], piv=[3.7, 7.5, 6.8]),
        C([4.6, 5.0, 6.6], [0.6, 5.0, 0.5], todas(A["rojo"]), rot=[0, 0, -10], piv=[4.9, 7.5, 6.8]),
        C([3.6, 10.2, 6.5], [1.8, 1.4, 0.7], todas(A["acero"])),
    ]
    bloque_simple(R, "panel_herramientas", "Tablero de Herramientas",
                  geometria("geometry.fnaf1_panel_herramientas", 32, 32, [hueso("p", cub)]),
                  "geometry.fnaf1_panel_herramientas", {"*": mat(clave)}, sel=_pared([-7.6, 1, 6.4], [15.2, 13, 1.6]),
                  sonido="wood", seg=0.4)


def partes_robot(R):
    A = Atlas(32, 32)
    met = l_acero(16, 8, 5901, rgb=(70, 72, 76), oxido_n=2)
    met.manchas(5902, 3, (30, 28, 24), 0.35, radio=(1.5, 3))   # grasa
    A.reg("metal", 0, 0, 16, 8, met)
    servo = l_plastico(8, 8, 5903, (26, 26, 30))
    servo.rect(1, 2, 6, 4, (220, 200, 90))
    A.reg("servo", 16, 0, 8, 8, servo)
    A.reg("rojo", 24, 0, 4, 4, l_plastico(4, 4, 5904, (200, 40, 40), bisel=False))
    A.reg("azul", 28, 0, 4, 4, l_plastico(4, 4, 5905, (50, 90, 200), bisel=False))
    eng = T.Lienzo(8, 8, (0, 0, 0), a=0)
    for k in range(8):
        a = k * math.pi / 4
        eng.pix(3.5 + 3.3 * math.cos(a), 3.5 + 3.3 * math.sin(a), (150, 150, 140), a=255)
    eng.elipse(3.5, 3.5, 2.6, 2.6, (130, 130, 120), a=255)
    eng.elipse(3.5, 3.5, 0.9, 0.9, (40, 40, 40), a=255)
    A.reg("engrane", 0, 8, 8, 8, eng)
    clave = R.tex("partes_robot", A.imagen())
    cub = [
        C([-6.5, 0.2, -1.8], [6.4, 1.6, 1.6], todas(A["metal"]), rot=[0, 15, 0], piv=[-3.3, 1, -1]),
        C([-0.6, 0.0, -2.6], [2.4, 2.4, 2.4], todas(A["metal"])),
        C([1.4, 0.4, -2.2], [4.6, 1.4, 1.4], todas(A["metal"]), rot=[0, -30, 0], piv=[1.6, 1, -1.5]),
        C([-7.2, 0.2, -2.6], [1.0, 1.0, 2.4], todas(A["metal"])),
        C([-7.6, 0.2, -1.0], [1.4, 0.8, 0.6], todas(A["metal"])),
        C([-7.6, 0.2, -2.4], [1.4, 0.8, 0.6], todas(A["metal"])),
        C([2.4, 0.0, 2.0], [3.0, 2.4, 2.2], caras(n=A["servo"], s=A["servo"], e=A["servo"], w=A["servo"], u=A["servo"],
                                                 d=A["servo"])),
        C([0.6, 0.1, 3.0], [1.8, 0.4, 0.4], todas(A["rojo"])),
        C([0.2, 0.1, 3.6], [2.2, 0.4, 0.4], todas(A["azul"])),
        C([-5.0, 0.05, 2.0], [3.2, 0.4, 3.2], caras(u=[A["engrane"], "eng"], d=[A["engrane"], "eng"])),
        C([-2.4, 0.45, 3.4], [2.4, 0.4, 2.4], caras(u=[A["engrane"], "eng"], d=[A["engrane"], "eng"])),
    ]
    bloque_simple(R, "partes_robot", "Partes de Robot", geometria("geometry.fnaf1_partes_robot", 32, 32, [hueso("p", cub)]),
                  "geometry.fnaf1_partes_robot", {"*": mat(clave), "eng": mat(clave, "alpha_test")},
                  sel={"origin": [-7.6, 0, -3], "size": [14, 3, 7]}, sonido="metal", seg=0.3)


# ─────────────────────────────────────────────────────────────
# 8. COCINA: horno de pizza y refrigerador
# ─────────────────────────────────────────────────────────────

def cocina(R):
    A = Atlas(64, 64)
    acero = l_acero(16, 16, 6001, rgb=(150, 154, 158))
    A.reg("acero", 0, 0, 16, 16, acero)
    puerta = l_acero(32, 20, 6002, rgb=(146, 150, 154))
    puerta.rect(3, 3, 28, 13, (36, 22, 14))
    puerta.mezclar(4, 6, 27, 12, (230, 110, 30), 0.85)          # brasas detrás del vidrio
    puerta.mezclar(4, 9, 27, 12, (255, 170, 60), 0.7)
    puerta.bisel(3, 3, 28, 13, 0.7, 1.25)
    puerta.rect(4, 16, 27, 17, (40, 40, 44))                     # manija
    A.reg("puerta", 16, 0, 32, 20, puerta)
    panel = l_acero(8, 20, 6003, rgb=(60, 62, 66))
    for y in (4, 9, 14):
        panel.elipse(3.5, y, 1.6, 1.6, (200, 200, 196))
        panel.pix(3, y - 1, (30, 30, 30))
    A.reg("panel", 48, 0, 8, 20, panel)
    nevera = l_acero(16, 16, 6004, rgb=(186, 190, 194))
    nevera.rect(13, 3, 13, 12, (100, 104, 108))
    A.reg("nevera", 0, 20, 16, 16, nevera)
    nota = l_acero(16, 16, 6005, rgb=(186, 190, 194))
    nota.rect(13, 3, 13, 12, (100, 104, 108))
    nota.rect(3, 3, 8, 8, (246, 236, 150))                       # notita pegada con imán
    nota.linea(4, 5, 7, 5, (90, 90, 120))
    nota.linea(4, 7, 6, 7, (90, 90, 120))
    nota.pix(5, 3, (200, 50, 50))
    A.reg("nota", 16, 20, 16, 16, nota)
    rejilla = l_acero(16, 4, 6006, rgb=(60, 62, 66))
    for x in range(1, 16, 2):
        rejilla.rect(x, 1, x, 2, (24, 24, 26))
    A.reg("rejilla", 32, 20, 16, 4, rejilla)
    A.reg("manija", 48, 20, 8, 8, l_cromo(8, 8, 6007))
    clave = R.tex("cocina_v5", A.imagen())
    horno = [
        C([-7.4, 0, -6.0], [1.0, 5.2, 1.0], todas(A["acero"])),
        C([6.4, 0, -6.0], [1.0, 5.2, 1.0], todas(A["acero"])),
        C([-7.4, 0, 6.0], [1.0, 5.2, 1.0], todas(A["acero"])),
        C([6.4, 0, 6.0], [1.0, 5.2, 1.0], todas(A["acero"])),
        C([-7.4, 2.0, -6.0], [14.8, 0.6, 13.0], todas(A["acero"])),
        C([-7.6, 5.2, -6.4], [15.2, 9.8, 13.6], caras(n=A["puerta"], s=A["acero"], e=A["acero"], w=A["acero"],
                                                      u=A["acero"], d=A["acero"])),
        C([-7.6, 5.2, -6.6], [15.2, 9.8, 0.2], caras(n=[A["puerta"], "brasas"])),
        C([4.6, 5.6, -6.9], [2.6, 9.0, 0.3], caras(n=A["panel"])),
        C([-1.2, 15.0, 3.6], [2.4, 1.0, 2.4], todas(A["acero"])),
    ]
    R.geo("fnaf1_horno_pizza", geometria("geometry.fnaf1_horno_pizza", 64, 64, [hueso("h", horno)]))
    R.bloque("horno_pizza", bloque("fnaf1:horno_pizza", "Horno de Pizza", "geometry.fnaf1_horno_pizza",
                                   {"*": mat(clave), "brasas": mat(clave, fd=False, ao=False)}, luz=3,
                                   coll={"origin": [-7.6, 0, -6.6], "size": [15.2, 15, 13.8]},
                                   sel={"origin": [-7.6, 0, -6.6], "size": [15.2, 16, 13.8]}, seg=1.0))
    SONIDOS["fnaf1:horno_pizza"] = "metal"
    baja = [C([-7, 0, -6.0], [14, 16, 13], caras(n=A["nota"], s=A["acero"], e=A["acero"], w=A["acero"], d=A["acero"])),
            C([-7, 0, -6.2], [14, 1.6, 0.2], caras(n=A["rejilla"])),
            C([4.8, 6.0, -6.9], [0.8, 8.0, 0.9], todas(A["manija"]))]
    alta = [C([-7, 0, -6.0], [14, 14, 13], caras(n=A["nevera"], s=A["acero"], e=A["acero"], w=A["acero"], u=A["acero"])),
            C([-7, -0.1, -6.2], [14, 0.4, 0.3], todas(A["rejilla"])),
            C([4.8, 1.4, -6.9], [0.8, 8.0, 0.9], todas(A["manija"]))]
    R.geo("fnaf1_refrigerador_baja", geometria("geometry.fnaf1_refrigerador_baja", 64, 64, [hueso("r", baja)]))
    R.geo("fnaf1_refrigerador_alta", geometria("geometry.fnaf1_refrigerador_alta", 64, 64, [hueso("r", alta)]))
    perms = [{"condition": "q.block_state('fnaf1:pieza') == 1",
              "components": {"minecraft:geometry": "geometry.fnaf1_refrigerador_alta",
                             "minecraft:collision_box": {"origin": [-7, 0, -6.9], "size": [14, 14, 13.9]},
                             "minecraft:selection_box": {"origin": [-7, 0, -6.9], "size": [14, 14, 13.9]}}}]
    R.bloque("refrigerador", bloque("fnaf1:refrigerador", "Refrigerador", "geometry.fnaf1_refrigerador_baja",
                                    {"*": mat(clave)}, coll={"origin": [-7, 0, -6.9], "size": [14, 16, 13.9]},
                                    sel={"origin": [-7, 0, -6.9], "size": [14, 16, 13.9]},
                                    estados={"fnaf1:pieza": [0, 1]}, perms=perms, seg=1.0))
    SONIDOS["fnaf1:refrigerador"] = "metal"


# ─────────────────────────────────────────────────────────────
# 9. LÁMPARA DE TUBO DE TECHO (se prende/apaga con las luces del día/noche; base del parpadeo)
# ─────────────────────────────────────────────────────────────

def lampara_tubo(R):
    A = Atlas(32, 32)
    car = l_acero(16, 8, 6101, rgb=(196, 198, 194), bisel=True)
    car.manchas(6102, 3, (150, 140, 110), 0.3, radio=(1.5, 3))   # moscas y polvo
    A.reg("carcasa", 0, 0, 16, 8, car)
    A.reg("tapa", 16, 0, 8, 8, l_acero(8, 8, 6103, rgb=(170, 172, 168)))
    clave = R.tex("lampara_tubo", A.imagen())
    tubos = {}
    for enc in (0, 1):
        t = T.Lienzo(16, 4, (236, 246, 250) if enc else (128, 130, 126))
        if enc:
            t.rect(0, 1, 15, 2, (255, 255, 255))
        else:
            t.rect(0, 0, 1, 3, (70, 66, 60))          # puntas quemadas
            t.rect(14, 0, 15, 3, (70, 66, 60))
        tubos[enc] = R.tex(f"lampara_tubo_luz_{enc}", t.imagen())
    cub = [
        C([-7.0, 14.6, -2.6], [14.0, 1.4, 5.2], caras(u=A["carcasa"], n=A["carcasa"], s=A["carcasa"], e=A["tapa"],
                                                      w=A["tapa"], d=A["carcasa"])),
        C([-6.6, 13.6, -1.8], [13.2, 0.9, 0.9], todas([[0, 0, 32, 32], "tubo"])),
        C([-6.6, 13.6, 0.9], [13.2, 0.9, 0.9], todas([[0, 0, 32, 32], "tubo"])),
        C([-7.0, 13.4, -2.2], [0.6, 1.4, 4.4], todas(A["tapa"])),
        C([6.4, 13.4, -2.2], [0.6, 1.4, 4.4], todas(A["tapa"])),
    ]
    R.geo("fnaf1_lampara_tubo", geometria("geometry.fnaf1_lampara_tubo", 32, 32, [hueso("l", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:encendida') == {e}",
              "components": {"minecraft:material_instances": {
                  "*": mat(clave), "tubo": mat(tubos[e], fd=False if e else None, ao=False if e else None)}}} for e in (0, 1)]
    R.bloque("lampara_tubo", bloque("fnaf1:lampara_tubo", "Lampara de Tubo", "geometry.fnaf1_lampara_tubo",
                                    {"*": mat(clave), "tubo": mat(tubos[1], fd=False, ao=False)},
                                    sel={"origin": [-7, 13.4, -2.6], "size": [14, 2.6, 5.2]},
                                    estados={"fnaf1:encendida": [1, 0]}, perms=perms, seg=0.3))
    SONIDOS["fnaf1:lampara_tubo"] = "glass"


# ─────────────────────────────────────────────────────────────
# 10. SUPERFICIES CON DESGASTE (4 variantes) derivadas de las texturas actuales de la pizzería
# ─────────────────────────────────────────────────────────────

def _lienzo_png(nombre, lado=32):
    im = Image.open(os.path.join(TEX, nombre + ".png")).convert("RGBA")
    if im.width != lado:
        im = im.resize((lado, lado), Image.NEAREST)
    arr = np.asarray(im).astype(np.float64)
    t = T.Lienzo(lado, lado)
    t.c = arr[..., :3].copy()
    t.a = arr[..., 3].copy()
    return t


def _grieta(t, seed, x0, y0, pasos=14, fuerza=0.5):
    rng = np.random.default_rng(seed)
    x, y = x0, y0
    ang = rng.uniform(0, math.pi)
    for _ in range(pasos):
        ang += rng.normal(0, 0.55)
        nx, ny = x + math.cos(ang) * 1.6, y + math.sin(ang) * 1.6
        t.lineamul(x, y, nx, ny, fuerza)
        if rng.random() < 0.18:
            _grieta(t, seed + int(rng.integers(1, 999)), nx, ny, pasos=4, fuerza=0.65)
        x, y = nx, ny


def _escurrido(t, seed, n=4, color=(70, 58, 40), fuerza=0.35):
    """Manchas de agua que bajan desde arriba con línea de marea."""
    rng = np.random.default_rng(seed)
    for _ in range(n):
        x = rng.uniform(1, t.w - 2)
        largo = rng.uniform(t.h * 0.35, t.h * 0.95)
        ancho = rng.uniform(1.0, 2.6)
        for y in range(int(largo)):
            f = fuerza * (1 - y / largo) ** 0.6
            for dx in range(-int(ancho), int(ancho) + 1):
                t.pix(x + dx + math.sin(y * 0.4) * 0.6, y, color, t=f * (1 - abs(dx) / (ancho + 1)))
        t.pix(x, largo, (50, 40, 28), t=fuerza)


def _pelado(t, seed):
    rng = np.random.default_rng(seed)
    cx, cy = rng.uniform(8, 24), rng.uniform(8, 24)
    rx, ry = rng.uniform(3, 6), rng.uniform(2, 4.5)
    yy, xx = np.mgrid[0:t.h, 0:t.w]
    n = T.fbm(t.w, t.h, seed + 1, base=4, octavas=3)
    d = ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2 + (n - 0.5) * 0.9
    m = d < 1.0
    borde = (d >= 1.0) & (d < 1.35)
    t.c[m] = t.c[m] * 0.35 + np.array([176, 168, 150]) * 0.65     # yeso bajo la pintura
    t.c[borde] *= 0.62


def _crayon(t, seed):
    rng = np.random.default_rng(seed)
    for _ in range(2):
        col = [(230, 60, 60), (60, 110, 230), (240, 200, 40), (60, 190, 90)][int(rng.integers(0, 4))]
        x, y = rng.uniform(3, 20), rng.uniform(16, 26)
        for k in range(10):
            nx, ny = x + rng.uniform(0.8, 1.8), y + rng.uniform(-3, 3)
            t.linea(x, y, nx, ny, col, t=0.75)
            x, y = nx, min(t.h - 2, max(10, ny))


def superficies(R):
    out = {}

    def bloque_var(archivo, nombre, claves, sonido="stone"):
        perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
                  "components": {"minecraft:material_instances": {"*": mat(k)}}} for v, k in enumerate(claves)]
        R.bloque(archivo, bloque("fnaf1:" + archivo, nombre, "minecraft:geometry.full_block", {"*": mat(claves[0])},
                                 coll=True, damp=15, rotar=False, estados={"fnaf1:var": list(range(len(claves)))},
                                 perms=perms, categoria="construction", seg=1.5))
        SONIDOS["fnaf1:" + archivo] = sonido
        out[archivo] = claves

    # Piso de ajedrez: limpio, con rozones, con mancha pegajosa y con baldosa cuarteada
    pisos = []
    for v in range(4):
        t = _lienzo_png("piso_ajedrez")
        t.mult(0.96 + 0.08 * T.fbm(32, 32, 6200 + v, base=2, octavas=3))
        t.manchas(6210 + v, 2, (70, 64, 54), 0.12, radio=(3, 7))
        if v == 1:
            t.rayones(6220, 14, f=0.72, largo=(3, 9), angulo=0.3)
            t.manchas(6221, 3, (40, 36, 30), 0.18, radio=(1, 2.5))
        elif v == 2:
            t.manchas(6230, 1, (96, 70, 40), 0.55, radio=(6, 9))
            t.manchas(6231, 2, (60, 44, 26), 0.35, radio=(2, 4))
        elif v == 3:
            _grieta(t, 6240, 6, 9, pasos=16, fuerza=0.45)
            t.rect(26, 26, 31, 31, (58, 56, 54))                    # esquina despostillada
            t.bisel(26, 26, 31, 31, 0.7, 1.15)
        pisos.append(R.tex(f"piso_pizzeria_{v}", t.imagen()))
    bloque_var("piso_pizzeria", "Piso de Ajedrez Gastado", pisos)

    for archivo, base, nombre, baja in (("zocalo_gastado", "zocalo_pizzeria", "Zoclo Gastado", True),
                                        ("franja_gastada", "pared_pizzeria", "Muro con Franja Gastado", True),
                                        ("pared_gastada", "pared_oscura", "Muro Oscuro Gastado", False)):
        claves = []
        for v in range(4):
            t = _lienzo_png(base)
            t.mult(0.95 + 0.1 * T.fbm(32, 32, 6300 + v + len(archivo), base=2, octavas=3))
            if baja:   # suciedad que sube desde el piso
                g = np.clip((np.arange(32)[:, None] - 18) / 14.0, 0, 1) * 0.28 * (0.6 + 0.8 * T.fbm(32, 32, 6310 + v, base=3))
                t.mezclar(0, 0, 31, 31, (44, 38, 30), g)
            if v == 1:
                _escurrido(t, 6320 + len(archivo), n=3)
            elif v == 2:
                t.rayones(6330 + len(archivo), 10, f=0.75, largo=(2, 6), zona=(0, 12, 31, 31))
                if baja:
                    _crayon(t, 6335 + len(archivo))
            elif v == 3:
                _grieta(t, 6340 + len(archivo), 4, 4, pasos=12, fuerza=0.62)
            claves.append(R.tex(f"{archivo}_{v}", t.imagen()))
        bloque_var(archivo, nombre, claves)

    techos = []
    for v in range(4):
        t = _lienzo_png("techo_pizzeria")
        t.mult(0.95 + 0.1 * T.fbm(32, 32, 6400 + v, base=2, octavas=3))
        if v == 1:   # humedad muy leve (sin aros)
            t.mezclar(0, 0, 31, 31, (110, 96, 70), 0.10 * T.fbm(32, 32, 6410, base=2, octavas=3))
        elif v == 2:  # loseta faltante: hueco oscuro con un cable
            t.rect(6, 6, 25, 25, (14, 14, 16))
            t.linea(8, 24, 23, 9, (60, 30, 30))
            t.linea(9, 24, 24, 9, (40, 20, 20))
            t.bisel(5, 5, 26, 26, 0.6, 1.3)
        elif v == 3:  # rejilla de ventilación
            t.rect(8, 8, 23, 23, (150, 152, 150))
            for y in range(10, 22, 2):
                t.rect(9, y, 22, y, (40, 42, 44))
            t.bisel(8, 8, 23, 23, 1.15, 0.7)
            t.manchas(6430, 2, (50, 46, 40), 0.3, radio=(2, 4), zona=(8, 8, 23, 23))
        techos.append(R.tex(f"techo_gastado_{v}", t.imagen()))
    bloque_var("techo_gastado", "Techo de Losetas Gastado", techos)
    return out


# ─────────────────────────────────────────────────────────────

def construir(R):
    maquinitas(R)
    vitrina_premios(R)
    estante_peluches(R)
    maquina_chicles(R)
    gorro_fiesta(R)
    platos_fiesta(R)
    pastel(R)
    regalos(R)
    globos(R)
    bocinas(R)
    luces_escenario(R)
    letrero_salida(R)
    piso_mojado(R)
    pizarra_menu(R)
    bano(R)
    bote_basura(R)
    estante_metal(R)
    panel_herramientas(R)
    partes_robot(R)
    cocina(R)
    lampara_tubo(R)
    superficies(R)


def main():
    import fnaf1_oficina_v9 as OF
    R = Registro()
    construir(R)
    OF.SONIDO_BLOQUE.update(SONIDOS)
    OF.escribir(R)
    print(f"Decoración v5: {len(R.bp)} bloques | {len([k for k in R.rp if k.startswith('models/')])} geometrías | "
          f"{len(R.terrain)} texturas | {len(R.flip)} animadas")
    for ident, nombre in sorted(R.nombres.items()):
        print(f"   {ident:30s} {nombre}")
    if "--hoja" in sys.argv:
        hoja_prueba(sys.argv[sys.argv.index("--hoja") + 1])


def hoja_prueba(ruta):
    """Vista previa de cada bloque nuevo con el renderizador del mod."""
    import fnaf1_v9_preview as PV
    from PIL import ImageDraw
    rec = PV.Recursos()
    casos = [("fnaf1:maquinita", {"fnaf1:pieza": 0, "fnaf1:var": 0}, (0, 0, 0)),
             ("fnaf1:maquinita", {"fnaf1:pieza": 1, "fnaf1:var": 0}, (0, 1, 0)),
             ("fnaf1:maquinita", {"fnaf1:pieza": 0, "fnaf1:var": 2}, (2, 0, 0)),
             ("fnaf1:maquinita", {"fnaf1:pieza": 1, "fnaf1:var": 2}, (2, 1, 0))]
    piezas = {
        "maquinitas": casos,
        "vitrina + peluches": [("fnaf1:vitrina_premios", {}, (0, 0, 0)), ("fnaf1:vitrina_premios", {}, (1, 0, 0)),
                               ("fnaf1:estante_peluches", {"fnaf1:var": 0}, (0, 0, 2)),
                               ("fnaf1:estante_peluches", {"fnaf1:var": 1}, (0, 1, 2)),
                               ("fnaf1:maquina_chicles", {}, (2, 0, 1))],
        "fiesta": [("fnaf1:mesa_fiesta", {}, (0, 0, 0)), ("fnaf1:mesa_fiesta", {}, (1, 0, 0)),
                   ("fnaf1:mesa_fiesta", {}, (2, 0, 0)),
                   ("fnaf1:gorro_fiesta", {}, (0, 1, 0)), ("fnaf1:platos_fiesta", {}, (1, 1, 0)),
                   ("fnaf1:pastel", {}, (2, 1, 0)), ("fnaf1:regalos", {"fnaf1:var": 1}, (0, 0, 1)),
                   ("fnaf1:globos", {}, (2, 0, 1))],
        "escenario": [("fnaf1:bocina_escenario", {"fnaf1:pieza": 0}, (0, 0, 0)),
                      ("fnaf1:bocina_escenario", {"fnaf1:pieza": 1}, (0, 1, 0)),
                      ("fnaf1:luces_escenario", {"fnaf1:var": 0, "fnaf1:encendida": 1}, (1, 2, 0)),
                      ("fnaf1:luces_escenario", {"fnaf1:var": 1, "fnaf1:encendida": 0}, (2, 2, 0))],
        "letreros": [("fnaf1:letrero_salida", {"fnaf1:encendida": 1}, (0, 1, 0)),
                     ("fnaf1:letrero_piso_mojado", {}, (1, 0, 0)), ("fnaf1:pizarra_menu", {}, (2, 1, 0)),
                     ("fnaf1:bote_basura", {"fnaf1:var": 1}, (0, 0, 0))],
        "baño": [("fnaf1:inodoro", {}, (0, 0, 0)), ("fnaf1:lavabo", {}, (1, 0, 0)), ("fnaf1:espejo_bano", {}, (1, 1, 0)),
                 ("fnaf1:secador_manos", {}, (2, 1, 0))],
        "servicio": [("fnaf1:estante_metal", {"fnaf1:var": 0}, (0, 0, 0)), ("fnaf1:estante_metal", {"fnaf1:var": 1}, (1, 0, 0)),
                     ("fnaf1:estante_metal", {"fnaf1:var": 2}, (2, 0, 0)), ("fnaf1:panel_herramientas", {}, (0, 1, 0)),
                     ("fnaf1:mesa_fiesta", {}, (2, 0, 1)), ("fnaf1:partes_robot", {}, (2, 1, 1))],
        "cocina": [("fnaf1:horno_pizza", {}, (0, 0, 0)), ("fnaf1:refrigerador", {"fnaf1:pieza": 0}, (1, 0, 0)),
                   ("fnaf1:refrigerador", {"fnaf1:pieza": 1}, (1, 1, 0)), ("fnaf1:lampara_tubo", {"fnaf1:encendida": 1}, (0, 2, 0)),
                   ("fnaf1:lampara_tubo", {"fnaf1:encendida": 0}, (1, 2, 0))],
        "superficies": [("fnaf1:piso_pizzeria", {"fnaf1:var": v}, (v, 0, 0)) for v in range(4)]
                       + [("fnaf1:pared_gastada", {"fnaf1:var": v}, (v, 1, 1)) for v in range(4)]
                       + [("fnaf1:franja_gastada", {"fnaf1:var": v}, (v, 0, 1)) for v in range(4)],
    }
    tomas = []
    for titulo, lista in piezas.items():
        esc = PV.Escena(rec)
        for ident, st, (x, y, z) in lista:
            st = dict(st)
            st.setdefault("minecraft:cardinal_direction", "north")
            esc.poner((x, y, z), ident, st)
        xs = [p[2][0] for p in lista]
        ys = [p[2][1] for p in lista]
        cx = (min(xs) + max(xs) + 1) / 2
        cy = (min(ys) + max(ys) + 1) / 2
        ancho = max(max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
        d = 0.7 + ancho * 0.72
        cam = (cx - d * 0.45, cy + d * 0.38, 0.5 - d)
        dx, dy, dz = cx - cam[0], cy - cam[1], 0.6 - cam[2]
        yaw = math.degrees(math.atan2(-dx, dz))
        pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
        img = esc.render(cam, yaw, pitch, size=(420, 300), fov=50, luz=False, fondo=(90, 96, 110))
        ImageDraw.Draw(img).text((6, 4), titulo, fill=(255, 255, 255))
        tomas.append(img)
    hoja = Image.new("RGB", (420 * 3, 300 * ((len(tomas) + 2) // 3)), (20, 20, 24))
    for i, im in enumerate(tomas):
        hoja.paste(im, ((i % 3) * 420, (i // 3) * 300))
    hoja.save(ruta)
    print("hoja:", ruta)


if __name__ == "__main__":
    main()
