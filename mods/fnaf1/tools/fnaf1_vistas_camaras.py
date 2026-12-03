"""Lo que ve cada cámara del monitor (inicio, centro y final del paneo) con los animatrónicos parados en los
nodos que cubre esa cámara, mirando al lente como en el juego. Lee el plano de tools/fnaf1_estructura_v5.py.

    python tools/fnaf1_vistas_camaras.py <salida.png> [dia|noche] [CAM 2B,CAM 4B,...]
"""
import math
import os
import sys

from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import fnaf1_estructura_v5 as PL  # noqa: E402
import fnaf1_posar as P  # noqa: E402
import fnaf1_v9_preview as PV  # noqa: E402

MOD = os.path.join(PL.BASE, "mod-fnaf1")
DUENO = {"stage_bonnie": "bonnie", "stage_freddy": "freddy", "stage_chica": "chica", "pirate_hide": "foxy",
         "pirate_exit": "foxy"}
REPARTO = ["bonnie", "chica", "freddy"]


def montar(modo="dia"):
    rec = PV.Recursos()
    g, luces_oficina = PL.construir_grid()
    esc = PV.Escena(rec)
    for pos, (ident, st) in g.items():
        if ident != "minecraft:air":
            esc.poner(pos, ident, dict(st))
    puntos = [(x, y, z, dia, noche) for x, y, z, dia, noche, _ in PL.LUCES]
    puntos += [(l["x"], l["y"], l["z"], l["dia"], l["noche"]) for l in luces_oficina]
    for x, y, z, dia, noche in puntos:
        nivel = dia if modo == "dia" else noche
        esc.poner((x, y, z), f"minecraft:light_block_{nivel}" if nivel else "minecraft:air")
    for x, y, z, dia, noche, lampara in PL.LUCES:       # lámparas de tubo: prendidas si su luz está prendida
        if lampara:
            nivel = dia if modo == "dia" else noche
            esc.poner((x, y + 1, z), "fnaf1:lampara_tubo",
                      {"minecraft:cardinal_direction": lampara, "fnaf1:encendida": 1 if nivel else 0})
    lx0, ly0, lz0, lx1, ly1, lz1 = PL.LOTE
    esc.calcular_luz(((lx0, ly0, lz0), (lx1, ly1, lz1)))
    return esc, rec


def caras_actores(rec, actores, i, cam_pos):
    caras = []
    usados = 0
    for n, (x, y, z, extra) in PL.NODOS.items():
        if extra.get("camIdx") != i or extra.get("windowSide") or extra.get("doorSide"):
            continue
        if n.startswith("pirate") and n not in DUENO:
            continue
        cid = DUENO.get(n) or REPARTO[usados % 3]
        usados += 1
        pos = (x, y, z)
        en_tarima = n.startswith("stage_") and y > 1.5
        estado = "stage" if en_tarima else "cam"
        yaw, _ = P.mirar(pos, cam_pos)
        if en_tarima:
            yaw = 0
        dist = max(0.5, math.hypot(cam_pos[0] - x, cam_pos[2] - z))
        pitch = -math.degrees(math.atan2(cam_pos[1] - (y + 2.7), dist))
        head = (0, 0) if en_tarima else (max(-35, min(25, pitch)), 0)
        a = actores[cid]
        t = a.largo(estado) * .3
        cuerpo = [c for c in a.caras(estado, t, pos, yaw, head=head) if c["fd"]]
        pup = a.caras(estado, t, pos, yaw, head=head, solo=True)
        caras.append((cuerpo, pup))
    return caras


def main(salida, modo="dia", solo=None):
    esc, rec = montar(modo)
    actores = {cid: P.Actor(MOD, cid, rec) for cid in ("freddy", "bonnie", "chica", "foxy")}
    lx0, ly0, lz0, lx1, ly1, lz1 = PL.LOTE
    region = ((lx0, ly0, lz0), (lx1, ly1, lz1))
    W, H = 480, 270
    filas = []
    for i, (cid, nombre, pos, obj, pan) in enumerate(PL.CAMARAS):
        if obj is None or (solo and cid not in solo):
            continue
        yaw, pitch = PL.yaw_pitch(pos, obj)
        caras = caras_actores(rec, actores, i, pos)
        fila = []
        for etiqueta, y in (("inicio", yaw - pan), ("centro", yaw), ("final", yaw + pan)):
            img = P.dibujar(esc.rec, caras, pos, y, pitch, (W, H), fov=60, escena=esc, region=region,
                            fondo=(8, 9, 12))
            d = ImageDraw.Draw(img)
            d.rectangle([0, 0, W, 15], fill=(0, 0, 0))
            d.text((5, 2), f"{cid} {nombre} [{etiqueta}]  yaw {y:.0f}  pitch {pitch:.0f}", fill=(255, 235, 90))
            fila.append(img)
        filas.append(fila)
        print("listo", cid, flush=True)
    hoja = Image.new("RGB", (W * 3, H * len(filas)))
    for j, fila in enumerate(filas):
        for k, im in enumerate(fila):
            hoja.paste(im, (k * W, j * H))
    hoja.save(salida)
    print("ok", hoja.size)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "dia",
         set(sys.argv[3].split(",")) if len(sys.argv) > 3 else None)
