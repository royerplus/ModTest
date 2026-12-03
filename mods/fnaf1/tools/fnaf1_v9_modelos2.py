"""
Modelos 3D v9 (parte 2) — utilería de pared, techo industrial, escritorio menor, botones, póster,
teléfono, ventilador y puerta blindada. Conserva ids, estados y componentes custom existentes.
"""

import math
import numpy as np
from PIL import Image

import fnaf1_v9_tex as T
from fnaf1_v9_modelos import (
    Atlas, C, todas, caras, hueso, geometria, bloque, mat, LADOS, CARAS,
    l_acero, l_plastico, l_cromo, l_cuero, l_papel,
)


def _pared(o, s):
    return {"origin": [round(v, 3) for v in o], "size": [round(v, 3) for v in s]}


# ─────────────────────────────────────────────────────────────
# DIBUJOS INFANTILES GENÉRICOS (crayón, cinta, papeles inclinados) — 4 variantes
# ─────────────────────────────────────────────────────────────

def _hoja_dibujo(t, cx, cy, w, h, ang, seed, motivo):
    """Pinta una hoja rotada con un dibujo genérico de crayón (sol, casa, globos, flores, cohete...)."""
    rng = np.random.default_rng(seed)
    ca, sa = math.cos(ang), math.sin(ang)
    hoja = T.Lienzo(w, h, (234, 230, 214))
    hoja.mult(0.95 + 0.06 * T.fbm(w, h, seed, base=2, octavas=2))
    hoja.bisel(0, 0, w - 1, h - 1, 1.02, 0.84)

    def crayon(pts, col, grosor=1):
        for (a, b) in zip(pts, pts[1:]):
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) * 2 + 1
            for i in range(n + 1):
                f = i / n
                x = a[0] + (b[0] - a[0]) * f + rng.normal(0, 0.18)
                y = a[1] + (b[1] - a[1]) * f + rng.normal(0, 0.18)
                for gx in range(grosor):
                    if rng.random() < 0.9:
                        hoja.pix(x + gx * 0.6, y, col, t=0.9)

    if motivo == "sol_casa":
        crayon([(2, h - 3), (w - 3, h - 3)], (80, 160, 60), 2)
        hoja.elipse(4.5, 4.5, 2.6, 2.6, (240, 200, 40))
        for k in range(8):
            a = k * math.pi / 4
            crayon([(4.5 + math.cos(a) * 3.2, 4.5 + math.sin(a) * 3.2), (4.5 + math.cos(a) * 4.6, 4.5 + math.sin(a) * 4.6)], (240, 190, 40))
        crayon([(w - 11, h - 3), (w - 11, h - 9), (w - 4, h - 9), (w - 4, h - 3)], (180, 60, 50), 1)
        crayon([(w - 12, h - 9), (w - 7.5, h - 13), (w - 3, h - 9)], (150, 40, 40), 1)
        hoja.rect(w - 8, h - 6, w - 7, h - 4, (90, 60, 40))
    elif motivo == "globos":
        for (bx, by, col) in [(5, 5, (220, 50, 50)), (9, 4, (60, 110, 220)), (7, 8, (240, 190, 40))]:
            hoja.elipse(bx, by, 2.2, 2.7, col)
            crayon([(bx, by + 2.6), (8, h - 6)], (60, 60, 60))
        crayon([(6, h - 6), (6, h - 2)], (40, 40, 40))
        crayon([(10, h - 6), (10, h - 2)], (40, 40, 40))
        hoja.elipse(6, h - 7.5, 1.4, 1.4, (230, 180, 140))
        hoja.elipse(10, h - 7.5, 1.4, 1.4, (200, 150, 110))
    elif motivo == "flores":
        crayon([(1, h - 2), (w - 2, h - 2)], (70, 150, 60), 2)
        for k, col in enumerate([(220, 70, 120), (240, 180, 40), (120, 90, 220)]):
            x = 3 + k * (w - 6) / 2.0
            crayon([(x, h - 2), (x, h - 8)], (60, 140, 50))
            hoja.elipse(x, h - 9, 1.8, 1.8, col)
            hoja.pix(x, h - 9, (250, 230, 120))
        for k in range(5):
            crayon([(1 + k * 2.6, 3 + (k % 2)), (2.4 + k * 2.6, 2 + (k % 2))], (90, 170, 230))
    elif motivo == "cohete":
        crayon([(w / 2, 2), (w / 2 - 3, 7), (w / 2 - 3, h - 6), (w / 2 + 3, h - 6), (w / 2 + 3, 7), (w / 2, 2)], (90, 90, 200), 1)
        hoja.elipse(w / 2, 9, 1.4, 1.4, (120, 200, 240))
        crayon([(w / 2 - 2, h - 5), (w / 2, h - 2), (w / 2 + 2, h - 5)], (240, 120, 30), 2)
        for (sx, sy) in [(2, 3), (w - 3, 5), (3, h - 4), (w - 4, h - 7)]:
            hoja.pix(sx, sy, (230, 200, 40))
    elif motivo == "pizza":
        crayon([(3, 4), (w - 3, 4), (w / 2, h - 3), (3, 4)], (210, 150, 60), 2)
        for (px, py) in [(w / 2 - 2, 7), (w / 2 + 2, 8), (w / 2, 11)]:
            hoja.elipse(px, py, 1.2, 1.2, (190, 50, 40))
        hoja.texto("YUM", 2, h - 6, (200, 60, 60), t=0.8) if h > 14 else None
    else:  # familia
        for k, col in enumerate([(60, 60, 180), (200, 60, 60), (60, 150, 60)]):
            x = 3 + k * 4
            hoja.elipse(x, 5, 1.5, 1.5, (230, 190, 150))
            crayon([(x, 6.5), (x, h - 6)], col, 1)
            crayon([(x - 1.5, 9), (x + 1.5, 9)], col)
            crayon([(x, h - 6), (x - 1.2, h - 3)], (50, 50, 50))
            crayon([(x, h - 6), (x + 1.2, h - 3)], (50, 50, 50))
        crayon([(1, h - 2), (w - 2, h - 2)], (80, 160, 60), 2)

    # Pegar la hoja rotada en el lienzo destino (muestreo inverso, alfa duro)
    for y in range(t.h):
        for x in range(t.w):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            u = dx * ca + dy * sa + w / 2
            v = -dx * sa + dy * ca + h / 2
            if 0 <= u < w and 0 <= v < h:
                t.c[y, x] = hoja.c[int(v), int(u)]
                t.a[y, x] = 255
    # Cinta adhesiva arriba
    for k in range(-2, 3):
        tx = cx + (-(h / 2) + 0.5) * -sa + k * ca
        ty = cy + (-(h / 2) + 0.5) * ca + k * sa
        t.pix(tx, ty, (226, 214, 170), a=255)
        t.pix(tx, ty - 1, (210, 198, 156), a=255)


def dibujos_pared(R):
    variantes = [
        [(11, 13, 16, 20, -0.12, "sol_casa"), (24, 18, 12, 15, 0.10, "flores")],
        [(16, 15, 18, 22, 0.07, "familia")],
        [(10, 12, 13, 17, 0.15, "globos"), (23, 20, 13, 16, -0.09, "cohete")],
        [(16, 16, 20, 17, -0.05, "pizza")],
    ]
    claves = []
    for i, hojas in enumerate(variantes):
        t = T.Lienzo(32, 32, (0, 0, 0), a=0)
        for k, (cx, cy, w, h, ang, mot) in enumerate(hojas):
            _hoja_dibujo(t, cx, cy, w, h, ang, 8100 + i * 10 + k, mot)
        claves.append(R.tex(f"dibujos_pared_{i}", t.imagen()))
    cubos = [C([-8, 0, 7.85], [16, 16, 0], caras(n=(0, 0, 32, 32)))]
    R.geo("fnaf1_dibujos_pared", geometria("geometry.fnaf1_dibujos_pared", 32, 32, [hueso("papel", cubos, piv=(0, 8, 8))]))
    perms = [{"condition": f"q.block_state('fnaf1:var') == {i}",
              "components": {"minecraft:material_instances": {"*": mat(k, "alpha_test")}}} for i, k in enumerate(claves)]
    R.bloque("dibujos_pared", bloque(
        "fnaf1:dibujos_pared", "Dibujos Infantiles en la Pared", "geometry.fnaf1_dibujos_pared",
        {"*": mat(claves[0], "alpha_test")}, coll=False, sel=_pared([-8, 0, 7.4], [16, 16, 0.6]),
        estados={"fnaf1:var": [0, 1, 2, 3]}, perms=perms, seg=0.2))


# ─────────────────────────────────────────────────────────────
# TABLERO DE CORCHO (horario de turnos, notas, fotos genéricas, chinches)
# ─────────────────────────────────────────────────────────────

def tablero_corcho(R):
    t = T.Lienzo(64, 32, (150, 110, 70))
    t.mult(0.85 + 0.25 * T.fbm(64, 32, 8200, base=4, octavas=3))
    rng = np.random.default_rng(8201)
    for _ in range(260):
        t.pixmul(rng.integers(0, 64), rng.integers(0, 32), rng.uniform(0.75, 1.2))
    # Marco de aluminio
    t.rect(0, 0, 63, 1, (150, 154, 158)); t.rect(0, 30, 63, 31, (110, 114, 118))
    t.rect(0, 0, 1, 31, (140, 144, 148)); t.rect(62, 0, 63, 31, (110, 114, 118))
    # Horario de turnos (cuadrícula)
    hoja = l_papel(20, 22, 8202, lineas=False)
    for x in range(2, 19, 4):
        hoja.rect(x, 4, x, 20, (120, 120, 130))
    for y in range(4, 21, 3):
        hoja.rect(2, y, 18, y, (120, 120, 130))
    hoja.texto("TURNO", 2, 0, (40, 40, 60))
    for (x, y) in [(4, 6), (8, 9), (12, 12), (16, 15), (4, 18)]:
        hoja.rect(x, y, x + 1, y + 1, (190, 40, 40))
    t.pegar(hoja, 4, 5)
    # Memo con garabatos
    t.pegar(l_papel(14, 16, 8203, garabatos=5), 27, 4)
    # Notas adhesivas
    t.pegar(l_papel(8, 8, 8204, rgb=(240, 220, 90), lineas=False, garabatos=2, color_tinta=(60, 60, 60)), 43, 6)
    t.pegar(l_papel(8, 8, 8205, rgb=(236, 140, 170), lineas=False, garabatos=2, color_tinta=(60, 40, 60)), 46, 18)
    # Foto genérica (paisaje oscuro con borde blanco)
    foto = T.Lienzo(11, 9, (236, 236, 230))
    foto.rect(1, 1, 9, 7, (60, 90, 120))
    foto.rect(1, 5, 9, 7, (60, 100, 60))
    foto.elipse(7, 3, 1, 1, (240, 220, 140))
    t.pegar(foto, 28, 21)
    # Chinches
    for (x, y, col) in [(14, 5, (200, 40, 40)), (33, 4, (40, 90, 200)), (46, 6, (40, 160, 60)), (33, 21, (220, 200, 40)), (49, 18, (200, 40, 40))]:
        t.rect(x, y, x + 1, y + 1, col)
        t.pix(x, y, (255, 255, 255), t=0.5)
    clave = R.tex("tablero_corcho", t.imagen())
    cubos = [C([-12, 2, 7.0], [24, 12, 1.0], caras(n=(0, 0, 64, 32), e=(0, 0, 2, 32), w=(62, 0, 2, 32), u=(0, 0, 64, 2), d=(0, 30, 64, 2)))]
    R.geo("fnaf1_tablero_corcho", geometria("geometry.fnaf1_tablero_corcho", 64, 32, [hueso("tablero", cubos)]))
    R.bloque("tablero_corcho", bloque(
        "fnaf1:tablero_corcho", "Tablero de Corcho de Guardia", "geometry.fnaf1_tablero_corcho", {"*": mat(clave)},
        coll=False, sel=_pared([-8, 2, 7.0], [16, 12, 1.0]), seg=0.4))


