"""
Render de revisión de la Oficina v9 (herramienta de desarrollo, no se empaqueta).

Monta la pizzería real (tools/fnaf1_estructura_v2.construir_grid), agrega las entidades del escritorio,
calcula la luz de bloques en modo noche / día / apagón, aplica la niebla de terror y guarda vistas PNG.

    python tools/fnaf1_v9_escena.py [carpeta_salida]
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import fnaf1_estructura_v2 as GEN  # noqa: E402
import fnaf1_v9_preview as PV      # noqa: E402

ENTIDADES = [
    # (id sintético, geometría, textura, posición del bloque, yaw de bloque)
    ("x:tablet", "geometry.fnaf1_tablet_ent", "textures/fnaf1/blocks/tablet_mesa", (26, 2, 43)),
    ("x:ventilador", "geometry.fnaf1_ventilador", "textures/fnaf1/entity/ventilador", (27, 2, 43)),
    ("x:telefono", "geometry.fnaf1_telefono_ent", "textures/fnaf1/blocks/telefono", (29, 2, 43)),
]


def montar(modo="noche"):
    rec = PV.Recursos()
    for ident, geo, tex, _ in ENTIDADES:
        key = "ent_" + ident
        im = Image.open(os.path.join(PV.RP, tex.replace("/", os.sep) + ".png")).convert("RGBA")
        rec._img[key] = np.asarray(im).astype(np.float32)
        rec.bloques[ident] = {"description": {"identifier": ident}, "components": {
            "minecraft:geometry": geo,
            "minecraft:material_instances": {"*": {"texture": key, "render_method": "alpha_test"}},
            "minecraft:transformation": {"rotation": [0, 180, 0]},
            "minecraft:light_dampening": 0}}
    g, luces = GEN.construir_grid()
    esc = PV.Escena(rec)
    for pos, (ident, st) in g.items():
        esc.poner(pos, ident, dict(st))
    if modo in ("dia", "apagon"):
        for l in luces:
            nivel = 0 if modo == "apagon" else l["dia"]
            esc.poner((l["x"], l["y"], l["z"]), f"minecraft:light_block_{nivel}" if nivel else "minecraft:air")
    if modo == "apagon":
        esc.poner((27, 4, 44), "fnaf1:lampara_oficina", {"fnaf1:encendida": 0})
        esc.poner((24, 2, 42), "fnaf1:pila_monitores", {"minecraft:cardinal_direction": "south", "fnaf1:encendida": 0})
        esc.poner((27, 2, 50), "fnaf1:panel_energia", {"minecraft:cardinal_direction": "north", "fnaf1:nivel": 0})
        esc.poner((25, 3, 42), "fnaf1:reloj_hora", {"minecraft:cardinal_direction": "south", "fnaf1:hora": 7})
    for ident, _, _, pos in ENTIDADES:
        esc.poner(pos, ident, {})
    esc.calcular_luz(((12, 0, 36), (42, 7, 53)))
    return esc


VISTAS = {
    "1_sentado_frente": ((27.5, 2.42, 45.45), 180, 6),
    "2_de_pie_spawn": ((27.5, 2.62, 46.6), 180, 10),
    "3_puerta_izquierda": ((26.0, 2.5, 46.4), 105, 6),
    "4_puerta_derecha": ((29.0, 2.5, 46.4), -105, 6),
    "5_pared_trasera": ((27.5, 2.6, 43.9), 0, 4),
    "6_techo": ((27.5, 2.2, 47.6), 180, -32),
    "7_escritorio_cerca": ((27.5, 2.55, 44.9), 180, 24),
}


def render_todo(salida, modo="noche", size=(640, 400), vistas=None):
    esc = montar(modo)
    niebla = {"noche": (7.5, 18.0, (5, 6, 10)), "apagon": (2.0, 9.0, (2, 2, 4)), "dia": None}[modo]
    rutas = []
    for nombre, (cam, yaw, pitch) in VISTAS.items():
        if vistas and nombre not in vistas:
            continue
        img = esc.render(cam, yaw, pitch, size=size, fov=70, region=((12, 0, 36), (42, 7, 53)), niebla=niebla)
        d = ImageDraw.Draw(img)
        d.text((6, 4), f"{nombre} [{modo}]", fill=(255, 255, 255))
        ruta = os.path.join(salida, f"oficina_{modo}_{nombre}.png")
        img.save(ruta)
        rutas.append(ruta)
    return rutas, esc


def mapa_luz(esc, y, x0=19, x1=35, z0=41, z1=51):
    filas = []
    for z in range(z0, z1 + 1):
        fila = []
        for x in range(x0, x1 + 1):
            fila.append(f"{esc.luz.get((x, y, z), 0):2d}")
        filas.append(f"z={z:2d} " + " ".join(fila))
    return "\n".join(filas)


if __name__ == "__main__":
    salida = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "_render_oficina")
    os.makedirs(salida, exist_ok=True)
    modo = sys.argv[2] if len(sys.argv) > 2 else "noche"
    rutas, esc = render_todo(salida, modo)
    print("\n".join(rutas))
    print(f"Luz (modo {modo}) a la altura Y=2, X=19..35:")
    print(mapa_luz(esc, 2))
