#!/usr/bin/env python3
"""Deterministic 3D Architectural Block & Staircase Pipeline for Bedrock 1.26.60.5.

Slices real upstream Shattered Pixel Dungeon v4.0.3 Sewers environment art
(`tiles_sewers.png`, `terrain_features.png`, `water0.png`) from `.cache/spd-upstream`
and deterministically generates:

  - packs/behavior_pack/blocks/*.json              (ALL 19 BLOCK_IDS, format_version 1.26.60)
  - packs/resource_pack/models/blocks/*.geo.json   (14 custom 3D models, format_version 1.21.0)
  - packs/resource_pack/textures/blocks/*.png      (3-state spd:vis brightness-baked tiles + water flipbooks)
  - packs/resource_pack/textures/terrain_texture.json
  - packs/resource_pack/textures/flipbook_textures.json
  - packs/resource_pack/blocks.json                (format_version 1.21.40, all 19 -> spd_silent)

Strict Bedrock 1.26.60.5 (ZERO experimental toggles) invariants enforced:
  - `description.states` ALWAYS uses Mojang Range syntax `{"values": {"min": M, "max": N}}`.
  - `minecraft:collision_box` is `true`, `false`, `{origin,size}`, or array of `{origin,size}`
    (NEVER `{min,max}` which requires `Upcoming Creator Features` in real Bedrock 1.26.60+).
  - `minecraft:selection_box` is `false` or single `{origin,size}` in `[-8,0,-8]..[8,16,8]`.
  - `minecraft:tags` is non-empty string array using canonical `BLOCK_TAG_IDS` (ZERO `tag:*`).
  - `minecraft:material_instances` uses float `ambient_occlusion` (0.0..10.0) and uniform `render_method`.
  - `minecraft:friction` = 0.4 (<= 0.8999999761581421), `minecraft:sound` = `{"sound": "spd_silent"}`.
  - Every custom `.geo.json` uses per-face UV ONLY, strictly positive cube sizes, vertices in
    `[-30, 30]`, span <= `30x30x30`, and >= 1px overlap with base unit cube `[-8,0,-8]..[8,16,8]`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from PIL import Image

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

import fetch_spd_assets  # noqa: E402

# Floor blocks emit soft local light only (no 10-block light bleed across rooms);
# wall/prop blocks emit 0 light so walls never glow or wash out adjacent vis=0/1 FOV zones.
VIS_LIGHT_EMISSION_FLOOR: dict[int, int] = {0: 0, 1: 2, 2: 7}
VIS_LIGHT_EMISSION_WALL: dict[int, int] = {0: 0, 1: 0, 2: 0}
VIS_AO: dict[int, float] = {0: 0.0, 1: 0.5, 2: 1.0}
VIS_FACE_DIMMING: dict[int, bool] = {0: False, 1: True, 2: True}

ALL_19_BLOCK_IDS: tuple[str, ...] = (
    "spd:void_black",
    "spd:ceiling_void",
    "spd:sewer_floor",
    "spd:sewer_wall",
    "spd:sewer_wall_deco",
    "spd:sewer_water",
    "spd:sewer_high_grass",
    "spd:sewer_grass",
    "spd:sewer_chasm_lip",
    "spd:sewer_trap",
    "spd:sewer_pedestal",
    "spd:sewer_statue",
    "spd:sewer_bookshelf",
    "spd:sewer_barricade",
    "spd:sewer_alchemy",
    "spd:sewer_well",
    "spd:door_frame",
    "spd:stairs_down",
    "spd:stairs_up",
)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def ensure_upstream_cache(cache_dir: Path) -> Path:
    ok, _ = fetch_spd_assets.verify_cache(cache_dir)
    if not ok:
        rc = fetch_spd_assets.main(["--cache-dir", str(cache_dir)])
        if rc != 0:
            raise RuntimeError(
                f"Failed to verify or fetch upstream SPD assets in {cache_dir}"
            )
    return cache_dir / "core" / "src" / "main" / "assets"


def load_rgba(path: Path) -> Image.Image:
    with Image.open(path) as img:
        return img.convert("RGBA")


def write_json_deterministic(path: Path, data: Any, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(data, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n"
    else:
        text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def box_os(
    x0: float, y0: float, z0: float, x1: float, y1: float, z1: float
) -> dict[str, list[float]]:
    """Convert `[x0,y0,z0]..[x1,y1,z1]` in `0..16` block coords to non-experimental `{origin, size}`."""
    return {
        "origin": [x0 - 8, y0, z0 - 8],
        "size": [x1 - x0, y1 - y0, z1 - z0],
    }


def save_png_deterministic(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGBA").save(path, format="PNG", compress_level=6, optimize=False)


def crop_tile(sheet: Image.Image, col: int, row: int, size: int = 16) -> Image.Image:
    x = col * size
    y = row * size
    return sheet.crop((x, y, x + size, y + size)).convert("RGBA")


def composite_over_color(
    fg: Image.Image, bg_rgba: tuple[int, int, int, int]
) -> Image.Image:
    bg = Image.new("RGBA", fg.size, bg_rgba)
    return Image.alpha_composite(bg, fg.convert("RGBA"))


def bake_vis_variant(src: Image.Image, vis: int, preserve_alpha: bool = False) -> Image.Image:
    """Apply canonical SPD 3-state FOV luminance baking:
      - vis=0 (Unseen): ~8% pitch-dimmed dark silhouette
      - vis=1 (Explored memory): ~42% slightly cool-desaturated slate tint
      - vis=2 (Active hero FOV): 100% authentic SPD upstream RGB
    """
    w, h = src.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    spx = src.load()
    dpx = out.load()

    for y in range(h):
        for x in range(w):
            r, g, b, a = spx[x, y]
            out_a = a if preserve_alpha else (255 if a >= 128 else 0)
            if out_a == 0:
                dpx[x, y] = (0, 0, 0, 0)
                continue
            if vis == 0:
                nr = max(0, min(255, int(round(r * 0.08))))
                ng = max(0, min(255, int(round(g * 0.08))))
                nb = max(0, min(255, int(round(b * 0.09))))
            elif vis == 1:
                lum = 0.299 * r + 0.587 * g + 0.114 * b
                mr = r * 0.55 + lum * 0.45 * 0.90
                mg = g * 0.55 + lum * 0.45 * 0.94
                mb = b * 0.55 + lum * 0.45 * 1.06
                # 58% cool-slate tint avoids double-darkening when light_emission is 0..2
                nr = max(0, min(255, int(round(mr * 0.58))))
                ng = max(0, min(255, int(round(mg * 0.58))))
                nb = max(0, min(255, int(round(mb * 0.58))))
            else:
                nr, ng, nb = r, g, b
            dpx[x, y] = (nr, ng, nb, out_a)
    return out


class TextureRegistry:
    """Tracks generated block textures, terrain_texture.json entries, and flipbooks."""

    def __init__(self, rp_dir: Path) -> None:
        self.rp_dir = rp_dir
        self.blocks_tex_dir = rp_dir / "textures" / "blocks"
        self.texture_data: dict[str, dict[str, str]] = {}
        self.flipbooks: list[dict[str, Any]] = []

    def register_single(self, key: str, img: Image.Image) -> str:
        rel = f"textures/blocks/{key}"
        save_png_deterministic(img, self.blocks_tex_dir / f"{key}.png")
        self.texture_data[key] = {"textures": rel}
        return key

    def register_vis_trio(
        self,
        base_key: str,
        src_tile: Image.Image,
        preserve_alpha: bool = False,
    ) -> dict[int, str]:
        keys: dict[int, str] = {}
        for vis in (0, 1, 2):
            key = f"{base_key}_{vis}"
            baked = bake_vis_variant(src_tile, vis, preserve_alpha=preserve_alpha)
            self.register_single(key, baked)
            keys[vis] = key
        return keys

    def register_water_flipbooks(self, water0_rgba: Image.Image) -> dict[int, str]:
        """Build full-fidelity 32x512 (16 frames of 32x32) opaque diagonal-scroll water flipbooks.

        Preserves 100% of original upstream `water0.png` pixels (no nearest-neighbor 75% pixel drop)
        and keeps alpha=255 opaque so adjacent 2x2 water blocks never reveal internal stone faces.
        """
        w, h = water0_rgba.size
        assert (w, h) == (32, 32), f"Expected 32x32 water0.png, got {(w, h)}"
        src_px = water0_rgba.load()

        num_frames = 16
        rolled_frames: list[Image.Image] = []
        for f in range(num_frames):
            dx = (f * 2) % w
            dy = (f * 2) % h
            frame32 = Image.new("RGBA", (w, h), (0, 0, 0, 255))
            fpx = frame32.load()
            for y in range(h):
                sy = (y + dy) % h
                for x in range(w):
                    sx = (x + dx) % w
                    r, g, b, _ = src_px[sx, sy]
                    fpx[x, y] = (r, g, b, 255)
            rolled_frames.append(frame32)

        keys: dict[int, str] = {}
        for vis in (0, 1, 2):
            key = f"spd_sewer_water_{vis}"
            strip = Image.new("RGBA", (w, h * num_frames), (0, 0, 0, 255))
            for idx, frame32 in enumerate(rolled_frames):
                baked = bake_vis_variant(frame32, vis, preserve_alpha=False)
                strip.paste(baked, (0, idx * h))
            self.register_single(key, strip)
            self.flipbooks.append(
                {
                    "atlas_tile": key,
                    "blend_frames": True,
                    "flipbook_texture": f"textures/blocks/{key}",
                    "frames": list(range(num_frames)),
                    "ticks_per_frame": 3,
                }
            )
            keys[vis] = key
        return keys

    def write_manifests(self) -> None:
        write_json_deterministic(
            self.rp_dir / "textures" / "terrain_texture.json",
            {
                "num_mip_levels": 4,
                "padding": 8,
                "resource_pack_name": "spd_bedrock",
                "texture_data": self.texture_data,
                "texture_name": "atlas.terrain",
            },
        )
        write_json_deterministic(
            self.rp_dir / "textures" / "flipbook_textures.json",
            self.flipbooks,
        )


def per_face_uv_box(
    mat_all: str = "*",
    mat_up: str | None = None,
    mat_down: str | None = None,
    mat_north: str | None = None,
    mat_south: str | None = None,
    mat_east: str | None = None,
    mat_west: str | None = None,
    uv_north: tuple[int, int, int, int] = (0, 0, 16, 16),
    uv_south: tuple[int, int, int, int] = (0, 0, 16, 16),
    uv_east: tuple[int, int, int, int] = (0, 0, 16, 16),
    uv_west: tuple[int, int, int, int] = (0, 0, 16, 16),
    uv_up: tuple[int, int, int, int] = (0, 0, 16, 16),
    uv_down: tuple[int, int, int, int] = (0, 16, 16, -16),
) -> dict[str, Any]:
    """Create strict Bedrock 1.21.0 per-face UV map (with negative-V down face)."""
    return {
        "north": {
            "material_instance": mat_north or mat_all,
            "uv": [uv_north[0], uv_north[1]],
            "uv_size": [uv_north[2], uv_north[3]],
        },
        "south": {
            "material_instance": mat_south or mat_all,
            "uv": [uv_south[0], uv_south[1]],
            "uv_size": [uv_south[2], uv_south[3]],
        },
        "east": {
            "material_instance": mat_east or mat_all,
            "uv": [uv_east[0], uv_east[1]],
            "uv_size": [uv_east[2], uv_east[3]],
        },
        "west": {
            "material_instance": mat_west or mat_all,
            "uv": [uv_west[0], uv_west[1]],
            "uv_size": [uv_west[2], uv_west[3]],
        },
        "up": {
            "material_instance": mat_up or mat_all,
            "uv": [uv_up[0], uv_up[1]],
            "uv_size": [uv_up[2], uv_up[3]],
        },
        "down": {
            "material_instance": mat_down or mat_all,
            "uv": [uv_down[0], uv_down[1]],
            "uv_size": [uv_down[2], uv_down[3]],
        },
    }


def make_cube(
    origin: list[float],
    size: list[float],
    uv: dict[str, Any],
    pivot: list[float] | None = None,
    rotation: list[float] | None = None,
) -> dict[str, Any]:
    assert size[0] > 0 and size[1] > 0 and size[2] > 0, f"Cube size must be >0: {size}"
    cube: dict[str, Any] = {
        "origin": origin,
        "size": size,
        "uv": uv,
    }
    if pivot is not None:
        cube["pivot"] = pivot
    if rotation is not None:
        cube["rotation"] = rotation
    return cube


def assert_block_geo_bounds(geo_id: str, bones: list[dict[str, Any]]) -> None:
    """Self-verify Bedrock 30x30x30 bounds, [-30, 30] vertices, and >=1px base cube overlap."""
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    cubes = 0
    for bone in bones:
        for cube in bone.get("cubes", []):
            ox, oy, oz = cube["origin"]
            sx, sy, sz = cube["size"]
            assert sx > 0 and sy > 0 and sz > 0, f"{geo_id}: non-positive size {cube['size']}"
            x0, x1 = ox, ox + sx
            y0, y1 = oy, oy + sy
            z0, z1 = oz, oz + sz
            for v in (x0, x1, y0, y1, z0, z1):
                assert -30.0 <= v <= 30.0, f"{geo_id}: vertex {v} outside [-30, 30]"
            min_x, max_x = min(min_x, x0), max(max_x, x1)
            min_y, max_y = min(min_y, y0), max(max_y, y1)
            min_z, max_z = min(min_z, z0), max(max_z, z1)
            cubes += 1

    assert cubes > 0, f"{geo_id}: zero cubes"
    assert (max_x - min_x) <= 30.0, f"{geo_id}: X span > 30"
    assert (max_y - min_y) <= 30.0, f"{geo_id}: Y span > 30"
    assert (max_z - min_z) <= 30.0, f"{geo_id}: Z span > 30"
    assert min(max_x, 8.0) - max(min_x, -8.0) >= 1.0, f"{geo_id}: X base overlap < 1px"
    assert min(max_y, 16.0) - max(min_y, 0.0) >= 1.0, f"{geo_id}: Y base overlap < 1px"
    assert min(max_z, 8.0) - max(min_z, -8.0) >= 1.0, f"{geo_id}: Z base overlap < 1px"


def write_block_geo(rp_dir: Path, short_name: str, bones: list[dict[str, Any]]) -> str:
    geo_id = f"geometry.spd.{short_name}"
    assert_block_geo_bounds(geo_id, bones)
    write_json_deterministic(
        rp_dir / "models" / "blocks" / f"spd_{short_name}.geo.json",
        {
            "format_version": "1.21.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": geo_id,
                        "texture_width": 16,
                        "texture_height": 16,
                        "visible_bounds_width": 3,
                        "visible_bounds_height": 3,
                        "visible_bounds_offset": [0, 1.0, 0],
                    },
                    "bones": bones,
                }
            ],
        },
        compact=True,
    )
    return geo_id


def build_all_custom_geometries(rp_dir: Path) -> dict[str, str]:
    """Generate all 14 custom 3D block geometries (`format_version: 1.21.0`, per-face UV)."""
    geos: dict[str, str] = {}

    # 1. spd:sewer_wall_deco — brick wall + 2px protruding carved stone drain surround
    geos["sewer_wall_deco"] = write_block_geo(
        rp_dir,
        "sewer_wall_deco",
        [
            {
                "name": "wall",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-8, 0, -8], [16, 16, 16], per_face_uv_box("*")),
                    make_cube(
                        [-5, 3, -10],
                        [10, 10, 2],
                        per_face_uv_box(
                            mat_all="deco",
                            uv_north=(3, 3, 10, 10),
                            uv_south=(3, 3, 10, 10),
                            uv_east=(3, 3, 2, 10),
                            uv_west=(11, 3, 2, 10),
                            uv_up=(3, 3, 10, 2),
                            uv_down=(3, 13, 10, -2),
                        ),
                    ),
                ],
            }
        ],
    )

    # 2. spd:sewer_water — 2px recessed shallow water slab (`Y in [0, 14]`), water on all visible faces
    geos["sewer_water"] = write_block_geo(
        rp_dir,
        "sewer_water",
        [
            {
                "name": "water_slab",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube(
                        [-8, 0, -8],
                        [16, 14, 16],
                        per_face_uv_box(
                            mat_all="water",
                            mat_down="*",
                            uv_north=(0, 2, 16, 14),
                            uv_south=(0, 2, 16, 14),
                            uv_east=(0, 2, 16, 14),
                            uv_west=(0, 2, 16, 14),
                            uv_up=(0, 0, 16, 16),
                            uv_down=(0, 16, 16, -16),
                        ),
                    )
                ],
            }
        ],
    )

    # 3. spd:sewer_high_grass — 3D crossed diagonal alpha-cutout blades + furrowed state
    # Two orthogonal planes rotated 45 deg around Y guarantee 15x20x15 AABB overlap (>=15px/axis)
    # and map thin 0.5px edges to transparent pixel (0,0) so only crisp blades render!
    blade_uv_x = lambda mat: per_face_uv_box(
        mat_all=mat,
        uv_north=(0, 0, 16, 16),
        uv_south=(16, 0, -16, 16),
        uv_east=(0, 0, 1, 1),
        uv_west=(0, 0, 1, 1),
        uv_up=(0, 0, 1, 1),
        uv_down=(0, 1, 1, -1),
    )
    blade_uv_z = lambda mat: per_face_uv_box(
        mat_all=mat,
        uv_north=(0, 0, 1, 1),
        uv_south=(0, 0, 1, 1),
        uv_east=(0, 0, 16, 16),
        uv_west=(16, 0, -16, 16),
        uv_up=(0, 0, 1, 1),
        uv_down=(0, 1, 1, -1),
    )
    geos["sewer_high_grass"] = write_block_geo(
        rp_dir,
        "sewer_high_grass",
        [
            {
                "name": "high_blades",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube(
                        [-7.5, 0, -0.25],
                        [15, 20, 0.5],
                        blade_uv_x("high"),
                        pivot=[0, 10, 0],
                        rotation=[0, 45, 0],
                    ),
                    make_cube(
                        [-0.25, 0, -7.5],
                        [0.5, 20, 15],
                        blade_uv_z("high"),
                        pivot=[0, 10, 0],
                        rotation=[0, 45, 0],
                    ),
                ],
            },
            {
                "name": "furrowed_blades",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube(
                        [-7.5, 0, -0.25],
                        [15, 10, 0.5],
                        blade_uv_x("furrowed"),
                        pivot=[0, 5, 0],
                        rotation=[0, 45, 0],
                    ),
                    make_cube(
                        [-0.25, 0, -7.5],
                        [0.5, 10, 15],
                        blade_uv_z("furrowed"),
                        pivot=[0, 5, 0],
                        rotation=[0, 45, 0],
                    ),
                ],
            },
        ],
    )

    # 4. spd:sewer_chasm_lip — full block + 3px stone overhang rim facing chasm abyss (-Z)
    geos["sewer_chasm_lip"] = write_block_geo(
        rp_dir,
        "sewer_chasm_lip",
        [
            {
                "name": "lip",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-8, 0, -8], [16, 16, 16], per_face_uv_box("*")),
                    make_cube(
                        [-8, 13, -11],
                        [16, 3, 3],
                        per_face_uv_box(
                            mat_all="*",
                            uv_north=(0, 0, 16, 3),
                            uv_south=(0, 0, 16, 3),
                            uv_east=(0, 0, 3, 3),
                            uv_west=(13, 0, 3, 3),
                            uv_up=(0, 0, 16, 3),
                            uv_down=(0, 3, 16, -3),
                        ),
                    ),
                ],
            }
        ],
    )

    # 5. spd:sewer_trap — 1px recessed trap trigger plate framed by stone curb
    geos["sewer_trap"] = write_block_geo(
        rp_dir,
        "sewer_trap",
        [
            {
                "name": "trap",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube(
                        [-8, 0, -8],
                        [16, 14, 16],
                        per_face_uv_box(
                            mat_all="*",
                            uv_north=(0, 2, 16, 14),
                            uv_south=(0, 2, 16, 14),
                            uv_east=(0, 2, 16, 14),
                            uv_west=(0, 2, 16, 14),
                        ),
                    ),
                    # Central 1px recessed trigger plate (`Y in [14, 15]`)
                    make_cube(
                        [-6, 14, -6],
                        [12, 1, 12],
                        per_face_uv_box(
                            mat_all="trap",
                            uv_up=(2, 2, 12, 12),
                            uv_north=(2, 1, 12, 1),
                            uv_south=(2, 14, 12, 1),
                            uv_east=(1, 2, 1, 12),
                            uv_west=(14, 2, 1, 12),
                            uv_down=(2, 14, 12, -12),
                        ),
                    ),
                    # 4 surrounding stone floor borders (`Y in [14, 16]`)
                    make_cube([-8, 14, -8], [16, 2, 2], per_face_uv_box("*", uv_up=(0, 0, 16, 2), uv_north=(0, 0, 16, 2), uv_south=(0, 0, 16, 2), uv_east=(0, 0, 2, 2), uv_west=(14, 0, 2, 2), uv_down=(0, 2, 16, -2))),
                    make_cube([-8, 14, 6], [16, 2, 2], per_face_uv_box("*", uv_up=(0, 14, 16, 2), uv_north=(0, 0, 16, 2), uv_south=(0, 0, 16, 2), uv_east=(14, 0, 2, 2), uv_west=(0, 0, 2, 2), uv_down=(0, 16, 16, -2))),
                    make_cube([-8, 14, -6], [2, 2, 12], per_face_uv_box("*", uv_up=(0, 2, 2, 12), uv_north=(0, 0, 2, 2), uv_south=(0, 0, 2, 2), uv_east=(2, 0, 12, 2), uv_west=(2, 0, 12, 2), uv_down=(0, 14, 2, -12))),
                    make_cube([6, 14, -6], [2, 2, 12], per_face_uv_box("*", uv_up=(14, 2, 2, 12), uv_north=(14, 0, 2, 2), uv_south=(14, 0, 2, 2), uv_east=(2, 0, 12, 2), uv_west=(2, 0, 12, 2), uv_down=(14, 14, 2, -12))),
                ],
            }
        ],
    )

    # 6. spd:sewer_pedestal — stepped stone altar plinth (`14x16x14`)
    geos["sewer_pedestal"] = write_block_geo(
        rp_dir,
        "sewer_pedestal",
        [
            {
                "name": "pedestal",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-7, 0, -7], [14, 4, 14], per_face_uv_box("*", uv_north=(1, 12, 14, 4), uv_south=(1, 12, 14, 4), uv_east=(1, 12, 14, 4), uv_west=(1, 12, 14, 4), uv_up=(1, 1, 14, 14), uv_down=(1, 15, 14, -14))),
                    make_cube([-5, 4, -5], [10, 8, 10], per_face_uv_box("*", uv_north=(3, 4, 10, 8), uv_south=(3, 4, 10, 8), uv_east=(3, 4, 10, 8), uv_west=(3, 4, 10, 8), uv_up=(3, 3, 10, 10), uv_down=(3, 13, 10, -10))),
                    make_cube([-7, 12, -7], [14, 4, 14], per_face_uv_box("*", mat_up="top", uv_north=(1, 0, 14, 4), uv_south=(1, 0, 14, 4), uv_east=(1, 0, 14, 4), uv_west=(1, 0, 14, 4), uv_up=(1, 1, 14, 14), uv_down=(1, 15, 14, -14))),
                ],
            }
        ],
    )

    # 7. spd:sewer_statue — plinth + sculpted torso/shoulders/head (`14x24x14`)
    geos["sewer_statue"] = write_block_geo(
        rp_dir,
        "sewer_statue",
        [
            {
                "name": "statue",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-7, 0, -7], [14, 6, 14], per_face_uv_box("*", uv_north=(1, 10, 14, 6), uv_south=(1, 10, 14, 6), uv_east=(1, 10, 14, 6), uv_west=(1, 10, 14, 6), uv_up=(1, 1, 14, 14), uv_down=(1, 15, 14, -14))),
                    make_cube([-5, 6, -4], [10, 8, 8], per_face_uv_box("body", uv_north=(3, 6, 10, 8), uv_south=(3, 6, 10, 8), uv_east=(4, 6, 8, 8), uv_west=(4, 6, 8, 8), uv_up=(3, 4, 10, 8), uv_down=(3, 12, 10, -8))),
                    make_cube([-6, 14, -4], [12, 3, 8], per_face_uv_box("body", uv_north=(2, 3, 12, 3), uv_south=(2, 3, 12, 3), uv_east=(4, 3, 8, 3), uv_west=(4, 3, 8, 3), uv_up=(2, 4, 12, 8), uv_down=(2, 12, 12, -8))),
                    make_cube([-3.5, 17, -3.5], [7, 7, 7], per_face_uv_box("body", uv_north=(4, 1, 7, 7), uv_south=(4, 1, 7, 7), uv_east=(4, 1, 7, 7), uv_west=(4, 1, 7, 7), uv_up=(4, 1, 7, 7), uv_down=(4, 8, 7, -7))),
                ],
            }
        ],
    )

    # 8. spd:sewer_bookshelf — carved wood frame + recessed book rows (`16x16x16`)
    geos["sewer_bookshelf"] = write_block_geo(
        rp_dir,
        "sewer_bookshelf",
        [
            {
                "name": "bookshelf",
                "pivot": [0, 0, 0],
                "cubes": [
                    # Recessed book core (`X in [-6, 6], Y in [2, 14], Z in [-7, 7]`)
                    make_cube([-6, 2, -7], [12, 12, 14], per_face_uv_box("*", uv_north=(2, 2, 12, 12), uv_south=(2, 2, 12, 12), uv_east=(1, 2, 14, 12), uv_west=(1, 2, 14, 12), uv_up=(2, 1, 12, 14), uv_down=(2, 15, 12, -14))),
                    # Top & bottom plank rails (`16x2x16`)
                    make_cube([-8, 0, -8], [16, 2, 16], per_face_uv_box("wood", uv_north=(0, 14, 16, 2), uv_south=(0, 14, 16, 2), uv_east=(0, 14, 16, 2), uv_west=(0, 14, 16, 2), uv_up=(0, 0, 16, 16), uv_down=(0, 16, 16, -16))),
                    make_cube([-8, 14, -8], [16, 2, 16], per_face_uv_box("wood", uv_north=(0, 0, 16, 2), uv_south=(0, 0, 16, 2), uv_east=(0, 0, 16, 2), uv_west=(0, 0, 16, 2), uv_up=(0, 0, 16, 16), uv_down=(0, 16, 16, -16))),
                    # Left & right vertical cabinet stiles
                    make_cube([-8, 2, -8], [2, 12, 16], per_face_uv_box("wood", uv_north=(0, 2, 2, 12), uv_south=(14, 2, 2, 12), uv_east=(0, 2, 16, 12), uv_west=(0, 2, 16, 12), uv_up=(0, 0, 2, 16), uv_down=(0, 16, 2, -16))),
                    make_cube([6, 2, -8], [2, 12, 16], per_face_uv_box("wood", uv_north=(14, 2, 2, 12), uv_south=(0, 2, 2, 12), uv_east=(0, 2, 16, 12), uv_west=(0, 2, 16, 12), uv_up=(14, 0, 2, 16), uv_down=(14, 16, 2, -16))),
                ],
            }
        ],
    )

    # 9. spd:sewer_barricade — heavy timber posts + 3 cross-nailed wooden planks (`16x16x16`)
    geos["sewer_barricade"] = write_block_geo(
        rp_dir,
        "sewer_barricade",
        [
            {
                "name": "barricade",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-7, 0, -5], [3, 16, 10], per_face_uv_box("*", uv_north=(1, 0, 3, 16), uv_south=(1, 0, 3, 16), uv_east=(3, 0, 10, 16), uv_west=(3, 0, 10, 16), uv_up=(1, 3, 3, 10), uv_down=(1, 13, 3, -10))),
                    make_cube([4, 0, -5], [3, 16, 10], per_face_uv_box("*", uv_north=(12, 0, 3, 16), uv_south=(12, 0, 3, 16), uv_east=(3, 0, 10, 16), uv_west=(3, 0, 10, 16), uv_up=(12, 3, 3, 10), uv_down=(12, 13, 3, -10))),
                    make_cube([-8, 1, -8], [16, 4, 3], per_face_uv_box("*", uv_north=(0, 11, 16, 4), uv_south=(0, 11, 16, 4), uv_east=(0, 11, 3, 4), uv_west=(13, 11, 3, 4), uv_up=(0, 11, 16, 3), uv_down=(0, 14, 16, -3))),
                    make_cube([-8, 6, -8], [16, 4, 3], per_face_uv_box("*", uv_north=(0, 6, 16, 4), uv_south=(0, 6, 16, 4), uv_east=(0, 6, 3, 4), uv_west=(13, 6, 3, 4), uv_up=(0, 6, 16, 3), uv_down=(0, 9, 16, -3))),
                    make_cube([-8, 11, -8], [16, 4, 3], per_face_uv_box("*", uv_north=(0, 1, 16, 4), uv_south=(0, 1, 16, 4), uv_east=(0, 1, 3, 4), uv_west=(13, 1, 3, 4), uv_up=(0, 1, 16, 3), uv_down=(0, 4, 16, -3))),
                    make_cube([-8, 3, 5], [16, 4, 3], per_face_uv_box("*", uv_north=(0, 9, 16, 4), uv_south=(0, 9, 16, 4), uv_east=(0, 9, 3, 4), uv_west=(13, 9, 3, 4), uv_up=(0, 9, 16, 3), uv_down=(0, 12, 16, -3))),
                    make_cube([-8, 9, 5], [16, 4, 3], per_face_uv_box("*", uv_north=(0, 3, 16, 4), uv_south=(0, 3, 16, 4), uv_east=(0, 3, 3, 4), uv_west=(13, 3, 3, 4), uv_up=(0, 3, 16, 3), uv_down=(0, 6, 16, -3))),
                ],
            }
        ],
    )

    # 10. spd:sewer_alchemy — 4 cauldron legs + iron pot + flared rim + opaque emerald brew (`14x15x14`)
    geos["sewer_alchemy"] = write_block_geo(
        rp_dir,
        "sewer_alchemy",
        [
            {
                "name": "cauldron",
                "pivot": [0, 0, 0],
                "cubes": [
                    # 4 feet
                    make_cube([-6, 0, -6], [3, 3, 3], per_face_uv_box("*", uv_north=(1, 13, 3, 3), uv_south=(1, 13, 3, 3), uv_east=(1, 13, 3, 3), uv_west=(1, 13, 3, 3), uv_up=(1, 1, 3, 3), uv_down=(1, 4, 3, -3))),
                    make_cube([3, 0, -6], [3, 3, 3], per_face_uv_box("*", uv_north=(12, 13, 3, 3), uv_south=(12, 13, 3, 3), uv_east=(12, 13, 3, 3), uv_west=(12, 13, 3, 3), uv_up=(12, 1, 3, 3), uv_down=(12, 4, 3, -3))),
                    make_cube([-6, 0, 3], [3, 3, 3], per_face_uv_box("*", uv_north=(1, 13, 3, 3), uv_south=(1, 13, 3, 3), uv_east=(1, 13, 3, 3), uv_west=(1, 13, 3, 3), uv_up=(1, 12, 3, 3), uv_down=(1, 15, 3, -3))),
                    make_cube([3, 0, 3], [3, 3, 3], per_face_uv_box("*", uv_north=(12, 13, 3, 3), uv_south=(12, 13, 3, 3), uv_east=(12, 13, 3, 3), uv_west=(12, 13, 3, 3), uv_up=(12, 12, 3, 3), uv_down=(12, 15, 3, -3))),
                    # Main cauldron pot
                    make_cube([-6, 3, -6], [12, 9, 12], per_face_uv_box("*", uv_north=(2, 4, 12, 9), uv_south=(2, 4, 12, 9), uv_east=(2, 4, 12, 9), uv_west=(2, 4, 12, 9), uv_up=(2, 2, 12, 12), uv_down=(2, 14, 12, -12))),
                    # Flared cauldron rim + emerald bubbling brew top
                    make_cube([-7, 12, -7], [14, 3, 14], per_face_uv_box("*", mat_up="brew", uv_north=(1, 1, 14, 3), uv_south=(1, 1, 14, 3), uv_east=(1, 1, 14, 3), uv_west=(1, 1, 14, 3), uv_up=(1, 1, 14, 14), uv_down=(1, 15, 14, -14))),
                ],
            }
        ],
    )

    # 11. spd:sewer_well — 4 stone curb walls + basin floor + `water_surface` bone (`spd:active == 1`)
    geos["sewer_well"] = write_block_geo(
        rp_dir,
        "sewer_well",
        [
            {
                "name": "well_curb",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-8, 0, -8], [16, 4, 16], per_face_uv_box("*", uv_north=(0, 12, 16, 4), uv_south=(0, 12, 16, 4), uv_east=(0, 12, 16, 4), uv_west=(0, 12, 16, 4), uv_up=(0, 0, 16, 16), uv_down=(0, 16, 16, -16))),
                    make_cube([-8, 4, -8], [16, 8, 3], per_face_uv_box("*", uv_north=(0, 4, 16, 8), uv_south=(0, 4, 16, 8), uv_east=(0, 4, 3, 8), uv_west=(13, 4, 3, 8), uv_up=(0, 0, 16, 3), uv_down=(0, 3, 16, -3))),
                    make_cube([-8, 4, 5], [16, 8, 3], per_face_uv_box("*", uv_north=(0, 4, 16, 8), uv_south=(0, 4, 16, 8), uv_east=(13, 4, 3, 8), uv_west=(0, 4, 3, 8), uv_up=(0, 13, 16, 3), uv_down=(0, 16, 16, -3))),
                    make_cube([-8, 4, -5], [3, 8, 10], per_face_uv_box("*", uv_north=(0, 4, 3, 8), uv_south=(0, 4, 3, 8), uv_east=(3, 4, 10, 8), uv_west=(3, 4, 10, 8), uv_up=(0, 3, 3, 10), uv_down=(0, 13, 3, -10))),
                    make_cube([5, 4, -5], [3, 8, 10], per_face_uv_box("*", uv_north=(13, 4, 3, 8), uv_south=(13, 4, 3, 8), uv_east=(3, 4, 10, 8), uv_west=(3, 4, 10, 8), uv_up=(13, 3, 3, 10), uv_down=(13, 13, 3, -10))),
                ],
            },
            {
                "name": "water_surface",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube(
                        [-5, 4, -5],
                        [10, 6, 10],
                        per_face_uv_box(
                            mat_all="well_water",
                            uv_north=(3, 6, 10, 6),
                            uv_south=(3, 6, 10, 6),
                            uv_east=(3, 6, 10, 6),
                            uv_west=(3, 6, 10, 6),
                            uv_up=(3, 3, 10, 10),
                            uv_down=(3, 13, 10, -10),
                        ),
                    )
                ],
            },
        ],
    )

    # 12. spd:door_frame — stone doorway jamb_left / jamb_right / lintel controlled via bone_visibility
    geos["door_frame"] = write_block_geo(
        rp_dir,
        "door_frame",
        [
            {
                "name": "jamb_left",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-8, 0, -8], [3, 16, 16], per_face_uv_box("*", uv_north=(0, 0, 3, 16), uv_south=(13, 0, 3, 16), uv_east=(0, 0, 16, 16), uv_west=(0, 0, 16, 16), uv_up=(0, 0, 3, 16), uv_down=(0, 16, 3, -16)))
                ],
            },
            {
                "name": "jamb_right",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([5, 0, -8], [3, 16, 16], per_face_uv_box("*", uv_north=(13, 0, 3, 16), uv_south=(0, 0, 3, 16), uv_east=(0, 0, 16, 16), uv_west=(0, 0, 16, 16), uv_up=(13, 0, 3, 16), uv_down=(13, 16, 3, -16)))
                ],
            },
            {
                "name": "lintel",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-8, 8, -8], [16, 8, 16], per_face_uv_box("*", uv_north=(0, 0, 16, 8), uv_south=(0, 0, 16, 8), uv_east=(0, 0, 16, 8), uv_west=(0, 0, 16, 8), uv_up=(0, 0, 16, 16), uv_down=(0, 16, 16, -16)))
                ],
            },
        ],
    )

    # 13. spd:stairs_down — 3D Recessed 4-Step Descending Staircase (`16x20x16`) + `locked_grate`
    geos["stairs_down"] = write_block_geo(
        rp_dir,
        "stairs_down",
        [
            {
                "name": "steps",
                "pivot": [0, 0, 0],
                "cubes": [
                    # 4 descending stone treads (front +Z -> deep back -Z)
                    make_cube([-8, 0, 4], [16, 13, 4], per_face_uv_box("riser", mat_up="tread", uv_north=(0, 3, 16, 13), uv_south=(0, 3, 16, 13), uv_east=(12, 3, 4, 13), uv_west=(0, 3, 4, 13), uv_up=(0, 12, 16, 4), uv_down=(0, 16, 16, -4))),
                    make_cube([-8, 0, 0], [16, 10, 4], per_face_uv_box("riser", mat_up="tread", uv_north=(0, 6, 16, 10), uv_south=(0, 6, 16, 10), uv_east=(8, 6, 4, 10), uv_west=(4, 6, 4, 10), uv_up=(0, 8, 16, 4), uv_down=(0, 12, 16, -4))),
                    make_cube([-8, 0, -4], [16, 7, 4], per_face_uv_box("riser", mat_up="tread", uv_north=(0, 9, 16, 7), uv_south=(0, 9, 16, 7), uv_east=(4, 9, 4, 7), uv_west=(8, 9, 4, 7), uv_up=(0, 4, 16, 4), uv_down=(0, 8, 16, -4))),
                    make_cube([-8, 0, -8], [16, 4, 4], per_face_uv_box("riser", mat_up="tread", uv_north=(0, 12, 16, 4), uv_south=(0, 12, 16, 4), uv_east=(0, 12, 4, 4), uv_west=(12, 12, 4, 4), uv_up=(0, 0, 16, 4), uv_down=(0, 4, 16, -4))),
                ],
            },
            {
                "name": "curb_left",
                "pivot": [0, 0, 0],
                "cubes": [
                    # Solid stepped curb sitting flush on every descending tread (zero air gaps or step overlap)
                    make_cube([-8, 13, 4], [2, 7, 4], per_face_uv_box("*", uv_north=(0, 0, 2, 7), uv_south=(14, 0, 2, 7), uv_east=(12, 0, 4, 7), uv_west=(0, 0, 4, 7), uv_up=(0, 12, 2, 4), uv_down=(0, 16, 2, -4))),
                    make_cube([-8, 10, 0], [2, 10, 4], per_face_uv_box("*", uv_north=(0, 0, 2, 10), uv_south=(14, 0, 2, 10), uv_east=(8, 0, 4, 10), uv_west=(4, 0, 4, 10), uv_up=(0, 8, 2, 4), uv_down=(0, 12, 2, -4))),
                    make_cube([-8, 7, -4], [2, 13, 4], per_face_uv_box("*", uv_north=(0, 0, 2, 13), uv_south=(14, 0, 2, 13), uv_east=(4, 0, 4, 13), uv_west=(8, 0, 4, 13), uv_up=(0, 4, 2, 4), uv_down=(0, 8, 2, -4))),
                    make_cube([-8, 4, -6], [2, 16, 2], per_face_uv_box("*", uv_north=(0, 0, 2, 16), uv_south=(14, 0, 2, 16), uv_east=(2, 0, 2, 16), uv_west=(12, 0, 2, 16), uv_up=(0, 2, 2, 2), uv_down=(0, 4, 2, -2))),
                ],
            },
            {
                "name": "curb_right",
                "pivot": [0, 0, 0],
                "cubes": [
                    # Solid stepped curb sitting flush on every descending tread (zero air gaps or step overlap)
                    make_cube([6, 13, 4], [2, 7, 4], per_face_uv_box("*", uv_north=(14, 0, 2, 7), uv_south=(0, 0, 2, 7), uv_east=(0, 0, 4, 7), uv_west=(12, 0, 4, 7), uv_up=(14, 12, 2, 4), uv_down=(14, 16, 2, -4))),
                    make_cube([6, 10, 0], [2, 10, 4], per_face_uv_box("*", uv_north=(14, 0, 2, 10), uv_south=(0, 0, 2, 10), uv_east=(4, 0, 4, 10), uv_west=(8, 0, 4, 10), uv_up=(14, 8, 2, 4), uv_down=(14, 12, 2, -4))),
                    make_cube([6, 7, -4], [2, 13, 4], per_face_uv_box("*", uv_north=(14, 0, 2, 13), uv_south=(0, 0, 2, 13), uv_east=(8, 0, 4, 13), uv_west=(4, 0, 4, 13), uv_up=(14, 4, 2, 4), uv_down=(14, 8, 2, -4))),
                    make_cube([6, 4, -6], [2, 16, 2], per_face_uv_box("*", uv_north=(14, 0, 2, 16), uv_south=(0, 0, 2, 16), uv_east=(12, 0, 2, 16), uv_west=(2, 0, 2, 16), uv_up=(14, 2, 2, 2), uv_down=(14, 4, 2, -2))),
                ],
            },
            {
                "name": "curb_back",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-8, 4, -8], [16, 16, 2], per_face_uv_box("*", uv_north=(0, 0, 16, 16), uv_south=(0, 0, 16, 16), uv_east=(0, 0, 2, 16), uv_west=(14, 0, 2, 16), uv_up=(0, 0, 16, 2), uv_down=(0, 2, 16, -2)))
                ],
            },
            {
                "name": "locked_grate",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-6, 15, -5], [12, 1, 2], per_face_uv_box("grate", uv_north=(2, 3, 12, 1), uv_south=(2, 3, 12, 1), uv_east=(2, 3, 2, 1), uv_west=(2, 3, 2, 1), uv_up=(2, 3, 12, 2), uv_down=(2, 5, 12, -2))),
                    make_cube([-6, 15, -1], [12, 1, 2], per_face_uv_box("grate", uv_north=(2, 7, 12, 1), uv_south=(2, 7, 12, 1), uv_east=(2, 7, 2, 1), uv_west=(2, 7, 2, 1), uv_up=(2, 7, 12, 2), uv_down=(2, 9, 12, -2))),
                    make_cube([-6, 15, 3], [12, 1, 2], per_face_uv_box("grate", uv_north=(2, 11, 12, 1), uv_south=(2, 11, 12, 1), uv_east=(2, 11, 2, 1), uv_west=(2, 11, 2, 1), uv_up=(2, 11, 12, 2), uv_down=(2, 13, 12, -2))),
                    make_cube([-1, 14, -6], [2, 1, 12], per_face_uv_box("grate", uv_north=(7, 7, 2, 1), uv_south=(7, 7, 2, 1), uv_east=(2, 7, 12, 1), uv_west=(2, 7, 12, 1), uv_up=(7, 2, 2, 12), uv_down=(7, 14, 2, -12))),
                ],
            },
        ],
    )

    # 14. spd:stairs_up — 3D Vaulted 4-Step Ascending Staircase (`16x28x16`)
    # Front approach (`variant == 3`) renders ONLY a sleek 1px carved entrance threshold so the hero
    # standing at tile center `(x+1, 100, z+1)` has a 100% unobstructed view into the Sewers room,
    # while rear blocks (`variant == 1, 2`) display the vaulted ascending staircase cleanly behind!
    geos["stairs_up"] = write_block_geo(
        rp_dir,
        "stairs_up",
        [
            {
                "name": "threshold",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-8, 0, -8], [16, 1, 16], per_face_uv_box("riser", mat_up="tread", uv_north=(0, 15, 16, 1), uv_south=(0, 15, 16, 1), uv_east=(0, 15, 16, 1), uv_west=(0, 15, 16, 1), uv_up=(0, 0, 16, 16), uv_down=(0, 16, 16, -16))),
                ],
            },
            {
                "name": "steps",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-8, 0, -1], [16, 4, 3], per_face_uv_box("riser", mat_up="tread", uv_north=(0, 12, 16, 4), uv_south=(0, 12, 16, 4), uv_east=(12, 12, 3, 4), uv_west=(0, 12, 3, 4), uv_up=(0, 12, 16, 3), uv_down=(0, 15, 16, -3))),
                    make_cube([-8, 0, -4], [16, 8, 3], per_face_uv_box("riser", mat_up="tread", uv_north=(0, 8, 16, 8), uv_south=(0, 8, 16, 8), uv_east=(8, 8, 3, 8), uv_west=(4, 8, 3, 8), uv_up=(0, 8, 16, 3), uv_down=(0, 11, 16, -3))),
                    make_cube([-8, 0, -6], [16, 12, 2], per_face_uv_box("riser", mat_up="tread", uv_north=(0, 4, 16, 12), uv_south=(0, 4, 16, 12), uv_east=(4, 4, 2, 12), uv_west=(8, 4, 2, 12), uv_up=(0, 4, 16, 2), uv_down=(0, 6, 16, -2))),
                    make_cube([-8, 0, -8], [16, 16, 2], per_face_uv_box("riser", mat_up="tread", uv_north=(0, 0, 16, 16), uv_south=(0, 0, 16, 16), uv_east=(0, 0, 2, 16), uv_west=(12, 0, 2, 16), uv_up=(0, 0, 16, 2), uv_down=(0, 2, 16, -2))),
                ],
            },
            {
                "name": "arch_left",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-8, 16, -8], [3, 8, 7], per_face_uv_box("*", uv_north=(0, 0, 3, 8), uv_south=(13, 0, 3, 8), uv_east=(0, 0, 7, 8), uv_west=(4, 0, 7, 8), uv_up=(0, 0, 3, 7), uv_down=(0, 7, 3, -7))),
                    make_cube([-8, 12, -6], [3, 4, 5], per_face_uv_box("*", uv_north=(0, 8, 3, 4), uv_south=(13, 8, 3, 4), uv_east=(4, 8, 5, 4), uv_west=(4, 8, 5, 4), uv_up=(0, 4, 3, 5), uv_down=(0, 9, 3, -5))),
                ],
            },
            {
                "name": "arch_right",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([5, 16, -8], [3, 8, 7], per_face_uv_box("*", uv_north=(13, 0, 3, 8), uv_south=(0, 0, 3, 8), uv_east=(4, 0, 7, 8), uv_west=(0, 0, 7, 8), uv_up=(13, 0, 3, 7), uv_down=(13, 7, 3, -7))),
                    make_cube([5, 12, -6], [3, 4, 5], per_face_uv_box("*", uv_north=(13, 8, 3, 4), uv_south=(0, 8, 3, 4), uv_east=(4, 8, 5, 4), uv_west=(4, 8, 5, 4), uv_up=(13, 4, 3, 5), uv_down=(13, 9, 3, -5))),
                ],
            },
            {
                "name": "arch_vault",
                "pivot": [0, 0, 0],
                "cubes": [
                    make_cube([-8, 24, -8], [16, 4, 7], per_face_uv_box("*", uv_north=(0, 0, 16, 4), uv_south=(0, 0, 16, 4), uv_east=(0, 0, 7, 4), uv_west=(4, 0, 7, 4), uv_up=(0, 0, 16, 7), uv_down=(0, 7, 16, -7))),
                    make_cube([-5, 16, -8], [10, 8, 2], per_face_uv_box("alcove", uv_north=(3, 4, 10, 8), uv_south=(3, 4, 10, 8), uv_east=(0, 4, 2, 8), uv_west=(14, 4, 2, 8), uv_up=(3, 0, 10, 2), uv_down=(3, 2, 10, -2))),
                ],
            },
        ],
    )

    return geos


def mat_inst(
    texture: str,
    render_method: str,
    ao: float,
    face_dimming: bool,
) -> dict[str, Any]:
    return {
        "ambient_occlusion": float(ao),
        "face_dimming": face_dimming,
        "render_method": render_method,
        "texture": texture,
    }


def cardinal_rotation_permutations() -> list[dict[str, Any]]:
    return [
        {
            "condition": "q.block_state('minecraft:cardinal_direction') == 'south'",
            "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}},
        },
        {
            "condition": "q.block_state('minecraft:cardinal_direction') == 'west'",
            "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}},
        },
        {
            "condition": "q.block_state('minecraft:cardinal_direction') == 'east'",
            "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}},
        },
    ]


def stairs_rotation_permutations() -> list[dict[str, Any]]:
    """Rotations for geometries authored with open approach facing +Z (south) at 0 deg."""
    return [
        {
            "condition": "q.block_state('minecraft:cardinal_direction') == 'north'",
            "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}},
        },
        {
            "condition": "q.block_state('minecraft:cardinal_direction') == 'east'",
            "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}},
        },
        {
            "condition": "q.block_state('minecraft:cardinal_direction') == 'west'",
            "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}},
        },
    ]


def cardinal_trait() -> dict[str, Any]:
    return {
        "minecraft:placement_direction": {
            "enabled_states": ["minecraft:cardinal_direction"],
            "y_rotation_offset": 180,
        }
    }


def make_bp_block(
    identifier: str,
    geometry: str | dict[str, Any],
    material_instances: dict[str, Any],
    collision_box: bool | dict[str, list[float]] | list[dict[str, list[float]]],
    selection_box: bool | dict[str, list[float]],
    tags: list[str],
    map_color: str,
    light_emission: int = 0,
    light_dampening: int = 15,
    states: dict[str, Any] | None = None,
    traits: dict[str, Any] | None = None,
    permutations: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    desc: dict[str, Any] = {
        "identifier": identifier,
        "menu_category": {
            "category": "construction",
            "is_hidden_in_commands": False,
        },
    }
    if states:
        desc["states"] = states
    if traits:
        desc["traits"] = traits

    components: dict[str, Any] = {
        "minecraft:collision_box": collision_box,
        "minecraft:destructible_by_explosion": False,
        "minecraft:destructible_by_mining": False,
        "minecraft:flammable": False,
        "minecraft:friction": 0.4,
        "minecraft:geometry": geometry,
        "minecraft:light_dampening": light_dampening,
        "minecraft:light_emission": light_emission,
        "minecraft:map_color": map_color,
        "minecraft:material_instances": material_instances,
        "minecraft:redstone_conductivity": {"redstone_conductor": False},
        "minecraft:selection_box": selection_box,
        "minecraft:sound": {"sound": "spd_silent"},
        "minecraft:tags": tags,
    }

    block_body: dict[str, Any] = {
        "description": desc,
        "components": components,
    }
    if permutations:
        block_body["permutations"] = permutations

    return {
        "format_version": "1.26.60",
        "minecraft:block": block_body,
    }


def range_state(min_v: int, max_v: int) -> dict[str, Any]:
    """Mojang 1.26.60 States.json compliant integer/flag range state."""
    return {"values": {"min": min_v, "max": max_v}}


def vis_material_permutations(
    mat_fn: Any,
    extra_cond: str = "",
    force_no_ao: bool = False,
    emit_light: bool = True,
) -> list[dict[str, Any]]:
    perms: list[dict[str, Any]] = []
    light_table = VIS_LIGHT_EMISSION_FLOOR if emit_light else VIS_LIGHT_EMISSION_WALL
    for vis in (0, 1, 2):
        cond = f"q.block_state('spd:vis') == {vis}"
        if extra_cond:
            cond = f"{cond} && {extra_cond}"
        ao = 0.0 if force_no_ao else VIS_AO[vis]
        dim = False if force_no_ao else VIS_FACE_DIMMING[vis]
        perms.append(
            {
                "condition": cond,
                "components": {
                    "minecraft:light_emission": light_table[vis],
                    "minecraft:material_instances": mat_fn(vis, ao, dim),
                },
            }
        )
    return perms


def generate_all_blocks(
    assets_dir: Path,
    bp_dir: Path,
    rp_dir: Path,
) -> dict[str, Any]:
    tiles_sewers = load_rgba(assets_dir / "environment" / "tiles_sewers.png")
    terrain_features = load_rgba(assets_dir / "environment" / "terrain_features.png")
    water0 = load_rgba(assets_dir / "environment" / "water0.png")

    tex_reg = TextureRegistry(rp_dir)
    geos = build_all_custom_geometries(rp_dir)

    # --- Slice & bake all upstream Sewers textures ---
    # Pure matte black void (CHASM (8,1) & WALL_INTERNAL (0,9))
    t_void = tex_reg.register_single("spd_void_black", crop_tile(tiles_sewers, 8, 1))
    t_ceil = tex_reg.register_single("spd_ceiling_void", crop_tile(tiles_sewers, 0, 9))

    # Sewer Floor variants: 0=FLOOR(0,0), 1=FLOOR_DECO(1,0), 2=FLOOR_SP(4,0), 3=EMBERS(3,0)
    tile_floor_base = crop_tile(tiles_sewers, 0, 0)
    t_floor = [
        tex_reg.register_vis_trio("spd_sewer_floor_v0", tile_floor_base),
        tex_reg.register_vis_trio("spd_sewer_floor_v1", crop_tile(tiles_sewers, 1, 0)),
        tex_reg.register_vis_trio("spd_sewer_floor_v2", crop_tile(tiles_sewers, 4, 0)),
        tex_reg.register_vis_trio("spd_sewer_floor_v3", crop_tile(tiles_sewers, 3, 0)),
    ]

    # Sewer Wall: FLAT_WALL(0,3) & FLAT_WALL_ALT(4,3) (seamless 4-course brick!)
    t_wall = [
        tex_reg.register_vis_trio("spd_sewer_wall_v0", crop_tile(tiles_sewers, 0, 3)),
        tex_reg.register_vis_trio("spd_sewer_wall_v1", crop_tile(tiles_sewers, 4, 3)),
    ]

    # Sewer Wall Deco: FLAT_WALL_DECO(1,3) & FLAT_WALL_DECO_ALT(5,3)
    t_wall_deco = [
        tex_reg.register_vis_trio("spd_sewer_wall_deco_v0", crop_tile(tiles_sewers, 1, 3)),
        tex_reg.register_vis_trio("spd_sewer_wall_deco_v1", crop_tile(tiles_sewers, 5, 3)),
    ]

    # Sewer Water flipbooks (16x256 RGBA seamless scroll from water0.png!)
    t_water = tex_reg.register_water_flipbooks(water0)

    # High Grass & Furrowed Grass alpha cutouts from terrain_features.png (TF[128..131])!
    t_high_grass = [
        tex_reg.register_vis_trio(
            "spd_sewer_high_grass_v0", crop_tile(terrain_features, 0, 8), preserve_alpha=False
        ),
        tex_reg.register_vis_trio(
            "spd_sewer_high_grass_v1", crop_tile(terrain_features, 1, 8), preserve_alpha=False
        ),
    ]
    t_furrowed_grass = [
        tex_reg.register_vis_trio(
            "spd_sewer_furrowed_grass_v0", crop_tile(terrain_features, 2, 8), preserve_alpha=False
        ),
        tex_reg.register_vis_trio(
            "spd_sewer_furrowed_grass_v1", crop_tile(terrain_features, 3, 8), preserve_alpha=False
        ),
    ]

    # Short trampled grass floor: GRASS(2,0) & GRASS_ALT(8,0)
    t_grass = [
        tex_reg.register_vis_trio("spd_sewer_grass_v0", crop_tile(tiles_sewers, 2, 0)),
        tex_reg.register_vis_trio("spd_sewer_grass_v1", crop_tile(tiles_sewers, 8, 0)),
    ]

    # Chasm Lip variants: CHASM_WALL(11,1), CHASM_FLOOR(9,1), CHASM_FLOOR_SP(10,1), CHASM_WATER(12,1) over black
    t_chasm = [
        tex_reg.register_vis_trio("spd_sewer_chasm_v0", crop_tile(tiles_sewers, 11, 1)),
        tex_reg.register_vis_trio("spd_sewer_chasm_v1", crop_tile(tiles_sewers, 9, 1)),
        tex_reg.register_vis_trio("spd_sewer_chasm_v2", crop_tile(tiles_sewers, 10, 1)),
        tex_reg.register_vis_trio(
            "spd_sewer_chasm_v3",
            composite_over_color(crop_tile(tiles_sewers, 12, 1), (0, 0, 0, 255)),
        ),
    ]

    # Sewer Traps: composite active shapes 0..6 + spent col=8 BLACK glyph onto FLOOR(0,0)
    trap_shape_colors = (3, 1, 0, 6, 4, 5, 2)  # green, orange, red, white, teal, violet, yellow
    t_trap_active: list[dict[int, str]] = []
    for shape_idx, color_col in enumerate(trap_shape_colors):
        glyph = crop_tile(terrain_features, color_col, shape_idx)
        comp = Image.alpha_composite(tile_floor_base.copy(), glyph)
        t_trap_active.append(
            tex_reg.register_vis_trio(f"spd_sewer_trap_a{shape_idx}", comp)
        )
    spent_glyph = crop_tile(terrain_features, 8, 0)  # Trap.BLACK
    t_trap_spent = tex_reg.register_vis_trio(
        "spd_sewer_trap_spent", Image.alpha_composite(tile_floor_base.copy(), spent_glyph)
    )

    # Pedestal: PEDESTAL(4,1)
    t_pedestal = tex_reg.register_vis_trio(
        "spd_sewer_pedestal", crop_tile(tiles_sewers, 4, 1)
    )

    # Statue: FLAT_STATUE(8,4) & FLAT_STATUE_SP(9,4)
    t_statue = [
        tex_reg.register_vis_trio("spd_sewer_statue_v0", crop_tile(tiles_sewers, 8, 4)),
        tex_reg.register_vis_trio("spd_sewer_statue_v1", crop_tile(tiles_sewers, 9, 4)),
    ]

    # Bookshelf: FLAT_BOOKSHELF(2,3) & FLAT_BOOKSHELF_ALT(6,3)
    t_bookshelf = [
        tex_reg.register_vis_trio("spd_sewer_bookshelf_v0", crop_tile(tiles_sewers, 2, 3)),
        tex_reg.register_vis_trio("spd_sewer_bookshelf_v1", crop_tile(tiles_sewers, 6, 3)),
    ]

    # Barricade: FLAT_BARRICADE(1,4)
    t_barricade = tex_reg.register_vis_trio(
        "spd_sewer_barricade", crop_tile(tiles_sewers, 1, 4)
    )

    # Alchemy Pot: FLAT_ALCHEMY_POT(0,4) has 34 transparent center pixels -> composite over emerald brew!
    alchemy_src = crop_tile(tiles_sewers, 0, 4)
    brew_bg = Image.new("RGBA", (16, 16), (26, 96, 70, 255))
    water_mini = water0.crop((0, 0, 16, 16))
    bpx = brew_bg.load()
    wpx = water_mini.load()
    for y in range(16):
        for x in range(16):
            wr, wg, wb, _ = wpx[x, y]
            bpx[x, y] = (
                max(0, min(255, int(round(wr * 0.45)))),
                max(0, min(255, int(round(wg * 1.15)))),
                max(0, min(255, int(round(wb * 0.85)))),
                255,
            )
    alchemy_comp = Image.alpha_composite(brew_bg, alchemy_src)
    t_alchemy = tex_reg.register_vis_trio("spd_sewer_alchemy", alchemy_comp)

    # Well: WELL(2,1) has 50 semi-transparent center pixels -> composite over cyan-teal water!
    well_active_comp = composite_over_color(
        crop_tile(tiles_sewers, 2, 1), (44, 168, 182, 255)
    )
    t_well_active = tex_reg.register_vis_trio("spd_sewer_well_active", well_active_comp)
    t_well_empty = tex_reg.register_vis_trio(
        "spd_sewer_well_empty", crop_tile(tiles_sewers, 3, 1)
    )

    # Door frame: FLAT_WALL(0,3) + RAISED_WALL_DOOR(8,5)
    t_door_frame = tex_reg.register_vis_trio(
        "spd_door_frame", crop_tile(tiles_sewers, 8, 5)
    )

    # Stairs Down & Up: EXIT(1,1), LOCKED_EXIT(13,3), ENTRANCE(0,1)
    t_stairs_exit = tex_reg.register_vis_trio(
        "spd_stairs_exit", crop_tile(tiles_sewers, 1, 1)
    )
    t_stairs_locked = tex_reg.register_vis_trio(
        "spd_stairs_locked", crop_tile(tiles_sewers, 13, 3)
    )
    t_stairs_entrance = tex_reg.register_vis_trio(
        "spd_stairs_entrance", crop_tile(tiles_sewers, 0, 1)
    )

    full_box = True
    full_sel = {"origin": [-8, 0, -8], "size": [16, 16, 16]}

    blocks_to_write: list[tuple[str, dict[str, Any]]] = []

    # 1. spd:void_black
    blocks_to_write.append(
        (
            "void_black",
            make_bp_block(
                identifier="spd:void_black",
                geometry="minecraft:geometry.full_block",
                material_instances={"*": mat_inst(t_void, "opaque", 0.0, False)},
                collision_box=full_box,
                selection_box=False,
                tags=["spd:void", "spd:silent"],
                map_color="#000000",
                light_emission=0,
                light_dampening=15,
            ),
        )
    )

    # 2. spd:ceiling_void
    blocks_to_write.append(
        (
            "ceiling_void",
            make_bp_block(
                identifier="spd:ceiling_void",
                geometry="minecraft:geometry.full_block",
                material_instances={"*": mat_inst(t_ceil, "opaque", 0.0, False)},
                collision_box=full_box,
                selection_box=False,
                tags=["spd:void", "spd:wall", "spd:silent"],
                map_color="#000000",
                light_emission=0,
                light_dampening=15,
            ),
        )
    )

    # 3. spd:sewer_floor (spd:vis 0..2, spd:variant 0..3)
    floor_perms: list[dict[str, Any]] = []
    for v_idx in range(4):
        floor_perms.extend(
            vis_material_permutations(
                lambda vis, ao, dim, vi=v_idx: {
                    "*": mat_inst(t_floor[vi][vis], "opaque", ao, dim)
                },
                extra_cond=f"q.block_state('spd:variant') == {v_idx}",
            )
        )
    blocks_to_write.append(
        (
            "sewer_floor",
            make_bp_block(
                identifier="spd:sewer_floor",
                geometry="minecraft:geometry.full_block",
                material_instances={"*": mat_inst(t_floor[0][0], "opaque", 0.0, False)},
                collision_box=full_box,
                selection_box=full_sel,
                tags=["spd:floor", "spd:silent"],
                map_color="#5a655e",
                states={"spd:vis": range_state(0, 2), "spd:variant": range_state(0, 3)},
                permutations=floor_perms,
            ),
        )
    )

    # 4. spd:sewer_wall (spd:vis 0..2, spd:variant 0..1) — walls emit 0 light to prevent FOV light-bleed
    wall_perms: list[dict[str, Any]] = []
    for v_idx in range(2):
        wall_perms.extend(
            vis_material_permutations(
                lambda vis, ao, dim, vi=v_idx: {
                    "*": mat_inst(t_wall[vi][vis], "opaque", ao, dim)
                },
                extra_cond=f"q.block_state('spd:variant') == {v_idx}",
                emit_light=False,
            )
        )
    blocks_to_write.append(
        (
            "sewer_wall",
            make_bp_block(
                identifier="spd:sewer_wall",
                geometry="minecraft:geometry.full_block",
                material_instances={"*": mat_inst(t_wall[0][0], "opaque", 0.0, False)},
                collision_box=full_box,
                selection_box=full_sel,
                tags=["spd:wall", "spd:silent"],
                map_color="#49534e",
                states={"spd:vis": range_state(0, 2), "spd:variant": range_state(0, 1)},
                permutations=wall_perms,
            ),
        )
    )

    # 5. spd:sewer_wall_deco (custom 3D drain wall, spd:vis 0..2, spd:variant 0..1 + cardinal)
    wall_deco_perms: list[dict[str, Any]] = []
    for v_idx in range(2):
        wall_deco_perms.extend(
            vis_material_permutations(
                lambda vis, ao, dim, vi=v_idx: {
                    "*": mat_inst(t_wall[0][vis], "opaque", ao, dim),
                    "deco": mat_inst(t_wall_deco[vi][vis], "opaque", ao, dim),
                },
                extra_cond=f"q.block_state('spd:variant') == {v_idx}",
                emit_light=False,
            )
        )
    wall_deco_perms.extend(cardinal_rotation_permutations())
    blocks_to_write.append(
        (
            "sewer_wall_deco",
            make_bp_block(
                identifier="spd:sewer_wall_deco",
                geometry=geos["sewer_wall_deco"],
                material_instances={
                    "*": mat_inst(t_wall[0][0], "opaque", 0.0, False),
                    "deco": mat_inst(t_wall_deco[0][0], "opaque", 0.0, False),
                },
                collision_box=full_box,
                selection_box=full_sel,
                tags=["spd:wall", "spd:silent"],
                map_color="#3e4b45",
                states={"spd:vis": range_state(0, 2), "spd:variant": range_state(0, 1)},
                traits=cardinal_trait(),
                permutations=wall_deco_perms,
            ),
        )
    )

    # 6. spd:sewer_water (recessed 14px opaque flipbook water slab, zero internal stone walls)
    water_perms = vis_material_permutations(
        lambda vis, ao, dim: {
            "*": mat_inst(t_floor[0][vis], "opaque", ao, dim),
            "water": mat_inst(t_water[vis], "opaque", ao, dim),
        }
    )
    blocks_to_write.append(
        (
            "sewer_water",
            make_bp_block(
                identifier="spd:sewer_water",
                geometry=geos["sewer_water"],
                material_instances={
                    "*": mat_inst(t_floor[0][0], "opaque", 0.0, False),
                    "water": mat_inst(t_water[0], "opaque", 0.0, False),
                },
                collision_box=[box_os(0, 0, 0, 16, 14, 16)],
                selection_box={"origin": [-8, 0, -8], "size": [16, 14, 16]},
                tags=["spd:floor", "spd:liquid", "spd:silent"],
                map_color="#3d6c56",
                light_dampening=1,
                states={"spd:vis": range_state(0, 2)},
                permutations=water_perms,
            ),
        )
    )

    # 7. spd:sewer_high_grass (crossed 3D blades + spd:furrowed 0..1, spd:variant 0..1, collision_box=false!)
    hg_perms: list[dict[str, Any]] = []
    for v_idx in range(2):
        hg_perms.extend(
            vis_material_permutations(
                lambda vis, ao, dim, vi=v_idx: {
                    "*": mat_inst(t_high_grass[vi][vis], "alpha_test", 0.0, False),
                    "high": mat_inst(t_high_grass[vi][vis], "alpha_test", 0.0, False),
                    "furrowed": mat_inst(t_furrowed_grass[vi][vis], "alpha_test", 0.0, False),
                },
                extra_cond=f"q.block_state('spd:variant') == {v_idx}",
                force_no_ao=True,
                emit_light=False,
            )
        )
    blocks_to_write.append(
        (
            "sewer_high_grass",
            make_bp_block(
                identifier="spd:sewer_high_grass",
                geometry={
                    "identifier": geos["sewer_high_grass"],
                    "bone_visibility": {
                        "high_blades": "q.block_state('spd:furrowed') == 0",
                        "furrowed_blades": "q.block_state('spd:furrowed') == 1",
                    },
                },
                material_instances={
                    "*": mat_inst(t_high_grass[0][0], "alpha_test", 0.0, False),
                    "high": mat_inst(t_high_grass[0][0], "alpha_test", 0.0, False),
                    "furrowed": mat_inst(t_furrowed_grass[0][0], "alpha_test", 0.0, False),
                },
                collision_box=False,
                selection_box=full_sel,
                tags=["spd:foliage", "spd:silent"],
                map_color="#2e6b34",
                light_dampening=0,
                states={
                    "spd:vis": range_state(0, 2),
                    "spd:furrowed": range_state(0, 1),
                    "spd:variant": range_state(0, 1),
                },
                permutations=hg_perms,
            ),
        )
    )

    # 8. spd:sewer_grass (trampled short-grass floor)
    grass_perms: list[dict[str, Any]] = []
    for v_idx in range(2):
        grass_perms.extend(
            vis_material_permutations(
                lambda vis, ao, dim, vi=v_idx: {
                    "*": mat_inst(t_grass[vi][vis], "opaque", ao, dim)
                },
                extra_cond=f"q.block_state('spd:variant') == {v_idx}",
            )
        )
    blocks_to_write.append(
        (
            "sewer_grass",
            make_bp_block(
                identifier="spd:sewer_grass",
                geometry="minecraft:geometry.full_block",
                material_instances={"*": mat_inst(t_grass[0][0], "opaque", 0.0, False)},
                collision_box=full_box,
                selection_box=full_sel,
                tags=["spd:floor", "spd:foliage", "spd:silent"],
                map_color="#3c723f",
                states={"spd:vis": range_state(0, 2), "spd:variant": range_state(0, 1)},
                permutations=grass_perms,
            ),
        )
    )

    # 9. spd:sewer_chasm_lip (overhanging abyss rim, spd:vis 0..2, spd:variant 0..3 + cardinal)
    chasm_perms: list[dict[str, Any]] = []
    for v_idx in range(4):
        chasm_perms.extend(
            vis_material_permutations(
                lambda vis, ao, dim, vi=v_idx: {
                    "*": mat_inst(t_chasm[vi][vis], "opaque", ao, dim)
                },
                extra_cond=f"q.block_state('spd:variant') == {v_idx}",
                emit_light=False,
            )
        )
    chasm_perms.extend(cardinal_rotation_permutations())
    blocks_to_write.append(
        (
            "sewer_chasm_lip",
            make_bp_block(
                identifier="spd:sewer_chasm_lip",
                geometry=geos["sewer_chasm_lip"],
                material_instances={"*": mat_inst(t_chasm[0][0], "opaque", 0.0, False)},
                collision_box=full_box,
                selection_box=full_sel,
                tags=["spd:wall", "spd:silent"],
                map_color="#232826",
                states={"spd:vis": range_state(0, 2), "spd:variant": range_state(0, 3)},
                traits=cardinal_trait(),
                permutations=chasm_perms,
            ),
        )
    )

    # 10. spd:sewer_trap (recessed plate, spd:vis 0..2, spd:active 0..1, spd:variant 0..6)
    trap_perms: list[dict[str, Any]] = []
    # Active colored glyphs for shapes 0..6
    for shape_idx in range(7):
        trap_perms.extend(
            vis_material_permutations(
                lambda vis, ao, dim, si=shape_idx: {
                    "*": mat_inst(t_floor[0][vis], "opaque", ao, dim),
                    "trap": mat_inst(t_trap_active[si][vis], "opaque", ao, dim),
                },
                extra_cond=f"q.block_state('spd:active') == 1 && q.block_state('spd:variant') == {shape_idx}",
            )
        )
    # Spent/inactive black trap glyph (spd:active == 0)
    trap_perms.extend(
        vis_material_permutations(
            lambda vis, ao, dim: {
                "*": mat_inst(t_floor[0][vis], "opaque", ao, dim),
                "trap": mat_inst(t_trap_spent[vis], "opaque", ao, dim),
            },
            extra_cond="q.block_state('spd:active') == 0",
        )
    )
    blocks_to_write.append(
        (
            "sewer_trap",
            make_bp_block(
                identifier="spd:sewer_trap",
                geometry=geos["sewer_trap"],
                material_instances={
                    "*": mat_inst(t_floor[0][0], "opaque", 0.0, False),
                    "trap": mat_inst(t_trap_spent[0], "opaque", 0.0, False),
                },
                collision_box=full_box,
                selection_box=full_sel,
                tags=["spd:floor", "spd:silent"],
                map_color="#6b4f3a",
                states={
                    "spd:vis": range_state(0, 2),
                    "spd:active": range_state(0, 1),
                    "spd:variant": range_state(0, 6),
                },
                permutations=trap_perms,
            ),
        )
    )

    # 11. spd:sewer_pedestal (stepped stone dais)
    pedestal_perms = vis_material_permutations(
        lambda vis, ao, dim: {
            "*": mat_inst(t_wall[0][vis], "opaque", ao, dim),
            "top": mat_inst(t_pedestal[vis], "opaque", ao, dim),
        }
    )
    blocks_to_write.append(
        (
            "sewer_pedestal",
            make_bp_block(
                identifier="spd:sewer_pedestal",
                geometry=geos["sewer_pedestal"],
                material_instances={
                    "*": mat_inst(t_wall[0][0], "opaque", 0.0, False),
                    "top": mat_inst(t_pedestal[0], "opaque", 0.0, False),
                },
                collision_box=[box_os(1, 0, 1, 15, 16, 15)],
                selection_box={"origin": [-7, 0, -7], "size": [14, 16, 14]},
                tags=["spd:floor", "spd:silent"],
                map_color="#79827c",
                light_dampening=0,
                states={"spd:vis": range_state(0, 2)},
                permutations=pedestal_perms,
            ),
        )
    )

    # 12. spd:sewer_statue (24px tall sculpted stone statue, selection_box clamped to maxY=16!)
    statue_perms: list[dict[str, Any]] = []
    for v_idx in range(2):
        statue_perms.extend(
            vis_material_permutations(
                lambda vis, ao, dim, vi=v_idx: {
                    "*": mat_inst(t_pedestal[vis], "opaque", ao, dim),
                    "body": mat_inst(t_statue[vi][vis], "opaque", ao, dim),
                },
                extra_cond=f"q.block_state('spd:variant') == {v_idx}",
                emit_light=False,
            )
        )
    statue_perms.extend(cardinal_rotation_permutations())
    blocks_to_write.append(
        (
            "sewer_statue",
            make_bp_block(
                identifier="spd:sewer_statue",
                geometry=geos["sewer_statue"],
                material_instances={
                    "*": mat_inst(t_pedestal[0], "opaque", 0.0, False),
                    "body": mat_inst(t_statue[0][0], "opaque", 0.0, False),
                },
                collision_box=[box_os(1, 0, 1, 15, 24, 15)],
                selection_box={"origin": [-7, 0, -7], "size": [14, 16, 14]},
                tags=["spd:wall", "spd:silent"],
                map_color="#6a736e",
                light_dampening=0,
                states={"spd:vis": range_state(0, 2), "spd:variant": range_state(0, 1)},
                traits=cardinal_trait(),
                permutations=statue_perms,
            ),
        )
    )

    # 13. spd:sewer_bookshelf (recessed book rows + wood casing)
    bookshelf_perms: list[dict[str, Any]] = []
    for v_idx in range(2):
        bookshelf_perms.extend(
            vis_material_permutations(
                lambda vis, ao, dim, vi=v_idx: {
                    "*": mat_inst(t_bookshelf[vi][vis], "opaque", ao, dim),
                    "wood": mat_inst(t_floor[2][vis], "opaque", ao, dim),
                },
                extra_cond=f"q.block_state('spd:variant') == {v_idx}",
                emit_light=False,
            )
        )
    bookshelf_perms.extend(cardinal_rotation_permutations())
    blocks_to_write.append(
        (
            "sewer_bookshelf",
            make_bp_block(
                identifier="spd:sewer_bookshelf",
                geometry=geos["sewer_bookshelf"],
                material_instances={
                    "*": mat_inst(t_bookshelf[0][0], "opaque", 0.0, False),
                    "wood": mat_inst(t_floor[2][0], "opaque", 0.0, False),
                },
                collision_box=full_box,
                selection_box=full_sel,
                tags=["spd:wall", "spd:silent"],
                map_color="#6d4b31",
                states={"spd:vis": range_state(0, 2), "spd:variant": range_state(0, 1)},
                traits=cardinal_trait(),
                permutations=bookshelf_perms,
            ),
        )
    )

    # 14. spd:sewer_barricade (3D timber posts + nailed cross planks)
    barricade_perms = vis_material_permutations(
        lambda vis, ao, dim: {
            "*": mat_inst(t_barricade[vis], "opaque", ao, dim),
        },
        emit_light=False,
    )
    barricade_perms.extend(cardinal_rotation_permutations())
    blocks_to_write.append(
        (
            "sewer_barricade",
            make_bp_block(
                identifier="spd:sewer_barricade",
                geometry=geos["sewer_barricade"],
                material_instances={"*": mat_inst(t_barricade[0], "opaque", 0.0, False)},
                collision_box=full_box,
                selection_box=full_sel,
                tags=["spd:wall", "spd:silent"],
                map_color="#735032",
                states={"spd:vis": range_state(0, 2)},
                traits=cardinal_trait(),
                permutations=barricade_perms,
            ),
        )
    )

    # 15. spd:sewer_alchemy (3D iron cauldron + composited opaque emerald brew)
    alchemy_perms = vis_material_permutations(
        lambda vis, ao, dim: {
            "*": mat_inst(t_wall[0][vis], "opaque", ao, dim),
            "brew": mat_inst(t_alchemy[vis], "opaque", ao, dim),
        },
        emit_light=False,
    )
    blocks_to_write.append(
        (
            "sewer_alchemy",
            make_bp_block(
                identifier="spd:sewer_alchemy",
                geometry=geos["sewer_alchemy"],
                material_instances={
                    "*": mat_inst(t_wall[0][0], "opaque", 0.0, False),
                    "brew": mat_inst(t_alchemy[0], "opaque", 0.0, False),
                },
                collision_box=[box_os(1, 0, 1, 15, 15, 15)],
                selection_box={"origin": [-7, 0, -7], "size": [14, 15, 14]},
                tags=["spd:wall", "spd:silent"],
                map_color="#2a6d56",
                light_dampening=0,
                states={"spd:vis": range_state(0, 2)},
                permutations=alchemy_perms,
            ),
        )
    )

    # 16. spd:sewer_well (stone curb + bone_visibility water_surface on spd:active == 1)
    well_perms = vis_material_permutations(
        lambda vis, ao, dim: {
            "*": mat_inst(t_well_empty[vis], "opaque", ao, dim),
            "well_water": mat_inst(t_well_active[vis], "opaque", ao, dim),
        }
    )
    blocks_to_write.append(
        (
            "sewer_well",
            make_bp_block(
                identifier="spd:sewer_well",
                geometry={
                    "identifier": geos["sewer_well"],
                    "bone_visibility": {
                        "well_curb": True,
                        "water_surface": "q.block_state('spd:active') == 1",
                    },
                },
                material_instances={
                    "*": mat_inst(t_well_empty[0], "opaque", 0.0, False),
                    "well_water": mat_inst(t_well_active[0], "opaque", 0.0, False),
                },
                collision_box=[box_os(0, 0, 0, 16, 12, 16)],
                selection_box={"origin": [-8, 0, -8], "size": [16, 12, 16]},
                tags=["spd:floor", "spd:silent"],
                map_color="#348b99",
                light_dampening=0,
                states={"spd:vis": range_state(0, 2), "spd:active": range_state(0, 1)},
                permutations=well_perms,
            ),
        )
    )

    # 17. spd:door_frame (jamb_left / jamb_right / lintel via bone_visibility)
    door_frame_perms = vis_material_permutations(
        lambda vis, ao, dim: {
            "*": mat_inst(t_door_frame[vis], "opaque", ao, dim),
        },
        emit_light=False,
    )
    door_frame_perms.extend(
        [
            {
                "condition": "q.block_state('spd:variant') == 0",
                "components": {
                    "minecraft:collision_box": [box_os(0, 0, 0, 3, 16, 16)]
                },
            },
            {
                "condition": "q.block_state('spd:variant') == 1",
                "components": {
                    "minecraft:collision_box": [box_os(13, 0, 0, 16, 16, 16)]
                },
            },
            {
                "condition": "q.block_state('spd:variant') == 2",
                "components": {
                    "minecraft:collision_box": [box_os(0, 8, 0, 16, 16, 16)]
                },
            },
        ]
    )
    door_frame_perms.extend(cardinal_rotation_permutations())
    blocks_to_write.append(
        (
            "door_frame",
            make_bp_block(
                identifier="spd:door_frame",
                geometry={
                    "identifier": geos["door_frame"],
                    "bone_visibility": {
                        "jamb_left": "q.block_state('spd:variant') == 0",
                        "jamb_right": "q.block_state('spd:variant') == 1",
                        "lintel": "q.block_state('spd:variant') == 2",
                    },
                },
                material_instances={"*": mat_inst(t_door_frame[0], "opaque", 0.0, False)},
                collision_box=[box_os(0, 0, 0, 3, 16, 16)],
                selection_box=full_sel,
                tags=["spd:wall", "spd:silent"],
                map_color="#535c57",
                light_dampening=0,
                states={
                    "spd:vis": range_state(0, 2),
                    "spd:variant": range_state(0, 2),
                    "spd:locked": range_state(0, 1),
                },
                traits=cardinal_trait(),
                permutations=door_frame_perms,
            ),
        )
    )

    # 18. spd:stairs_down (3D Recessed 4-Step Descending Staircase + Boss locked_grate + 2x2 open front variant 3)
    stairs_down_perms = vis_material_permutations(
        lambda vis, ao, dim: {
            "*": mat_inst(t_wall[0][vis], "opaque", ao, dim),
            "riser": mat_inst(t_wall[0][vis], "opaque", ao, dim),
            "tread": mat_inst(t_stairs_exit[vis], "opaque", ao, dim),
            "grate": mat_inst(t_stairs_locked[vis], "opaque", ao, dim),
        }
    )
    stairs_down_perms.append(
        {
            "condition": "q.block_state('spd:locked') == 1",
            "components": {
                "minecraft:collision_box": True
            },
        }
    )
    stairs_down_perms.extend(stairs_rotation_permutations())
    blocks_to_write.append(
        (
            "stairs_down",
            make_bp_block(
                identifier="spd:stairs_down",
                geometry={
                    "identifier": geos["stairs_down"],
                    "bone_visibility": {
                        "steps": True,
                        "curb_left": "q.block_state('spd:variant') == 0 || q.block_state('spd:variant') == 1",
                        "curb_right": "q.block_state('spd:variant') == 0 || q.block_state('spd:variant') == 2",
                        "curb_back": "q.block_state('spd:variant') != 3",
                        "locked_grate": "q.block_state('spd:locked') == 1",
                    },
                },
                material_instances={
                    "*": mat_inst(t_wall[0][0], "opaque", 0.0, False),
                    "riser": mat_inst(t_wall[0][0], "opaque", 0.0, False),
                    "tread": mat_inst(t_stairs_exit[0], "opaque", 0.0, False),
                    "grate": mat_inst(t_stairs_locked[0], "opaque", 0.0, False),
                },
                collision_box=[
                    box_os(0, 0, 12, 16, 13, 16),
                    box_os(0, 0, 8, 16, 10, 12),
                    box_os(0, 0, 4, 16, 7, 8),
                    box_os(0, 0, 0, 16, 4, 4),
                    box_os(0, 4, 0, 16, 20, 2),
                ],
                selection_box=full_sel,
                tags=["spd:stairs", "spd:floor", "spd:silent"],
                map_color="#4c5953",
                light_dampening=0,
                states={
                    "spd:vis": range_state(0, 2),
                    "spd:variant": range_state(0, 3),
                    "spd:locked": range_state(0, 1),
                },
                traits=cardinal_trait(),
                permutations=stairs_down_perms,
            ),
        )
    )

    # 19. spd:stairs_up (3D Vaulted 4-Step Ascending Staircase + 2x2 open front variant 3)
    stairs_up_perms = vis_material_permutations(
        lambda vis, ao, dim: {
            "*": mat_inst(t_wall[0][vis], "opaque", ao, dim),
            "riser": mat_inst(t_wall[0][vis], "opaque", ao, dim),
            "tread": mat_inst(t_stairs_entrance[vis], "opaque", ao, dim),
            "alcove": mat_inst(t_floor[0][vis], "opaque", ao, dim),
        }
    )
    stairs_up_perms.extend(stairs_rotation_permutations())
    blocks_to_write.append(
        (
            "stairs_up",
            make_bp_block(
                identifier="spd:stairs_up",
                geometry={
                    "identifier": geos["stairs_up"],
                    "bone_visibility": {
                        "threshold": True,
                        "steps": "q.block_state('spd:variant') != 3",
                        "arch_left": "q.block_state('spd:variant') == 0 || q.block_state('spd:variant') == 1",
                        "arch_right": "q.block_state('spd:variant') == 0 || q.block_state('spd:variant') == 2",
                        "arch_vault": "q.block_state('spd:variant') != 3",
                    },
                },
                material_instances={
                    "*": mat_inst(t_wall[0][0], "opaque", 0.0, False),
                    "riser": mat_inst(t_wall[0][0], "opaque", 0.0, False),
                    "tread": mat_inst(t_stairs_entrance[0], "opaque", 0.0, False),
                    "alcove": mat_inst(t_floor[0][0], "opaque", 0.0, False),
                },
                collision_box=[
                    box_os(0, 0, 0, 16, 1, 16),
                ],
                selection_box=full_sel,
                tags=["spd:stairs", "spd:floor", "spd:silent"],
                map_color="#65716b",
                light_dampening=0,
                states={
                    "spd:vis": range_state(0, 2),
                    "spd:variant": range_state(0, 3),
                },
                traits=cardinal_trait(),
                permutations=stairs_up_perms,
            ),
        )
    )

    emitted_ids: list[str] = []
    emitted_block_files: set[str] = set()
    for short_name, doc in blocks_to_write:
        fname = f"{short_name}.json"
        write_json_deterministic(bp_dir / "blocks" / fname, doc)
        emitted_block_files.add(fname)
        emitted_ids.append(doc["minecraft:block"]["description"]["identifier"])

    assert tuple(emitted_ids) == ALL_19_BLOCK_IDS, (
        f"Block ID mismatch: {emitted_ids} vs {ALL_19_BLOCK_IDS}"
    )

    # Prune any stale files in owned block output directories so output is 100% clean.
    expected_geo_files = {f"spd_{name}.geo.json" for name in geos}
    expected_tex_files = {f"{key}.png" for key in tex_reg.texture_data}
    for out_dir, expected_names in (
        (bp_dir / "blocks", emitted_block_files),
        (rp_dir / "models" / "blocks", expected_geo_files),
        (rp_dir / "textures" / "blocks", expected_tex_files),
    ):
        if out_dir.is_dir():
            for existing in sorted(out_dir.iterdir()):
                if existing.is_file() and existing.name not in expected_names:
                    existing.unlink()

    # Write terrain_texture.json & flipbook_textures.json
    tex_reg.write_manifests()

    # Write packs/resource_pack/blocks.json (format_version "1.21.40", all 19 -> spd_silent)
    rp_blocks: dict[str, Any] = {"format_version": "1.21.40"}
    for bid in ALL_19_BLOCK_IDS:
        rp_blocks[bid] = {"sound": "spd_silent"}
    write_json_deterministic(rp_dir / "blocks.json", rp_blocks)

    return {
        "blocks": len(emitted_ids),
        "custom_geometries": len(geos),
        "textures": len(tex_reg.texture_data),
        "flipbooks": len(tex_reg.flipbooks),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate all 19 Bedrock 1.26.60.5 Sewers architectural blocks & 3D staircases."
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=repo_root() / ".cache" / "spd-upstream",
        help="Path to upstream SPD v4.0.3 sparse-checkout cache.",
    )
    parser.add_argument(
        "--packs-dir",
        type=Path,
        default=repo_root() / "packs",
        help="Output packs directory containing behavior_pack/ and resource_pack/.",
    )
    args = parser.parse_args(argv)

    assets_dir = ensure_upstream_cache(args.cache_dir.resolve())
    bp_dir = args.packs_dir.resolve() / "behavior_pack"
    rp_dir = args.packs_dir.resolve() / "resource_pack"

    stats = generate_all_blocks(assets_dir, bp_dir, rp_dir)
    print(
        f"[build_blocks_3d] Generated {stats['blocks']} BP blocks (1.26.60), "
        f"{stats['custom_geometries']} 3D block geometries (1.21.0), "
        f"{stats['textures']} block textures, {stats['flipbooks']} animated water flipbooks, "
        f"terrain_texture.json, flipbook_textures.json, and RP/blocks.json."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
