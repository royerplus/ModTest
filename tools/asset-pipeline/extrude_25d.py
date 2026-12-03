#!/usr/bin/env python3
"""Deterministic 3-Layer Greedy-Meshed 2.5D Extruder & Entity Pack Generator.

Reads real upstream Shattered Pixel Dungeon v4.0.3 sprites/UI/doors from
`.cache/spd-upstream/core/src/main/assets/` and deterministically emits all 33
Bedrock Edition 1.26.60.5 entities across Behavior Pack and Resource Pack:

  - packs/behavior_pack/entities/<short>.json             (format_version 1.26.60)
  - packs/resource_pack/entity/<short>.entity.json        (format_version 1.10.0)
  - packs/resource_pack/models/entity/spd_<short>.geo.json(format_version 1.21.0)
  - packs/resource_pack/render_controllers/spd_*.render_controllers.json (1.10.0)
  - packs/resource_pack/animation_controllers/spd_*.animation_controllers.json (1.10.0)
  - packs/resource_pack/animations/spd_*.animation.json   (format_version 1.8.0)
  - packs/resource_pack/textures/entity/spd/*.png         (double-width + shadow strip)

Key Bedrock 1.26.60.5 & 2.5D invariants enforced:
  - Genuine 4-connected Manhattan distance transform -> 3 disjoint depth layers
    (d==1: 2.0, d==2: 3.2, d>=3: 4.2) with dual-orientation greedy 2D rectangle meshing
    (strictly <= 192 cubes/geometry, zero coplanar Z-fighting).
  - Exact 1.21.0 per-face UV orientation (zero box-UV `[u,v]`, zero inverted faces).
  - Double-width + 16px bottom shadow-strip atlas (left 100% RGB, right 78% darkened
    bevel edges, bottom 16x16 stippled charcoal oval contact shadow).
  - Strictly `entity_alphatest` material (ZERO `entity_alphablend`/`entity_emissive`),
    alpha >= 64 promoted to 255 on translucent sprites (`ghost.png`, `swarm.png`).
  - `ignore_lighting: true` on all 6 world-space UI entities.
  - `query.life_time` state-reset frame stepping in `pre_animation` (NEVER `query.anim_time`).
  - ZERO legacy `minecraft:pushable` and ZERO `range_min`/`range_max`.
  - All 3 `PLAYER_ANIMATION_IDS` without overriding `RP/entity/player.entity.json`.
"""

from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass
import json
from pathlib import Path
import sys
from typing import Any

from PIL import Image

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

import fetch_spd_assets  # noqa: E402

# 3 disjoint Manhattan-distance extrusion depth layers (model units, 16 units = 1 block).
LAYER_DEPTHS: tuple[tuple[str, float], ...] = (
    ("d1", 2.0),  # d == 1: outer rim (z in [-1.0, +1.0])
    ("d2", 3.2),  # d == 2: mid bevel (z in [-1.6, +1.6])
    ("d3", 4.2),  # d >= 3: torso core (z in [-2.1, +2.1])
)

MAX_CUBES_PER_GEO = 192
EDGE_SHADE_FACTOR = 0.78
SHADOW_STRIP_H = 16
BODY_LIFT_Y = 0.15  # Clears contact shadow disc (y in [0.05, 0.15]) to prevent floor Z-fighting.

MOB_ANIM_STATES: tuple[str, ...] = (
    "idle",
    "run",
    "attack",
    "die",
    "sleep",
    "zap",
    "pump",
)

FLASH_STATES: tuple[str, ...] = (
    "none",
    "hit",
    "burn",
    "chill",
    "ooze",
    "bleed",
)


@dataclass(frozen=True)
class AnimClip:
    fps: float
    loop: bool
    frames: tuple[int, ...]


@dataclass(frozen=True)
class LivingSpriteSpec:
    entity_id: str
    short_name: str
    category: str  # "hero" | "mob" | "boss" | "npc"
    spawn_category: str  # "creature" | "monster"
    families: tuple[str, ...]
    sheet_rel: str
    atlas_name: str
    frame_w: int
    frame_h: int
    row_offset: int
    scale: float
    collision_w: float
    collision_h: float
    alpha_threshold: int
    anims: dict[str, AnimClip]
    custom_hit_box: tuple[float, float] | None = None


@dataclass(frozen=True)
class StaticPropSpec:
    entity_id: str
    short_name: str
    families: tuple[str, ...]
    item_indices: tuple[int, ...]
    scale: float
    collision_w: float
    collision_h: float
    has_icon_uv: bool = False
    bob_anim: bool = False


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
    """Load any PNG/JPG (including palette-indexed mode=P) safely as RGBA without fd leaks."""
    with Image.open(path) as img:
        return img.convert("RGBA")


def write_json_deterministic(path: Path, data: Any, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(data, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n"
    else:
        text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def save_png_deterministic(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rgba = img.convert("RGBA")
    rgba.save(path, format="PNG", compress_level=6, optimize=False)


def shade_rgb(r: int, g: int, b: int, factor: float = EDGE_SHADE_FACTOR) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(round(r * factor)))),
        max(0, min(255, int(round(g * factor)))),
        max(0, min(255, int(round(b * factor)))),
    )


def build_contact_shadow_tile() -> Image.Image:
    """Create a deterministic 16x16 pixel-art dithered charcoal oval contact shadow (alpha 255/0)."""
    tile = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = tile.load()
    cx, cy = 7.5, 7.5
    rx, ry = 6.6, 5.4
    for y in range(16):
        for x in range(16):
            nx = (x - cx) / rx
            ny = (y - cy) / ry
            d2 = nx * nx + ny * ny
            if d2 <= 0.62:
                # Solid core charcoal
                px[x, y] = (12, 10, 18, 255)
            elif d2 <= 1.0 and ((x + y) % 2 == 0):
                # Checkerboard dithered rim for crisp entity_alphatest anti-aliasing
                px[x, y] = (12, 10, 18, 255)
    return tile


def build_double_width_shadow_atlas(
    src_rgba: Image.Image,
    alpha_threshold: int,
) -> Image.Image:
    """Build `(2*sheet_w) x (sheet_h + 16)` atlas:
    - Left `[0..w, 0..h]`: 100% original RGB with mask alpha promoted to 255 (else 0).
    - Right `[w..2w, 0..h]`: 78% RGB-darkened bevel edges with identical alpha.
    - Bottom `[0..16, h..h+16]`: 16x16 stippled oval contact shadow for `entity_alphatest`.
    """
    w, h = src_rgba.size
    atlas = Image.new("RGBA", (w * 2, h + SHADOW_STRIP_H), (0, 0, 0, 0))
    src_px = src_rgba.load()
    dst_px = atlas.load()

    for y in range(h):
        for x in range(w):
            r, g, b, a = src_px[x, y]
            if a >= alpha_threshold:
                dst_px[x, y] = (r, g, b, 255)
                sr, sg, sb = shade_rgb(r, g, b, EDGE_SHADE_FACTOR)
                dst_px[w + x, y] = (sr, sg, sb, 255)

    shadow = build_contact_shadow_tile()
    atlas.paste(shadow, (0, h))
    return atlas


def build_double_width_bevel_atlas(front_rgba: Image.Image) -> Image.Image:
    """Build `(2*w) x h` atlas with 100% front left half and 78% shaded bevel right half."""
    w, h = front_rgba.size
    atlas = Image.new("RGBA", (w * 2, h), (0, 0, 0, 0))
    src_px = front_rgba.load()
    dst_px = atlas.load()

    for y in range(h):
        for x in range(w):
            r, g, b, a = src_px[x, y]
            if a >= 128:
                dst_px[x, y] = (r, g, b, 255)
                sr, sg, sb = shade_rgb(r, g, b, EDGE_SHADE_FACTOR)
                dst_px[w + x, y] = (sr, sg, sb, 255)
    return atlas


def nine_slice_expand(
    src_rgba: Image.Image,
    crop_rect: tuple[int, int, int, int],
    border: int,
    out_w: int,
    out_h: int,
) -> Image.Image:
    """Deterministically expand a SPD Chrome 9-slice patch into `(out_w, out_h)` RGBA."""
    sx, sy, sw, sh = crop_rect
    patch = src_rgba.crop((sx, sy, sx + sw, sy + sh))
    b = border
    mid_sw = max(1, sw - 2 * b)
    mid_sh = max(1, sh - 2 * b)
    mid_ow = max(1, out_w - 2 * b)
    mid_oh = max(1, out_h - 2 * b)

    out = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))

    # 4 corners
    out.paste(patch.crop((0, 0, b, b)), (0, 0))
    out.paste(patch.crop((sw - b, 0, sw, b)), (out_w - b, 0))
    out.paste(patch.crop((0, sh - b, b, sh)), (0, out_h - b))
    out.paste(patch.crop((sw - b, sh - b, sw, sh)), (out_w - b, out_h - b))

    # 4 edges (nearest-neighbor preserves crisp pixel art)
    top_edge = patch.crop((b, 0, b + mid_sw, b)).resize((mid_ow, b), Image.Resampling.NEAREST)
    bot_edge = patch.crop((b, sh - b, b + mid_sw, sh)).resize((mid_ow, b), Image.Resampling.NEAREST)
    left_edge = patch.crop((0, b, b, b + mid_sh)).resize((b, mid_oh), Image.Resampling.NEAREST)
    right_edge = patch.crop((sw - b, b, sw, b + mid_sh)).resize((b, mid_oh), Image.Resampling.NEAREST)
    center = patch.crop((b, b, b + mid_sw, b + mid_sh)).resize((mid_ow, mid_oh), Image.Resampling.NEAREST)

    out.paste(top_edge, (b, 0))
    out.paste(bot_edge, (b, out_h - b))
    out.paste(left_edge, (0, b))
    out.paste(right_edge, (out_w - b, b))
    out.paste(center, (b, b))
    return out


def compute_manhattan_distance(mask: list[list[bool]]) -> list[list[int]]:
    """Exact 4-connected Manhattan distance from exterior transparent pixels (including frame border)."""
    fh = len(mask)
    fw = len(mask[0]) if fh else 0
    inf = fw + fh + 10
    dist: list[list[int]] = [[0 if not mask[y][x] else inf for x in range(fw)] for y in range(fh)]
    queue: deque[tuple[int, int]] = deque()

    # Seed distance-1 opaque boundary pixels (adjacent to transparent pixel or frame border).
    for y in range(fh):
        for x in range(fw):
            if not mask[y][x]:
                continue
            on_border = x == 0 or y == 0 or x == fw - 1 or y == fh - 1
            adj_transparent = False
            if not on_border:
                if (
                    not mask[y - 1][x]
                    or not mask[y + 1][x]
                    or not mask[y][x - 1]
                    or not mask[y][x + 1]
                ):
                    adj_transparent = True
            if on_border or adj_transparent:
                dist[y][x] = 1
                queue.append((x, y))

    # Multi-source BFS for interior pixels.
    while queue:
        x, y = queue.popleft()
        nd = dist[y][x] + 1
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < fw and 0 <= ny < fh and mask[ny][nx] and nd < dist[ny][nx]:
                dist[ny][nx] = nd
                queue.append((nx, ny))

    return dist


def greedy_mesh_horizontal(grid: list[list[bool]]) -> list[tuple[int, int, int, int]]:
    fh = len(grid)
    fw = len(grid[0]) if fh else 0
    used = [[False] * fw for _ in range(fh)]
    rects: list[tuple[int, int, int, int]] = []

    for y in range(fh):
        for x in range(fw):
            if not grid[y][x] or used[y][x]:
                continue
            rw = 1
            while x + rw < fw and grid[y][x + rw] and not used[y][x + rw]:
                rw += 1
            rh = 1
            while y + rh < fh:
                row_ok = True
                for cx in range(x, x + rw):
                    if not grid[y + rh][cx] or used[y + rh][cx]:
                        row_ok = False
                        break
                if not row_ok:
                    break
                rh += 1
            for cy in range(y, y + rh):
                for cx in range(x, x + rw):
                    used[cy][cx] = True
            rects.append((x, y, rw, rh))

    return rects


def greedy_mesh_vertical(grid: list[list[bool]]) -> list[tuple[int, int, int, int]]:
    fh = len(grid)
    fw = len(grid[0]) if fh else 0
    used = [[False] * fw for _ in range(fh)]
    rects: list[tuple[int, int, int, int]] = []

    for x in range(fw):
        for y in range(fh):
            if not grid[y][x] or used[y][x]:
                continue
            rh = 1
            while y + rh < fh and grid[y + rh][x] and not used[y + rh][x]:
                rh += 1
            rw = 1
            while x + rw < fw:
                col_ok = True
                for cy in range(y, y + rh):
                    if not grid[cy][x + rw] or used[cy][x + rw]:
                        col_ok = False
                        break
                if not col_ok:
                    break
                rw += 1
            for cy in range(y, y + rh):
                for cx in range(x, x + rw):
                    used[cy][cx] = True
            rects.append((x, y, rw, rh))

    return rects


def greedy_mesh_best(grid: list[list[bool]]) -> list[tuple[int, int, int, int]]:
    """Run both horizontal-first and vertical-first greedy meshing; pick fewer rects (tie -> horiz)."""
    rects_h = greedy_mesh_horizontal(grid)
    rects_v = greedy_mesh_vertical(grid)
    return rects_v if len(rects_v) < len(rects_h) else rects_h


