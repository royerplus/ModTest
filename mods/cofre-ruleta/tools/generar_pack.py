"""
Genera todos los archivos JSON del Behavior Pack (BP) y Resource Pack (RP) para 'Cofre Ruleta' v2:
  - Manifests (BP con @minecraft/server 2.6.0 + RP, min_engine_version 1.21.100 para Jigsaw Structures)
  - 5 BLOQUES 3D sólidos (madera, hierro, oro, diamante, amatista):
      * Se ven en 3D real en la hotbar, inventario y mano!
      * 100% sólidos (hitbox exacta 14x14x14, no se pueden atravesar, puedes subirte encima)
      * Se colocan clickeando el piso y miran exactamente hacia ti con `minecraft:placement_direction`
      * Nunca giran solos ni actúan como entidades vivas
      * Sin botón flotante de interactuar (ni aldeano ni "Abrir")
  - 1 bloque invisible sólido de colisión (`cofre_ruleta:colision`) que mantiene el cofre sólido
    mientras corre la animación de apertura/ruleta y desaparece al explotar.
  - Entidad `cofre_ruleta:cofre` (solo existe durante la apertura/animación/explosión):
      * Rotación exacta controlada por propiedad `cofre_ruleta:dir` (0..3) en Molang (jamás gira sola)
      * SIN `minecraft:interact` (fuera el botón flotante)
  - Entidad `cofre_ruleta:ruleta` (5 slots horizontales con grosor blanco, sube con escala y opacidad)
  - Entidad `cofre_ruleta:premio` (ítem grande + nombre con fuente normal y fondo transparente)
  - Partículas custom + textos .lang
"""

import os
import json
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_ROOT = os.path.join(BASE, "mod-cofre-ruleta")
BP = os.path.join(MOD_ROOT, "BP")
RP = os.path.join(MOD_ROOT, "RP")

with open(os.path.join(MOD_ROOT, "items_catalog.json"), "r", encoding="utf-8") as f:
    ITEMS = json.load(f)

CHEST_VARIANTS = [
    {
        "index": 0, "key": "madera", "label": "Cofre Ruleta de Madera", "map_color": "#A8743A",
        "p0": "#FFFFECC2", "p1": "#FFE08F38", "p2": "#008C4512", "exp_mid": "#FFFFB347", "exp_end": "#006E3208"
    },
    {
        "index": 1, "key": "hierro", "label": "Cofre Ruleta de Hierro", "map_color": "#B8C4D4",
        "p0": "#FFFFFFFF", "p1": "#FFC4DCFF", "p2": "#007A96BD", "exp_mid": "#FFDCEEFF", "exp_end": "#005E7394"
    },
    {
        "index": 2, "key": "oro", "label": "Cofre Ruleta de Oro", "map_color": "#F2C94C",
        "p0": "#FFFFFCC8", "p1": "#FFFFD530", "p2": "#00C87C00", "exp_mid": "#FFFFE055", "exp_end": "#00A85B00"
    },
    {
        "index": 3, "key": "diamante", "label": "Cofre Ruleta de Diamante", "map_color": "#4ADBE8",
        "p0": "#FFE8FFFF", "p1": "#FF3DF0FF", "p2": "#000E82B8", "exp_mid": "#FF6CF7FF", "exp_end": "#000A5E8C"
    },
    {
        "index": 4, "key": "amatista", "label": "Cofre Ruleta Amatista", "map_color": "#9B59E0",
        "p0": "#FFF8DCFF", "p1": "#FFC266FF", "p2": "#00691AB0", "exp_mid": "#FFD580FF", "exp_end": "#004B0E85"
    },
]

BP_UUID        = "d4e8a1b2-7c3f-4e91-a210-9f5c8d3e1a01"
BP_DATA_UUID   = "d4e8a1b2-7c3f-4e91-a210-9f5c8d3e1a02"
BP_SCRIPT_UUID = "d4e8a1b2-7c3f-4e91-a210-9f5c8d3e1a03"
RP_UUID        = "e9b4c2d1-6a8e-4f12-b345-8c7d6e5f2b01"
RP_RES_UUID    = "e9b4c2d1-6a8e-4f12-b345-8c7d6e5f2b02"


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


