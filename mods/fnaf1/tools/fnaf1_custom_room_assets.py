"""
Generador completo de assets para el Cajón Secreto, Libro de Obsidiana y Cuarto Negro de Custom Night:

  1. Bloque indestructible `fnaf1:vacio_negro` (#000000 mate sin sombreado para el cuarto negro)
  2. Niebla `fnaf1:custom_void_fog` (#000000 abisal sin costuras)
  3. Partícula `fnaf1:brillo_obsidiana` (destellos violeta/dorado oscuro sobre el marco y teletransporte)
  4. Ítem `fnaf1:libro_custom` (Libro Negro de Obsidiana en mano con textura pixel-art propia)
  5. Entidad 3D `fnaf1:archivador_ent`:
       - Exactamente igual al archivador v9 con cafetera, taza y carpeta arriba
       - Cajón inferior `cajon_inf` animado que sale RÁPIDO (0.24s) con interior hueco de acero
       - Brillo dorado pulsante EXCLUSIVAMENTE sobre el cajón inferior (`geometry.fnaf1_archivador_cajon_glow`)
       - Libro 3D de Obsidiana (`libro_obsidiana`) físicamente dentro de la bandeja del cajón inferior
  6. Entidad hitbox `fnaf1:libro_cajon_hit` (clic izquierdo directo sobre el libro 3D dentro del cajón)
  7. Entidad `fnaf1:panel_custom_fondo`:
       - Panel fijo 16:9 (5.4 x 3.0375 bloques) sin iluminación (`ignore_lighting: true`)
       - Ventana original de FNAF 1 "Customize Night" con nuestros 4 personajes en pixel-art IA
  8. Entidad `fnaf1:panel_custom_num`:
       - Dígitos retro blancos `0`..`20` sincronizados en vivo (`fnaf1:valor`)
  9. Entidades clicables por clic izquierdo:
       - `fnaf1:panel_custom_btn` (`<` y `>`, con destello al pulsar)
       - `fnaf1:panel_custom_ready` (`READY >>`, con destello al pulsar)
 10. Entidad `fnaf1:marco_libro_retorno`:
       - Marco indestructible de acero oscuro + obsidiana flotando detrás del jugador con el libro 3D dentro

Uso:
    python tools/fnaf1_custom_room_assets.py
"""

import copy
import json
import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod-fnaf1"
BP = MOD / "BP"
RP = MOD / "RP"
REF_PORTRAITS = ROOT / "referencia" / "custom_night_portraits_ai.png"
FONT_PATH = ROOT / "referencia" / "vanilla-items" / "minecraft.ttf"


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def load_font(size):
    if FONT_PATH.is_file():
        return ImageFont.truetype(str(FONT_PATH), size)
    return ImageFont.load_default()


# ─────────────────────────────────────────────────────────────
# 1. BLOQUE PURO NEGRO `fnaf1:vacio_negro` + NIEBLA `fnaf1:custom_void_fog`
# ─────────────────────────────────────────────────────────────

def build_void_block_and_fog():
    tex_blk = RP / "textures" / "fnaf1" / "blocks" / "vacio_negro.png"
    tex_blk.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (16, 16), (0, 0, 0, 255)).save(tex_blk)

    # Registrar en terrain_texture.json
    tt_path = RP / "textures" / "terrain_texture.json"
    tt = json.loads(tt_path.read_text(encoding="utf-8"))
    tt.setdefault("texture_data", {})["fnaf1_vacio_negro"] = {
        "textures": "textures/fnaf1/blocks/vacio_negro"
    }
    tt_path.write_text(json.dumps(tt, indent=2, ensure_ascii=False), encoding="utf-8")

    # Bloque BP indestructible totalmente negro sin sombreado ni AO
    write_json(BP / "blocks" / "vacio_negro.json", {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:vacio_negro",
                "menu_category": {"category": "none"},
            },
            "components": {
                "minecraft:display_name": "Vacio Negro Custom Night",
                "minecraft:geometry": "minecraft:geometry.full_block",
                "minecraft:material_instances": {
                    "*": {
                        "texture": "fnaf1_vacio_negro",
                        "render_method": "opaque",
                        "ambient_occlusion": False,
                        "face_dimming": False,
                    }
                },
                "minecraft:collision_box": True,
                "minecraft:selection_box": False,
                "minecraft:destructible_by_mining": False,
                "minecraft:destructible_by_explosion": False,
                "minecraft:light_dampening": 15,
            },
        },
    })

    # Niebla abisal negra pura (mantiene el panel a ~4b y el marco a ~3b 100% nítidos!)
    write_json(RP / "fogs" / "fnaf1_custom_void_fog.json", {
        "format_version": "1.16.100",
        "minecraft:fog_settings": {
            "description": {"identifier": "fnaf1:custom_void_fog"},
            "distance": {
                "air": {
                    "fog_start": 11.0,
                    "fog_end": 19.0,
                    "fog_color": "#000000",
                    "render_distance_type": "fixed",
                }
            },
        },
    })

    # Partícula sutil de obsidiana violeta/oscura para el marco de retorno y teletransporte
    write_json(RP / "particles" / "fnaf1_brillo_obsidiana.particle.json", {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "fnaf1:brillo_obsidiana",
                "basic_render_parameters": {
                    "material": "particles_add",
                    "texture": "textures/fnaf1/particles/polvo",
                },
            },
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": 5},
                "minecraft:emitter_lifetime_once": {"active_time": 0.08},
                "minecraft:emitter_shape_sphere": {"radius": 0.36, "direction": "outwards", "surface_only": False},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.65, 1.35)"},
                "minecraft:particle_initial_speed": "math.random(0.08, 0.28)",
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.22, 0], "linear_drag_coefficient": 1.4},
                "minecraft:particle_appearance_billboard": {
                    "size": ["0.032 + v.particle_random_1 * 0.025", "0.032 + v.particle_random_1 * 0.025"],
                    "facing_camera_mode": "rotate_xyz",
                    "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]},
                },
                "minecraft:particle_appearance_tinting": {
                    "color": [
                        0.68,
                        0.32,
                        1.0,
                        "0.85 * math.sin(180.0 * (v.particle_age / v.particle_lifetime))",
                    ]
                },
            },
        },
    })


