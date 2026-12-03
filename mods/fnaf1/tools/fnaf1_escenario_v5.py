"""
Escenario v5 (show stage): piezas propias para que el escenario se vea trabajado sin saturar.

  - Tarima de duela oscura barnizada (4 variantes) con faldón negro y línea roja al frente.
  - Escalón del escenario: huella de duela con canto cromado y contrahuella negra con foquitos.
  - Telón de fondo plisado de terciopelo morado con estrellitas que titilan, barra de latón arriba y fleco
    dorado en el dobladillo. También sirve de "piernas" a los lados.
  - Cortinas rojas recogidas con cordón y borla dorados a los lados de la boca.
  - Marco de ladrillo en la boca: pilares, esquinas y cabecera con la piel del muro de la pizzería, en relieve, con dos
    filetes en relieve (sin líneas rojas ni luces), cornisa y zoclo. El marco de foquitos queda definido pero ya no se
    coloca (al usuario le pareció demasiado extravagante para la pizzería).
  - Cabina del show en el bastidor (el cuartito junto al escenario): consola con perillas, faders, monitor, audífonos
    y lámpara (solo decoración, no es botón), banquito, rack, cajas de equipo, tablero de luces, rollo de cable,
    corcho con el programa, letrero EN FUNCION, reloj, reflector de pie, cables y canaleta.

  El escalón, la barra de reflectores, la consola, el rack y el letrero EN FUNCION se prenden de día y se apagan de
  noche y en el apagón
  (BP/scripts/escenario.js con MAPA_FNAF1.lucesEscenario, que escribe tools/fnaf1_estructura_v5.py).

    python tools/fnaf1_escenario_v5.py
"""

import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import fnaf1_v9_tex as T  # noqa: E402
from fnaf1_v9_modelos import (  # noqa: E402
    Atlas, C, todas, caras, hueso, geometria, bloque, mat, Registro, l_plastico, l_cromo, l_cuero,
)
from fnaf1_vestibulo_v5 import _estrella, TABLERO, ROJO_FRANJA  # noqa: E402

SONIDOS = {}
TERCIOPELO = (62, 28, 94)
ROJO_TELON = (156, 20, 36)
DORADO = (222, 176, 76)
CREMA = (250, 238, 200)
FOCO_ON = (255, 246, 214)
FOCO_HALO = (255, 200, 112)
FOCO_OFF = (92, 84, 72)


def _pared(o, s):
    return {"origin": [round(v, 3) for v in o], "size": [round(v, 3) for v in s]}


# ─────────────────────────────────────────────────────────────
# Tarima y escalón
# ─────────────────────────────────────────────────────────────

def _duela(var):
    """Duela oscura barnizada: 4 tablones a lo largo (este-oeste), juntas escalonadas y reflejo del barniz."""
    t = T.Lienzo(32, 32, (66, 44, 31))
    t.mult(0.76 + 0.38 * T.fbm(32, 32, 9100 + var, base=2, octavas=4, estirar_x=4.0))
    for k in range(4):
        y0 = k * 8
        t.mult(0.9 + 0.1 * ((k * 3 + var) % 3) / 2, 0, y0 + 1, 31, y0 + 7)     # cada tablón con su tono
        t.rect(0, y0, 31, y0, (28, 19, 14))                                     # junta entre tablones
        t.mult(1.08, 0, y0 + 1, 31, y0 + 1)                                     # canto con brillo
        jx = (k * 11 + var * 7 + 5) % 32
        t.rect(jx, y0 + 1, jx, y0 + 7, (32, 21, 15))                            # junta de punta
    yy, xx = np.mgrid[0:32, 0:32]
    brillo = np.clip(1 - np.abs(((xx + yy * 0.6 + var * 9) % 40) - 20) / 20, 0, 1) ** 3 * 0.14
    t.c *= (1 + brillo)[..., None]
    t.ruido(2.0, 9110 + var)
    return t


def _faldon():
    """Faldón negro del frente de la tarima: canto cromado, línea roja de la pizzería."""
    t = T.Lienzo(32, 32, TABLERO)
    t.mult(0.9 + 0.12 * T.fbm(32, 32, 9120, base=2, octavas=3))
    t.rect(0, 0, 31, 0, (150, 152, 158))
    t.rect(0, 1, 31, 1, (96, 98, 104))
    t.rect(0, 4, 31, 4, ROJO_FRANJA[0])
    t.rect(0, 5, 31, 5, ROJO_FRANJA[1])
    t.ruido(1.5, 9121)
    return t


def _contrahuella(encendida):
    """Contrahuella del escalón (32x14): negra, línea roja arriba y 4 foquitos cálidos."""
    t = T.Lienzo(32, 14, TABLERO)
    t.mult(0.9 + 0.12 * T.fbm(32, 14, 9130, base=2, octavas=2))
    t.rect(0, 1, 31, 1, ROJO_FRANJA[0])
    t.rect(0, 2, 31, 2, ROJO_FRANJA[1])
    for cx in (4, 12, 20, 28):
        t.elipse(cx, 8.5, 2.6, 2.6, (64, 64, 70))
        if encendida:
            t.elipse(cx, 8.5, 1.8, 1.8, FOCO_HALO)
            t.elipse(cx, 8.5, 1.1, 1.1, FOCO_ON)
        else:
            t.elipse(cx, 8.5, 1.8, 1.8, FOCO_OFF)
    t.rect(0, 13, 31, 13, (20, 19, 22))
    return t