# ─────────────────────────────────────────────────────────────
# 1. MANIFESTS (subimos versión a [1, 1, 0] para reemplazo limpio)
# ─────────────────────────────────────────────────────────────
def build_manifests():
    bp_manifest = {
        "format_version": 2,
        "header": {
            "name": "Cofre Ruleta [BP]",
            "description": "Cofres 3D solidos de 5 texturas, ruleta horizontal estilo hotbar, estructuras tematicas y explosion.",
            "uuid": BP_UUID,
            "version": [1, 1, 0],
            "min_engine_version": [1, 21, 100]
        },
        "modules": [
            {
                "type": "data",
                "uuid": BP_DATA_UUID,
                "version": [1, 1, 0]
            },
            {
                "type": "script",
                "language": "javascript",
                "entry": "scripts/main.js",
                "uuid": BP_SCRIPT_UUID,
                "version": [1, 1, 0]
            }
        ],
        "dependencies": [
            {
                "uuid": RP_UUID,
                "version": [1, 1, 0]
            },
            {
                "module_name": "@minecraft/server",
                "version": "2.6.0"
            }
        ]
    }
    rp_manifest = {
        "format_version": 2,
        "header": {
            "name": "Cofre Ruleta [RP]",
            "description": "Cofres 3D en hotbar y mundo, 5 estructuras tematicas, ruleta de 5 slots y particulas.",
            "uuid": RP_UUID,
            "version": [1, 1, 0],
            "min_engine_version": [1, 21, 100]
        },
        "modules": [
            {
                "type": "resources",
                "uuid": RP_RES_UUID,
                "version": [1, 1, 0]
            }
        ]
    }
    write_json(os.path.join(BP, "manifest.json"), bp_manifest)
    write_json(os.path.join(RP, "manifest.json"), rp_manifest)


