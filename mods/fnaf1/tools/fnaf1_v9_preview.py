"""
Previsualizador v9 (herramienta de revisión, no forma parte del add-on).

Lee los archivos REALES del mod (BP/blocks, RP/models, terrain_texture.json, flipbook_textures.json),
resuelve permutaciones por estado, rota con minecraft:transformation, propaga luz de bloques
(nivel 0..15, -1 por bloque, light_dampening) y rasteriza con z-buffer + texturas (alpha_test / blend).

Uso como módulo:
    from fnaf1_v9_preview import Recursos, Escena
    rec = Recursos(); esc = Escena(rec)
    esc.poner((0,0,0), "fnaf1:silla_oficina", {"minecraft:cardinal_direction": "south"})
    img = esc.render(cam=(2.5, 1.8, 2.5), yaw=135, pitch=25, size=(480, 360))

Convención supuesta para caras UV: textura derecha/arriba vista desde fuera de la cara.
"""

import json
import math
import os
import re

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")

NORMALES = {
    "north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
    "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0),
}
DIM_CARA = {"up": 1.0, "down": 0.5, "north": 0.8, "south": 0.8, "east": 0.6, "west": 0.6}

VANILLA_COLOR = {
    "minecraft:chain": (40, 42, 46), "minecraft:polished_deepslate": (60, 60, 66),
    "minecraft:deepslate_tiles": (50, 50, 56), "minecraft:dark_oak_planks": (66, 44, 26),
    "minecraft:dark_oak_slab": (66, 44, 26), "minecraft:dark_oak_fence": (66, 44, 26),
    "minecraft:glass": (180, 200, 210), "minecraft:barrel": (120, 86, 50),
    "minecraft:iron_bars": (120, 124, 128), "minecraft:black_concrete": (10, 10, 12),
    # v5: pizzería rediseñada + exterior
    "minecraft:spruce_planks": (114, 84, 48), "minecraft:spruce_slab": (114, 84, 48),
    "minecraft:dark_oak_slab": (66, 44, 26), "minecraft:polished_andesite": (132, 135, 133),
    "minecraft:polished_diorite": (192, 192, 194), "minecraft:smooth_stone": (158, 158, 158),
    "minecraft:smooth_stone_slab": (158, 158, 158), "minecraft:iron_block": (216, 216, 218),
    "minecraft:quartz_block": (234, 228, 220), "minecraft:iron_trapdoor": (200, 200, 202),
    "minecraft:cauldron": (60, 60, 64), "minecraft:anvil": (64, 64, 66), "minecraft:hopper": (66, 66, 70),
    "minecraft:blast_furnace": (96, 96, 100), "minecraft:smoker": (92, 80, 70), "minecraft:red_carpet": (150, 36, 32),
    "minecraft:brick_block": (150, 86, 70), "minecraft:polished_blackstone": (48, 44, 52),
    "minecraft:light_gray_concrete": (125, 125, 115), "minecraft:gray_concrete": (54, 57, 61),
    "minecraft:white_concrete": (207, 213, 214), "minecraft:red_concrete": (142, 33, 33),
    "minecraft:green_concrete": (73, 91, 36), "minecraft:moss_block": (89, 110, 45), "minecraft:dirt": (134, 96, 67),
    "minecraft:glass_pane": (175, 205, 215), "minecraft:dark_oak_door": (76, 52, 30),
    "minecraft:sea_lantern": (210, 230, 224),
}