# ─────────────────────────────────────────────────────────────
# 2. ÍTEM `fnaf1:libro_custom` (LIBRO NEGRO ESTILO OBSIDIANA)
# ─────────────────────────────────────────────────────────────

def _paint_obsidian_book_item():
    """Ícono pixel-art 32x32 de libro negro estilo obsidiana con vetas moradas y broches oscuros."""
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(1987)

    # Sombra/silueta inclinada estilo ítem libro de Minecraft en 32x32
    # Portada trasera + páginas oscuras + portada delantera de obsidiana cristalina
    d.polygon([(5, 8), (22, 3), (27, 22), (10, 28)], fill=(12, 8, 18, 255))
    # Borde de páginas envejecidas en el canto derecho/inferior
    d.polygon([(11, 27), (26, 21), (26, 24), (11, 30)], fill=(178, 168, 150, 255))
    d.polygon([(12, 28), (25, 22), (25, 23), (12, 29)], fill=(124, 114, 98, 255))
    # Portada principal de obsidiana
    d.polygon([(5, 8), (21, 3), (26, 21), (10, 27)], fill=(20, 14, 30, 255), outline=(44, 28, 66, 255))
    # Lomo más oscuro
    d.polygon([(5, 8), (8, 7), (13, 26), (10, 27)], fill=(10, 7, 16, 255))

    # Vetas cristalinas de obsidiana (púrpura profundo + brillos violeta)
    px = img.load()
    for y in range(4, 27):
        for x in range(6, 26):
            r, g, b, a = px[x, y]
            if a > 200 and r < 50 and b < 70:
                v = rng.random()
                if v < 0.08:
                    px[x, y] = (72, 38, 118, 255)
                elif v < 0.16:
                    px[x, y] = (38, 22, 62, 255)
                elif v < 0.21:
                    px[x, y] = (118, 64, 188, 255)

    # Símbolo / runa central dorada-violeta (emblema Custom Night) + esquineros metálicos
    d.line([(12, 13), (19, 11), (21, 18), (14, 20), (12, 13)], fill=(166, 108, 236, 255), width=1)
    d.rectangle([15, 14, 18, 17], fill=(230, 194, 94, 255))
    # Esquineros de acero dorado oscuro
    for cx, cy in ((20, 4), (24, 20), (10, 25), (6, 9)):
        d.rectangle([cx, cy, cx + 1, cy + 1], fill=(198, 164, 84, 255))
    return img


def build_obsidian_book_item():
    tex_path = RP / "textures" / "fnaf1" / "items" / "libro_custom.png"
    tex_path.parent.mkdir(parents=True, exist_ok=True)
    _paint_obsidian_book_item().save(tex_path)

    it_path = RP / "textures" / "item_texture.json"
    it = json.loads(it_path.read_text(encoding="utf-8"))
    it.setdefault("texture_data", {})["fnaf1_libro_custom"] = {
        "textures": "textures/fnaf1/items/libro_custom"
    }
    it_path.write_text(json.dumps(it, indent=2, ensure_ascii=False), encoding="utf-8")

    write_json(BP / "items" / "libro_custom.json", {
        "format_version": "1.21.50",
        "minecraft:item": {
            "description": {
                "identifier": "fnaf1:libro_custom",
                "menu_category": {"category": "items"},
            },
            "components": {
                "minecraft:icon": "fnaf1_libro_custom",
                "minecraft:display_name": {"value": "§5Libro de Obsidiana §7(Custom Night)"},
                "minecraft:max_stack_size": 1,
                "minecraft:can_destroy_in_creative": False,
                "minecraft:glint": True,
            },
        },
    })


# ─────────────────────────────────────────────────────────────
# 3. TEXTURA + GEOMETRÍA 3D DEL LIBRO DE OBSIDIANA (COMPARTIDA)
# ─────────────────────────────────────────────────────────────

def _paint_obsidian_book_tex_32x32():
    """Atlas 32x32 del libro 3D de obsidiana:
      (0..15, 0..15)  portada obsidiana con vetas violeta + sello dorado
      (16..31, 0..15) lomo obsidiana con bandas doradas
      (0..15, 16..31) páginas envejecidas con líneas
      (16..31, 16..31) interior oscuro de cajón metálico"""
    img = Image.new("RGBA", (32, 32), (16, 12, 24, 255))
    d = ImageDraw.Draw(img)
    rng = random.Random(198799)

    # Portada obsidiana (0..15, 0..15)
    d.rectangle([0, 0, 15, 15], fill=(18, 12, 28, 255))
    px = img.load()
    for y in range(16):
        for x in range(16):
            r = rng.random()
            if r < 0.14:
                px[x, y] = (54, 28, 92, 255)
            elif r < 0.24:
                px[x, y] = (92, 48, 152, 255)
            elif r < 0.30:
                px[x, y] = (142, 82, 218, 255)
            elif r < 0.55:
                px[x, y] = (10, 7, 16, 255)
    # Marco grabado + emblema central dorado + esquineros
    d.rectangle([1, 1, 14, 14], outline=(62, 36, 102, 255))
    d.rectangle([5, 5, 10, 10], outline=(168, 106, 240, 255))
    d.rectangle([7, 7, 8, 8], fill=(236, 196, 86, 255))
    for cx, cy in ((0, 0), (14, 0), (0, 14), (14, 14)):
        d.rectangle([cx, cy, cx + 1, cy + 1], fill=(204, 168, 78, 255))

    # Lomo obsidiana (16..31, 0..15)
    d.rectangle([16, 0, 31, 15], fill=(12, 8, 20, 255))
    for yy in (3, 7, 11):
        d.line([(16, yy), (31, yy)], fill=(196, 160, 74, 255))
        d.line([(16, yy + 1), (31, yy + 1)], fill=(68, 36, 112, 255))

    # Páginas (0..15, 16..31)
    d.rectangle([0, 16, 15, 31], fill=(192, 182, 160, 255))
    for yy in range(17, 31, 2):
        d.line([(0, yy), (15, yy)], fill=(148, 138, 118, 255))

    # Interior acero oscuro del cajón (16..31, 16..31)
    d.rectangle([16, 16, 31, 31], fill=(34, 38, 40, 255))
    d.rectangle([17, 17, 30, 30], fill=(24, 27, 29, 255))
    return img


