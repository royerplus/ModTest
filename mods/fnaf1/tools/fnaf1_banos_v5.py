"""
Baños v5 de la pizzería: azulejos, piso de mosaico, cubículos con inodoro (te puedes sentar y jalar la palanca),
puertas de cubículo animadas (abren con un vaivén y rebotan al chocar con su tope), lavabos que echan agua,
secadores de manos, mingitorios y sus sonidos. Todo es de diseño propio.

    python tools/fnaf1_banos_v5.py            # genera bloques, entidad, animaciones y sonidos en mod-fnaf1
    python tools/fnaf1_banos_v5.py --hoja X   # además guarda una vista previa de las piezas en X
"""

import json
import math
import os
import sys
import tempfile

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import fnaf1_v9_tex as T  # noqa: E402
from fnaf1_v9_modelos import (  # noqa: E402
    Atlas, C, todas, caras, hueso, geometria, bloque, mat, Registro, CARA_ESTADO,
    l_acero, l_plastico, l_cromo,
)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
RP = os.path.join(MOD, "RP")
BP = os.path.join(MOD, "BP")
SONIDOS = {}

AZUL = (70, 150, 170)          # franja de azulejo turquesa
CREMA = (226, 224, 212)


def _pared(o, s):
    return {"origin": [round(v, 3) for v in o], "size": [round(v, 3) for v in s]}


def _ceramica(w, h, seed, rgb=(234, 236, 232)):
    t = T.Lienzo(w, h, rgb)
    t.mult(0.95 + 0.07 * T.fbm(w, h, seed, base=2, octavas=3))
    t.ruido(1.2, seed + 1)
    t.bisel(0, 0, w - 1, h - 1, 1.05, 0.82)
    return t


def _azulejos(seed, franja=False, var=0):
    """Azulejo 4x4 con junta gris. y=1: azulejo blanco con zoclo sanitario oscuro al pie.
    y=2: azulejo blanco abajo, franja turquesa, remate redondeado y pintura arriba (~1.65 m)."""
    t = T.Lienzo(32, 32, CREMA)
    t.mult(0.95 + 0.08 * T.fbm(32, 32, seed, base=2, octavas=3))
    rng = np.random.default_rng(seed + 1)
    y_tiles = 20 if franja else 0
    for ty in range(y_tiles, 32, 4):
        for tx in range(0, 32, 4):
            t.mult(0.96 + rng.uniform(0, 0.07), tx, ty, tx + 3, ty + 3)
            t.pix(tx, ty, (250, 250, 246), t=0.5)                   # brillo de esquina
    for k in range(0, 32, 4):
        t.rect(k + 3, y_tiles, k + 3, 31, (150, 150, 142))
    for k in range(y_tiles, 32, 4):
        t.rect(0, k + 3, 31, k + 3, (150, 150, 142))
    if franja:
        t.rect(0, 0, 31, 10, (190, 198, 190))                       # pintura
        t.mult(0.93 + 0.1 * T.fbm(32, 11, seed + 5, base=2, octavas=3), 0, 0, 31, 10)
        t.rect(0, 11, 31, 11, (238, 238, 232))                      # remate
        t.rect(0, 12, 31, 12, (128, 130, 124))
        t.rect(0, 13, 31, 19, AZUL)                                 # franja turquesa
        for k in range(0, 32, 4):
            t.rect(k + 3, 13, k + 3, 19, (40, 90, 104))
        t.rect(0, 16, 31, 16, (40, 90, 104))
    else:
        t.rect(0, 28, 31, 28, (90, 94, 96))
        t.rect(0, 29, 31, 31, (60, 64, 66))                         # zoclo sanitario
    g = np.clip((np.arange(32)[:, None] - 18) / 14.0, 0, 1) * 0.16 * T.fbm(32, 32, seed + 3, base=3)
    if not franja:
        t.mezclar(0, 0, 31, 31, (90, 84, 64), g)                    # suciedad de junta cerca del piso
    if var == 1:     # azulejo estrellado
        for (x0, y0, x1, y1) in ((9, 22, 12, 26), (12, 26, 10, 29), (12, 26, 14, 29)):
            t.lineamul(x0, y0, x1, y1, 0.55)
    elif var == 2:   # mancha amarillenta de humedad
        t.manchas(seed + 4, 1, (196, 176, 120), 0.3, radio=(4, 7), zona=(4, 20, 28, 30))
    return t


def _pintura(seed, var=0):
    t = T.Lienzo(32, 32, (190, 198, 190))
    t.mult(0.93 + 0.1 * T.fbm(32, 32, seed, base=2, octavas=4))
    t.ruido(1.6, seed + 1)
    if var == 1:
        rng = np.random.default_rng(seed + 2)
        x = rng.uniform(6, 26)
        for y in range(0, 22):
            t.pix(x + math.sin(y * 0.5) * 0.6, y, (150, 140, 110), t=0.35 * (1 - y / 22))
    elif var == 2:
        t.rayones(seed + 3, 6, f=0.82, largo=(2, 5), zona=(0, 20, 31, 31))
    return t