class Recursos:
    def __init__(self, mod=None):
        global BP, RP
        if mod:
            BP, RP = os.path.join(mod, "BP"), os.path.join(mod, "RP")
        self.geos = {}
        for sub in ("models/blocks", "models/entity"):
            d = os.path.join(RP, sub)
            for f in os.listdir(d):
                if f.endswith(".json"):
                    obj = json.load(open(os.path.join(d, f), encoding="utf-8"))
                    for g in obj.get("minecraft:geometry", []):
                        self.geos[g["description"]["identifier"]] = g
        tt = json.load(open(os.path.join(RP, "textures", "terrain_texture.json"), encoding="utf-8"))
        self.terrain = {k: (v["textures"] if isinstance(v["textures"], str) else v["textures"][0])
                        for k, v in tt["texture_data"].items()}
        fbp = os.path.join(RP, "textures", "flipbook_textures.json")
        self.flip = {e["atlas_tile"] for e in json.load(open(fbp, encoding="utf-8"))} if os.path.isfile(fbp) else set()
        self.bloques = {}
        for f in os.listdir(os.path.join(BP, "blocks")):
            if f.endswith(".json"):
                obj = json.load(open(os.path.join(BP, "blocks", f), encoding="utf-8"))
                b = obj["minecraft:block"]
                self.bloques[b["description"]["identifier"]] = b
        self._img = {}

    def imagen(self, clave):
        if clave in self._img:
            return self._img[clave]
        ruta = self.terrain.get(clave)
        arr = None
        if ruta:
            p = os.path.join(RP, ruta.replace("/", os.sep) + ".png")
            if os.path.isfile(p):
                im = Image.open(p).convert("RGBA")
                if clave in self.flip and im.height > im.width:
                    im = im.crop((0, 0, im.width, im.width))
                arr = np.asarray(im).astype(np.float32)
        if arr is None:
            arr = np.zeros((2, 2, 4), np.float32)
            arr[:] = (255, 0, 255, 255)
        self._img[clave] = arr
        return arr

    # ── permutaciones ───────────────────────────────────────
    @staticmethod
    def _cond(cond, st):
        for parte in cond.split("&&"):
            m = re.search(r"q\.block_state\('([^']+)'\)\s*==\s*('?)([^'\s)]+)\2", parte)
            if not m:
                return False
            k, v = m.group(1), m.group(3)
            actual = st.get(k)
            if str(actual) != v:
                return False
        return True

    def resolver(self, ident, estados):
        b = self.bloques.get(ident)
        if not b:
            return None, {}
        st = {k: v[0] for k, v in b["description"].get("states", {}).items()}
        st.setdefault("minecraft:cardinal_direction", "north")
        st.update(estados or {})
        comps = dict(b["components"])
        for p in b.get("permutations", []):
            if self._cond(p["condition"], st):
                comps.update(p["components"])
        return comps, st


def _rot_eje(p, piv, rot):
    """Rotación de cubo Bedrock (grados) alrededor de un pivote: X, luego Y, luego Z."""
    x, y, z = p[0] - piv[0], p[1] - piv[1], p[2] - piv[2]
    # Convención de Bedrock (la misma que usa tools/fnaf1_animatronics.top): X y Z invertidos
    rx, ry, rz = [math.radians(a * s) for a, s in zip(rot, (-1, 1, -1))]
    if rx:
        y, z = y * math.cos(rx) - z * math.sin(rx), y * math.sin(rx) + z * math.cos(rx)
    if ry:
        x, z = x * math.cos(ry) + z * math.sin(ry), -x * math.sin(ry) + z * math.cos(ry)
    if rz:
        x, y = x * math.cos(rz) - y * math.sin(rz), x * math.sin(rz) + y * math.cos(rz)
    return (x + piv[0], y + piv[1], z + piv[2])


def _esquinas(o, s, cara):
    x0, y0, z0 = o
    x1, y1, z1 = o[0] + s[0], o[1] + s[1], o[2] + s[2]
    # Orden: arriba-izq, arriba-der, abajo-der, abajo-izq (vista desde fuera)
    if cara == "north":
        return [(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)]
    if cara == "south":
        return [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)]
    if cara == "east":
        return [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)]
    if cara == "west":
        return [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)]
    if cara == "up":
        return [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    return [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)]