# ─────────────────────────────────────────────────────────────
# 4. ENTIDAD 3D: ARCHIVADOR ANIMADO (`fnaf1:archivador_ent`)
#    + HITBOX DEL LIBRO EN EL CAJÓN (`fnaf1:libro_cajon_hit`)
# ─────────────────────────────────────────────────────────────

def build_archivador_entity():
    src_tex = Image.open(RP / "textures" / "fnaf1" / "blocks" / "archivador_oficina.png").convert("RGBA")
    book_tex = _paint_obsidian_book_tex_32x32()

    # Atlas 128x64:
    #   [0..63, 0..63]   = textura original exacta del archivador v9 (sin cambiar ni 1 píxel!)
    #   [64..95, 0..31]  = atlas 32x32 del libro 3D de obsidiana + interior oscuro de cajón
    #   [64..95, 32..63] = frente superior con cavidad negra donde se desliza el cajón inferior!
    atlas = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    atlas.paste(src_tex, (0, 0))
    atlas.paste(book_tex, (64, 0))

    # Copiar frente original (0..32, 0..32) a (64..96, 32..64) y oscurecer SOLO la bahía inferior (y=16..31)
    frente_hueco = src_tex.crop((0, 0, 32, 32)).copy()
    df = ImageDraw.Draw(frente_hueco)
    df.rectangle([2, 16, 29, 30], fill=(14, 16, 18, 255))
    df.rectangle([3, 17, 28, 29], fill=(8, 9, 11, 255))
    atlas.paste(frente_hueco, (64, 32))

    ent_tex_dir = RP / "textures" / "fnaf1" / "entity"
    ent_tex_dir.mkdir(parents=True, exist_ok=True)
    atlas.save(ent_tex_dir / "archivador_ent.png")

    # Clonar los cubos originales exactos de `fnaf1_archivador_oficina.geo.json`
    src_geo = json.loads((RP / "models" / "blocks" / "fnaf1_archivador_oficina.geo.json").read_text(encoding="utf-8"))
    src_cubes = copy.deepcopy(src_geo["minecraft:geometry"][0]["bones"][0]["cubes"])

    # Cubo 0 = cuerpo del archivador -> usar `frente_hueco` en cara `north` para ver la cavidad al abrir el cajón inferior!
    cuerpo_cubes = [src_cubes[0]] + src_cubes[2:]
    cuerpo_cubes[0]["uv"]["north"]["uv"] = [64, 32]
    cuerpo_cubes[0]["uv"]["north"]["uv_size"] = [32, 32]

    # Cubo 1 = frente del cajón inferior + bandeja metálica 3D completa que sale al abrirse!
    cajon_frente = src_cubes[1]
    uv_in = {"uv": [80, 16], "uv_size": [16, 16]}
    uv_lado = {"uv": [32, 0], "uv_size": [32, 32]}
    def all_faces(u):
        return {k: dict(u) for k in ("north", "south", "east", "west", "up", "down")}

    cajon_cubes = [
        cajon_frente,
        # Base/piso del cajón (bandeja interior de acero)
        {"origin": [-5.8, 1.4, -6.0], "size": [11.6, 0.7, 9.6], "uv": all_faces(uv_in)},
        # Pared izquierda y derecha del cajón
        {"origin": [-5.8, 2.1, -6.0], "size": [0.7, 4.2, 9.6], "uv": all_faces(uv_lado)},
        {"origin": [5.1, 2.1, -6.0],  "size": [0.7, 4.2, 9.6], "uv": all_faces(uv_lado)},
        # Pared trasera del cajón
        {"origin": [-5.1, 2.1, 2.9],  "size": [10.2, 4.2, 0.7], "uv": all_faces(uv_in)},
    ]

    # Libro 3D de Obsidiana acostado dentro de la bandeja del cajón inferior!
    uv_portada = {"uv": [64, 0], "uv_size": [16, 16]}
    uv_lomo = {"uv": [80, 0], "uv_size": [16, 16]}
    uv_pags = {"uv": [64, 16], "uv_size": [16, 16]}
    libro_cubes = [
        # Tapa inferior de obsidiana
        {"origin": [-3.4, 2.15, -4.8], "size": [6.8, 0.45, 7.6], "uv": all_faces(uv_portada)},
        # Bloque de páginas ligeramente metido hacia adentro
        {"origin": [-3.0, 2.60, -4.4], "size": [6.1, 1.05, 6.8], "uv": all_faces(uv_pags)},
        # Tapa superior de obsidiana
        {"origin": [-3.4, 3.65, -4.8], "size": [6.8, 0.48, 7.6], "uv": all_faces(uv_portada)},
        # Lomo grueso de obsidiana con bandas doradas
        {"origin": [-3.55, 2.15, -4.8], "size": [0.75, 1.98, 7.6], "uv": all_faces(uv_lomo)},
    ]

    # Segunda geometría: SOLO el frente del cajón inferior (+0.15px inflado) para que SOLO el cajón de abajo brille en dorado!
    glow_cube = copy.deepcopy(cajon_frente)
    glow_cube["inflate"] = 0.16

    write_json(RP / "models" / "entity" / "fnaf1_archivador_ent.geo.json", {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.fnaf1_archivador_ent",
                    "texture_width": 128,
                    "texture_height": 64,
                    "visible_bounds_width": 2.4,
                    "visible_bounds_height": 2.4,
                    "visible_bounds_offset": [0, 0.8, 0],
                },
                "bones": [
                    {"name": "orient", "pivot": [0, 0, 0]},
                    {"name": "cuerpo", "parent": "orient", "pivot": [0, 0, 0], "cubes": cuerpo_cubes},
                    {"name": "cajon_inf", "parent": "orient", "pivot": [0, 4.2, -6.0], "cubes": cajon_cubes},
                    {
                        "name": "libro_obsidiana",
                        "parent": "cajon_inf",
                        "pivot": [0, 3.1, -1.0],
                        "rotation": [0, 9, 0],
                        "cubes": libro_cubes,
                    },
                ],
            },
            {
                "description": {
                    "identifier": "geometry.fnaf1_archivador_cajon_glow",
                    "texture_width": 128,
                    "texture_height": 64,
                    "visible_bounds_width": 2.4,
                    "visible_bounds_height": 2.4,
                    "visible_bounds_offset": [0, 0.8, 0],
                },
                "bones": [
                    {"name": "orient", "pivot": [0, 0, 0]},
                    {"name": "cajon_inf", "parent": "orient", "pivot": [0, 4.2, -6.0], "cubes": [glow_cube]},
                ],
            },
        ],
    })

    # Animación de orientación + apertura RÁPIDA y cierre del cajón inferior
    write_json(RP / "animations" / "fnaf1_archivador_ent.animation.json", {
        "format_version": "1.8.0",
        "animations": {
            "animation.fnaf1.archivador_orientar": {
                "loop": True,
                "bones": {
                    "orient": {"rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0]},
                },
            },
            "animation.fnaf1.archivador_cerrado": {
                "loop": True,
                "bones": {
                    "cajon_inf": {"position": [0, 0, 0]},
                },
            },
            "animation.fnaf1.archivador_abrir": {
                "loop": "hold_on_last_frame",
                "animation_length": 0.26,
                "bones": {
                    "cajon_inf": {
                        "position": {
                            "0.0":  [0, 0, 0],
                            "0.18": [0, 0, -9.5],
                            "0.26": [0, 0, -9.0],
                        }
                    }
                },
            },
            "animation.fnaf1.archivador_cerrar": {
                "loop": "hold_on_last_frame",
                "animation_length": 0.22,
                "bones": {
                    "cajon_inf": {
                        "position": {
                            "0.0":  [0, 0, -9.0],
                            "0.22": [0, 0, 0],
                        }
                    }
                },
            },
        },
    })

    write_json(RP / "animation_controllers" / "fnaf1_archivador_ent.animation_controllers.json", {
        "format_version": "1.10.0",
        "animation_controllers": {
            "controller.animation.fnaf1_archivador_ent": {
                "initial_state": "cerrado",
                "states": {
                    "cerrado": {
                        "animations": ["cerrado"],
                        "transitions": [{"abriendo": "q.property('fnaf1:abierto')"}],
                    },
                    "abriendo": {
                        "animations": ["abrir"],
                        "transitions": [{"cerrando": "!q.property('fnaf1:abierto')"}],
                    },
                    "cerrando": {
                        "animations": ["cerrar"],
                        "transitions": [
                            {"abriendo": "q.property('fnaf1:abierto')"},
                            {"cerrado": "q.all_animations_finished"},
                        ],
                    },
                },
            }
        },
    })

    # Render controllers: base (oculta libro si ya fue recogido) + brillo dorado SOLO sobre cajón inferior!
    write_json(RP / "render_controllers" / "fnaf1_archivador_ent.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_archivador_ent": {
                "geometry": "Geometry.default",
                "part_visibility": [
                    {"*": True},
                    {"libro_obsidiana": "q.property('fnaf1:tiene_libro')"},
                ],
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
            },
            "controller.render.fnaf1_archivador_cajon_glow": {
                "geometry": "Geometry.glow",
                "materials": [{"*": "Material.glow"}],
                "textures": ["Texture.default"],
                "ignore_lighting": True,
                "overlay_color": {
                    "r": 1.0,
                    "g": 0.86,
                    "b": 0.20,
                    "a": "v.pulso",
                },
            },
        },
    })

    write_json(RP / "entity" / "archivador_ent.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:archivador_ent",
                "materials": {"default": "entity_alphatest", "glow": "creeper"},
                "textures": {"default": "textures/fnaf1/entity/archivador_ent"},
                "geometry": {
                    "default": "geometry.fnaf1_archivador_ent",
                    "glow": "geometry.fnaf1_archivador_cajon_glow",
                },
                "animations": {
                    "orientar": "animation.fnaf1.archivador_orientar",
                    "cerrado": "animation.fnaf1.archivador_cerrado",
                    "abrir": "animation.fnaf1.archivador_abrir",
                    "cerrar": "animation.fnaf1.archivador_cerrar",
                    "ctrl": "controller.animation.fnaf1_archivador_ent",
                },
                "scripts": {
                    "initialize": ["v.fase = 0.0;", "v.pulso = 0.0;"],
                    "pre_animation": [
                        "v.fase = v.fase + 125.0 * q.delta_time;",
                        "v.pulso = q.property('fnaf1:brillando') ? (0.48 + 0.34 * math.sin(v.fase)) : 0.0;",
                    ],
                    "animate": ["orientar", "ctrl"],
                },
                "render_controllers": [
                    "controller.render.fnaf1_archivador_ent",
                    {"controller.render.fnaf1_archivador_cajon_glow": "q.property('fnaf1:brillando')"},
                ],
            }
        },
    })

    write_json(BP / "entities" / "archivador_ent.json", {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:archivador_ent",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:yaw": {"type": "float", "range": [-180.0, 180.0], "default": 180.0, "client_sync": True},
                    "fnaf1:brillando": {"type": "bool", "default": False, "client_sync": True},
                    "fnaf1:abierto": {"type": "bool", "default": False, "client_sync": True},
                    "fnaf1:tiene_libro": {"type": "bool", "default": True, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_prop", "inanimate"]},
                "minecraft:collision_box": {"width": 0.88, "height": 1.56},
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
            },
        },
    })

    # Hitbox invisible sobre el libro 3D cuando el cajón está abierto (permite clic izquierdo directo en el libro!)
    Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(ent_tex_dir / "invisible_hit.png")
    write_json(RP / "models" / "entity" / "fnaf1_invisible_hit.geo.json", {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_invisible_hit", "texture_width": 8, "texture_height": 8},
            "bones": [{"name": "root", "pivot": [0, 0, 0]}],
        }],
    })
    write_json(RP / "render_controllers" / "fnaf1_invisible_hit.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_invisible_hit": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
            }
        },
    })
    write_json(RP / "entity" / "libro_cajon_hit.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:libro_cajon_hit",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/fnaf1/entity/invisible_hit"},
                "geometry": {"default": "geometry.fnaf1_invisible_hit"},
                "render_controllers": ["controller.render.fnaf1_invisible_hit"],
            }
        },
    })
    write_json(BP / "entities" / "libro_cajon_hit.json", {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:libro_cajon_hit",
                "is_spawnable": False,
                "is_summonable": True,
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_prop", "inanimate"]},
                "minecraft:collision_box": {"width": 0.56, "height": 0.45},
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
            },
        },
    })