def tarima(R):
    faldon = R.tex("escenario_faldon", _faldon().imagen())
    duelas = [R.tex(f"escenario_duela_{v}", _duela(v).imagen()) for v in range(4)]
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(faldon), "up": mat(duelas[v])}}}
             for v in range(4)]
    R.bloque("piso_escenario", bloque("fnaf1:piso_escenario", "Tarima del Escenario", "minecraft:geometry.full_block",
                                      {"*": mat(faldon), "up": mat(duelas[0])}, coll=True, damp=15, rotar=False,
                                      estados={"fnaf1:var": [0, 1, 2, 3]}, perms=perms, categoria="construction",
                                      seg=1.2))
    SONIDOS["fnaf1:piso_escenario"] = "wood"

    # Escalón: huella con nariz cromada que vuela 1 px sobre la contrahuella iluminada
    A = Atlas(64, 64)
    A.reg("duela", 0, 0, 32, 32, _duela(1))
    A.reg("cromo", 32, 0, 16, 4, l_cromo(16, 4, 9140, vertical=False))
    A.reg("negro", 32, 8, 16, 16, l_plastico(16, 16, 9141, TABLERO, bisel=False))
    clave = R.tex("escenario_escalon", A.imagen())
    caras_t = {e: R.tex(f"escenario_contrahuella_{e}", _contrahuella(e).imagen()) for e in (0, 1)}
    cub = [
        C([-8, 0, -7], [16, 7, 15], caras(n=[[0, 0, 64, 64], "cara"], e=A["negro"], w=A["negro"], s=A["negro"])),
        C([-8, 7, -8], [16, 1, 16], caras(u=A["duela"], n=A["cromo"], e=A["cromo"], w=A["cromo"], d=A["negro"])),
    ]
    R.geo("fnaf1_escalon_escenario", geometria("geometry.fnaf1_escalon_escenario", 64, 64, [hueso("e", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:encendida') == {e}",
              "components": {"minecraft:material_instances": {"*": mat(clave),
                                                              "cara": mat(caras_t[e], fd=False if e else None,
                                                                          ao=False if e else None)},
                             "minecraft:light_emission": 3 if e else 0}} for e in (0, 1)]
    R.bloque("escalon_escenario", bloque("fnaf1:escalon_escenario", "Escalon del Escenario",
                                         "geometry.fnaf1_escalon_escenario",
                                         {"*": mat(clave), "cara": mat(caras_t[1], fd=False, ao=False)},
                                         coll={"origin": [-8, 0, -8], "size": [16, 8, 16]},
                                         sel={"origin": [-8, 0, -8], "size": [16, 8, 16]}, luz=3,
                                         estados={"fnaf1:encendida": [1, 0]}, perms=perms, seg=1.0))
    SONIDOS["fnaf1:escalon_escenario"] = "wood"


# ─────────────────────────────────────────────────────────────
# Telón de fondo plisado con estrellitas que titilan
# ─────────────────────────────────────────────────────────────

CUADROS_TELON = 4


def _telon(pieza, var, cuadro):
    """32x32. Pliegues con luz en las crestas (x=7 y x=23 coinciden con los pliegues de la geometría)."""
    t = T.Lienzo(32, 32, TERCIOPELO)
    x = np.arange(32)
    luz = 0.58 + 0.42 * (0.5 + 0.5 * np.cos(2 * np.pi * (x - 7) / 16))
    t.mult(np.tile(luz, (32, 1)))
    t.mult(0.92 + 0.12 * T.fbm(32, 32, 9300 + var, base=2, octavas=3, estirar_x=0.25))
    if pieza == 0:                                         # dobladillo: más oscuro abajo y fleco dorado
        t.mult(np.linspace(1.0, 0.7, 32)[:, None] * np.ones((32, 32)))
        for xx in range(0, 32, 2):
            t.rect(xx, 27, xx, 30, DORADO)
            t.pix(xx + 1, 27, tuple(int(c * 0.7) for c in DORADO))
        t.rect(0, 26, 31, 26, (176, 132, 52))
    elif pieza == 2:                                       # arriba: sombra bajo la barra
        t.mult(np.linspace(0.62, 1.0, 32)[:, None] * np.ones((32, 32)))
    rng = np.random.default_rng(9400 + var * 13 + pieza * 101)
    y_min, y_max = (8, 24) if pieza == 2 else ((3, 22) if pieza == 0 else (3, 29))
    estrellas = [(float(rng.uniform(4, 28)), float(rng.uniform(y_min, y_max)), float(rng.uniform(0, 2 * np.pi)))
                 for _ in range(2)]
    chispas = [(int(rng.integers(1, 31)), int(rng.integers(y_min, y_max)), float(rng.uniform(0, 2 * np.pi)))
               for _ in range(4)]
    fase = 2 * np.pi * cuadro / CUADROS_TELON
    for (sx, sy, ph) in estrellas:
        f = 0.6 + 0.4 * (0.5 + 0.5 * math.cos(fase + ph))
        _estrella(t, sx, sy, 2.7, tuple(int(c * f) for c in DORADO))
        t.pix(sx, sy, tuple(int(min(255, c * (f + 0.2))) for c in CREMA))
    for (sx, sy, ph) in chispas:
        f = 0.35 + 0.65 * (0.5 + 0.5 * math.cos(fase + ph))
        col = tuple(int(c * f) for c in CREMA)
        t.pix(sx, sy, col)
        if f > 0.75:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                t.pix(sx + dx, sy + dy, col, t=0.45)
    t.ruido(1.6, 9410 + var + pieza)
    return t


def telon(R):
    laton = l_plastico(8, 8, 9420, (196, 150, 70))
    laton.rect(0, 2, 7, 2, (246, 214, 140))
    clave_laton = R.tex("escenario_laton", laton.imagen())
    texs = {}
    for pieza in range(3):
        for var in range(4):
            cuadros = [_telon(pieza, var, c) for c in range(CUADROS_TELON)]
            texs[(pieza, var)] = R.tex(f"telon_escenario_{pieza}_{var}", T.tira_flipbook(cuadros),
                                       flip={"ticks_per_frame": 14, "blend_frames": True})
    # UV en "dieciseisavos" de la textura (geometría de 16x16): las crestas toman la misma franja que tienen detrás
    lado = (7.25, 0, 0.5, 16)
    base = [
        C([-8, 0, 5], [16, 16, 3], caras(n=(0, 0, 16, 16), e=lado, w=lado)),
        C([-6, 0, 4], [3, 16, 1], caras(n=(2, 0, 3, 16), e=lado, w=lado, u=lado, d=lado)),
        C([2, 0, 4], [3, 16, 1], caras(n=(10, 0, 3, 16), e=lado, w=lado, u=lado, d=lado)),
    ]
    geos = {}
    for pieza in range(3):
        cub = list(base)
        if pieza == 2:                                     # barra de latón con argollas
            cub.append(C([-8, 13.4, 3.0], [16, 1.0, 1.2], todas([[0, 0, 16, 16], "laton"])))
            for x0 in (-6.4, -0.4, 5.6):
                cub.append(C([x0, 12.6, 3.4], [0.8, 0.9, 0.8], todas([[0, 0, 16, 16], "laton"])))
        nombre = f"telon_escenario_{pieza}"
        R.geo("fnaf1_" + nombre, geometria("geometry.fnaf1_" + nombre, 16, 16, [hueso("t", cub)]))
        geos[pieza] = "geometry.fnaf1_" + nombre
    perms = []
    for pieza in range(3):
        for var in range(4):
            comps = {"minecraft:material_instances": {"*": mat(texs[(pieza, var)]), "laton": mat(clave_laton)}}
            if pieza:
                comps["minecraft:geometry"] = geos[pieza]
            perms.append({"condition": f"q.block_state('fnaf1:pieza') == {pieza} && q.block_state('fnaf1:var') == {var}",
                          "components": comps})
    R.bloque("telon_escenario", bloque("fnaf1:telon_escenario", "Telon del Escenario", geos[0],
                                       {"*": mat(texs[(0, 0)]), "laton": mat(clave_laton)},
                                       sel=_pared([-8, 0, 4], [16, 16, 4]),
                                       estados={"fnaf1:pieza": [0, 1, 2], "fnaf1:var": [0, 1, 2, 3]}, perms=perms,
                                       seg=0.6))
    SONIDOS["fnaf1:telon_escenario"] = "cloth"


# ─────────────────────────────────────────────────────────────
# Cortinas rojas recogidas a los lados de la boca
# ─────────────────────────────────────────────────────────────

ALTO_LAZO = 2.2          # bloques sobre la tarima donde va el cordón (y = 4.2)


def _ancho_cortina(h):
    """Ancho (en dieciseisavos) de la cortina a la altura h (0 = tarima, 5 = techo): ancha arriba, recogida en el
    lazo y abierta en abanico hasta el piso."""
    if h >= ALTO_LAZO:
        f = (h - ALTO_LAZO) / (5.0 - ALTO_LAZO)
        return 5.5 + (20.0 - 5.5) * f ** 0.75
    f = (ALTO_LAZO - h) / ALTO_LAZO
    return 5.5 + (14.0 - 5.5) * f ** 1.2


def _terciopelo_rojo():
    """Atlas 48x40: terciopelo rojo con pliegues (48x32) y cordón dorado trenzado (16x8 abajo)."""
    t = T.Lienzo(48, 40, ROJO_TELON)
    x = np.arange(48)
    luz = 0.55 + 0.45 * (0.5 + 0.5 * np.cos(2 * np.pi * x / 6.0))
    t.mult(np.tile(luz, (32, 1)), 0, 0, 47, 31)
    t.mult(0.92 + 0.12 * T.fbm(48, 32, 9500, base=2, octavas=3, estirar_x=0.25), 0, 0, 47, 31)
    t.rect(0, 32, 47, 39, DORADO)
    for k in range(-8, 48, 3):                                    # trenzado del cordón
        t.linea(k, 39, k + 7, 32, (170, 122, 44))
    t.ruido(1.8, 9501)
    return t


def cortina_lateral(R):
    clave = R.tex("cortina_lateral", _terciopelo_rojo().imagen())
    oro = (0, 16, 8, 4)
    geos = {}
    for lado in (0, 1):
        for pieza in range(5):
            cub = []
            for s in range(8):
                h = pieza + (2 * s + 1) / 16.0
                w = round(_ancho_cortina(h), 2)
                x0 = -8 if lado == 0 else 8 - w
                cara = (0, 0, w, 16)
                cub.append(C([x0, 2 * s, -8], [w, 2, 4], caras(n=cara, s=cara, e=(0, 0, 4, 16), w=(0, 0, 4, 16),
                                                                 u=(0, 0, w, 4), d=(0, 0, w, 4))))
            if pieza == 2:                                        # cordón y borla en el punto más recogido
                y_lazo = (ALTO_LAZO - 2) * 16
                w = _ancho_cortina(ALTO_LAZO)
                xa = -8.6 if lado == 0 else 8 - w - 0.6
                cub.append(C([xa, y_lazo - 0.8, -8.6], [w + 1.2, 1.6, 5.2], todas(oro)))
                xb = (-8 + w - 0.6) if lado == 0 else (8 - w - 0.7)
                cub.append(C([xb, y_lazo - 3.6, -9.0], [1.3, 2.8, 1.3], todas(oro)))
                cub.append(C([xb + 0.3, y_lazo - 1.0, -8.8], [0.7, 0.4, 0.7], todas(oro)))
            nombre = f"cortina_lateral_{lado}_{pieza}"
            R.geo("fnaf1_" + nombre, geometria("geometry.fnaf1_" + nombre, 24, 20, [hueso("c", cub)]))
            geos[(lado, pieza)] = "geometry.fnaf1_" + nombre
    perms = [{"condition": f"q.block_state('fnaf1:lado') == {lado} && q.block_state('fnaf1:pieza') == {pieza}",
              "components": {"minecraft:geometry": geos[(lado, pieza)]}}
             for lado in (0, 1) for pieza in range(5) if (lado, pieza) != (0, 0)]
    R.bloque("cortina_lateral", bloque("fnaf1:cortina_lateral", "Cortina del Escenario", geos[(0, 0)],
                                       {"*": mat(clave)}, sel=_pared([-8, 0, -8], [16, 16, 4]),
                                       estados={"fnaf1:lado": [0, 1], "fnaf1:pieza": [0, 1, 2, 3, 4]}, perms=perms,
                                       seg=0.6))
    SONIDOS["fnaf1:cortina_lateral"] = "cloth"


# ─────────────────────────────────────────────────────────────
# Marco de foquitos (proscenio)
# ─────────────────────────────────────────────────────────────

# pieza: 0 base izq, 1 pilar izq (sube), 2 esquina izq, 3 cabecera, 4 estrella central, 5 esquina der,
#        6 pilar der (baja), 7 base der. Cada foco: (cx, cy) en el orden en que corre la luz.
FOCOS_MARCO = {
    0: [(16, 12)],
    1: [(16, 24), (16, 8)],
    2: [(16, 16)],
    3: [(8, 16), (24, 16)],
    4: [],
    5: [(16, 16)],
    6: [(16, 8), (16, 24)],
    7: [(16, 12)],
}
CUADROS_MARCO = 3


def _linea2(t, x0, y0, x1, y1):
    """Línea roja doble (2 px) de la franja de la pizzería, horizontal o vertical."""
    if y0 == y1:
        t.rect(x0, y0, x1, y0, ROJO_FRANJA[0])
        t.rect(x0, y0 + 1, x1, y0 + 1, ROJO_FRANJA[1])
    else:
        t.rect(x0, y0, x0, y1, ROJO_FRANJA[0])
        t.rect(x0 + 1, y0, x0 + 1, y1, ROJO_FRANJA[1])


def _foco(t, cx, cy, prendido):
    t.elipse(cx, cy, 3.7, 3.7, (58, 58, 64))
    t.elipse(cx, cy, 3.0, 3.0, (116, 118, 124))
    if prendido:
        t.elipse(cx, cy, 2.5, 2.5, FOCO_HALO)
        t.elipse(cx, cy, 1.7, 1.7, FOCO_ON)
        t.pix(cx - 1, cy - 1, (255, 255, 250))
    else:
        t.elipse(cx, cy, 2.5, 2.5, FOCO_OFF)
        t.pix(cx - 1, cy - 1, (150, 140, 120))


def _marco(pieza, fase, cuadro, encendida):
    t = T.Lienzo(32, 32, TABLERO)
    t.mult(0.9 + 0.12 * T.fbm(32, 32, 9600 + pieza, base=2, octavas=3))
    if pieza in (0, 1, 6, 7):                         # pilares: dos líneas verticales
        _linea2(t, 4, 0, 4, 31)
        _linea2(t, 26, 0, 26, 31)
        if pieza in (0, 7):                           # base con zoclo cromado
            t.rect(0, 25, 31, 31, (120, 122, 128))
            t.rect(0, 25, 31, 25, (176, 178, 184))
            t.rect(0, 31, 31, 31, (70, 70, 76))
    elif pieza in (3, 4):                             # cabecera: dos líneas horizontales
        _linea2(t, 0, 4, 31, 4)
        _linea2(t, 0, 26, 31, 26)
    elif pieza == 2:                                  # esquina izquierda: suben y voltean a la derecha
        _linea2(t, 4, 4, 4, 31)
        _linea2(t, 4, 4, 31, 4)
        _linea2(t, 26, 26, 26, 31)
        _linea2(t, 26, 26, 31, 26)
    elif pieza == 5:                                  # esquina derecha: suben y voltean a la izquierda
        _linea2(t, 26, 4, 26, 31)
        _linea2(t, 0, 4, 27, 4)
        _linea2(t, 4, 26, 4, 31)
        _linea2(t, 0, 26, 5, 26)
    if pieza == 4:                                    # estrella al centro de la cabecera
        _estrella(t, 16.6, 16.8, 10.0, (150, 24, 28))
        _estrella(t, 16.0, 16.0, 10.0, CREMA if encendida else (150, 142, 120))
    for k, (cx, cy) in enumerate(FOCOS_MARCO[pieza]):
        _foco(t, cx, cy, encendida and (fase + k + cuadro) % 3 != 0)
    t.ruido(1.2, 9610 + pieza)
    return t


def _jamba():
    t = T.Lienzo(16, 16, TABLERO)
    t.mult(0.9 + 0.12 * T.fbm(16, 16, 9620, base=2, octavas=2))
    for x in (0, 15):
        t.rect(x, 0, x, 15, (140, 142, 148))
    t.rect(1, 0, 1, 15, ROJO_FRANJA[1])
    t.rect(14, 0, 14, 15, ROJO_FRANJA[1])
    return t


def marco(R):
    clave_jamba = R.tex("marco_escenario_jamba", _jamba().imagen())
    lit, apagado = {}, {}
    for pieza in range(8):
        apagado[pieza] = R.tex(f"marco_escenario_{pieza}_off", _marco(pieza, 0, 0, False).imagen())
        for fase in range(3):
            if not FOCOS_MARCO[pieza] and fase:
                lit[(pieza, fase)] = lit[(pieza, 0)]
                continue
            cuadros = [_marco(pieza, fase, c, True) for c in range(CUADROS_MARCO)]
            lit[(pieza, fase)] = R.tex(f"marco_escenario_{pieza}_{fase}", T.tira_flipbook(cuadros),
                                       flip={"ticks_per_frame": 5, "blend_frames": False})
    todo = (0, 0, 16, 16)
    cub = [C([-8, 0, -8], [16, 16, 16], caras(n=[todo, "cara"], s=todo, e=todo, w=todo, u=todo, d=todo))]
    R.geo("fnaf1_marco_escenario", geometria("geometry.fnaf1_marco_escenario", 16, 16, [hueso("m", cub)]))
    perms = []
    for pieza in range(8):
        perms.append({"condition": f"q.block_state('fnaf1:pieza') == {pieza} && q.block_state('fnaf1:encendida') == 0",
                      "components": {"minecraft:material_instances": {"*": mat(clave_jamba), "cara": mat(apagado[pieza])},
                                     "minecraft:light_emission": 0}})
        for fase in range(3):
            perms.append({"condition": f"q.block_state('fnaf1:pieza') == {pieza} && q.block_state('fnaf1:fase') == {fase}"
                                       f" && q.block_state('fnaf1:encendida') == 1",
                          "components": {"minecraft:material_instances": {
                              "*": mat(clave_jamba), "cara": mat(lit[(pieza, fase)], fd=False, ao=False)},
                              "minecraft:light_emission": 4}})
    R.bloque("marco_escenario", bloque("fnaf1:marco_escenario", "Marco del Escenario", "geometry.fnaf1_marco_escenario",
                                       {"*": mat(clave_jamba), "cara": mat(lit[(1, 0)], fd=False, ao=False)},
                                       coll=True, damp=15, luz=4,
                                       estados={"fnaf1:pieza": list(range(8)), "fnaf1:fase": [0, 1, 2],
                                                "fnaf1:encendida": [1, 0]},
                                       perms=perms, categoria="construction", seg=1.5))
    SONIDOS["fnaf1:marco_escenario"] = "stone"


# ─────────────────────────────────────────────────────────────
# Moldura de ladrillo de la boca (sobria, sin luces)
# ─────────────────────────────────────────────────────────────

# pieza: 0 pilar izq (banda del lado del hueco, al este), 1 pilar der (al oeste), 2 esquina izq, 3 esquina der,
#        4 cabecera (banda abajo). capa: la misma piel del muro de la pizzería a esa altura.
CAPAS_MURO = ("fnaf1_zocalo_gastado_0", "fnaf1_franja_gastada_0", "fnaf1_pared_gastada_0")


def moldura(R):
    """Marco de la boca hecho con el muro: pilares, esquinas y cabecera con la piel de ladrillo de la pizzería, 3 px en
    relieve. Donde iban las líneas rojas ahora hay dos filetes en relieve con el mismo trazo (por fuera y por dentro,
    volteando en las esquinas); cornisa oscura arriba y zoclo abajo."""
    canto = T.Lienzo(8, 8, (24, 22, 28))
    canto.ruido(2.0, 9700)
    canto.rect(0, 0, 7, 0, (52, 50, 58))
    clave_canto = R.tex("moldura_boca_canto", canto.imagen())
    canto_mat = [(0, 0, 16, 16), "canto"]
    base = C([-8, 0, -8], [16, 16, 16], todas((0, 0, 16, 16)))
    relieve = C([-8, 0, -11], [16, 16, 3], caras(n=(0, 0, 16, 16), e=(0, 0, 3, 16), w=(0, 0, 3, 16),
                                                 u=(0, 0, 16, 3), d=(0, 0, 16, 3)))

    def filete(x0, y0, w, h):
        """Filete de 1.2 px sobre el relieve: al frente el mismo ladrillo que tiene detrás, los cantos en sombra."""
        return C([x0, y0, -12.2], [w, h, 1.2], caras(n=(x0 + 8, 16 - (y0 + h), w, h), e=canto_mat, w=canto_mat,
                                                     u=canto_mat, d=canto_mat))

    cornisa = C([-8, 13.6, -12.8], [16, 2.4, 1.8], todas(canto_mat))
    zoclo = C([-8, 0, -12.4], [16, 3.4, 1.4], caras(n=(0, 12.6, 16, 3.4), e=(0, 0, 1, 3.4), w=(0, 0, 1, 3.4),
                                                  u=canto_mat))
    fuera, dentro = (-6.4, 1.4), (5.0, 1.4)            # x y ancho de los filetes del pilar izquierdo (el hueco al este)
    alto_sup, alto_inf = 11.4, 2.0                      # filetes de la cabecera: bajo la cornisa y junto al hueco
    formas = {
        "pilar": [base, relieve, filete(fuera[0], 0, fuera[1], 16), filete(dentro[0], 0, dentro[1], 16)],
        "pilar_base": [base, relieve, filete(fuera[0], 0, fuera[1], 16), filete(dentro[0], 0, dentro[1], 16), zoclo],
        "cabecera": [base, relieve, cornisa, filete(-8, alto_sup, 16, 1.4), filete(-8, alto_inf, 16, 1.4)],
        # esquinas: el filete de fuera sube y voltea bajo la cornisa; el de dentro voltea a la altura del hueco
        "esquina_izq": [base, relieve, cornisa,
                        filete(fuera[0], 0, fuera[1], alto_sup + 1.4), filete(fuera[0], alto_sup, 8 - fuera[0], 1.4),
                        filete(dentro[0], 0, dentro[1], alto_inf + 1.4), filete(dentro[0], alto_inf, 8 - dentro[0], 1.4)],
        "esquina_der": [base, relieve, cornisa,
                        filete(-fuera[0] - fuera[1], 0, fuera[1], alto_sup + 1.4),
                        filete(-8, alto_sup, 8 - fuera[0], 1.4),
                        filete(-dentro[0] - dentro[1], 0, dentro[1], alto_inf + 1.4),
                        filete(-8, alto_inf, 8 - dentro[0], 1.4)],
    }
    geos = {}
    for nombre_forma, cub in formas.items():
        nombre = f"moldura_boca_{nombre_forma}"
        R.geo("fnaf1_" + nombre, geometria("geometry.fnaf1_" + nombre, 16, 16, [hueso("m", cub)]))
        geos[nombre_forma] = "geometry.fnaf1_" + nombre
    perms = []
    for pieza in range(5):
        for capa in range(3):
            if pieza in (0, 1):                          # los pilares son simétricos: la misma forma a los dos lados
                forma = "pilar_base" if capa == 0 else "pilar"
            else:
                forma = {2: "esquina_izq", 3: "esquina_der", 4: "cabecera"}[pieza]
            perms.append({"condition": f"q.block_state('fnaf1:pieza') == {pieza} && q.block_state('fnaf1:capa') == {capa}",
                          "components": {"minecraft:geometry": geos[forma],
                                         "minecraft:material_instances": {"*": mat(CAPAS_MURO[capa]),
                                                                          "canto": mat(clave_canto)}}})
    R.bloque("moldura_boca", bloque("fnaf1:moldura_boca", "Marco de Ladrillo del Escenario", geos["pilar"],
                                    {"*": mat(CAPAS_MURO[2]), "canto": mat(clave_canto)},
                                    coll=True, damp=15, estados={"fnaf1:pieza": [0, 1, 2, 3, 4], "fnaf1:capa": [0, 1, 2]},
                                    perms=perms, categoria="construction", seg=1.5))
    SONIDOS["fnaf1:moldura_boca"] = "stone"


# ─────────────────────────────────────────────────────────────
# Cabina del show (bastidor)
# ─────────────────────────────────────────────────────────────

GRIS_PANEL = (60, 60, 66)
NEGRO_EQUIPO = (30, 30, 34)


def _perilla(t, cx, cy, color):
    t.elipse(cx, cy, 1.7, 1.7, (16, 16, 18))
    t.elipse(cx, cy, 1.15, 1.15, color)
    t.pix(cx - 0.4, cy - 0.6, (236, 236, 236))


def _leds(t, x, y0, n, prendido, vertical=True):
    """Tira de LEDs verde -> amarillo -> rojo."""
    for k in range(n):
        f = k / max(1, n - 1)
        col = (70, 230, 90) if f < 0.6 else ((250, 210, 60) if f < 0.85 else (250, 70, 60))
        if not prendido or k > n * 0.7:
            col = tuple(int(c * 0.22) for c in col)
        if vertical:
            t.rect(x, y0 - k * 2, x + 1, y0 - k * 2, col)
        else:
            t.rect(x + k * 2, y0, x + k * 2, y0 + 1, col)


def _vumetro(t, x, y, prendido):
    """Vúmetro analógico 9x6 con aguja."""
    t.rect(x, y, x + 8, y + 5, (20, 20, 22))
    t.rect(x + 1, y + 1, x + 7, y + 4, (236, 220, 170) if prendido else (96, 90, 72))
    t.rect(x + 6, y + 1, x + 7, y + 1, (200, 60, 50))
    t.linea(x + 4, y + 4, x + 6 if prendido else x + 2, y + 1, (30, 26, 24))


def _atlas_consola(prendido):
    """64x64. Las regiones son iguales prendido o apagado (cambian luces, pantalla y vúmetros)."""
    A = Atlas(64, 64)
    frente = l_plastico(32, 20, 9800, NEGRO_EQUIPO)
    frente.rect(0, 1, 31, 1, ROJO_FRANJA[0])
    frente.rect(0, 2, 31, 2, ROJO_FRANJA[1])
    for y in range(8, 16, 2):
        frente.rect(5, y, 26, y, (14, 14, 16))
    frente.rect(0, 18, 31, 19, (18, 18, 20))
    A.reg("frente", 0, 0, 32, 20, frente)
    A.reg("lado", 32, 0, 16, 16, l_plastico(16, 16, 9801, NEGRO_EQUIPO, bisel=False))
    A.reg("canto", 48, 0, 8, 8, l_cromo(8, 8, 9802))
    for p in (0, 1):
        tapa = l_plastico(32, 18, 9803 + p, GRIS_PANEL, bisel=False)
        tapa.bisel(0, 0, 31, 17, 1.2, 0.75)
        colores = ((206, 52, 52), (246, 206, 70), (90, 190, 110), (90, 150, 230))
        if p == 0:                                         # cuatro canales: perillas arriba, faders abajo
            for k, cx in enumerate((4, 10, 16, 22)):
                _perilla(tapa, cx, 3, colores[k])
                tapa.rect(cx, 7, cx, 16, (18, 18, 20))
                cap = 9 + (k * 3) % 6
                tapa.rect(cx - 1, cap, cx + 1, cap + 1, (236, 236, 232))
            _leds(tapa, 27, 15, 7, prendido)
            _leds(tapa, 29, 15, 7, prendido and True)
        else:                                              # perillas, botones y el botón grande de SHOW
            for fila, cy in enumerate((3, 8)):
                for k, cx in enumerate((4, 9, 14)):
                    _perilla(tapa, cx, cy, colores[(k + fila) % 4])
            tapa.rect(19, 2, 29, 9, (24, 24, 26))
            tapa.rect(20, 3, 28, 8, (220, 50, 50) if prendido else (110, 30, 30))
            tapa.texto("SHOW", 20, 4, (255, 240, 230) if prendido else (170, 120, 110))
            for k, cx in enumerate(range(3, 30, 4)):
                tapa.rect(cx, 13, cx + 2, 15, colores[k % 4] if prendido else tuple(c // 3 for c in colores[k % 4]))
        A.reg(f"tapa_{p}", 0, 20 + p * 18, 32, 18, tapa)
    puente0 = T.Lienzo(32, 8, NEGRO_EQUIPO)
    _vumetro(puente0, 3, 1, prendido)
    _vumetro(puente0, 19, 1, prendido)
    A.reg("puente_0", 32, 16, 32, 8, puente0)
    puente1 = T.Lienzo(32, 8, NEGRO_EQUIPO)
    _leds(puente1, 3, 3, 13, prendido, vertical=False)
    A.reg("puente_1", 32, 24, 32, 8, puente1)
    pantalla = T.Lienzo(32, 24, (10, 22, 14) if prendido else (12, 14, 14))
    if prendido:
        for k, linea in enumerate(("SHOW", "12:00", "16:00")):
            pantalla.texto(linea, 4, 3 + k * 7, (110, 250, 140))
        pantalla.c[1::2] *= 0.8
    pantalla.rect(0, 0, 31, 0, (50, 50, 54))
    pantalla.rect(0, 23, 31, 23, (50, 50, 54))
    pantalla.rect(0, 0, 0, 23, (50, 50, 54))
    pantalla.rect(31, 0, 31, 23, (50, 50, 54))
    A.reg("pantalla", 32, 32, 32, 24, pantalla)
    casete = l_cromo(16, 8, 9806, vertical=False)
    casete.rect(3, 2, 12, 6, (24, 24, 26))
    for cx in (6, 10):
        casete.elipse(cx, 4, 1.2, 1.2, (210, 210, 210))
        casete.pix(cx, 4, (40, 40, 40))
    casete.pix(14, 2, (90, 240, 110) if prendido else (30, 60, 34))
    A.reg("casete", 0, 56, 16, 8, casete)
    A.reg("rojo", 16, 56, 8, 8, l_plastico(8, 8, 9807, ROJO_FRANJA[1]))
    foco = T.Lienzo(8, 8, (255, 228, 160) if prendido else (90, 84, 70))
    foco.elipse(3.5, 3.5, 2.2, 2.2, (255, 250, 228) if prendido else (110, 104, 90))
    A.reg("foco", 24, 56, 8, 8, foco)
    return A


def consola(R):
    A_on, A_off = _atlas_consola(True), _atlas_consola(False)
    clave_on = R.tex("consola_show_1", A_on.imagen())
    clave_off = R.tex("consola_show_0", A_off.imagen())
    A = A_on
    lado, canto = A["lado"], A["canto"]
    comunes = [
        C([-8, 0, -3], [16, 10, 11], caras(n=A["frente"], e=lado, w=lado, s=lado, d=lado)),
        C([-8, 10, -0.5], [16, 0.9, 6], todas(lado)),                     # cuña bajo la tapa inclinada
        C([-8, 10.9, 2.5], [16, 0.9, 3], todas(lado)),
        C([-8, 10, 5], [16, 5, 3], caras(u=lado, e=lado, w=lado, s=lado)),  # puente de medidores (atrás)
    ]
    geos = {}
    for p in (0, 1):
        cub = list(comunes)
        cub.append(C([-8, 10, -3], [16, 1.0, 8.2], caras(u=A[f"tapa_{p}"], n=canto, e=canto, w=canto, d=lado),
                     rot=[-14, 0, 0], piv=[0, 10, -3]))
        cub.append(C([-8, 10.01, 4.99], [16, 4.98, 0.02], caras(n=A[f"puente_{p}"])))
        if p == 0:                                                       # casetera sobre el puente
            cub.append(C([-6, 15, 4.2], [10, 2.4, 3.6], caras(n=A["casete"], u=canto, e=canto, w=canto, s=lado)))
            # audífonos colgados del costado del puente (gancho, diadema y almohadillas rojas)
            rojo = A["rojo"]
            cub += [C([-9.0, 13.0, 6.0], [1.0, 0.7, 1.4], todas(canto)),
                    C([-9.6, 10.0, 4.6], [0.7, 3.2, 0.7], todas(lado)),
                    C([-9.6, 10.0, 7.2], [0.7, 3.2, 0.7], todas(lado)),
                    C([-9.6, 12.9, 4.6], [0.7, 0.7, 3.3], todas(lado)),
                    C([-10.1, 8.2, 4.1], [1.5, 2.2, 1.7], todas(rojo)),
                    C([-10.1, 8.2, 6.9], [1.5, 2.2, 1.7], todas(rojo))]
        else:                                                            # monitorcito con el horario del show
            cub.append(C([-5, 15, 3], [10, 7, 5.5], caras(n=A["pantalla"], u=lado, e=lado, w=lado, s=lado, d=lado)))
            cub.append(C([-1.5, 14.8, 4.5], [3, 0.4, 3], todas(lado)))
            # lámpara de cuello de ganso en la esquina del puente
            cub += [C([5.4, 15, 5.0], [2.2, 0.6, 2.2], todas(canto)),
                    C([6.2, 15.6, 5.8], [0.6, 3.4, 0.6], todas(lado), rot=[-24, 0, 0], piv=[6.5, 15.6, 6.1]),
                    C([5.3, 18.2, 2.6], [2.4, 1.4, 2.4], caras(n=lado, s=lado, e=lado, w=lado, u=lado, d=A["foco"]),
                      rot=[18, 0, 0], piv=[6.5, 18.8, 3.8])]
        nombre = f"consola_show_{p}"
        R.geo("fnaf1_" + nombre, geometria("geometry.fnaf1_" + nombre, 64, 64, [hueso("c", cub)]))
        geos[p] = "geometry.fnaf1_" + nombre
    perms = []
    for p in (0, 1):
        for e in (0, 1):
            comps = {"minecraft:material_instances": {"*": mat(clave_on if e else clave_off)},
                     "minecraft:light_emission": 2 if e else 0}
            if p:
                comps["minecraft:geometry"] = geos[p]
            perms.append({"condition": f"q.block_state('fnaf1:pieza') == {p} && q.block_state('fnaf1:encendida') == {e}",
                          "components": comps})
    R.bloque("consola_show", bloque("fnaf1:consola_show", "Consola del Show", geos[0], {"*": mat(clave_on)},
                                    coll={"origin": [-8, 0, -3], "size": [16, 15, 11]},
                                    sel={"origin": [-8, 0, -3], "size": [16, 16, 11]}, luz=2,
                                    estados={"fnaf1:pieza": [0, 1], "fnaf1:encendida": [1, 0]}, perms=perms,
                                    seg=1.0))
    SONIDOS["fnaf1:consola_show"] = "metal"


def taburete(R):
    A = Atlas(32, 32)
    A.reg("vinil", 0, 0, 16, 16, l_cuero(16, 16, 9810, rgb=(42, 40, 46)))
    A.reg("rojo", 16, 0, 8, 8, l_plastico(8, 8, 9811, ROJO_FRANJA[1]))
    A.reg("cromo", 24, 0, 8, 8, l_cromo(8, 8, 9812))
    cr, v = A["cromo"], A["vinil"]
    cub = [
        C([-3.6, 0, -3.6], [7.2, 0.8, 7.2], todas(cr)),                    # base
        C([-0.6, 0.8, -0.6], [1.2, 6.0, 1.2], todas(cr)),                  # poste
        C([-2.6, 3.0, -0.3], [5.2, 0.4, 0.6], todas(cr)),                  # aro para los pies
        C([-0.3, 3.0, -2.6], [0.6, 0.4, 5.2], todas(cr)),
        C([-3.9, 6.8, -2.7], [7.8, 0.6, 5.4], todas(A["rojo"])),           # ribete rojo
        C([-2.7, 6.8, -3.9], [5.4, 0.6, 7.8], todas(A["rojo"])),
        C([-3.7, 7.4, -2.6], [7.4, 1.2, 5.2], caras(u=v, n=v, s=v, e=v, w=v)),   # asiento redondeado
        C([-2.6, 7.4, -3.7], [5.2, 1.2, 7.4], caras(u=v, n=v, s=v, e=v, w=v)),
    ]
    clave = R.tex("taburete_show", A.imagen())
    R.geo("fnaf1_taburete_show", geometria("geometry.fnaf1_taburete_show", 32, 32, [hueso("t", cub)]))
    R.bloque("taburete_show", bloque("fnaf1:taburete_show", "Banquito", "geometry.fnaf1_taburete_show",
                                     {"*": mat(clave)}, coll={"origin": [-3.9, 0, -3.9], "size": [7.8, 8.6, 7.8]},
                                     sel={"origin": [-3.9, 0, -3.9], "size": [7.8, 8.6, 7.8]},
                                     extra={"fnaf1:silla_cc": {}}, seg=0.6))
    SONIDOS["fnaf1:taburete_show"] = "metal"


def _frente_rack(pieza, prendido):
    t = T.Lienzo(32, 32, (20, 20, 23))
    for x0 in (0, 29):                                     # rieles con tornillos
        t.rect(x0, 0, x0 + 2, 31, (70, 72, 78))
        for y in range(2, 32, 5):
            t.pix(x0 + 1, y, (24, 24, 26))
    if pieza == 0:
        amp = l_plastico(24, 11, 9820, NEGRO_EQUIPO)       # amplificador
        t.pegar(amp, 4, 2)
        _perilla(t, 9, 7, (200, 200, 204))
        _perilla(t, 15, 7, (200, 200, 204))
        _leds(t, 20, 6, 4, prendido, vertical=False)
        _leds(t, 20, 9, 4, prendido, vertical=False)
        t.pix(26, 4, (250, 70, 60) if prendido else (60, 20, 20))
        cajon = l_plastico(24, 10, 9821, (40, 40, 44))      # cajón
        cajon.rect(9, 4, 14, 5, (150, 152, 158))
        t.pegar(cajon, 4, 15)
        for y in range(27, 31, 2):
            t.rect(5, y, 26, y, (12, 12, 14))
    else:
        deck = l_cromo(24, 9, 9822, vertical=False)        # casetera del show
        deck.rect(4, 2, 15, 7, (24, 24, 26))
        for cx in (7, 12):
            deck.elipse(cx, 4.5, 1.4, 1.4, (215, 215, 215))
            deck.pix(cx, 4, (40, 40, 40))
        deck.pix(20, 3, (90, 240, 110) if prendido else (30, 60, 34))
        deck.rect(18, 5, 21, 6, (40, 40, 44))
        t.pegar(deck, 4, 2)
        t.rect(4, 13, 27, 19, (34, 34, 38))                # panel de conexiones con cables
        for x in range(6, 27, 3):
            t.pix(x, 15, (12, 12, 12))
            t.pix(x, 17, (12, 12, 12))
        for (xa, xb, col) in ((6, 15, (206, 52, 52)), (9, 21, (246, 206, 70)), (12, 24, (90, 150, 230))):
            for k in range(xb - xa + 1):
                t.pix(xa + k, 18 + int(2.2 * math.sin(math.pi * k / (xb - xa))), col)
        eq = l_plastico(24, 9, 9823, NEGRO_EQUIPO)          # ecualizador
        for k, cx in enumerate(range(3, 22, 3)):
            eq.rect(cx, 1, cx, 7, (14, 14, 16))
            eq.rect(cx - 1, 2 + (k * 5) % 5, cx + 1, 3 + (k * 5) % 5, (230, 230, 226))
        t.pegar(eq, 4, 21)
        _leds(t, 22, 29, 3, prendido, vertical=False)
    return t


def rack(R):
    claves = {}
    for p in (0, 1):
        for e in (0, 1):
            claves[(p, e)] = R.tex(f"rack_show_{p}_{e}", _frente_rack(p, bool(e)).imagen())
    lado = l_plastico(16, 16, 9824, NEGRO_EQUIPO, bisel=False)
    for y in range(3, 14, 2):
        lado.rect(3, y, 12, y, (16, 16, 18))
    clave_lado = R.tex("rack_show_lado", lado.imagen())
    todo = (0, 0, 16, 16)
    cub = [C([-7, 0, -6], [14, 16, 13], caras(n=[todo, "cara"], s=todo, e=todo, w=todo, u=todo, d=todo))]
    R.geo("fnaf1_rack_show", geometria("geometry.fnaf1_rack_show", 16, 16, [hueso("r", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:pieza') == {p} && q.block_state('fnaf1:encendida') == {e}",
              "components": {"minecraft:material_instances": {"*": mat(clave_lado),
                                                              "cara": mat(claves[(p, e)], fd=False if e else None,
                                                                          ao=False if e else None)},
                             "minecraft:light_emission": 2 if e else 0}}
             for p in (0, 1) for e in (0, 1)]
    R.bloque("rack_show", bloque("fnaf1:rack_show", "Rack de Equipo del Show", "geometry.fnaf1_rack_show",
                                 {"*": mat(clave_lado), "cara": mat(claves[(0, 1)], fd=False, ao=False)},
                                 coll={"origin": [-7, 0, -6], "size": [14, 16, 13]},
                                 sel={"origin": [-7, 0, -6], "size": [14, 16, 13]}, luz=2,
                                 estados={"fnaf1:pieza": [0, 1], "fnaf1:encendida": [1, 0]}, perms=perms, seg=1.0))
    SONIDOS["fnaf1:rack_show"] = "metal"


def _cara_caja(w, h, seed, letrero=None):
    """Cara de caja de equipo: vinil negro, cantos de aluminio, esquineros, broches y letrero de plantilla."""
    t = T.Lienzo(w, h, (34, 34, 38))
    t.mult(0.9 + 0.14 * T.fbm(w, h, seed, base=4, octavas=2))
    t.ruido(3.0, seed + 1)
    for (x0, y0, x1, y1) in ((0, 0, w - 1, 0), (0, h - 1, w - 1, h - 1), (0, 0, 0, h - 1), (w - 1, 0, w - 1, h - 1)):
        t.rect(x0, y0, x1, y1, (170, 172, 178))
    for (cx, cy) in ((0, 0), (w - 2, 0), (0, h - 2), (w - 2, h - 2)):
        t.rect(cx, cy, cx + 1, cy + 1, (214, 216, 222))
    if letrero:
        ancho = T.ancho_texto(letrero)
        t.texto(letrero, (w - ancho) // 2, h // 2 - 2, (232, 224, 204))
        t.rect((w - ancho) // 2, h // 2 + 4, (w + ancho) // 2 - 1, h // 2 + 4, ROJO_FRANJA[0])
    return t


def cajas(R):
    A = Atlas(64, 64)
    A.reg("audio", 0, 0, 28, 20, _cara_caja(28, 20, 9830, "AUDIO"))
    A.reg("luces", 28, 0, 20, 12, _cara_caja(20, 12, 9831, "LUCES"))
    A.reg("lado", 0, 20, 24, 20, _cara_caja(24, 20, 9832))
    A.reg("lado_ch", 24, 20, 16, 12, _cara_caja(16, 12, 9833))
    A.reg("tapa", 40, 20, 24, 24, _cara_caja(24, 24, 9834))
    A.reg("broche", 48, 0, 8, 8, l_cromo(8, 8, 9835))
    clave = R.tex("caja_show", A.imagen())
    b = A["broche"]

    def caja(x0, y0, z0, w, h, d, frente, lado_reg):
        out = [C([x0, y0, z0], [w, h, d], caras(n=A[frente], s=A[lado_reg], e=A[lado_reg], w=A[lado_reg],
                                                 u=A["tapa"], d=A["tapa"]))]
        for xb in (x0 + 1.5, x0 + w - 2.5):                               # broches
            out.append(C([xb, y0 + h - 2.2, z0 - 0.3], [1.0, 1.4, 0.3], todas(b)))
        out.append(C([x0 + w / 2 - 1.8, y0 + h * 0.45, z0 - 0.5], [3.6, 0.6, 0.5], todas(b)))   # asa
        return out

    grande = caja(-7, 0, -6, 14, 10, 12, "audio", "lado")
    dos = caja(-7, 0, -6, 14, 9, 12, "audio", "lado") + caja(-5, 9, -4, 10, 6, 8, "luces", "lado_ch")
    geos = {}
    for v, cub in enumerate((grande, dos)):
        nombre = f"caja_show_{v}"
        R.geo("fnaf1_" + nombre, geometria("geometry.fnaf1_" + nombre, 64, 64, [hueso("c", cub)]))
        geos[v] = "geometry.fnaf1_" + nombre
    perms = [{"condition": "q.block_state('fnaf1:var') == 1",
              "components": {"minecraft:geometry": geos[1],
                             "minecraft:collision_box": {"origin": [-7, 0, -6], "size": [14, 15, 12]},
                             "minecraft:selection_box": {"origin": [-7, 0, -6], "size": [14, 15, 12]}}}]
    R.bloque("caja_show", bloque("fnaf1:caja_show", "Caja de Equipo", geos[0], {"*": mat(clave)},
                                 coll={"origin": [-7, 0, -6], "size": [14, 10, 12]},
                                 sel={"origin": [-7, 0, -6], "size": [14, 10, 12]},
                                 estados={"fnaf1:var": [0, 1]}, perms=perms, seg=0.8))
    SONIDOS["fnaf1:caja_show"] = "wood"


def tablero(R):
    t = l_plastico(20, 20, 9840, (122, 124, 130))
    t.bisel(0, 0, 19, 19, 1.2, 0.7)
    t.rect(2, 2, 17, 2, (90, 92, 98))
    etiquetas = ((206, 52, 52), (246, 206, 70), (90, 190, 110), (90, 150, 230), (236, 236, 232), (240, 140, 60))
    for k in range(6):
        cx = 4 + (k % 3) * 6
        cy = 5 + (k // 3) * 7
        t.rect(cx - 1, cy, cx + 1, cy + 3, (30, 30, 32))
        arriba = k in (0, 1, 3)
        t.rect(cx - 1, cy if arriba else cy + 2, cx + 1, (cy + 1) if arriba else cy + 3, (236, 236, 232))
        t.rect(cx - 2, cy + 5, cx + 2, cy + 5, etiquetas[k])
    t.elipse(16.5, 2.5, 1.2, 1.2, (220, 60, 50))
    A = Atlas(32, 32)
    A.reg("frente", 0, 0, 20, 20, t)
    A.reg("lado", 20, 0, 8, 8, l_plastico(8, 8, 9841, (100, 102, 108), bisel=False))
    clave = R.tex("tablero_luces", A.imagen())
    lado = A["lado"]
    cub = [C([-5, 3, 5.5], [10, 10, 2.5], caras(n=A["frente"], e=lado, w=lado, u=lado, d=lado)),
           C([-0.7, 13, 6.2], [1.4, 3, 1.4], todas(lado))]
    R.geo("fnaf1_tablero_luces", geometria("geometry.fnaf1_tablero_luces", 32, 32, [hueso("t", cub)]))
    R.bloque("tablero_luces", bloque("fnaf1:tablero_luces", "Tablero de Luces", "geometry.fnaf1_tablero_luces",
                                     {"*": mat(clave)}, sel=_pared([-5, 3, 5.5], [10, 10, 2.5]), seg=0.8))
    SONIDOS["fnaf1:tablero_luces"] = "metal"


def rollo_cable(R):
    A = Atlas(16, 16)
    cable = l_plastico(8, 8, 9850, (26, 26, 28), bisel=False)
    cable.rect(0, 3, 7, 3, (120, 26, 30))
    A.reg("cable", 0, 0, 8, 8, cable)
    A.reg("cromo", 8, 0, 8, 8, l_cromo(8, 8, 9851))
    clave = R.tex("rollo_cable", A.imagen())
    c, cr = A["cable"], A["cromo"]
    cub = [C([-0.6, 11.5, 3.5], [1.2, 1.2, 4.5], todas(cr))]                  # gancho en la pared
    centro_y, radio = 8.0, 3.3
    for k in range(8):                                                     # rollo: ocho tramos en anillo
        cub.append(C([-1.4, centro_y + radio - 0.7, 3.0], [2.8, 1.4, 1.6], todas(c), rot=[0, 0, k * 45],
                     piv=[0, centro_y, 3.8]))
    cub.append(C([1.2, 1.6, 3.2], [1.0, 3.8, 1.0], todas(c)))                # punta que cuelga
    cub.append(C([1.1, 0.6, 3.1], [1.2, 1.0, 1.2], todas(cr)))               # clavija
    R.geo("fnaf1_rollo_cable", geometria("geometry.fnaf1_rollo_cable", 16, 16, [hueso("r", cub)]))
    R.bloque("rollo_cable", bloque("fnaf1:rollo_cable", "Rollo de Cable", "geometry.fnaf1_rollo_cable",
                                   {"*": mat(clave)}, sel=_pared([-4.5, 0.6, 2.5], [9, 12, 5.5]), seg=0.3))
    SONIDOS["fnaf1:rollo_cable"] = "cloth"


# ─────────────────────────────────────────────────────────────
# Más detalle para la cabina: corcho, EN FUNCIÓN, reloj, reflector de pie, cables y canaleta
# ─────────────────────────────────────────────────────────────

def _hoja(t, x, y, w, h, titulo, renglones, color_titulo=ROJO_FRANJA[0], papel=(236, 232, 218)):
    t.rect(x + 1, y + 1, x + w, y + h, (40, 30, 20))                     # sombrita
    t.rect(x, y, x + w - 1, y + h - 1, papel)
    if titulo:
        t.texto(titulo, x + 1, y + 1, color_titulo)
    for k in range(renglones):
        yy = y + (7 if titulo else 2) + k * 2
        if yy < y + h - 1:
            t.rect(x + 1, yy, x + w - 2 - (k * 3) % 5, yy, (120, 118, 112))


def _chinche(t, x, y, color):
    t.rect(x, y, x + 1, y + 1, color)
    t.pix(x, y, tuple(min(255, c + 70) for c in color))


def _corcho(pieza):
    """Corcho 32x24 por pieza (2 de ancho): programa del show, foto de la banda, notas y lista de canciones."""
    t = T.Lienzo(32, 24, (168, 122, 78))
    t.mult(0.86 + 0.24 * T.fbm(32, 24, 9900 + pieza, base=4, octavas=3))
    rng = np.random.default_rng(9910 + pieza)
    for _ in range(60):                                                   # grumos del corcho
        t.pix(int(rng.integers(0, 32)), int(rng.integers(0, 24)), (120, 84, 50), t=0.6)
    if pieza == 0:
        _hoja(t, 2, 2, 15, 19, "SHOW", 6)
        t.rect(20, 3, 30, 12, (240, 238, 232))                            # foto instantánea del escenario
        t.rect(21, 4, 29, 9, (40, 22, 60))
        for k, cx in enumerate((23, 25, 27)):
            t.rect(cx, 6, cx, 8, ((120, 86, 56), (98, 90, 140), (214, 170, 70))[k])
            t.pix(cx, 5, ((120, 86, 56), (98, 90, 140), (214, 170, 70))[k])
        t.rect(20, 14, 27, 20, (250, 222, 90))                            # notita amarilla
        t.rect(21, 16, 26, 16, (150, 120, 40))
        t.rect(21, 18, 25, 18, (150, 120, 40))
        _chinche(t, 8, 2, (206, 52, 52))
        _chinche(t, 24, 3, (90, 150, 230))
        _chinche(t, 23, 14, (90, 190, 110))
    else:
        _hoja(t, 2, 3, 14, 18, "LISTA", 6)
        t.rect(19, 2, 30, 10, (236, 232, 218))                            # aviso: no tocar los cables
        t.texto("NO", 20, 3, ROJO_FRANJA[0])
        t.rect(20, 9, 29, 9, ROJO_FRANJA[0])
        t.rect(19, 13, 29, 21, (240, 238, 232))                           # calendario
        t.rect(19, 13, 29, 14, ROJO_FRANJA[0])
        for k in range(12):
            t.pix(20 + (k % 4) * 2 + 1, 16 + (k // 4) * 2, (90, 90, 96))
        t.linea(23, 15, 26, 21, (206, 52, 52))                            # una fecha tachada
        _chinche(t, 8, 3, (246, 206, 70))
        _chinche(t, 24, 2, (206, 52, 52))
        _chinche(t, 24, 13, (90, 150, 230))
    return t


def corcho(R):
    A = Atlas(64, 64)
    for p in (0, 1):
        A.reg(f"corcho_{p}", p * 32, 0, 32, 24, _corcho(p))
    A.reg("marco", 0, 24, 16, 8, l_plastico(16, 8, 9920, (34, 30, 28)))
    clave = R.tex("corcho_show", A.imagen())
    m = A["marco"]
    geos = {}
    for p in (0, 1):
        cub = [C([-8, 2, 6.6], [16, 12, 1.0], caras(n=A[f"corcho_{p}"], u=m, d=m)),
               C([-8, 13.4, 5.8], [16, 0.8, 2.2], todas(m)),             # marco arriba y abajo
               C([-8, 1.6, 5.8], [16, 0.8, 2.2], todas(m))]
        x_lado = -8 if p == 0 else 7.2                                    # marco del extremo (izq. o der.)
        cub.append(C([x_lado, 1.6, 5.8], [0.8, 12.6, 2.2], todas(m)))
        nombre = f"corcho_show_{p}"
        R.geo("fnaf1_" + nombre, geometria("geometry.fnaf1_" + nombre, 64, 64, [hueso("c", cub)]))
        geos[p] = "geometry.fnaf1_" + nombre
    perms = [{"condition": "q.block_state('fnaf1:pieza') == 1", "components": {"minecraft:geometry": geos[1]}}]
    R.bloque("corcho_show", bloque("fnaf1:corcho_show", "Corcho de la Cabina", geos[0], {"*": mat(clave)},
                                   sel=_pared([-8, 1.6, 5.8], [16, 12.6, 2.2]), estados={"fnaf1:pieza": [0, 1]},
                                   perms=perms, seg=0.4))
    SONIDOS["fnaf1:corcho_show"] = "wood"


def letrero_funcion(R):
    """Cajita 'EN FUNCION' sobre la puerta de la cabina (2 piezas). Se prende con las luces del escenario."""
    texs = {}
    for e in (0, 1):
        t = T.Lienzo(64, 16, (34, 30, 34))
        t.rect(2, 2, 61, 13, (200, 30, 36) if e else (70, 16, 20))
        texto = "EN FUNCION"
        w = T.ancho_texto(texto)
        t.texto(texto, (64 - w) // 2, 5, (255, 244, 236) if e else (130, 70, 70))
        t.pix((64 - w) // 2 + T.ancho_texto("EN FUNCI") + 1, 3, (255, 244, 236) if e else (130, 70, 70))   # acento
        t.bisel(0, 0, 63, 15, 1.2, 0.7)
        t.bisel(2, 2, 61, 13, 0.8, 1.1)
        for p in (0, 1):
            tr = T.Lienzo(32, 16)
            tr.c = t.c[:, p * 32:(p + 1) * 32].copy()
            tr.a = t.a[:, p * 32:(p + 1) * 32].copy()
            texs[(p, e)] = R.tex(f"letrero_funcion_{p}_{e}", tr.imagen())
    caja = l_plastico(8, 8, 9930, (34, 30, 34))
    clave_caja = R.tex("letrero_funcion_caja", caja.imagen())
    todo = (0, 0, 16, 16)
    cub = [C([-8, 4, 4.5], [16, 8, 3.5], caras(n=[todo, "cara"], u=todo, d=todo, e=todo, w=todo))]
    R.geo("fnaf1_letrero_funcion", geometria("geometry.fnaf1_letrero_funcion", 16, 16, [hueso("l", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:pieza') == {p} && q.block_state('fnaf1:encendida') == {e}",
              "components": {"minecraft:material_instances": {"*": mat(clave_caja),
                                                              "cara": mat(texs[(p, e)], fd=False if e else None,
                                                                          ao=False if e else None)},
                             "minecraft:light_emission": 3 if e else 0}} for p in (0, 1) for e in (0, 1)]
    R.bloque("letrero_funcion", bloque("fnaf1:letrero_funcion", "Letrero En Funcion", "geometry.fnaf1_letrero_funcion",
                                       {"*": mat(clave_caja), "cara": mat(texs[(0, 1)], fd=False, ao=False)}, luz=3,
                                       sel=_pared([-8, 4, 4.5], [16, 8, 3.5]),
                                       estados={"fnaf1:pieza": [0, 1], "fnaf1:encendida": [1, 0]}, perms=perms, seg=0.4))
    SONIDOS["fnaf1:letrero_funcion"] = "metal"


def reloj(R):
    t = T.Lienzo(16, 16, (34, 32, 36))
    t.elipse(7.5, 7.5, 7.4, 7.4, (40, 38, 44))
    t.elipse(7.5, 7.5, 6.4, 6.4, (238, 232, 214))
    for k in range(12):                                                   # marcas de las horas
        ang = k * math.pi / 6
        t.pix(7.5 + 5.4 * math.sin(ang), 7.5 - 5.4 * math.cos(ang), (40, 38, 44))
    t.linea(7.5, 7.5, 7.5, 3.2, (30, 30, 34))                             # las doce en punto
    t.linea(7.5, 7.5, 7.5, 2.0, (30, 30, 34))
    t.linea(7.5, 7.5, 10.0, 10.5, ROJO_FRANJA[0])                         # segundero rojo
    t.pix(7.5, 7.5, ROJO_FRANJA[0])
    A = Atlas(32, 16)
    A.reg("cara", 0, 0, 16, 16, t)
    A.reg("aro", 16, 0, 8, 8, l_plastico(8, 8, 9940, (40, 38, 44)))
    clave = R.tex("reloj_cabina", A.imagen())
    aro = A["aro"]
    cub = [C([-4.5, 4.5, 6.4], [9, 9, 1.6], caras(n=A["cara"], e=aro, w=aro, u=aro, d=aro)),
           C([-3.4, 3.4, 6.6], [6.8, 11.2, 1.4], caras(n=aro, e=aro, w=aro, u=aro, d=aro)),   # aro octagonal
           C([-5.6, 5.6, 6.6], [11.2, 6.8, 1.4], caras(n=aro, e=aro, w=aro, u=aro, d=aro))]
    R.geo("fnaf1_reloj_cabina", geometria("geometry.fnaf1_reloj_cabina", 32, 16, [hueso("r", cub)]))
    R.bloque("reloj_cabina", bloque("fnaf1:reloj_cabina", "Reloj de Pared", "geometry.fnaf1_reloj_cabina",
                                    {"*": mat(clave)}, sel=_pared([-5.6, 3.4, 6.4], [11.2, 11.2, 1.6]), seg=0.3))
    SONIDOS["fnaf1:reloj_cabina"] = "metal"


def reflector_pie(R):
    """Reflector de seguimiento guardado en su tripié, apuntando al techo."""
    A = Atlas(32, 32)
    A.reg("negro", 0, 0, 8, 8, l_plastico(8, 8, 9950, NEGRO_EQUIPO))
    A.reg("cromo", 8, 0, 8, 8, l_cromo(8, 8, 9951))
    lente = T.Lienzo(8, 8, (200, 206, 214))
    lente.elipse(3.5, 3.5, 3.0, 3.0, (232, 238, 244))
    lente.elipse(2.5, 2.5, 1.0, 1.0, (255, 255, 255))
    A.reg("lente", 16, 0, 8, 8, lente)
    cuerpo = l_plastico(16, 8, 9952, NEGRO_EQUIPO)
    for x in range(2, 14, 3):
        cuerpo.rect(x, 2, x, 5, (16, 16, 18))                            # rejilla de ventilación
    A.reg("cuerpo", 0, 8, 16, 8, cuerpo)
    clave = R.tex("reflector_pie", A.imagen())
    n, cr = A["negro"], A["cromo"]
    cub = [C([-0.6, 0.2, -0.6], [1.2, 12, 1.2], todas(cr))]               # poste
    for ang in (0, 120, 240):                                              # patas del tripié
        cub.append(C([-0.4, 0, -0.4], [0.8, 8.0, 0.8], todas(n), rot=[32, ang, 0], piv=[0, 6.8, 0]))
    cub.append(C([-3.6, 12, -0.4], [7.2, 0.8, 0.8], todas(n)))             # horquilla
    for x in (-3.6, 2.8):
        cub.append(C([x, 12, -0.4], [0.8, 4.0, 0.8], todas(n)))
    cub.append(C([-2.6, 13.4, -6.0], [5.2, 5.2, 11.0], caras(n=A["lente"], s=n, e=A["cuerpo"], w=A["cuerpo"],
                                                            u=A["cuerpo"], d=n), rot=[-28, 0, 0], piv=[0, 16, 0]))
    cub.append(C([-3.0, 13.0, -6.6], [6.0, 6.0, 1.0], caras(s=n, e=n, w=n, u=n, d=n), rot=[-28, 0, 0], piv=[0, 16, 0]))
    R.geo("fnaf1_reflector_pie", geometria("geometry.fnaf1_reflector_pie", 32, 32, [hueso("r", cub)]))
    R.bloque("reflector_pie", bloque("fnaf1:reflector_pie", "Reflector de Seguimiento", "geometry.fnaf1_reflector_pie",
                                     {"*": mat(clave)}, coll={"origin": [-3, 0, -3], "size": [6, 16, 6]},
                                     sel={"origin": [-4, 0, -6], "size": [8, 16, 12]}, seg=0.8))
    SONIDOS["fnaf1:reflector_pie"] = "metal"


def cables_piso(R):
    """Tres cables tendidos por el piso (centrados en la celda, a lo largo del eje norte-sur)."""
    A = Atlas(16, 16)
    for k, col in enumerate(((26, 26, 28), (150, 28, 34), (40, 40, 44))):
        A.reg(f"c{k}", k * 4, 0, 4, 4, l_plastico(4, 4, 9960 + k, col, bisel=False))
    clave = R.tex("cables_piso", A.imagen())
    cub = []
    for k, (x, curva) in enumerate(((-1.6, 0.0), (0.0, 0.6), (1.6, -0.4))):
        for s in range(4):                                                 # tramos con una ondita
            dx = curva * math.sin(s * 1.3 + k)
            cub.append(C([x + dx - 0.4, 0, -8 + s * 4], [0.8, 0.8, 4.0], todas(A[f"c{k}"])))
    R.geo("fnaf1_cables_piso", geometria("geometry.fnaf1_cables_piso", 16, 16, [hueso("c", cub)]))
    R.bloque("cables_piso", bloque("fnaf1:cables_piso", "Cables en el Piso", "geometry.fnaf1_cables_piso",
                                   {"*": mat(clave)}, sel={"origin": [-3, 0, -8], "size": [6, 1, 16]}, rotar=False,
                                   seg=0.2))
    SONIDOS["fnaf1:cables_piso"] = "cloth"


def canaleta(R):
    """Canaleta de escalerilla colgada del techo con su manojo de cables (a lo largo del eje norte-sur)."""
    A = Atlas(32, 16)
    A.reg("riel", 0, 0, 8, 8, l_cromo(8, 8, 9970))
    A.reg("negro", 8, 0, 8, 8, l_plastico(8, 8, 9971, (26, 26, 28), bisel=False))
    A.reg("rojo", 16, 0, 8, 8, l_plastico(8, 8, 9972, ROJO_FRANJA[1], bisel=False))
    clave = R.tex("canaleta_show", A.imagen())
    r, n, ro = A["riel"], A["negro"], A["rojo"]
    cub = [C([-4.0, 9.0, -8], [0.8, 2.0, 16], todas(r)), C([3.2, 9.0, -8], [0.8, 2.0, 16], todas(r))]
    for z in (-6, -2, 2, 6):                                               # travesaños
        cub.append(C([-4.0, 9.0, z - 0.4], [8.0, 0.5, 0.8], todas(r)))
    cub.append(C([-0.4, 11.0, -0.4], [0.8, 5.0, 0.8], todas(r)))           # varilla al techo
    cub.append(C([-3.0, 9.5, -8], [3.2, 1.6, 16], todas(n)))              # manojo de cables
    cub.append(C([0.4, 9.5, -8], [2.4, 1.2, 16], todas(ro)))
    R.geo("fnaf1_canaleta_show", geometria("geometry.fnaf1_canaleta_show", 32, 16, [hueso("b", cub)]))
    R.bloque("canaleta_show", bloque("fnaf1:canaleta_show", "Canaleta de Cables", "geometry.fnaf1_canaleta_show",
                                      {"*": mat(clave)}, sel={"origin": [-4, 9, -8], "size": [8, 7, 16]}, rotar=False,
                                      seg=0.4))
    SONIDOS["fnaf1:canaleta_show"] = "metal"


# ─────────────────────────────────────────────────────────────
# Bocinas del escenario: torre (caja de bajos + caja chica arriba) y monitor de piso chiquito
# ─────────────────────────────────────────────────────────────

def _rejilla(t, x0, y0, x1, y1, base=(18, 18, 20)):
    """Rejilla de metal perforado: puntitos regulares sobre negro."""
    t.rect(x0, y0, x1, y1, base)
    for y in range(y0 + 1, y1, 2):
        for x in range(x0 + (y // 2) % 2, x1, 2):
            t.pix(x, y, (44, 44, 48))


def _cono_bocina(t, cx, cy, r):
    """Cono visto a través de la rejilla: aro de goma, cono con luz de un lado y tapa al centro."""
    for k in range(int(r * 10), 0, -1):
        rr = k / 10.0
        f = rr / r
        if f > 0.86:
            col = (52, 52, 56)                                   # aro de goma
        else:
            col = tuple(int(c * (0.55 + 0.45 * (1 - f))) for c in (64, 64, 70))
        t.elipse(cx, cy, rr, rr, col)
    t.elipse(cx, cy, r * 0.28, r * 0.28, (86, 88, 94))           # tapa contra polvo
    t.pix(cx - r * 0.35, cy - r * 0.45, (110, 112, 118))         # reflejo


def _bocinas_atlas():
    A = Atlas(64, 64)
    vinil = l_plastico(16, 16, 9600, (26, 26, 29), bisel=False)
    vinil.ruido(3.0, 9601)
    A.reg("vinil", 0, 0, 16, 16, vinil)
    lado = l_plastico(16, 16, 9602, (26, 26, 29), bisel=False)
    lado.ruido(3.0, 9603)
    lado.rect(4, 5, 11, 8, (12, 12, 14))                         # asa empotrada
    lado.rect(5, 6, 10, 6, (70, 72, 78))
    A.reg("lado", 16, 0, 16, 16, lado)
    bajo = T.Lienzo(30, 26, (26, 26, 29))
    _rejilla(bajo, 1, 1, 28, 24)
    _cono_bocina(bajo, 14.5, 11.0, 9.0)
    for x0 in (4, 21):                                           # puertos de bajos
        bajo.rect(x0, 21, x0 + 4, 22, (6, 6, 8))
    bajo.bisel(0, 0, 29, 25, 1.18, 0.7)
    A.reg("frente_bajo", 0, 16, 30, 26, bajo)
    alto = T.Lienzo(24, 18, (26, 26, 29))
    _rejilla(alto, 1, 1, 22, 16)
    alto.rect(5, 2, 18, 7, (30, 30, 34))                         # bocina de corneta (agudos)
    alto.rect(8, 3, 15, 6, (14, 14, 16))
    alto.rect(10, 4, 13, 5, (6, 6, 8))
    _cono_bocina(alto, 11.5, 12.0, 3.8)
    alto.bisel(0, 0, 23, 17, 1.18, 0.7)
    A.reg("frente_alto", 30, 16, 24, 18, alto)
    mon = T.Lienzo(28, 16, (26, 26, 29))
    _rejilla(mon, 1, 1, 26, 14)
    _cono_bocina(mon, 8.5, 8.0, 5.2)
    mon.rect(16, 4, 24, 11, (30, 30, 34))
    mon.rect(18, 6, 22, 9, (10, 10, 12))
    mon.bisel(0, 0, 27, 15, 1.18, 0.7)
    A.reg("frente_monitor", 0, 42, 28, 16, mon)
    A.reg("cromo", 32, 0, 8, 8, l_cromo(8, 8, 9604))
    return A


def bocinas_show(R):
    A = _bocinas_atlas()
    clave = R.tex("bocina_show", A.imagen())
    v, ld, cr = A["vinil"], A["lado"], A["cromo"]

    def esquinas(x0, y0, z0, w, h):
        return [C([x, y, z0 - 0.3], [1.3, 1.3, 1.3], todas(cr)) for x in (x0 - 0.3, x0 + w - 1.0)
                for y in (y0 - 0.2, y0 + h - 1.1)]

    torre = [C([-7.5, 0, -6], [15, 13, 12], caras(n=A["frente_bajo"], s=v, e=ld, w=ld, u=v, d=v))]
    torre += esquinas(-7.5, 0, -6, 15, 13)
    torre.append(C([-6, 13, -4.5], [12, 9, 10], caras(n=A["frente_alto"], s=v, e=v, w=v, u=v, d=v),
                   rot=[-5, 0, 0], piv=[0, 13, 0]))
    torre += [C([x, y, -4.8], [1.1, 1.1, 1.1], todas(cr), rot=[-5, 0, 0], piv=[0, 13, 0])
              for x in (-6.2, 5.1) for y in (12.9, 20.9)]
    monitor = [C([-7, 0, -3.5], [14, 4.5, 8.5], caras(n=v, s=v, e=ld, w=ld, u=v, d=v)),
               C([-7, 0, -5.5], [14, 8, 2.6], caras(n=A["frente_monitor"], s=v, e=v, w=v, u=v, d=v),
                 rot=[32, 0, 0], piv=[0, 0, -5.5]),
               C([-6.6, 4.5, 3.2], [13.2, 0.8, 1.2], todas(cr))]          # asa trasera
    geos = {}
    for var, cub in enumerate((torre, monitor)):
        nombre = f"bocina_show_{var}"
        R.geo("fnaf1_" + nombre, geometria("geometry.fnaf1_" + nombre, 64, 64, [hueso("b", cub)]))
        geos[var] = "geometry.fnaf1_" + nombre
    perms = [{"condition": "q.block_state('fnaf1:var') == 1",
              "components": {"minecraft:geometry": geos[1],
                             "minecraft:collision_box": {"origin": [-7, 0, -5.5], "size": [14, 8, 10.5]},
                             "minecraft:selection_box": {"origin": [-7, 0, -5.5], "size": [14, 8, 10.5]}}}]
    R.bloque("bocina_show", bloque("fnaf1:bocina_show", "Bocina del Show", geos[0], {"*": mat(clave)},
                                   coll={"origin": [-7.5, 0, -6], "size": [15, 16, 12]},
                                   sel={"origin": [-7.5, 0, -6], "size": [15, 16, 12]},
                                   estados={"fnaf1:var": [0, 1]}, perms=perms, seg=0.8))
    SONIDOS["fnaf1:bocina_show"] = "wood"


def construir(R):
    bocinas_show(R)
    tarima(R)
    telon(R)
    cortina_lateral(R)
    marco(R)
    moldura(R)
    consola(R)
    taburete(R)
    rack(R)
    cajas(R)
    tablero(R)
    rollo_cable(R)
    corcho(R)
    letrero_funcion(R)
    reloj(R)
    reflector_pie(R)
    cables_piso(R)
    canaleta(R)


def main():
    import fnaf1_oficina_v9 as OF
    R = Registro()
    construir(R)
    OF.SONIDO_BLOQUE.update(SONIDOS)
    OF.escribir(R)
    print(f"Escenario v5: {len(R.bp)} bloques | {len([k for k in R.rp if k.startswith('models/')])} geometrías | "
          f"{len(R.terrain)} texturas | {len(R.flip)} animadas")


if __name__ == "__main__":
    main()
