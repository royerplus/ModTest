"""Posa los animatrónicos con sus clips reales y los dibuja con el renderizador de vista previa.

    python posar.py <mod> <salida_dir>
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fnaf1_v9_preview as PV  # noqa: E402

CAST = ("freddy", "bonnie", "chica", "foxy")
LEJOS = (-999, -999, -999)


def muestrear(canal, t):
    if isinstance(canal, list):
        return [v if isinstance(v, (int, float)) else 0.0 for v in canal]
    keys = sorted((float(k), v) for k, v in canal.items())
    if t <= keys[0][0]:
        return list(keys[0][1])
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            f = 0 if t1 <= t0 else (t - t0) / (t1 - t0)
            return [a + (b - a) * f for a, b in zip(v0, v1)]
    return list(keys[-1][1])


class Actor:
    def __init__(self, mod, cid, rec):
        self.cid = cid
        ruta = os.path.join(mod, "RP", "models", "entity", f"fnaf1_{cid}.geo.json")
        self.geos = json.load(open(ruta, encoding="utf-8"))["minecraft:geometry"]
        ruta = os.path.join(mod, "RP", "animations", "fnaf1_animatronic.animation.json")
        self.anims = json.load(open(ruta, encoding="utf-8"))["animations"]
        self.key = "ent_" + cid
        im = Image.open(os.path.join(mod, "RP", "textures", "fnaf1", "entity", f"{cid}.png")).convert("RGBA")
        rec._img[self.key] = np.asarray(im).astype(np.float32)

    def largo(self, estado):
        return self.anims[f"animation.fnaf1.{self.cid}.{estado}"].get("animation_length", 1.0)

    def ojo(self, pos, yaw):
        for g in self.geos[1:]:
            for b in g["bones"]:
                if b["name"] == "eye_glint":
                    x, y, z = b["pivot"]
                    th = math.radians(180 - yaw)
                    return (pos[0] + (x * math.cos(th) + z * math.sin(th)) / 16, pos[1] + y / 16,
                            pos[2] + (-x * math.sin(th) + z * math.cos(th)) / 16)
        return (pos[0], pos[1] + 2.2, pos[2])

    def caras(self, estado, t, pos, yaw, head=(0, 0), solo=None, filtro=None):
        clip = self.anims.get(f"animation.fnaf1.{self.cid}.{estado}", {"bones": {}})
        rot, desp, esc = {}, {}, {}
        for nombre, canales in clip["bones"].items():
            if "rotation" in canales:
                rot[nombre] = muestrear(canales["rotation"], t)
            if "position" in canales:
                desp[nombre] = muestrear(canales["position"], t)
            if "scale" in canales:
                esc[nombre] = muestrear(canales["scale"], t)
        r = rot.get("head_aim", [0, 0, 0])
        rot["head_aim"] = [r[0] + head[0], r[1] + head[1], r[2]]
        th = math.radians(180 - yaw)
        cr, sr = math.cos(th), math.sin(th)
        out = []
        for gi, g in enumerate(self.geos):
            emisiva = gi > 0
            if solo is not None and emisiva != solo:
                continue
            huesos = {b["name"]: b for b in g["bones"]}
            tw, th_ = g["description"]["texture_width"], g["description"]["texture_height"]

            def tr(p, nombre):
                q = p
                while nombre:
                    b = huesos[nombre]
                    if nombre in esc:   # Bedrock: escala alrededor del pivote, antes de rotar
                        sx, sy, sz = esc[nombre]
                        px, py, pz = b["pivot"]
                        q = (px + (q[0] - px) * sx, py + (q[1] - py) * sy, pz + (q[2] - pz) * sz)
                    if nombre in rot and any(rot[nombre]):
                        q = PV._rot_eje(q, b["pivot"], rot[nombre])
                    if nombre in desp:
                        d = desp[nombre]
                        q = (q[0] + d[0], q[1] + d[1], q[2] + d[2])
                    nombre = b.get("parent")
                return q

            for b in g["bones"]:
                if filtro is not None and b["name"] not in filtro:
                    continue
                for c in b.get("cubes", []):
                    for cara, f in c["uv"].items():
                        esq = PV._esquinas(c["origin"], c["size"], cara)
                        if c.get("rotation"):
                            esq = [PV._rot_eje(p, c["pivot"], c["rotation"]) for p in esq]
                        esq = [tr(p, b["name"]) for p in esq]
                        vw = [(pos[0] + (x * cr + z * sr) / 16, pos[1] + y / 16, pos[2] + (-x * sr + z * cr) / 16)
                              for x, y, z in esq]
                        u, v = f["uv"]
                        w, h = f["uv_size"]
                        out.append(dict(v=vw, uv=(u / tw, v / th_, (u + w) / tw, (v + h) / th_), tex=self.key,
                                        cara=cara, metodo="alpha_test", fd=not emisiva, pos=LEJOS))
        return out


def dibujar(rec, actores_caras, cam, yaw, pitch, size, fov=50, fondo=(52, 56, 64), oscuro=None, escena=None,
            region=None):
    """actores_caras: lista de (caras_cuerpo, caras_pupilas). oscuro=ambiente -> escena a oscuras con pupilas brillando."""
    esc = escena or PV.Escena(rec)
    base_extra = list(esc.extra_caras)
    esc.extra_caras = base_extra + [c for cuerpo, _ in actores_caras for c in cuerpo]
    if oscuro is not None and escena is None:
        esc.luz = {}
    if escena is not None and region is None:
        region = ((12, 0, 36), (42, 7, 53))
    img = esc.render(cam, yaw, pitch, size=size, luz=oscuro is not None or escena is not None,
                     ambiente=oscuro or 0.0, fov=fov, fondo=fondo, region=region)
    z_cuerpo = esc._ultimo_z.copy()
    pup = PV.Escena(rec)
    pup.extra_caras = [c for _, pupilas in actores_caras for c in pupilas]
    if pup.extra_caras:
        im2 = pup.render(cam, yaw, pitch, size=size, luz=False, fov=fov, fondo=(0, 0, 0))
        z2 = pup._ultimo_z
        m = z2 < z_cuerpo + 0.004
        a = np.asarray(img).copy()
        a[m] = np.asarray(im2)[m]
        img = Image.fromarray(a)
    esc.extra_caras = base_extra
    return img


def mirar(desde, hacia):
    dx, dy, dz = (hacia[i] - desde[i] for i in range(3))
    yaw = math.degrees(math.atan2(-dx, dz))
    pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
    return yaw, pitch


def main(mod, salida):
    os.makedirs(salida, exist_ok=True)
    rec = PV.Recursos(mod)
    actores = {cid: Actor(mod, cid, rec) for cid in CAST}
    pos = (0.0, 0.0, 0.0)
    # 1) Hoja: cuerpo entero (pose de cámara) + primer plano de la cara, a la luz y a oscuras
    tiles = []
    for cid in CAST:
        a = actores[cid]
        t = a.largo("cam") * .3
        cuerpo, pupilas = a.caras("cam", t, pos, 0), a.caras("cam", t, pos, 0, solo=True)
        cuerpo = [c for c in cuerpo if c["fd"]]
        ojo = a.ojo(pos, 0)
        centro = (0.0, 1.55, 0.0)
        cam = (centro[0] + 1.6, 1.9, centro[2] + 4.4)
        yaw, pitch = mirar(cam, centro)
        tiles.append(dibujar(rec, [(cuerpo, pupilas)], cam, yaw, pitch, (300, 420)))
        cam = (ojo[0] + .35, ojo[1] - .05, ojo[2] + 1.55)
        yaw, pitch = mirar(cam, (ojo[0], ojo[1] - .25, ojo[2]))
        tiles.append(dibujar(rec, [(cuerpo, pupilas)], cam, yaw, pitch, (300, 420)))
        tiles.append(dibujar(rec, [(cuerpo, pupilas)], cam, yaw, pitch, (300, 420), fondo=(4, 4, 6), oscuro=.11))
    hoja = Image.new("RGB", (300 * 6, 420 * 2), (20, 20, 24))
    for i, im in enumerate(tiles):
        hoja.paste(im, ((i % 6) * 300, (i // 6) * 420))
    hoja.save(os.path.join(salida, "poses_cam.png"))
    # 2) Corrida (perfil, media zancada) y ventana
    tiles = []
    for cid in CAST:
        a = actores[cid]
        for estado, frac, lado in (("run", .2, 1), ("window", .3, 0)):
            t = a.largo(estado) * frac
            cuerpo = [c for c in a.caras(estado, t, pos, 0) if c["fd"]]
            pupilas = a.caras(estado, t, pos, 0, solo=True)
            centro = (0.0, 1.45, 0.0)
            cam = (4.6, 1.7, 0.4) if lado else (1.2, 1.9, 4.6)
            yaw, pitch = mirar(cam, centro)
            tiles.append(dibujar(rec, [(cuerpo, pupilas)], cam, yaw, pitch, (300, 420)))
    hoja = Image.new("RGB", (300 * 8, 420), (20, 20, 24))
    for i, im in enumerate(tiles):
        hoja.paste(im, (i * 300, 0))
    hoja.save(os.path.join(salida, "poses_corrida_ventana.png"))
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