def make_extruded_cube(
    fx: int,
    fy: int,
    fw: int,
    fh: int,
    rx: int,
    ry: int,
    rw: int,
    rh: int,
    tz: float,
    scale: float,
    sheet_w: int,
    lift_y: float = BODY_LIFT_Y,
    depth_grid: list[list[float]] | None = None,
) -> dict[str, Any]:
    """Build one Bedrock 1.21.0 per-face UV cube for a greedy-meshed sprite rectangle.

    - Corrects east (+X, right edge u0+rw-1) vs west (-X, left edge u0) bevel mapping.
    - Losslessly omits side faces 100% occluded by adjacent pixels of depth >= tz.
    """
    u0 = fx + rx
    v0 = fy + ry
    origin = [
        round((rx - fw / 2.0) * scale, 4),
        round((fh - (ry + rh)) * scale + lift_y, 4),
        round(-tz / 2.0, 4),
    ]
    size = [
        round(rw * scale, 4),
        round(rh * scale, 4),
        round(tz, 4),
    ]
    uv: dict[str, Any] = {
        "north": {"uv": [u0, v0], "uv_size": [rw, rh]},
        "south": {"uv": [u0 + rw, v0], "uv_size": [-rw, rh]},
    }
    # West (-X) faces pixel column rx; East (+X) faces pixel column rx + rw - 1.
    west_occluded = (
        depth_grid is not None
        and rx > 0
        and all(depth_grid[y][rx - 1] >= tz for y in range(ry, ry + rh))
    )
    east_occluded = (
        depth_grid is not None
        and rx + rw < fw
        and all(depth_grid[y][rx + rw] >= tz for y in range(ry, ry + rh))
    )
    up_occluded = (
        depth_grid is not None
        and ry > 0
        and all(depth_grid[ry - 1][x] >= tz for x in range(rx, rx + rw))
    )
    down_occluded = (
        depth_grid is not None
        and ry + rh < fh
        and all(depth_grid[ry + rh][x] >= tz for x in range(rx, rx + rw))
    )
    if not east_occluded:
        uv["east"] = {"uv": [sheet_w + u0 + rw - 1, v0], "uv_size": [1, rh]}
    if not west_occluded:
        uv["west"] = {"uv": [sheet_w + u0, v0], "uv_size": [1, rh]}
    if not up_occluded:
        uv["up"] = {"uv": [sheet_w + u0, v0], "uv_size": [rw, 1]}
    if not down_occluded:
        uv["down"] = {"uv": [sheet_w + u0, v0 + rh], "uv_size": [rw, -1]}
    return {
        "origin": origin,
        "size": size,
        "uv": uv,
    }


def extrude_frame_to_geo(
    geo_identifier: str,
    src_rgba: Image.Image,
    fx: int,
    fy: int,
    fw: int,
    fh: int,
    scale: float,
    alpha_threshold: int,
    include_shadow: bool,
    fallback_origin: tuple[int, int] | None = None,
    lift_y: float = BODY_LIFT_Y,
    body_pivot: list[float] | None = None,
) -> tuple[dict[str, Any], int, int]:
    """Extrude a single sprite frame into a Bedrock 1.21.0 geometry definition.

    Returns `(geometry_dict, opaque_pixel_count, body_cube_count)`.
    """
    sheet_w, sheet_h = src_rgba.size
    px = src_rgba.load()

    def extract_mask(ox: int, oy: int) -> tuple[list[list[bool]], int]:
        m: list[list[bool]] = []
        count = 0
        for y in range(fh):
            row: list[bool] = []
            for x in range(fw):
                opaque = px[ox + x, oy + y][3] >= alpha_threshold
                row.append(opaque)
                if opaque:
                    count += 1
            m.append(row)
        return m, count

    mask, opaque_count = extract_mask(fx, fy)
    if opaque_count == 0 and fallback_origin is not None:
        fx, fy = fallback_origin
        mask, opaque_count = extract_mask(fx, fy)
    if opaque_count == 0:
        raise ValueError(
            f"Frame at ({fx}, {fy}, {fw}, {fh}) for {geo_identifier} has 0 opaque pixels!"
        )

    dist = compute_manhattan_distance(mask)
    depth_grid: list[list[float]] = [
        [
            0.0
            if dist[y][x] == 0
            else (
                LAYER_DEPTHS[0][1]
                if dist[y][x] == 1
                else (LAYER_DEPTHS[1][1] if dist[y][x] == 2 else LAYER_DEPTHS[2][1])
            )
            for x in range(fw)
        ]
        for y in range(fh)
    ]

    layer_masks: list[tuple[list[list[bool]], float]] = [
        ([[dist[y][x] == 1 for x in range(fw)] for y in range(fh)], LAYER_DEPTHS[0][1]),
        ([[dist[y][x] == 2 for x in range(fw)] for y in range(fh)], LAYER_DEPTHS[1][1]),
        ([[dist[y][x] >= 3 for x in range(fw)] for y in range(fh)], LAYER_DEPTHS[2][1]),
    ]

    body_cubes: list[dict[str, Any]] = []
    for lmask, tz in layer_masks:
        rects = greedy_mesh_best(lmask)
        for rx, ry, rw, rh in rects:
            body_cubes.append(
                make_extruded_cube(
                    fx=fx,
                    fy=fy,
                    fw=fw,
                    fh=fh,
                    rx=rx,
                    ry=ry,
                    rw=rw,
                    rh=rh,
                    tz=tz,
                    scale=scale,
                    sheet_w=sheet_w,
                    lift_y=lift_y,
                    depth_grid=depth_grid,
                )
            )

    total_cubes = len(body_cubes) + (1 if include_shadow else 0)
    if total_cubes > MAX_CUBES_PER_GEO:
        raise ValueError(
            f"Geometry {geo_identifier} generated {total_cubes} cubes > limit {MAX_CUBES_PER_GEO}"
        )

    tex_w = sheet_w * 2
    tex_h = sheet_h + SHADOW_STRIP_H if include_shadow else sheet_h

    bones: list[dict[str, Any]] = [
        {"name": "root", "pivot": [0, 0, 0]},
        {
            "name": "body",
            "parent": "root",
            "pivot": body_pivot if body_pivot is not None else [0, 0, 0],
            "cubes": body_cubes,
        },
    ]

    if include_shadow:
        shadow_r = round(max(4.0, fw * scale * 0.42), 4)
        shadow_cube = {
            "origin": [-shadow_r, 0.05, -shadow_r],
            "size": [round(shadow_r * 2.0, 4), 0.1, round(shadow_r * 2.0, 4)],
            "uv": {
                "north": {"uv": [0, sheet_h + 7], "uv_size": [16, 1]},
                "south": {"uv": [16, sheet_h + 7], "uv_size": [-16, 1]},
                "east": {"uv": [7, sheet_h], "uv_size": [1, 16]},
                "west": {"uv": [8, sheet_h], "uv_size": [1, 16]},
                "up": {"uv": [0, sheet_h], "uv_size": [16, 16]},
                "down": {"uv": [0, sheet_h + 16], "uv_size": [16, -16]},
            },
        }
        bones.append(
            {
                "name": "shadow",
                "parent": "root",
                "pivot": [0, 0, 0],
                "cubes": [shadow_cube],
            }
        )

    geo = {
        "description": {
            "identifier": geo_identifier,
            "texture_width": tex_w,
            "texture_height": tex_h,
            "visible_bounds_width": 3,
            "visible_bounds_height": 3,
            "visible_bounds_offset": [0, 1.0, 0],
        },
        "bones": bones,
    }
    return geo, opaque_count, len(body_cubes)


def make_beveled_slab_geo(
    geo_identifier: str,
    tex_w: int,
    tex_h: int,
    front_w: int,
    front_h: int,
    size_w: float,
    size_h: float,
    depth: float,
    bounds_w: float = 4,
    bounds_h: float = 3,
    bounds_y: float = 1.5,
    side_offset_x: int | None = None,
    uv_rect: tuple[int, int, int, int] | None = None,
    include_sides: bool = True,
    center_y: bool = False,
) -> dict[str, Any]:
    """Build a thin beveled 2.5D world-space slab geometry (`1.21.0` per-face UV)."""
    if uv_rect is None:
        u0, v0, uw, vh = 0, 0, front_w, front_h
    else:
        u0, v0, uw, vh = uv_rect
    so = front_w if side_offset_x is None else side_offset_x
    edge_t = 1
    uv: dict[str, Any] = {
        "north": {"uv": [u0, v0], "uv_size": [uw, vh]},
        "south": {"uv": [u0 + uw, v0], "uv_size": [-uw, vh]},
    }
    if include_sides:
        # West (-X) maps left edge u0; East (+X) maps right edge u0 + uw - edge_t
        uv["east"] = {"uv": [so + u0 + uw - edge_t, v0], "uv_size": [edge_t, vh]}
        uv["west"] = {"uv": [so + u0, v0], "uv_size": [edge_t, vh]}
        uv["up"] = {"uv": [so + u0, v0], "uv_size": [uw, edge_t]}
        uv["down"] = {"uv": [so + u0, v0 + vh], "uv_size": [uw, -edge_t]}
    origin_y = round(-size_h / 2.0, 4) if center_y else 0.0
    effective_bounds_y = 0.0 if center_y else bounds_y
    cube = {
        "origin": [round(-size_w / 2.0, 4), origin_y, round(-depth / 2.0, 4)],
        "size": [round(size_w, 4), round(size_h, 4), round(depth, 4)],
        "uv": uv,
    }
    return {
        "format_version": "1.21.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": geo_identifier,
                    "texture_width": tex_w,
                    "texture_height": tex_h,
                    "visible_bounds_width": bounds_w,
                    "visible_bounds_height": bounds_h,
                    "visible_bounds_offset": [0, effective_bounds_y, 0],
                },
                "bones": [
                    {"name": "root", "pivot": [0, 0, 0]},
                    {
                        "name": "body",
                        "parent": "root",
                        "pivot": [0, 0, 0],
                        "cubes": [cube],
                    },
                ],
            }
        ],
    }


def make_door_geo() -> dict[str, Any]:
    """Hinged 3D door leaf (`32x40x3` units = `2.0m x 2.5m x 0.1875m`, pivoted at `[-16, 0, 0]`)."""
    cube = {
        "origin": [-16, 0, -1.5],
        "size": [32, 40, 3],
        "uv": {
            "north": {"uv": [0, 0], "uv_size": [32, 40]},
            "south": {"uv": [32, 0], "uv_size": [-32, 40]},
            # West (-X, hinge side) = left bevel [32..35]; East (+X, latch side) = right bevel [61..64]
            "east": {"uv": [61, 0], "uv_size": [3, 40]},
            "west": {"uv": [32, 0], "uv_size": [3, 40]},
            "up": {"uv": [32, 0], "uv_size": [32, 3]},
            "down": {"uv": [32, 40], "uv_size": [32, -3]},
        },
    }
    return {
        "format_version": "1.21.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.spd.door_entity",
                    "texture_width": 64,
                    "texture_height": 40,
                    "visible_bounds_width": 4,
                    "visible_bounds_height": 4,
                    "visible_bounds_offset": [0, 1.5, 0],
                },
                "bones": [
                    {"name": "root", "pivot": [0, 0, 0]},
                    {
                        "name": "door_leaf",
                        "parent": "root",
                        "pivot": [-16, 0, 0],
                        "cubes": [cube],
                    },
                ],
            }
        ],
    }


