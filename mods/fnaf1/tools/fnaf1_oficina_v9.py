"""
Generador v9 — REDISEÑO ORIGINAL DE LA OFICINA DEL GUARDIA (mod-fnaf1)

Uso:
    python tools/fnaf1_oficina_v9.py          # genera texturas, modelos, bloques, partículas y sonidos
    python tools/fnaf1_estructura_v2.py       # reconstruye pizzeria.mcstructure + mapa_coords.js
    python tools/fnaf1_build_sync.py          # valida, empaqueta .mcaddon y sincroniza a Minecraft

Escribe en mod-fnaf1/RP y mod-fnaf1/BP:
  - texturas PNG nuevas (+ registro en terrain_texture.json y flipbook_textures.json)
  - geometrías .geo.json, bloques BP/blocks/*.json, partículas, sonidos .ogg + sound_definitions.json
"""

import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import fnaf1_v9_modelos as M1  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")

SONIDO_BLOQUE = {
    "fnaf1:pared_oficina": "stone", "fnaf1:franja_oficina": "stone", "fnaf1:zocalo_oficina": "stone",
    "fnaf1:piso_oficina": "stone", "fnaf1:techo_oficina": "metal", "fnaf1:marco_acero": "metal",
    "fnaf1:vidrio_oficina": "glass", "fnaf1:escritorio_oficina": "metal",
}


def _json(ruta, obj):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def escribir(R):
    for rel, img in R.png.items():
        p = os.path.join(RP, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        img.save(p)
    for rel, obj in R.rp.items():
        _json(os.path.join(RP, rel.replace("/", os.sep)), obj)
    for rel, obj in R.bp.items():
        _json(os.path.join(BP, rel.replace("/", os.sep)), obj)

    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    tt = json.load(open(tt_path, encoding="utf-8"))
    for k, ruta in R.terrain.items():
        tt["texture_data"][k] = {"textures": ruta}
    _json(tt_path, tt)

    fb_path = os.path.join(RP, "textures", "flipbook_textures.json")
    fb = json.load(open(fb_path, encoding="utf-8")) if os.path.isfile(fb_path) else []
    nuevos = {e["atlas_tile"] for e in R.flip}
    fb = [e for e in fb if e.get("atlas_tile") not in nuevos] + R.flip
    _json(fb_path, fb)

    bj_path = os.path.join(RP, "blocks.json")
    bj = json.load(open(bj_path, encoding="utf-8"))
    for ident in R.nombres:
        if ident not in bj:
            bj[ident] = {"sound": SONIDO_BLOQUE.get(ident, "metal")}
    _json(bj_path, bj)


def main():
    R = M1.Registro()
    M1.construir_parte1(R)
    try:
        import fnaf1_v9_modelos2 as M2
        M2.construir_parte2(R)
    except ModuleNotFoundError:
        print("(parte 2 aún no disponible)")
    import fnaf1_v9_efectos as FX
    FX.construir_efectos(R)
    escribir(R)

    # Subtítulos 3D de la voz del teléfono: atlas de letras + partícula fnaf1:letra_voz + fuente_voz.js
    import fnaf1_v9_voz3d as VOZ
    print(f"Voz 3D: {VOZ.construir(rp=RP, bp=BP)} glifos en fuente_voz.png")

    # Sonidos ambientales originales -> .ogg + sound_definitions.json (se conservan todos los existentes)
    sd_path = os.path.join(RP, "sounds", "sound_definitions.json")
    sd = json.load(open(sd_path, encoding="utf-8"))
    nuevos = FX.sonidos(R, RP)
    sd.setdefault("sound_definitions", {}).update(nuevos)
    _json(sd_path, sd)
    print(f"Sonidos: {', '.join(sorted(nuevos))}")
    print(f"OK v9: {len(R.png)} PNG | {len(R.terrain)} texturas de bloque | {len(R.flip)} flipbooks | "
          f"{len([k for k in R.rp if k.startswith('models/')])} geometrías | {len(R.bp)} archivos BP")
    for ident, nombre in sorted(R.nombres.items()):
        print(f"   {ident:34s} {nombre}")


if __name__ == "__main__":
    main()