def _mosaico(seed, var=0):
    t = T.Lienzo(32, 32, (214, 216, 210))
    rng = np.random.default_rng(seed)
    for ty in range(0, 32, 2):
        for tx in range(0, 32, 2):
            f = rng.uniform(0.9, 1.06)
            if rng.random() < 0.05:
                t.mezclar(tx, ty, tx + 1, ty + 1, (110, 160, 172), 0.6)   # teselas turquesas sueltas
            t.mult(f, tx, ty, tx + 1, ty + 1)
    for k in range(0, 32, 2):
        t.mult(0.82, k, 0, k, 31)
        t.mult(0.82, 0, k, 31, k)
    t.manchas(seed + 1, 2, (150, 140, 110), 0.15, radio=(3, 6))
    if var == 1:   # coladera
        t.elipse(15.5, 15.5, 5, 5, (120, 124, 126))
        t.elipse(15.5, 15.5, 4, 4, (70, 72, 74))
        for k in range(11, 21, 2):
            t.rect(k, 12, k, 19, (150, 154, 156))
        t.manchas(seed + 2, 1, (90, 80, 60), 0.3, radio=(5, 7))
    return t


def _muro_bano(R, archivo, nombre, claves, exterior):
    perms = []
    for v, clave in enumerate(claves):
        for cid, cara in CARA_ESTADO.items():
            mi = {"*": mat(clave)} if cara is None else {"*": mat(exterior), cara: mat(clave)}
            perms.append({"condition": f"q.block_state('fnaf1:var') == {v} && q.block_state('fnaf1:cara') == {cid}",
                          "components": {"minecraft:material_instances": mi}})
    blk = bloque("fnaf1:" + archivo, nombre, "minecraft:geometry.full_block", {"*": mat(claves[0])},
                 coll=True, damp=15, rotar=False, estados={"fnaf1:var": list(range(len(claves))), "fnaf1:cara": [0, 1, 2, 3, 4]},
                 perms=perms, categoria="construction", seg=1.5)
    R.bloque(archivo, blk)
    SONIDOS["fnaf1:" + archivo] = "stone"


def superficies(R):
    _muro_bano(R, "azulejo_bano", "Azulejo de Bano", [R.tex(f"azulejo_bano_{v}", _azulejos(7000 + v, var=v).imagen())
                                                       for v in range(3)], "fnaf1_zocalo_pizzeria")
    _muro_bano(R, "azulejo_franja", "Azulejo de Bano con Franja",
               [R.tex(f"azulejo_franja_{v}", _azulejos(7010 + v, franja=True, var=v).imagen()) for v in range(3)],
               "fnaf1_pared_pizzeria")
    _muro_bano(R, "pintura_bano", "Muro Pintado de Bano",
               [R.tex(f"pintura_bano_{v}", _pintura(7020 + v, v).imagen()) for v in range(3)], "fnaf1_pared_oscura")
    claves = [R.tex(f"piso_bano_{v}", _mosaico(7030 + v, v).imagen()) for v in range(2)]
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(k)}}} for v, k in enumerate(claves)]
    R.bloque("piso_bano", bloque("fnaf1:piso_bano", "Piso de Mosaico de Bano", "minecraft:geometry.full_block",
                                 {"*": mat(claves[0])}, coll=True, damp=15, rotar=False,
                                 estados={"fnaf1:var": [0, 1]}, perms=perms, categoria="construction", seg=1.5))
    SONIDOS["fnaf1:piso_bano"] = "stone"


# ─────────────────────────────────────────────────────────────
# Cubículo con inodoro (pieza 0) y parte alta de las mamparas (pieza 1)
# ─────────────────────────────────────────────────────────────

def _agua(cuadros=1, seed=7100, remolino=False):
    out = []
    for i in range(cuadros):
        t = T.Lienzo(16, 16, (150, 186, 196), a=210)
        yy, xx = np.mgrid[0:16, 0:16]
        ang = np.arctan2(yy - 7.5, xx - 7.5)
        r = np.sqrt((xx - 7.5) ** 2 + (yy - 7.5) ** 2)
        if remolino:
            ondas = 0.5 + 0.5 * np.sin(ang * 3 + r * 0.9 - i * 0.8)
            t.c *= (0.75 + 0.35 * ondas)[..., None]
            t.mezclar(0, 0, 15, 15, (240, 250, 252), np.clip(1 - r / 3.5, 0, 1) * 0.7)
        else:
            t.c *= (0.9 + 0.1 * np.sin(r * 1.3))[..., None]
        out.append(t)
    return out