class Escena:
    def __init__(self, rec):
        self.rec = rec
        self.celdas = {}   # (x,y,z) -> (ident, estados)
        self.extra_caras = []

    def poner(self, pos, ident, estados=None):
        self.celdas[tuple(pos)] = (ident, estados or {})

    # ── luz ─────────────────────────────────────────────────
    def _damp(self, pos):
        c = self.celdas.get(pos)
        if c is None:
            return 0
        ident, st = c
        if ident == "minecraft:air" or ident.startswith("minecraft:light_block") or ident == "minecraft:chain":
            return 0
        comps, _ = self.rec.resolver(ident, st)
        if comps is None:
            return 15
        return int(comps.get("minecraft:light_dampening", 15))

    def calcular_luz(self, caja):
        (x0, y0, z0), (x1, y1, z1) = caja
        luz = {}
        cola = []
        for pos, (ident, st) in self.celdas.items():
            if not (x0 <= pos[0] <= x1 and y0 <= pos[1] <= y1 and z0 <= pos[2] <= z1):
                continue
            nivel = 0
            if ident.startswith("minecraft:light_block_"):
                nivel = int(ident.split("_")[-1])
            elif ident.startswith("fnaf1:"):
                comps, _ = self.rec.resolver(ident, st)
                if comps:
                    nivel = int(comps.get("minecraft:light_emission", 0) or 0)
            if nivel > 0:
                luz[pos] = max(luz.get(pos, 0), nivel)
                cola.append(pos)
        while cola:
            p = cola.pop()
            l = luz[p]
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                q = (p[0] + d[0], p[1] + d[1], p[2] + d[2])
                if not (x0 <= q[0] <= x1 and y0 <= q[1] <= y1 and z0 <= q[2] <= z1):
                    continue
                nl = l - 1 - self._damp(q)
                if nl > luz.get(q, 0):
                    luz[q] = nl
                    cola.append(q)
        self.luz = luz
        return luz

    def nivel(self, pos):
        return getattr(self, "luz", {}).get(pos, 15 if not hasattr(self, "luz") else 0)

    # ── caras ───────────────────────────────────────────────
    def _opaco_total(self, pos):
        c = self.celdas.get(pos)
        if not c:
            return False
        ident, st = c
        comps, _ = self.rec.resolver(ident, st)
        if not comps:
            return ident in VANILLA_COLOR and ident not in ("minecraft:chain", "minecraft:glass", "minecraft:iron_bars")
        g = comps.get("minecraft:geometry")
        if g != "minecraft:geometry.full_block":
            return False
        mi = comps.get("minecraft:material_instances", {})
        return all(v.get("render_method", "opaque") == "opaque" for v in mi.values())

    def caras(self, region=None):
        out = []
        for pos, (ident, st) in self.celdas.items():
            if region and not (region[0][0] <= pos[0] <= region[1][0] and region[0][1] <= pos[1] <= region[1][1]
                               and region[0][2] <= pos[2] <= region[1][2]):
                continue
            if ident in ("minecraft:air",) or ident.startswith("minecraft:light_block"):
                continue
            comps, st2 = self.rec.resolver(ident, st)
            if comps is None:
                col = VANILLA_COLOR.get(ident, (255, 0, 255))
                if ident == "minecraft:chain":
                    o, s = (7.2, 0, 7.2), (1.6, 16, 1.6)
                else:
                    o, s = (0, 0, 0), (16, 16, 16)
                for cara in NORMALES:
                    v = [(pos[0] + a / 16, pos[1] + b / 16, pos[2] + c / 16) for (a, b, c) in _esquinas(o, s, cara)]
                    out.append(dict(v=v, uv=None, color=col, cara=cara, metodo="opaque", fd=True, pos=pos))
                continue
            out += self._caras_bloque(pos, comps)
        return out + self.extra_caras

    def _caras_bloque(self, pos, comps):
        geo = comps.get("minecraft:geometry")
        vis = {}
        if isinstance(geo, dict):
            vis = geo.get("bone_visibility", {})
            geo = geo.get("identifier")
        mi = comps.get("minecraft:material_instances", {})
        rot_y = (comps.get("minecraft:transformation", {}).get("rotation") or [0, 0, 0])[1]
        out = []

        def material(nombre, cara):
            m = mi.get(nombre) or mi.get(cara) or mi.get("*") or {}
            return m

        if geo == "minecraft:geometry.full_block":
            for cara, n in NORMALES.items():
                vecino = (pos[0] + n[0], pos[1] + n[1], pos[2] + n[2])
                if self._opaco_total(vecino):
                    continue
                m = mi.get(cara) or mi.get("*") or {}
                v = [(pos[0] + a / 16, pos[1] + b / 16, pos[2] + c / 16) for (a, b, c) in _esquinas((0, 0, 0), (16, 16, 16), cara)]
                out.append(dict(v=v, uv=(0, 0, 1, 1), tex=m.get("texture"), cara=cara,
                                metodo=m.get("render_method", "opaque"), fd=m.get("face_dimming", True), pos=pos))
            return out

        g = self.rec.geos.get(geo)
        if not g:
            return out
        tw = g["description"].get("texture_width", 16)
        th = g["description"].get("texture_height", 16)
        ocultos = {k for k, v in vis.items() if v is False}
        padres = {b["name"]: b.get("parent") for b in g["bones"]}

        def oculto(nombre):
            while nombre:
                if nombre in ocultos:
                    return True
                nombre = padres.get(nombre)
            return False

        th_r = math.radians(rot_y)
        cr, sr = math.cos(th_r), math.sin(th_r)
        for b in g["bones"]:
            if oculto(b["name"]):
                continue
            for c in b.get("cubes", []):
                o, s = c["origin"], c["size"]
                uvd = c.get("uv", {})
                if not isinstance(uvd, dict):
                    continue
                for cara, f in uvd.items():
                    esq = _esquinas(o, s, cara)
                    if c.get("rotation"):
                        esq = [_rot_eje(p, c.get("pivot", [0, 0, 0]), c["rotation"]) for p in esq]
                    vw = []
                    for (x, y, z) in esq:
                        xr = x * cr + z * sr
                        zr = -x * sr + z * cr
                        vw.append((pos[0] + 0.5 + xr / 16, pos[1] + y / 16, pos[2] + 0.5 + zr / 16))
                    u, v = f["uv"]
                    w, h = f["uv_size"]
                    m = material(f.get("material_instance", "*"), cara)
                    out.append(dict(v=vw, uv=(u / tw, v / th, (u + w) / tw, (v + h) / th), tex=m.get("texture"),
                                    cara=cara, metodo=m.get("render_method", "opaque"), fd=m.get("face_dimming", True),
                                    pos=pos))
        return out

    # ── render ──────────────────────────────────────────────
    def render(self, cam, yaw, pitch, size=(640, 400), fov=70.0, luz=True, ambiente=0.0, fondo=(8, 9, 12),
               region=None, curva=None, niebla=None):
        img = self._render(cam, yaw, pitch, size, fov, luz, ambiente, fondo, region, curva)
        if niebla:
            ini, fin, color = niebla
            z = self._ultimo_z
            f = np.clip((np.where(np.isfinite(z), z, fin) - ini) / max(1e-3, fin - ini), 0, 1)[..., None]
            arr = np.asarray(img).astype(np.float64)
            arr = arr * (1 - f) + np.array(color, dtype=np.float64) * f
            img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        return img

    def _render(self, cam, yaw, pitch, size, fov, luz, ambiente, fondo, region, curva):
        W, H = size
        cx, cy, cz = cam
        yr, pr = math.radians(yaw), math.radians(pitch)
        f = np.array([-math.sin(yr) * math.cos(pr), -math.sin(pr), math.cos(yr) * math.cos(pr)])
        r = np.cross(f, np.array([0.0, 1.0, 0.0]))
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        F = (H / 2) / math.tan(math.radians(fov) / 2)
        zbuf = np.full((H, W), np.inf)
        col = np.zeros((H, W, 3))
        col[:] = fondo
        transl = []
        caras = self.caras(region)

        def brillo(cara_d):
            if not luz:
                lvl = 15
            else:
                n = NORMALES[cara_d["cara"]]
                p = cara_d["pos"]
                vc = np.mean(np.array(cara_d["v"]), axis=0)
                q = (math.floor(vc[0] + n[0] * 0.02), math.floor(vc[1] + n[1] * 0.02), math.floor(vc[2] + n[2] * 0.02))
                lvl = max(self.nivel(q), self.nivel(p) if self._damp(p) < 15 else 0)
            if curva:
                b = curva(lvl)
            else:
                b = 0.035 + 0.965 * (lvl / 15.0) ** 1.6
            b = max(b, ambiente)
            if cara_d.get("fd", True) is not False:
                b *= DIM_CARA[cara_d["cara"]]
            return b

        for cd in caras:
            V = np.array(cd["v"], dtype=np.float64) - np.array([cx, cy, cz])
            xc, yc, zc = V @ r, V @ u, V @ f
            if np.all(zc < 0.05):
                continue
            # back-face culling
            n = np.array(NORMALES[cd["cara"]], dtype=np.float64)
            centro = np.mean(np.array(cd["v"]), axis=0)
            if cd.get("pos") is not None and np.dot(centro - np.array([cx, cy, cz]), self._normal_real(cd)) >= 0:
                continue
            uvq = [(0, 0), (1, 0), (1, 1), (0, 1)]
            poly = [(xc[i], yc[i], zc[i], uvq[i][0], uvq[i][1]) for i in range(4)]
            poly = _clip_near(poly, 0.05)
            if len(poly) < 3:
                continue
            b = brillo(cd)
            tex = self.rec.imagen(cd["tex"]) if cd.get("tex") else None
            for i in range(1, len(poly) - 1):
                tri = [poly[0], poly[i], poly[i + 1]]
                if cd["metodo"] == "blend":
                    transl.append((np.mean([t[2] for t in tri]), tri, cd, tex, b))
                else:
                    _raster(tri, cd, tex, b, W, H, F, zbuf, col, alpha_test=(cd["metodo"] != "opaque"))
        transl.sort(key=lambda t: -t[0])
        for _, tri, cd, tex, b in transl:
            _raster(tri, cd, tex, b, W, H, F, zbuf, col, blend=True)
        self._ultimo_z = zbuf
        return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")

    @staticmethod
    def _normal_real(cd):
        v = np.array(cd["v"], dtype=np.float64)
        n = np.cross(v[3] - v[0], v[1] - v[0])
        ln = np.linalg.norm(n)
        if ln < 1e-12:
            return np.array(NORMALES[cd["cara"]], dtype=np.float64)
        return n / ln


