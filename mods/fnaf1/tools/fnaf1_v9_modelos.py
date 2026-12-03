"""
Modelos 3D v9 (parte 1) — framework + arquitectura + escritorio + monitores + reloj + energía + lámpara + silla.

Convenciones (las mismas del mod):
  * Frente del modelo = -Z (norte). Espalda = +Z. Con `minecraft:cardinal_direction` = D el frente mira hacia D.
  * Geometrías de bloque: hasta 30 px por eje, dentro de ±30 px del origen y con al menos 1 px dentro del bloque.
  * collision_box / selection_box siempre dentro de [-8,0,-8]..[8,16,8].
  * Todas las piezas con geometría propia usan light_dampening 0 (si no, Bedrock las pinta negras).
  * Diseños simétricos o tolerantes a espejo en X (las caras con texto van solo al frente).
"""

import math
import numpy as np
from PIL import Image

import fnaf1_v9_tex as T

CARAS = ("north", "south", "east", "west", "up", "down")
LADOS = ("north", "south", "east", "west")


# ─────────────────────────────────────────────────────────────
# Registro de todo lo que se genera
# ─────────────────────────────────────────────────────────────

class Registro:
    def __init__(self):
        self.png = {}        # ruta relativa a RP (con .png) -> PIL.Image
        self.terrain = {}    # clave terrain_texture -> ruta sin extensión
        self.flip = []       # entradas de flipbook_textures.json
        self.rp = {}         # ruta relativa a RP -> json (geos, entidades, partículas, animaciones)
        self.bp = {}         # ruta relativa a BP -> json (bloques, entidades)
        self.nombres = {}    # id bloque -> nombre visible (para el resumen)

    def tex(self, nombre, img, flip=None):
        """Textura de bloque registrada en terrain_texture.json (y opcionalmente animada)."""
        ruta = f"textures/fnaf1/blocks/{nombre}"
        self.png[ruta + ".png"] = img
        clave = f"fnaf1_{nombre}"
        self.terrain[clave] = ruta
        if flip:
            ent = {"flipbook_texture": ruta, "atlas_tile": clave}
            ent.update(flip)
            self.flip.append(ent)
        return clave

    def tex_entidad(self, nombre, img):
        ruta = f"textures/fnaf1/entity/{nombre}"
        self.png[ruta + ".png"] = img
        return ruta

    def tex_particula(self, nombre, img):
        ruta = f"textures/fnaf1/particles/{nombre}"
        self.png[ruta + ".png"] = img
        return ruta

    def geo(self, archivo, obj, entidad=False):
        self.rp[f"models/{'entity' if entidad else 'blocks'}/{archivo}.geo.json"] = obj

    def bloque(self, archivo, obj):
        self.bp[f"blocks/{archivo}.json"] = obj
        b = obj["minecraft:block"]
        self.nombres[b["description"]["identifier"]] = b["components"].get("minecraft:display_name", "")


# ─────────────────────────────────────────────────────────────
# Atlas + cubos
# ─────────────────────────────────────────────────────────────

class Atlas:
    def __init__(self, w, h, rgb=(0, 0, 0), a=0):
        self.w, self.h = w, h
        self.t = T.Lienzo(w, h, rgb, a=a)
        self.r = {}

    def reg(self, nombre, x, y, w, h, lienzo=None):
        assert x >= 0 and y >= 0 and x + w <= self.w and y + h <= self.h, (nombre, x, y, w, h)
        self.r[nombre] = (x, y, w, h)
        if lienzo is not None:
            self.t.pegar(lienzo, x, y, reemplazar_alfa=True)
        return (x, y, w, h)

    def __getitem__(self, k):
        return self.r[k]

    def imagen(self):
        return self.t.imagen()


def _cara(reg, mat=None):
    x, y, w, h = reg
    d = {"uv": [round(x, 4), round(y, 4)], "uv_size": [round(w, 4), round(h, 4)]}
    if mat:
        d["material_instance"] = mat
    return d


def C(origen, tam, uv, rot=None, piv=None):
    """Cubo Bedrock. uv: {cara: region | (region, material)}; las caras ausentes no se dibujan."""
    c = {"origin": [round(v, 4) for v in origen], "size": [round(v, 4) for v in tam], "uv": {}}
    for f, r in uv.items():
        if r is None:
            continue
        if isinstance(r, list):
            c["uv"][f] = _cara(r[0], r[1])
        else:
            c["uv"][f] = _cara(r)
    if rot:
        c["rotation"] = [round(v, 4) for v in rot]
        c["pivot"] = [round(v, 4) for v in (piv if piv is not None else origen)]
    return c


def todas(reg, sin=(), mat=None):
    return {f: ([reg, mat] if mat else reg) for f in CARAS if f not in sin}


def caras(**kw):
    out = {}
    alias = {"n": "north", "s": "south", "e": "east", "w": "west", "u": "up", "d": "down"}
    for k, v in kw.items():
        out[alias.get(k, k)] = v
    return out


def hueso(nombre, cubos=None, piv=(0, 0, 0), padre=None, rot=None):
    b = {"name": nombre, "pivot": [round(v, 4) for v in piv]}
    if padre:
        b["parent"] = padre
    if rot:
        b["rotation"] = rot
    if cubos:
        b["cubes"] = cubos
    return b


def geometria(ident, tw, th, huesos, extra=None):
    desc = {"identifier": ident, "texture_width": tw, "texture_height": th}
    if extra:
        desc.update(extra)
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": desc, "bones": huesos}]}


# ─────────────────────────────────────────────────────────────
# Bloques
# ─────────────────────────────────────────────────────────────

def perms_cardinales():
    rot = {"north": 0, "east": 270, "south": 180, "west": 90}
    return [
        {"condition": f"q.block_state('minecraft:cardinal_direction') == '{d}'",
         "components": {"minecraft:transformation": {"rotation": [0, r, 0]}}}
        for d, r in rot.items()
    ]


def mat(tex, metodo="opaque", fd=None, ao=None):
    d = {"texture": tex, "render_method": metodo}
    if fd is not None:
        d["face_dimming"] = fd
    if ao is not None:
        d["ambient_occlusion"] = ao
    return d