def cubiculo(R):
    A = Atlas(64, 64)
    panel = l_plastico(32, 32, 7200, (150, 172, 186), bisel=False)
    panel.mult(0.94 + 0.1 * T.fbm(32, 32, 7201, base=2, octavas=3))
    panel.rayones(7202, 10, f=0.86, largo=(2, 7))
    panel.manchas(7203, 2, (120, 130, 120), 0.22, radio=(2, 4))
    rng = np.random.default_rng(7204)
    for _ in range(3):                                   # rayones de plumón en la mampara
        x, y = rng.uniform(5, 24), rng.uniform(6, 20)
        for k in range(6):
            t2 = x + k * 1.2
            panel.pix(t2, y + math.sin(k) * 1.2, (50, 50, 70), t=0.7)
    A.reg("panel", 0, 0, 32, 32, panel)
    A.reg("canto", 32, 0, 8, 8, l_cromo(8, 8, 7205))
    A.reg("ceramica", 40, 0, 16, 16, _ceramica(16, 16, 7206))
    tazon = _ceramica(16, 16, 7207)
    tazon.elipse(7.5, 7.5, 6.0, 5.2, (202, 208, 208))
    A.reg("tazon", 32, 16, 16, 16, tazon)
    A.reg("cromo", 48, 16, 8, 8, l_cromo(8, 8, 7208))
    papel = T.Lienzo(8, 8, (246, 246, 240))
    papel.rect(0, 3, 7, 3, (220, 220, 214))
    A.reg("papel", 56, 16, 8, 8, papel)
    clave = R.tex("cubiculo_bano", A.imagen())
    agua = R.tex("bano_agua_quieta", _agua()[0].imagen())
    remolino = R.tex("bano_agua_remolino", T.tira_flipbook(_agua(8, remolino=True)),
                     flip={"ticks_per_frame": 2, "blend_frames": True})
    cer, taz = A["ceramica"], A["tazon"]
    inodoro = [
        C([-3.4, 0, -2.6], [6.8, 6.0, 7.4], caras(n=cer, s=cer, e=cer, w=cer, d=cer)),
        C([-2.9, 5.9, -2.1], [5.8, 0.15, 6.0], caras(u=[[0, 0, 64, 64], "agua"])),
        C([-3.7, 6.0, -3.2], [7.4, 0.8, 8.0], caras(u=taz, n=cer, s=cer, e=cer, w=cer, d=cer)),
        C([-4.4, 6.0, 4.6], [8.8, 7.2, 3.2], todas(cer)),
        C([-4.6, 13.2, 4.4], [9.2, 0.8, 3.6], todas(cer)),
        C([2.4, 11.6, 4.0], [1.6, 0.6, 0.8], todas(A["cromo"])),            # palanca
    ]

    def mampara(x, y0, alto):
        return C([x, y0, -22.0], [1.0, alto, 30.0], caras(e=A["panel"], w=A["panel"], u=A["canto"], d=A["canto"],
                                                          n=A["canto"]))
    porta = [C([-7.0, 7.0, -3.0], [1.0, 1.6, 2.6], todas(A["cromo"])),      # portarrollo en la mampara izquierda
             C([-6.4, 6.6, -2.8], [1.4, 2.2, 2.2], todas(A["papel"]))]
    geos = {}
    for lados in (0, 1):
        baja = inodoro + porta + [mampara(-8.0, 1.5, 14.5)] + ([mampara(7.0, 1.5, 14.5)] if lados else [])
        alta = [mampara(-8.0, 0, 13.0)] + ([mampara(7.0, 0, 13.0)] if lados else [])
        for pieza, cub in ((0, baja), (1, alta)):
            nombre = f"cubiculo_{pieza}_{lados}"
            R.geo("fnaf1_" + nombre, geometria("geometry.fnaf1_" + nombre, 64, 64, [hueso("c", cub)]))
            geos[(pieza, lados)] = "geometry.fnaf1_" + nombre
    perms = []
    for pieza in (0, 1):
        for lados in (0, 1):
            for desc in (0, 1):
                comps = {"minecraft:geometry": geos[(pieza, lados)],
                         "minecraft:material_instances": {"*": mat(clave),
                                                          "agua": mat(remolino if desc else agua, "blend")}}
                if pieza == 1:
                    comps["minecraft:collision_box"] = False
                    comps["minecraft:selection_box"] = {"origin": [-8, 0, -8], "size": [1, 13, 16]}
                perms.append({"condition": f"q.block_state('fnaf1:pieza') == {pieza} && "
                                           f"q.block_state('fnaf1:lados') == {lados} && "
                                           f"q.block_state('fnaf1:descarga') == {desc}",
                              "components": comps})
    R.bloque("cubiculo_bano", bloque(
        "fnaf1:cubiculo_bano", "Cubiculo con Inodoro", geos[(0, 0)], {"*": mat(clave), "agua": mat(agua, "blend")},
        coll={"origin": [-4.6, 0, -3.2], "size": [9.2, 14, 11.2]}, sel={"origin": [-4.6, 0, -3.2], "size": [9.2, 14, 11.2]},
        estados={"fnaf1:pieza": [0, 1], "fnaf1:lados": [0, 1], "fnaf1:descarga": [0, 1]}, perms=perms,
        extra={"fnaf1:inodoro_cc": {}}, seg=1.0))
    SONIDOS["fnaf1:cubiculo_bano"] = "stone"

    # Mingitorio de pared (clic: descarga corta)
    ming = [
        C([-3.2, 4.0, 2.8], [6.4, 9.5, 5.0], caras(n=cer, e=cer, w=cer, u=cer, d=cer)),
        C([-2.4, 5.0, 2.6], [4.8, 7.0, 0.3], caras(n=taz)),
        C([-0.5, 13.5, 6.0], [1.0, 2.5, 1.0], todas(A["cromo"])),
        C([-1.2, 13.2, 5.6], [2.4, 0.6, 1.6], todas(A["cromo"])),
    ]
    R.geo("fnaf1_urinario", geometria("geometry.fnaf1_urinario", 64, 64, [hueso("u", ming)]))
    R.bloque("urinario", bloque("fnaf1:urinario", "Mingitorio", "geometry.fnaf1_urinario", {"*": mat(clave)},
                                sel=_pared([-3.2, 4, 2.6], [6.4, 12, 5.4]), extra={"fnaf1:urinario_cc": {}}, seg=0.6))
    SONIDOS["fnaf1:urinario"] = "stone"

    # Tope invisible de la puerta cerrada (colisión delgada en el borde sur de la celda del frente)
    R.bloque("tope_cubiculo", bloque("fnaf1:tope_cubiculo", "Tope de Puerta de Cubiculo", "geometry.fnaf1_colision",
                                     {"*": {"texture": "fnaf1_invisible", "render_method": "alpha_test",
                                            "face_dimming": False, "ambient_occlusion": False}},
                                     coll={"origin": [-8, 0, 6.4], "size": [16, 16, 1.6]},
                                     sel={"origin": [-0.2, 0, -0.2], "size": [0.4, 0.4, 0.4]}, rotar=False, seg=0.2))
    SONIDOS["fnaf1:tope_cubiculo"] = "wood"


