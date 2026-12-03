"""Descarga y empaqueta las texturas oficiales vanilla de Minecraft Bedrock
(desde Mojang/bedrock-samples) dentro de js/granjas/farm-textures.js para que
los bloques del visor 3D y las galerías sean pixel por pixel los de Minecraft.
"""

from __future__ import annotations

import base64
import io
import json
import urllib.request
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TEX_DIR = ROOT / "assets" / "textures" / "minecraft"
OUT_JS = ROOT / "js" / "granjas" / "farm-textures.js"

MOJANG_BASE = "https://raw.githubusercontent.com/Mojang/bedrock-samples/main/resource_pack/textures/"

OFFICIAL_FILES = {
    "stonebrick.png": "blocks/stonebrick.png",
    "polished_deepslate.png": "blocks/deepslate/polished_deepslate.png",
    "smooth_stone.png": "blocks/stone_slab_top.png",
    "dirt.png": "blocks/dirt.png",
    "grass_top.png": "blocks/grass_top.png",
    "grass_carried.png": "blocks/grass_carried.png",
    "grass_side_carried.png": "blocks/grass_side_carried.png",
    "farmland_wet.png": "blocks/farmland_wet.png",
    "sand.png": "blocks/sand.png",
    "water_still.png": "blocks/water_still.png",
    "water_flow.png": "blocks/water_flow.png",
    "wheat_stage_7.png": "blocks/wheat_stage_7.png",
    "reeds.png": "blocks/reeds.tga",
    "cactus_top.png": "blocks/cactus_top.tga",
    "cactus_side.png": "blocks/cactus_side.tga",
    "lantern.png": "blocks/lantern.png",
    "hopper_top.png": "blocks/hopper_top.png",
    "hopper_outside.png": "blocks/hopper_outside.png",
    "hopper_inside.png": "blocks/hopper_inside.png",
    "chest_normal.png": "entity/chest/normal.png",
    "fletcher_table_top.png": "blocks/fletcher_table_top.png",
    "fletcher_table_side1.png": "blocks/fletcher_table_side1.png",
    "fletcher_table_side2.png": "blocks/fletcher_table_side2.png",
    "glass.png": "blocks/glass.png",
    "lava_still.png": "blocks/lava_still.png",
    "leaves_oak_carried.png": "blocks/leaves_oak_carried.tga",
    "planks_oak.png": "blocks/planks_oak.png",
    "bed_red.png": "entity/bed/red.png",
}


def ensure_textures() -> None:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    for local_name, remote_rel in OFFICIAL_FILES.items():
        target = TEX_DIR / local_name
        if not target.exists():
            raw = urllib.request.urlopen(MOJANG_BASE + remote_rel).read()
            Image.open(io.BytesIO(raw)).convert("RGBA").save(target)


def load_crop(
    filename: str,
    box: tuple[int, int, int, int] | None = None,
    alpha_override: int | None = None,
    rotate: int = 0,
    flip_v: bool = False,
) -> Image.Image:
    im = Image.open(TEX_DIR / filename).convert("RGBA")
    if box is not None:
        im = im.crop(box)
    if rotate:
        im = im.rotate(rotate, expand=True)
    if flip_v:
        im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if alpha_override is not None:
        pixels = [
            (r, g, b, alpha_override if a > 0 else 0)
            for (r, g, b, a) in im.get_flattened_data()
        ]
        im.putdata(pixels)
    return im


def encode_tile(im: Image.Image) -> dict:
    """Codifica una textura RGBA pequeña en paleta indexada + base64 sin pérdida."""
    w, h = im.size
    palette: list[list[int]] = []
    index_map: dict[tuple[int, int, int, int], int] = {}
    indices = bytearray()
    for rgba in im.get_flattened_data():
        if rgba[3] == 0:
            rgba = (0, 0, 0, 0)
        idx = index_map.get(rgba)
        if idx is None:
            idx = len(palette)
            index_map[rgba] = idx
            palette.append(list(rgba))
        indices.append(idx)
    return {
        "w": w,
        "h": h,
        "p": palette,
        "d": base64.b64encode(bytes(indices)).decode("ascii"),
    }


