"""
Vestíbulo v5 (interior de la entrada): piezas propias para la llegada a la pizzería.

  Todo en "negro pizzería" (cuerpo negro, línea roja y ajedrez como la franja de los muros):
  - Mostrador de recepción (caja registradora / máquina de fichas / timbre) a juego con la vitrina de premios.
  - Banca de espera (te puedes sentar) y maceta con palma.
  - Esquinas redondeadas del arco con la piel del muro negro (los ladrillos siguen de corrido).
  - Letrero "BIENVENIDOS" (7 piezas, centrado sobre el arco de 9): franja roja y ajedrez arriba y abajo, letras
    crema con sombra roja; los cuadros blancos del ajedrez se persiguen.
  - SALIDA (4 piezas, centrado sobre la puerta doble, 64 px por bloque): caja negra, acrílico verde con brillo,
    filete blanco, pictograma propio de salida y letra de rótulo.
  - Alfombra de maquinita (una por máquina): negra, orilla roja, cenefa de ajedrez y estrella al centro.
    El tapete de entrada lo usa la fachada (otra IA).
  Definidos pero ya no colocados (el usuario prefirió los muros negros de la pizzería): lambrín y papel tapiz,
  columnas del arco, alfombra de colores y lámpara colgante.

    python tools/fnaf1_vestibulo_v5.py [--hoja X]
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import fnaf1_v9_tex as T  # noqa: E402
from fnaf1_v9_modelos import (  # noqa: E402
    Atlas, C, todas, caras, hueso, geometria, bloque, mat, Registro, CARA_ESTADO,
    l_acero, l_plastico, l_cromo, l_cuero,
)
from fnaf1_decoracion_v5 import frente_negro, NEGRO_MUEBLE  # noqa: E402

TEX_BLOQUES = os.path.join(AQUI, "..", "mod-fnaf1", "RP", "textures", "fnaf1", "blocks")

SONIDOS = {}
VINO = (104, 30, 42)
DORADO = (214, 168, 70)
CREMA = (234, 224, 196)


def _pared(o, s):
    return {"origin": [round(v, 3) for v in o], "size": [round(v, 3) for v in s]}


# ─────────────────────────────────────────────────────────────
# Revestimiento del vestíbulo
# ─────────────────────────────────────────────────────────────

def _papel(seed, var=0, alto=32):
    t = T.Lienzo(32, alto, VINO)
    t.mult(0.9 + 0.14 * T.fbm(32, alto, seed, base=2, octavas=3))
    for x in range(0, 32, 2):
        t.mult(1.04, x, 0, x, alto - 1)                         # rayado fino del papel
    for cy in range(4, alto, 8):                                # rombos dorados cada 8 px (cicla en 32)
        for cx in range(4, 32, 8):
            ox = 4 if (cy // 8) % 2 else 0
            x = (cx + ox) % 32
            for d in range(3):
                for (dx, dy) in ((d, 2 - d), (-d, 2 - d), (d, d - 2), (-d, d - 2)):
                    t.pix(x + dx, cy + dy, DORADO, t=0.55)
    t.ruido(1.5, seed + 1)
    if var == 1:     # escurrido de humedad desde arriba
        rng = np.random.default_rng(seed + 2)
        x = rng.uniform(6, 26)
        for y in range(int(alto * 0.8)):
            t.pix(x + math.sin(y * 0.45) * 0.6, y, (60, 30, 24), t=0.4 * (1 - y / (alto * 0.8)))
    elif var == 2:   # unión despegada
        t.rect(15, 0, 15, alto - 1, (70, 20, 30))
        t.rect(16, 0, 18, 3, (150, 120, 100))
    return t


def _madera_tablas(t, y0, y1, seed):
    """Tablas verticales de nogal entre y0 y y1 (inclusive)."""
    t.rect(0, y0, 31, y1, (78, 50, 32))
    t.mult(0.82 + 0.34 * T.fbm(32, y1 - y0 + 1, seed, base=2, octavas=4, estirar_x=0.25)[:, :], 0, y0, 31, y1)
    for x in range(0, 32, 8):
        t.rect(x, y0, x, y1, (46, 28, 18))
        t.rect(x + 1, y0, x + 1, y1, (104, 70, 46))


def _lambrin_bajo(seed, var=0):
    t = T.Lienzo(32, 32, (78, 50, 32))
    _madera_tablas(t, 0, 31, seed)
    t.rect(0, 26, 31, 31, (52, 32, 22))                          # zoclo de madera
    t.rect(0, 26, 31, 26, (118, 84, 56))
    t.ruido(1.5, seed + 3)
    if var == 1:
        t.rayones(seed + 4, 6, f=1.25, largo=(2, 5), zona=(0, 14, 31, 25))
    elif var == 2:   # calcomanía de estrellita que pegó un niño
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            t.pix(20 + dx, 14 + dy, (250, 210, 70))
    return t


def _lambrin_alto(seed, var=0):
    t = _papel(seed + 50, var, alto=32)
    _madera_tablas(t, 16, 31, seed)
    t.rect(0, 12, 31, 15, (126, 88, 58))                         # moldura (riel de silla)
    t.rect(0, 12, 31, 12, (170, 128, 88))
    t.rect(0, 15, 31, 15, (60, 38, 24))
    t.ruido(1.2, seed + 3)
    return t


def _muro(R, archivo, nombre, claves, exterior):
    perms = []
    for v, clave in enumerate(claves):
        for cid, cara in CARA_ESTADO.items():
            mi = {"*": mat(clave)} if cara is None else {"*": mat(exterior), cara: mat(clave)}
            perms.append({"condition": f"q.block_state('fnaf1:var') == {v} && q.block_state('fnaf1:cara') == {cid}",
                          "components": {"minecraft:material_instances": mi}})
    R.bloque(archivo, bloque("fnaf1:" + archivo, nombre, "minecraft:geometry.full_block", {"*": mat(claves[0])},
                             coll=True, damp=15, rotar=False,
                             estados={"fnaf1:var": list(range(len(claves))), "fnaf1:cara": [0, 1, 2, 3, 4]},
                             perms=perms, categoria="construction", seg=1.5))
    SONIDOS["fnaf1:" + archivo] = "wood" if "lambrin" in archivo else "stone"


def _muro_doble(R, archivo, nombre, claves_sur, claves_norte, exterior):
    """Muro con dos caras especiales fijas: vestíbulo al sur y azulejo del corredor de baños al norte."""
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(exterior), "south": mat(s), "north": mat(n)}}}
             for v, (s, n) in enumerate(zip(claves_sur, claves_norte))]
    R.bloque(archivo, bloque("fnaf1:" + archivo, nombre, "minecraft:geometry.full_block",
                             {"*": mat(exterior), "south": mat(claves_sur[0]), "north": mat(claves_norte[0])},
                             coll=True, damp=15, rotar=False, estados={"fnaf1:var": [0, 1, 2]}, perms=perms,
                             categoria="construction", seg=1.5))
    SONIDOS["fnaf1:" + archivo] = "stone"


def revestimiento(R):
    bajo = [R.tex(f"lambrin_bajo_{v}", _lambrin_bajo(8000 + v, v).imagen()) for v in range(3)]
    alto = [R.tex(f"lambrin_alto_{v}", _lambrin_alto(8010 + v, v).imagen()) for v in range(3)]
    papel = [R.tex(f"papel_vestibulo_{v}", _papel(8020 + v, v).imagen()) for v in range(3)]
    _muro(R, "lambrin_bajo", "Lambrin de Madera", bajo, "fnaf1_zocalo_pizzeria")
    _muro(R, "lambrin_alto", "Lambrin con Moldura", alto, "fnaf1_pared_pizzeria")
    _muro(R, "papel_vestibulo", "Papel Tapiz del Vestibulo", papel, "fnaf1_pared_oscura")
    _muro_doble(R, "lambrin_bajo_bano", "Lambrin / Azulejo", bajo, [f"fnaf1_azulejo_bano_{v}" for v in range(3)],
                "fnaf1_zocalo_pizzeria")
    _muro_doble(R, "lambrin_alto_bano", "Lambrin / Azulejo con Franja", alto,
                [f"fnaf1_azulejo_franja_{v}" for v in range(3)], "fnaf1_pared_pizzeria")
    _muro_doble(R, "papel_vestibulo_bano", "Papel Tapiz / Pintura de Bano", papel,
                [f"fnaf1_pintura_bano_{v}" for v in range(3)], "fnaf1_pared_oscura")


# ─────────────────────────────────────────────────────────────
# Pisos: alfombra de maquinitas (patrón que cicla) y tapete de entrada
# ─────────────────────────────────────────────────────────────

def alfombras(R):
    t = T.Lienzo(32, 32, (22, 22, 50))
    t.mult(0.85 + 0.3 * T.fbm(32, 32, 8100, base=4, octavas=3))
    t.ruido(4.0, 8101, color=True)
    rng = np.random.default_rng(8102)
    colores = [(250, 210, 60), (240, 70, 190), (70, 220, 230), (120, 230, 90), (250, 120, 50)]

    def pix_ciclico(x, y, c, tt=1.0):
        t.pix(x % 32, y % 32, c, t=tt)

    for _ in range(7):                                   # estrellitas
        x, y, c = rng.integers(0, 32), rng.integers(0, 32), colores[int(rng.integers(0, 5))]
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            pix_ciclico(x + dx, y + dy, c)
    for _ in range(4):                                   # planetitas con anillo
        x, y, c = rng.integers(0, 32), rng.integers(0, 32), colores[int(rng.integers(0, 5))]
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if dx * dx + dy * dy <= 4:
                    pix_ciclico(x + dx, y + dy, c, 0.9)
        for dx in range(-4, 5):
            pix_ciclico(x + dx, y + (dx // 3), (240, 240, 240), 0.6)
    for _ in range(4):                                   # zigzags
        x, y, c = rng.integers(0, 32), rng.integers(0, 32), colores[int(rng.integers(0, 5))]
        for k in range(8):
            pix_ciclico(x + k, y + (k % 2), c, 0.85)
    clave = R.tex("alfombra_maquinitas", t.imagen())
    R.bloque("alfombra_maquinitas", bloque("fnaf1:alfombra_maquinitas", "Alfombra de Maquinitas",
                                           "minecraft:geometry.full_block", {"*": mat(clave)}, coll=True, damp=15,
                                           rotar=False, categoria="construction", seg=1.0))
    SONIDOS["fnaf1:alfombra_maquinitas"] = "cloth"
    A = Atlas(32, 32)
    hule = T.Lienzo(16, 16, (40, 40, 42))
    for y in range(1, 16, 3):
        hule.rect(1, y, 14, y, (26, 26, 28))
    hule.rect(0, 0, 15, 0, (60, 60, 62))
    hule.rect(0, 15, 15, 15, (24, 24, 26))
    hule.ruido(2.0, 8110)
    A.reg("hule", 0, 0, 16, 16, hule)
    clave = R.tex("tapete_entrada", A.imagen())
    cub = [C([-8, 0, -8], [16, 0.6, 16], caras(u=A["hule"], n=A["hule"], s=A["hule"], e=A["hule"], w=A["hule"]))]
    R.geo("fnaf1_tapete_entrada", geometria("geometry.fnaf1_tapete_entrada", 32, 32, [hueso("t", cub)]))
    R.bloque("tapete_entrada", bloque("fnaf1:tapete_entrada", "Tapete de Entrada", "geometry.fnaf1_tapete_entrada",
                                      {"*": mat(clave)}, sel={"origin": [-8, 0, -8], "size": [16, 1, 16]},
                                      rotar=False, seg=0.2))
    SONIDOS["fnaf1:tapete_entrada"] = "cloth"

    # Alfombra de maquinita (una por máquina): pelo corto negro, orilla roja de la pizzería, cenefa de ajedrez y una
    # estrella al centro. Simétrica y metida medio pixel del borde: se lee como alfombra sobre el piso de ajedrez.
    top = T.Lienzo(32, 32, (28, 28, 32))

    def anillo(k, color):
        top.rect(k, k, 31 - k, k, color)
        top.rect(k, 31 - k, 31 - k, 31 - k, color)
        top.rect(k, k, k, 31 - k, color)
        top.rect(31 - k, k, 31 - k, 31 - k, color)

    anillo(0, (16, 16, 18))
    anillo(1, ROJO_FRANJA[0])
    anillo(2, ROJO_FRANJA[1])
    for y in range(32):
        for x in range(32):
            if min(x, y, 31 - x, 31 - y) in (4, 5):
                top.c[y, x] = BLANCO_AJEDREZ if ((x // 2) + (y // 2)) % 2 == 0 else NEGRO_AJEDREZ
    _estrella(top, 16.0, 16.6, 7.6, (150, 24, 28))
    _estrella(top, 16.0, 16.0, 7.6, (232, 226, 212))
    top.ruido(2.6, 8120)
    A2 = Atlas(64, 64)
    A2.reg("alfombra", 0, 0, 32, 32, top)
    A2.reg("orilla", 32, 0, 32, 8, l_plastico(32, 8, 8121, (34, 34, 38), bisel=False))
    clave2 = R.tex("tapete_negro", A2.imagen())
    cub = [C([-7.5, 0, -7.5], [15, 0.8, 15], caras(u=A2["alfombra"], n=A2["orilla"], s=A2["orilla"], e=A2["orilla"],
                                                   w=A2["orilla"]))]
    R.geo("fnaf1_tapete_negro", geometria("geometry.fnaf1_tapete_negro", 64, 64, [hueso("t", cub)]))
    R.bloque("tapete_negro", bloque("fnaf1:tapete_negro", "Alfombra de Maquinita", "geometry.fnaf1_tapete_negro",
                                    {"*": mat(clave2)}, sel={"origin": [-7.5, 0, -7.5], "size": [15, 1, 15]},
                                    rotar=False, seg=0.2))
    SONIDOS["fnaf1:tapete_negro"] = "cloth"


# ─────────────────────────────────────────────────────────────
# Mostrador de recepción (a juego con la vitrina de premios)
# ─────────────────────────────────────────────────────────────

def mostrador(R):
    A = Atlas(64, 64)
    A.reg("frente", 0, 0, 32, 20, frente_negro(8201))
    A.reg("lado", 32, 0, 16, 20, l_plastico(16, 20, 8203, (30, 29, 34)))
    cub = l_plastico(32, 16, 8204, (46, 46, 50))
    cub.rect(0, 0, 31, 0, (170, 172, 176))
    A.reg("cubierta", 0, 20, 32, 16, cub)
    A.reg("canto", 48, 0, 8, 8, l_cromo(8, 8, 8205))
    caja = l_plastico(16, 16, 8206, (48, 48, 52))
    for y in range(6, 15, 3):
        for x in range(2, 14, 3):
            caja.rect(x, y, x + 1, y + 1, (150, 150, 156))
    A.reg("caja", 32, 20, 16, 16, caja)
    pant = T.Lienzo(16, 8, (12, 30, 18))
    pant.texto("0.00", 2, 1, (90, 240, 120))
    A.reg("pantalla", 48, 20, 16, 8, pant)
    A.reg("cajon", 48, 28, 16, 8, l_plastico(16, 8, 8207, (34, 34, 38)))
    fichas = l_plastico(16, 16, 8208, (46, 46, 50))
    fichas.rect(2, 2, 13, 6, (190, 40, 40))
    fichas.elipse(7.5, 4.0, 1.8, 1.8, (250, 210, 90))                  # moneda dibujada en la etiqueta
    fichas.pix(7, 4, (190, 140, 40))
    fichas.rect(6, 9, 9, 10, (14, 14, 16))
    A.reg("maquina", 0, 36, 16, 16, fichas)
    A.reg("negro", 40, 36, 8, 8, l_plastico(8, 8, 8211, (46, 46, 50)))
    oro = l_plastico(8, 8, 8209, (230, 180, 60))
    oro.elipse(3.5, 3.5, 2.5, 2.5, (250, 214, 110))
    A.reg("oro", 16, 36, 8, 8, oro)
    A.reg("vaso", 24, 36, 8, 8, l_plastico(8, 8, 8210, (210, 60, 60)))
    tarjeta = T.Lienzo(8, 8, (240, 236, 220))
    tarjeta.rect(1, 1, 6, 1, (190, 40, 40))
    tarjeta.rect(1, 3, 5, 3, (90, 90, 90))
    tarjeta.rect(1, 5, 6, 5, (90, 90, 90))
    A.reg("tarjeta", 32, 36, 8, 8, tarjeta)
    clave = R.tex("mostrador_recepcion", A.imagen())
    base = [
        C([-8, 0, -7], [16, 13, 14], caras(n=A["frente"], s=A["lado"], e=A["lado"], w=A["lado"], d=A["lado"])),
        C([-8, 13, -8], [16, 1.4, 16], caras(u=A["cubierta"], n=A["canto"], s=A["canto"], e=A["canto"], w=A["canto"],
                                             d=A["cubierta"])),
    ]
    registradora = base + [
        C([-4.5, 14.4, -3.5], [9, 3.0, 8], caras(u=A["caja"], n=A["cajon"], s=A["caja"], e=A["caja"], w=A["caja"])),
        C([-4.0, 17.4, -1.0], [8, 1.8, 5], caras(u=A["caja"], n=A["caja"], s=A["caja"], e=A["caja"], w=A["caja"]),
          rot=[-20, 0, 0], piv=[0, 17.4, 1.5]),
        C([-2.5, 17.4, 3.0], [5, 4.0, 1.2], caras(n=A["pantalla"], s=A["caja"], e=A["caja"], w=A["caja"], u=A["caja"])),
    ]
    maquina = base + [
        C([-3.5, 14.4, -1.0], [7, 9, 6], caras(n=A["maquina"], s=A["negro"], e=A["negro"], w=A["negro"], u=A["negro"])),
        C([-1.0, 14.4, -3.0], [2, 1.2, 2], todas(A["canto"])),
        C([3.6, 14.4, -4.5], [2.6, 2.4, 2.6], caras(n=A["vaso"], s=A["vaso"], e=A["vaso"], w=A["vaso"], u=A["oro"])),
        C([-6.0, 14.4, -4.0], [1.6, 0.4, 1.6], caras(u=A["oro"], n=A["oro"], s=A["oro"], e=A["oro"], w=A["oro"])),
    ]
    timbre = base + [
        C([-4.0, 14.4, -3.0], [2.6, 0.6, 2.6], todas(A["canto"])),
        C([-3.6, 15.0, -2.6], [1.8, 1.0, 1.8], todas(A["canto"])),
        C([-3.0, 16.0, -2.0], [0.6, 0.6, 0.6], todas(A["canto"])),
        C([1.5, 14.4, -1.0], [4, 3.2, 0.3], caras(n=A["tarjeta"], s=A["tarjeta"]), rot=[12, 0, 0], piv=[3.5, 14.4, -0.8]),
        C([1.5, 14.4, 0.0], [4, 3.2, 0.3], caras(n=A["tarjeta"], s=A["tarjeta"]), rot=[-12, 0, 0], piv=[3.5, 14.4, 0.2]),
    ]
    geos = []
    for i, cub in enumerate((registradora, maquina, timbre)):
        nombre = f"mostrador_recepcion_{i}"
        R.geo("fnaf1_" + nombre, geometria("geometry.fnaf1_" + nombre, 64, 64, [hueso("m", cub)]))
        geos.append("geometry.fnaf1_" + nombre)
    perms = [{"condition": f"q.block_state('fnaf1:tipo') == {i}", "components": {"minecraft:geometry": g}}
             for i, g in enumerate(geos) if i]
    R.bloque("mostrador_recepcion", bloque(
        "fnaf1:mostrador_recepcion", "Mostrador de Recepcion", geos[0], {"*": mat(clave)},
        coll={"origin": [-8, 0, -8], "size": [16, 14.4, 16]}, sel={"origin": [-8, 0, -8], "size": [16, 16, 16]},
        estados={"fnaf1:tipo": [0, 1, 2]}, perms=perms, seg=1.0))
    SONIDOS["fnaf1:mostrador_recepcion"] = "wood"


# ─────────────────────────────────────────────────────────────
# Arco: columnas de bastón y esquinas redondeadas
# ─────────────────────────────────────────────────────────────

def arco(R):
    A = Atlas(64, 64)
    baston = T.Lienzo(16, 16, CREMA)
    for k in range(-16, 32, 6):
        baston.linea(k, 15, k + 15, 0, (180, 34, 44))
        baston.linea(k + 1, 15, k + 16, 0, (180, 34, 44))
        baston.linea(k + 2, 15, k + 17, 0, (150, 26, 36))
    baston.ruido(2.0, 8301)
    baston.mult(np.linspace(0.78, 1.12, 16)[None, :] * np.ones((16, 16)))   # redondeo
    A.reg("baston", 0, 0, 16, 16, baston)
    oro = l_plastico(16, 8, 8302, DORADO)
    oro.rect(0, 3, 15, 3, (250, 220, 130))
    A.reg("oro", 16, 0, 16, 8, oro)
    A.reg("base", 16, 8, 16, 8, l_plastico(16, 8, 8303, (60, 34, 30)))
    yeso = T.Lienzo(16, 16, CREMA)
    yeso.mult(0.92 + 0.1 * T.fbm(16, 16, 8304, base=2, octavas=3))
    yeso.rect(0, 0, 15, 1, DORADO)
    A.reg("yeso", 32, 0, 16, 16, yeso)
    clave = R.tex("arco_vestibulo", A.imagen())
    b, o, d = A["baston"], A["oro"], A["base"]
    columnas = {
        0: [C([-5, 0, 2], [10, 3, 6], todas(d)), C([-4.4, 3, 2.6], [8.8, 1.2, 5.4], todas(o)),
            C([-3.5, 4.2, 3.2], [7, 11.8, 4.8], caras(n=b, e=b, w=b, u=b, d=b))],
        1: [C([-3.5, 0, 3.2], [7, 16, 4.8], caras(n=b, e=b, w=b, u=b, d=b))],
        2: [C([-3.5, 0, 3.2], [7, 10, 4.8], caras(n=b, e=b, w=b, u=b, d=b)),
            C([-4.6, 10, 2.4], [9.2, 1.6, 5.6], todas(o)), C([-5.4, 11.6, 1.8], [10.8, 3.0, 6.2], todas(o)),
            C([-5.8, 14.6, 1.6], [11.6, 1.4, 6.4], todas(o))],
    }
    geos = {}
    for pieza, cub in columnas.items():
        nombre = f"columna_arco_{pieza}"
        R.geo("fnaf1_" + nombre, geometria("geometry.fnaf1_" + nombre, 64, 64, [hueso("c", cub)]))
        geos[pieza] = "geometry.fnaf1_" + nombre
    perms = [{"condition": f"q.block_state('fnaf1:pieza') == {p}", "components": {"minecraft:geometry": geos[p]}}
             for p in (1, 2)]
    R.bloque("columna_arco", bloque("fnaf1:columna_arco", "Columna de Baston", geos[0], {"*": mat(clave)},
                                    coll={"origin": [-5, 0, 1.6], "size": [10, 16, 6.4]},
                                    sel={"origin": [-5.8, 0, 1.6], "size": [11.6, 16, 6.4]},
                                    estados={"fnaf1:pieza": [0, 1, 2]}, perms=perms, seg=1.0))
    SONIDOS["fnaf1:columna_arco"] = "wood"
    # Esquina redondeada (cuarto de círculo de radio 16 en la esquina superior del lado -Z del modelo), forrada con la
    # misma piel que el muro negro de la pizzería: cada rebanada toma su fila de la textura del muro (64 u = 1 bloque)
    muro = Image.open(os.path.join(TEX_BLOQUES, "pared_gastada_0.png")).convert("RGBA")
    clave_muro = R.tex("esquina_arco_muro", muro)
    cub = []
    for y0 in range(15, 0, -1):                                   # rebanadas de 1 px: curva suave
        z_borde = 8 - math.sqrt(max(0.0, 16 ** 2 - (y0 + 0.5) ** 2))
        if z_borde <= -7.7:
            break
        v = (15 - y0) * 4
        lado = [[0, v, (z_borde + 8) * 4, 4], "muro"]
        fila = [[0, v, 64, 4], "muro"]
        cub.append(C([-8, y0, -8], [16, 1, z_borde + 8], caras(d=fila, e=lado, w=lado, s=fila)))
    R.geo("fnaf1_esquina_arco", geometria("geometry.fnaf1_esquina_arco", 64, 64, [hueso("e", cub)]))
    R.bloque("esquina_arco", bloque("fnaf1:esquina_arco", "Esquina de Arco", "geometry.fnaf1_esquina_arco",
                                    {"*": mat(clave_muro), "muro": mat(clave_muro)},
                                    sel={"origin": [-8, 12, -8], "size": [16, 4, 8]}, seg=1.0))
    SONIDOS["fnaf1:esquina_arco"] = "stone"


# ─────────────────────────────────────────────────────────────
# Letreros: BIENVENIDOS (marquesina de 6 piezas) y SALIDA grande (3 piezas)
# ─────────────────────────────────────────────────────────────

LETRAS_5X7 = {
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "V": ["10001", "10001", "10001", "10001", "01010", "01010", "00100"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
}


def _texto_5x7(t, s, x, y, rgb, escala=1, avance=None):
    for ch in s:
        for ry, fila in enumerate(LETRAS_5X7[ch]):
            for rx, bit in enumerate(fila):
                if bit == "1":
                    t.rect(x + rx * escala, y + ry * escala, x + (rx + 1) * escala - 1, y + (ry + 1) * escala - 1, rgb)
        x += avance if avance else 6 * escala


# Paleta de los muros de la pizzería (pared_oscura / franja de pared_pizzeria)
TABLERO = (36, 34, 41)
ROJO_FRANJA = ((205, 38, 43), (172, 30, 34))
BLANCO_AJEDREZ = (250, 246, 235)
NEGRO_AJEDREZ = (26, 26, 31)


PIEZAS_BIENVENIDOS = 7       # el arco mide 9: con 7 queda centrado (1 bloque de muro a cada lado)
PIEZAS_SALIDA = 4             # puerta doble de 2 + los dos pilares: centrado sobre la puerta


def _estrella(t, cx, cy, r, rgb):
    """Estrella de 5 puntas rellena (como las del escenario)."""
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            px, py = x + 0.5, y + 0.5
            dentro = False
            for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
                if (ya > py) != (yb > py) and px < xa + (py - ya) * (xb - xa) / (yb - ya):
                    dentro = not dentro
            if dentro:
                t.pix(x, y, rgb)


def _marquesina(cuadro):
    """BIENVENIDOS en negro pizzería: 32 px por bloque, como los muros. Franja roja + ajedrez arriba y abajo,
    letras crema con sombra roja y una estrella en cada punta. Los cuadros blancos del ajedrez son los foquitos:
    arriba corren hacia un lado y abajo hacia el otro, así la luz da la vuelta al letrero."""
    W, H = 32 * PIEZAS_BIENVENIDOS, 32
    t = T.Lienzo(W, H, TABLERO)
    t.mult(0.92 + 0.12 * T.fbm(W, H, 8400, base=3, octavas=2))
    for y, col in ((0, ROJO_FRANJA[0]), (1, ROJO_FRANJA[1]), (30, ROJO_FRANJA[0]), (31, ROJO_FRANJA[1])):
        t.rect(0, y, W - 1, y, col)
    for i in range(W // 4):
        for y0, fase, sentido in ((2, 0, -1), (26, 1, 1)):
            x = i * 4
            if (i + fase) % 2:
                t.rect(x, y0, x + 3, y0 + 3, NEGRO_AJEDREZ)
                continue
            encendido = (i // 2 + sentido * cuadro) % 3 != 0
            col = BLANCO_AJEDREZ if encendido else (168, 162, 152)
            t.rect(x, y0, x + 3, y0 + 3, col)
            t.rect(x, y0 + 3, x + 3, y0 + 3, tuple(int(c * 0.82) for c in col))   # sombra inferior, como en la pared
    texto = "BIENVENIDOS"
    w = len(texto) * 13 - 3
    x0 = (W - w) // 2
    _texto_5x7(t, texto, x0 + 1, 10, (150, 24, 28), escala=2, avance=13)          # sombra roja
    _texto_5x7(t, texto, x0, 9, BLANCO_AJEDREZ, escala=2, avance=13)
    for cx in (x0 / 2, W - x0 / 2):
        _estrella(t, cx + 1, 16.5, 7.2, (150, 24, 28))
        _estrella(t, cx, 15.5, 7.2, BLANCO_AJEDREZ)
    return t


def _fuente_rotulo(px):
    """Letra de rótulo (Bahnschrift Bold, tipo DIN de señalización; si no está, Arial Bold)."""
    fuentes = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for nombre, variante in (("bahnschrift.ttf", b"Bold"), ("arialbd.ttf", None)):
        ruta = os.path.join(fuentes, nombre)
        if os.path.isfile(ruta):
            f = ImageFont.truetype(ruta, px)
            if variante:
                try:
                    f.set_variation_by_name(variante)
                except (OSError, ValueError):
                    pass
            return f
    return ImageFont.load_default()


def _pictograma_salida(d, x, y, esc, color):
    """Pictograma propio (40x24 a escala 1): monito corriendo hacia la derecha y el marco de la puerta."""
    def P(px, py):
        return (x + px * esc, y + py * esc)

    def trazo(pts, ancho):
        d.line([P(*q) for q in pts], fill=color, width=int(ancho * esc), joint="curve")
        for q in (pts[0], pts[-1]):
            r = ancho * esc / 2
            cx, cy = P(*q)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)

    cx, cy = P(19.0, 3.2)
    d.ellipse([cx - 3.0 * esc, cy - 3.0 * esc, cx + 3.0 * esc, cy + 3.0 * esc], fill=color)       # cabeza
    trazo([(17.2, 7.0), (12.6, 14.0)], 4.4)                                                       # torso
    trazo([(16.8, 8.2), (21.0, 10.6), (24.6, 8.2)], 2.8)                                          # brazo adelante
    trazo([(16.0, 8.4), (11.6, 9.8), (7.8, 13.4)], 2.8)                                           # brazo atrás
    trazo([(13.0, 14.2), (18.2, 17.6), (17.6, 22.4), (20.8, 22.6)], 3.2)                          # pierna adelante
    trazo([(12.0, 14.8), (8.4, 19.4), (2.6, 20.8)], 3.2)                                          # pierna atrás
    d.line([P(28.5, 24.0), P(28.5, 1.0), P(39.0, 1.0), P(39.0, 24.0)], fill=color, width=int(2.6 * esc),
           joint="curve")                                                                         # marco de puerta


def _salida(encendida):
    """SALIDA 256x48 (4 bloques a 64 px por bloque): caja negra con canto, acrílico verde con brillo arriba, filete
    blanco, pictograma propio y letra de rótulo con espaciado. Se dibuja a 4x y se reduce para que salga nítido."""
    W, H, E = 64 * PIEZAS_SALIDA, 48, 4
    img = Image.new("RGBA", (W * E, H * E), TABLERO + (255,))
    claro = np.array((52, 204, 108) if encendida else (20, 66, 38), float)
    oscuro = np.array((20, 132, 66) if encendida else (12, 42, 24), float)
    tinta = (250, 255, 251, 255) if encendida else (80, 108, 88, 255)
    x0, y0, x1, y1 = 5 * E, 5 * E, (W - 5) * E, (H - 5) * E
    ys = np.linspace(0.0, 1.0, y1 - y0)[:, None]
    xs = np.linspace(-1.0, 1.0, x1 - x0)[None, :]
    luz = np.clip((1.0 - 0.30 * xs ** 2) * (1.0 - 0.55 * ys), 0.0, 1.0)
    arr = oscuro + (claro - oscuro) * luz[..., None]
    if encendida:                                                 # reflejo del acrílico en la mitad de arriba
        arr = arr + (22.0 * np.clip(1.0 - ys / 0.42, 0.0, 1.0))[..., None]
    panel = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    mascara = Image.new("L", panel.size, 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, panel.size[0] - 1, panel.size[1] - 1], radius=3 * E, fill=255)
    img.paste(panel, (x0, y0), mascara)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([9 * E, 9 * E, (W - 9) * E, (H - 9) * E], radius=3 * E, outline=tinta, width=int(1.6 * E))

    texto, espacio = "SALIDA", 3.0
    f = _fuente_rotulo(100)
    caja = f.getbbox("H")
    alto_cap = caja[3] - caja[1]
    f = _fuente_rotulo(int(100 * (21.0 * E) / alto_cap))
    caja = f.getbbox("H")
    anchos = [f.getlength(ch) for ch in texto]
    ancho_txt = sum(anchos) + espacio * E * (len(texto) - 1)
    ancho = 40 * E + 12 * E + ancho_txt
    xa = (W * E - ancho) / 2
    _pictograma_salida(d, xa, 12 * E, E, tinta)
    xt = xa + 52 * E
    yt = (H * E - (caja[3] - caja[1])) / 2 - caja[1]
    for ch, w in zip(texto, anchos):
        d.text((xt, yt), ch, font=f, fill=tinta)
        xt += w + espacio * E

    peq = img.resize((W, H), Image.LANCZOS)
    t = T.Lienzo(W, H)
    a = np.asarray(peq).astype(np.float64)
    t.c = a[..., :3].copy()
    t.a = a[..., 3].copy()
    t.bisel(0, 0, W - 1, H - 1, 1.22, 0.66)                       # canto de la caja
    t.bisel(1, 1, W - 2, H - 2, 1.10, 0.80)
    t.bisel(4, 4, W - 5, H - 5, 0.70, 1.10)                       # el acrílico va metido en la caja
    return t


def letreros(R):
    A = Atlas(32, 32)
    A.reg("marco", 0, 0, 16, 8, l_plastico(16, 8, 8410, TABLERO))
    A.reg("rojo", 16, 0, 16, 8, l_plastico(16, 8, 8411, ROJO_FRANJA[1]))
    clave = R.tex("letreros_vestibulo", A.imagen())
    cuadros = [_marquesina(c) for c in range(3)]
    partes = []
    for p in range(PIEZAS_BIENVENIDOS):
        trozos = []
        for c in cuadros:
            tr = T.Lienzo(32, 32)
            tr.c = c.c[:, p * 32:(p + 1) * 32].copy()
            tr.a = c.a[:, p * 32:(p + 1) * 32].copy()
            trozos.append(tr)
        partes.append(R.tex(f"bienvenidos_{p}", T.tira_flipbook(trozos), flip={"ticks_per_frame": 6, "blend_frames": False}))
    cub = [C([-8, 0, 5.0], [16, 16, 3.0], caras(n=[[0, 0, 32, 32], "cara"], u=A["rojo"], d=A["rojo"], e=A["marco"],
                                                w=A["marco"]))]
    R.geo("fnaf1_letrero_bienvenidos", geometria("geometry.fnaf1_letrero_bienvenidos", 32, 32, [hueso("l", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:parte') == {p}",
              "components": {"minecraft:material_instances": {"*": mat(clave),
                                                              "cara": mat(partes[p], fd=False, ao=False)}}}
             for p in range(PIEZAS_BIENVENIDOS)]
    R.bloque("letrero_bienvenidos", bloque("fnaf1:letrero_bienvenidos", "Letrero Bienvenidos",
                                           "geometry.fnaf1_letrero_bienvenidos",
                                           {"*": mat(clave), "cara": mat(partes[0], fd=False, ao=False)}, luz=6,
                                           sel=_pared([-8, 0, 5], [16, 16, 3]),
                                           estados={"fnaf1:parte": list(range(PIEZAS_BIENVENIDOS))},
                                           perms=perms, seg=0.5))
    SONIDOS["fnaf1:letrero_bienvenidos"] = "metal"
    # SALIDA: 256x48 dividido en 4 partes de 64x48 (una por bloque)
    caras_t = {}
    for enc in (0, 1):
        t = _salida(enc)
        for p in range(PIEZAS_SALIDA):
            tr = T.Lienzo(64, 48)
            tr.c = t.c[:, p * 64:(p + 1) * 64].copy()
            tr.a = t.a[:, p * 64:(p + 1) * 64].copy()
            caras_t[(p, enc)] = R.tex(f"salida_grande_{p}_{enc}", tr.imagen())
    cub = [C([-8, 2, 4.4], [16, 12, 3.6], caras(n=[[0, 0, 32, 32], "cara"], u=A["marco"], d=A["marco"], e=A["marco"],
                                               w=A["marco"]))]
    R.geo("fnaf1_salida_grande", geometria("geometry.fnaf1_salida_grande", 32, 32, [hueso("s", cub)]))
    perms = [{"condition": f"q.block_state('fnaf1:parte') == {p} && q.block_state('fnaf1:encendida') == {e}",
              "components": {"minecraft:material_instances": {"*": mat(clave),
                                                              "cara": mat(caras_t[(p, e)], fd=False if e else None,
                                                                          ao=False if e else None)},
                             "minecraft:light_emission": 6 if e else 0}}
             for p in range(PIEZAS_SALIDA) for e in (0, 1)]
    R.bloque("salida_grande", bloque("fnaf1:salida_grande", "Letrero de Salida Grande", "geometry.fnaf1_salida_grande",
                                     {"*": mat(clave), "cara": mat(caras_t[(0, 1)], fd=False, ao=False)}, luz=6,
                                     sel=_pared([-8, 2, 4.4], [16, 12, 3.6]),
                                     estados={"fnaf1:parte": list(range(PIEZAS_SALIDA)), "fnaf1:encendida": [1, 0]},
                                     perms=perms, seg=0.5))
    SONIDOS["fnaf1:salida_grande"] = "metal"


# ─────────────────────────────────────────────────────────────
# Banca de espera (sentable), lámpara colgante y maceta
# ─────────────────────────────────────────────────────────────

def muebles(R):
    A = Atlas(64, 64)
    A.reg("vinil", 0, 0, 32, 16, l_cuero(32, 16, 8501, rgb=(44, 42, 48), capitoneado=True, canal=5))
    A.reg("vinil_lado", 32, 0, 16, 16, l_cuero(16, 16, 8502, rgb=(32, 31, 36)))
    A.reg("cromo", 48, 0, 8, 8, l_cromo(8, 8, 8503))
    pantalla = l_plastico(16, 8, 8504, (176, 36, 40))
    pantalla.rect(0, 6, 15, 7, (250, 220, 130))
    A.reg("pantalla", 0, 16, 16, 8, pantalla)
    A.reg("interior", 16, 16, 16, 8, l_plastico(16, 8, 8505, (240, 226, 190)))
    foco_on = T.Lienzo(8, 8, (255, 240, 190))
    foco_on.elipse(3.5, 3.5, 2.5, 2.5, (255, 255, 235))
    A.reg("foco_on", 32, 16, 8, 8, foco_on)
    A.reg("foco_off", 40, 16, 8, 8, l_plastico(8, 8, 8506, (120, 110, 90)))
    A.reg("cadena", 48, 16, 4, 8, l_cromo(4, 8, 8507))
    maceta = l_plastico(16, 16, 8508, NEGRO_MUEBLE)
    maceta.rect(0, 0, 15, 2, (26, 25, 30))
    maceta.rect(0, 3, 15, 3, (172, 30, 34))                                # filete rojo bajo el borde
    A.reg("maceta", 0, 24, 16, 16, maceta)
    A.reg("tierra", 16, 24, 8, 8, l_plastico(8, 8, 8509, (60, 40, 26), bisel=False))
    hoja = T.Lienzo(16, 24, (0, 0, 0), a=0)
    for k in range(5):                                            # hoja de palma: nervadura + foliolos
        cx = 7.5 + math.sin(k) * 0.5
        hoja.linea(cx, 23, cx, 2, (60, 120, 50), a=255)
    for y in range(3, 22, 2):
        largo = 6 * math.sin(math.pi * (y - 2) / 21)
        hoja.linea(7.5, y, 7.5 - largo, y - 2, (70, 150, 60), a=255)
        hoja.linea(7.5, y, 7.5 + largo, y - 2, (60, 140, 55), a=255)
    A.reg("hoja", 24, 24, 16, 24, hoja)
    clave = R.tex("muebles_vestibulo", A.imagen())
    banca = [
        C([-7.5, 4.0, -5.5], [15, 2.6, 10], caras(u=A["vinil"], n=A["vinil_lado"], s=A["vinil_lado"], e=A["vinil_lado"],
                                                 w=A["vinil_lado"], d=A["cromo"])),
        C([-7.5, 6.0, 4.5], [15, 9.0, 3], caras(n=A["vinil"], s=A["vinil_lado"], e=A["vinil_lado"], w=A["vinil_lado"],
                                               u=A["vinil_lado"], d=A["vinil_lado"]), rot=[-8, 0, 0], piv=[0, 6, 6]),
    ]
    for x in (-6.5, 5.5):
        banca.append(C([x, 0, -4.5], [1, 4.0, 1], todas(A["cromo"])))
        banca.append(C([x, 0, 3.5], [1, 4.0, 1], todas(A["cromo"])))
        banca.append(C([x, 0.2, -4.5], [1, 0.8, 9], todas(A["cromo"])))
    R.geo("fnaf1_banca_espera", geometria("geometry.fnaf1_banca_espera", 64, 64, [hueso("b", banca)]))
    R.bloque("banca_espera", bloque("fnaf1:banca_espera", "Banca de Espera", "geometry.fnaf1_banca_espera",
                                    {"*": mat(clave)}, coll={"origin": [-7.5, 0, -5.5], "size": [15, 6.6, 13.5]},
                                    sel={"origin": [-7.5, 0, -5.5], "size": [15, 15, 13.5]},
                                    extra={"fnaf1:silla_cc": {}}, seg=0.8))
    SONIDOS["fnaf1:banca_espera"] = "cloth"
    lampara = [
        C([-1.5, 15.2, -1.5], [3, 0.8, 3], todas(A["cromo"])),
        C([-0.4, 9.6, -0.4], [0.8, 5.6, 0.8], todas(A["cadena"])),
        C([-1.6, 8.8, -1.6], [3.2, 1.0, 3.2], caras(n=A["pantalla"], s=A["pantalla"], e=A["pantalla"], w=A["pantalla"],
                                                   u=A["pantalla"], d=A["interior"])),
        C([-3.2, 6.8, -3.2], [6.4, 2.0, 6.4], caras(n=A["pantalla"], s=A["pantalla"], e=A["pantalla"], w=A["pantalla"],
                                                   u=A["pantalla"], d=A["interior"])),
        C([-1.0, 5.8, -1.0], [2.0, 1.4, 2.0], todas([A["foco_on"], "foco"])),
    ]
    R.geo("fnaf1_lampara_colgante", geometria("geometry.fnaf1_lampara_colgante", 64, 64, [hueso("l", lampara)]))
    perms = [{"condition": f"q.block_state('fnaf1:encendida') == {e}",
              "components": {"minecraft:material_instances": {
                  "*": mat(clave), "foco": mat(clave, fd=False if e else None, ao=False if e else None)}}}
             for e in (0, 1)]
    R.bloque("lampara_colgante", bloque("fnaf1:lampara_colgante", "Lampara Colgante", "geometry.fnaf1_lampara_colgante",
                                        {"*": mat(clave), "foco": mat(clave, fd=False, ao=False)},
                                        sel={"origin": [-3.2, 5.8, -3.2], "size": [6.4, 10.2, 6.4]},
                                        estados={"fnaf1:encendida": [1, 0]}, perms=perms, rotar=False, seg=0.3))
    SONIDOS["fnaf1:lampara_colgante"] = "glass"
    planta = [C([-3, 0, -3], [6, 6, 6], caras(n=A["maceta"], s=A["maceta"], e=A["maceta"], w=A["maceta"], u=A["tierra"],
                                              d=A["maceta"])),
              C([-0.5, 5.5, -0.5], [1, 7, 1], todas(A["tierra"]))]
    for ang in (0, 60, 120, 180, 240, 300):
        planta.append(C([-4, 10, -0.05], [8, 12, 0.1], caras(n=[A["hoja"], "hoja"], s=[A["hoja"], "hoja"]),
                        rot=[-28, ang, 0], piv=[0, 11, 0]))
    R.geo("fnaf1_maceta_planta", geometria("geometry.fnaf1_maceta_planta", 64, 64, [hueso("p", planta)]))
    R.bloque("maceta_planta", bloque("fnaf1:maceta_planta", "Maceta con Palma", "geometry.fnaf1_maceta_planta",
                                     {"*": mat(clave), "hoja": mat(clave, "alpha_test")},
                                     coll={"origin": [-3, 0, -3], "size": [6, 6, 6]}, sel={"origin": [-3, 0, -3], "size": [6, 16, 6]},
                                     seg=0.4))
    SONIDOS["fnaf1:maceta_planta"] = "grass"


def construir(R):
    revestimiento(R)
    alfombras(R)
    mostrador(R)
    arco(R)
    letreros(R)
    muebles(R)


def main():
    import fnaf1_oficina_v9 as OF
    R = Registro()
    construir(R)
    OF.SONIDO_BLOQUE.update(SONIDOS)
    OF.escribir(R)
    print(f"Vestíbulo v5: {len(R.bp)} bloques | {len([k for k in R.rp if k.startswith('models/')])} geometrías | "
          f"{len(R.terrain)} texturas | {len(R.flip)} animadas")


if __name__ == "__main__":
    main()