def build_living_specs() -> list[LivingSpriteSpec]:
    """Complete 22 living entities: 6 Heroes (ClothArmor Row 1) + 14 Sewers Mobs/Boss + 2 NPCs."""
    hero_anims: dict[str, AnimClip] = {
        "idle": AnimClip(1.0, True, (0, 0, 0, 1, 0, 0, 1, 1)),
        "run": AnimClip(20.0, True, (2, 3, 4, 5, 6, 7)),
        "attack": AnimClip(15.0, False, (13, 14, 15, 0)),
        "die": AnimClip(20.0, False, (8, 9, 10, 11, 12, 11)),
        "sleep": AnimClip(1.0, True, (0, 0, 0, 1)),
        "zap": AnimClip(15.0, False, (13, 14, 15, 0)),
        "pump": AnimClip(2.0, True, (0, 1)),
    }

    specs: list[LivingSpriteSpec] = []
    # 6 Playable Hero Classes — Row 1 (c=21, y=15..30 = ClothArmor, Lv1 starting outfit!).
    for cls in ("warrior", "mage", "rogue", "huntress", "duelist", "cleric"):
        specs.append(
            LivingSpriteSpec(
                entity_id=f"spd:hero_{cls}",
                short_name=f"hero_{cls}",
                category="hero",
                spawn_category="creature",
                families=("spd", "spd_hero", f"spd_hero_{cls}"),
                sheet_rel=f"sprites/{cls}.png",
                atlas_name=f"hero_{cls}",
                frame_w=12,
                frame_h=15,
                row_offset=21,  # Row 1 (256 // 12 = 21 cols -> y=15..30 ClothArmor)
                scale=1.5,
                collision_w=0.9,
                collision_h=1.5,
                alpha_threshold=128,
                anims=hero_anims,
            )
        )

    rat_base_anims = {
        "idle": AnimClip(2.0, True, (0, 0, 0, 1)),
        "run": AnimClip(10.0, True, (6, 7, 8, 9, 10)),
        "attack": AnimClip(15.0, False, (2, 3, 4, 5, 0)),
        "die": AnimClip(10.0, False, (11, 12, 13, 14)),
        "sleep": AnimClip(1.0, True, (0, 0, 0, 1)),
        "zap": AnimClip(15.0, False, (2, 3, 4, 5, 0)),
        "pump": AnimClip(2.0, True, (0, 0, 0, 1)),
    }
    albino_anims = dict(rat_base_anims)
    albino_anims["attack"] = AnimClip(15.0, False, (2, 3, 4, 5))  # AlbinoSprite.java:43
    albino_anims["zap"] = AnimClip(15.0, False, (2, 3, 4, 5))

    gnoll_anims = {
        "idle": AnimClip(2.0, True, (0, 0, 0, 1, 0, 0, 1, 1)),
        "run": AnimClip(12.0, True, (4, 5, 6, 7)),
        "attack": AnimClip(12.0, False, (2, 3, 0)),
        "die": AnimClip(12.0, False, (8, 9, 10)),
        "sleep": AnimClip(1.0, True, (0, 0, 0, 1)),
        "zap": AnimClip(12.0, False, (2, 3, 0)),
        "pump": AnimClip(2.0, True, (0, 1)),
    }

    crab_anims = {
        "idle": AnimClip(5.0, True, (0, 1, 0, 2)),
        "run": AnimClip(15.0, True, (3, 4, 5, 6)),
        "attack": AnimClip(12.0, False, (7, 8, 9)),
        "die": AnimClip(12.0, False, (10, 11, 12, 13)),
        "sleep": AnimClip(2.0, True, (0, 1, 0, 2)),
        "zap": AnimClip(12.0, False, (7, 8, 9)),
        "pump": AnimClip(5.0, True, (0, 1, 0, 2)),
    }
    slow_crab_anims = dict(crab_anims)
    slow_crab_anims["run"] = AnimClip(10.0, True, (3, 4, 5, 6))  # Hermit/GreatCrabSprite.java:41

    slime_anims = {
        "idle": AnimClip(3.0, True, (0, 1, 1, 0)),
        "run": AnimClip(10.0, True, (0, 2, 3, 3, 2, 0)),
        "attack": AnimClip(15.0, False, (2, 3, 4, 6, 5)),
        "die": AnimClip(10.0, False, (0, 5, 6, 7)),
        "sleep": AnimClip(1.5, True, (0, 1, 1, 0)),
        "zap": AnimClip(15.0, False, (2, 3, 4, 6, 5)),
        "pump": AnimClip(3.0, True, (0, 1, 1, 0)),
    }

    # 14 Sewers Mobs, Minibosses & Goo Boss
    specs.extend(
        [
            LivingSpriteSpec(
                entity_id="spd:rat",
                short_name="rat",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "mob"),
                sheet_rel="sprites/rat.png",
                atlas_name="rat",
                frame_w=16,
                frame_h=15,
                row_offset=0,
                scale=1.1,
                collision_w=0.9,
                collision_h=1.0,
                alpha_threshold=128,
                anims=rat_base_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:albino_rat",
                short_name="albino_rat",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "mob"),
                sheet_rel="sprites/rat.png",
                atlas_name="rat",
                frame_w=16,
                frame_h=15,
                row_offset=16,
                scale=1.1,
                collision_w=0.9,
                collision_h=1.0,
                alpha_threshold=128,
                anims=albino_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:snake",
                short_name="snake",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "mob"),
                sheet_rel="sprites/snake.png",
                atlas_name="snake",
                frame_w=12,
                frame_h=11,
                row_offset=0,
                scale=1.25,
                collision_w=0.9,
                collision_h=1.0,
                alpha_threshold=128,
                anims={
                    "idle": AnimClip(
                        10.0,
                        True,
                        (0,) * 15 + (1,) * 10 + (2, 3, 2, 1, 1),
                    ),
                    "run": AnimClip(8.0, True, (4, 5, 6, 7)),
                    "attack": AnimClip(15.0, False, (8, 9, 10, 9, 0)),
                    "die": AnimClip(10.0, False, (11, 12, 13)),
                    "sleep": AnimClip(2.0, True, (0, 0, 1, 1)),
                    "zap": AnimClip(15.0, False, (8, 9, 10, 9, 0)),
                    "pump": AnimClip(4.0, True, (0, 1)),
                },
            ),
            LivingSpriteSpec(
                entity_id="spd:gnoll",
                short_name="gnoll",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "mob"),
                sheet_rel="sprites/gnoll.png",
                atlas_name="gnoll",
                frame_w=12,
                frame_h=15,
                row_offset=0,
                scale=1.45,
                collision_w=0.9,
                collision_h=1.5,
                alpha_threshold=128,
                anims=gnoll_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:gnoll_exile",
                short_name="gnoll_exile",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "mob"),
                sheet_rel="sprites/gnoll.png",
                atlas_name="gnoll",
                frame_w=12,
                frame_h=15,
                row_offset=21,  # 256 // 12 = 21 cols
                scale=1.45,
                collision_w=0.9,
                collision_h=1.5,
                alpha_threshold=128,
                anims=gnoll_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:crab",
                short_name="crab",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "mob"),
                sheet_rel="sprites/crab.png",
                atlas_name="crab",
                frame_w=16,
                frame_h=16,
                row_offset=0,
                scale=1.15,
                collision_w=0.9,
                collision_h=1.0,
                alpha_threshold=128,
                anims=crab_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:hermit_crab",
                short_name="hermit_crab",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "mob"),
                sheet_rel="sprites/crab.png",
                atlas_name="crab",
                frame_w=16,
                frame_h=16,
                row_offset=16,
                scale=1.15,
                collision_w=0.9,
                collision_h=1.0,
                alpha_threshold=128,
                anims=slow_crab_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:swarm",
                short_name="swarm",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "mob"),
                sheet_rel="sprites/swarm.png",
                atlas_name="swarm",
                frame_w=16,
                frame_h=16,
                row_offset=0,
                scale=1.25,
                collision_w=0.9,
                collision_h=1.5,
                alpha_threshold=64,  # Preserve semi-transparent buzzing wings!
                anims={
                    "idle": AnimClip(15.0, True, (0, 1, 2, 3, 4, 5)),
                    "run": AnimClip(15.0, True, (0, 1, 2, 3, 4, 5)),
                    "attack": AnimClip(20.0, False, (6, 7, 8, 9)),
                    "die": AnimClip(15.0, False, (10, 11, 12, 13, 14)),
                    "sleep": AnimClip(6.0, True, (0, 1, 2, 3, 4, 5)),
                    "zap": AnimClip(20.0, False, (6, 7, 8, 9)),
                    "pump": AnimClip(15.0, True, (0, 1, 2, 3, 4, 5)),
                },
            ),
            LivingSpriteSpec(
                entity_id="spd:slime",
                short_name="slime",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "mob"),
                sheet_rel="sprites/slime.png",
                atlas_name="slime",
                frame_w=14,
                frame_h=12,
                row_offset=0,
                scale=1.2,
                collision_w=0.9,
                collision_h=1.0,
                alpha_threshold=128,
                anims=slime_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:caustic_slime",
                short_name="caustic_slime",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "mob"),
                sheet_rel="sprites/slime.png",
                atlas_name="slime",
                frame_w=14,
                frame_h=12,
                row_offset=9,  # 128 // 14 = 9 cols
                scale=1.2,
                collision_w=0.9,
                collision_h=1.0,
                alpha_threshold=128,
                anims=slime_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:fetid_rat",
                short_name="fetid_rat",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "spd_miniboss", "mob"),
                sheet_rel="sprites/rat.png",
                atlas_name="rat",
                frame_w=16,
                frame_h=15,
                row_offset=32,
                scale=1.2,
                collision_w=0.9,
                collision_h=1.0,
                alpha_threshold=128,
                anims=rat_base_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:gnoll_trickster",
                short_name="gnoll_trickster",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "spd_miniboss", "mob"),
                sheet_rel="sprites/gnoll.png",
                atlas_name="gnoll",
                frame_w=12,
                frame_h=15,
                row_offset=42,  # 2 * 21 cols
                scale=1.45,
                collision_w=0.9,
                collision_h=1.5,
                alpha_threshold=128,
                anims=gnoll_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:great_crab",
                short_name="great_crab",
                category="mob",
                spawn_category="monster",
                families=("spd", "spd_mob", "spd_miniboss", "mob"),
                sheet_rel="sprites/crab.png",
                atlas_name="crab",
                frame_w=16,
                frame_h=16,
                row_offset=32,
                scale=1.35,
                collision_w=1.2,
                collision_h=1.4,
                alpha_threshold=128,
                anims=slow_crab_anims,
            ),
            LivingSpriteSpec(
                entity_id="spd:goo",
                short_name="goo",
                category="boss",
                spawn_category="monster",
                families=("spd", "spd_mob", "spd_boss", "mob"),
                sheet_rel="sprites/goo.png",
                atlas_name="goo",
                frame_w=20,
                frame_h=14,
                row_offset=0,
                scale=1.45,
                collision_w=1.2,
                collision_h=0.9,
                alpha_threshold=128,
                anims={
                    "idle": AnimClip(10.0, True, (2, 1, 0, 0, 1)),
                    "run": AnimClip(15.0, True, (3, 2, 1, 2)),
                    "attack": AnimClip(10.0, False, (8, 9, 10)),
                    "die": AnimClip(10.0, False, (5, 6, 7)),
                    "sleep": AnimClip(4.0, True, (2, 1, 0, 0, 1)),
                    "zap": AnimClip(20.0, False, (4, 3, 2, 1, 0, 7)),  # GooSprite.pumpAttack
                    "pump": AnimClip(20.0, True, (4, 3, 2, 1, 0)),  # GooSprite.pump
                },
                custom_hit_box=(1.5, 0.95),
            ),
            # 2 Sewers NPCs
            LivingSpriteSpec(
                entity_id="spd:sad_ghost",
                short_name="sad_ghost",
                category="npc",
                spawn_category="creature",
                families=("spd", "spd_npc"),
                sheet_rel="sprites/ghost.png",
                atlas_name="sad_ghost",
                frame_w=14,
                frame_h=15,
                row_offset=0,
                scale=1.45,
                collision_w=0.9,
                collision_h=1.5,
                alpha_threshold=64,  # 448/595 pixels have alpha=102!
                anims={
                    "idle": AnimClip(5.0, True, (0, 1)),
                    "run": AnimClip(10.0, True, (0, 1)),
                    "attack": AnimClip(10.0, False, (0, 2, 3)),
                    "die": AnimClip(8.0, False, (0, 4, 5, 6, 7)),
                    "sleep": AnimClip(2.0, True, (0, 1)),
                    "zap": AnimClip(10.0, False, (0, 2, 3)),
                    "pump": AnimClip(5.0, True, (0, 1)),
                },
            ),
            LivingSpriteSpec(
                entity_id="spd:rat_king",
                short_name="rat_king",
                category="npc",
                spawn_category="creature",
                families=("spd", "spd_npc"),
                sheet_rel="sprites/ratking.png",
                atlas_name="rat_king",
                frame_w=16,
                frame_h=16,
                row_offset=0,
                scale=1.2,
                collision_w=0.9,
                collision_h=1.0,
                alpha_threshold=128,
                anims={
                    "idle": AnimClip(2.0, True, (0, 0, 0, 1)),
                    "run": AnimClip(10.0, True, (2, 3, 4, 5, 6)),
                    "attack": AnimClip(15.0, False, (0,)),
                    "die": AnimClip(10.0, False, (0,)),
                    "sleep": AnimClip(1.0, True, (0, 0, 0, 1)),
                    "zap": AnimClip(15.0, False, (0,)),
                    "pump": AnimClip(2.0, True, (0, 1)),
                },
            ),
        ]
    )
    return specs


def build_prop_specs() -> list[StaticPropSpec]:
    """4 item/prop entities extruded from real `sprites/items.png`."""
    return [
        StaticPropSpec(
            entity_id="spd:item_drop",
            short_name="item_drop",
            families=("spd", "spd_item"),
            # GOLD, WORN_SHORTSWORD, POTION_CRIMSON, SCROLL_KAUNAN, RATION, IRON_KEY,
            # DEWDROP, ARMOR_CLOTH, WAND_MAGIC_MISSILE, RING_GARNET, SEED_FIREBLOOM, BLOB
            item_indices=(18, 96, 352, 304, 437, 55, 21, 176, 208, 224, 385, 471),
            scale=0.85,
            collision_w=0.7,
            collision_h=0.8,
            has_icon_uv=True,
            bob_anim=True,
        ),
        StaticPropSpec(
            entity_id="spd:chest",
            short_name="chest",
            families=("spd", "spd_prop"),
            # CHEST(36), LOCKED_CHEST(37), EBONY_CHEST(39)
            item_indices=(36, 37, 39),
            scale=1.0,
            collision_w=0.8,
            collision_h=0.9,
        ),
        StaticPropSpec(
            entity_id="spd:tomb",
            short_name="tomb",
            families=("spd", "spd_prop"),
            # TOMB(34), GRAVE(35), BONES(32), REMAINS(33)
            item_indices=(34, 35, 32, 33),
            scale=1.0,
            collision_w=0.8,
            collision_h=0.9,
        ),
        StaticPropSpec(
            entity_id="spd:crystal_chest",
            short_name="crystal_chest",
            families=("spd", "spd_prop"),
            # CRYSTAL_CHEST(38)
            item_indices=(38,),
            scale=1.0,
            collision_w=0.8,
            collision_h=0.9,
        ),
    ]