def build_tiles() -> dict[str, dict]:
    return {
        # Bloques sólidos 16x16
        "stone": encode_tile(load_crop("stonebrick.png")),
        "deepslate": encode_tile(load_crop("polished_deepslate.png")),
        "breaker": encode_tile(load_crop("smooth_stone.png")),
        "dirt": encode_tile(load_crop("dirt.png")),
        "grassTop": encode_tile(load_crop("grass_carried.png")),
        "grassSide": encode_tile(load_crop("grass_side_carried.png")),
        "farmlandTop": encode_tile(load_crop("farmland_wet.png")),
        "sand": encode_tile(load_crop("sand.png")),

        # Mesa de flechas, cristal, hojas de roble, madera de roble y lava
        "fletchingTop": encode_tile(load_crop("fletcher_table_top.png")),
        "fletchingSide1": encode_tile(load_crop("fletcher_table_side1.png")),
        "fletchingSide2": encode_tile(load_crop("fletcher_table_side2.png")),
        "glass": encode_tile(load_crop("glass.png")),
        "leaves": encode_tile(load_crop("leaves_oak_carried.png")),
        "oakPlank": encode_tile(load_crop("planks_oak.png")),
        "signBoard": encode_tile(load_crop("planks_oak.png", (0, 0, 16, 8))),
        "signPost": encode_tile(load_crop("planks_oak.png", (6, 0, 10, 10))),
        "lava": encode_tile(load_crop("lava_still.png", (0, 0, 16, 16))),

        # Cama roja oficial (entity/bed/red.png 64x64, orientada en eje X: cabecera al oeste)
        "bedHeadTop": encode_tile(load_crop("bed_red.png", (6, 6, 22, 22), rotate=90)),
        "bedFootTop": encode_tile(load_crop("bed_red.png", (6, 22, 22, 38), rotate=90)),
        "bedHeadEnd": encode_tile(load_crop("bed_red.png", (6, 0, 22, 6), flip_v=True)),
        "bedFootEnd": encode_tile(load_crop("bed_red.png", (22, 0, 38, 6), flip_v=True)),
        "bedHeadSide": encode_tile(load_crop("bed_red.png", (0, 6, 6, 22), rotate=90)),
        "bedFootSide": encode_tile(load_crop("bed_red.png", (0, 22, 6, 38), rotate=90)),
        "bedLeg": encode_tile(load_crop("bed_red.png", (0, 41, 3, 44))),

        # Agua oficial Bedrock (primer fotograma 16x16 con semitransparencia)
        "waterStillTop": encode_tile(load_crop("water_still.png", (0, 0, 16, 16), alpha_override=218)),
        "waterStillSide": encode_tile(load_crop("water_still.png", (0, 0, 16, 16), alpha_override=204)),
        "waterFlowTop": encode_tile(load_crop("water_flow.png", (0, 0, 16, 16), alpha_override=218)),
        "waterFlowSide": encode_tile(load_crop("water_flow.png", (0, 0, 16, 16), alpha_override=204)),

        # Cultivos y plantas
        "wheat": encode_tile(load_crop("wheat_stage_7.png")),
        "cane": encode_tile(load_crop("reeds.png")),

        # Cactus (14x14 interior superior y 14x16 caras laterales exactas)
        "cactusTop": encode_tile(load_crop("cactus_top.png", (1, 1, 15, 15))),
        "cactusSide": encode_tile(load_crop("cactus_side.png", (1, 0, 15, 16))),

        # Farol vanilla (UVs exactos de lantern.png fotograma 0)
        "lanternBodySide": encode_tile(load_crop("lantern.png", (0, 2, 6, 9))),
        "lanternBodyTop": encode_tile(load_crop("lantern.png", (0, 9, 6, 15))),
        "lanternCollarSide": encode_tile(load_crop("lantern.png", (1, 0, 5, 2))),
        "lanternCollarTop": encode_tile(load_crop("lantern.png", (1, 10, 5, 14))),
        "lanternChain": encode_tile(load_crop("lantern.png", (11, 1, 14, 5))),

        # Cofre vanilla (UVs exactos de entity/chest/normal.png 64x64)
        "chestLidTop": encode_tile(load_crop("chest_normal.png", (14, 0, 28, 14))),
        "chestLidFront": encode_tile(load_crop("chest_normal.png", (14, 14, 28, 19))),
        "chestLidSide": encode_tile(load_crop("chest_normal.png", (0, 14, 14, 19))),
        "chestBaseFront": encode_tile(load_crop("chest_normal.png", (14, 33, 28, 43))),
        "chestBaseSide": encode_tile(load_crop("chest_normal.png", (0, 33, 14, 43))),
        "chestLatchFront": encode_tile(load_crop("chest_normal.png", (1, 1, 3, 5))),
        "chestLatchSide": encode_tile(load_crop("chest_normal.png", (0, 1, 1, 5))),
        "chestLatchTop": encode_tile(load_crop("chest_normal.png", (1, 0, 3, 1))),

        # Tolva vanilla (top con hueco transparente + paredes exteriores + interior)
        "hopperTop": encode_tile(load_crop("hopper_top.png")),
        "hopperRimSide": encode_tile(load_crop("hopper_outside.png", (0, 0, 16, 6))),
        "hopperFunnelSide": encode_tile(load_crop("hopper_outside.png", (4, 6, 12, 12))),
        "hopperSpout": encode_tile(load_crop("hopper_outside.png", (6, 12, 10, 16))),
        "hopperOutside": encode_tile(load_crop("hopper_outside.png")),
        "hopperInside": encode_tile(load_crop("hopper_inside.png")),
    }