# ─────────────────────────────────────────────────────────────
# 2. BLOQUES 3D SOLIDOS PARA LOS 5 COFRES + BLOQUE COLISION INVISIBLE
# ─────────────────────────────────────────────────────────────
def build_chest_blocks():
    # Eliminar los antiguos items planos de BP/items/ para que no choquen los identificadores!
    items_dir = os.path.join(BP, "items")
    if os.path.isdir(items_dir):
        for fn in os.listdir(items_dir):
            if fn.startswith("cofre_") and fn.endswith(".json"):
                os.remove(os.path.join(items_dir, fn))

    # Textura 100% transparente 16x16 para el bloque invisible de colisión
    inv_tex_path = os.path.join(RP, "textures", "cofre_ruleta", "cofres", "invisible.png")
    os.makedirs(os.path.dirname(inv_tex_path), exist_ok=True)
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(inv_tex_path)

    # Modelo de bloque 3D para los 5 cofres (exactamente dentro del cubo [-8..8, 0..16, -8..8]!)
    # Mismo UV exacto 64x64 que las texturas de cofre.
    # Frente del cofre = cara -Z (north). Con `minecraft:placement_direction` (cardinal_direction):
    #   Cuando el jugador mira hacia el NORTE y pone el bloque, bedrock guarda cardinal_direction = 'south'
    #   (o el lado hacia el jugador). Vamos a alinear las 4 rotaciones de forma exacta:
    #   En Bedrock: `cardinal_direction` indica hacia dónde mira el bloque (hacia el jugador):
    #     north -> frente (-Z) -> rotation [0, 0, 0]
    #     east  -> frente (+X) -> rotation [0, 270, 0]
    #     south -> frente (+Z) -> rotation [0, 180, 0]
    #     west  -> frente (-X) -> rotation [0, 90, 0]
    block_chest_geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.cofre_ruleta_bloque",
                    "texture_width": 64,
                    "texture_height": 64,
                    "visible_bounds_width": 2,
                    "visible_bounds_height": 2,
                    "visible_bounds_offset": [0, 0.5, 0]
                },
                "bones": [
                    {
                        "name": "chest",
                        "pivot": [0, 0, 0],
                        "cubes": [
                            {
                                "origin": [-7, 0, -7],
                                "size": [14, 10, 14],
                                "uv": [0, 19]
                            },
                            {
                                "origin": [-7, 9.5, -7],
                                "size": [14, 5, 14],
                                "uv": [0, 0]
                            },
                            {
                                "origin": [-1, 7.5, -8],
                                "size": [2, 4, 1],
                                "uv": [0, 0]
                            }
                        ]
                    }
                ]
            }
        ]
    }
    write_json(os.path.join(RP, "models", "blocks", "cofre_ruleta_bloque.geo.json"), block_chest_geo)

    # Geometría vacía mínima para el bloque invisible de colisión (un cubo diminuto transparente)
    inv_geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.cofre_ruleta_colision",
                    "texture_width": 16,
                    "texture_height": 16,
                    "visible_bounds_width": 1,
                    "visible_bounds_height": 1,
                    "visible_bounds_offset": [0, 0.5, 0]
                },
                "bones": [
                    {
                        "name": "root",
                        "pivot": [0, 0, 0],
                        "cubes": [
                            {
                                "origin": [-0.5, 0, -0.5],
                                "size": [1, 1, 1],
                                "uv": [0, 0]
                            }
                        ]
                    }
                ]
            }
        ]
    }
    write_json(os.path.join(RP, "models", "blocks", "cofre_ruleta_colision.geo.json"), inv_geo)

    # terrain_texture.json (necesario para que los bloques lean sus texturas 3D)
    terrain_tex = {
        "resource_pack_name": "cofre_ruleta",
        "texture_name": "atlas.terrain",
        "padding": 8,
        "num_mip_levels": 4,
        "texture_data": {
            "cofre_ruleta_invisible": {
                "textures": "textures/cofre_ruleta/cofres/invisible"
            }
        }
    }

    # blocks.json en RP para sonidos de madera/piedra al colocar y caminar sobre ellos
    rp_blocks = {
        "format_version": [1, 1, 0],
        "cofre_ruleta:colision": {
            "sound": "wood"
        }
    }

    for v in CHEST_VARIANTS:
        blk_id = f"cofre_ruleta:cofre_{v['key']}"
        tex_key = f"cofre_ruleta_blk_{v['key']}"
        terrain_tex["texture_data"][tex_key] = {
            "textures": f"textures/cofre_ruleta/cofres/cofre_{v['key']}"
        }
        rp_blocks[blk_id] = {
            "sound": "wood" if v["key"] == "madera" else "metal"
        }

        bp_block = {
            "format_version": "1.21.90",
            "minecraft:block": {
                "description": {
                    "identifier": blk_id,
                    "menu_category": {
                        "category": "items"
                    },
                    "traits": {
                        "minecraft:placement_direction": {
                            "enabled_states": ["minecraft:cardinal_direction"],
                            "y_rotation_offset": 180
                        }
                    }
                },
                "components": {
                    "minecraft:display_name": v["label"],
                    "minecraft:geometry": "geometry.cofre_ruleta_bloque",
                    "minecraft:material_instances": {
                        "*": {
                            "texture": tex_key,
                            "render_method": "alpha_test",
                            "face_dimming": True,
                            "ambient_occlusion": False
                        }
                    },
                    "minecraft:collision_box": {
                        "origin": [-7, 0, -7],
                        "size": [14, 14, 14]
                    },
                    "minecraft:selection_box": {
                        "origin": [-7, 0, -7],
                        "size": [14, 14.5, 14]
                    },
                    "minecraft:destructible_by_mining": {
                        "seconds_to_destroy": 1.2
                    },
                    "minecraft:destructible_by_explosion": {
                        "explosion_resistance": 100
                    },
                    "minecraft:light_dampening": 0,
                    "minecraft:map_color": v["map_color"],
                    "minecraft:tick": {
                        "interval_range": [10, 15],
                        "looping": True
                    },
                    "cofre_ruleta:interactivo": {}
                },
                "permutations": [
                    {
                        "condition": "q.block_state('minecraft:cardinal_direction') == 'north'",
                        "components": {
                            "minecraft:transformation": {"rotation": [0, 0, 0]}
                        }
                    },
                    {
                        "condition": "q.block_state('minecraft:cardinal_direction') == 'east'",
                        "components": {
                            "minecraft:transformation": {"rotation": [0, 270, 0]}
                        }
                    },
                    {
                        "condition": "q.block_state('minecraft:cardinal_direction') == 'south'",
                        "components": {
                            "minecraft:transformation": {"rotation": [0, 180, 0]}
                        }
                    },
                    {
                        "condition": "q.block_state('minecraft:cardinal_direction') == 'west'",
                        "components": {
                            "minecraft:transformation": {"rotation": [0, 90, 0]}
                        }
                    }
                ]
            }
        }
        write_json(os.path.join(BP, "blocks", f"cofre_{v['key']}.json"), bp_block)

    # Bloque invisible sólido de colisión (activo mientras el cofre animado está abierto)
    # Lleva minecraft:tick + cofre_ruleta:colision_check para auto-eliminarse si el jugador
    # salió y volvió a entrar al mundo a mitad de una animación!
    bp_colision = {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "cofre_ruleta:colision",
                "menu_category": {
                    "category": "none"
                }
            },
            "components": {
                "minecraft:geometry": "geometry.cofre_ruleta_colision",
                "minecraft:material_instances": {
                    "*": {
                        "texture": "cofre_ruleta_invisible",
                        "render_method": "alpha_test",
                        "face_dimming": False,
                        "ambient_occlusion": False
                    }
                },
                "minecraft:collision_box": {
                    "origin": [-7, 0, -7],
                    "size": [14, 14, 14]
                },
                "minecraft:selection_box": False,
                "minecraft:destructible_by_mining": False,
                "minecraft:destructible_by_explosion": False,
                "minecraft:light_dampening": 0,
                "minecraft:tick": {
                    "interval_range": [20, 30],
                    "looping": True
                },
                "cofre_ruleta:colision_check": {}
            }
        }
    }
    write_json(os.path.join(BP, "blocks", "colision.json"), bp_colision)

    write_json(os.path.join(RP, "textures", "terrain_texture.json"), terrain_tex)
    write_json(os.path.join(RP, "blocks.json"), rp_blocks)

    # Limpiar item_texture.json viejo si existía (ahora son bloques 3D nativos)
    old_item_tex = os.path.join(RP, "textures", "item_texture.json")
    if os.path.exists(old_item_tex):
        os.remove(old_item_tex)


