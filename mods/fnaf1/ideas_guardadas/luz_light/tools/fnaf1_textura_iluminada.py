"""Piel "alumbrada" de los animatrónicos: cómo se ven cuando el botón LIGHT les pega desde la oficina.

El modelo normal reutiliza las mismas muestras de color en muchas caras (frente, espalda y costados comparten
pixeles), así que la luz no se puede pintar sobre su textura. Por eso se arma una copia del modelo
(`geometry.fnaf1_<cid>_iluminada`) con los mismos huesos y cubos (las animaciones funcionan igual) pero con un
pedazo de textura propio para cada cara, y en cada uno se pinta la luz:
  - viene de frente y un poco de arriba (desde la puerta o la ventana de la oficina): la cara y el pecho quedan
    claros, los costados a media luz y la espalda y lo de abajo en sombra;
  - baja de la cabeza a los pies: la cara es lo más alumbrado y las piernas se van perdiendo en lo oscuro;
  - un toque frío de tubo fluorescente y un brillito en lo que da de frente a la luz en la cabeza.
El render controller usa esta piel con `ignore_lighting` mientras el animatrónico está alumbrado por LIGHT; así se
ve alumbrado aunque la luz del pasillo sea baja (ver tools/fnaf1_animatronics.py).

    python tools/fnaf1_textura_iluminada.py            -> los 4 personajes, desde los archivos actuales del pack
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import fnaf1_v9_preview as PV  # noqa: E402  (misma convención de giros de cubos que Bedrock)

MOD = AQUI.parent / "mod-fnaf1"
RP = MOD / "RP"
PERSONAJES = {"freddy": 52.8, "bonnie": 54.0, "chica": 52.0, "foxy": 52.0}   # alto en unidades de modelo

LUZ = np.array([0.0, 0.45, -1.0])          # de frente (-Z es hacia donde mira) y un poco de arriba
LUZ = LUZ / np.linalg.norm(LUZ)
AMBIENTE, DIFUSA, ENVOLVER = 0.28, 0.85, 0.30
TINTE = np.array([0.97, 1.0, 1.05])         # frío, de tubo fluorescente
NORMALES = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0),
            "up": (0, 1, 0), "down": (0, -1, 0)}


def _suave(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _giro(p, c):
    return PV._rot_eje(p, c.get("pivot", [0, 0, 0]), c["rotation"]) if c.get("rotation") and any(c["rotation"]) else p


def _empacar(caras, ancho):
    """Repisas: acomoda los rectángulos (w, h) sin encimarse; regresa posiciones y alto usado."""
    orden = sorted(range(len(caras)), key=lambda i: (-caras[i][1], -caras[i][0]))
    pos = [None] * len(caras)
    x = y = alto_repisa = 0
    for i in orden:
        w, h = caras[i]
        if x + w > ancho:
            y += alto_repisa
            x = alto_repisa = 0
        pos[i] = (x, y)
        x += w
        alto_repisa = max(alto_repisa, h)
    return pos, y + alto_repisa


def hornear(cid, geo=None, atlas=None, rp=RP):
    """Escribe models/entity/fnaf1_<cid>_iluminada.geo.json y textures/fnaf1/entity/<cid>_iluminada.png."""
    if geo is None:
        geo = json.loads((rp / f"models/entity/fnaf1_{cid}.geo.json").read_text(encoding="utf-8"))
    if atlas is None:
        atlas = Image.open(rp / f"textures/fnaf1/entity/{cid}.png")
    src = np.asarray(atlas.convert("RGBA")).astype(np.float64)
    base = json.loads(json.dumps(geo["minecraft:geometry"][0]))          # copia profunda del cuerpo
    alto_total = PERSONAJES.get(cid, 52.0)

    caras = []          # (hueso, cubo, cara, uv original)
    for b in base["bones"]:
        for c in b.get("cubes", []):
            for f, uv in c.get("uv", {}).items():
                caras.append((b, c, f, uv))
    tamanos = [(max(1, int(round(abs(uv["uv_size"][0])))), max(1, int(round(abs(uv["uv_size"][1])))))
               for _, _, _, uv in caras]
    ancho = 256
    pos, usado = _empacar(tamanos, ancho)
    alto = 1 << max(7, math.ceil(math.log2(max(usado, 1))))
    dst = np.zeros((alto, ancho, 4))

    for (b, c, f, uv), (w, h), (px, py) in zip(caras, tamanos, pos):
        u0, v0 = uv["uv"]
        sw, sh = uv["uv_size"]
        x0, y0 = int(round(min(u0, u0 + sw))), int(round(min(v0, v0 + sh)))
        parche = src[y0:y0 + h, x0:x0 + w].copy()
        if parche.shape[0] != h or parche.shape[1] != w:
            parche = np.zeros((h, w, 4))
        if sw < 0:
            parche = parche[:, ::-1]
        if sh < 0:
            parche = parche[::-1]
        # luz de la cara: normal ya girada como el cubo y altura de cada fila de pixeles
        n = np.array(_giro(NORMALES[f], {"rotation": c.get("rotation"), "pivot": [0, 0, 0]}), dtype=np.float64)
        ndl = float(np.dot(n, LUZ))
        envuelta = max(0.0, (ndl + ENVOLVER) / (1 + ENVOLVER))
        esq = [_giro(p, c) for p in PV._esquinas(c["origin"], c["size"], f)]
        y_arriba = (esq[0][1] + esq[1][1]) / 2
        y_abajo = (esq[2][1] + esq[3][1]) / 2
        filas = (np.arange(h) + 0.5) / h
        y = (y_arriba + (y_abajo - y_arriba) * filas) / alto_total
        vertical = 0.50 + 0.56 * _suave(y, 0.18, 0.86)                   # piernas en sombra, cara alumbrada
        factor = (AMBIENTE + DIFUSA * envuelta) * vertical
        brillo = 0.07 * max(0.0, ndl - 0.8) / 0.2 * _suave(y, 0.7, 0.9)    # brillito frontal en la cabeza
        rgb = parche[..., :3] * factor[:, None, None] * TINTE + 255 * brillo[:, None, None]
        parche[..., :3] = np.clip(rgb, 0, 255)
        dst[py:py + h, px:px + w] = parche
        uv["uv"] = [px, py]
        uv["uv_size"] = [w, h]

    base["description"]["identifier"] = f"geometry.fnaf1_{cid}_iluminada"
    base["description"]["texture_width"] = ancho
    base["description"]["texture_height"] = alto
    salida_geo = {"format_version": geo.get("format_version", "1.12.0"), "minecraft:geometry": [base]}
    (rp / f"models/entity/fnaf1_{cid}_iluminada.geo.json").write_text(
        json.dumps(salida_geo, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    Image.fromarray(dst.astype(np.uint8), "RGBA").save(rp / f"textures/fnaf1/entity/{cid}_iluminada.png")
    return len(caras), (ancho, alto)


def main():
    for cid in PERSONAJES:
        n, tam = hornear(cid)
        print(f"{cid}: {n} caras con luz propia, textura {tam[0]}x{tam[1]}")


if __name__ == "__main__":
    main()