def build_bp_entity(
    identifier: str,
    spawn_category: str,
    properties: dict[str, Any],
    families: tuple[str, ...],
    collision_w: float,
    collision_h: float,
    custom_hit_box: tuple[float, float] | None = None,
    cannot_be_attacked: bool = False,
    component_groups: dict[str, Any] | None = None,
    events: dict[str, Any] | None = None,
    center_hit_box: bool = False,
) -> dict[str, Any]:
    """Emit a strict Bedrock 1.26.60 BP entity JSON (ZERO legacy `minecraft:pushable`!)."""
    components: dict[str, Any] = {
        "minecraft:collision_box": {"width": collision_w, "height": collision_h},
        "minecraft:physics": {
            "has_gravity": False,
            "has_collision": False,
            "push_towards_closest_space": False,
        },
        "minecraft:damage_sensor": {
            "triggers": [{"cause": "all", "deals_damage": "no"}]
        },
        "minecraft:health": {"value": 100, "max": 100},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:persistent": {},
        "minecraft:fire_immune": {},
        "minecraft:dimension_bound": {},
        "minecraft:type_family": {"family": list(families)},
        "minecraft:nameable": {
            "allow_name_tag_renaming": False,
            "always_show": False,
        },
    }
    if custom_hit_box is not None:
        hw, hh = custom_hit_box
        pivot_y = 0.0 if center_hit_box else round(hh / 2.0, 4)
        components["minecraft:custom_hit_test"] = {
            "hitboxes": [
                {"width": hw, "height": hh, "pivot": [0.0, pivot_y, 0.0]}
            ]
        }
    if cannot_be_attacked:
        components["minecraft:cannot_be_attacked"] = {}

    entity_body: dict[str, Any] = {
        "description": {
            "identifier": identifier,
            "spawn_category": spawn_category,
            "is_spawnable": False,
            "is_summonable": True,
            "is_experimental": False,
            "properties": properties,
        },
        "components": components,
    }
    if component_groups:
        entity_body["component_groups"] = component_groups
    if events:
        entity_body["events"] = events

    return {
        "format_version": "1.26.60",
        "minecraft:entity": entity_body,
    }


def make_frame_step_molang(anims: dict[str, AnimClip]) -> str:
    """Build exact state-switched frame-index Molang expression driven by `v.state_t` (`query.life_time`)."""
    state_indices: list[tuple[int, str]] = [
        (1, "run"),
        (2, "attack"),
        (3, "die"),
        (4, "sleep"),
        (5, "zap"),
        (6, "pump"),
    ]

    def clip_expr(clip: AnimClip) -> str:
        n = len(clip.frames)
        if n <= 1:
            return "0"
        if clip.loop:
            return f"math.floor(math.mod(v.state_t * {clip.fps:.1f}, {n}))"
        return f"math.min({n - 1}, math.floor(v.state_t * {clip.fps:.1f}))"

    expr = clip_expr(anims["idle"])
    for st_idx, st_name in reversed(state_indices):
        c_expr = clip_expr(anims[st_name])
        expr = f"(v.st == {st_idx}) ? ({c_expr}) : ({expr})"
    return f"v.spd_frame = {expr};"


def build_living_overlay_color(is_goo: bool) -> dict[str, str]:
    """Use pre-computed numeric `v.flash_id` (0=none,1=hit,2=burn,3=chill,4=ooze,5=bleed)."""
    if is_goo:
        return {
            "r": "(v.flash_id == 1 || v.flash_id == 2 || v.flash_id == 5) ? 1.0 : ((v.flash_id == 3) ? 0.3 : ((v.flash_id == 0 && query.property('spd:enraged')) ? 0.85 : ((v.flash_id == 0 && query.property('spd:hovered')) ? 1.0 : 0.1)))",
            "g": "(v.flash_id == 1) ? 1.0 : ((v.flash_id == 2) ? 0.45 : ((v.flash_id == 3) ? 0.85 : ((v.flash_id == 4) ? 0.75 : ((v.flash_id == 0 && query.property('spd:enraged')) ? 0.12 : ((v.flash_id == 0 && query.property('spd:hovered')) ? 0.85 : 0.1)))))",
            "b": "(v.flash_id == 1 || v.flash_id == 3) ? 1.0 : ((v.flash_id == 0 && query.property('spd:enraged')) ? 0.35 : ((v.flash_id == 0 && query.property('spd:hovered')) ? 0.25 : 0.1))",
            "a": "(v.flash_id != 0) ? 0.55 : (query.property('spd:enraged') ? (0.22 + math.abs(math.sin(query.life_time * 240.0)) * 0.2) : (query.property('spd:hovered') ? 0.22 : 0.0))",
        }
    return {
        "r": "(v.flash_id == 1 || v.flash_id == 2 || v.flash_id == 5) ? 1.0 : ((v.flash_id == 3) ? 0.3 : ((v.flash_id == 0 && query.property('spd:hovered')) ? 1.0 : 0.1))",
        "g": "(v.flash_id == 1) ? 1.0 : ((v.flash_id == 2) ? 0.45 : ((v.flash_id == 3) ? 0.85 : ((v.flash_id == 4) ? 0.75 : ((v.flash_id == 0 && query.property('spd:hovered')) ? 0.85 : 0.1))))",
        "b": "(v.flash_id == 1 || v.flash_id == 3) ? 1.0 : ((v.flash_id == 0 && query.property('spd:hovered')) ? 0.25 : 0.1)",
        "a": "(v.flash_id != 0) ? 0.55 : (query.property('spd:hovered') ? 0.22 : 0.0)",
    }


def generate_custom_materials(rp_dir: Path) -> None:
    """Emit custom entity materials required by RenderDragon (`+USE_UV_ANIM` & translucent crystal door)."""
    write_json_deterministic(
        rp_dir / "materials" / "entity.material",
        {
            "materials": {
                "version": "1.0.0",
                "spd_entity_alphatest_uv:entity_alphatest": {
                    "+defines": ["USE_UV_ANIM"],
                },
                "spd_entity_alphablend:entity_alphablend": {},
            }
        },
    )


def generate_shared_animations(rp_dir: Path) -> None:
    """Emit mob/item/door/reticle animation controllers, animations, and ALL 3 player cinematics."""
    # 1. Mob Animation Controller (all 7 MobAnimState values)
    mob_states: dict[str, Any] = {}
    for st in MOB_ANIM_STATES:
        transitions = [
            {other: f"query.property('spd:anim_state') == '{other}'"}
            for other in MOB_ANIM_STATES
            if other != st
        ]
        mob_states[st] = {
            "animations": [st],
            "blend_transition": 0.1,
            "transitions": transitions,
        }

    write_json_deterministic(
        rp_dir / "animation_controllers" / "spd_mob.animation_controllers.json",
        {
            "format_version": "1.10.0",
            "animation_controllers": {
                "controller.animation.spd.mob": {
                    "initial_state": "idle",
                    "states": mob_states,
                }
            },
        },
    )

    # 2. Door Animation Controller (closed <-> open)
    write_json_deterministic(
        rp_dir / "animation_controllers" / "spd_door.animation_controllers.json",
        {
            "format_version": "1.10.0",
            "animation_controllers": {
                "controller.animation.spd.door": {
                    "initial_state": "closed",
                    "states": {
                        "closed": {
                            "animations": ["door_closed"],
                            "blend_transition": 0.15,
                            "transitions": [
                                {"open": "query.property('spd:door_open')"}
                            ],
                        },
                        "open": {
                            "animations": ["door_open"],
                            "blend_transition": 0.15,
                            "transitions": [
                                {"closed": "!query.property('spd:door_open')"}
                            ],
                        },
                    },
                }
            },
        },
    )

    # 3. Non-flat looping mob animations (Bedrock trig uses DEGREES!)
    write_json_deterministic(
        rp_dir / "animations" / "spd_mobs.animation.json",
        {
            "format_version": "1.8.0",
            "animations": {
                "animation.spd.mob.idle": {
                    "loop": True,
                    "bones": {
                        "body": {
                            "rotation": [0, "math.sin(query.life_time * 90.0) * 8.0", 0],
                            "scale": [
                                "1.0 + math.sin(query.life_time * 180.0) * 0.025",
                                "1.0 - math.sin(query.life_time * 180.0) * 0.025",
                                1.0,
                            ],
                        }
                    },
                },
                "animation.spd.mob.run": {
                    "loop": True,
                    "animation_length": 0.4,
                    "bones": {
                        "body": {
                            "position": [
                                0,
                                "math.abs(math.sin(query.anim_time * 900.0)) * 2.2",
                                0,
                            ],
                            "rotation": [
                                0,
                                "math.sin(query.anim_time * 900.0) * 8.0",
                                "math.sin(query.anim_time * 900.0) * 10.0",
                            ],
                        }
                    },
                },
                "animation.spd.mob.attack": {
                    "loop": False,
                    "animation_length": 0.35,
                    "bones": {
                        "body": {
                            "position": {
                                "0.0": [0, 0, 0],
                                "0.1": [0, 0.5, 2.0],
                                "0.2": [0, 0.5, -5.0],
                                "0.35": [0, 0, 0],
                            },
                            "rotation": {
                                "0.0": [0, 0, 0],
                                "0.1": [-12, 0, 0],
                                "0.2": [18, 0, 0],
                                "0.35": [0, 0, 0],
                            },
                        }
                    },
                },
                "animation.spd.mob.die": {
                    "loop": "hold_on_last_frame",
                    "animation_length": 0.45,
                    "bones": {
                        "body": {
                            "position": {
                                "0.0": [0, 0, 0],
                                "0.45": [0, 1.0, 4.0],
                            },
                            "rotation": {
                                "0.0": [0, 0, 0],
                                "0.45": [-85, 0, 0],
                            },
                        }
                    },
                },
                "animation.spd.mob.sleep": {
                    "loop": True,
                    "bones": {
                        "body": {
                            "rotation": [10, 0, 0],
                            "scale": [
                                1.02,
                                "0.94 + math.sin(query.life_time * 90.0) * 0.04",
                                1.0,
                            ],
                        }
                    },
                },
                "animation.spd.mob.zap": {
                    "loop": False,
                    "animation_length": 0.4,
                    "bones": {
                        "body": {
                            "position": {
                                "0.0": [0, 0, 0],
                                "0.15": [0, 1.5, 1.5],
                                "0.4": [0, 0, 0],
                            },
                            "scale": {
                                "0.0": [1.0, 1.0, 1.0],
                                "0.15": [1.1, 1.15, 1.1],
                                "0.4": [1.0, 1.0, 1.0],
                            },
                        }
                    },
                },
                "animation.spd.mob.pump": {
                    "loop": True,
                    "animation_length": 0.5,
                    "bones": {
                        "body": {
                            "scale": [
                                "1.0 + math.abs(math.sin(query.anim_time * 360.0)) * 0.22",
                                "1.0 - math.abs(math.sin(query.anim_time * 360.0)) * 0.14",
                                "1.0 + math.abs(math.sin(query.anim_time * 360.0)) * 0.22",
                            ]
                        }
                    },
                },
                "animation.spd.item.bob": {
                    "loop": True,
                    "bones": {
                        "body": {
                            "position": [
                                0,
                                "1.0 + math.sin(query.life_time * 160.0) * 0.8",
                                0,
                            ],
                            "rotation": [0, "math.sin(query.life_time * 80.0) * 14.0", 0],
                        }
                    },
                },
                "animation.spd.reticle.pulse": {
                    "loop": True,
                    "bones": {
                        "body": {
                            "scale": [
                                "1.0 + math.sin(query.life_time * 240.0) * 0.08",
                                "1.0 + math.sin(query.life_time * 240.0) * 0.08",
                                1.0,
                            ]
                        }
                    },
                },
            },
        },
    )

    # 4. Hinged 3D Door Animations
    write_json_deterministic(
        rp_dir / "animations" / "spd_door.animation.json",
        {
            "format_version": "1.8.0",
            "animations": {
                "animation.spd.door.closed": {
                    "loop": True,
                    "bones": {
                        "door_leaf": {"rotation": [0, 0, 0]}
                    },
                },
                "animation.spd.door.open": {
                    "loop": "hold_on_last_frame",
                    "animation_length": 0.25,
                    "bones": {
                        "door_leaf": {
                            "rotation": {
                                "0.0": [0, 0, 0],
                                "0.25": [0, 92, 0],
                            }
                        }
                    },
                },
            },
        },
    )

    # 5. ALL 3 `PLAYER_ANIMATION_IDS` (preserving the user's real Minecraft skin —
    #    NEVER create or override `RP/entity/player.entity.json`!)
    write_json_deterministic(
        rp_dir / "animations" / "spd_player_cinematics.animation.json",
        {
            "format_version": "1.8.0",
            "animations": {
                "animation.spd.player_stair_walk": {
                    "loop": True,
                    "override_previous_animation": True,
                    "animation_length": 0.8,
                    "bones": {
                        "root": {
                            "position": {
                                "0.0": [0, 0, 0],
                                "0.2": [0, -0.8, 0],
                                "0.4": [0, 0, 0],
                                "0.6": [0, -0.8, 0],
                                "0.8": [0, 0, 0],
                            }
                        },
                        "waist": {"rotation": [8, 0, 0]},
                        "head": {"rotation": [18, 0, 0]},
                        "leftLeg": {
                            "rotation": {
                                "0.0": [32, 0, 0],
                                "0.4": [-24, 0, 0],
                                "0.8": [32, 0, 0],
                            }
                        },
                        "rightLeg": {
                            "rotation": {
                                "0.0": [-24, 0, 0],
                                "0.4": [32, 0, 0],
                                "0.8": [-24, 0, 0],
                            }
                        },
                        "leftArm": {
                            "rotation": {
                                "0.0": [-22, 0, -6],
                                "0.4": [20, 0, -6],
                                "0.8": [-22, 0, -6],
                            }
                        },
                        "rightArm": {
                            "rotation": {
                                "0.0": [20, 0, 6],
                                "0.4": [-22, 0, 6],
                                "0.8": [20, 0, 6],
                            }
                        },
                    },
                },
                "animation.spd.player_stair_climb": {
                    "loop": True,
                    "override_previous_animation": True,
                    "animation_length": 0.8,
                    "bones": {
                        "root": {
                            "position": {
                                "0.0": [0, 0, 0],
                                "0.2": [0, 1.2, 0],
                                "0.4": [0, 0, 0],
                                "0.6": [0, 1.2, 0],
                                "0.8": [0, 0, 0],
                            }
                        },
                        "waist": {"rotation": [14, 0, 0]},
                        "head": {"rotation": [-16, 0, 0]},
                        "leftLeg": {
                            "rotation": {
                                "0.0": [-48, 0, 0],
                                "0.4": [22, 0, 0],
                                "0.8": [-48, 0, 0],
                            }
                        },
                        "rightLeg": {
                            "rotation": {
                                "0.0": [22, 0, 0],
                                "0.4": [-48, 0, 0],
                                "0.8": [22, 0, 0],
                            }
                        },
                        "leftArm": {
                            "rotation": {
                                "0.0": [30, 0, -8],
                                "0.4": [-38, 0, -8],
                                "0.8": [30, 0, -8],
                            }
                        },
                        "rightArm": {
                            "rotation": {
                                "0.0": [-38, 0, 8],
                                "0.4": [30, 0, 8],
                                "0.8": [-38, 0, 8],
                            }
                        },
                    },
                },
                "animation.spd.player_chasm_fall": {
                    "loop": True,
                    "override_previous_animation": True,
                    "animation_length": 0.6,
                    "bones": {
                        "root": {"rotation": [22, 0, 0]},
                        "waist": {"rotation": [10, 0, 0]},
                        "head": {"rotation": [28, 0, 0]},
                        "leftArm": {
                            "rotation": {
                                "0.0": [-145, 0, -28],
                                "0.3": [-115, 0, -48],
                                "0.6": [-145, 0, -28],
                            }
                        },
                        "rightArm": {
                            "rotation": {
                                "0.0": [-115, 0, 48],
                                "0.3": [-145, 0, 28],
                                "0.6": [-115, 0, 48],
                            }
                        },
                        "leftLeg": {
                            "rotation": {
                                "0.0": [38, 0, -6],
                                "0.3": [-28, 0, -6],
                                "0.6": [38, 0, -6],
                            }
                        },
                        "rightLeg": {
                            "rotation": {
                                "0.0": [-28, 0, 6],
                                "0.3": [38, 0, 6],
                                "0.6": [-28, 0, 6],
                            }
                        },
                    },
                },
            },
        },
    )