# ─────────────────────────────────────────────────────────────
# EXTINTOR DE PARED
# ─────────────────────────────────────────────────────────────

def extintor(R):
    A = Atlas(32, 32)
    cil = T.Lienzo(16, 24, (170, 26, 24))
    perfil = [0.55, 0.75, 0.95, 1.15, 1.3, 1.2, 1.05, 0.9, 0.8, 0.72, 0.65, 0.58, 0.55, 0.52, 0.5, 0.48]
    for x in range(16):
        cil.mult(perfil[x], x, 0, x, 23)
    cil.ruido(3, 8301)
    cil.rect(3, 9, 12, 15, (230, 226, 210))   # etiqueta
    cil.rect(5, 11, 10, 11, (60, 60, 60))
    cil.rect(5, 13, 9, 13, (60, 60, 60))
    A.reg("cil", 0, 0, 16, 24, cil)
    A.reg("negro", 16, 0, 8, 8, l_plastico(8, 8, 8302, (24, 24, 26)))
    A.reg("metal", 24, 0, 8, 8, l_cromo(8, 8, 8303))
    A.reg("soporte", 16, 8, 16, 8, l_acero(16, 8, 8304, rgb=(60, 62, 66)))
    signo = T.Lienzo(16, 8, (180, 28, 26))
    for (x, y) in [(7, 1), (6, 2), (7, 2), (8, 2), (5, 3), (6, 3), (7, 3), (8, 3), (9, 3),
                   (5, 4), (6, 4), (8, 4), (9, 4), (5, 5), (6, 5), (7, 5), (8, 5), (9, 5), (6, 6), (7, 6), (8, 6)]:
        signo.pix(x, y, (250, 240, 230))   # ícono de llama
    signo.pix(7, 4, (250, 190, 60))
    signo.rect(11, 2, 13, 6, (250, 240, 230))  # silueta de extintor
    signo.pix(12, 1, (250, 240, 230))
    A.reg("signo", 0, 24, 16, 8, signo)
    clave = R.tex("extintor", A.imagen())
    cubos = [
        C([-2.0, -4.0, 2.4], [4, 13.5, 4], caras(n=A["cil"], s=A["cil"], e=A["cil"], w=A["cil"], u=A["negro"], d=A["negro"])),
        C([-1.2, 9.5, 3.2], [2.4, 1.2, 2.4], todas(A["metal"])),
        C([-2.2, 10.7, 3.6], [4.4, 0.7, 1.4], todas(A["negro"])),
        C([1.8, 2.0, 3.8], [0.8, 8.0, 0.8], todas(A["negro"])),
        C([-1.6, 5.5, 6.4], [3.2, 4.0, 1.6], todas(A["soporte"])),
        C([-3.0, 12.8, 7.6], [6.0, 3.0, 0.4], caras(n=A["signo"], e=A["signo"], w=A["signo"], u=A["signo"], d=A["signo"])),
    ]
    R.geo("fnaf1_extintor", geometria("geometry.fnaf1_extintor", 32, 32, [hueso("ext", cubos)]))
    R.bloque("extintor", bloque(
        "fnaf1:extintor", "Extintor de Pared", "geometry.fnaf1_extintor", {"*": mat(clave)},
        coll=False, sel=_pared([-3, 0, 2.4], [6, 16, 5.6]), seg=0.4))


# ─────────────────────────────────────────────────────────────
# ESCRITORIO MENOR: teclado, papeles+taza, vaso rayado con bolitas de papel
# ─────────────────────────────────────────────────────────────

def teclado_mesa(R):
    A = Atlas(32, 32)
    teclas = l_plastico(32, 14, 8401, (70, 70, 66), bisel=False)
    for fila in range(4):
        for col in range(14):
            x0 = 1 + col * 2 + (fila % 2)
            y0 = 1 + fila * 3
            if x0 + 1 < 31:
                teclas.rect(x0, y0, x0 + 1, y0 + 1, (168, 164, 150))
                teclas.pix(x0, y0, (196, 192, 178))
    teclas.rect(8, 13, 22, 13, (168, 164, 150))
    A.reg("teclas", 0, 0, 32, 14, teclas)
    A.reg("caso", 0, 14, 32, 8, l_plastico(32, 8, 8402, (58, 58, 55)))
    A.reg("cable", 0, 22, 4, 4, l_plastico(4, 4, 8403, (20, 20, 22), bisel=False))
    clave = R.tex("teclado_mesa", A.imagen())
    cubos = [
        C([-6.0, 0, -2.6], [12, 0.8, 5.2], caras(n=A["caso"], s=A["caso"], e=A["caso"], w=A["caso"], d=A["caso"], u=A["caso"])),
        C([-5.6, 0.8, -2.3], [11.2, 0.5, 4.6], caras(u=A["teclas"], n=A["caso"], s=A["caso"], e=A["caso"], w=A["caso"])),
        C([-0.3, 0.1, 2.6], [0.6, 0.5, 5.2], todas(A["cable"])),
    ]
    R.geo("fnaf1_teclado_mesa", geometria("geometry.fnaf1_teclado_mesa", 32, 32, [hueso("teclado", cubos)]))
    R.bloque("teclado_mesa", bloque(
        "fnaf1:teclado_mesa", "Teclado de Consola de Seguridad", "geometry.fnaf1_teclado_mesa", {"*": mat(clave)},
        coll=False, sel=_pared([-6, 0, -2.6], [12, 1.4, 5.2]), seg=0.3))


def papeles_mesa(R):
    A = Atlas(32, 32)
    A.reg("hoja", 0, 0, 16, 20, l_papel(16, 20, 8501, garabatos=6))
    A.reg("clip", 16, 0, 16, 20, l_plastico(16, 20, 8502, (120, 84, 50)))
    A.reg("notas", 0, 20, 12, 12, l_papel(12, 12, 8503, rgb=(236, 214, 92), lineas=True, garabatos=3, color_tinta=(70, 60, 40)))
    taza = T.Lienzo(12, 12, (226, 222, 212))
    taza.rect(0, 4, 11, 6, (150, 34, 36))
    taza.ruido(2, 8504)
    A.reg("taza", 12, 20, 12, 12, taza)
    cafe = T.Lienzo(8, 8, (52, 30, 18))
    cafe.ruido(3, 8505)
    A.reg("cafe", 24, 20, 8, 6, cafe)
    A.reg("pluma", 24, 26, 8, 2, l_plastico(8, 2, 8506, (30, 60, 150), bisel=False))
    A.reg("metal", 24, 28, 8, 4, l_cromo(8, 4, 8507))
    clave = R.tex("papeles_mesa", A.imagen())
    cubos = [
        C([-6.0, 0, -5.2], [7.0, 0.4, 9.6], caras(u=A["clip"], n=A["clip"], s=A["clip"], e=A["clip"], w=A["clip"]), rot=[0, 8, 0], piv=[-2.5, 0, 0]),
        C([-5.6, 0.4, -4.6], [6.2, 0.15, 8.4], caras(u=A["hoja"]), rot=[0, 8, 0], piv=[-2.5, 0, 0]),
        C([-4.0, 0.55, -5.0], [2.6, 0.5, 0.9], todas(A["metal"]), rot=[0, 8, 0], piv=[-2.5, 0, 0]),
        C([1.6, 0, 0.6], [4.8, 0.7, 4.8], caras(u=A["notas"], n=A["notas"], s=A["notas"], e=A["notas"], w=A["notas"]), rot=[0, -14, 0], piv=[4, 0, 3]),
        C([-1.6, 0.4, 3.0], [5.0, 0.45, 0.45], todas(A["pluma"]), rot=[0, -32, 0], piv=[1, 0, 3]),
        C([3.0, 0, -5.4], [3.2, 3.6, 3.2], caras(n=A["taza"], s=A["taza"], e=A["taza"], w=A["taza"], d=A["taza"])),
        C([3.3, 3.2, -5.1], [2.6, 0.2, 2.6], caras(u=A["cafe"])),
        C([6.2, 0.9, -4.3], [0.8, 1.8, 1.0], todas(A["taza"])),
    ]
    R.geo("fnaf1_papeles_mesa", geometria("geometry.fnaf1_papeles_mesa", 32, 32, [hueso("papeles", cubos)]))
    R.bloque("papeles_mesa", bloque(
        "fnaf1:papeles_mesa", "Papeles, Notas y Taza de Cafe", "geometry.fnaf1_papeles_mesa", {"*": mat(clave)},
        coll=False, sel=_pared([-6, 0, -6], [13, 4, 12]), seg=0.2))


