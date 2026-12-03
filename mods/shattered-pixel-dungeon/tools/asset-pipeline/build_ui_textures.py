#!/usr/bin/env python3
"""Deterministic M1C Visual, Particle, Fog, Lighting & Camera Preset Pipeline (Bedrock 1.26.60.5).

Preserves 100% of original upstream Shattered Pixel Dungeon v4.0.3 UI & splash art (ZERO cuts):
  - packs/resource_pack/textures/ui/spd/**        (all 21 upstream interfaces + 15 splashes as PNG)
  - packs/resource_pack/textures/particle/spd/**  (damage digits, icons, blood, ooze, splash, leaf, glint, mist)
  - packs/resource_pack/particles/spd_*.particle.json (ALL 8 PARTICLE_IDS)
  - packs/resource_pack/fogs/spd_*.fog.json       (ALL 5 FOG_IDS: distance fixed + volumetric)
  - packs/resource_pack/lighting/global.json
  - packs/behavior_pack/cameras/presets/spd_cinematic.json (`spd:cinematic`, `extend_player_rendering: true`)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from PIL import Image, ImageDraw, ImageFont

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

import fetch_spd_assets  # noqa: E402

# Crisp 5x7 pixel-art bitmap font for 1st-person floating damage popups (`0-9`, `-`, `+`, `!`, `?`, `M`, ` `)
GLYPHS_5X7: dict[str, tuple[str, ...]] = {
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "####.", "#...#", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."),
    "M": ("#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
}
DIGIT_ORDER = "0123456789-+!?M "


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def write_json_deterministic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def save_png_deterministic(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGBA").save(path, format="PNG", compress_level=6, optimize=False)


def build_damage_digit_atlas(ttf_path: Path | None = None) -> Image.Image:
    """Build 256x16 RGBA atlas (16 cells of 16x16) with bold 1px-outlined white SPD pixel glyphs for tinting."""
    atlas = Image.new("RGBA", (256, 16), (0, 0, 0, 0))
    px = atlas.load()
    ttf_font = ImageFont.truetype(str(ttf_path), 14) if (ttf_path and ttf_path.is_file()) else None
    for idx, ch in enumerate(DIGIT_ORDER):
        fg: set[tuple[int, int]] = set()
        if ttf_font is not None and ch != " ":
            scratch = Image.new("L", (24, 24), 0)
            draw = ImageDraw.Draw(scratch)
            bb = ttf_font.getbbox(ch)
            if bb is not None:
                gw = bb[2] - bb[0]
                gh = bb[3] - bb[1]
                dx = (16 - gw) // 2 - bb[0]
                dy = (16 - gh) // 2 - bb[1]
                draw.text((dx, dy), ch, fill=255, font=ttf_font)
                spx = scratch.load()
                for y in range(1, 15):
                    for x in range(1, 15):
                        if spx[x, y] >= 110:
                            fg.add((idx * 16 + x, y))
        else:
            rows = GLYPHS_5X7[ch]
            ox = idx * 16 + 3
            oy = 1
            for ry, row in enumerate(rows):
                for rx, bit in enumerate(row):
                    if bit == "#":
                        for dy in (0, 1):
                            for dx in (0, 1):
                                fg.add((ox + rx * 2 + dx, oy + ry * 2 + dy))
        # Dark 1px outline for sharp readability in dark Sewers
        for x, y in fg:
            for ndy in (-1, 0, 1):
                for ndx in (-1, 0, 1):
                    nx, ny = x + ndx, y + ndy
                    if idx * 16 <= nx < (idx + 1) * 16 and 0 <= ny < 16 and (nx, ny) not in fg:
                        px[nx, ny] = (12, 12, 16, 255)
        for x, y in fg:
            if idx * 16 <= x < (idx + 1) * 16 and 0 <= y < 16:
                px[x, y] = (255, 255, 255, 255)
    return atlas


def build_particle_dot_atlas(rgba_core: tuple[int, int, int, int], rgba_rim: tuple[int, int, int, int], shape: str = "circle") -> Image.Image:
    """Build crisp 16x16 pixel-art particle sprite."""
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for y in range(16):
        for x in range(16):
            dx = x - 7.5
            dy = y - 7.5
            if shape == "star":
                manh = abs(dx) + abs(dy)
                if manh <= 3.5 or (abs(dx) <= 1.2 and abs(dy) <= 6.5) or (abs(dy) <= 1.2 and abs(dx) <= 6.5):
                    px[x, y] = rgba_core
                elif manh <= 5.0:
                    px[x, y] = rgba_rim
            elif shape == "leaf":
                if (dx * 0.9) ** 2 + (dy * 1.4) ** 2 <= 22.0:
                    px[x, y] = rgba_core if (x + y) % 3 != 0 else rgba_rim
            else:
                d2 = dx * dx + dy * dy
                if d2 <= 20.0:
                    px[x, y] = rgba_core
                elif d2 <= 36.0:
                    px[x, y] = rgba_rim
    return img


def build_pack_icon(assets_dir: Path, badge_tint: tuple[int, int, int]) -> Image.Image:
    """Build crisp deterministic 256x256 pixel-art pack_icon.png from real upstream SPD art."""
    # Compose a 32x32 pixel-art emblem from real SPD chrome/items art and scale 8x nearest-neighbor -> 256x256
    base = Image.new("RGBA", (32, 32), (18, 22, 24, 255))
    px = base.load()
    # Ornate dark dungeon border + subtle corner rivets (SPD chrome palette)
    for y in range(32):
        for x in range(32):
            if x in (0, 31) or y in (0, 31):
                px[x, y] = (10, 12, 14, 255)
            elif x in (1, 30) or y in (1, 30):
                px[x, y] = (badge_tint[0], badge_tint[1], badge_tint[2], 255)
            elif x in (2, 29) or y in (2, 29):
                px[x, y] = (44, 52, 56, 255)
            elif (x + y) % 4 == 0:
                px[x, y] = (22, 28, 30, 255)

    icons_path = assets_dir / "interfaces" / "icons.png"
    with Image.open(icons_path) as icons_img:
        icons_rgba = icons_img.convert("RGBA")
        # Iconic SPD SHPX cracked-prism emblem from interfaces/icons.png
        emblem = icons_rgba.crop((64, 48, 80, 64))
        if not emblem.getbbox():
            emblem = icons_rgba.crop((0, 0, 16, 16))
        emblem_24 = emblem.resize((24, 24), Image.Resampling.NEAREST)
        base.alpha_composite(emblem_24, (4, 4))

    return base.resize((256, 256), Image.Resampling.NEAREST)


def build_ui_and_particle_textures(assets_dir: Path, bp_dir: Path, rp_dir: Path) -> dict[str, int]:
    ui_dst = rp_dir / "textures" / "ui" / "spd"
    ui_splashes_dst = ui_dst / "splashes"
    ui_effects_dst = ui_dst / "effects"
    part_dst = rp_dir / "textures" / "particle" / "spd"
    ui_dst.mkdir(parents=True, exist_ok=True)
    ui_splashes_dst.mkdir(parents=True, exist_ok=True)
    ui_effects_dst.mkdir(parents=True, exist_ok=True)
    part_dst.mkdir(parents=True, exist_ok=True)

    # 1. Copy/convert ALL 21 upstream interfaces/*.png intact
    ui_count = 0
    for src in sorted((assets_dir / "interfaces").glob("*.png")):
        with Image.open(src) as im:
            save_png_deterministic(im, ui_dst / src.name)
        ui_count += 1

    # 2. Copy ALL 6 upstream effects/*.png intact (including 128x64 text_icons.png, specks.png, spell_icons.png)
    for src in sorted((assets_dir / "effects").glob("*.png")):
        with Image.open(src) as im:
            save_png_deterministic(im, ui_effects_dst / src.name)
        ui_count += 1

    # 3. Copy/convert ALL 15 upstream splashes/** (converting .jpg -> deterministic .png for Bedrock JSON UI)
    splash_count = 0
    splashes_root = assets_dir / "splashes"
    for src in sorted(splashes_root.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(splashes_root)
        out_rel = rel.with_suffix(".png")
        with Image.open(src) as im:
            save_png_deterministic(im, ui_splashes_dst / out_rel)
        splash_count += 1

    # 4. Copy upstream sprites/items.png into textures/ui/spd/items.png for HUD quickslots/WndBag
    with Image.open(assets_dir / "sprites" / "items.png") as im:
        save_png_deterministic(im, ui_dst / "items.png")
    ui_count += 1

    # 5. Deterministic 256x256 BP & RP pack_icon.png derived from real upstream SPD icons.png
    save_png_deterministic(build_pack_icon(assets_dir, (196, 152, 68)), bp_dir / "pack_icon.png")
    save_png_deterministic(build_pack_icon(assets_dir, (88, 168, 154)), rp_dir / "pack_icon.png")

    # 6. Particle textures (damage_digits, damage_icons from real 128x64 effects/text_icons.png, + 6 elemental FX sprites)
    part_count = 0
    save_png_deterministic(build_damage_digit_atlas(assets_dir / "fonts" / "pixel_font.ttf"), part_dst / "damage_digits.png")
    part_count += 1

    with Image.open(assets_dir / "effects" / "text_icons.png") as text_icons:
        save_png_deterministic(text_icons, part_dst / "damage_icons.png")
    part_count += 1

    fx_sprites: list[tuple[str, Image.Image]] = [
        ("blood_burst.png", build_particle_dot_atlas((210, 32, 36, 255), (128, 16, 20, 255), "circle")),
        ("goo_warn.png", build_particle_dot_atlas((38, 28, 48, 255), (156, 36, 178, 255), "circle")),
        ("water_splash.png", build_particle_dot_atlas((116, 198, 212, 255), (62, 136, 152, 255), "circle")),
        ("grass_leaf.png", build_particle_dot_atlas((74, 158, 68, 255), (42, 104, 46, 255), "leaf")),
        ("secret_glint.png", build_particle_dot_atlas((255, 236, 120, 255), (230, 172, 48, 255), "star")),
        ("chasm_mist.png", build_particle_dot_atlas((42, 48, 56, 200), (22, 26, 32, 140), "circle")),
    ]
    for fname, im in fx_sprites:
        save_png_deterministic(im, part_dst / fname)
        part_count += 1

    return {"ui_textures": ui_count, "splash_textures": splash_count, "particle_textures": part_count}


def build_all_particles(rp_dir: Path) -> int:
    """Generate ALL 8 PARTICLE_IDS (`RP/particles/spd_*.particle.json`)."""
    out_dir = rp_dir / "particles"
    out_dir.mkdir(parents=True, exist_ok=True)

    particles: dict[str, dict[str, Any]] = {
        "spd_damage_digit.particle.json": {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": "spd:damage_digit",
                    "basic_render_parameters": {
                        "material": "particles_alpha",
                        "texture": "textures/particle/spd/damage_digits",
                    },
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 1},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                    "minecraft:emitter_shape_point": {},
                    "minecraft:particle_lifetime_expression": {"max_lifetime": 1.25},
                    "minecraft:particle_initial_speed": 0.72,
                    "minecraft:particle_motion_dynamic": {
                        "linear_acceleration": [0.0, 0.35, 0.0],
                        "linear_drag_coefficient": 2.2,
                    },
                    "minecraft:particle_appearance_billboard": {
                        "size": [0.34, 0.34],
                        "facing_camera_mode": "lookat_xyz",
                        "uv": {
                            "texture_width": 256,
                            "texture_height": 16,
                            "uv": ["math.clamp(math.floor(v.digit), 0, 15) * 16", 0],
                            "uv_size": [16, 16],
                        },
                    },
                    "minecraft:particle_appearance_tinting": {
                        "color": [
                            "v.color_r",
                            "v.color_g",
                            "v.color_b",
                            "1.0 - math.pow(v.particle_age / v.particle_lifetime, 3.0)",
                        ]
                    },
                },
            },
        },
        "spd_damage_icon.particle.json": {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": "spd:damage_icon",
                    "basic_render_parameters": {
                        "material": "particles_alpha",
                        "texture": "textures/particle/spd/damage_icons",
                    },
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 1},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                    "minecraft:emitter_shape_point": {},
                    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.95},
                    "minecraft:particle_initial_speed": 0.65,
                    "minecraft:particle_motion_dynamic": {
                        "linear_acceleration": [0.0, 0.35, 0.0],
                        "linear_drag_coefficient": 2.2,
                    },
                    "minecraft:particle_appearance_billboard": {
                        "size": [0.21, 0.24],
                        "facing_camera_mode": "lookat_xyz",
                        "uv": {
                            "texture_width": 128,
                            "texture_height": 64,
                            "uv": [
                                "(v.icon_id > 0 ? math.mod(math.floor(v.icon_id), 18) : math.clamp(math.floor(v.icon_u), 0, 17)) * 7",
                                "(v.icon_id > 0 ? math.floor(v.icon_id / 18) : math.clamp(math.floor(v.icon_v), 0, 7)) * 8",
                            ],
                            "uv_size": [7, 8],
                        },
                    },
                    "minecraft:particle_appearance_tinting": {
                        "color": [
                            1.0,
                            1.0,
                            1.0,
                            "1.0 - math.pow(v.particle_age / v.particle_lifetime, 3.0)",
                        ]
                    },
                },
            },
        },
        "spd_blood_burst.particle.json": {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": "spd:blood_burst",
                    "basic_render_parameters": {
                        "material": "particles_alpha",
                        "texture": "textures/particle/spd/blood_burst",
                    },
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 8},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.1},
                    "minecraft:emitter_shape_sphere": {"radius": 0.18, "direction": "outwards"},
                    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.4},
                    "minecraft:particle_initial_speed": 1.4,
                    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0.0, -7.5, 0.0]},
                    "minecraft:particle_appearance_billboard": {
                        "size": [0.065, 0.065],
                        "facing_camera_mode": "lookat_xyz",
                        "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]},
                    },
                },
            },
        },
        "spd_goo_warn.particle.json": {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": "spd:goo_warn",
                    "basic_render_parameters": {
                        "material": "particles_alpha",
                        "texture": "textures/particle/spd/goo_warn",
                    },
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 14},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.15},
                    "minecraft:emitter_shape_disc": {"radius": 1.1, "plane_normal": "y", "direction": "inwards"},
                    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.65},
                    "minecraft:particle_initial_speed": 1.5,
                    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0.0, 1.8, 0.0]},
                    "minecraft:particle_appearance_billboard": {
                        "size": [0.16, 0.16],
                        "facing_camera_mode": "lookat_xyz",
                        "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]},
                    },
                },
            },
        },
        "spd_water_splash.particle.json": {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": "spd:water_splash",
                    "basic_render_parameters": {
                        "material": "particles_alpha",
                        "texture": "textures/particle/spd/water_splash",
                    },
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 6},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.1},
                    "minecraft:emitter_shape_disc": {"radius": 0.35, "plane_normal": "y", "direction": "outwards"},
                    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.35},
                    "minecraft:particle_initial_speed": 1.1,
                    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0.0, -6.5, 0.0]},
                    "minecraft:particle_appearance_billboard": {
                        "size": [0.065, 0.065],
                        "facing_camera_mode": "lookat_xyz",
                        "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]},
                    },
                },
            },
        },
        "spd_grass_leaf.particle.json": {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": "spd:grass_leaf",
                    "basic_render_parameters": {
                        "material": "particles_alpha",
                        "texture": "textures/particle/spd/grass_leaf",
                    },
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 7},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.1},
                    "minecraft:emitter_shape_box": {"half_dimensions": [0.4, 0.2, 0.4], "direction": "outwards"},
                    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.55},
                    "minecraft:particle_initial_speed": 0.75,
                    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0.0, -2.5, 0.0], "linear_drag_coefficient": 1.5},
                    "minecraft:particle_appearance_billboard": {
                        "size": [0.07, 0.07],
                        "facing_camera_mode": "lookat_xyz",
                        "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]},
                    },
                },
            },
        },
        "spd_secret_glint.particle.json": {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": "spd:secret_glint",
                    "basic_render_parameters": {
                        "material": "particles_alpha",
                        "texture": "textures/particle/spd/secret_glint",
                    },
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 8},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.15},
                    "minecraft:emitter_shape_sphere": {"radius": 0.45, "direction": "outwards"},
                    "minecraft:particle_lifetime_expression": {"max_lifetime": 0.75},
                    "minecraft:particle_initial_speed": 0.6,
                    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0.0, 0.8, 0.0]},
                    "minecraft:particle_appearance_billboard": {
                        "size": [0.16, 0.16],
                        "facing_camera_mode": "lookat_xyz",
                        "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]},
                    },
                },
            },
        },
        "spd_chasm_mist.particle.json": {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": "spd:chasm_mist",
                    "basic_render_parameters": {
                        "material": "particles_blend",
                        "texture": "textures/particle/spd/chasm_mist",
                    },
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 6},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.2},
                    "minecraft:emitter_shape_box": {"half_dimensions": [0.8, 0.2, 0.8], "direction": [0.0, 1.0, 0.0]},
                    "minecraft:particle_lifetime_expression": {"max_lifetime": 1.6},
                    "minecraft:particle_initial_speed": 0.35,
                    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0.0, 0.15, 0.0]},
                    "minecraft:particle_appearance_billboard": {
                        "size": [0.45, 0.45],
                        "facing_camera_mode": "lookat_xyz",
                        "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]},
                    },
                },
            },
        },
    }

    expected = set(particles.keys())
    for fname, doc in particles.items():
        write_json_deterministic(out_dir / fname, doc)
    for existing in sorted(out_dir.iterdir()):
        if existing.is_file() and existing.name not in expected:
            existing.unlink()
    return len(particles)


def build_all_fogs_and_lighting(rp_dir: Path) -> int:
    """Generate ALL 5 FOG_IDS (`distance.air` fixed + `volumetric`) and `RP/lighting/global.json`."""
    fogs_dir = rp_dir / "fogs"
    fogs_dir.mkdir(parents=True, exist_ok=True)

    fog_specs = (
        ("spd_fog_title_void.fog.json", "spd:fog_title_void", "#000000", 5.8, 8.8, 0.14, [0.0, 0.0, 0.0], [0.24, 0.24, 0.24]),
        ("spd_fog_sewers_normal.fog.json", "spd:fog_sewers_normal", "#0c1411", 10.0, 26.0, 0.035, [0.012, 0.020, 0.017], [0.022, 0.020, 0.022]),
        ("spd_fog_sewers_dark.fog.json", "spd:fog_sewers_dark", "#060908", 5.0, 14.0, 0.075, [0.008, 0.012, 0.011], [0.055, 0.055, 0.058]),
        ("spd_fog_torch.fog.json", "spd:fog_torch", "#151913", 13.0, 32.0, 0.022, [0.018, 0.019, 0.013], [0.016, 0.015, 0.018]),
        ("spd_fog_blind.fog.json", "spd:fog_blind", "#030305", 1.2, 4.2, 0.35, [0.002, 0.002, 0.004], [0.32, 0.32, 0.34]),
    )

    expected = set()
    for fname, fog_id, color, f_start, f_end, max_density, scatter, absorb in fog_specs:
        expected.add(fname)
        doc = {
            "format_version": "1.16.100",
            "minecraft:fog_settings": {
                "description": {"identifier": fog_id},
                "distance": {
                    "air": {
                        "fog_start": f_start,
                        "fog_end": f_end,
                        "fog_color": color,
                        "render_distance_type": "fixed",
                    }
                },
                "volumetric": {
                    "density": {
                        "air": {
                            "max_density": max_density,
                            "uniform": True,
                        }
                    },
                    "media_coefficients": {
                        "air": {
                            "scattering": scatter,
                            "absorption": absorb,
                        }
                    },
                },
            },
        }
        write_json_deterministic(fogs_dir / fname, doc)

    for existing in sorted(fogs_dir.iterdir()):
        if existing.is_file() and existing.name not in expected:
            existing.unlink()

    # RP/lighting/global.json (Bedrock 1.21.80+ Vibrant Visuals / Deferred lighting schema)
    write_json_deterministic(
        rp_dir / "lighting" / "global.json",
        {
            "format_version": "1.21.80",
            "minecraft:lighting_settings": {
                "description": {"identifier": "spd:sewers_lighting"},
                "directional_lights": {
                    "orbital": {
                        "sun": {"illuminance": 1.0, "color": [88, 104, 96]},
                        "moon": {"illuminance": 0.4, "color": [38, 54, 62]},
                    }
                },
                "ambient": {"illuminance": 0.35, "color": [36, 48, 44]},
            },
        },
    )
    return len(fog_specs)


def build_spd_pixel_fonts(assets_dir: Path, rp_dir: Path) -> int:
    """Compile upstream SPD `fonts/pixel_font.ttf` into crisp Bedrock bitmap font atlases.

    Emits:
      - `RP/font/default8.png`  (256x256, 16x16 cells, exact CP437 codepoints)
      - `RP/font/glyph_00.png`  (256x256, 16x16 cells, exact Unicode U+0000..U+00FF)

    Glyphs are rendered crisp with binary alpha and flush-left alignment inside each 16x16 cell
    so Bedrock's proportional font kerner produces authentic Shattered Pixel Dungeon typography
    across ASCII, Spanish (`áéíóúüñ¡¿`), Portuguese (`ãõçâêô`), and French (`àèêëîïôùûç`).
    """
    ttf_path = assets_dir / "fonts" / "pixel_font.ttf"
    if not ttf_path.is_file():
        raise FileNotFoundError(f"Missing upstream SPD pixel font: {ttf_path}")

    # Native pixel-perfect 16px grid of upstream SPD `pixel_font.ttf` (gives 2px bold strokes
    # and distinct 'f' top-hook vs 't' bottom-foot!). Tall uppercase-accented glyphs step down
    # cleanly to 14px / 12px so zero diacritics ever clip at cell borders.
    font_16 = ImageFont.truetype(str(ttf_path), 16)
    font_14 = ImageFont.truetype(str(ttf_path), 14)
    font_12 = ImageFont.truetype(str(ttf_path), 12)
    cell = 16

    def render_glyph_cell(ch: str) -> Image.Image:
        scratch = Image.new("L", (24, 24), 0)
        draw = ImageDraw.Draw(scratch)
        used_font = font_16
        dy = -1  # Aligns size-16 baseline y=15 -> y=14 and descenders [5..17] -> [4..16]
        bbox = used_font.getbbox(ch)
        if bbox is None:
            return Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        gw = bbox[2] - bbox[0]
        gh = bbox[3] - bbox[1]
        if gw > cell - 1 or gh > cell:
            used_font = font_14
            dy = 0
            bbox = used_font.getbbox(ch)
            if bbox is None:
                return Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
            gw = bbox[2] - bbox[0]
            gh = bbox[3] - bbox[1]
        if gw > cell - 1 or gh > cell:
            used_font = font_12
            dy = 1
            bbox = used_font.getbbox(ch)
            if bbox is None:
                return Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        # Clamp vertical placement minimally only if a diacritic/cedilla would clip outside 0..16
        if bbox[1] + dy < 0:
            dy = -bbox[1]
        elif bbox[3] + dy > cell:
            dy = cell - bbox[3]
        draw.text((2 - bbox[0], dy), ch, fill=255, font=used_font)
        # Find tight horizontal bounds of lit pixels after crisp threshold
        spx = scratch.load()
        min_x = 24
        max_x = -1
        for y in range(cell):
            for x in range(24):
                if spx[x, y] >= 100:
                    if x < min_x:
                        min_x = x
                    if x > max_x:
                        max_x = x
        out = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        if max_x < min_x:
            return out
        opx = out.load()
        shift_x = min_x  # flush-left x=0 for Bedrock proportional width scan
        for y in range(cell):
            for x in range(min_x, min(max_x + 1, min_x + cell)):
                if spx[x, y] >= 100:
                    opx[x - shift_x, y] = (255, 255, 255, 255)
        return out

    def build_sheet(codepoint_to_char: list[str | None]) -> Image.Image:
        sheet = Image.new("RGBA", (cell * 16, cell * 16), (0, 0, 0, 0))
        for idx, ch in enumerate(codepoint_to_char):
            if not ch or ch == " " or ord(ch) < 0x20:
                continue
            glyph = render_glyph_cell(ch)
            col = idx % 16
            row = idx // 16
            sheet.paste(glyph, (col * cell, row * cell))
        return sheet

    # 1. default8.png (exact CP437 byte -> Unicode char mapping)
    cp437_chars: list[str | None] = []
    for b in range(256):
        if b < 0x20 or b == 0x7F:
            cp437_chars.append(None)
        else:
            try:
                cp437_chars.append(bytes([b]).decode("cp437"))
            except UnicodeDecodeError:
                cp437_chars.append(None)
    default8_img = build_sheet(cp437_chars)

    # 2. glyph_00.png (exact Unicode U+0000..U+00FF Latin-1 Supplement)
    latin1_chars: list[str | None] = [
        chr(cp) if (0x20 <= cp <= 0x7E or 0xA0 <= cp <= 0xFF) else None
        for cp in range(256)
    ]
    glyph00_img = build_sheet(latin1_chars)

    # 3. glyph_20.png (exact Unicode U+2000..U+20FF general punctuation: •, –, —, …, ‘, ’, “, ”)
    punct_chars: list[str | None] = [
        chr(0x2000 + cp) if (0x2010 <= 0x2000 + cp <= 0x203A) else None
        for cp in range(256)
    ]
    glyph20_img = build_sheet(punct_chars)

    # 4. glyph_25.png (exact Unicode U+2500..U+25FF crisp pixel-art HP bars █░ & floor guides ◆▼▲►)
    glyph25_img = Image.new("RGBA", (cell * 16, cell * 16), (0, 0, 0, 0))
    custom_25: dict[int, tuple[str, ...]] = {
        # U+2588 FULL BLOCK '█' (solid HP bar segment)
        0x88: (
            "........",
            "........",
            "########",
            "########",
            "########",
            "########",
            "########",
            "########",
            "########",
            "########",
            "########",
            "########",
            "........",
            "........",
        ),
        # U+2591 LIGHT SHADE '░' (hollow/depleted HP bar segment)
        0x91: (
            "........",
            "........",
            "########",
            "#......#",
            "#.#..#.#",
            "#......#",
            "#..##..#",
            "#..##..#",
            "#......#",
            "#.#..#.#",
            "#......#",
            "########",
            "........",
            "........",
        ),
        # U+25B2 UP TRIANGLE '▲'
        0xB2: (
            ".........",
            ".........",
            "....#....",
            "...###...",
            "..#####..",
            ".#######.",
            "#########",
            "#########",
            ".........",
            ".........",
        ),
        # U+25BA RIGHT POINTER '►'
        0xBA: (
            ".......",
            "##.....",
            "####...",
            "######.",
            "#######",
            "######.",
            "####...",
            "##.....",
        ),
        # U+25BC DOWN TRIANGLE '▼'
        0xBC: (
            ".........",
            ".........",
            "#########",
            "#########",
            ".#######.",
            "..#####..",
            "...###...",
            "....#....",
            ".........",
            ".........",
        ),
        # U+25C6 BLACK DIAMOND '◆' (walkable tile marker)
        0xC6: (
            ".........",
            "....#....",
            "...###...",
            "..#####..",
            ".#######.",
            "#########",
            ".#######.",
            "..#####..",
            "...###...",
            "....#....",
        ),
    }
    g25px = glyph25_img.load()
    for low_byte, rows in custom_25.items():
        ox = (low_byte % 16) * cell
        oy = (low_byte // 16) * cell
        top_pad = max(0, (cell - len(rows)) // 2)
        for ry, row in enumerate(rows):
            for rx, ch_bit in enumerate(row):
                if ch_bit == "#" and rx < cell and top_pad + ry < cell:
                    g25px[ox + rx, oy + top_pad + ry] = (255, 255, 255, 255)

    font_dir = rp_dir / "font"
    font_dir.mkdir(parents=True, exist_ok=True)
    save_png_deterministic(default8_img, font_dir / "default8.png")
    save_png_deterministic(glyph00_img, font_dir / "glyph_00.png")
    save_png_deterministic(glyph20_img, font_dir / "glyph_20.png")
    save_png_deterministic(glyph25_img, font_dir / "glyph_25.png")
    return 4


def build_camera_presets(bp_dir: Path) -> int:
    """Generate `BP/cameras/presets/spd_cinematic.json` (`spd:cinematic` inheriting `minecraft:free`).

    Empirical BDS 1.26.65.1 note: `minecraft:free` already extends player rendering by default
    since Bedrock 1.20.80+; explicit `extend_player_rendering` is rejected by the non-experimental
    camera preset JSON schema and is omitted so zero experimental toggles are required.
    """
    out_dir = bp_dir / "cameras" / "presets"
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = {
        "format_version": "1.21.40",
        "minecraft:camera_preset": {
            "identifier": "spd:cinematic",
            "inherit_from": "minecraft:free",
            "player_effects": True,
            "listener": "player",
        },
    }
    write_json_deterministic(out_dir / "spd_cinematic.json", doc)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate M1C UI/splash/particle textures, 8 particles, 5 fogs, lighting, and spd:cinematic camera preset."
    )
    parser.add_argument("--cache-dir", type=Path, default=repo_root() / ".cache" / "spd-upstream")
    parser.add_argument("--packs-dir", type=Path, default=repo_root() / "packs")
    args = parser.parse_args(argv)

    cache_dir = args.cache_dir.resolve()
    ok, _ = fetch_spd_assets.verify_cache(cache_dir)
    if not ok:
        rc = fetch_spd_assets.main(["--cache-dir", str(cache_dir)])
        if rc != 0:
            return rc

    assets_dir = cache_dir / "core" / "src" / "main" / "assets"
    packs_dir = args.packs_dir.resolve()
    bp_dir = packs_dir / "behavior_pack"
    rp_dir = packs_dir / "resource_pack"

    tex_stats = build_ui_and_particle_textures(assets_dir, bp_dir, rp_dir)
    font_count = build_spd_pixel_fonts(assets_dir, rp_dir)
    part_count = build_all_particles(rp_dir)
    fog_count = build_all_fogs_and_lighting(rp_dir)
    cam_count = build_camera_presets(bp_dir)

    print(
        f"[build_ui_textures] Generated {tex_stats['ui_textures']} UI textures + "
        f"{tex_stats['splash_textures']} splashes + {tex_stats['particle_textures']} particle sprites + "
        f"{font_count} SPD pixel fonts, "
        f"{part_count} particles, {fog_count} fogs + lighting/global.json, and {cam_count} camera preset."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