# ─────────────────────────────────────────────────────────────
# Lavabo con chorro de agua + secador de manos con LED
# ─────────────────────────────────────────────────────────────

def _chorro(cuadros=8):
    out = []
    for i in range(cuadros):
        t = T.Lienzo(16, 16, (200, 226, 236), a=170)
        for y in range(16):
            for x in range(16):
                f = 0.5 + 0.5 * math.sin((y + i * 2) * 0.9 + x * 1.7)
                t.c[y, x] *= 0.85 + 0.2 * f
                t.a[y, x] = 150 + 70 * f
        out.append(t)
    return out


def lavabo_secador(R):
    A = Atlas(32, 32)
    A.reg("ceramica", 0, 0, 16, 16, _ceramica(16, 16, 7300))
    taz = _ceramica(16, 16, 7301)
    taz.elipse(7.5, 7.5, 6.0, 5.0, (200, 206, 206))
    taz.elipse(7.5, 8.5, 1.5, 1.2, (70, 72, 76))
    A.reg("tazon", 16, 0, 16, 16, taz)
    A.reg("cromo", 0, 16, 8, 8, l_cromo(8, 8, 7302))
    rej = l_cromo(8, 8, 7303)
    for x in range(1, 8, 2):
        rej.rect(x, 1, x, 6, (60, 62, 66))
    A.reg("rejilla", 8, 16, 8, 8, rej)
    A.reg("boton", 16, 16, 8, 8, l_plastico(8, 8, 7304, (30, 30, 34)))
    clave = R.tex("lavabo_v5", A.imagen())
    chorro = R.tex("bano_chorro", T.tira_flipbook(_chorro()), flip={"ticks_per_frame": 1, "blend_frames": True})
    leds = {e: R.tex(f"secador_led_{e}", T.Lienzo(4, 4, (255, 60, 40) if e else (60, 20, 20)).imagen()) for e in (0, 1)}
    base = [
        C([-4.2, 8.0, 0.6], [8.4, 3.0, 7.4], caras(u=A["tazon"], n=A["ceramica"], s=A["ceramica"], e=A["ceramica"],
                                                   w=A["ceramica"], d=A["ceramica"])),
        C([-0.6, 2.0, 5.4], [1.2, 6.0, 1.2], todas(A["cromo"])),
        C([-0.5, 11.0, 6.0], [1.0, 2.6, 1.0], todas(A["cromo"])),
        C([-0.5, 12.8, 3.4], [1.0, 0.8, 2.8], todas(A["cromo"])),
        C([-2.4, 11.0, 6.2], [1.0, 0.8, 1.0], todas(A["cromo"])),
        C([1.4, 11.0, 6.2], [1.0, 0.8, 1.0], todas(A["cromo"])),
    ]
    con_agua = base + [C([-0.35, 9.2, 3.5], [0.7, 3.7, 0.7], todas([[0, 0, 32, 32], "chorro"])),
                       C([-2.2, 10.6, 2.0], [4.4, 0.2, 4.0], caras(u=[[0, 0, 32, 32], "chorro"]))]
    R.geo("fnaf1_lavabo_v5", geometria("geometry.fnaf1_lavabo_v5", 32, 32, [hueso("l", base)]))
    R.geo("fnaf1_lavabo_v5_agua", geometria("geometry.fnaf1_lavabo_v5_agua", 32, 32, [hueso("l", con_agua)]))
    mats = {"*": mat(clave), "chorro": mat(chorro, "blend", fd=False)}
    perms = [{"condition": "q.block_state('fnaf1:agua') == 1",
              "components": {"minecraft:geometry": "geometry.fnaf1_lavabo_v5_agua"}}]
    R.bloque("lavabo", bloque("fnaf1:lavabo", "Lavabo", "geometry.fnaf1_lavabo_v5", mats,
                              coll=_pared([-4.2, 8, 0.6], [8.4, 3, 7.4]), sel=_pared([-4.2, 2, 0.6], [8.4, 11.6, 7.4]),
                              estados={"fnaf1:agua": [0, 1]}, perms=perms, extra={"fnaf1:lavabo_cc": {}}, seg=0.6))
    SONIDOS["fnaf1:lavabo"] = "stone"
    sec = [
        C([-3, 6, 3.6], [6, 6, 4.4], todas(A["cromo"])),
        C([-1, 4.8, 2.2], [2, 1.6, 2.4], caras(n=A["rejilla"], s=A["cromo"], e=A["cromo"], w=A["cromo"],
                                               u=A["cromo"], d=A["rejilla"])),
        C([-0.9, 9.0, 3.3], [1.8, 1.8, 0.4], todas(A["boton"])),
        C([1.6, 10.4, 3.35], [0.6, 0.6, 0.3], todas([[0, 0, 32, 32], "led"])),
    ]
    R.geo("fnaf1_secador_v5", geometria("geometry.fnaf1_secador_v5", 32, 32, [hueso("s", sec)]))
    perms = [{"condition": f"q.block_state('fnaf1:encendido') == {e}",
              "components": {"minecraft:material_instances": {"*": mat(clave),
                                                              "led": mat(leds[e], fd=False if e else None)}}}
             for e in (0, 1)]
    R.bloque("secador_manos", bloque("fnaf1:secador_manos", "Secador de Manos", "geometry.fnaf1_secador_v5",
                                     {"*": mat(clave), "led": mat(leds[0])}, sel=_pared([-3, 4.8, 2.2], [6, 7.2, 5.8]),
                                     estados={"fnaf1:encendido": [0, 1]}, perms=perms,
                                     extra={"fnaf1:secador_cc": {}}, seg=0.3))
    SONIDOS["fnaf1:secador_manos"] = "metal"