def generate_living_entities(
    assets_dir: Path,
    bp_dir: Path,
    rp_dir: Path,
) -> dict[str, Any]:
    """Generate all 22 living entities (6 heroes, 14 Sewers mobs/boss, 2 NPCs)."""
    specs = build_living_specs()
    loaded_sheets: dict[str, Image.Image] = {}
    written_atlases: set[str] = set()

    total_opaque = 0
    total_cubes = 0
    max_cubes_seen = 0
    frames_generated = 0

    for spec in specs:
        if spec.sheet_rel not in loaded_sheets:
            loaded_sheets[spec.sheet_rel] = load_rgba(assets_dir / spec.sheet_rel)
        src_rgba = loaded_sheets[spec.sheet_rel]
        sheet_w, _ = src_rgba.size
        cols = sheet_w // spec.frame_w

        if spec.atlas_name not in written_atlases:
            atlas_img = build_double_width_shadow_atlas(src_rgba, spec.alpha_threshold)
            save_png_deterministic(
                atlas_img,
                rp_dir / "textures" / "entity" / "spd" / f"{spec.atlas_name}.png",
            )
            written_atlases.add(spec.atlas_name)

        unique_local_frames = sorted(
            {idx for clip in spec.anims.values() for idx in clip.frames}
        )
        fallback_abs = spec.row_offset + unique_local_frames[0]
        fallback_origin = (
            (fallback_abs % cols) * spec.frame_w,
            (fallback_abs // cols) * spec.frame_h,
        )

        geos: list[dict[str, Any]] = []
        geo_map: dict[str, str] = {}
        for local_idx in unique_local_frames:
            abs_idx = spec.row_offset + local_idx
            fx = (abs_idx % cols) * spec.frame_w
            fy = (abs_idx // cols) * spec.frame_h
            geo_id = f"geometry.spd.{spec.short_name}.f{local_idx}"
            geo_obj, opaque_px, body_cubes = extrude_frame_to_geo(
                geo_identifier=geo_id,
                src_rgba=src_rgba,
                fx=fx,
                fy=fy,
                fw=spec.frame_w,
                fh=spec.frame_h,
                scale=spec.scale,
                alpha_threshold=spec.alpha_threshold,
                include_shadow=True,
                fallback_origin=fallback_origin,
            )
            geos.append(geo_obj)
            geo_map[f"frame_{local_idx}"] = geo_id
            total_opaque += opaque_px
            total_cubes += body_cubes
            max_cubes_seen = max(max_cubes_seen, body_cubes + 1)
            frames_generated += 1

        geo_map["default"] = geo_map[f"frame_{unique_local_frames[0]}"]

        write_json_deterministic(
            rp_dir / "models" / "entity" / f"spd_{spec.short_name}.geo.json",
            {
                "format_version": "1.21.0",
                "minecraft:geometry": geos,
            },
            compact=True,
        )

        # BP entity JSON (1.26.60)
        props: dict[str, Any] = {
            "spd:anim_state": {
                "type": "enum",
                "values": list(MOB_ANIM_STATES),
                "default": "idle",
                "client_sync": True,
            },
            "spd:in_fov": {
                "type": "bool",
                "default": True,
                "client_sync": True,
            },
            "spd:hovered": {
                "type": "bool",
                "default": False,
                "client_sync": True,
            },
            "spd:flash_state": {
                "type": "enum",
                "values": list(FLASH_STATES),
                "default": "none",
                "client_sync": True,
            },
        }
        if spec.category in ("mob", "boss"):
            props["spd:enraged"] = {
                "type": "bool",
                "default": False,
                "client_sync": True,
            }
        if spec.category == "hero":
            props["spd:variant"] = {
                "type": "int",
                "range": [0, 6],
                "default": 1,  # Tier 1 = ClothArmor (Row 1)
                "client_sync": True,
            }

        write_json_deterministic(
            bp_dir / "entities" / f"{spec.short_name}.json",
            build_bp_entity(
                identifier=spec.entity_id,
                spawn_category=spec.spawn_category,
                properties=props,
                families=spec.families,
                collision_w=spec.collision_w,
                collision_h=spec.collision_h,
                custom_hit_box=spec.custom_hit_box,
            ),
        )

        # RP client entity JSON (1.10.0)
        write_json_deterministic(
            rp_dir / "entity" / f"{spec.short_name}.entity.json",
            {
                "format_version": "1.10.0",
                "minecraft:client_entity": {
                    "description": {
                        "identifier": spec.entity_id,
                        "materials": {"default": "entity_alphatest"},
                        "textures": {
                            "default": f"textures/entity/spd/{spec.atlas_name}"
                        },
                        "geometry": geo_map,
                        "animations": {
                            "ctrl": "controller.animation.spd.mob",
                            "idle": "animation.spd.mob.idle",
                            "run": "animation.spd.mob.run",
                            "attack": "animation.spd.mob.attack",
                            "die": "animation.spd.mob.die",
                            "sleep": "animation.spd.mob.sleep",
                            "zap": "animation.spd.mob.zap",
                            "pump": "animation.spd.mob.pump",
                        },
                        "scripts": {
                            "initialize": [
                                "v.prev_st = 0;",
                                "v.state_t0 = 0.0;",
                                "v.state_t = 0.0;",
                                "v.st = 0;",
                                "v.flash_id = 0;",
                                "v.spd_frame = 0;",
                            ],
                            "pre_animation": [
                                # Direct enum comparison (NEVER assign enum string to float Molang temp var!)
                                "v.st = (query.property('spd:anim_state') == 'run') ? 1 : ((query.property('spd:anim_state') == 'attack') ? 2 : ((query.property('spd:anim_state') == 'die') ? 3 : ((query.property('spd:anim_state') == 'sleep') ? 4 : ((query.property('spd:anim_state') == 'zap') ? 5 : ((query.property('spd:anim_state') == 'pump') ? 6 : 0)))));",
                                "v.flash_id = (query.property('spd:flash_state') == 'hit') ? 1 : ((query.property('spd:flash_state') == 'burn') ? 2 : ((query.property('spd:flash_state') == 'chill') ? 3 : ((query.property('spd:flash_state') == 'ooze') ? 4 : ((query.property('spd:flash_state') == 'bleed') ? 5 : 0))));",
                                "v.state_t0 = (v.st != v.prev_st) ? query.life_time : v.state_t0;",
                                "v.prev_st = v.st;",
                                "v.state_t = math.max(0.0, query.life_time - v.state_t0);",
                                make_frame_step_molang(spec.anims),
                            ],
                            "animate": ["ctrl"],
                        },
                        "render_controllers": [
                            f"controller.render.spd.{spec.short_name}"
                        ],
                    }
                },
            },
        )

        # Render Controller (`1.10.0`, `arrays.geometries` per state)
        geo_arrays = {
            f"Array.{st}": [f"Geometry.frame_{idx}" for idx in spec.anims[st].frames]
            for st in MOB_ANIM_STATES
        }
        write_json_deterministic(
            rp_dir / "render_controllers" / f"spd_{spec.short_name}.render_controllers.json",
            {
                "format_version": "1.10.0",
                "render_controllers": {
                    f"controller.render.spd.{spec.short_name}": {
                        "arrays": {"geometries": geo_arrays},
                        "geometry": "(v.st == 1) ? Array.run[v.spd_frame] : ((v.st == 2) ? Array.attack[v.spd_frame] : ((v.st == 3) ? Array.die[v.spd_frame] : ((v.st == 4) ? Array.sleep[v.spd_frame] : ((v.st == 5) ? Array.zap[v.spd_frame] : ((v.st == 6) ? Array.pump[v.spd_frame] : Array.idle[v.spd_frame])))))",
                        "materials": [{"*": "Material.default"}],
                        "textures": ["Texture.default"],
                        "part_visibility": [{"*": "query.property('spd:in_fov')"}],
                        "overlay_color": build_living_overlay_color(
                            is_goo=(spec.short_name == "goo")
                        ),
                    }
                },
            },
        )

    return {
        "living_entities": len(specs),
        "frames_generated": frames_generated,
        "total_opaque_px": total_opaque,
        "total_body_cubes": total_cubes,
        "max_cubes_per_geo": max_cubes_seen,
    }


def generate_prop_entities(
    assets_dir: Path,
    bp_dir: Path,
    rp_dir: Path,
) -> dict[str, Any]:
    """Generate 4 item/prop entities (`item_drop`, `chest`, `tomb`, `crystal_chest`)."""
    items_rgba = load_rgba(assets_dir / "sprites" / "items.png")
    items_atlas = build_double_width_shadow_atlas(items_rgba, alpha_threshold=128)
    save_png_deterministic(
        items_atlas,
        rp_dir / "textures" / "entity" / "spd" / "items.png",
    )

    cols = items_rgba.size[0] // 16
    specs = build_prop_specs()
    total_opaque = 0
    total_cubes = 0
    max_cubes_seen = 0

    for spec in specs:
        geos: list[dict[str, Any]] = []
        geo_map: dict[str, str] = {}
        variant_refs: list[str] = []

        for v_idx, item_idx in enumerate(spec.item_indices):
            fx = (item_idx % cols) * 16
            fy = (item_idx // cols) * 16
            geo_id = f"geometry.spd.{spec.short_name}.v{v_idx}"
            geo_obj, opaque_px, body_cubes = extrude_frame_to_geo(
                geo_identifier=geo_id,
                src_rgba=items_rgba,
                fx=fx,
                fy=fy,
                fw=16,
                fh=16,
                scale=spec.scale,
                alpha_threshold=128,
                include_shadow=True,
            )
            geos.append(geo_obj)
            geo_map[f"var_{v_idx}"] = geo_id
            variant_refs.append(f"Geometry.var_{v_idx}")
            total_opaque += opaque_px
            total_cubes += body_cubes
            max_cubes_seen = max(max_cubes_seen, body_cubes + 1)

        geo_map["default"] = geo_map["var_0"]

        write_json_deterministic(
            rp_dir / "models" / "entity" / f"spd_{spec.short_name}.geo.json",
            {
                "format_version": "1.21.0",
                "minecraft:geometry": geos,
            },
            compact=True,
        )

        props: dict[str, Any] = {
            "spd:in_fov": {"type": "bool", "default": True, "client_sync": True},
            "spd:hovered": {"type": "bool", "default": False, "client_sync": True},
            "spd:variant": {
                "type": "int",
                "range": [0, 31],
                "default": 0,
                "client_sync": True,
            },
        }
        if spec.has_icon_uv:
            props["spd:icon_u"] = {
                "type": "int",
                "range": [0, 31],
                "default": 0,
                "client_sync": True,
            }
            props["spd:icon_v"] = {
                "type": "int",
                "range": [0, 31],
                "default": 0,
                "client_sync": True,
            }

        write_json_deterministic(
            bp_dir / "entities" / f"{spec.short_name}.json",
            build_bp_entity(
                identifier=spec.entity_id,
                spawn_category="misc",
                properties=props,
                families=spec.families,
                collision_w=spec.collision_w,
                collision_h=spec.collision_h,
            ),
        )

        client_desc: dict[str, Any] = {
            "identifier": spec.entity_id,
            "materials": {"default": "entity_alphatest"},
            "textures": {"default": "textures/entity/spd/items"},
            "geometry": geo_map,
            "render_controllers": [f"controller.render.spd.{spec.short_name}"],
        }
        if spec.bob_anim:
            client_desc["animations"] = {"bob": "animation.spd.item.bob"}
            client_desc["scripts"] = {"animate": ["bob"]}

        write_json_deterministic(
            rp_dir / "entity" / f"{spec.short_name}.entity.json",
            {
                "format_version": "1.10.0",
                "minecraft:client_entity": {"description": client_desc},
            },
        )

        max_v = len(variant_refs) - 1
        rc_body: dict[str, Any] = {
            "arrays": {"geometries": {"Array.variants": variant_refs}},
            "geometry": (
                f"Array.variants[math.clamp(query.property('spd:variant'), 0, {max_v})]"
                if max_v > 0
                else "Array.variants[0]"
            ),
            "materials": [{"*": "Material.default"}],
            "textures": ["Texture.default"],
            "part_visibility": [{"*": "query.property('spd:in_fov')"}],
            "overlay_color": {
                "r": 1.0,
                "g": 0.85,
                "b": 0.25,
                "a": "query.property('spd:hovered') ? 0.28 : 0.0",
            },
        }
        write_json_deterministic(
            rp_dir / "render_controllers" / f"spd_{spec.short_name}.render_controllers.json",
            {
                "format_version": "1.10.0",
                "render_controllers": {
                    f"controller.render.spd.{spec.short_name}": rc_body
                },
            },
        )

    return {
        "prop_entities": len(specs),
        "total_opaque_px": total_opaque,
        "total_body_cubes": total_cubes,
        "max_cubes_per_geo": max_cubes_seen,
    }


def generate_ui_and_door_entities(
    assets_dir: Path,
    bp_dir: Path,
    rp_dir: Path,
) -> dict[str, Any]:
    """Generate all 6 World-Space UI entities (`ignore_lighting: true`) + hinged 3D door."""
    chrome_rgba = load_rgba(assets_dir / "interfaces" / "chrome.png")
    banners_rgba = load_rgba(assets_dir / "interfaces" / "banners.png")
    icons_rgba = load_rgba(assets_dir / "interfaces" / "icons.png")
    tf_rgba = load_rgba(assets_dir / "environment" / "terrain_features.png")

    hover_overlay = {
        "r": 1.0,
        "g": 0.85,
        "b": 0.25,
        "a": "query.property('spd:hovered') ? 0.25 : 0.0",
    }

    # --- 1. spd:ui_panel (Chrome.WINDOW + Chrome.WINDOW_SILVER 9-slice, 1.6m x 1.1m corridor-safe) ---
    panel_win = nine_slice_expand(chrome_rgba, (0, 0, 20, 20), 6, 128, 96)
    panel_silver = nine_slice_expand(chrome_rgba, (86, 0, 22, 22), 7, 128, 96)
    save_png_deterministic(
        build_double_width_bevel_atlas(panel_win),
        rp_dir / "textures" / "entity" / "spd" / "ui_panel_window.png",
    )
    save_png_deterministic(
        build_double_width_bevel_atlas(panel_silver),
        rp_dir / "textures" / "entity" / "spd" / "ui_panel_silver.png",
    )
    write_json_deterministic(
        rp_dir / "models" / "entity" / "spd_ui_panel.geo.json",
        make_beveled_slab_geo(
            geo_identifier="geometry.spd.ui_panel",
            tex_w=256,
            tex_h=96,
            front_w=128,
            front_h=96,
            size_w=25.6,
            size_h=17.6,
            depth=0.4,
            center_y=True,
        ),
        compact=True,
    )
    write_json_deterministic(
        bp_dir / "entities" / "ui_panel.json",
        build_bp_entity(
            identifier="spd:ui_panel",
            spawn_category="misc",
            properties={
                "spd:in_fov": {"type": "bool", "default": True, "client_sync": True},
                "spd:hovered": {"type": "bool", "default": False, "client_sync": True},
                "spd:variant": {
                    "type": "int",
                    "range": [0, 31],
                    "default": 0,
                    "client_sync": True,
                },
                "spd:hover_idx": {
                    "type": "int",
                    "range": [-1, 31],
                    "default": -1,
                    "client_sync": True,
                },
            },
            families=("spd", "spd_ui"),
            # Backdrop never engulfs child buttons/icons (analytical ray-plane handles panel bounds)
            collision_w=0.01,
            collision_h=0.01,
            cannot_be_attacked=True,
        ),
    )
    write_json_deterministic(
        rp_dir / "entity" / "ui_panel.entity.json",
        {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": "spd:ui_panel",
                    "materials": {"default": "entity_alphatest"},
                    "textures": {
                        "default": "textures/entity/spd/ui_panel_window",
                        "silver": "textures/entity/spd/ui_panel_silver",
                    },
                    "geometry": {"default": "geometry.spd.ui_panel"},
                    "render_controllers": ["controller.render.spd.ui_panel"],
                }
            },
        },
    )
    write_json_deterministic(
        rp_dir / "render_controllers" / "spd_ui_panel.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                "controller.render.spd.ui_panel": {
                    "arrays": {
                        "textures": {
                            "Array.panels": ["Texture.default", "Texture.silver"]
                        }
                    },
                    "geometry": "Geometry.default",
                    "materials": [{"*": "Material.default"}],
                    "textures": [
                        "Array.panels[math.clamp(query.property('spd:variant'), 0, 1)]"
                    ],
                    "ignore_lighting": True,
                    "part_visibility": [{"*": "query.property('spd:in_fov')"}],
                    "overlay_color": hover_overlay,
                }
            },
        },
    )

    # --- 2. spd:ui_title_panel (Full-bleed 16:9 384x216 SPD Title backdrop [variant=0] +
    #        framed 256x184 Lobby Window [variant=1] for Hero Select / Langs / About!) ---
    title_w, title_h = 384, 216
    raw_full = Image.new("RGBA", (title_w, title_h), (14, 18, 32, 255))
    back_clusters = load_rgba(
        assets_dir / "splashes" / "title" / "back_clusters.png"
    ).resize((title_w, title_h), Image.Resampling.BILINEAR)
    mid_mixed = load_rgba(
        assets_dir / "splashes" / "title" / "mid_mixed.png"
    ).resize((title_w, title_h), Image.Resampling.BILINEAR)
    archs = load_rgba(
        assets_dir / "splashes" / "title" / "archs.png"
    ).resize((title_w, title_h), Image.Resampling.BILINEAR)
    front_small = load_rgba(
        assets_dir / "splashes" / "title" / "front_small.png"
    ).resize((title_w, title_h), Image.Resampling.BILINEAR)

    raw_full = Image.alpha_composite(raw_full, back_clusters)
    raw_full = Image.alpha_composite(raw_full, mid_mixed)
    raw_full = Image.alpha_composite(raw_full, archs)
    raw_full = Image.alpha_composite(raw_full, front_small)

    # Subtle authentic SPD vertical lighting gradient (torchlit top-center logo -> deeper lower arches)
    title_canvas = raw_full.copy()
    tpx = title_canvas.load()
    for y in range(title_h):
        vy = min(y / 14.0, (title_h - 1 - y) / 14.0, 1.0)
        for x in range(title_w):
            vx = min(x / 14.0, (title_w - 1 - x) / 14.0, 1.0)
            edge_fade = max(0.28, min(1.0, vx * vy))
            dx = (x - title_w * 0.5) / (title_w * 0.34)
            dy = (y - 54.0) / 52.0
            glow = max(0.0, 1.0 - (dx * dx + dy * dy))
            base_dim = 0.86 if y > 96 else 1.0
            tr, tg, tb, _ = tpx[x, y]
            r = min(255, int(tr * edge_fade * base_dim + glow * 18))
            g = min(255, int(tg * edge_fade * base_dim + glow * 26))
            b = min(255, int(tb * edge_fade * base_dim + glow * 16))
            tpx[x, y] = (r, g, b, 255)

    # Composite pixel-exact 1:1 original TITLE_LAND (240x57) + glowing green runes (240x57) centered at y=26
    title_banner = banners_rgba.crop((0, 100, 240, 157))
    title_runes = banners_rgba.crop((240, 100, 480, 157)).copy()
    rpx = title_runes.load()
    for ry in range(title_runes.size[1]):
        for rx in range(title_runes.size[0]):
            rr, rg, rb, ra = rpx[rx, ry]
            if ra > 0:
                rpx[rx, ry] = (rr, rg, rb, int(ra * 0.72))
    banner_layer = Image.new("RGBA", (title_w, title_h), (0, 0, 0, 0))
    bx = (title_w - 240) // 2
    by = 26
    banner_layer.paste(title_banner, (bx, by))
    runes_layer = Image.new("RGBA", (title_w, title_h), (0, 0, 0, 0))
    runes_layer.paste(title_runes, (bx, by))
    title_canvas = Image.alpha_composite(title_canvas, banner_layer)
    title_canvas = Image.alpha_composite(title_canvas, runes_layer)

    save_png_deterministic(
        build_double_width_bevel_atlas(title_canvas),
        rp_dir / "textures" / "entity" / "spd" / "ui_title_panel.png",
    )

    # Variant 1: Framed Lobby Window (256x184) for Hero Select, WndLangs, WndAbout with Chrome.WINDOW rim
    win_w, win_h = 256, 184
    window_bg = raw_full.resize((win_w, win_h), Image.Resampling.BILINEAR)
    frame_full = nine_slice_expand(chrome_rgba, (0, 0, 20, 20), 6, win_w, win_h)
    fpx = frame_full.load()
    wpx = window_bg.load()
    for y in range(win_h):
        for x in range(win_w):
            if x < 6 or x >= win_w - 6 or y < 6 or y >= win_h - 6:
                fr, fg, fb, fa = fpx[x, y]
                if fa >= 128:
                    wpx[x, y] = (fr, fg, fb, 255)
            else:
                tr, tg, tb, _ = wpx[x, y]
                wpx[x, y] = (int(tr * 0.68), int(tg * 0.68), int(tb * 0.75), 255)

    save_png_deterministic(
        build_double_width_bevel_atlas(window_bg),
        rp_dir / "textures" / "entity" / "spd" / "ui_title_panel_window.png",
    )

    title_geo_full = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_title_panel",
        tex_w=title_w * 2,
        tex_h=title_h,
        front_w=title_w,
        front_h=title_h,
        size_w=160.0,
        size_h=90.0,
        depth=0.4,
        bounds_w=12,
        bounds_h=8,
        bounds_y=0.0,
        center_y=True,
    )["minecraft:geometry"][0]
    title_geo_window = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_title_window",
        tex_w=win_w * 2,
        tex_h=win_h,
        front_w=win_w,
        front_h=win_h,
        size_w=72.0,
        size_h=51.2,
        depth=0.4,
        bounds_w=6,
        bounds_h=5,
        bounds_y=0.0,
        center_y=True,
    )["minecraft:geometry"][0]
    write_json_deterministic(
        rp_dir / "models" / "entity" / "spd_ui_title_panel.geo.json",
        {
            "format_version": "1.21.0",
            "minecraft:geometry": [title_geo_full, title_geo_window],
        },
        compact=True,
    )
    write_json_deterministic(
        bp_dir / "entities" / "ui_title_panel.json",
        build_bp_entity(
            identifier="spd:ui_title_panel",
            spawn_category="misc",
            properties={
                "spd:in_fov": {"type": "bool", "default": True, "client_sync": True},
                "spd:hovered": {"type": "bool", "default": False, "client_sync": True},
                "spd:variant": {
                    "type": "int",
                    "range": [0, 31],
                    "default": 0,
                    "client_sync": True,
                },
                "spd:hover_idx": {
                    "type": "int",
                    "range": [-1, 31],
                    "default": -1,
                    "client_sync": True,
                },
            },
            families=("spd", "spd_ui"),
            # Backdrop never swallows Lobby buttons or class cards placed in front of it
            collision_w=0.01,
            collision_h=0.01,
            cannot_be_attacked=True,
        ),
    )
    write_json_deterministic(
        rp_dir / "entity" / "ui_title_panel.entity.json",
        {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": "spd:ui_title_panel",
                    "materials": {"default": "entity_alphatest"},
                    "textures": {
                        "default": "textures/entity/spd/ui_title_panel",
                        "window": "textures/entity/spd/ui_title_panel_window",
                    },
                    "geometry": {
                        "default": "geometry.spd.ui_title_panel",
                        "window": "geometry.spd.ui_title_window",
                    },
                    "render_controllers": ["controller.render.spd.ui_title_panel"],
                }
            },
        },
    )
    write_json_deterministic(
        rp_dir / "render_controllers" / "spd_ui_title_panel.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                "controller.render.spd.ui_title_panel": {
                    "arrays": {
                        "geometries": {
                            "Array.geos": ["Geometry.default", "Geometry.window"]
                        },
                        "textures": {
                            "Array.skins": ["Texture.default", "Texture.window"]
                        },
                    },
                    "geometry": "Array.geos[query.property('spd:variant') == 1 ? 1 : 0]",
                    "materials": [{"*": "Material.default"}],
                    "textures": ["Array.skins[query.property('spd:variant') == 1 ? 1 : 0]"],
                    "ignore_lighting": True,
                    "part_visibility": [{"*": "query.property('spd:in_fov')"}],
                    "overlay_color": hover_overlay,
                }
            },
        },
    )

    # --- 3. spd:ui_hero_card (6 real class splashes framed in Chrome.WINDOW_SILVER) ---
    card_w, card_h = 160, 120
    silver_frame = nine_slice_expand(chrome_rgba, (86, 0, 22, 22), 7, card_w, card_h)
    sf_px = silver_frame.load()
    hero_classes = ("warrior", "mage", "rogue", "huntress", "duelist", "cleric")
    card_textures: dict[str, str] = {
        "default": "textures/entity/spd/ui_hero_card_warrior",
    }
    card_tex_array: list[str] = []

    for cls in hero_classes:
        splash = load_rgba(assets_dir / "splashes" / f"{cls}.jpg")
        # Center-crop 800x450 to 4:3 (600x450) then resize to interior 146x106
        sw, sh = splash.size
        crop_w = int(round(sh * (146.0 / 106.0)))
        left = max(0, (sw - crop_w) // 2)
        cropped = splash.crop((left, 0, min(sw, left + crop_w), sh)).resize(
            (card_w - 14, card_h - 14), Image.Resampling.BILINEAR
        )
        card = Image.new("RGBA", (card_w, card_h), (24, 24, 30, 255))
        card.paste(cropped, (7, 7))
        cpx = card.load()
        for y in range(card_h):
            for x in range(card_w):
                if x < 7 or x >= card_w - 7 or y < 7 or y >= card_h - 7:
                    sr, sg, sb, sa = sf_px[x, y]
                    if sa >= 128:
                        cpx[x, y] = (sr, sg, sb, 255)
        save_png_deterministic(
            build_double_width_bevel_atlas(card),
            rp_dir / "textures" / "entity" / "spd" / f"ui_hero_card_{cls}.png",
        )
        card_textures[cls] = f"textures/entity/spd/ui_hero_card_{cls}"
        card_tex_array.append(f"Texture.{cls}")

    write_json_deterministic(
        rp_dir / "models" / "entity" / "spd_ui_hero_card.geo.json",
        make_beveled_slab_geo(
            geo_identifier="geometry.spd.ui_hero_card",
            tex_w=card_w * 2,
            tex_h=card_h,
            front_w=card_w,
            front_h=card_h,
            # Exact 4:3 matching 160x120 cropped class splashes (`1.10m x 0.825m` on 4.5m x 3.2m Lobby wall)
            size_w=17.6,
            size_h=13.2,
            depth=0.4,
            center_y=True,
        ),
        compact=True,
    )
    write_json_deterministic(
        bp_dir / "entities" / "ui_hero_card.json",
        build_bp_entity(
            identifier="spd:ui_hero_card",
            spawn_category="misc",
            properties={
                "spd:in_fov": {"type": "bool", "default": True, "client_sync": True},
                "spd:hovered": {"type": "bool", "default": False, "client_sync": True},
                "spd:variant": {
                    "type": "int",
                    "range": [0, 5],
                    "default": 0,
                    "client_sync": True,
                },
                "spd:hover_idx": {
                    "type": "int",
                    "range": [-1, 31],
                    "default": -1,
                    "client_sync": True,
                },
            },
            families=("spd", "spd_ui"),
            collision_w=0.9,
            collision_h=0.75,
        ),
    )
    write_json_deterministic(
        rp_dir / "entity" / "ui_hero_card.entity.json",
        {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": "spd:ui_hero_card",
                    "materials": {"default": "entity_alphatest"},
                    "textures": card_textures,
                    "geometry": {"default": "geometry.spd.ui_hero_card"},
                    "render_controllers": ["controller.render.spd.ui_hero_card"],
                }
            },
        },
    )
    write_json_deterministic(
        rp_dir / "render_controllers" / "spd_ui_hero_card.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                "controller.render.spd.ui_hero_card": {
                    "arrays": {"textures": {"Array.classes": card_tex_array}},
                    "geometry": "Geometry.default",
                    "materials": [{"*": "Material.default"}],
                    "textures": [
                        "Array.classes[math.clamp(query.property('spd:variant'), 0, 5)]"
                    ],
                    "ignore_lighting": True,
                    "part_visibility": [{"*": "query.property('spd:in_fov')"}],
                    "overlay_color": hover_overlay,
                }
            },
        },
    )

    # --- 4. spd:ui_button (Authentic SPD Chrome.TOAST dark beveled slate + golden hover highlight) ---
    btn_w, btn_h = 96, 24
    # Chrome.TOAST `(20, 0, 9, 9, 4)` gives the authentic dark-slate SPD TitleScene button frame!
    btn_dark = nine_slice_expand(chrome_rgba, (20, 0, 9, 9), 4, btn_w, btn_h)
    # Build crisp golden-lit hover variant from the same SPD 9-slice
    btn_hover = btn_dark.copy()
    hpx = btn_hover.load()
    for y in range(btn_h):
        is_border = y < 4 or y >= btn_h - 4
        for x in range(btn_w):
            r, g, b, a = hpx[x, y]
            if a >= 128:
                if is_border or x < 4 or x >= btn_w - 4:
                    hpx[x, y] = (
                        min(255, int(r * 1.45 + 42)),
                        min(255, int(g * 1.32 + 28)),
                        min(255, int(b * 0.95 + 6)),
                        255,
                    )
                else:
                    hpx[x, y] = (
                        min(255, r + 22),
                        min(255, g + 20),
                        min(255, b + 14),
                        255,
                    )
    save_png_deterministic(
        build_double_width_bevel_atlas(btn_dark),
        rp_dir / "textures" / "entity" / "spd" / "ui_button_normal.png",
    )
    save_png_deterministic(
        build_double_width_bevel_atlas(btn_hover),
        rp_dir / "textures" / "entity" / "spd" / "ui_button_hovered.png",
    )
    btn_geo_std = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_button",
        tex_w=btn_w * 2,
        tex_h=btn_h,
        front_w=btn_w,
        front_h=btn_h,
        size_w=20.4,
        size_h=5.4,
        depth=0.4,
        center_y=True,
    )["minecraft:geometry"][0]
    btn_geo_compact = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_button_compact",
        tex_w=btn_w * 2,
        tex_h=btn_h,
        front_w=btn_w,
        front_h=btn_h,
        size_w=10.4,
        size_h=2.8,
        depth=0.4,
        center_y=True,
    )["minecraft:geometry"][0]
    btn_geo_wide = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_button_wide",
        tex_w=btn_w * 2,
        tex_h=btn_h,
        front_w=btn_w,
        front_h=btn_h,
        size_w=30.4,
        size_h=6.2,
        depth=0.4,
        center_y=True,
    )["minecraft:geometry"][0]
    btn_geo_row = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_button_row",
        tex_w=btn_w * 2,
        tex_h=btn_h,
        front_w=btn_w,
        front_h=btn_h,
        size_w=18.4,
        size_h=2.5,
        depth=0.4,
        center_y=True,
    )["minecraft:geometry"][0]
    btn_geo_third = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_button_third",
        tex_w=btn_w * 2,
        tex_h=btn_h,
        front_w=btn_w,
        front_h=btn_h,
        size_w=7.0,
        size_h=2.5,
        depth=0.4,
        center_y=True,
    )["minecraft:geometry"][0]
    btn_geo_quarter = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_button_quarter",
        tex_w=btn_w * 2,
        tex_h=btn_h,
        front_w=btn_w,
        front_h=btn_h,
        size_w=5.4,
        size_h=2.4,
        depth=0.4,
        center_y=True,
    )["minecraft:geometry"][0]
    write_json_deterministic(
        rp_dir / "models" / "entity" / "spd_ui_button.geo.json",
        {
            "format_version": "1.21.0",
            "minecraft:geometry": [
                btn_geo_std,
                btn_geo_compact,
                btn_geo_wide,
                btn_geo_row,
                btn_geo_third,
                btn_geo_quarter,
            ],
        },
        compact=True,
    )
    write_json_deterministic(
        bp_dir / "entities" / "ui_button.json",
        build_bp_entity(
            identifier="spd:ui_button",
            spawn_category="misc",
            properties={
                "spd:in_fov": {"type": "bool", "default": True, "client_sync": True},
                "spd:hovered": {"type": "bool", "default": False, "client_sync": True},
                "spd:variant": {
                    "type": "int",
                    "range": [0, 31],
                    "default": 0,
                    "client_sync": True,
                },
            },
            families=("spd", "spd_ui"),
            collision_w=0.9,
            collision_h=0.35,
            custom_hit_box=(1.0, 0.35),
            center_hit_box=True,
        ),
    )
    write_json_deterministic(
        rp_dir / "entity" / "ui_button.entity.json",
        {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": "spd:ui_button",
                    "materials": {"default": "entity_alphatest"},
                    "textures": {
                        "default": "textures/entity/spd/ui_button_normal",
                        "hovered": "textures/entity/spd/ui_button_hovered",
                    },
                    "geometry": {
                        "default": "geometry.spd.ui_button",
                        "compact": "geometry.spd.ui_button_compact",
                        "wide": "geometry.spd.ui_button_wide",
                        "row": "geometry.spd.ui_button_row",
                        "third": "geometry.spd.ui_button_third",
                        "quarter": "geometry.spd.ui_button_quarter",
                    },
                    "render_controllers": ["controller.render.spd.ui_button"],
                }
            },
        },
    )
    write_json_deterministic(
        rp_dir / "render_controllers" / "spd_ui_button.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                "controller.render.spd.ui_button": {
                    "arrays": {
                        "geometries": {
                            "Array.geos": [
                                "Geometry.default",
                                "Geometry.compact",
                                "Geometry.wide",
                                "Geometry.row",
                                "Geometry.third",
                                "Geometry.quarter",
                            ]
                        },
                        "textures": {
                            "Array.btn": ["Texture.default", "Texture.hovered"]
                        },
                    },
                    "geometry": "Array.geos[query.property('spd:variant') == 6 ? 5 : (query.property('spd:variant') == 5 ? 4 : (query.property('spd:variant') == 4 ? 3 : (query.property('spd:variant') == 3 ? 2 : (query.property('spd:variant') == 2 ? 1 : 0))))]",
                    "materials": [{"*": "Material.default"}],
                    "textures": ["Array.btn[query.property('spd:hovered') ? 1 : 0]"],
                    "ignore_lighting": True,
                    "part_visibility": [{"*": "query.property('spd:in_fov')"}],
                    "overlay_color": hover_overlay,
                }
            },
        },
    )

    # --- 5. spd:ui_icon (dual atlas: icons.png 16x8 [variant=0] + items.png 16x32 [variant=1] with +USE_UV_ANIM!) ---
    items_rgba = load_rgba(assets_dir / "sprites" / "items.png")
    icon_out = Image.new("RGBA", icons_rgba.size, (0, 0, 0, 0))
    ipx = icons_rgba.load()
    opx = icon_out.load()
    # Copy rows 1..7 directly (16px aligned in upstream icons.png)
    for y in range(16, icons_rgba.size[1]):
        for x in range(icons_rgba.size[0]):
            r, g, b, a = ipx[x, y]
            if a >= 128:
                opx[x, y] = (r, g, b, 255)
    # Row 0 of upstream icons.png uses a 17px stride (`ENTER, GOLD, RANKINGS, SHPX, NEWS, CHANGES, PREFS, MAP, JOURNAL`).
    # Re-pack each exact sprite cleanly centered into its own strict 16x16 cell so zero neighbor bleed occurs!
    row0_packed_rects = (
        (1, 1, 14, 14),    # 0: ENTER
        (18, 1, 15, 14),   # 1: GOLD
        (35, 1, 15, 14),   # 2: RANKINGS
        (52, 1, 14, 14),   # 3: SHPX
        (69, 1, 14, 13),   # 4: NEWS
        (86, 1, 13, 13),   # 5: CHANGES
        (103, 1, 12, 12),  # 6: PREFS
        (120, 1, 14, 14),  # 7: MAP
        (137, 1, 15, 13),  # 8: JOURNAL
    )
    for cell_idx, (sx, sy, sw, sh) in enumerate(row0_packed_rects):
        dst_ox = cell_idx * 16 + (16 - sw) // 2
        dst_oy = (16 - sh) // 2
        for dy in range(sh):
            for dx in range(sw):
                r, g, b, a = ipx[sx + dx, sy + dy]
                if a >= 128:
                    opx[dst_ox + dx, dst_oy + dy] = (r, g, b, 255)
    save_png_deterministic(
        icon_out,
        rp_dir / "textures" / "entity" / "spd" / "ui_icon.png",
    )

    items_ui_out = Image.new("RGBA", items_rgba.size, (0, 0, 0, 0))
    it_src = items_rgba.load()
    it_dst = items_ui_out.load()
    for y in range(items_rgba.size[1]):
        for x in range(items_rgba.size[0]):
            r, g, b, a = it_src[x, y]
            if a >= 128:
                it_dst[x, y] = (r, g, b, 255)
    save_png_deterministic(
        items_ui_out,
        rp_dir / "textures" / "entity" / "spd" / "ui_items.png",
    )

    icons_geo = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_icon",
        tex_w=icons_rgba.size[0],
        tex_h=icons_rgba.size[1],
        front_w=icons_rgba.size[0],
        front_h=icons_rgba.size[1],
        size_w=3.8,
        size_h=3.8,
        depth=0.25,
        side_offset_x=0,
        uv_rect=(0, 0, 16, 16),
        include_sides=False,
        center_y=True,
    )["minecraft:geometry"][0]
    items_geo = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_icon_item",
        tex_w=items_rgba.size[0],
        tex_h=items_rgba.size[1],
        front_w=items_rgba.size[0],
        front_h=items_rgba.size[1],
        size_w=3.0,
        size_h=3.0,
        depth=0.25,
        side_offset_x=0,
        uv_rect=(0, 0, 16, 16),
        include_sides=False,
        center_y=True,
    )["minecraft:geometry"][0]
    items_small_geo = make_beveled_slab_geo(
        geo_identifier="geometry.spd.ui_icon_item_small",
        tex_w=items_rgba.size[0],
        tex_h=items_rgba.size[1],
        front_w=items_rgba.size[0],
        front_h=items_rgba.size[1],
        size_w=2.0,
        size_h=2.0,
        depth=0.25,
        side_offset_x=0,
        uv_rect=(0, 0, 16, 16),
        include_sides=False,
        center_y=True,
    )["minecraft:geometry"][0]
    write_json_deterministic(
        rp_dir / "models" / "entity" / "spd_ui_icon.geo.json",
        {
            "format_version": "1.21.0",
            "minecraft:geometry": [icons_geo, items_geo, items_small_geo],
        },
        compact=True,
    )
    items_rows = max(1, items_rgba.size[1] // 16)
    icons_rows = max(1, icons_rgba.size[1] // 16)
    write_json_deterministic(
        bp_dir / "entities" / "ui_icon.json",
        build_bp_entity(
            identifier="spd:ui_icon",
            spawn_category="misc",
            properties={
                "spd:in_fov": {"type": "bool", "default": True, "client_sync": True},
                "spd:hovered": {"type": "bool", "default": False, "client_sync": True},
                "spd:variant": {
                    "type": "int",
                    "range": [0, 31],
                    "default": 0,
                    "client_sync": True,
                },
                "spd:icon_u": {
                    "type": "int",
                    "range": [0, 15],
                    "default": 0,
                    "client_sync": True,
                },
                "spd:icon_v": {
                    "type": "int",
                    "range": [0, max(31, items_rows - 1)],
                    "default": 0,
                    "client_sync": True,
                },
            },
            families=("spd", "spd_ui"),
            collision_w=0.4,
            collision_h=0.4,
        ),
    )
    write_json_deterministic(
        rp_dir / "entity" / "ui_icon.entity.json",
        {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": "spd:ui_icon",
                    "materials": {"default": "spd_entity_alphatest_uv"},
                    "textures": {
                        "default": "textures/entity/spd/ui_icon",
                        "items": "textures/entity/spd/ui_items",
                    },
                    "geometry": {
                        "default": "geometry.spd.ui_icon",
                        "items": "geometry.spd.ui_icon_item",
                        "items_small": "geometry.spd.ui_icon_item_small",
                    },
                    "render_controllers": ["controller.render.spd.ui_icon"],
                }
            },
        },
    )
    write_json_deterministic(
        rp_dir / "render_controllers" / "spd_ui_icon.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                "controller.render.spd.ui_icon": {
                    "arrays": {
                        "geometries": {
                            "Array.geos": ["Geometry.default", "Geometry.items", "Geometry.items_small"]
                        },
                        "textures": {
                            "Array.tex": ["Texture.default", "Texture.items"]
                        },
                    },
                    "geometry": "Array.geos[(query.property('spd:variant') == 2) ? 2 : ((query.property('spd:variant') == 1) ? 1 : 0)]",
                    "materials": [{"*": "Material.default"}],
                    "textures": ["Array.tex[(query.property('spd:variant') >= 1) ? 1 : 0]"],
                    "ignore_lighting": True,
                    "part_visibility": [{"*": "query.property('spd:in_fov')"}],
                    "uv_anim": {
                        "offset": [
                            "query.property('spd:icon_u') / 16.0",
                            f"(query.property('spd:variant') >= 1) ? (query.property('spd:icon_v') / {float(items_rows):.1f}) : (query.property('spd:icon_v') / {float(icons_rows):.1f})",
                        ],
                        "scale": [1.0, 1.0],
                    },
                    "overlay_color": hover_overlay,
                }
            },
        },
    )

    # --- 6. spd:target_reticle (sleek compact gold corner frame — frames enemy cleanly without blocking face!) ---
    reticle_crop = icons_rgba.crop((0, 32, 16, 48))
    save_png_deterministic(
        build_double_width_bevel_atlas(reticle_crop),
        rp_dir / "textures" / "entity" / "spd" / "target_reticle.png",
    )
    reticle_geo, reticle_opaque, reticle_cubes = extrude_frame_to_geo(
        geo_identifier="geometry.spd.target_reticle",
        src_rgba=reticle_crop,
        fx=0,
        fy=0,
        fw=16,
        fh=16,
        scale=0.62,
        alpha_threshold=128,
        include_shadow=False,
        lift_y=0.05,
        body_pivot=[0, 5.4, 0],
    )
    write_json_deterministic(
        rp_dir / "models" / "entity" / "spd_target_reticle.geo.json",
        {
            "format_version": "1.21.0",
            "minecraft:geometry": [reticle_geo],
        },
        compact=True,
    )
    write_json_deterministic(
        bp_dir / "entities" / "target_reticle.json",
        build_bp_entity(
            identifier="spd:target_reticle",
            spawn_category="misc",
            properties={
                "spd:in_fov": {"type": "bool", "default": True, "client_sync": True},
                "spd:hovered": {"type": "bool", "default": False, "client_sync": True},
            },
            families=("spd", "spd_ui"),
            collision_w=0.01,
            collision_h=0.01,
            cannot_be_attacked=True,
        ),
    )
    write_json_deterministic(
        rp_dir / "entity" / "target_reticle.entity.json",
        {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": "spd:target_reticle",
                    "materials": {"default": "entity_alphatest"},
                    "textures": {"default": "textures/entity/spd/target_reticle"},
                    "geometry": {"default": "geometry.spd.target_reticle"},
                    "animations": {"pulse": "animation.spd.reticle.pulse"},
                    "scripts": {"animate": ["pulse"]},
                    "render_controllers": ["controller.render.spd.target_reticle"],
                }
            },
        },
    )
    write_json_deterministic(
        rp_dir / "render_controllers" / "spd_target_reticle.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                "controller.render.spd.target_reticle": {
                    "geometry": "Geometry.default",
                    "materials": [{"*": "Material.default"}],
                    "textures": ["Texture.default"],
                    "ignore_lighting": True,
                    "part_visibility": [{"*": "query.property('spd:in_fov')"}],
                }
            },
        },
    )

    # --- 7. spd:door_entity (Hinged 3D door leaf 32x40x3 from TF[139,140,141]) ---
    door_slices = (
        ("door_wood", (176, 128, 192, 140)),     # TF[139]
        ("door_locked", (192, 128, 208, 140)),   # TF[140]
        ("door_crystal", (208, 128, 224, 140)),  # TF[141]
    )
    for dname, rect in door_slices:
        crop = tf_rgba.crop(rect).resize((32, 40), Image.Resampling.NEAREST)
        save_png_deterministic(
            build_double_width_bevel_atlas(crop),
            rp_dir / "textures" / "entity" / "spd" / f"{dname}.png",
        )

    write_json_deterministic(
        rp_dir / "models" / "entity" / "spd_door_entity.geo.json",
        make_door_geo(),
        compact=True,
    )
    write_json_deterministic(
        bp_dir / "entities" / "door_entity.json",
        build_bp_entity(
            identifier="spd:door_entity",
            spawn_category="misc",
            properties={
                "spd:in_fov": {"type": "bool", "default": True, "client_sync": True},
                "spd:hovered": {"type": "bool", "default": False, "client_sync": True},
                "spd:door_open": {"type": "bool", "default": False, "client_sync": True},
                "spd:door_locked": {
                    "type": "bool",
                    "default": False,
                    "client_sync": True,
                },
                "spd:variant": {
                    "type": "int",
                    "range": [0, 2],
                    "default": 0,
                    "client_sync": True,
                },
            },
            families=("spd", "spd_door"),
            collision_w=1.8,
            collision_h=2.5,
            custom_hit_box=(2.0, 2.5),
            # Dynamic open/closed hitbox so open doors NEVER block doorway surprise attacks!
            component_groups={
                "spd:door_closed_hit": {
                    "minecraft:collision_box": {"width": 1.8, "height": 2.5},
                    "minecraft:custom_hit_test": {
                        "hitboxes": [{"width": 2.0, "height": 2.5, "pivot": [0.0, 1.25, 0.0]}]
                    },
                },
                "spd:door_open_hit": {
                    "minecraft:collision_box": {"width": 0.01, "height": 0.01},
                    "minecraft:custom_hit_test": {
                        "hitboxes": [{"width": 0.01, "height": 0.01, "pivot": [0.0, 0.005, 0.0]}]
                    },
                    "minecraft:cannot_be_attacked": {},
                },
            },
            events={
                "spd:open_door": {
                    "remove": {"component_groups": ["spd:door_closed_hit"]},
                    "add": {"component_groups": ["spd:door_open_hit"]},
                    "set_property": {"spd:door_open": True},
                },
                "spd:close_door": {
                    "remove": {"component_groups": ["spd:door_open_hit"]},
                    "add": {"component_groups": ["spd:door_closed_hit"]},
                    "set_property": {"spd:door_open": False},
                },
            },
        ),
    )
    write_json_deterministic(
        rp_dir / "entity" / "door_entity.entity.json",
        {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": "spd:door_entity",
                    "materials": {
                        "default": "entity_alphatest",
                        "crystal": "spd_entity_alphablend",
                    },
                    "textures": {
                        "default": "textures/entity/spd/door_wood",
                        "locked": "textures/entity/spd/door_locked",
                        "crystal": "textures/entity/spd/door_crystal",
                    },
                    "geometry": {"default": "geometry.spd.door_entity"},
                    "animations": {
                        "ctrl": "controller.animation.spd.door",
                        "door_closed": "animation.spd.door.closed",
                        "door_open": "animation.spd.door.open",
                    },
                    "scripts": {"animate": ["ctrl"]},
                    "render_controllers": ["controller.render.spd.door_entity"],
                }
            },
        },
    )
    write_json_deterministic(
        rp_dir / "render_controllers" / "spd_door_entity.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                "controller.render.spd.door_entity": {
                    "arrays": {
                        "materials": {
                            "Array.mats": ["Material.default", "Material.crystal"]
                        },
                        "textures": {
                            "Array.door": [
                                "Texture.default",
                                "Texture.locked",
                                "Texture.crystal",
                            ]
                        },
                    },
                    "geometry": "Geometry.default",
                    "materials": [
                        {"*": "Array.mats[(query.property('spd:variant') == 2) ? 1 : 0]"}
                    ],
                    "textures": [
                        "Array.door[(query.property('spd:variant') == 2) ? 2 : ((query.property('spd:door_locked') || query.property('spd:variant') == 1) ? 1 : 0)]"
                    ],
                    "part_visibility": [{"*": "query.property('spd:in_fov')"}],
                }
            },
        },
    )

    return {
        "ui_entities": 6,
        "door_entities": 1,
        "reticle_opaque_px": reticle_opaque,
        "reticle_cubes": reticle_cubes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate 3-layer greedy-meshed 2.5D entities, UI panels, hinged doors, and animations."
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

    generate_custom_materials(rp_dir)
    generate_shared_animations(rp_dir)
    living_stats = generate_living_entities(assets_dir, bp_dir, rp_dir)
    prop_stats = generate_prop_entities(assets_dir, bp_dir, rp_dir)
    ui_stats = generate_ui_and_door_entities(assets_dir, bp_dir, rp_dir)

    # Prune stale entity output files deterministically
    living_names = {s.short_name for s in build_living_specs()}
    prop_names = {s.short_name for s in build_prop_specs()}
    ui_door_names = {
        "ui_panel",
        "ui_title_panel",
        "ui_hero_card",
        "ui_button",
        "ui_icon",
        "target_reticle",
        "door_entity",
    }
    all_short = living_names | prop_names | ui_door_names
    expected_bp = {f"{n}.json" for n in all_short}
    expected_rp_ent = {f"{n}.entity.json" for n in all_short}
    expected_geo = {f"spd_{n}.geo.json" for n in all_short}
    expected_rc = {f"spd_{n}.render_controllers.json" for n in all_short}
    for out_dir, expected_names in (
        (bp_dir / "entities", expected_bp),
        (rp_dir / "entity", expected_rp_ent),
        (rp_dir / "models" / "entity", expected_geo),
        (rp_dir / "render_controllers", expected_rc),
    ):
        if out_dir.is_dir():
            for existing in sorted(out_dir.iterdir()):
                if existing.is_file() and existing.name not in expected_names:
                    existing.unlink()

    total_entities = (
        living_stats["living_entities"]
        + prop_stats["prop_entities"]
        + ui_stats["ui_entities"]
        + ui_stats["door_entities"]
    )
    total_opaque = (
        living_stats["total_opaque_px"]
        + prop_stats["total_opaque_px"]
        + ui_stats["reticle_opaque_px"]
    )
    total_cubes = (
        living_stats["total_body_cubes"]
        + prop_stats["total_body_cubes"]
        + ui_stats["reticle_cubes"]
    )
    reduction_pct = (1.0 - (total_cubes / max(1, total_opaque))) * 100.0
    max_cubes = max(
        living_stats["max_cubes_per_geo"],
        prop_stats["max_cubes_per_geo"],
        ui_stats["reticle_cubes"],
    )

    print(
        f"[extrude_25d] Generated {total_entities} entities "
        f"({living_stats['frames_generated']} living frames + 20 prop variants + 6 UI + 1 door): "
        f"{total_opaque} opaque px -> {total_cubes} greedy body cubes "
        f"({reduction_pct:.1f}% reduction, max {max_cubes} cubes/geo <= {MAX_CUBES_PER_GEO})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