def _clip_near(poly, near):
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ain, bin_ = a[2] >= near, b[2] >= near
        if ain:
            out.append(a)
        if ain != bin_:
            t = (near - a[2]) / (b[2] - a[2])
            out.append(tuple(a[k] + (b[k] - a[k]) * t for k in range(5)))
    return out


def _raster(tri, cd, tex, b, W, H, F, zbuf, col, alpha_test=False, blend=False):
    sx = np.array([W / 2 + t[0] / t[2] * F for t in tri])
    sy = np.array([H / 2 - t[1] / t[2] * F for t in tri])
    iz = np.array([1.0 / t[2] for t in tri])
    x0, x1 = int(max(0, math.floor(sx.min()))), int(min(W - 1, math.ceil(sx.max())))
    y0, y1 = int(max(0, math.floor(sy.min()))), int(min(H - 1, math.ceil(sy.max())))
    if x1 < x0 or y1 < y0:
        return
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    d = (sy[1] - sy[2]) * (sx[0] - sx[2]) + (sx[2] - sx[1]) * (sy[0] - sy[2])
    if abs(d) < 1e-9:
        return
    w0 = ((sy[1] - sy[2]) * (xs - sx[2]) + (sx[2] - sx[1]) * (ys - sy[2])) / d
    w1 = ((sy[2] - sy[0]) * (xs - sx[2]) + (sx[0] - sx[2]) * (ys - sy[2])) / d
    w2 = 1 - w0 - w1
    m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
    if not m.any():
        return
    izp = w0 * iz[0] + w1 * iz[1] + w2 * iz[2]
    z = 1.0 / np.maximum(izp, 1e-9)
    zona = zbuf[y0:y1 + 1, x0:x1 + 1]
    m &= z < zona
    if not m.any():
        return
    if tex is None:
        c = np.array(cd.get("color", (255, 0, 255)), dtype=np.float64)[None, :] * np.ones((m.sum(), 1))
        a = np.ones(m.sum())
    else:
        uq = np.array([t[3] for t in tri])
        vq = np.array([t[4] for t in tri])
        uu = (w0 * uq[0] * iz[0] + w1 * uq[1] * iz[1] + w2 * uq[2] * iz[2]) / izp
        vv = (w0 * vq[0] * iz[0] + w1 * vq[1] * iz[1] + w2 * vq[2] * iz[2]) / izp
        u0, v0, u1, v1 = cd["uv"] if cd.get("uv") else (0, 0, 1, 1)
        tu = u0 + (u1 - u0) * uu[m]
        tv = v0 + (v1 - v0) * vv[m]
        th, tw = tex.shape[0], tex.shape[1]
        px = np.clip((tu * tw).astype(int), 0, tw - 1)
        py = np.clip((tv * th).astype(int), 0, th - 1)
        texel = tex[py, px]
        c = texel[:, :3].astype(np.float64)
        a = texel[:, 3] / 255.0
    if alpha_test and not blend:
        keep = a >= 0.5
    elif blend:
        keep = a > 0.004
    else:
        keep = np.ones_like(a, dtype=bool)
    idx = np.argwhere(m)
    idx = idx[keep]
    if len(idx) == 0:
        return
    c = c[keep] * b
    a = a[keep]
    yy, xx = idx[:, 0] + y0, idx[:, 1] + x0
    if blend:
        col[yy, xx] = col[yy, xx] * (1 - a[:, None]) + c * a[:, None]
    else:
        col[yy, xx] = c
        zbuf[yy, xx] = z[m][keep]