def vaso_papeles(R):
    A = Atlas(64, 64)
    vaso = T.Lienzo(28, 24, (230, 226, 214))
    for x in range(28):
        if (x // 3) % 2 == 0:
            vaso.rect(x, 0, x, 23, (186, 34, 38))
    perfil = np.linspace(1.05, 0.8, 28)
    for x in range(28):
        vaso.mult(0.9 + 0.2 * abs(math.sin(x / 28 * math.pi * 2)), x, 0, x, 23)
    vaso.ruido(2, 8601)
    vaso.rect(0, 0, 27, 1, (240, 238, 230))
    A.reg("vaso", 0, 0, 28, 24, vaso)
    A.reg("tapa", 28, 0, 8, 8, l_plastico(8, 8, 8602, (236, 234, 228)))
    popote = T.Lienzo(4, 8, (240, 240, 236))
    for y in range(0, 8, 2):
        popote.rect(0, y, 3, y, (200, 40, 40))
    A.reg("popote", 36, 0, 4, 8, popote)
    A.reg("papel", 0, 24, 32, 24, l_papel(32, 24, 8603, garabatos=7))
    bola = T.Lienzo(16, 16, (222, 218, 202))
    bola.mult(0.75 + 0.35 * T.fbm(16, 16, 8604, base=4, octavas=2))
    rng = np.random.default_rng(8605)
    for _ in range(10):
        x, y = rng.integers(0, 14), rng.integers(0, 14)
        bola.linea(x, y, x + rng.integers(-3, 4), y + rng.integers(1, 4), (150, 146, 134), t=0.7)
    A.reg("bola", 32, 24, 16, 16, bola)
    A.reg("pluma", 48, 24, 16, 4, l_plastico(16, 4, 8606, (30, 40, 120), bisel=False))
    clave = R.tex("vaso_papeles", A.imagen())
    cubos = [
        C([-5.4, 0, -2.9], [3.6, 5.8, 3.6], caras(n=A["vaso"], s=A["vaso"], e=A["vaso"], w=A["vaso"], d=A["tapa"])),
        C([-5.6, 5.8, -3.1], [4.0, 0.5, 4.0], todas(A["tapa"])),
        C([-3.9, 6.0, -1.4], [0.55, 3.2, 0.55], todas(A["popote"]), rot=[10, 0, -14], piv=[-3.6, 6, -1.1]),
        C([-0.6, 0.05, -4.6], [6.6, 0.2, 5.4], caras(u=A["papel"], n=A["papel"], s=A["papel"], e=A["papel"], w=A["papel"]), rot=[0, 12, 0], piv=[2.7, 0, -1.9]),
        C([0.8, 0.25, -2.6], [5.0, 0.2, 4.0], caras(u=A["papel"], n=A["papel"], s=A["papel"], e=A["papel"], w=A["papel"]), rot=[0, -22, 0], piv=[3.3, 0, -0.6]),
        C([1.8, 0, 2.0], [2.3, 2.1, 2.3], todas(A["bola"]), rot=[12, 24, 8], piv=[3, 1, 3]),
        C([-2.4, 0, 3.2], [1.9, 1.8, 1.9], todas(A["bola"]), rot=[-10, 38, 14], piv=[-1.4, 1, 4.2]),
        C([4.6, 0, 0.4], [1.7, 1.6, 1.7], todas(A["bola"]), rot=[18, -22, 6], piv=[5.4, 0.8, 1.2]),
        C([-1.2, 0.25, 0.4], [4.6, 0.5, 0.5], todas(A["pluma"]), rot=[0, 35, 0], piv=[1, 0, 0.6]),
    ]
    R.geo("fnaf1_vaso_papeles", geometria("geometry.fnaf1_vaso_papeles", 64, 64, [hueso("mesa", cubos)]))
    R.bloque("vaso_papeles", bloque(
        "fnaf1:vaso_papeles", "Vaso Rayado y Bolitas de Papel", "geometry.fnaf1_vaso_papeles", {"*": mat(clave)},
        coll=False, sel=_pared([-6, 0, -5], [12.5, 7, 10]), seg=0.2))


def basura_oficina(R):
    A = Atlas(32, 32)
    malla = T.Lienzo(32, 16, (58, 60, 64), a=255)
    malla.ruido(3, 8701)
    for y in range(16):
        for x in range(32):
            if (x % 3 != 0) and (y % 3 != 0) and 1 < y < 15:
                malla.a[y, x] = 0
    malla.rect(0, 0, 31, 1, (90, 94, 98), a=255)
    malla.rect(0, 14, 31, 15, (70, 72, 76), a=255)
    A.reg("malla", 0, 0, 32, 16, malla)
    A.reg("aro", 0, 16, 16, 4, l_cromo(16, 4, 8702, vertical=False))
    A.reg("fondo", 0, 20, 16, 12, l_acero(16, 12, 8703, rgb=(40, 42, 44)))
    bola = T.Lienzo(16, 16, (220, 216, 200))
    bola.mult(0.72 + 0.38 * T.fbm(16, 16, 8704, base=4, octavas=2))
    A.reg("bola", 16, 16, 16, 16, bola)
    clave = R.tex("basura_oficina", A.imagen())
    cubos = [
        C([-3.6, 0, -3.6], [7.2, 8.2, 7.2], caras(n=A["malla"], s=A["malla"], e=A["malla"], w=A["malla"], d=A["fondo"])),
        C([-3.6, 0.1, -3.6], [7.2, 8.2, 7.2], caras(n=A["malla"], s=A["malla"], e=A["malla"], w=A["malla"])),
        C([-3.9, 8.0, -3.9], [7.8, 0.6, 7.8], caras(n=A["aro"], s=A["aro"], e=A["aro"], w=A["aro"])),
        C([-3.0, 0.2, -3.0], [6.0, 0.4, 6.0], caras(u=A["fondo"])),
        C([-2.2, 2.0, -2.0], [2.8, 2.6, 2.8], todas(A["bola"]), rot=[0, 20, 10], piv=[-0.8, 3.3, -0.6]),
        C([0.2, 4.4, -0.2], [2.6, 2.5, 2.6], todas(A["bola"]), rot=[15, -30, 0], piv=[1.5, 5.6, 1.1]),
        C([-1.6, 6.8, 0.6], [2.4, 2.3, 2.4], todas(A["bola"]), rot=[-12, 40, 18], piv=[-0.4, 7.9, 1.8]),
    ]
    R.geo("fnaf1_basura_oficina", geometria("geometry.fnaf1_basura_oficina", 32, 32, [hueso("bote", cubos)]))
    R.bloque("basura_oficina", bloque(
        "fnaf1:basura_oficina", "Bote de Basura de Malla", "geometry.fnaf1_basura_oficina", {"*": mat(clave, "alpha_test")},
        coll={"origin": [-3.6, 0, -3.6], "size": [7.2, 8.6, 7.2]}, sel=_pared([-3.9, 0, -3.9], [7.8, 9.6, 7.8]), seg=0.4))


# ─────────────────────────────────────────────────────────────
# PARED: altavoz, rejilla de ventilación, estante VHS, archivador + cafetera, tablero eléctrico, conductos
# ─────────────────────────────────────────────────────────────

def altavoz_pared(R):
    A = Atlas(32, 32)
    rej = l_plastico(32, 24, 8801, (46, 46, 48))
    rej.rect(2, 2, 29, 21, (30, 30, 32))
    for y in range(3, 21, 2):
        for x in range(3 + (y // 2) % 2, 29, 2):
            rej.pix(x, y, (12, 12, 13))
    rej.rect(25, 18, 26, 19, (200, 60, 40))
    A.reg("rejilla", 0, 0, 32, 24, rej)
    A.reg("caja", 0, 24, 16, 8, l_plastico(16, 8, 8802, (42, 42, 44)))
    A.reg("soporte", 16, 24, 16, 8, l_acero(16, 8, 8803, rgb=(70, 74, 78)))
    clave = R.tex("altavoz_pared", A.imagen())
    piv = [0, 7.2, 4.0]
    cubos = [
        C([-1.5, 5.0, 7.2], [3.0, 5.0, 0.8], todas(A["soporte"])),
        C([-0.8, 6.4, 5.6], [1.6, 1.6, 1.6], todas(A["soporte"])),
        C([-5.0, 3.4, 1.6], [10.0, 7.6, 4.0], caras(n=A["rejilla"], s=A["caja"], e=A["caja"], w=A["caja"], u=A["caja"], d=A["caja"]), rot=[-10, 0, 0], piv=piv),
    ]
    R.geo("fnaf1_altavoz_pared", geometria("geometry.fnaf1_altavoz_pared", 32, 32, [hueso("altavoz", cubos)]))
    R.bloque("altavoz_pared", bloque(
        "fnaf1:altavoz_pared", "Altavoz de Pared FNAF", "geometry.fnaf1_altavoz_pared", {"*": mat(clave)},
        coll=False, sel=_pared([-5, 3, 1.6], [10, 8, 6.4]), seg=0.4))


def ducto_ventilacion(R):
    A = Atlas(32, 32)
    A.reg("marco", 0, 0, 32, 6, l_acero(32, 6, 8901, rgb=(96, 100, 104)))
    A.reg("lama", 0, 6, 32, 4, l_acero(32, 4, 8902, rgb=(104, 108, 112), luz=1.3, sombra=0.55))
    fondo = T.Lienzo(32, 22, (14, 15, 16))
    fondo.manchas(8903, 4, (40, 38, 34), 0.5, radio=(2, 5))
    A.reg("fondo", 0, 10, 32, 22, fondo)
    clave = R.tex("ducto_ventilacion", A.imagen())
    cubos = [
        C([-6.4, 3.6, 7.5], [12.8, 9.2, 0.4], caras(n=A["fondo"])),
        C([-7.0, 12.4, 5.8], [14.0, 1.0, 2.2], todas(A["marco"])),
        C([-7.0, 3.0, 5.8], [14.0, 1.0, 2.2], todas(A["marco"])),
        C([-7.0, 4.0, 5.8], [1.0, 8.4, 2.2], todas(A["marco"])),
        C([6.0, 4.0, 5.8], [1.0, 8.4, 2.2], todas(A["marco"])),
    ]
    for k in range(5):
        y = 4.6 + k * 1.6
        cubos.append(C([-6.0, y, 6.2], [12.0, 0.45, 1.8], todas(A["lama"]), rot=[-35, 0, 0], piv=[0, y + 0.2, 7.1]))
    R.geo("fnaf1_ducto_ventilacion", geometria("geometry.fnaf1_ducto_ventilacion", 32, 32, [hueso("rejilla", cubos)]))
    R.bloque("ducto_ventilacion", bloque(
        "fnaf1:ducto_ventilacion", "Rejilla de Ventilacion FNAF", "geometry.fnaf1_ducto_ventilacion", {"*": mat(clave)},
        coll=False, sel=_pared([-7, 3, 5.8], [14, 10.4, 2.2]), seg=0.4))


def estante_oficina(R):
    A = Atlas(64, 64)
    poste = l_acero(4, 32, 9001, rgb=(78, 84, 90), bisel=False)
    for y in range(2, 32, 4):
        poste.rect(1, y, 2, y + 1, (20, 22, 24))
    A.reg("poste", 0, 0, 4, 32, poste)
    A.reg("repisa", 4, 0, 32, 6, l_acero(32, 6, 9002, rgb=(84, 90, 96)))
    vhs = T.Lienzo(28, 16, (24, 24, 26))
    for x in range(0, 28, 4):
        vhs.rect(x, 0, x, 15, (12, 12, 13))
        vhs.rect(x + 1, 3, x + 3, 11, (226, 220, 200))
        vhs.rect(x + 1, 5, x + 3, 5, (60, 60, 80))
        vhs.rect(x + 1, 8, x + 2, 8, (190, 40, 40) if x % 8 == 0 else (60, 60, 80))
    A.reg("vhs", 36, 0, 28, 16, vhs)
    A.reg("vhs_lado", 4, 6, 16, 8, l_plastico(16, 8, 9003, (26, 26, 28)))
    carton = T.Lienzo(32, 20, (164, 124, 78))
    carton.mult(0.9 + 0.16 * T.fbm(32, 20, 9004, base=2, octavas=3))
    carton.ruido(3, 9005)
    carton.rect(9, 6, 22, 12, (232, 226, 206))
    carton.texto("VHS", 11, 7, (40, 40, 60))
    carton.rect(0, 9, 31, 10, (196, 170, 120))
    carton.bisel(0, 0, 31, 19, 1.08, 0.8)
    A.reg("caja", 0, 32, 32, 20, carton)
    carp = T.Lienzo(32, 16, (0, 0, 0))
    cols = [(168, 44, 44), (48, 84, 148), (196, 156, 48), (60, 120, 70), (120, 60, 120), (168, 44, 44), (48, 84, 148), (30, 30, 34)]
    for i, c in enumerate(cols):
        carp.rect(i * 4, 0, i * 4 + 3, 15, c)
        carp.rect(i * 4 + 1, 4, i * 4 + 2, 6, (230, 226, 210))
        carp.mult(0.7, i * 4 + 3, 0, i * 4 + 3, 15)
    carp.ruido(3, 9006)
    A.reg("carpetas", 32, 16, 32, 16, carp)
    A.reg("caja_tapa", 32, 32, 32, 16, carton)
    clave = R.tex("estante_oficina", A.imagen())
    cubos = []
    for (x, z) in [(-7.6, -5.6), (6.4, -5.6), (-7.6, 4.4), (6.4, 4.4)]:
        cubos.append(C([x, 0, z], [1.2, 28.5, 1.2], todas(A["poste"])))
    for y in (0.6, 9.4, 18.2, 27.0):
        cubos.append(C([-7.6, y, -5.6], [15.2, 1.0, 11.2], todas(A["repisa"])))
    cubos += [
        C([-6.8, 1.6, -4.6], [7.0, 6.0, 9.0], caras(n=A["caja"], s=A["caja"], e=A["caja"], w=A["caja"], u=A["caja_tapa"])),
        C([0.8, 1.6, -4.2], [6.0, 4.8, 8.0], caras(n=A["vhs"], u=A["vhs_lado"], e=A["vhs_lado"], w=A["vhs_lado"], s=A["vhs_lado"])),
        C([-6.8, 10.4, -4.0], [8.0, 6.6, 8.0], caras(n=A["carpetas"], u=A["vhs_lado"], e=A["vhs_lado"], w=A["vhs_lado"], s=A["vhs_lado"])),
        C([2.0, 10.4, -3.8], [4.8, 4.8, 7.0], caras(n=A["vhs"], u=A["vhs_lado"], e=A["vhs_lado"], w=A["vhs_lado"], s=A["vhs_lado"])),
        C([-6.4, 19.2, -4.4], [6.2, 5.6, 8.6], caras(n=A["caja"], s=A["caja"], e=A["caja"], w=A["caja"], u=A["caja_tapa"])),
        C([0.6, 19.2, -3.5], [5.6, 1.6, 7.0], caras(n=A["vhs_lado"], u=A["vhs_lado"], e=A["vhs_lado"], w=A["vhs_lado"])),
        C([1.0, 20.8, -3.2], [5.0, 1.6, 6.6], caras(n=A["vhs_lado"], u=A["vhs_lado"], e=A["vhs_lado"], w=A["vhs_lado"]), rot=[0, 8, 0], piv=[3.5, 21, 0]),
    ]
    R.geo("fnaf1_estante_oficina", geometria("geometry.fnaf1_estante_oficina", 64, 64, [hueso("estante", cubos)]))
    R.bloque("estante_oficina", bloque(
        "fnaf1:estante_oficina", "Estanteria con Cintas VHS FNAF", "geometry.fnaf1_estante_oficina", {"*": mat(clave)},
        coll={"origin": [-7.6, 0, -5.6], "size": [15.2, 16, 11.2]}, sel={"origin": [-7.6, 0, -5.6], "size": [15.2, 16, 11.2]}, seg=0.8))


def archivador_oficina(R):
    A = Atlas(64, 64)
    frente = l_acero(32, 32, 9101, rgb=(94, 102, 98), luz=1.15, sombra=0.7)
    for y0 in (2, 17):
        frente.rect(2, y0, 29, y0 + 12, (100, 108, 104))
        frente.bisel(2, y0, 29, y0 + 12, 1.18, 0.62)
        frente.rect(11, y0 + 2, 20, y0 + 4, (226, 222, 206))
        frente.bisel(11, y0 + 2, 20, y0 + 4, 1.1, 0.7)
        frente.rect(9, y0 + 7, 22, y0 + 9, (168, 174, 182))
        frente.mult(0.55, 9, y0 + 9, 22, y0 + 9)
    frente.manchas(9102, 3, (70, 76, 72), 0.3, radio=(2, 4))
    A.reg("frente", 0, 0, 32, 32, frente)
    A.reg("lado", 32, 0, 32, 32, l_acero(32, 32, 9103, rgb=(88, 96, 92)))
    A.reg("cafetera", 0, 32, 24, 20, l_plastico(24, 20, 9104, (32, 32, 34)))
    jarra = T.Lienzo(12, 12, (70, 76, 80))
    jarra.rect(1, 5, 10, 11, (56, 32, 18))
    jarra.rect(1, 4, 10, 4, (90, 60, 40))
    jarra.linea(2, 1, 2, 10, (190, 200, 205), t=0.6)
    A.reg("jarra", 24, 32, 12, 12, jarra)
    taza = T.Lienzo(8, 8, (226, 222, 212))
    taza.rect(0, 3, 7, 4, (40, 80, 150))
    A.reg("taza", 36, 32, 8, 8, taza)
    A.reg("carpeta", 44, 32, 20, 12, l_papel(20, 12, 9105, rgb=(214, 186, 122), lineas=False))
    A.reg("luz", 24, 44, 4, 4, T.Lienzo(4, 4, (255, 60, 40)))
    clave = R.tex("archivador_oficina", A.imagen())
    cubos = [
        C([-7.0, 0, -6.0], [14.0, 16.0, 13.0], caras(n=A["frente"], s=A["lado"], e=A["lado"], w=A["lado"], u=A["lado"])),
        C([-6.2, 1.2, -7.3], [12.4, 6.0, 1.3], caras(n=(0, 17, 32, 13), e=A["lado"], w=A["lado"], u=A["lado"], d=A["lado"])),
        C([-6.2, 16.0, -4.6], [7.0, 0.8, 7.0], todas(A["cafetera"])),
        C([-6.2, 16.8, 0.0], [7.0, 8.4, 2.6], todas(A["cafetera"])),
        C([-6.2, 23.4, -3.6], [7.0, 1.8, 3.6], todas(A["cafetera"])),
        C([-5.4, 16.8, -3.8], [5.4, 4.6, 3.6], caras(n=A["jarra"], s=A["jarra"], e=A["jarra"], w=A["jarra"], u=A["cafetera"])),
        C([0.2, 18.0, -3.0], [1.0, 2.4, 1.0], todas(A["cafetera"])),
        C([-1.0, 17.0, -4.7], [0.8, 0.8, 0.2], todas(A["luz"])),
        C([2.6, 16.0, -3.2], [2.6, 3.0, 2.6], caras(n=A["taza"], s=A["taza"], e=A["taza"], w=A["taza"])),
        C([1.6, 16.0, 1.0], [5.0, 0.6, 6.0], todas(A["carpeta"]), rot=[0, 14, 0], piv=[4, 16, 4]),
    ]
    R.geo("fnaf1_archivador_oficina", geometria("geometry.fnaf1_archivador_oficina", 64, 64, [hueso("archivador", cubos)]))
    R.bloque("archivador_oficina", bloque(
        "fnaf1:archivador_oficina", "Archivador con Cafetera FNAF", "geometry.fnaf1_archivador_oficina", {"*": mat(clave)},
        coll={"origin": [-7, 0, -7.3], "size": [14, 16, 14.3]}, sel={"origin": [-7, 0, -7.3], "size": [14, 16, 14.3]}, seg=0.8))


def _frente_caja_electrica(led_on):
    t = l_acero(48, 56, 9201, rgb=(104, 108, 112), luz=1.22, sombra=0.62)
    t.bisel(3, 3, 44, 52, 0.8, 1.15)
    t.rect(1, 10, 2, 16, (60, 62, 66))           # bisagras
    t.rect(1, 38, 2, 44, (60, 62, 66))
    t.rect(42, 24, 45, 31, (40, 42, 44))           # cerrojo
    t.rect(43, 26, 44, 29, (170, 174, 180))
    # Ventana con interruptores
    t.rect(8, 8, 37, 30, (26, 27, 29))
    t.bisel(7, 7, 38, 31, 0.7, 1.2)
    for fila in range(2):
        for k in range(6):
            x = 10 + k * 4
            y = 11 + fila * 10
            t.rect(x, y, x + 2, y + 6, (16, 16, 18))
            pos = (k + fila) % 3 != 0
            t.rect(x, y + (1 if pos else 4), x + 2, y + (2 if pos else 5), (220, 220, 214))
    # Etiqueta de advertencia (triángulo con rayo)
    for y in range(36, 48):
        half = (y - 36) * 0.55
        t.rect(16 - half, y, 16 + half, y, (232, 190, 30))
    t.linea(16, 39, 14, 43, (20, 20, 20))
    t.linea(14, 43, 18, 43, (20, 20, 20))
    t.linea(18, 43, 16, 47, (20, 20, 20))
    # Placa de identificación + LEDs
    t.rect(25, 37, 38, 42, (230, 226, 210))
    t.texto("480V", 26, 38, (40, 40, 40))
    t.elipse(28, 47, 1.6, 1.6, (90, 255, 110) if True else (20, 60, 30))
    t.elipse(34, 47, 1.6, 1.6, (255, 50, 40) if led_on else (70, 20, 18))
    T.oxido(t, 9202, n=4, zona=(0, 46, 47, 55), fuerza=0.35)
    return t


def caja_electrica(R):
    cuadros = []
    for led in (True, False):
        A = Atlas(64, 64)
        A.reg("frente", 0, 0, 48, 56, _frente_caja_electrica(led))
        A.reg("lado", 48, 0, 16, 56, l_acero(16, 56, 9203, rgb=(96, 100, 104)))
        A.reg("arriba", 0, 56, 48, 8, l_acero(48, 8, 9204, rgb=(98, 102, 106)))
        A.reg("tubo", 48, 56, 16, 8, l_cromo(16, 8, 9205))
        cuadros.append(A)
    img = Image.new("RGBA", (64, 128))
    img.paste(cuadros[0].imagen(), (0, 0))
    img.paste(cuadros[1].imagen(), (0, 64))
    clave = R.tex("caja_electrica", img, flip={"ticks_per_frame": 12, "blend_frames": False})
    A = cuadros[0]
    cubos = [
        C([-6, 1, 4], [12, 14, 4], caras(n=A["frente"], s=A["lado"], e=A["lado"], w=A["lado"], u=A["arriba"], d=A["arriba"])),
        C([-4.4, 15, 4.8], [1.8, 1.0, 1.8], todas(A["tubo"])),
        C([2.6, 15, 4.8], [1.8, 1.0, 1.8], todas(A["tubo"])),
    ]
    R.geo("fnaf1_caja_electrica", geometria("geometry.fnaf1_caja_electrica", 64, 64, [hueso("caja", cubos, piv=(0, 8, 6))]))
    R.bloque("caja_electrica", bloque(
        "fnaf1:caja_electrica", "Tablero Electrico FNAF", "geometry.fnaf1_caja_electrica", {"*": mat(clave)},
        coll=False, sel=_pared([-6, 1, 4], [12, 15, 4]), seg=0.8))   # sin emisión: también va en pasillos oscuros


def cables_pared(R):
    A = Atlas(32, 32)
    tubo = l_cromo(8, 32, 9301)
    tubo.mult(0.78)
    A.reg("tubo", 0, 0, 8, 32, tubo)
    A.reg("abraz", 8, 0, 8, 8, l_acero(8, 8, 9302, rgb=(120, 124, 128)))
    A.reg("rojo", 16, 0, 4, 32, l_plastico(4, 32, 9303, (150, 30, 30), bisel=False))
    A.reg("negro", 20, 0, 4, 32, l_plastico(4, 32, 9304, (24, 24, 26), bisel=False))
    caja = l_acero(8, 16, 9305, rgb=(100, 104, 108))
    caja.tornillo(1, 1, (150, 150, 154)); caja.tornillo(6, 14, (150, 150, 154))
    A.reg("caja", 24, 0, 8, 16, caja)
    A.reg("amarillo", 8, 8, 8, 24, l_plastico(8, 24, 9306, (200, 170, 40), bisel=False))
    clave = R.tex("cables_pared", A.imagen())
    base = [
        C([-4.8, 0, 5.6], [2.2, 16, 2.2], caras(n=A["tubo"], e=A["tubo"], w=A["tubo"])),
        C([1.6, 0, 6.0], [1.6, 16, 1.6], caras(n=A["tubo"], e=A["tubo"], w=A["tubo"])),
        C([-1.4, 0, 6.8], [0.8, 16, 0.8], caras(n=A["rojo"], e=A["rojo"], w=A["rojo"])),
        C([-0.3, 0, 6.9], [0.7, 16, 0.7], caras(n=A["negro"], e=A["negro"], w=A["negro"])),
        C([4.4, 0, 6.9], [0.7, 16, 0.7], caras(n=A["amarillo"], e=A["amarillo"], w=A["amarillo"])),
        C([-5.2, 3.0, 5.2], [3.0, 1.0, 2.8], todas(A["abraz"])),
        C([1.2, 11.0, 5.6], [2.4, 1.0, 2.4], todas(A["abraz"])),
    ]
    caja_cub = [C([-3.6, 6.0, 4.4], [7.2, 5.0, 3.6], caras(n=A["caja"], e=A["caja"], w=A["caja"], u=A["caja"], d=A["caja"]))]
    R.geo("fnaf1_cables_pared", geometria("geometry.fnaf1_cables_pared", 32, 32, [
        hueso("tubos", base, piv=(0, 8, 8)), hueso("caja", caja_cub, piv=(0, 8, 8))]))
    perms = [
        {"condition": "q.block_state('fnaf1:tipo') == 0", "components": {"minecraft:geometry": {"identifier": "geometry.fnaf1_cables_pared", "bone_visibility": {"caja": False}}}},
        {"condition": "q.block_state('fnaf1:tipo') == 1", "components": {"minecraft:geometry": {"identifier": "geometry.fnaf1_cables_pared", "bone_visibility": {"caja": True}}}},
    ]
    R.bloque("cables_pared", bloque(
        "fnaf1:cables_pared", "Conductos y Cables de Pared FNAF",
        {"identifier": "geometry.fnaf1_cables_pared", "bone_visibility": {"caja": False}}, {"*": mat(clave)},
        coll=False, sel=_pared([-5.2, 0, 4.4], [10.4, 16, 3.6]), estados={"fnaf1:tipo": [0, 1]}, perms=perms, seg=0.3))


# ─────────────────────────────────────────────────────────────
# TECHO INDUSTRIAL: cables colgantes, vigas I, tuberías, charola de cables, esquinas con tubería
# ─────────────────────────────────────────────────────────────

def cables_techo(R):
    t = T.Lienzo(32, 32, (0, 0, 0), a=0)
    cables = [((2, 0), (16, 22), (30, 0), (26, 26, 28)), ((5, 0), (13, 15), (21, 0), (70, 72, 76)),
              ((9, 0), (20, 27), (31, 3), (140, 34, 30))]
    for (p0, p1, p2, col) in cables:
        for i in range(81):
            s = i / 80
            x = (1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0]
            y = (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]
            t.pix(x, y, col, a=255)
            t.pix(x + 0.6, y, np.array(col) * 1.35, a=255)
    t.rect(14, 18, 17, 21, (220, 180, 40), a=255)        # cinta aislante
    clave = R.tex("cables_techo", t.imagen())
    A = Atlas(32, 32)
    A.reg("caja", 0, 0, 16, 16, l_acero(16, 16, 9401, rgb=(92, 96, 100)))
    clave_caja = R.tex("caja_empalme", A.imagen())
    cubos = [
        C([-8, 0, -0.1], [16, 16, 0.2], caras(n=[(0, 0, 32, 32), "cable"], s=[(0, 0, 32, 32), "cable"]), rot=[0, 35, 0], piv=[0, 16, 0]),
        C([-8, 0, -0.1], [16, 16, 0.2], caras(n=[(0, 0, 32, 32), "cable"], s=[(0, 0, 32, 32), "cable"]), rot=[0, -55, 0], piv=[0, 16, 0]),
        C([-2.6, 13.4, -2.6], [5.2, 2.6, 5.2], todas((0, 0, 16, 16))),
    ]
    R.geo("fnaf1_cables_techo", geometria("geometry.fnaf1_cables_techo", 32, 32, [hueso("cables", cubos, piv=(0, 16, 0))]))
    R.bloque("cables_techo", bloque(
        "fnaf1:cables_techo", "Cables Colgantes de Techo FNAF", "geometry.fnaf1_cables_techo",
        {"*": mat(clave_caja), "cable": mat(clave, "alpha_test")}, coll=False,
        sel={"origin": [-3, 4, -3], "size": [6, 12, 6]}, rotar=False, seg=0.3))


def _tubo_tex(w, h, rgb, seed, horizontal=True):
    t = T.Lienzo(w, h, rgb)
    perfil = [0.55, 0.8, 1.15, 1.35, 1.15, 0.95, 0.8, 0.65]
    if horizontal:
        for y in range(h):
            t.mult(perfil[int(y * len(perfil) / h)], 0, y, w - 1, y)
    else:
        for x in range(w):
            t.mult(perfil[int(x * len(perfil) / w)], x, 0, x, h - 1)
    t.ruido(2.5, seed)
    return t


def tuberias(R):
    """Vigas I, tuberías de techo (recta / válvula / collarín con goteo), charola de cables y tubería de esquina."""
    A = Atlas(64, 64)
    viga = l_acero(32, 16, 9501, rgb=(62, 70, 66), luz=1.2, sombra=0.65)
    for x in range(2, 32, 8):
        viga.remache(x, 3)
        viga.remache(x, 12)
    T.oxido(viga, 9502, n=4, fuerza=0.35)
    A.reg("viga", 0, 0, 32, 16, viga)
    A.reg("viga_lado", 0, 16, 32, 8, l_acero(32, 8, 9503, rgb=(58, 66, 62)))
    A.reg("placa", 32, 16, 16, 8, l_acero(16, 8, 9504, rgb=(70, 78, 74), remaches=((2, 2), (12, 2), (2, 5), (12, 5))))
    A.reg("tubo_a", 32, 0, 32, 8, _tubo_tex(32, 8, (72, 86, 98), 9505))
    A.reg("tubo_b", 32, 8, 32, 8, _tubo_tex(32, 8, (110, 46, 40), 9506))
    brida = l_acero(16, 8, 9507, rgb=(96, 100, 104))
    T.oxido(brida, 9508, n=6, fuerza=0.6)
    A.reg("brida", 48, 16, 16, 8, brida)
    A.reg("varilla", 0, 24, 4, 16, l_cromo(4, 16, 9509))
    valv = T.Lienzo(16, 16, (0, 0, 0), a=0)
    for ang in np.linspace(0, 2 * math.pi, 64):
        valv.pix(7.5 + math.cos(ang) * 6.5, 7.5 + math.sin(ang) * 6.5, (180, 30, 30), a=255)
        valv.pix(7.5 + math.cos(ang) * 5.8, 7.5 + math.sin(ang) * 5.8, (140, 24, 24), a=255)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        valv.linea(7.5, 7.5, 7.5 + math.cos(a) * 6, 7.5 + math.sin(a) * 6, (160, 28, 28), a=255)
    valv.elipse(7.5, 7.5, 1.6, 1.6, (120, 124, 128), a=255)
    A.reg("valvula", 4, 24, 16, 16, valv)
    A.reg("riel", 20, 24, 16, 4, l_acero(16, 4, 9510, rgb=(120, 124, 128)))
    A.reg("peldano", 20, 28, 16, 4, l_acero(16, 4, 9511, rgb=(110, 114, 118)))
    cab = T.Lienzo(32, 12, (0, 0, 0))
    cols = [(24, 24, 26), (130, 30, 30), (40, 70, 140), (24, 24, 26), (180, 160, 40), (60, 60, 64), (24, 24, 26), (30, 110, 60)]
    for i, c in enumerate(cols):
        cab.rect(0, i * 1.5, 31, i * 1.5 + 1, c)
    cab.ruido(3, 9512)
    for x in range(4, 32, 8):
        cab.rect(x, 0, x, 11, (210, 210, 200))   # cinchos
    A.reg("cables", 0, 40, 32, 12, cab)
    A.reg("esquina_a", 36, 24, 8, 32, _tubo_tex(8, 32, (84, 88, 92), 9513, horizontal=False))
    A.reg("abraz", 44, 24, 8, 8, l_acero(8, 8, 9514, rgb=(124, 128, 132)))
    clave = R.tex("tuberias_techo", A.imagen())

    def pares_tubo_z():
        return [
            C([-3.8, 4.8, -8], [2.6, 2.6, 16], caras(e=A["tubo_a"], w=A["tubo_a"], u=A["tubo_a"], d=A["tubo_a"])),
            C([1.2, 4.8, -8], [2.6, 2.6, 16], caras(e=A["tubo_a"], w=A["tubo_a"], u=A["tubo_a"], d=A["tubo_a"])),
        ]

    def colgadores_z():
        return [
            C([-2.7, 7.4, -0.4], [0.45, 8.6, 0.8], todas(A["varilla"])),
            C([2.3, 7.4, -0.4], [0.45, 8.6, 0.8], todas(A["varilla"])),
            C([-4.3, 4.3, -0.6], [8.6, 0.5, 1.2], todas(A["varilla"])),
        ]

    # ── Tubería de techo (a lo largo de Z) ──
    huesos = [hueso("tubos", pares_tubo_z() + colgadores_z()),
              hueso("valvula", [C([-2.7, 7.4, 3.0], [0.4, 1.6, 0.4], todas(A["varilla"])),
                                C([-4.1, 9.0, 1.6], [3.2, 0, 3.2], caras(u=A["valvula"], d=A["valvula"]))]),
              hueso("goteo", [C([-4.4, 4.2, -1.0], [3.8, 3.8, 2.0], todas(A["brida"])),
                              C([0.6, 4.2, -1.0], [3.8, 3.8, 2.0], todas(A["brida"])),
                              C([-3.0, 3.4, -1.2], [6.0, 1.0, 2.4], todas(A["brida"]))])]
    R.geo("fnaf1_tuberia_techo", geometria("geometry.fnaf1_tuberia_techo", 64, 64, huesos))
    perms = []
    for tipo, vis in enumerate([{"valvula": False, "goteo": False}, {"valvula": True, "goteo": False}, {"valvula": False, "goteo": True}]):
        perms.append({"condition": f"q.block_state('fnaf1:tipo') == {tipo}",
                      "components": {"minecraft:geometry": {"identifier": "geometry.fnaf1_tuberia_techo", "bone_visibility": vis}}})
    R.bloque("tuberia_techo", bloque(
        "fnaf1:tuberia_techo", "Tuberia de Techo Industrial",
        {"identifier": "geometry.fnaf1_tuberia_techo", "bone_visibility": {"valvula": False, "goteo": False}},
        {"*": mat(clave, "alpha_test")}, coll=False, sel={"origin": [-4.4, 3.4, -8], "size": [8.8, 12.6, 16]},
        estados={"fnaf1:tipo": [0, 1, 2]}, perms=perms, seg=0.6))

    # ── Viga I (a lo largo de Z) con cruce opcional de tubería o charola por debajo (a lo largo de X) ──
    viga_cub = [
        C([-4.0, 14.8, -8], [8, 1.2, 16], caras(u=A["viga_lado"], d=A["viga_lado"], e=A["viga_lado"], w=A["viga_lado"])),
        C([-0.7, 9.8, -8], [1.4, 5.0, 16], caras(e=A["viga"], w=A["viga"])),
        C([-4.0, 8.6, -8], [8, 1.2, 16], caras(u=A["viga_lado"], d=A["viga_lado"], e=A["viga_lado"], w=A["viga_lado"])),
        C([-1.5, 10.0, -2.0], [0.8, 4.6, 4.0], caras(w=A["placa"], n=A["placa"], s=A["placa"])),
        C([0.7, 10.0, -2.0], [0.8, 4.6, 4.0], caras(e=A["placa"], n=A["placa"], s=A["placa"])),
    ]
    cruce_tubo = [
        C([-8, 4.8, -3.8], [16, 2.6, 2.6], caras(n=A["tubo_a"], s=A["tubo_a"], u=A["tubo_a"], d=A["tubo_a"])),
        C([-8, 4.8, 1.2], [16, 2.6, 2.6], caras(n=A["tubo_a"], s=A["tubo_a"], u=A["tubo_a"], d=A["tubo_a"])),
        C([-0.4, 4.3, -4.3], [0.8, 4.3, 8.6], todas(A["varilla"])),
    ]
    cruce_charola = [
        C([-8, 5.5, -4.2], [16, 1.8, 0.6], todas(A["riel"])),
        C([-8, 5.5, 3.6], [16, 1.8, 0.6], todas(A["riel"])),
        C([-8, 6.0, -3.4], [16, 1.4, 6.8], caras(u=A["cables"], n=A["cables"], s=A["cables"])),
        C([-0.4, 5.0, -4.2], [0.8, 0.5, 8.4], todas(A["peldano"])),
    ]
    R.geo("fnaf1_viga_techo", geometria("geometry.fnaf1_viga_techo", 64, 64, [
        hueso("viga", viga_cub), hueso("cruce_tubo", cruce_tubo), hueso("cruce_charola", cruce_charola)]))
    perms = []
    for cruce, vis in enumerate([{"cruce_tubo": False, "cruce_charola": False}, {"cruce_tubo": True, "cruce_charola": False},
                                 {"cruce_tubo": False, "cruce_charola": True}]):
        perms.append({"condition": f"q.block_state('fnaf1:cruce') == {cruce}",
                      "components": {"minecraft:geometry": {"identifier": "geometry.fnaf1_viga_techo", "bone_visibility": vis}}})
    R.bloque("viga_techo", bloque(
        "fnaf1:viga_techo", "Viga I de Acero",
        {"identifier": "geometry.fnaf1_viga_techo", "bone_visibility": {"cruce_tubo": False, "cruce_charola": False}},
        {"*": mat(clave)}, coll=False, sel={"origin": [-4, 8.6, -8], "size": [8, 7.4, 16]},
        estados={"fnaf1:cruce": [0, 1, 2]}, perms=perms, seg=1.0))

    # ── Charola de cables tipo escalera (a lo largo de Z) ──
    char = [
        C([-4.2, 5.5, -8], [0.6, 1.8, 16], todas(A["riel"])),
        C([3.6, 5.5, -8], [0.6, 1.8, 16], todas(A["riel"])),
        C([-3.4, 6.0, -8], [6.8, 1.4, 16], caras(u=A["cables"], e=A["cables"], w=A["cables"])),
        C([-4.2, 7.3, -0.4], [0.4, 8.7, 0.8], todas(A["varilla"])),
        C([3.8, 7.3, -0.4], [0.4, 8.7, 0.8], todas(A["varilla"])),
    ]
    for z in (-6.0, -2.0, 2.0, 6.0):
        char.append(C([-4.2, 5.0, z - 0.4], [8.4, 0.5, 0.8], todas(A["peldano"])))
    R.geo("fnaf1_bandeja_cables", geometria("geometry.fnaf1_bandeja_cables", 64, 64, [hueso("charola", char)]))
    R.bloque("bandeja_cables", bloque(
        "fnaf1:bandeja_cables", "Charola de Cables de Techo", "geometry.fnaf1_bandeja_cables", {"*": mat(clave)},
        coll=False, sel={"origin": [-4.2, 5, -8], "size": [8.4, 11, 16]}, seg=0.5))

    # ── Tubería vertical de esquina (dos tubos simétricos contra la pared trasera) ──
    esq = []
    for x in (-7.2, 4.6):
        esq.append(C([x, 0, 5.0], [2.6, 16, 2.6], caras(n=A["esquina_a"], e=A["esquina_a"], w=A["esquina_a"])))
        esq.append(C([x - 0.4, 7.0, 4.6], [3.4, 1.2, 3.4], todas(A["abraz"])))
    R.geo("fnaf1_columna_esquina", geometria("geometry.fnaf1_columna_esquina", 64, 64, [hueso("tubos", esq)]))
    R.bloque("columna_esquina", bloque(
        "fnaf1:columna_esquina", "Tuberia Vertical de Esquina", "geometry.fnaf1_columna_esquina", {"*": mat(clave)},
        coll=False, sel={"origin": [-7.6, 0, 4.6], "size": [15.2, 16, 3.4]}, seg=0.6))


# ─────────────────────────────────────────────────────────────
# PUERTAS Y VENTANAS: carcasa del motor de la puerta (baliza ámbar), repisa y dintel de ventana
# ─────────────────────────────────────────────────────────────

def puertas_ventanas(R):
    A = Atlas(64, 32)
    frente = l_acero(32, 14, 9601, rgb=(70, 76, 82), luz=1.2, sombra=0.62)
    amarillo, negro = np.array([206, 160, 38]), np.array([28, 28, 30])
    for y in range(8, 13):
        for x in range(2, 30):
            frente.c[y, x] = amarillo if ((x + y) // 3) % 2 == 0 else negro
    frente.texto("MOTOR", 2, 2, (200, 204, 210))
    frente.remache(28, 3)
    T.oxido(frente, 9602, n=3, zona=(0, 10, 31, 13), fuerza=0.4)
    A.reg("frente", 0, 0, 32, 14, frente)
    A.reg("lado", 32, 0, 16, 14, l_acero(16, 14, 9603, rgb=(66, 72, 78)))
    A.reg("arriba", 0, 14, 32, 10, l_acero(32, 10, 9604, rgb=(64, 70, 76)))
    rep = T.marco_acero(2)
    A.reg("repisa", 0, 24, 32, 8, rep)  # placa antiderrapante (recortada)
    A.reg("dintel", 32, 14, 32, 8, l_acero(32, 8, 9605, rgb=(78, 84, 90), remaches=((3, 3), (15, 3), (27, 3))))
    A.reg("mensula", 48, 0, 8, 8, l_acero(8, 8, 9606, rgb=(70, 76, 82)))
    clave = R.tex("puerta_ventana", A.imagen())

    baliza = []
    for k in range(4):
        b = T.Lienzo(16, 16, (90, 40, 8))
        inten = [1.0, 0.75, 0.35, 0.65][k]
        b.c[:] = np.array([255, 150, 30]) * (0.35 + 0.65 * inten)
        b.ruido(3, 9607 + k)
        b.elipse(5, 5, 2.2, 2.2, (255, 230, 170), t=0.6 * inten)
        baliza.append(b)
    k_bal = R.tex("baliza_ambar", T.tira_flipbook(baliza), flip={"ticks_per_frame": 6, "blend_frames": True})

    motor = [C([-8, 2.5, 3.0], [16, 7.5, 5.0], caras(n=A["frente"], u=A["arriba"], d=A["lado"], e=A["lado"], w=A["lado"]))]
    baliza_c = [C([-1.6, 10.0, 4.2], [3.2, 0.6, 3.2], todas(A["lado"])),
                C([-1.2, 10.6, 4.6], [2.4, 2.0, 2.4], todas((0, 0, 64, 32), mat="baliza"))]
    R.geo("fnaf1_motor_puerta", geometria("geometry.fnaf1_motor_puerta", 64, 32, [hueso("motor", motor), hueso("baliza", baliza_c)]))
    perms = [
        {"condition": "q.block_state('fnaf1:pieza') == 0", "components": {"minecraft:geometry": {"identifier": "geometry.fnaf1_motor_puerta", "bone_visibility": {"baliza": True}}, "minecraft:light_emission": 2}},
        {"condition": "q.block_state('fnaf1:pieza') == 1", "components": {"minecraft:geometry": {"identifier": "geometry.fnaf1_motor_puerta", "bone_visibility": {"baliza": False}}, "minecraft:light_emission": 0}},
    ]
    R.bloque("motor_puerta", bloque(
        "fnaf1:motor_puerta", "Carcasa de Motor de Puerta Blindada",
        {"identifier": "geometry.fnaf1_motor_puerta", "bone_visibility": {"baliza": True}},
        {"*": mat(clave), "baliza": mat(k_bal, fd=False, ao=False)}, coll=False,
        sel={"origin": [-8, 2.5, 3.0], "size": [16, 10.1, 5.0]}, luz=2, estados={"fnaf1:pieza": [0, 1]}, perms=perms, seg=1.0))

    repisa = [
        C([-8, 13.6, 4.4], [16, 2.4, 3.6], caras(u=A["repisa"], n=A["dintel"], d=A["lado"], e=A["lado"], w=A["lado"])),
        C([-6.0, 10.4, 6.4], [1.2, 3.2, 1.6], todas(A["mensula"])),
        C([4.8, 10.4, 6.4], [1.2, 3.2, 1.6], todas(A["mensula"])),
    ]
    R.geo("fnaf1_repisa_ventana", geometria("geometry.fnaf1_repisa_ventana", 64, 32, [hueso("repisa", repisa)]))
    R.bloque("repisa_ventana", bloque(
        "fnaf1:repisa_ventana", "Repisa de Ventana de Acero", "geometry.fnaf1_repisa_ventana", {"*": mat(clave)},
        coll=False, sel={"origin": [-8, 10.4, 4.4], "size": [16, 5.6, 3.6]}, seg=0.8))

    dintel = [C([-8, 0, 6.0], [16, 1.8, 2.0], caras(n=A["dintel"], d=A["dintel"], u=A["lado"], e=A["lado"], w=A["lado"]))]
    R.geo("fnaf1_dintel_ventana", geometria("geometry.fnaf1_dintel_ventana", 64, 32, [hueso("dintel", dintel)]))
    R.bloque("dintel_ventana", bloque(
        "fnaf1:dintel_ventana", "Dintel de Ventana de Acero", "geometry.fnaf1_dintel_ventana", {"*": mat(clave)},
        coll=False, sel={"origin": [-8, 0, 6.0], "size": [16, 1.8, 2.0]}, seg=0.8))


# ─────────────────────────────────────────────────────────────
# BOTONES DOOR / LIGHT (placa remachada + botón redondo; encendido brilla)
# ─────────────────────────────────────────────────────────────

def _tex_boton(etiqueta, color_off, color_on, activo):
    t = T.Lienzo(64, 32, (0, 0, 0))
    placa = l_acero(32, 32, 9701, rgb=(58, 62, 68), luz=1.25, sombra=0.58)
    for (x, y) in [(3, 3), (28, 3), (3, 28), (28, 28)]:
        placa.tornillo(x, y, (130, 134, 140))
    placa.rect(5, 4, 26, 11, (14, 14, 16))
    placa.bisel(5, 4, 26, 11, 0.8, 1.2)
    w = T.ancho_texto(etiqueta)
    placa.texto(etiqueta, 16 - w // 2, 6, (235, 232, 220) if activo else (180, 178, 170))
    placa.rect(7, 13, 24, 27, (30, 32, 36))
    placa.bisel(7, 13, 24, 27, 0.65, 1.25)
    led = (90, 255, 110) if activo else (24, 60, 30)
    placa.elipse(25.5, 15.5, 1.3, 1.3, led)
    t.pegar(placa, 0, 0, reemplazar_alfa=True)
    boton = T.Lienzo(16, 14, (28, 28, 30))
    col = np.array(color_on if activo else color_off, dtype=np.float64)
    for y in range(14):
        for x in range(16):
            dx, dy = (x + 0.5 - 8) / 7.0, (y + 0.5 - 7) / 6.2
            d = dx * dx + dy * dy
            if d <= 1.0:
                luz = 1.25 - 0.45 * math.sqrt(d) - 0.25 * (dx + dy)
                boton.c[y, x] = np.minimum(255, col * luz)
            elif d <= 1.35 and activo:
                boton.c[y, x] = np.minimum(255, col * 0.55 + 20)
    if activo:
        boton.elipse(6, 5, 1.6, 1.2, (255, 255, 240), t=0.7)
    t.pegar(boton, 32, 0, reemplazar_alfa=True)
    t.pegar(l_acero(16, 8, 9702, rgb=(50, 54, 60)), 48, 0, reemplazar_alfa=True)
    lado_b = T.Lienzo(16, 6, tuple(np.array(color_on if activo else color_off) * 0.6))
    t.pegar(lado_b, 48, 8, reemplazar_alfa=True)
    return t


def botones(R):
    for ident, nombre, etiqueta, off, on, cc in [
        ("boton_luz", "Boton LIGHT FNAF", "LIGHT", (190, 186, 172), (255, 248, 206), "fnaf1:boton_luz_cc"),
        ("boton_puerta", "Boton DOOR FNAF", "DOOR", (150, 26, 26), (255, 66, 54), "fnaf1:boton_puerta_cc"),
    ]:
        k0 = R.tex(f"{ident}_0", _tex_boton(etiqueta, off, on, False).imagen())
        k1 = R.tex(f"{ident}_1", _tex_boton(etiqueta, off, on, True).imagen())
        perms = [
            {"condition": "q.block_state('fnaf1:activo') == 0", "components": {"minecraft:material_instances": {"*": mat(k0, fd=False)}, "minecraft:light_emission": 1}},
            {"condition": "q.block_state('fnaf1:activo') == 1", "components": {"minecraft:material_instances": {"*": mat(k1, fd=False)}, "minecraft:light_emission": 5}},
        ]
        R.bloque(ident, bloque(
            f"fnaf1:{ident}", nombre, "geometry.fnaf1_boton_pared", {"*": mat(k0, fd=False)},
            coll={"origin": [-5.5, 2.5, 4.6], "size": [11, 11.5, 3.4]}, sel={"origin": [-5.5, 2.5, 4.6], "size": [11, 11.5, 3.4]},
            luz=1, estados={"fnaf1:activo": [0, 1]}, perms=perms, extra={cc: {}}, seg=1.0))
    cubos = [
        C([-5.5, 2.5, 6.2], [11, 11.5, 1.8], caras(n=(0, 0, 32, 32), e=(48, 0, 16, 8), w=(48, 0, 16, 8), u=(48, 0, 16, 8), d=(48, 0, 16, 8))),
        C([-3.6, 3.4, 4.8], [7.2, 6.4, 1.4], caras(n=(32, 0, 16, 14), e=(48, 8, 16, 6), w=(48, 8, 16, 6), u=(48, 8, 16, 6), d=(48, 8, 16, 6))),
    ]
    R.geo("fnaf1_boton_pared", geometria("geometry.fnaf1_boton_pared", 64, 32, [hueso("btn", cubos, piv=(0, 8, 6))]))


# ─────────────────────────────────────────────────────────────
# PÓSTER CELEBRATE! GRANDE CON MARCO DELGADO (conserva textura del usuario y *Boop!*)
# ─────────────────────────────────────────────────────────────

def poster_grande(R):
    marco = l_acero(16, 16, 9801, rgb=(150, 154, 160), luz=1.3, sombra=0.6)
    k_marco = R.tex("marco_poster", marco.imagen())
    cubos = [
        C([-12, -6.4, 7.3], [24, 24, 0.6], caras(n=(0, 0, 64, 64))),
        C([-12.6, 17.6, 6.7], [25.2, 0.7, 1.2], todas((0, 0, 64, 64), mat="marco")),
        C([-12.6, -7.1, 6.7], [25.2, 0.7, 1.2], todas((0, 0, 64, 64), mat="marco")),
        C([-12.6, -6.4, 6.7], [0.7, 24, 1.2], todas((0, 0, 64, 64), mat="marco")),
        C([11.9, -6.4, 6.7], [0.7, 24, 1.2], todas((0, 0, 64, 64), mat="marco")),
    ]
    R.geo("fnaf1_poster_grande", geometria("geometry.fnaf1_poster_grande", 64, 64, [hueso("poster", cubos, piv=(0, 8, 7.5))]))
    # Bloque NUEVO: el `fnaf1:poster_celebrate` original (comedor, escenario, pasillos) queda intacto.
    R.bloque("poster_celebrate_grande", bloque(
        "fnaf1:poster_celebrate_grande", "Poster CELEBRATE! Grande de Oficina", "geometry.fnaf1_poster_grande",
        {"*": mat("fnaf1_poster_celebrate"), "marco": mat(k_marco)}, coll=False,
        sel={"origin": [-8, 0, 6.7], "size": [16, 16, 1.3]}, extra={"fnaf1:poster_cc": {}}, seg=0.4))


# ─────────────────────────────────────────────────────────────
# TELÉFONO DE ESCRITORIO (bloque + entidad comparten geometría y textura)
# ─────────────────────────────────────────────────────────────

def telefono(R):
    A = Atlas(64, 64)
    cuerpo = l_plastico(32, 32, 9901, (34, 34, 38))
    for fila in range(4):
        for col in range(3):
            x0, y0 = 4 + col * 6, 4 + fila * 6
            cuerpo.rect(x0, y0, x0 + 4, y0 + 4, (176, 176, 170))
            cuerpo.bisel(x0, y0, x0 + 4, y0 + 4, 1.2, 0.6)
            cuerpo.rect(x0 + 2, y0 + 2, x0 + 2, y0 + 2, (40, 40, 44))
    cuerpo.rect(23, 4, 28, 9, (16, 16, 18))
    cuerpo.rect(24, 5, 27, 8, (60, 90, 70))
    cuerpo.elipse(26, 14, 1.4, 1.4, (255, 50, 40))
    A.reg("cuerpo", 0, 0, 32, 32, cuerpo)
    A.reg("lado", 32, 0, 32, 16, l_plastico(32, 16, 9902, (32, 32, 36)))
    A.reg("auricular", 32, 16, 32, 16, l_plastico(32, 16, 9903, (30, 30, 34)))
    A.reg("cordon", 0, 32, 8, 8, l_plastico(8, 8, 9904, (24, 24, 26), bisel=False))
    clave = R.tex("telefono", A.imagen())
    cubos = [
        C([-5.0, 0, -4.0], [10.0, 2.0, 8.0], caras(u=A["cuerpo"], n=A["lado"], s=A["lado"], e=A["lado"], w=A["lado"], d=A["lado"])),
        C([-5.0, 2.0, -0.4], [10.0, 1.4, 4.4], caras(u=A["lado"], n=A["lado"], s=A["lado"], e=A["lado"], w=A["lado"])),
        C([-4.8, 3.4, 0.4], [1.2, 0.6, 2.8], todas(A["lado"])),
        C([3.6, 3.4, 0.4], [1.2, 0.6, 2.8], todas(A["lado"])),
        C([-5.4, 4.0, 0.6], [10.8, 1.2, 2.4], todas(A["auricular"])),
        C([-5.8, 3.4, 0.2], [2.8, 1.8, 3.2], todas(A["auricular"])),
        C([3.0, 3.4, 0.2], [2.8, 1.8, 3.2], todas(A["auricular"])),
        C([5.0, 0.4, 1.0], [0.6, 0.6, 2.6], todas(A["cordon"])),
        C([5.1, 1.0, 1.2], [0.5, 2.6, 0.5], todas(A["cordon"])),
    ]
    R.geo("fnaf1_telefono", geometria("geometry.fnaf1_telefono", 64, 64, [hueso("tel", cubos)]))
    R.geo("fnaf1_telefono_ent", geometria("geometry.fnaf1_telefono_ent", 64, 64, [
        hueso("orient"), hueso("tel", cubos, padre="orient")],
        extra={"visible_bounds_width": 2, "visible_bounds_height": 1.5, "visible_bounds_offset": [0, 0.3, 0]}), entidad=True)

    def dorado(k):
        t = T.Lienzo(64, 64)
        t.c = np.minimum(255, A.t.c * (1 + 0.35 * k) + np.array([60, 44, 6]) * k)
        t.a = A.t.a.copy()
        return t.imagen()

    claves = [clave] + [R.tex(f"telefono_brillo_{n}", dorado(n / 3.0)) for n in (1, 2, 3)]
    R.tex("telefono_brillo", dorado(1.0))
    perms = [{"condition": f"q.block_state('fnaf1:brillando') == {n}",
              "components": {"minecraft:material_instances": {"*": mat(k, fd=False) if n else mat(k)},
                             "minecraft:light_emission": [0, 3, 6, 9][n]}} for n, k in enumerate(claves)]
    R.bloque("telefono", bloque(
        "fnaf1:telefono", "Telefono de Oficina FNAF", "geometry.fnaf1_telefono", {"*": mat(clave)},
        coll={"origin": [-5, 0, -4], "size": [10, 5, 8]}, sel={"origin": [-5, 0, -4], "size": [10, 5.5, 8]},
        luz=0, estados={"fnaf1:brillando": [0, 1, 2, 3]}, perms=perms, extra={"fnaf1:telefono_cc": {}}, seg=0.5))


# ─────────────────────────────────────────────────────────────
# ENTIDADES: ventilador de escritorio y puerta blindada (mismos huesos y pivotes que las animaciones)
# ─────────────────────────────────────────────────────────────

def ventilador(R):
    A = Atlas(64, 64)
    reja = T.Lienzo(32, 32, (0, 0, 0), a=0)
    for ang in np.linspace(0, 2 * math.pi, 220):
        for rad in (15.0, 14.3):
            reja.pix(15.5 + math.cos(ang) * rad, 15.5 + math.sin(ang) * rad, (150, 154, 160), a=255)
        for rad in (10.0, 5.5):
            reja.pix(15.5 + math.cos(ang) * rad, 15.5 + math.sin(ang) * rad, (120, 124, 130), a=255)
    for k in range(16):
        a = k * math.pi / 8
        reja.linea(15.5 + math.cos(a) * 2.5, 15.5 + math.sin(a) * 2.5, 15.5 + math.cos(a) * 14.6, 15.5 + math.sin(a) * 14.6, (130, 134, 140), a=255)
    reja.elipse(15.5, 15.5, 2.6, 2.6, (90, 94, 100), a=255)
    reja.texto("", 0, 0, (0, 0, 0))
    A.reg("reja", 0, 0, 32, 32, reja)
    aspas = T.Lienzo(32, 32, (0, 0, 0), a=0)
    for k in range(3):
        a0 = k * 2 * math.pi / 3
        for rr in np.linspace(2.5, 13.5, 40):
            ancho = 0.55 * math.sin(math.pi * (rr - 2.5) / 11.5) + 0.12
            for da in np.linspace(-ancho, ancho, 16):
                a = a0 + da + 0.15 * rr / 13.5
                col = np.array([60, 66, 72]) * (1.0 + 0.4 * (da / max(ancho, 1e-3)))
                aspas.pix(15.5 + math.cos(a) * rr, 15.5 + math.sin(a) * rr, col, a=255)
    aspas.elipse(15.5, 15.5, 3, 3, (40, 42, 46), a=255)
    A.reg("aspas", 32, 0, 32, 32, aspas)
    A.reg("metal", 0, 32, 32, 16, l_acero(32, 16, 9951, rgb=(58, 62, 66)))
    A.reg("cromo", 32, 32, 16, 16, l_cromo(16, 16, 9952))
    A.reg("perilla", 48, 32, 8, 8, l_plastico(8, 8, 9953, (150, 30, 30)))
    ruta = R.tex_entidad("ventilador", A.imagen())
    cuerpo = [
        C([-3.6, 0, -3.0], [7.2, 1.2, 6.0], todas(A["metal"])),
        C([-3.0, 1.2, -2.4], [6.0, 0.5, 4.8], todas(A["metal"])),
        C([1.8, 1.6, -2.3], [1.0, 0.7, 1.0], todas(A["perilla"])),
        C([-0.7, 1.7, 0.3], [1.4, 3.8, 1.4], todas(A["cromo"])),
        C([-1.9, 5.2, 0.1], [3.8, 3.6, 3.6], todas(A["metal"])),
        C([-1.4, 5.7, 3.7], [2.8, 2.6, 0.8], todas(A["metal"])),
        C([-4.7, 2.3, -1.7], [9.4, 9.4, 0], caras(n=A["reja"], s=A["reja"])),
        C([-4.7, 2.3, 0.1], [9.4, 9.4, 0], caras(n=A["reja"], s=A["reja"])),
    ]
    aspa = [
        C([-4.1, 2.9, -0.8], [8.2, 8.2, 0], caras(n=A["aspas"], s=A["aspas"])),
        C([-0.8, 6.2, -1.2], [1.6, 1.6, 0.8], todas(A["metal"])),
    ]
    R.geo("fnaf1_ventilador", geometria("geometry.fnaf1_ventilador", 64, 64, [
        hueso("orient"), hueso("cuerpo", cuerpo, padre="orient"),
        hueso("aspas", aspa, piv=(0, 7.0, -0.8), padre="cuerpo")]), entidad=True)
    return ruta


def puerta(R):
    A = Atlas(128, 128)

    def cara_puerta(seed, exterior):
        t = l_acero(64, 96, seed, rgb=(84, 90, 96), luz=1.25, sombra=0.55)
        for y in (2, 30, 60, 90):
            t.rect(2, y, 61, y + 3, (96, 102, 108))
            t.bisel(2, y, 61, y + 3, 1.3, 0.6)
        for y in range(4, 94, 9):
            t.remache(3, y, grande=False)
            t.remache(59, y, grande=False)
        t.rect(31, 4, 32, 88, (60, 64, 70))       # junta central
        amarillo, negro = np.array([206, 160, 38]), np.array([28, 28, 30])
        for y in range(84, 94):
            for x in range(64):
                t.c[y, x] = (amarillo if ((x + y) // 5) % 2 == 0 else negro) * (0.88 + 0.12 * ((x * 7 + y * 3) % 5) / 4)
        t.rayones(seed + 1, 14 if exterior else 6, f=1.25, largo=(4, 14))
        if exterior:
            for (cx, cy) in [(20, 52), (40, 47), (28, 66)]:        # abolladuras de golpes
                t.elipse(cx, cy, 4, 3, (64, 68, 74), t=0.5)
                t.elipse(cx - 1, cy - 1, 2.5, 1.8, (110, 116, 122), t=0.35)
        T.oxido(t, seed + 2, n=10 if exterior else 5, zona=(0, 70, 63, 95), fuerza=0.5)
        return t

    A.reg("frente", 0, 0, 64, 96, cara_puerta(9961, False))
    A.reg("atras", 64, 0, 64, 96, cara_puerta(9962, True))
    A.reg("canto", 0, 96, 16, 32, l_acero(16, 32, 9963, rgb=(70, 74, 80), bisel=False))
    A.reg("arriba", 16, 96, 64, 8, l_acero(64, 8, 9964, rgb=(70, 74, 80), bisel=False))
    A.reg("costilla", 16, 104, 64, 8, l_acero(64, 8, 9965, rgb=(96, 102, 108), luz=1.35, sombra=0.5))
    A.reg("hule", 80, 96, 32, 8, l_plastico(32, 8, 9966, (22, 22, 24), bisel=False))
    ruta = R.tex_entidad("puerta_acero", A.imagen())
    hoja = [C([-16, 0, -2.5], [32, 48, 5], caras(n=A["frente"], s=A["atras"], e=A["canto"], w=A["canto"], u=A["arriba"], d=A["hule"]))]
    for y in (13.0, 27.0, 39.0):
        hoja.append(C([-15, y, -3.0], [30, 1.2, 0.5], caras(n=A["costilla"], u=A["costilla"], d=A["costilla"], e=A["costilla"], w=A["costilla"])))
        hoja.append(C([-15, y, 2.5], [30, 1.2, 0.5], caras(s=A["costilla"], u=A["costilla"], d=A["costilla"], e=A["costilla"], w=A["costilla"])))
    hoja.append(C([-16, -0.2, -2.1], [32, 0.6, 4.2], todas(A["hule"])))
    R.geo("fnaf1_puerta", geometria("geometry.fnaf1_puerta", 128, 128, [
        hueso("orient"), hueso("hoja", hoja, padre="orient")],
        extra={"visible_bounds_width": 5, "visible_bounds_height": 7, "visible_bounds_offset": [0, 2.5, 0]}), entidad=True)
    return ruta


def construir_parte2(R):
    dibujos_pared(R)
    tablero_corcho(R)
    extintor(R)
    teclado_mesa(R)
    papeles_mesa(R)
    vaso_papeles(R)
    basura_oficina(R)
    altavoz_pared(R)
    ducto_ventilacion(R)
    estante_oficina(R)
    archivador_oficina(R)
    caja_electrica(R)
    cables_pared(R)
    cables_techo(R)
    tuberias(R)
    puertas_ventanas(R)
    botones(R)
    poster_grande(R)
    telefono(R)
    ventilador(R)
    puerta(R)
