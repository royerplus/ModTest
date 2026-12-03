"""
v10: vidrio de seguridad agrietado para las ventanas de la oficina.

Cuando un animatrónico golpea el vidrio (estado "golpe"), la IA cambia los paneles del impacto de
`fnaf1:vidrio_oficina` a `fnaf1:vidrio_oficina_roto`. Las grietas quedan toda la noche y se reparan al
empezar la siguiente. El bloque original no se toca: este es un bloque aparte con la misma forma, luz y
colisión, y una textura con grietas dibujada encima del vidrio actual.

Uso:
    python tools/fnaf1_vidrio_roto.py      (también lo llama tools/fnaf1_animatronics.py)
"""

import copy
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

MOD = Path(__file__).resolve().parents[1] / "mod-fnaf1"
ORIGINAL, ROTO = "fnaf1:vidrio_oficina", "fnaf1:vidrio_oficina_roto"
TEX_ORIGINAL, TEX_ROTO = "fnaf1_vidrio_oficina", "fnaf1_vidrio_oficina_roto"


def grietas(base):
    """Telaraña de grietas: rayos quebrados desde un punto de impacto y arcos que los unen."""
    im = base.convert("RGBA").copy()
    w, h = im.size
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    rng = random.Random(4417)
    cx, cy = w * .46, h * .42
    rayos = []
    for i in range(8):
        ang = i * math.tau / 8 + rng.uniform(-.25, .25)
        pts = [(cx, cy)]
        r = 0
        while r < w * .75:
            r += rng.uniform(2.5, 5.0)
            ang += rng.uniform(-.28, .28)
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        rayos.append(pts)
    for pts in rayos:
        sombra = [(x + .7, y + .7) for x, y in pts]
        d.line(sombra, fill=(28, 32, 38, 150), width=1)
        d.line(pts, fill=(232, 238, 244, 225), width=1)
    for radio in (w * .14, w * .27):
        for i in range(len(rayos)):
            if rng.random() < .25:
                continue
            a0 = i * 360 / 8 + rng.uniform(-8, 8)
            a1 = a0 + 360 / 8 + rng.uniform(-10, 4)
            caja = (cx - radio, cy - radio, cx + radio, cy + radio)
            d.arc(caja, a0, a1, fill=(220, 228, 236, 190), width=1)
    d.ellipse((cx - 1.6, cy - 1.6, cx + 1.6, cy + 1.6), fill=(240, 244, 248, 235))
    return Image.alpha_composite(im, capa)


def instalar(mod=MOD):
    mod = Path(mod)
    rp, bp = mod / "RP", mod / "BP"
    # 1) Textura agrietada sobre el vidrio actual
    tt_ruta = rp / "textures" / "terrain_texture.json"
    tt = json.loads(tt_ruta.read_text(encoding="utf-8"))
    tex = tt["texture_data"][TEX_ORIGINAL]["textures"]
    tex = tex if isinstance(tex, str) else tex[0]
    roto_rel = tex + "_roto"
    grietas(Image.open(rp / (tex + ".png"))).save(rp / (roto_rel + ".png"))
    tt["texture_data"][TEX_ROTO] = {"textures": roto_rel}
    tt_ruta.write_text(json.dumps(tt, indent=2, ensure_ascii=False), encoding="utf-8")
    # 2) Bloque: copia del vidrio original con otra textura, fuera del menú creativo
    orig = json.loads((bp / "blocks" / "vidrio_oficina.json").read_text(encoding="utf-8"))
    bloque = copy.deepcopy(orig)
    desc = bloque["minecraft:block"]["description"]
    desc["identifier"] = ROTO
    desc["menu_category"] = {"category": "none"}
    comp = bloque["minecraft:block"]["components"]
    comp["minecraft:display_name"] = "Cristal de Seguridad (agrietado)"
    for inst in comp["minecraft:material_instances"].values():
        inst["texture"] = TEX_ROTO
    (bp / "blocks" / "vidrio_oficina_roto.json").write_text(
        json.dumps(bloque, indent=2, ensure_ascii=False), encoding="utf-8")
    # 3) Sonido de bloque (igual que el vidrio)
    bj_ruta = rp / "blocks.json"
    bj = json.loads(bj_ruta.read_text(encoding="utf-8"))
    bj[ROTO] = dict(bj.get(ORIGINAL, {"sound": "glass"}))
    bj_ruta.write_text(json.dumps(bj, indent=2, ensure_ascii=False), encoding="utf-8")
    return ROTO


if __name__ == "__main__":
    print("Vidrio agrietado:", instalar())