def render_bloque(ident, estados=None, yaw=150, pitch=24, size=(360, 300), dist=2.6, rec=None, altura=0.6, luz=False):
    rec = rec or Recursos()
    esc = Escena(rec)
    esc.poner((0, 0, 0), ident, estados or {})
    yr, pr = math.radians(yaw), math.radians(pitch)
    f = np.array([-math.sin(yr) * math.cos(pr), -math.sin(pr), math.cos(yr) * math.cos(pr)])
    centro = np.array([0.5, altura, 0.5])
    cam = centro - f * dist
    return esc.render(tuple(cam), yaw, pitch, size=size, luz=luz, fondo=(70, 74, 80))


def hoja(entradas, ruta, cols=4, size=(300, 250), rec=None):
    """entradas: lista de (titulo, ident, estados, yaw, pitch, dist, altura)."""
    from PIL import ImageDraw
    rec = rec or Recursos()
    filas = (len(entradas) + cols - 1) // cols
    out = Image.new("RGB", (cols * size[0], filas * (size[1] + 16)), (30, 30, 34))
    d = ImageDraw.Draw(out)
    for i, (tit, ident, st, yaw, pitch, dist, alt) in enumerate(entradas):
        im = render_bloque(ident, st, yaw=yaw, pitch=pitch, size=size, dist=dist, rec=rec, altura=alt)
        x, y = (i % cols) * size[0], (i // cols) * (size[1] + 16)
        out.paste(im, (x, y))
        d.text((x + 4, y + size[1] + 2), tit, fill=(230, 230, 230))
    out.save(ruta)
    return ruta