def bloque(ident, nombre, geo, mats, coll=False, sel=None, luz=None, damp=0, estados=None,
           rotar=True, perms=None, extra=None, categoria="items", seg=0.5):
    desc = {"identifier": ident, "menu_category": {"category": categoria}}
    if rotar:
        desc["traits"] = {"minecraft:placement_direction": {
            "enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
    if estados:
        desc["states"] = estados
    comps = {
        "minecraft:display_name": nombre,
        "minecraft:geometry": geo,
        "minecraft:material_instances": mats,
        "minecraft:collision_box": coll,
        "minecraft:selection_box": sel if sel is not None else {"origin": [-8, 0, -8], "size": [16, 16, 16]},
        "minecraft:destructible_by_mining": {"seconds_to_destroy": seg},
        "minecraft:light_dampening": damp,
    }
    if luz is not None:
        comps["minecraft:light_emission"] = luz
    if extra:
        comps.update(extra)
    p = (perms_cardinales() if rotar else []) + (perms or [])
    blk = {"format_version": "1.21.90", "minecraft:block": {"description": desc, "components": comps}}
    if p:
        blk["minecraft:block"]["permutations"] = p
    return blk


def caja(o, s):
    """collision/selection box recortada a la celda."""
    x0, y0, z0 = o
    x1, y1, z1 = o[0] + s[0], o[1] + s[1], o[2] + s[2]
    x0, z0 = max(-8, x0), max(-8, z0)
    x1, z1 = min(8, x1), min(8, z1)
    y0, y1 = max(0, y0), min(16, y1)
    return {"origin": [round(x0, 3), round(y0, 3), round(z0, 3)],
            "size": [round(x1 - x0, 3), round(y1 - y0, 3), round(z1 - z0, 3)]}


# ─────────────────────────────────────────────────────────────
# Pintores de regiones reutilizables
# ─────────────────────────────────────────────────────────────

def l_acero(w, h, seed, rgb=(76, 82, 88), bisel=True, remaches=(), cepillado=True, oxido_n=0, luz=1.18, sombra=0.66):
    t = T.base_acero(w, h, seed, rgb, cepillado)
    if bisel and w > 2 and h > 2:
        t.bisel(0, 0, w - 1, h - 1, luz, sombra)
    for (x, y) in remaches:
        t.remache(x, y)
    if oxido_n:
        T.oxido(t, seed + 50, n=oxido_n, zona=(0, h * 0.55, w - 1, h - 1), fuerza=0.4)
    return t


def l_plastico(w, h, seed, rgb, bisel=True, grano_amp=2.2):
    t = T.Lienzo(w, h, rgb)
    n = T.fbm(w, h, seed, base=2, octavas=3)
    t.mult(0.93 + 0.12 * n)
    t.ruido(grano_amp, seed + 1)
    if bisel and w > 2 and h > 2:
        t.bisel(0, 0, w - 1, h - 1, 1.14, 0.72)
    return t


def l_cromo(w, h, seed, vertical=True):
    t = T.Lienzo(w, h, (150, 156, 164))
    if vertical:
        perfil = np.array([0.65, 0.9, 1.35, 1.55, 1.2, 0.95, 0.8, 0.7])
        for x in range(w):
            t.mult(perfil[int(x * len(perfil) / w)], x, 0, x, h - 1)
    else:
        perfil = np.array([0.65, 0.9, 1.35, 1.55, 1.2, 0.95, 0.8, 0.7])
        for y in range(h):
            t.mult(perfil[int(y * len(perfil) / h)], 0, y, w - 1, y)
    t.ruido(3, seed)
    return t


def l_cuero(w, h, seed, rgb=(46, 38, 36), capitoneado=False, canal=6):
    t = T.Lienzo(w, h, rgb)
    n = T.fbm(w, h, seed, base=4, octavas=3)
    t.mult(0.86 + 0.26 * n)
    t.ruido(2.2, seed + 1)
    if capitoneado:
        for y in range(canal - 1, h, canal):
            t.mult(0.62, 0, y, w - 1, y)
            if y + 1 < h:
                t.mult(1.22, 0, y + 1, w - 1, y + 1)
            if y - 1 >= 0:
                t.mult(0.86, 0, y - 1, w - 1, y - 1)
        for y in range(canal - 1, h, canal * 2):
            for x in range(canal // 2, w, canal):
                t.pixmul(x, y, 0.5)
        t.manchas(seed + 3, 3, (90, 80, 74), 0.18, radio=(2, 4))  # brillo gastado
    t.bisel(0, 0, w - 1, h - 1, 1.1, 0.8)
    return t


def l_papel(w, h, seed, rgb=(226, 222, 206), lineas=True, garabatos=0, color_tinta=(52, 60, 96)):
    t = T.Lienzo(w, h, rgb)
    n = T.fbm(w, h, seed, base=2, octavas=3)
    t.mult(0.94 + 0.08 * n)
    t.ruido(2.0, seed + 1)
    rng = np.random.default_rng(seed + 2)
    if lineas:
        for y in range(3, h - 1, 3):
            t.mult(0.9, 1, y, w - 2, y)
    for _ in range(garabatos):
        y = rng.integers(2, max(3, h - 2))
        x0 = rng.integers(1, max(2, w // 3))
        x1 = min(w - 2, x0 + rng.integers(w // 3, max(w // 3 + 1, w - 2)))
        for x in range(x0, x1):
            if rng.random() < 0.82:
                t.pix(x, y + (1 if rng.random() < 0.15 else 0), color_tinta, t=0.75)
    t.bisel(0, 0, w - 1, h - 1, 1.03, 0.86)
    return t


# ─────────────────────────────────────────────────────────────
# 1. ARQUITECTURA (bloques completos con material por cara)
# ─────────────────────────────────────────────────────────────

# `fnaf1:cara` indica qué cara mira hacia la oficina (las demás conservan el aspecto del pasillo)
CARA_ESTADO = {0: None, 1: "north", 2: "south", 3: "east", 4: "west"}


def _bloque_muro(R, ident, nombre, claves_var, tex_exterior, cat="construction"):
    perms = []
    for var, clave in enumerate(claves_var):
        for cara_id, cara in CARA_ESTADO.items():
            if cara is None:
                mi = {"*": mat(clave)}
            else:
                mi = {"*": mat(tex_exterior), cara: mat(clave)}
            perms.append({
                "condition": f"q.block_state('fnaf1:var') == {var} && q.block_state('fnaf1:cara') == {cara_id}",
                "components": {"minecraft:material_instances": mi},
            })
    blk = bloque(ident, nombre, "minecraft:geometry.full_block", {"*": mat(claves_var[0])},
                 coll=True, sel={"origin": [-8, 0, -8], "size": [16, 16, 16]}, damp=15, rotar=False,
                 estados={"fnaf1:var": list(range(len(claves_var))), "fnaf1:cara": [0, 1, 2, 3, 4]},
                 perms=perms, categoria=cat, seg=1.5)
    blk["minecraft:block"]["components"].pop("minecraft:light_emission", None)
    return blk


def arquitectura(R):
    pared = [R.tex(f"pared_oficina_{v}", T.pared_oficina(v).imagen()) for v in range(4)]
    franja = [R.tex(f"franja_oficina_{v}", T.franja_oficina(v).imagen()) for v in range(4)]
    zocalo = [R.tex(f"zocalo_oficina_{v}", T.zocalo_oficina(v).imagen()) for v in range(4)]
    R.bloque("pared_oficina", _bloque_muro(R, "fnaf1:pared_oficina", "Muro de Concreto de Oficina FNAF", pared, "fnaf1_pared_oscura"))
    R.bloque("franja_oficina", _bloque_muro(R, "fnaf1:franja_oficina", "Muro con Franja de Cuadros FNAF", franja, "fnaf1_pared_pizzeria"))
    R.bloque("zocalo_oficina", _bloque_muro(R, "fnaf1:zocalo_oficina", "Zoclo de Concreto de Oficina FNAF", zocalo, "fnaf1_pared_oscura"))

    # Piso de baldosas con 5 variantes (4 = coladera)
    pisos = [R.tex(f"piso_oficina_{v}", T.piso_oficina(v).imagen()) for v in range(5)]
    perms = [{"condition": f"q.block_state('fnaf1:var') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(k)}}} for v, k in enumerate(pisos)]
    R.bloque("piso_oficina", bloque(
        "fnaf1:piso_oficina", "Piso de Baldosas de Oficina FNAF", "minecraft:geometry.full_block",
        {"*": mat(pisos[0])}, coll=True, damp=15, rotar=False,
        estados={"fnaf1:var": [0, 1, 2, 3, 4]}, perms=perms, categoria="construction", seg=1.5))

    techo = R.tex("techo_oficina", T.techo_oficina().imagen())
    R.bloque("techo_oficina", bloque(
        "fnaf1:techo_oficina", "Techo de Lamina de Oficina FNAF", "minecraft:geometry.full_block",
        {"*": mat("fnaf1_pared_oscura"), "down": mat(techo)}, coll=True, damp=15, rotar=False,
        categoria="construction", seg=1.5))

    marcos = [R.tex(f"marco_acero_{v}", T.marco_acero(v).imagen()) for v in range(3)]
    perms = [{"condition": f"q.block_state('fnaf1:tipo') == {v}",
              "components": {"minecraft:material_instances": {"*": mat(k)}}} for v, k in enumerate(marcos)]
    R.bloque("marco_acero", bloque(
        "fnaf1:marco_acero", "Marco de Acero Remachado FNAF", "minecraft:geometry.full_block",
        {"*": mat(marcos[0])}, coll=True, damp=15, rotar=False,
        estados={"fnaf1:tipo": [0, 1, 2]}, perms=perms, categoria="construction", seg=2.0))

    # Vidrio armado (mismo id de siempre, light_dampening 15 -> cero fuga de luz al pasillo)
    vid = R.tex("vidrio_oficina", T.vidrio_oficina().imagen())
    R.bloque("vidrio_oficina", bloque(
        "fnaf1:vidrio_oficina", "Cristal de Seguridad FNAF", "minecraft:geometry.full_block",
        {"*": mat(vid, "blend", fd=False, ao=False)}, coll=True, damp=15, rotar=False,
        categoria="construction", seg=0.6))


# ─────────────────────────────────────────────────────────────
# 2. ESCRITORIO METÁLICO (4 piezas: rodilla atrás/frente, pedestal atrás/frente con cajones)
# ─────────────────────────────────────────────────────────────

def escritorio(R):
    A = Atlas(64, 64)
    # Cubierta laminada oscura (tilea entre bloques)
    top = T.Lienzo(32, 32, (80, 78, 74))
    top.mult(0.9 + 0.16 * T.fbm(32, 32, 7001, base=2, octavas=4))
    top.ruido(2.6, 7002)
    rng = np.random.default_rng(7003)
    for _ in range(40):
        top.pixmul(rng.integers(0, 32), rng.integers(0, 32), rng.uniform(1.08, 1.2))  # motas del laminado
    top.rayones(7004, 6, f=1.12, largo=(4, 10), angulo=0.1)
    top.manchas(7005, 2, (64, 60, 56), 0.2, radio=(3, 5))
    A.reg("top", 0, 0, 32, 32, top)
    canto = T.Lienzo(32, 4, (152, 156, 160))
    canto.ruido(4, 7006)
    canto.mult(1.25, 0, 0, 31, 0)
    canto.mult(0.7, 0, 3, 31, 3)
    A.reg("canto", 32, 0, 32, 4, canto)
    A.reg("acero", 32, 4, 32, 28, l_acero(32, 28, 7007, rgb=(60, 64, 69), luz=1.1, sombra=0.75))
    cajon = l_acero(32, 10, 7008, rgb=(68, 72, 77), luz=1.25, sombra=0.6)
    cajon.rect(12, 2, 19, 4, (196, 192, 176))     # portaetiqueta
    cajon.bisel(12, 2, 19, 4, 1.1, 0.7)
    cajon.rect(13, 3, 17, 3, (90, 86, 80))
    A.reg("cajon", 0, 32, 32, 10, cajon)
    A.reg("cromo", 32, 32, 8, 4, l_cromo(8, 4, 7009, vertical=False))
    A.reg("zoclo", 40, 32, 24, 4, l_plastico(24, 4, 7010, (28, 28, 30), bisel=False))
    A.reg("os", 40, 36, 24, 8, l_acero(24, 8, 7011, rgb=(34, 36, 38), bisel=False))
    panel = l_acero(32, 22, 7012, rgb=(54, 58, 62), luz=1.08, sombra=0.8)
    for y in (6, 15):
        panel.mult(1.3, 1, y, 30, y)
        panel.mult(0.6, 1, y + 1, 30, y + 1)
    for x in range(6, 27, 3):
        panel.rect(x, 9, x + 1, 12, (24, 25, 27))
    panel.elipse(25, 3.5, 2, 1.6, (18, 18, 20))   # pasacables
    A.reg("panel", 0, 42, 32, 22, panel)
    A.reg("faldon", 32, 44, 32, 6, l_acero(32, 6, 7013, rgb=(62, 66, 71)))
    oscuro = l_acero(32, 14, 7014, rgb=(30, 32, 34), bisel=False)
    A.reg("hueco", 32, 50, 32, 14, oscuro)
    clave = R.tex("escritorio_oficina", A.imagen())

    top_u = A["top"]

    def tablero(frente):
        z0, d = (-9.0, 17.0) if frente else (-8.0, 16.0)
        return C([-8, 14.5, z0], [16, 1.5, d], caras(u=top_u, d=A["os"], n=A["canto"], s=A["canto"], e=A["canto"], w=A["canto"]))

    piezas = {}
    # 0: rodilla atrás (panel de modestia contra la pared)
    piezas[0] = [
        tablero(False),
        C([-8, 1.5, 6.3], [16, 13, 1.3], caras(n=A["panel"], s=A["os"], u=A["os"], e=A["os"], w=A["os"])),
        C([-8, 0.4, 5.6], [16, 1.1, 2.4], caras(n=A["hueco"], u=A["hueco"], e=A["hueco"], w=A["hueco"])),
    ]
    # 1: rodilla frente (faldón bajo el borde)
    piezas[1] = [
        tablero(True),
        C([-8, 12.6, -8.6], [16, 1.9, 1.2], caras(n=A["faldon"], d=A["os"], s=A["hueco"])),
    ]
    # 2: pedestal atrás (caja cerrada)
    piezas[2] = [
        tablero(False),
        C([-7.5, 0.6, -8], [15, 13.9, 15.5], caras(e=A["acero"], w=A["acero"], s=A["acero"])),
        C([-7, 0, -8], [14, 0.6, 15], caras(e=A["zoclo"], w=A["zoclo"], s=A["zoclo"])),
    ]
    # 3: pedestal frente con 3 cajones y jaladeras cromadas
    cajones = [(10.4, 3.6), (5.6, 4.4), (1.0, 4.2)]
    cub3 = [
        tablero(True),
        C([-7.5, 0.6, -7.5], [15, 13.9, 15.5], caras(n=A["acero"], e=A["acero"], w=A["acero"])),
        C([-7, 0, -7], [14, 0.6, 15], caras(n=A["zoclo"], e=A["zoclo"], w=A["zoclo"])),
    ]
    for (y, h) in cajones:
        cub3.append(C([-7, y, -8.0], [14, h, 0.5], caras(n=A["cajon"], e=A["acero"], w=A["acero"], u=A["acero"], d=A["os"])))
        cub3.append(C([-2.5, y + h / 2 - 0.35, -8.6], [5, 0.7, 0.6], todas(A["cromo"])))
    piezas[3] = cub3

    for k, cubos in piezas.items():
        R.geo(f"fnaf1_escritorio_{k}", geometria(f"geometry.fnaf1_escritorio_{k}", 64, 64, [hueso("mesa", cubos)]))
    # El hueco para las piernas (piezas 0/1) amortigua un poco la luz -> queda en sombra como un escritorio real.
    perms = [{"condition": f"q.block_state('fnaf1:pieza') == {k}",
              "components": {"minecraft:geometry": f"geometry.fnaf1_escritorio_{k}",
                             "minecraft:light_dampening": 4 if k in (0, 1) else 0}} for k in piezas]
    R.bloque("escritorio_oficina", bloque(
        "fnaf1:escritorio_oficina", "Escritorio Metalico de Guardia FNAF", "geometry.fnaf1_escritorio_0",
        {"*": mat(clave)}, coll={"origin": [-8, 0, -8], "size": [16, 16, 16]},
        sel={"origin": [-8, 0, -8], "size": [16, 16, 16]}, estados={"fnaf1:pieza": [0, 1, 2, 3]},
        perms=perms, seg=1.2))


# ─────────────────────────────────────────────────────────────
# 3. PILA CLÁSICA DE MONITORES CRT (3 monitores, pantallas animadas por flipbook, encendida/apagada)
# ─────────────────────────────────────────────────────────────

def _pantalla_crt(cuadro, total, seed, tinte, etiqueta):
    """Cuadro 32x32 de CRT de vigilancia: fósforo, scanlines, barra de sincronía que baja y ruido."""
    t = T.Lienzo(32, 32, (0, 0, 0))
    rng = np.random.default_rng(seed + cuadro * 17)
    base = np.array(tinte, dtype=np.float64)
    yy, xx = np.mgrid[0:32, 0:32]
    # Imagen "de cámara": pasillo genérico en perspectiva (líneas de fuga + puerta al fondo)
    img = np.full((32, 32), 0.22)
    img += 0.10 * T.fbm(32, 32, seed + 3, base=2, octavas=3)
    for (x0, y0, x1, y1) in [(2, 26, 12, 15), (30, 26, 20, 15), (2, 7, 12, 12), (30, 7, 20, 12)]:
        n = 40
        for i in range(n + 1):
            f = i / n
            px, py = int(round(x0 + (x1 - x0) * f)), int(round(y0 + (y1 - y0) * f))
            if 0 <= px < 32 and 0 <= py < 32:
                img[py, px] += 0.28
    img[12:16, 13:19] += 0.18          # puerta al fondo
    img[13:15, 14:18] -= 0.15
    # Barra de sincronía vertical que recorre la pantalla
    fase = (cuadro / total) * 32
    banda = np.exp(-(((yy - fase) % 32) - 3) ** 2 / 6.0)
    img += 0.22 * banda
    img += rng.normal(0, 0.06, (32, 32))   # nieve
    img *= np.where(yy % 2 == 0, 1.0, 0.72)  # scanlines
    # Viñeta (esquinas del tubo más oscuras)
    d = np.sqrt(((xx - 15.5) / 16) ** 2 + ((yy - 15.5) / 12) ** 2)
    img *= np.clip(1.15 - 0.55 * d ** 2, 0.25, 1.0)
    t.c = np.clip(img, 0, 1.4)[..., None] * base[None, None, :]
    # Rótulo de cámara + punto REC parpadeante
    t.texto(etiqueta, 3, 6, tuple(np.minimum(255, base * 1.25)), t=0.85)
    if cuadro % 4 < 2:
        t.rect(25, 6, 26, 7, (255, 60, 50))
    return t


def pila_monitores(R):
    A = Atlas(64, 64)
    caso = (64, 62, 58)

    def frente(w, h, seed):
        f = l_plastico(w, h, seed, caso)
        mx, my = max(2, w // 9), max(2, h // 8)
        f.rect(mx, my, w - 1 - mx, h - 1 - my * 2, (12, 13, 12))      # hueco del tubo
        f.bisel(mx - 1, my - 1, w - mx, h - my * 2, 0.7, 1.2)          # bisel interior
        f.rect(w - 6, h - my - 1, w - 5, h - my, (90, 230, 120))       # LED de encendido
        f.rect(w - 10, h - my - 1, w - 9, h - my, (40, 40, 40))        # botón
        f.rect(3, h - my - 1, 9, h - my - 1, (52, 50, 47))             # rejilla de bocina
        return f

    A.reg("f1", 0, 0, 26, 19, frente(26, 19, 7101))
    A.reg("f2", 26, 0, 22, 16, frente(22, 16, 7102))
    A.reg("f3", 48, 0, 16, 13, frente(16, 13, 7103))
    lado = l_plastico(24, 20, 7104, caso)
    for y in range(3, 17, 2):
        lado.rect(14, y, 21, y, (30, 29, 28))
    A.reg("lado", 0, 19, 24, 20, lado)
    arriba = l_plastico(26, 22, 7105, caso)
    for x in range(4, 23, 2):
        arriba.rect(x, 12, x, 19, (30, 29, 28))
    arriba.manchas(7106, 3, (96, 92, 84), 0.25, radio=(2, 4))       # polvo arriba
    A.reg("arriba", 24, 19, 26, 22, arriba)
    A.reg("atras", 50, 13, 14, 14, l_plastico(14, 14, 7107, (56, 54, 51)))
    A.reg("tubo", 0, 39, 20, 14, l_plastico(20, 14, 7108, (50, 48, 45)))
    A.reg("cable", 20, 41, 4, 4, l_plastico(4, 4, 7109, (20, 20, 22), bisel=False))
    clave = R.tex("pila_monitores", A.imagen())

    # Pantallas animadas (8 cuadros cada una) + pantalla apagada
    cuadros_a = [_pantalla_crt(i, 8, 7200, (110, 235, 150), "CAM 1A") for i in range(8)]
    cuadros_b = [_pantalla_crt(i, 8, 7300, (150, 200, 235), "CAM 2B") for i in range(8)]
    pa = R.tex("crt_pantalla_a", T.tira_flipbook(cuadros_a), flip={"ticks_per_frame": 3, "blend_frames": True})
    pb = R.tex("crt_pantalla_b", T.tira_flipbook(cuadros_b), flip={"ticks_per_frame": 4, "blend_frames": True})
    off = T.Lienzo(32, 32, (14, 16, 15))
    off.ruido(1.5, 7301)
    for k in range(-2, 3):
        off.linea(5 + k, 12, 12 + k, 5, (60, 66, 64), t=0.5)
    poff = R.tex("crt_apagado", off.imagen())

    pant = [0, 10, 64, 44]   # ventana 32x22 del cuadro (relación ~1.43) en espacio 64

    def monitor(x, y, z, w, h, d, f, mat_p, rot_y=0.0):
        cx = x + w / 2
        piv = [cx, y, z + d / 2]
        r = [0, rot_y, 0] if rot_y else None
        mx, my = w / 9.0, h / 8.0
        cs = [
            C([x, y, z], [w, h, d], caras(n=A[f], s=A["atras"], e=A["lado"], w=A["lado"], u=A["arriba"], d=A["atras"]), rot=r, piv=piv),
            C([x + w * 0.16, y + h * 0.1, z + d], [w * 0.68, h * 0.72, min(2.2, 8 - (z + d))],
              caras(s=A["tubo"], e=A["tubo"], w=A["tubo"], u=A["tubo"], d=A["tubo"]), rot=r, piv=piv),
            C([x + mx, y + my * 2, z - 0.25], [w - 2 * mx, h - my * 3, 0.25],
              caras(n=[tuple(pant), mat_p], e=A["cable"], w=A["cable"], u=A["cable"], d=A["cable"]), rot=r, piv=piv),
        ]
        return cs

    cubos = []
    cubos += monitor(-6.5, 0.0, -4.5, 13.0, 9.5, 10.5, "f1", "pantalla_a")
    cubos += monitor(-5.3, 9.5, -3.6, 11.0, 8.0, 8.8, "f2", "pantalla_b", rot_y=-7.0)
    cubos += monitor(-4.0, 17.5, -2.6, 8.5, 6.5, 7.2, "f3", "pantalla_a", rot_y=9.0)
    # Cables colgando por detrás
    cubos.append(C([3.2, 0.5, 7.0], [0.6, 20.5, 0.6], todas(A["cable"])))
    cubos.append(C([-3.6, 0.5, 7.2], [0.6, 15.0, 0.6], todas(A["cable"])))
    R.geo("fnaf1_pila_monitores", geometria("geometry.fnaf1_pila_monitores", 64, 64, [hueso("pila", cubos)]))

    encendida = {"*": mat(clave), "pantalla_a": mat(pa, fd=False, ao=False), "pantalla_b": mat(pb, fd=False, ao=False)}
    apagada = {"*": mat(clave), "pantalla_a": mat(poff), "pantalla_b": mat(poff)}
    perms = [
        {"condition": "q.block_state('fnaf1:encendida') == 1",
         "components": {"minecraft:material_instances": encendida, "minecraft:light_emission": 3}},
        {"condition": "q.block_state('fnaf1:encendida') == 0",
         "components": {"minecraft:material_instances": apagada, "minecraft:light_emission": 0}},
    ]
    R.bloque("pila_monitores", bloque(
        "fnaf1:pila_monitores", "Pila de Monitores CRT", "geometry.fnaf1_pila_monitores", encendida,
        coll={"origin": [-6.5, 0, -4.5], "size": [13, 16, 12.5]},
        sel={"origin": [-6.5, 0, -4.5], "size": [13, 16, 12.5]}, luz=3,
        estados={"fnaf1:encendida": [1, 0]}, perms=perms, extra={"fnaf1:monitor_cc": {}}, seg=1.0))


# ─────────────────────────────────────────────────────────────
# 4. RELOJ DIGITAL LED (7 segmentos con brillo; los dos puntos parpadean por flipbook)
# ─────────────────────────────────────────────────────────────

SEGS = {
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
    "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abfgcd",
}


def _segmentos(t, x, y, lit, on, off):
    W, H = 9, 17
    rects = {
        "a": (x + 1, y, x + W - 2, y + 1), "b": (x + W - 2, y + 1, x + W - 1, y + 7),
        "c": (x + W - 2, y + 9, x + W - 1, y + 15), "d": (x + 1, y + 15, x + W - 2, y + 16),
        "e": (x, y + 9, x + 1, y + 15), "f": (x, y + 1, x + 1, y + 7), "g": (x + 1, y + 7, x + W - 2, y + 8),
    }
    for s, r in rects.items():
        t.rect(*r, on if s in lit else off)


def _cuadro_reloj(texto, dos_puntos, color, apagado=False):
    fondo = (16, 7, 7) if color == "rojo" else (6, 14, 8)
    on = (255, 46, 36) if color == "rojo" else (90, 255, 120)
    off = (46, 14, 12) if color == "rojo" else (14, 40, 20)
    t = T.Lienzo(64, 64, fondo)
    t.ruido(1.5, 7401)
    brillo = T.Lienzo(64, 64, (0, 0, 0))
    # Dígitos: d1 d2 : d3 d4  (posiciones fijas; el primero vacío en 1..6 AM)
    xs = [4, 15, 31, 42]
    digs = list(texto.replace(":", "").rjust(4))
    for x, ch in zip(xs, digs):
        lit = "" if (apagado or ch == " ") else SEGS[ch]
        _segmentos(t, x, 7, lit, on, off)
        _segmentos(brillo, x, 7, lit, on, (0, 0, 0))
    col_p = on if (dos_puntos and not apagado) else off
    t.rect(27, 11, 28, 12, col_p)
    t.rect(27, 18, 28, 19, col_p)
    if dos_puntos and not apagado:
        brillo.rect(27, 11, 28, 12, on)
        brillo.rect(27, 18, 28, 19, on)
    am = off if apagado else on
    t.texto("AM", 54, 8, am, escala=1)
    if not apagado:
        brillo.texto("AM", 54, 8, on, escala=1)
    brillo.desenfocar(3)
    t.c = np.minimum(255, t.c + brillo.c * 0.9)
    # Reflejo de cristal + parte inferior del cuadro sin uso
    for k in range(3):
        t.linea(2 + k, 3, 10 + k, 1, (90, 60, 60), t=0.25)
    t.rect(0, 32, 63, 63, (0, 0, 0))
    return t


def reloj_hora(R):
    A = Atlas(32, 32)
    A.reg("caja", 0, 0, 32, 18, l_plastico(32, 18, 7400, (40, 42, 46)))
    A.reg("tornillo", 0, 18, 8, 8, l_acero(8, 8, 7402, rgb=(110, 114, 120)))
    clave_caja = R.tex("reloj_caja", A.imagen())
    etiquetas = ["12:00", "1:00", "2:00", "3:00", "4:00", "5:00", "6:00", "OFF"]
    claves = []
    for i, txt in enumerate(etiquetas):
        if i == 7:
            img = T.tira_flipbook([_cuadro_reloj("8:88", False, "rojo", apagado=True)] * 2)
            claves.append(R.tex(f"reloj_led_{i}", img, flip={"ticks_per_frame": 20, "blend_frames": False}))
            continue
        color = "verde" if i == 6 else "rojo"
        img = T.tira_flipbook([_cuadro_reloj(txt, True, color), _cuadro_reloj(txt, False, color)])
        claves.append(R.tex(f"reloj_led_{i}", img, flip={"ticks_per_frame": 10, "blend_frames": False}))

    cubos = [
        C([-7.5, 3.6, 5.6], [15, 8.4, 2.4], todas(A["caja"])),
        C([-6.6, 4.5, 5.35], [13.2, 6.6, 0.25], caras(n=[(0, 0, 32, 16), "pantalla"], u=A["caja"], d=A["caja"], e=A["caja"], w=A["caja"])),
        C([-0.6, 12.0, 7.4], [1.2, 1.4, 0.6], todas(A["tornillo"])),
    ]
    R.geo("fnaf1_reloj_hora", geometria("geometry.fnaf1_reloj_hora", 32, 32, [hueso("reloj", cubos, piv=(0, 8, 8))]))
    perms = []
    for i, k in enumerate(claves):
        perms.append({"condition": f"q.block_state('fnaf1:hora') == {i}",
                      "components": {"minecraft:material_instances": {
                          "*": mat(clave_caja), "pantalla": mat(k, fd=False, ao=False)},
                          "minecraft:light_emission": 0 if i == 7 else 4}})
    R.bloque("reloj_hora", bloque(
        "fnaf1:reloj_hora", "Reloj Digital de Turno FNAF", "geometry.fnaf1_reloj_hora",
        {"*": mat(clave_caja), "pantalla": mat(claves[0], fd=False, ao=False)},
        coll=False, sel={"origin": [-7.5, 3.6, 5.3], "size": [15, 8.6, 2.7]}, luz=4,
        estados={"fnaf1:hora": [0, 1, 2, 3, 4, 5, 6, 7]}, perms=perms, seg=0.4))


# ─────────────────────────────────────────────────────────────
# 5. MEDIDOR FÍSICO DE ENERGÍA (4 barras LED; en 1 barra la roja parpadea)
# ─────────────────────────────────────────────────────────────

def _frente_energia(nivel, parpadeo_on=True):
    t = l_acero(64, 64, 7500 + nivel, rgb=(58, 62, 68), luz=1.22, sombra=0.6)
    t.bisel(3, 3, 60, 60, 0.75, 1.15)
    for (x, y) in [(6, 6), (57, 6), (6, 57), (57, 57)]:
        t.tornillo(x, y, (120, 124, 130))
    # Placa de rótulo
    t.rect(13, 8, 50, 16, (18, 18, 20))
    t.bisel(13, 8, 50, 16, 0.8, 1.2)
    txt_col = (230, 190, 60) if nivel > 0 else (90, 80, 50)
    t.texto("POWER", 32 - T.ancho_texto("POWER") // 2, 10, txt_col)
    # Pantalla de barras
    t.rect(12, 20, 44, 54, (10, 11, 12))
    t.bisel(11, 19, 45, 55, 0.7, 1.25)
    cols = [(240, 46, 40), (246, 196, 42), (150, 230, 60), (70, 240, 100)]
    for b in range(4):
        y0 = 46 - b * 8
        encendida = b < nivel
        if nivel == 1 and b == 0 and not parpadeo_on:
            encendida = False
        col = cols[b] if nivel > 1 else (255, 40, 36)
        for s in range(5):
            x0 = 15 + s * 6
            if encendida:
                t.rect(x0, y0, x0 + 4, y0 + 5, col)
                t.mult(1.18, x0, y0, x0 + 4, y0)
            else:
                t.rect(x0, y0, x0 + 4, y0 + 5, (24, 26, 28))
    # Escala de porcentajes
    for b in range(5):
        y = 52 - b * 8
        t.rect(47, y, 50, y, (170, 174, 180))
    t.texto("0", 52, 50, (160, 164, 170))
    t.texto("%", 52, 18, (160, 164, 170))
    # Lámpara LOW
    low_on = nivel == 1 and parpadeo_on
    t.elipse(55.5, 33.5, 2.6, 2.6, (255, 60, 50) if low_on else (60, 20, 18))
    if low_on:
        t.pix(54, 32, (255, 200, 190))
    t.texto("LOW", 50, 38, (150, 150, 154) if nivel else (70, 70, 74))
    T.oxido(t, 7590 + nivel, n=3, zona=(0, 54, 63, 63), fuerza=0.35)
    return t


def panel_energia(R):
    claves = []
    for nivel in range(5):
        if nivel == 1:
            img = T.tira_flipbook([_frente_energia(1, True), _frente_energia(1, False)])
            claves.append(R.tex(f"panel_energia_{nivel}", img, flip={"ticks_per_frame": 9, "blend_frames": False}))
        else:
            claves.append(R.tex(f"panel_energia_{nivel}", _frente_energia(nivel).imagen()))
    cubos = [
        C([-6.5, 1.5, 5.0], [13, 13, 3.0], caras(n=(0, 0, 64, 64), e=(0, 0, 4, 64), w=(0, 0, 4, 64), u=(0, 0, 64, 4), d=(0, 60, 64, 4))),
        C([-1.0, 14.5, 5.8], [2.0, 1.5, 2.0], todas((0, 0, 6, 6))),   # salida de conducto
    ]
    R.geo("fnaf1_panel_energia", geometria("geometry.fnaf1_panel_energia", 64, 64, [hueso("pwr", cubos, piv=(0, 8, 8))]))
    perms = [{"condition": f"q.block_state('fnaf1:nivel') == {n}",
              "components": {"minecraft:material_instances": {"*": mat(k, fd=False)},
                             "minecraft:light_emission": 0 if n == 0 else 4}} for n, k in enumerate(claves)]
    R.bloque("panel_energia", bloque(
        "fnaf1:panel_energia", "Medidor de Energia FNAF", "geometry.fnaf1_panel_energia", {"*": mat(claves[4], fd=False)},
        coll=False, sel={"origin": [-6.5, 1.5, 5.0], "size": [13, 14.5, 3.0]}, luz=4,
        estados={"fnaf1:nivel": [4, 3, 2, 1, 0]}, perms=perms, seg=0.5))


# ─────────────────────────────────────────────────────────────
# 6. LÁMPARA INDUSTRIAL COLGANTE + CONO DE LUZ VOLUMÉTRICO (se apaga en el apagón)
# ─────────────────────────────────────────────────────────────

def lampara_oficina(R):
    A = Atlas(32, 32)
    esm = T.Lienzo(16, 16, (54, 72, 60))
    esm.mult(0.88 + 0.2 * T.fbm(16, 16, 7601, base=2, octavas=3))
    esm.ruido(2.5, 7602)
    for (x, y) in [(3, 5), (11, 9), (7, 13)]:
        esm.elipse(x, y, 1.2, 0.9, (130, 132, 126), t=0.8)   # esmalte saltado
    esm.bisel(0, 0, 15, 15, 1.2, 0.7)
    A.reg("esmalte", 0, 0, 16, 16, esm)
    inter = T.Lienzo(16, 16, (236, 230, 212))
    yy, xx = np.mgrid[0:16, 0:16]
    dd = np.sqrt((xx - 7.5) ** 2 + (yy - 7.5) ** 2) / 8
    inter.mult(np.clip(1.08 - 0.45 * dd, 0.5, 1.1))
    fuera = dd > 0.97                      # esquinas = esmalte exterior -> desde abajo se ve redonda
    inter.c[fuera] = np.array([40, 52, 44])
    inter.ruido(2, 7603)
    A.reg("interior", 16, 0, 16, 16, inter)
    A.reg("cable", 0, 16, 4, 4, l_plastico(4, 4, 7604, (22, 22, 24), bisel=False))
    A.reg("aro", 4, 16, 16, 4, l_acero(16, 4, 7605, rgb=(70, 74, 72)))
    clave = R.tex("lampara_oficina", A.imagen())

    foco = T.Lienzo(16, 16, (255, 238, 196))
    foco.mult(np.clip(1.1 - 0.2 * dd, 0.8, 1.1))
    k_on = R.tex("lampara_foco", foco.imagen())
    k_off = R.tex("lampara_foco_off", l_plastico(16, 16, 7606, (96, 92, 84), bisel=False).imagen())

    # Cono de luz: trapecio suave (angosto arriba, ancho abajo) que se desvanece hacia abajo y a los lados.
    # Se dibuja en 3 planos cruzados -> volumen sin aristas de caja visibles.
    cono = T.Lienzo(32, 32, (255, 214, 150), a=0)
    for y in range(32):
        v = y / 31.0
        semi = 0.2 + 0.8 * v
        for x in range(32):
            u = abs((x + 0.5) / 32.0 - 0.5) * 2.0
            if u <= semi:
                borde = (1.0 - u / semi) ** 0.9
                cono.a[y, x] = 255 * 0.15 * (1.0 - v) ** 1.25 * borde
    k_cono = R.tex("cono_luz", cono.imagen())

    pant = [
        C([-0.5, 14.6, -0.5], [1, 1.4, 1], todas(A["cable"])),
        C([-1.6, 12.8, -1.6], [3.2, 1.8, 3.2], caras(n=A["esmalte"], s=A["esmalte"], e=A["esmalte"], w=A["esmalte"], u=A["esmalte"])),
        C([-3.0, 11.4, -3.0], [6.0, 1.4, 6.0], caras(n=A["esmalte"], s=A["esmalte"], e=A["esmalte"], w=A["esmalte"], u=A["esmalte"])),
        C([-4.6, 10.2, -4.6], [9.2, 1.2, 9.2], caras(n=A["esmalte"], s=A["esmalte"], e=A["esmalte"], w=A["esmalte"], u=A["esmalte"])),
        C([-6.0, 9.2, -6.0], [12.0, 1.0, 12.0], caras(n=A["esmalte"], s=A["esmalte"], e=A["esmalte"], w=A["esmalte"], u=A["esmalte"])),
        C([-6.6, 8.6, -6.6], [13.2, 0.6, 13.2], caras(n=A["aro"], s=A["aro"], e=A["aro"], w=A["aro"], u=A["aro"], d=A["interior"])),
        C([-1.6, 7.0, -1.6], [3.2, 1.8, 3.2], todas((0, 0, 32, 32), mat="foco")),
    ]
    conos = []
    for ang in (0.0, 60.0, 120.0):
        conos.append(C([-10.0, -13.0, 0.0], [20.0, 21.6, 0.0],
                       {"north": [(0, 0, 32, 32), "cono"], "south": [(0, 0, 32, 32), "cono"]},
                       rot=[0, ang, 0], piv=[0, 0, 0]))
    R.geo("fnaf1_lampara_oficina", geometria("geometry.fnaf1_lampara_oficina", 32, 32, [
        hueso("pantalla", pant, piv=(0, 16, 0)), hueso("cono", conos, piv=(0, 8, 0))]))

    mats_on = {"*": mat(clave, fd=False), "foco": mat(k_on, fd=False, ao=False),
               "cono": mat(k_cono, "blend", fd=False, ao=False)}
    mats_off = {"*": mat(clave), "foco": mat(k_off), "cono": mat(k_cono, "blend", fd=False, ao=False)}
    perms = [
        {"condition": "q.block_state('fnaf1:encendida') == 1",
         "components": {"minecraft:material_instances": mats_on, "minecraft:light_emission": 13,
                        "minecraft:geometry": {"identifier": "geometry.fnaf1_lampara_oficina", "bone_visibility": {"cono": True}}}},
        {"condition": "q.block_state('fnaf1:encendida') == 0",
         "components": {"minecraft:material_instances": mats_off, "minecraft:light_emission": 0,
                        "minecraft:geometry": {"identifier": "geometry.fnaf1_lampara_oficina", "bone_visibility": {"cono": False}}}},
    ]
    R.bloque("lampara_oficina", bloque(
        "fnaf1:lampara_oficina", "Lampara de Oficina FNAF",
        {"identifier": "geometry.fnaf1_lampara_oficina", "bone_visibility": {"cono": True}}, mats_on,
        coll=False, sel={"origin": [-6.6, 7, -6.6], "size": [13.2, 9, 13.2]}, luz=13, rotar=False,
        estados={"fnaf1:encendida": [1, 0]}, perms=perms, seg=0.4))


# ─────────────────────────────────────────────────────────────
# 7. SILLA EJECUTIVA GIRATORIA (capitoneada, base de 5 brazos con rodajas)
# ─────────────────────────────────────────────────────────────

def silla_oficina(R):
    A = Atlas(64, 64)
    A.reg("cap", 0, 0, 32, 32, l_cuero(32, 32, 7701, capitoneado=True, canal=6))
    A.reg("cuero", 32, 0, 32, 16, l_cuero(32, 16, 7702))
    A.reg("cromo", 32, 16, 16, 8, l_cromo(16, 8, 7703))
    A.reg("negro", 48, 16, 16, 8, l_plastico(16, 8, 7704, (26, 26, 28)))
    rueda = l_plastico(8, 8, 7705, (22, 22, 24))
    rueda.elipse(3.5, 3.5, 2, 2, (60, 62, 66))
    A.reg("rueda", 32, 24, 8, 8, rueda)
    A.reg("canto", 40, 24, 24, 8, l_cuero(24, 8, 7706, rgb=(36, 30, 28)))
    A.reg("cabecera", 0, 32, 32, 12, l_cuero(32, 12, 7707, capitoneado=True, canal=4))
    clave = R.tex("silla_oficina", A.imagen())

    cub = []
    for k in range(5):
        ang = k * 72.0 + 18.0
        cub.append(C([-0.9, 1.2, -7.2], [1.8, 1.3, 7.2], todas(A["negro"]), rot=[0, ang, 0], piv=[0, 1.8, 0]))
        cub.append(C([-1.0, 0.0, -7.6], [2.0, 1.4, 2.0], todas(A["rueda"]), rot=[0, ang, 0], piv=[0, 1.8, 0]))
    cub += [
        C([-1.6, 0.9, -1.6], [3.2, 2.0, 3.2], todas(A["negro"])),
        C([-1.2, 2.8, -1.2], [2.4, 2.2, 2.4], todas(A["negro"])),
        C([-0.8, 4.8, -0.8], [1.6, 2.6, 1.6], todas(A["cromo"])),
        C([-4.6, 7.2, -4.6], [9.2, 0.9, 9.2], todas(A["negro"])),
        C([-6.6, 8.0, -6.4], [13.2, 2.8, 12.8], caras(u=A["cap"], n=A["canto"], s=A["canto"], e=A["canto"], w=A["canto"], d=A["negro"])),
        C([-1.6, 8.6, 4.4], [3.2, 4.6, 1.4], todas(A["negro"])),
        C([-6.2, 10.6, 5.0], [12.4, 11.6, 2.6], caras(n=A["cap"], s=A["cuero"], e=A["canto"], w=A["canto"], u=A["canto"], d=A["canto"])),
        C([-5.0, 22.0, 4.8], [10.0, 3.0, 2.8], caras(n=A["cabecera"], s=A["cuero"], e=A["canto"], w=A["canto"], u=A["canto"], d=A["canto"])),
    ]
    for sx in (-1, 1):
        x_post = 6.0 if sx > 0 else -7.2
        cub.append(C([x_post, 9.8, -1.2], [1.2, 4.2, 1.2], todas(A["cromo"])))
        cub.append(C([x_post - 0.5, 13.8, -4.6], [2.2, 1.3, 8.6], todas(A["negro"])))
    R.geo("fnaf1_silla_oficina", geometria("geometry.fnaf1_silla_oficina", 64, 64, [hueso("silla", cub)]))
    R.bloque("silla_oficina", bloque(
        "fnaf1:silla_oficina", "Silla Ejecutiva de Guardia FNAF", "geometry.fnaf1_silla_oficina", {"*": mat(clave)},
        coll={"origin": [-6.6, 0, -6.4], "size": [13.2, 10.8, 13.2]},
        sel={"origin": [-6.6, 0, -6.4], "size": [13.2, 16, 13.2]}, extra={"fnaf1:silla_cc": {}}, seg=0.7))


def construir_parte1(R):
    arquitectura(R)
    escritorio(R)
    pila_monitores(R)
    reloj_hora(R)
    panel_energia(R)
    lampara_oficina(R)
    silla_oficina(R)