# ─────────────────────────────────────────────────────────────
# 3. ENTIDAD ANIMADA DEL COFRE (solo activa al abrirse — SIN botón interact y rotación fija)
# ─────────────────────────────────────────────────────────────
def build_chest_entity():
    bp_chest = {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "cofre_ruleta:cofre",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "cofre_ruleta:skin": {
                        "type": "int",
                        "range": [0, 4],
                        "default": 0,
                        "client_sync": True
                    },
                    "cofre_ruleta:estado": {
                        "type": "int",
                        "range": [0, 2],
                        "default": 0,
                        "client_sync": True
                    },
                    # Orientación exacta inmutable en Molang:
                    # 0 = north (frente -Z), 1 = east (frente +X), 2 = south (frente +Z), 3 = west (frente -X)
                    "cofre_ruleta:dir": {
                        "type": "int",
                        "range": [0, 3],
                        "default": 0,
                        "client_sync": True
                    }
                }
            },
            "components": {
                "minecraft:type_family": {
                    "family": ["cofre_ruleta", "inanimate"]
                },
                "minecraft:collision_box": {
                    "width": 0.0,
                    "height": 0.0
                },
                "minecraft:health": {
                    "value": 20,
                    "max": 20
                },
                "minecraft:damage_sensor": {
                    "triggers": [{"cause": "all", "deals_damage": "no"}]
                },
                "minecraft:pushable": {
                    "is_pushable": False,
                    "is_pushable_by_piston": False
                },
                "minecraft:knockback_resistance": {
                    "value": 1.0
                },
                "minecraft:fire_immune": {},
                "minecraft:physics": {
                    "has_gravity": False,
                    "has_collision": False
                },
                "minecraft:body_rotation_blocked": {},
                "minecraft:conditional_bandwidth_optimization": {}
            }
        }
    }
    write_json(os.path.join(BP, "entities", "cofre.json"), bp_chest)

    # Modelo de entidad con hueso padre `orient` que fija la dirección exacta por propiedad `cofre_ruleta:dir`
    # y cancela cualquier rotación aleatoria del cuerpo del motor (`-q.body_y_rotation`)!
    chest_geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.cofre_ruleta_cofre",
                    "texture_width": 64,
                    "texture_height": 64,
                    "visible_bounds_width": 3,
                    "visible_bounds_height": 3,
                    "visible_bounds_offset": [0, 1.0, 0]
                },
                "bones": [
                    {
                        "name": "orient",
                        "pivot": [0, 0, 0]
                    },
                    {
                        "name": "chest",
                        "parent": "orient",
                        "pivot": [0, 0, 0],
                        "cubes": [
                            {
                                "origin": [-7, 0, -7],
                                "size": [14, 10, 14],
                                "uv": [0, 19]
                            }
                        ]
                    },
                    {
                        "name": "lid",
                        "parent": "chest",
                        "pivot": [0, 9.5, 7],
                        "cubes": [
                            {
                                "origin": [-7, 9.5, -7],
                                "size": [14, 5, 14],
                                "uv": [0, 0]
                            },
                            {
                                "origin": [-1, 7.5, -8],
                                "size": [2, 4, 1],
                                "uv": [0, 0]
                            }
                        ]
                    }
                ]
            }
        ]
    }
    write_json(os.path.join(RP, "models", "entity", "cofre_ruleta_cofre.geo.json"), chest_geo)

    # En Bedrock entity geo, cuando yaw = 0 la entidad mira hacia SOUTH (+Z) y el frente del modelo
    # está en -Z local (Bedrock rota 180° automáticamente el modelo al renderizar entidades).
    # Por eso `cofre_ruleta:dir` mapea directamente:
    #   0 = south (+Z) -> 0°
    #   1 = west  (-X) -> +90°
    #   2 = north (-Z) -> +180°
    #   3 = east  (+X) -> +270°
    # Y en el servidor además pasamos el mismo yaw exacto a `setRotation({x:0, y:yaw})`!
    chest_anim = {
        "format_version": "1.8.0",
        "animations": {
            "animation.cofre_ruleta.orientar": {
                "loop": True,
                "bones": {
                    "orient": {
                        "rotation": [
                            0,
                            "q.property('cofre_ruleta:dir') * 90 - q.body_y_rotation",
                            0
                        ]
                    }
                }
            },
            "animation.cofre_ruleta.idle": {
                "loop": True,
                "bones": {
                    "chest": {
                        "scale": [1, 1, 1]
                    }
                }
            },
            "animation.cofre_ruleta.open": {
                "loop": "hold_on_last_frame",
                "animation_length": 0.75,
                "bones": {
                    "chest": {
                        "rotation": {
                            "0.0": [0, 0, 0],
                            "0.10": [5, 0, 0],
                            "0.22": [-6, 0, 0],
                            "0.38": [3.5, 0, 0],
                            "0.50": [0, 0, 0]
                        },
                        "position": {
                            "0.0": [0, 0, 0],
                            "0.10": [0, 0, 0],
                            "0.22": {
                                "pre": [0, 3.2, 0],
                                "post": [0, 3.2, 0],
                                "lerp_mode": "catmullrom"
                            },
                            "0.38": [0, 0.4, 0],
                            "0.48": [0, 0, 0]
                        },
                        "scale": {
                            "0.0": [1, 1, 1],
                            "0.10": [1.26, 0.68, 1.22],
                            "0.22": [0.84, 1.38, 0.84],
                            "0.34": [1.04, 0.94, 1.04],
                            "0.46": [1.06, 0.91, 1.06],
                            "0.60": [1, 1, 1]
                        }
                    },
                    "lid": {
                        "rotation": {
                            "0.0": [0, 0, 0],
                            "0.10": [0, 0, 0],
                            "0.32": [-116, 0, 0],
                            "0.44": [-96, 0, 0],
                            "0.56": [-110, 0, 0],
                            "0.66": [-104, 0, 0],
                            "0.75": [-106, 0, 0]
                        }
                    }
                }
            },
            "animation.cofre_ruleta.opened": {
                "loop": True,
                "bones": {
                    "chest": {
                        "rotation": [0, 0, 0],
                        "position": [0, 0, 0],
                        "scale": [1, 1, 1]
                    },
                    "lid": {
                        "rotation": ["-106 + math.sin(q.life_time * 240) * 1.8", 0, 0]
                    }
                }
            },
            "animation.cofre_ruleta.shake": {
                "loop": "hold_on_last_frame",
                "animation_length": 0.65,
                "bones": {
                    "chest": {
                        "rotation": {
                            "0.0": [0, 0, 0],
                            "0.08": [4, 5, -5],
                            "0.16": [-5, -6, 6],
                            "0.24": [6, 7, -7],
                            "0.32": [-7, -8, 8],
                            "0.40": [8, 9, -9],
                            "0.48": [-9, -10, 10],
                            "0.56": [10, 6, -11],
                            "0.65": [0, 0, 0]
                        },
                        "position": {
                            "0.0": [0, 0, 0],
                            "0.15": [0.4, 0.8, 0],
                            "0.30": [-0.5, 1.4, 0],
                            "0.45": [0.5, 2.0, 0],
                            "0.65": [0, 2.5, 0]
                        },
                        "scale": {
                            "0.0": [1, 1, 1],
                            "0.20": [1.08, 1.06, 1.08],
                            "0.40": [1.20, 1.16, 1.20],
                            "0.58": [1.38, 1.32, 1.38],
                            "0.65": [1.55, 1.48, 1.55]
                        }
                    },
                    "lid": {
                        "rotation": {
                            "0.0": [-106, 0, 0],
                            "0.16": [-120, 0, 0],
                            "0.32": [-92, 0, 0],
                            "0.48": [-128, 0, 0],
                            "0.65": [-140, 0, 0]
                        }
                    }
                }
            }
        }
    }
    write_json(os.path.join(RP, "animations", "cofre_ruleta_cofre.animation.json"), chest_anim)

    chest_ac = {
        "format_version": "1.10.0",
        "animation_controllers": {
            "controller.animation.cofre_ruleta.cofre": {
                "initial_state": "cerrado",
                "states": {
                    "cerrado": {
                        "animations": ["idle"],
                        "transitions": [
                            {"abriendo": "q.property('cofre_ruleta:estado') == 1"},
                            {"temblando": "q.property('cofre_ruleta:estado') == 2"}
                        ]
                    },
                    "abriendo": {
                        "animations": ["open"],
                        "transitions": [
                            {"temblando": "q.property('cofre_ruleta:estado') == 2"},
                            {"abierto": "q.any_animation_finished"}
                        ]
                    },
                    "abierto": {
                        "animations": ["opened"],
                        "transitions": [
                            {"temblando": "q.property('cofre_ruleta:estado') == 2"},
                            {"cerrado": "q.property('cofre_ruleta:estado') == 0"}
                        ]
                    },
                    "temblando": {
                        "animations": ["shake"]
                    }
                }
            }
        }
    }
    write_json(os.path.join(RP, "animation_controllers", "cofre_ruleta_cofre.ac.json"), chest_ac)

    chest_rc = {
        "format_version": "1.10.0",
        "render_controllers": {
            "controller.render.cofre_ruleta_cofre": {
                "arrays": {
                    "textures": {
                        "Array.skins": [
                            "Texture.madera",
                            "Texture.hierro",
                            "Texture.oro",
                            "Texture.diamante",
                            "Texture.amatista"
                        ]
                    }
                },
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Array.skins[q.property('cofre_ruleta:skin')]"],
                "overlay_color": {
                    "r": 1.0,
                    "g": 1.0,
                    "b": 1.0,
                    "a": "q.property('cofre_ruleta:estado') == 2 ? math.abs(math.sin(q.life_time * 900)) * 0.75 : 0.0"
                }
            }
        }
    }
    write_json(os.path.join(RP, "render_controllers", "cofre_ruleta_cofre.render_controllers.json"), chest_rc)

    rp_chest = {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "cofre_ruleta:cofre",
                "materials": {"default": "entity_alphatest"},
                "textures": {
                    "madera":   "textures/cofre_ruleta/cofres/cofre_madera",
                    "hierro":   "textures/cofre_ruleta/cofres/cofre_hierro",
                    "oro":      "textures/cofre_ruleta/cofres/cofre_oro",
                    "diamante": "textures/cofre_ruleta/cofres/cofre_diamante",
                    "amatista": "textures/cofre_ruleta/cofres/cofre_amatista"
                },
                "geometry": {"default": "geometry.cofre_ruleta_cofre"},
                "animations": {
                    "orientar": "animation.cofre_ruleta.orientar",
                    "idle":     "animation.cofre_ruleta.idle",
                    "open":     "animation.cofre_ruleta.open",
                    "opened":   "animation.cofre_ruleta.opened",
                    "shake":    "animation.cofre_ruleta.shake",
                    "ctrl":     "controller.animation.cofre_ruleta.cofre"
                },
                "scripts": {
                    "animate": ["orientar", "ctrl"]
                },
                "particle_effects": {
                    "abrir_chispas": "cofre_ruleta:abrir_chispas"
                },
                "render_controllers": ["controller.render.cofre_ruleta_cofre"]
            }
        }
    }
    write_json(os.path.join(RP, "entity", "cofre.entity.json"), rp_chest)