def _tira_vertical(cuadros):
    """Tira vertical para flipbook con cuadros no cuadrados (8x16)."""
    from PIL import Image
    w, h = cuadros[0].w, cuadros[0].h
    tira = Image.new("RGBA", (w, h * len(cuadros)), (0, 0, 0, 0))
    for i, c in enumerate(cuadros):
        tira.paste(c.imagen(), (0, i * h))
    return tira


# ─────────────────────────────────────────────────────────────
# Puerta de cubículo (entidad animada): se abre con un vaivén y rebota contra su tope
# ─────────────────────────────────────────────────────────────

def puerta_cubiculo(R):
    A = Atlas(64, 64)
    hoja = l_plastico(32, 48, 7400, (150, 172, 186), bisel=False)
    hoja.mult(0.94 + 0.1 * T.fbm(32, 48, 7401, base=2, octavas=3))
    hoja.rayones(7402, 12, f=0.85, largo=(2, 7))
    rng = np.random.default_rng(7403)
    for _ in range(2):
        x, y = rng.uniform(4, 22), rng.uniform(8, 36)
        for k in range(7):
            hoja.pix(x + k * 1.1, y + math.sin(k * 1.3) * 1.3, (40, 40, 60), t=0.75)
    hoja.bisel(0, 0, 31, 47, 1.08, 0.8)
    A.reg("hoja", 0, 0, 32, 48, hoja)
    A.reg("canto", 32, 0, 8, 8, l_cromo(8, 8, 7404))
    ind = T.Lienzo(8, 4, (40, 40, 44))
    ind.rect(1, 1, 3, 2, (60, 180, 80))
    ind.rect(4, 1, 6, 2, (60, 40, 40))
    A.reg("indicador", 40, 0, 8, 4, ind)
    A.reg("poste", 32, 8, 8, 32, l_cromo(8, 32, 7405))
    tex = "textures/fnaf1/entity/puerta_cubiculo"
    R.png[tex + ".png"] = A.imagen()
    cub_hoja = [
        C([-7.0, 1.6, -0.5], [14.0, 26.4, 1.0], caras(n=A["hoja"], s=A["hoja"], e=A["canto"], w=A["canto"],
                                                       u=A["canto"], d=A["canto"])),
        C([4.4, 13.0, -1.3], [1.4, 1.0, 0.8], todas(A["canto"])),             # jaladera afuera
        C([4.4, 13.0, 0.5], [1.4, 1.0, 0.8], todas(A["canto"])),              # pasador adentro
        C([3.6, 14.4, -0.8], [2.4, 1.0, 0.3], caras(n=A["indicador"], s=A["indicador"])),
        C([-1.0, 22.0, 0.5], [0.8, 1.6, 1.2], todas(A["canto"])),             # gancho de ropa
    ]
    cub_postes = [C([-8.0, 0.0, -0.8], [1.0, 30.0, 1.6], todas(A["poste"])),
                  C([7.0, 0.0, -0.8], [1.0, 30.0, 1.6], todas(A["poste"])),
                  C([-8.0, 29.0, -0.8], [16.0, 1.0, 1.6], todas(A["poste"]))]
    huesos = [hueso("orient", piv=(0, 0, 0)),
              hueso("postes", cub_postes, piv=(0, 0, 0), padre="orient"),
              hueso("hoja", cub_hoja, piv=(-7.0, 0, 0), padre="orient")]
    R.geo("fnaf1_puerta_cubiculo", geometria("geometry.fnaf1_puerta_cubiculo", 64, 64, huesos,
                                             extra={"visible_bounds_width": 3, "visible_bounds_height": 3,
                                                    "visible_bounds_offset": [0, 1, 0]}), entidad=True)
    abierta = -96
    R.rp["animations/fnaf1_puerta_cubiculo.animation.json"] = {"format_version": "1.10.0", "animations": {
        "animation.fnaf1.cubiculo_orientar": {"loop": True, "bones": {
            "orient": {"rotation": [0, "q.property('fnaf1:dir') * 90 - q.body_y_rotation", 0]}}},
        "animation.fnaf1.cubiculo_cerrada": {"loop": True, "bones": {"hoja": {"rotation": [0, 0, 0]}}},
        "animation.fnaf1.cubiculo_abierta": {"loop": True, "bones": {"hoja": {"rotation": [0, abierta, 0]}}},
        # Abre: destraba (pequeño tirón), gira, choca contra la mampara y rebota dos veces
        "animation.fnaf1.cubiculo_abrir": {"loop": "hold_on_last_frame", "animation_length": 0.62, "bones": {"hoja": {
            "rotation": {"0.0": [0, 0, 0], "0.07": [0, -6, 0], "0.22": [0, -62, 0], "0.34": [0, -100, 0],
                         "0.42": [0, -91, 0], "0.50": [0, -98, 0], "0.56": [0, -95, 0], "0.62": [0, abierta, 0]}}}},
        # Cierra: se azota contra el marco, rebota y queda con el pasador
        "animation.fnaf1.cubiculo_cerrar": {"loop": "hold_on_last_frame", "animation_length": 0.5, "bones": {"hoja": {
            "rotation": {"0.0": [0, abierta, 0], "0.24": [0, 2.5, 0], "0.30": [0, -7, 0], "0.37": [0, 1.5, 0],
                         "0.43": [0, -2, 0], "0.5": [0, 0, 0]}}}},
    }}
    R.rp["animation_controllers/fnaf1_puerta_cubiculo.ac.json"] = {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.fnaf1.puerta_cubiculo": {"initial_state": "cerrada", "states": {
            "cerrada": {"animations": ["cerrada"], "transitions": [{"abriendo": "q.property('fnaf1:abierta')"}]},
            "abriendo": {"animations": ["abrir"], "transitions": [{"cerrando": "!q.property('fnaf1:abierta')"},
                                                                  {"abierta": "q.any_animation_finished"}]},
            "abierta": {"animations": ["abierta"], "transitions": [{"cerrando": "!q.property('fnaf1:abierta')"}]},
            "cerrando": {"animations": ["cerrar"], "transitions": [{"abriendo": "q.property('fnaf1:abierta')"},
                                                                   {"cerrada": "q.any_animation_finished"}]},
        }}}}
    R.rp["entity/puerta_cubiculo.entity.json"] = {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "fnaf1:puerta_cubiculo",
        "materials": {"default": "entity_alphatest"},
        "textures": {"default": tex},
        "geometry": {"default": "geometry.fnaf1_puerta_cubiculo"},
        "animations": {"orientar": "animation.fnaf1.cubiculo_orientar", "cerrada": "animation.fnaf1.cubiculo_cerrada",
                       "abierta": "animation.fnaf1.cubiculo_abierta", "abrir": "animation.fnaf1.cubiculo_abrir",
                       "cerrar": "animation.fnaf1.cubiculo_cerrar", "ctrl": "controller.animation.fnaf1.puerta_cubiculo"},
        "scripts": {"animate": ["orientar", "ctrl"]},
        "render_controllers": ["controller.render.fnaf1_puerta"]}}}
    R.bp["entities/puerta_cubiculo.json"] = {"format_version": "1.21.50", "minecraft:entity": {
        "description": {"identifier": "fnaf1:puerta_cubiculo", "is_spawnable": False, "is_summonable": True,
                        "properties": {"fnaf1:abierta": {"type": "bool", "default": False, "client_sync": True},
                                       "fnaf1:dir": {"type": "int", "range": [0, 3], "default": 0, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["fnaf1_prop", "inanimate"]},
            "minecraft:collision_box": {"width": 0.9, "height": 1.8},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:fire_immune": {},
            "minecraft:body_rotation_blocked": {},
            "minecraft:conditional_bandwidth_optimization": {},
        }}}


# ─────────────────────────────────────────────────────────────
# Sonidos sintetizados (agua del lavabo, descarga, secador)
# ─────────────────────────────────────────────────────────────

def _sonidos(rp):
    import fnaf1_pasos_metal as PM
    SR = PM.SR
    rng = np.random.default_rng(7500)

    def env(n, ataque, caida):
        e = np.ones(n)
        a, c = int(ataque * SR), int(caida * SR)
        if a:
            e[:a] = np.linspace(0, 1, a)
        if c:
            e[-c:] *= np.linspace(1, 0, c)
        return e

    def agua():
        n = int(2.6 * SR)
        x = rng.normal(0, 1, n)
        x = PM._banda(x, 2600, 0.7) * 0.8 + PM._banda(rng.normal(0, 1, n), 900, 1.2) * 0.5
        burb = np.zeros(n)
        for _ in range(60):
            i = int(rng.integers(0, n - 2000))
            f = rng.uniform(500, 1400)
            t = np.arange(1500) / SR
            burb[i:i + 1500] += np.sin(2 * np.pi * (f + 900 * t / 0.068) * t) * np.exp(-t * 60) * 0.35
        x = (x + burb) * (0.8 + 0.2 * np.sin(np.arange(n) / SR * 2 * np.pi * 3.1))
        return x * env(n, 0.15, 0.4)

    def descarga():
        n = int(3.4 * SR)
        t = np.arange(n) / SR
        ruido = rng.normal(0, 1, n)
        whoosh = PM._un_polo(ruido, 1800) * np.exp(-((t - 0.7) ** 2) / 0.35) * 2.2
        gorgoteo = np.zeros(n)
        for _ in range(45):
            i = int(rng.integers(int(0.4 * SR), int(2.2 * SR)))
            f = rng.uniform(180, 520)
            tt = np.arange(2600) / SR
            gorgoteo[i:i + 2600] += np.sin(2 * np.pi * (f + 400 * tt / 0.12) * tt) * np.exp(-tt * 28) * 0.5
        relleno = PM._banda(rng.normal(0, 1, n), 3500, 0.9) * np.clip((t - 1.8) / 0.4, 0, 1) * 0.35
        clic = np.zeros(n)
        clic[:400] = np.exp(-np.arange(400) / 40.0) * rng.normal(0, 1, 400) * 1.5
        return (whoosh + gorgoteo + relleno + clic) * env(n, 0.0, 0.6)

    def secador():
        n = int(3.6 * SR)
        t = np.arange(n) / SR
        rampa = np.clip(t / 0.35, 0, 1) * np.clip((t[-1] - t) / 0.5, 0, 1)
        motor = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((118, 0.5), (236, 0.3), (354, 0.15), (472, 0.08)))
        aire = PM._banda(rng.normal(0, 1, n), 1400, 0.5) * 1.1
        return (motor * 0.6 + aire) * rampa

    defs = {}
    carpeta = "sounds/fnaf1/bano"
    with tempfile.TemporaryDirectory() as tmp:
        for nombre, f, vol, dmax in (("bano_agua", agua, 0.8, 14), ("bano_descarga", descarga, 1.0, 18),
                                     ("bano_secador", secador, 0.8, 16)):
            x = f()
            x = x / (np.max(np.abs(x)) + 1e-9) * 0.9
            PM._a_ogg(x.astype(np.float32), os.path.join(rp, carpeta, nombre + ".ogg"), tmp)
            defs["fnaf1." + nombre] = {"category": "block", "min_distance": 2.0, "max_distance": float(dmax),
                                       "sounds": [{"name": f"{carpeta}/{nombre}", "volume": vol,
                                                   "load_on_low_memory": True}]}
    ruta = os.path.join(rp, "sounds", "sound_definitions.json")
    sd = json.load(open(ruta, encoding="utf-8"))
    sd.setdefault("sound_definitions", {}).update(defs)
    json.dump(sd, open(ruta, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    return sorted(defs)


def construir(R):
    superficies(R)
    cubiculo(R)
    lavabo_secador(R)
    puerta_cubiculo(R)


def main():
    import fnaf1_oficina_v9 as OF
    R = Registro()
    construir(R)
    OF.SONIDO_BLOQUE.update(SONIDOS)
    OF.escribir(R)
    print("Sonidos:", ", ".join(_sonidos(RP)))
    print(f"Baños v5: {len(R.bp)} archivos BP | {len([k for k in R.rp if k.startswith('models/')])} geometrías | "
          f"{len(R.terrain)} texturas")
    if "--hoja" in sys.argv:
        hoja(sys.argv[sys.argv.index("--hoja") + 1])


def hoja(ruta):
    import fnaf1_v9_preview as PV
    from PIL import Image, ImageDraw
    rec = PV.Recursos()
    grupos = {
        "cubiculos (3) + mingitorio": [("fnaf1:cubiculo_bano", {"fnaf1:pieza": 0, "fnaf1:lados": 1}, (0, 0, 0), "south"),
                                       ("fnaf1:cubiculo_bano", {"fnaf1:pieza": 1, "fnaf1:lados": 1}, (0, 1, 0), "south"),
                                       ("fnaf1:cubiculo_bano", {"fnaf1:pieza": 0, "fnaf1:descarga": 1}, (1, 0, 0), "south"),
                                       ("fnaf1:cubiculo_bano", {"fnaf1:pieza": 1}, (1, 1, 0), "south"),
                                       ("fnaf1:cubiculo_bano", {"fnaf1:pieza": 0}, (2, 0, 0), "south"),
                                       ("fnaf1:cubiculo_bano", {"fnaf1:pieza": 1}, (2, 1, 0), "south"),
                                       ("fnaf1:urinario", {}, (3, 0, 0), "south")],
        "lavabo con agua + secador": [("fnaf1:lavabo", {"fnaf1:agua": 1}, (0, 0, 0), "south"),
                                      ("fnaf1:secador_manos", {"fnaf1:encendido": 1}, (1, 1, 0), "south"),
                                      ("fnaf1:lavabo", {"fnaf1:agua": 0}, (2, 0, 0), "south")],
        "azulejos + mosaico": [("fnaf1:azulejo_bano", {"fnaf1:var": v}, (v, 0, 1), None) for v in range(3)]
                              + [("fnaf1:azulejo_franja", {"fnaf1:var": v}, (v, 1, 1), None) for v in range(3)]
                              + [("fnaf1:pintura_bano", {"fnaf1:var": v}, (v, 2, 1), None) for v in range(3)]
                              + [("fnaf1:piso_bano", {"fnaf1:var": v % 2}, (v, -1, 0), None) for v in range(3)],
    }
    tomas = []
    for titulo, lista in grupos.items():
        esc = PV.Escena(rec)
        for ident, st, (x, y, z), d in lista:
            st = dict(st)
            if d:
                st["minecraft:cardinal_direction"] = d
            esc.poner((x, y, z), ident, st)
        xs = [p[2][0] for p in lista]
        cx = (min(xs) + max(xs) + 1) / 2
        cam = (cx - 1.2, 2.4, 3.6)
        dx, dy, dz = cx - cam[0], 1.0 - cam[1], 0.4 - cam[2]
        yaw = math.degrees(math.atan2(-dx, dz))
        pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
        img = esc.render(cam, yaw, pitch, size=(560, 380), fov=60, luz=False, fondo=(90, 96, 110))
        ImageDraw.Draw(img).text((6, 4), titulo, fill=(255, 255, 255))
        tomas.append(img)
    out = Image.new("RGB", (560 * len(tomas), 380))
    for i, im in enumerate(tomas):
        out.paste(im, (i * 560, 0))
    out.save(ruta)
    print("hoja:", ruta)


if __name__ == "__main__":
    main()