# ─────────────────────────────────────────────────────────────
# 5. PANEL INTERACTIVO FIJO DE CUSTOM NIGHT (`fnaf1:panel_custom_*`)
#    Ventana original FNAF 1 "Customize Night" con nuestros 4 personajes en pixel-art IA!
# ─────────────────────────────────────────────────────────────

def _build_panel_fondo_texture():
    """Genera textura 1024x576 estilo FNAF 1 original 'Customize Night' con nuestros 4 retratos pixel-art IA."""
    W, H = 1024, 576
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)

    # Sutiles scanlines CRT ultra oscuras sobre el negro (no rompen el fondo negro, dan sabor CRT FNAF 1)
    for y in range(0, H, 4):
        d.line([(0, y), (W - 1, y)], fill=(8, 8, 12, 255))

    # Marco exterior fino gris/blanco estilo pantalla original
    d.rectangle([8, 8, W - 9, H - 9], outline=(55, 58, 66, 255), width=2)

    # Título superior: "Customize Night"
    f_title = load_font(44)
    title = "Customize Night"
    tb = d.textbbox((0, 0), title, font=f_title)
    tw = tb[2] - tb[0]
    d.text(((W - tw) // 2, 22), title, fill=(244, 246, 250, 255), font=f_title)

    # Cargar nuestros 4 retratos pixel-art generados con IA (2x2 cuadrantes iguales!)
    portraits = []
    if REF_PORTRAITS.is_file():
        src = Image.open(REF_PORTRAITS).convert("RGBA")
        sw, sh = src.size
        hw, hh = sw // 2, sh // 2
        quads = [
            (0, 0, hw, hh),        # Freddy (top-left)
            (hw, 0, sw, hh),       # Bonnie (top-right)
            (0, hh, hw, sh),       # Chica  (bottom-left)
            (hw, hh, sw, sh),      # Foxy   (bottom-right)
        ]
        for q in quads:
            crop = src.crop(q).resize((184, 184), Image.Resampling.NEAREST)
            # Limpiar fondo casi-negro de JPEG a negro puro #000000 para fundirse sin bordes
            px = crop.load()
            for yy in range(184):
                for xx in range(184):
                    r, g, b, a = px[xx, yy]
                    if r < 14 and g < 14 and b < 18:
                        px[xx, yy] = (0, 0, 0, 255)
            portraits.append(crop)

    # 4 Columnas exactas sincronizadas con las coordenadas 3D de botones y números!
    col_xs = [148, 390, 634, 876]
    names = ["Freddy", "Bonnie", "Chica", "Foxy"]
    f_name = load_font(26)
    f_lbl = load_font(18)

    for idx, (cx, name) in enumerate(zip(col_xs, names)):
        # Nombre arriba del retrato
        nb = d.textbbox((0, 0), name, font=f_name)
        nw = nb[2] - nb[0]
        d.text((cx - nw // 2, 92), name, fill=(238, 240, 245, 255), font=f_name)

        # Marco blanco clásico FNAF 1 (192x192 centrado en cx, y=130..322)
        x0, y0, x1, y1 = cx - 96, 130, cx + 96, 322
        d.rectangle([x0, y0, x1, y1], fill=(0, 0, 0, 255), outline=(232, 236, 242, 255), width=4)
        if idx < len(portraits):
            img.paste(portraits[idx], (x0 + 4, y0 + 4))

        # Etiqueta "A.I. Level"
        lb = d.textbbox((0, 0), "A.I. Level", font=f_lbl)
        lw = lb[2] - lb[0]
        d.text((cx - lw // 2, 342), "A.I. Level", fill=(208, 212, 222, 255), font=f_lbl)

    # Zona inferior izquierda: texto clásico de dificultad FNAF 1 ("Easiest ... Hardest")
    f_sub = load_font(18)
    f_tiny = load_font(15)
    d.text((54, 484), "Easiest: 0  -  Hardest: 20", fill=(212, 216, 226, 255), font=f_sub)
    d.text((54, 514), "Click izquierdo en <  >  y  READY", fill=(138, 144, 160, 255), font=f_tiny)

    return img


def _build_num_texture(val):
    """Dígito retro FNAF 1 (96x96) para valores 0..20."""
    img = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = load_font(54)
    txt = str(val)
    bb = d.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = (96 - tw) // 2 - bb[0]
    y = (96 - th) // 2 - bb[1]
    # Sombra suave oscura + número blanco brillante
    d.text((x + 3, y + 3), txt, fill=(24, 24, 30, 220), font=f)
    d.text((x, y), txt, fill=(248, 250, 255, 255), font=f)
    return img


def _build_arrow_texture(direction, lit=False):
    """Botón flecha '<' o '>' estilo FNAF 1 Custom Night (64x72)."""
    img = Image.new("RGBA", (64, 72), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bg = (48, 42, 20, 240) if lit else (12, 12, 16, 235)
    fg = (255, 236, 120, 255) if lit else (238, 242, 248, 255)
    bd = (255, 224, 96, 255) if lit else (216, 220, 230, 255)
    d.rectangle([4, 4, 59, 67], fill=bg, outline=bd, width=4)
    if direction == "left":
        poly = [(44, 14), (16, 36), (44, 58)]
    else:
        poly = [(20, 14), (48, 36), (20, 58)]
    d.polygon(poly, fill=fg)
    return img


def _build_ready_texture(lit=False):
    """Botón 'READY >>' clásico de FNAF 1 (256x84)."""
    img = Image.new("RGBA", (256, 84), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bg = (48, 42, 18, 245) if lit else (10, 10, 14, 235)
    fg = (255, 238, 118, 255) if lit else (246, 248, 255, 255)
    bd = (255, 224, 96, 255) if lit else (228, 232, 240, 255)
    d.rectangle([4, 4, 251, 79], fill=bg, outline=bd, width=4)
    f = load_font(36)
    txt = "READY >>"
    bb = d.textbbox((0, 0), txt, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((256 - tw) // 2 - bb[0], (84 - th) // 2 - bb[1]), txt, fill=fg, font=f)
    return img


def build_custom_panel_entities():
    ent_tex = RP / "textures" / "fnaf1" / "entity"
    ent_tex.mkdir(parents=True, exist_ok=True)

    # 1. PANEL FONDO (`fnaf1:panel_custom_fondo`, 5.4 x 3.0375 bloques = 86.4 x 48.6 geo px!)
    _build_panel_fondo_texture().save(ent_tex / "panel_custom_fondo.png")

    write_json(RP / "models" / "entity" / "fnaf1_panel_custom_fondo.geo.json", {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_panel_custom_fondo",
                "texture_width": 1024,
                "texture_height": 576,
                "visible_bounds_width": 8.0,
                "visible_bounds_height": 5.0,
                "visible_bounds_offset": [0, 1.6, 0],
            },
            "bones": [
                {"name": "orient", "pivot": [0, 0, 0]},
                {
                    "name": "panel",
                    "parent": "orient",
                    "pivot": [0, 0, 0],
                    "cubes": [{
                        "origin": [-43.2, 0.0, -0.4],
                        "size": [86.4, 48.6, 0.8],
                        "uv": {
                            "north": {"uv": [0, 0], "uv_size": [1024, 576]},
                            "south": {"uv": [0, 0], "uv_size": [8, 8]},
                            "east":  {"uv": [0, 0], "uv_size": [8, 8]},
                            "west":  {"uv": [0, 0], "uv_size": [8, 8]},
                            "up":    {"uv": [0, 0], "uv_size": [8, 8]},
                            "down":  {"uv": [0, 0], "uv_size": [8, 8]},
                        },
                    }],
                },
            ],
        }],
    })

    write_json(RP / "animations" / "fnaf1_custom_orient.animation.json", {
        "format_version": "1.8.0",
        "animations": {
            "animation.fnaf1.custom_orientar": {
                "loop": True,
                "bones": {
                    "orient": {"rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0]},
                },
            }
        },
    })

    write_json(RP / "render_controllers" / "fnaf1_panel_custom_fondo.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_panel_custom_fondo": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
                "ignore_lighting": True,
            }
        },
    })

    write_json(RP / "entity" / "panel_custom_fondo.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:panel_custom_fondo",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/fnaf1/entity/panel_custom_fondo"},
                "geometry": {"default": "geometry.fnaf1_panel_custom_fondo"},
                "animations": {"orientar": "animation.fnaf1.custom_orientar"},
                "scripts": {"animate": ["orientar"]},
                "render_controllers": ["controller.render.fnaf1_panel_custom_fondo"],
            }
        },
    })

    write_json(BP / "entities" / "panel_custom_fondo.json", {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:panel_custom_fondo",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:yaw": {"type": "float", "range": [-180.0, 180.0], "default": 0.0, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_custom_ui", "inanimate"]},
                "minecraft:collision_box": {"width": 0.01, "height": 0.01},
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
            },
        },
    })

    # 2. NÚMERO 0..20 (`fnaf1:panel_custom_num`) — 21 texturas nítidas sincronizadas!
    num_dir = ent_tex / "custom_nums"
    num_dir.mkdir(parents=True, exist_ok=True)
    tex_map = {}
    tex_arr = []
    for v in range(21):
        _build_num_texture(v).save(num_dir / f"n{v}.png")
        tex_map[f"n{v}"] = f"textures/fnaf1/entity/custom_nums/n{v}"
        tex_arr.append(f"Texture.n{v}")

    write_json(RP / "models" / "entity" / "fnaf1_panel_custom_num.geo.json", {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_panel_custom_num",
                "texture_width": 96,
                "texture_height": 96,
                "visible_bounds_width": 1.2,
                "visible_bounds_height": 1.2,
                "visible_bounds_offset": [0, 0.3, 0],
            },
            "bones": [
                {"name": "orient", "pivot": [0, 0, 0]},
                {
                    "name": "num",
                    "parent": "orient",
                    "pivot": [0, 0, 0],
                    "cubes": [{
                        "origin": [-3.6, 0.0, -0.1],
                        "size": [7.2, 7.2, 0.2],
                        "uv": {"north": {"uv": [0, 0], "uv_size": [96, 96]}},
                    }],
                },
            ],
        }],
    })

    write_json(RP / "render_controllers" / "fnaf1_panel_custom_num.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_panel_custom_num": {
                "arrays": {"textures": {"Array.nums": tex_arr}},
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Array.nums[q.property('fnaf1:valor')]"],
                "ignore_lighting": True,
            }
        },
    })

    write_json(RP / "entity" / "panel_custom_num.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:panel_custom_num",
                "materials": {"default": "entity_alphatest"},
                "textures": tex_map,
                "geometry": {"default": "geometry.fnaf1_panel_custom_num"},
                "animations": {"orientar": "animation.fnaf1.custom_orientar"},
                "scripts": {"animate": ["orientar"]},
                "render_controllers": ["controller.render.fnaf1_panel_custom_num"],
            }
        },
    })

    write_json(BP / "entities" / "panel_custom_num.json", {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:panel_custom_num",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:yaw": {"type": "float", "range": [-180.0, 180.0], "default": 0.0, "client_sync": True},
                    "fnaf1:valor": {"type": "int", "range": [0, 20], "default": 0, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_custom_ui", "inanimate"]},
                "minecraft:collision_box": {"width": 0.01, "height": 0.01},
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
            },
        },
    })

    # 3. BOTONES FLECHA `<` y `>` (`fnaf1:panel_custom_btn`) — clic izquierdo puro!
    _build_arrow_texture("left", False).save(ent_tex / "custom_btn_izq.png")
    _build_arrow_texture("left", True).save(ent_tex / "custom_btn_izq_lit.png")
    _build_arrow_texture("right", False).save(ent_tex / "custom_btn_der.png")
    _build_arrow_texture("right", True).save(ent_tex / "custom_btn_der_lit.png")

    write_json(RP / "models" / "entity" / "fnaf1_panel_custom_btn.geo.json", {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_panel_custom_btn",
                "texture_width": 64,
                "texture_height": 72,
                "visible_bounds_width": 1.0,
                "visible_bounds_height": 1.0,
                "visible_bounds_offset": [0, 0.25, 0],
            },
            "bones": [
                {"name": "orient", "pivot": [0, 0, 0]},
                {
                    "name": "btn",
                    "parent": "orient",
                    "pivot": [0, 0, 0],
                    "cubes": [{
                        "origin": [-2.5, 0.0, -0.15],
                        "size": [5.0, 5.7, 0.3],
                        "uv": {"north": {"uv": [0, 0], "uv_size": [64, 72]}},
                    }],
                },
            ],
        }],
    })

    write_json(RP / "render_controllers" / "fnaf1_panel_custom_btn.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_panel_custom_btn": {
                "arrays": {
                    "textures": {
                        "Array.btns": [
                            "Texture.izq",
                            "Texture.izq_lit",
                            "Texture.der",
                            "Texture.der_lit",
                        ]
                    }
                },
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Array.btns[q.property('fnaf1:tipo') * 2 + (q.property('fnaf1:flash') ? 1 : 0)]"],
                "ignore_lighting": True,
            }
        },
    })

    write_json(RP / "entity" / "panel_custom_btn.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:panel_custom_btn",
                "materials": {"default": "entity_alphatest"},
                "textures": {
                    "izq": "textures/fnaf1/entity/custom_btn_izq",
                    "izq_lit": "textures/fnaf1/entity/custom_btn_izq_lit",
                    "der": "textures/fnaf1/entity/custom_btn_der",
                    "der_lit": "textures/fnaf1/entity/custom_btn_der_lit",
                },
                "geometry": {"default": "geometry.fnaf1_panel_custom_btn"},
                "animations": {"orientar": "animation.fnaf1.custom_orientar"},
                "scripts": {"animate": ["orientar"]},
                "render_controllers": ["controller.render.fnaf1_panel_custom_btn"],
            }
        },
    })

    write_json(BP / "entities" / "panel_custom_btn.json", {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:panel_custom_btn",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:yaw": {"type": "float", "range": [-180.0, 180.0], "default": 0.0, "client_sync": True},
                    "fnaf1:tipo": {"type": "int", "range": [0, 1], "default": 0, "client_sync": True},
                    "fnaf1:flash": {"type": "bool", "default": False, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_custom_ui", "inanimate"]},
                "minecraft:collision_box": {"width": 0.32, "height": 0.36},
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
            },
        },
    })

    # 4. BOTÓN `READY >>` (`fnaf1:panel_custom_ready`) — clic izquierdo puro!
    _build_ready_texture(False).save(ent_tex / "custom_btn_ready.png")
    _build_ready_texture(True).save(ent_tex / "custom_btn_ready_lit.png")

    write_json(RP / "models" / "entity" / "fnaf1_panel_custom_ready.geo.json", {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_panel_custom_ready",
                "texture_width": 256,
                "texture_height": 84,
                "visible_bounds_width": 2.0,
                "visible_bounds_height": 1.2,
                "visible_bounds_offset": [0, 0.3, 0],
            },
            "bones": [
                {"name": "orient", "pivot": [0, 0, 0]},
                {
                    "name": "ready",
                    "parent": "orient",
                    "pivot": [0, 0, 0],
                    "cubes": [{
                        "origin": [-10.8, 0.0, -0.15],
                        "size": [21.6, 7.1, 0.3],
                        "uv": {"north": {"uv": [0, 0], "uv_size": [256, 84]}},
                    }],
                },
            ],
        }],
    })

    write_json(RP / "render_controllers" / "fnaf1_panel_custom_ready.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_panel_custom_ready": {
                "arrays": {"textures": {"Array.skins": ["Texture.off", "Texture.lit"]}},
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Array.skins[q.property('fnaf1:flash') ? 1 : 0]"],
                "ignore_lighting": True,
            }
        },
    })

    write_json(RP / "entity" / "panel_custom_ready.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:panel_custom_ready",
                "materials": {"default": "entity_alphatest"},
                "textures": {
                    "off": "textures/fnaf1/entity/custom_btn_ready",
                    "lit": "textures/fnaf1/entity/custom_btn_ready_lit",
                },
                "geometry": {"default": "geometry.fnaf1_panel_custom_ready"},
                "animations": {"orientar": "animation.fnaf1.custom_orientar"},
                "scripts": {"animate": ["orientar"]},
                "render_controllers": ["controller.render.fnaf1_panel_custom_ready"],
            }
        },
    })

    write_json(BP / "entities" / "panel_custom_ready.json", {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:panel_custom_ready",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:yaw": {"type": "float", "range": [-180.0, 180.0], "default": 0.0, "client_sync": True},
                    "fnaf1:flash": {"type": "bool", "default": False, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_custom_ui", "inanimate"]},
                "minecraft:collision_box": {"width": 1.35, "height": 0.46},
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
            },
        },
    })