# ─────────────────────────────────────────────────────────────
# 3.5 SET COMPLETO DE PARTÍCULAS TEMÁTICAS POR COLOR DE COFRE
#     (aura, abrir, subida, premio, explosion -> 5 x 5 = 25 partículas)
# ─────────────────────────────────────────────────────────────
def build_idle_aura_particles():
    for v in CHEST_VARIANTS:
        k = v["key"]

        # 1) Aura en reposo (cofre cerrado)
        write_json(os.path.join(RP, "particles", f"aura_{k}.particle.json"), {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": f"cofre_ruleta:aura_{k}",
                    "basic_render_parameters": {
                        "material": "particles_blend",
                        "texture": "textures/cofre_ruleta/particles/sparkle_flipbook"
                    }
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 5},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.2},
                    "minecraft:emitter_shape_box": {
                        "offset": [0, 0.55, 0],
                        "half_dimensions": [0.58, 0.35, 0.58],
                        "direction": ["math.random(-0.18, 0.18)", "math.random(0.65, 1.25)", "math.random(-0.18, 0.18)"]
                    },
                    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.95, 1.55)"},
                    "minecraft:particle_initial_speed": "math.random(0.55, 1.05)",
                    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.18, 0], "linear_drag_coefficient": 1.1},
                    "minecraft:particle_appearance_billboard": {
                        "size": [
                            "(0.11 + variable.particle_random_1 * 0.08) * (1.0 - (v.particle_age / v.particle_lifetime) * 0.45)",
                            "(0.11 + variable.particle_random_1 * 0.08) * (1.0 - (v.particle_age / v.particle_lifetime) * 0.45)"
                        ],
                        "facing_camera_mode": "rotate_xyz",
                        "uv": {
                            "texture_width": 16, "texture_height": 80,
                            "flipbook": {"base_UV": [0, 0], "size_UV": [16, 16], "step_UV": [0, 16], "frames_per_second": 8, "max_frame": 5, "loop": True}
                        }
                    },
                    "minecraft:particle_appearance_tinting": {
                        "color": {
                            "interpolant": "v.particle_age / v.particle_lifetime",
                            "gradient": {"0.0": v["p0"], "0.35": v["p1"], "0.75": v["p1"], "1.0": v["p2"]}
                        }
                    }
                }
            }
        })

        # 2) Apertura de la tapa (ráfaga brillante al abrir el cofre)
        write_json(os.path.join(RP, "particles", f"abrir_{k}.particle.json"), {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": f"cofre_ruleta:abrir_{k}",
                    "basic_render_parameters": {
                        "material": "particles_blend",
                        "texture": "textures/cofre_ruleta/particles/sparkle_flipbook"
                    }
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 28},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.5},
                    "minecraft:emitter_shape_sphere": {
                        "offset": [0, 0.75, 0], "radius": 0.35, "surface_only": False,
                        "direction": ["math.random(-0.85, 0.85)", "math.random(0.85, 1.7)", "math.random(-0.85, 0.85)"]
                    },
                    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.6, 1.2)"},
                    "minecraft:particle_initial_speed": "math.random(2.0, 4.0)",
                    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -1.5, 0], "linear_drag_coefficient": 2.3},
                    "minecraft:particle_appearance_billboard": {
                        "size": ["0.11 + variable.particle_random_1 * 0.14", "0.11 + variable.particle_random_1 * 0.14"],
                        "facing_camera_mode": "rotate_xyz",
                        "uv": {
                            "texture_width": 16, "texture_height": 80,
                            "flipbook": {"base_UV": [0, 0], "size_UV": [16, 16], "step_UV": [0, 16], "frames_per_second": 9, "max_frame": 5, "loop": True}
                        }
                    },
                    "minecraft:particle_appearance_tinting": {
                        "color": {
                            "interpolant": "v.particle_age / v.particle_lifetime",
                            "gradient": {"0.0": "#FFFFFFFF", "0.25": v["p0"], "0.65": v["p1"], "1.0": v["p2"]}
                        }
                    }
                }
            }
        })

        # 3) Subida y giro de la ruleta (orbes brillantes subiendo en el color del cofre)
        write_json(os.path.join(RP, "particles", f"subida_{k}.particle.json"), {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": f"cofre_ruleta:subida_{k}",
                    "basic_render_parameters": {
                        "material": "particles_blend",
                        "texture": "textures/cofre_ruleta/particles/orb_glow"
                    }
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 18},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.4},
                    "minecraft:emitter_shape_box": {
                        "offset": [0, 0.1, 0], "half_dimensions": [0.5, 0.12, 0.5],
                        "direction": ["math.random(-0.15, 0.15)", 1, "math.random(-0.15, 0.15)"]
                    },
                    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 0.9)"},
                    "minecraft:particle_initial_speed": "math.random(1.1, 2.3)",
                    "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 1.7},
                    "minecraft:particle_appearance_billboard": {
                        "size": [
                            "(0.08 + variable.particle_random_1 * 0.09) * (1.0 - (v.particle_age / v.particle_lifetime) * 0.5)",
                            "(0.08 + variable.particle_random_1 * 0.09) * (1.0 - (v.particle_age / v.particle_lifetime) * 0.5)"
                        ],
                        "facing_camera_mode": "rotate_xyz",
                        "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]}
                    },
                    "minecraft:particle_appearance_tinting": {
                        "color": {
                            "interpolant": "v.particle_age / v.particle_lifetime",
                            "gradient": {"0.0": v["p0"], "0.5": v["p1"], "1.0": v["p2"]}
                        }
                    }
                }
            }
        })

        # 4) Estallido al salir el premio ganador
        write_json(os.path.join(RP, "particles", f"premio_{k}.particle.json"), {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": f"cofre_ruleta:premio_{k}",
                    "basic_render_parameters": {
                        "material": "particles_blend",
                        "texture": "textures/cofre_ruleta/particles/sparkle_flipbook"
                    }
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 42},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.5},
                    "minecraft:emitter_shape_sphere": {
                        "offset": [0, 0, 0], "radius": 0.18, "surface_only": True, "direction": "outwards"
                    },
                    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.7, 1.35)"},
                    "minecraft:particle_initial_speed": "math.random(2.6, 5.4)",
                    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -1.8, 0], "linear_drag_coefficient": 2.5},
                    "minecraft:particle_appearance_billboard": {
                        "size": ["0.12 + variable.particle_random_1 * 0.16", "0.12 + variable.particle_random_1 * 0.16"],
                        "facing_camera_mode": "rotate_xyz",
                        "uv": {
                            "texture_width": 16, "texture_height": 80,
                            "flipbook": {"base_UV": [0, 0], "size_UV": [16, 16], "step_UV": [0, 16], "frames_per_second": 10, "max_frame": 5, "loop": True}
                        }
                    },
                    "minecraft:particle_appearance_tinting": {
                        "color": {
                            "interpolant": "v.particle_age / v.particle_lifetime",
                            "gradient": {"0.0": "#FFFFFFFF", "0.25": v["p0"], "0.65": v["p1"], "1.0": v["p2"]}
                        }
                    }
                }
            }
        })

        # 5) Onda expansiva de la explosión final del cofre
        write_json(os.path.join(RP, "particles", f"explosion_{k}.particle.json"), {
            "format_version": "1.10.0",
            "particle_effect": {
                "description": {
                    "identifier": f"cofre_ruleta:explosion_{k}",
                    "basic_render_parameters": {
                        "material": "particles_blend",
                        "texture": "textures/cofre_ruleta/particles/orb_glow"
                    }
                },
                "components": {
                    "minecraft:emitter_rate_instant": {"num_particles": 60},
                    "minecraft:emitter_lifetime_once": {"active_time": 0.4},
                    "minecraft:emitter_shape_sphere": {
                        "offset": [0, 0.5, 0], "radius": 0.28, "surface_only": False, "direction": "outwards"
                    },
                    "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.5, 1.0)"},
                    "minecraft:particle_initial_speed": "math.random(4.2, 8.8)",
                    "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -2.5, 0], "linear_drag_coefficient": 2.9},
                    "minecraft:particle_appearance_billboard": {
                        "size": [
                            "(0.16 + variable.particle_random_1 * 0.20) * (1.0 - (v.particle_age / v.particle_lifetime) * 0.65)",
                            "(0.16 + variable.particle_random_1 * 0.20) * (1.0 - (v.particle_age / v.particle_lifetime) * 0.65)"
                        ],
                        "facing_camera_mode": "rotate_xyz",
                        "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]}
                    },
                    "minecraft:particle_appearance_tinting": {
                        "color": {
                            "interpolant": "v.particle_age / v.particle_lifetime",
                            "gradient": {"0.0": "#FFFFFFFF", "0.25": v["exp_mid"], "0.65": v["p1"], "1.0": v["exp_end"]}
                        }
                    }
                }
            }
        })


# ─────────────────────────────────────────────────────────────
# 4. TEXTOS (.lang)
# ─────────────────────────────────────────────────────────────
def build_lang():
    lines = [
        "entity.cofre_ruleta:cofre.name=Cofre Ruleta",
    ]
    for v in CHEST_VARIANTS:
        lines.append(f"tile.cofre_ruleta:cofre_{v['key']}.name={v['label']}")
        lines.append(f"item.cofre_ruleta:cofre_{v['key']}={v['label']}")
    content = "\n".join(lines) + "\n"
    for loc in ["es_ES.lang", "es_MX.lang", "en_US.lang"]:
        write_text(os.path.join(RP, "texts", loc), content)
    write_json(os.path.join(RP, "texts", "languages.json"), ["es_ES", "es_MX", "en_US"])


if __name__ == "__main__":
    build_manifests()
    build_chest_blocks()
    build_chest_entity()
    build_idle_aura_particles()
    build_lang()
    print("OK: Bloques 3D solidos con custom component + 5 particulas aura de color generados.")