def write_js(tiles: dict[str, dict]) -> None:
    payload = json.dumps(tiles, separators=(",", ":"))
    code = f"""'use strict';

// Texturas oficiales vanilla de Minecraft Bedrock extraídas de assets/textures/minecraft/
// (fuente: Mojang/bedrock-samples). Regenerar con: python tools/actualizar_texturas_granjas.py
const FarmTextures = (() => {{
  const cache = new Map();
  const light = [1.02, 0.78, 0.9, 1.0];
  const rawTiles = {payload};

  function resolveTileKey(name, side, surface) {{
    const top = side === 0 || surface === 'top';
    const front = surface === 'front';
    const flow = surface === 'flow';
    switch (name) {{
      case 'grass': return top ? 'grassTop' : 'grassSide';
      case 'farmland': return top ? 'farmlandTop' : 'dirt';
      case 'fletching': return top ? 'fletchingTop' : side === 1 ? 'fletchingSide1' : 'fletchingSide2';
      case 'bedHead': return top ? 'bedHeadTop' : side === 1 ? 'bedHeadEnd' : 'bedHeadSide';
      case 'bedFoot': return top ? 'bedFootTop' : side === 1 ? 'bedFootEnd' : 'bedFootSide';
      case 'bedLeg': return 'bedLeg';
      case 'water':
        if (flow) return top ? 'waterFlowTop' : 'waterFlowSide';
        return top ? 'waterStillTop' : 'waterStillSide';
      case 'cactus': return top ? 'cactusTop' : 'cactusSide';
      case 'chest': return top ? 'chestLidTop' : front ? 'chestBaseFront' : 'chestBaseSide';
      case 'chestLid': return top ? 'chestLidTop' : front ? 'chestLidFront' : 'chestLidSide';
      case 'latch': return top ? 'chestLatchTop' : front ? 'chestLatchFront' : 'chestLatchSide';
      case 'lanternBody': return top ? 'lanternBodyTop' : 'lanternBodySide';
      case 'lanternCollar': return top ? 'lanternCollarTop' : 'lanternCollarSide';
      case 'lanternChain': return 'lanternChain';
      case 'hopperRim': return top ? 'hopperTop' : 'hopperRimSide';
      case 'hopperFunnel': return top ? 'hopperOutside' : 'hopperFunnelSide';
      case 'hopperSpout': return 'hopperSpout';
      case 'hopper': return top ? 'hopperOutside' : 'hopperOutside';
      case 'hopperInside': return 'hopperInside';
      default: return rawTiles[name] ? name : 'stone';
    }}
  }}

  function decodeIndices(encoded) {{
    const binary = atob(encoded);
    const out = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) out[i] = binary.charCodeAt(i);
    return out;
  }}

  function face(name, side, surface = '') {{
    const key = [name, side, surface].join('/');
    if (!cache.has(key)) {{
      const tileKey = resolveTileKey(name, side, surface);
      const spec = rawTiles[tileKey];
      const {{ w: width, h: height, p: palette, d: encoded }} = spec;
      const indices = decodeIndices(encoded);
      const isEmissive = tileKey === 'lanternBodySide' || tileKey === 'lava';
      const gain = isEmissive ? Math.max(light[side], 0.98) : light[side];

      const canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext('2d');
      const bitmap = ctx.createImageData(width, height);
      const alpha = new Uint8Array(width * height);

      for (let i = 0; i < indices.length; i += 1) {{
        const [r, g, b, a] = palette[indices[i]];
        if (a === 0) continue;
        // En el farol y la lava, los píxeles cálidos conservan su brillo propio
        const pixelGain = tileKey === 'lava' ? 1.04 : (tileKey === 'lanternBodySide' && r > 180 && g > 110 ? 1.04 : gain);
        const offset = i * 4;
        bitmap.data[offset] = Math.min(255, Math.round(r * pixelGain));
        bitmap.data[offset + 1] = Math.min(255, Math.round(g * pixelGain));
        bitmap.data[offset + 2] = Math.min(255, Math.round(b * pixelGain));
        bitmap.data[offset + 3] = a;
        alpha[i] = a;
      }}
      ctx.putImageData(bitmap, 0, 0);
      cache.set(key, {{ canvas, alpha, width, height }});
    }}
    return cache.get(key);
  }}

  return {{ face, size: 16 }};
}})();
"""
    OUT_JS.write_text(code, encoding="utf-8")


def main() -> None:
    ensure_textures()
    tiles = build_tiles()
    write_js(tiles)
    print(f"Generado {OUT_JS} ({OUT_JS.stat().st_size:,} bytes, {len(tiles)} texturas oficiales)")


if __name__ == "__main__":
    main()