# ─────────────────────────────────────────────────────────────
# 6. MARCO INDESTRUCTIBLE CON LIBRO 3D DETRÁS DEL PANEL (`fnaf1:marco_libro_retorno`)
# ─────────────────────────────────────────────────────────────

def build_return_frame_entity():
    ent_tex = RP / "textures" / "fnaf1" / "entity"
    book_tex = _paint_obsidian_book_tex_32x32()

    # Atlas 64x64:
    #   [0..31, 0..31]   = marco indestructible de acero oscuro + obsidiana + borde dorado
    #   [32..63, 0..31]  = libro 3D de obsidiana (portada/lomo/páginas)
    #   [0..31, 32..63]  = fondo interior del marco (terciopelo negro-violeta)
    atlas = Image.new("RGBA", (64, 64), (10, 8, 16, 255))
    d = ImageDraw.Draw(atlas)
    rng = random.Random(198777)

    # Marco exterior (0..31, 0..31)
    d.rectangle([0, 0, 31, 31], fill=(24, 20, 34, 255))
    px = atlas.load()
    for y in range(32):
        for x in range(32):
            v = rng.randint(-6, 10)
            px[x, y] = (max(0, 26 + v), max(0, 20 + v), max(0, 38 + v * 2), 255)
    d.rectangle([0, 0, 31, 31], outline=(168, 114, 238, 255), width=2)
    d.rectangle([3, 3, 28, 28], outline=(218, 180, 86, 255), width=1)

    # Interior oscuro del marco (0..31, 32..63)
    d.rectangle([0, 32, 31, 63], fill=(10, 6, 18, 255))
    d.rectangle([3, 35, 28, 60], outline=(64, 34, 108, 255), width=1)

    # Libro 3D de obsidiana (32..63, 0..31)
    atlas.paste(book_tex, (32, 0))
    atlas.save(ent_tex / "marco_libro_retorno.png")

    def all_f(u):
        return {k: dict(u) for k in ("north", "south", "east", "west", "up", "down")}

    uv_marco = {"uv": [0, 0], "uv_size": [32, 32]}
    uv_fondo = {"uv": [0, 32], "uv_size": [32, 32]}
    uv_port = {"uv": [32, 0], "uv_size": [16, 16]}
    uv_lomo = {"uv": [48, 0], "uv_size": [16, 16]}
    uv_pags = {"uv": [32, 16], "uv_size": [16, 16]}

    # Marco flotante cuadrado de ~1.1x1.1 bloques + libro 3D de obsidiana montado de frente en el centro!
    marco_cubes = [
        {"origin": [-8.5, 1.5, 0.2],  "size": [17.0, 17.0, 1.2], "uv": all_f(uv_fondo)},
        {"origin": [-9.5, 17.5, -0.8], "size": [19.0, 2.0, 2.4], "uv": all_f(uv_marco)},
        {"origin": [-9.5, 0.5, -0.8],  "size": [19.0, 2.0, 2.4], "uv": all_f(uv_marco)},
        {"origin": [-9.5, 2.5, -0.8],  "size": [2.0, 15.0, 2.4], "uv": all_f(uv_marco)},
        {"origin": [7.5, 2.5, -0.8],   "size": [2.0, 15.0, 2.4], "uv": all_f(uv_marco)},
    ]
    libro_cubes = [
        # Libro 3D montado verticalmente dentro del marco, portada obsidiana mirando al jugador (-Z)!
        {"origin": [-4.4, 5.0, -2.5], "size": [8.8, 10.2, 0.55], "uv": all_f(uv_port)},
        {"origin": [-3.9, 5.4, -1.95], "size": [7.9, 9.4, 1.15], "uv": all_f(uv_pags)},
        {"origin": [-4.4, 5.0, -0.8], "size": [8.8, 10.2, 0.55], "uv": all_f(uv_port)},
        {"origin": [-4.7, 5.0, -2.5], "size": [0.9, 10.2, 2.25], "uv": all_f(uv_lomo)},
    ]

    write_json(RP / "models" / "entity" / "fnaf1_marco_libro_retorno.geo.json", {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_marco_libro_retorno",
                "texture_width": 64,
                "texture_height": 64,
                "visible_bounds_width": 2.0,
                "visible_bounds_height": 2.0,
                "visible_bounds_offset": [0, 0.6, 0],
            },
            "bones": [
                {"name": "orient", "pivot": [0, 0, 0]},
                {"name": "marco", "parent": "orient", "pivot": [0, 10, 0], "cubes": marco_cubes},
                {"name": "libro", "parent": "marco", "pivot": [0, 10, -1.4], "cubes": libro_cubes},
            ],
        }],
    })

    write_json(RP / "animations" / "fnaf1_marco_libro_retorno.animation.json", {
        "format_version": "1.8.0",
        "animations": {
            "animation.fnaf1.marco_flotar": {
                "loop": True,
                "bones": {
                    "orient": {"rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0]},
                    "marco": {"position": [0, "math.sin(q.life_time * 95.0) * 0.45", 0]},
                    "libro": {"rotation": [0, "math.sin(q.life_time * 75.0) * 6.0", 0]},
                },
            }
        },
    })

    write_json(RP / "render_controllers" / "fnaf1_marco_libro_retorno.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_marco_libro_retorno": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
                "ignore_lighting": True,
                "overlay_color": {
                    "r": 0.62,
                    "g": 0.28,
                    "b": 1.0,
                    "a": "0.10 + 0.12 * math.sin(q.life_time * 130.0)",
                },
            }
        },
    })

    write_json(RP / "entity" / "marco_libro_retorno.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:marco_libro_retorno",
                "materials": {"default": "creeper"},
                "textures": {"default": "textures/fnaf1/entity/marco_libro_retorno"},
                "geometry": {"default": "geometry.fnaf1_marco_libro_retorno"},
                "animations": {"flotar": "animation.fnaf1.marco_flotar"},
                "scripts": {"animate": ["flotar"]},
                "render_controllers": ["controller.render.fnaf1_marco_libro_retorno"],
            }
        },
    })

    write_json(BP / "entities" / "marco_libro_retorno.json", {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:marco_libro_retorno",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:yaw": {"type": "float", "range": [-180.0, 180.0], "default": 180.0, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_custom_ui", "inanimate"]},
                "minecraft:collision_box": {"width": 1.15, "height": 1.25},
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
            },
        },
    })


def main():
    build_void_block_and_fog()
    build_obsidian_book_item()
    build_archivador_entity()
    build_custom_panel_entities()
    build_return_frame_entity()
    print("OK: Todos los assets del Cajón Secreto, Libro de Obsidiana y Cuarto Negro Custom Night generados.")


if __name__ == "__main__":
    main()
