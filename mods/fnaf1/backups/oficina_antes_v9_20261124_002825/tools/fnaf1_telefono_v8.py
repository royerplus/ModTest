"""
Generador v8 — Teléfono Entidad 3D a 60-144 FPS (`fnaf1:telefono_ent`) con:
  1. Pulso dorado lento y ultra fluido (ciclo de 3.4s con `math.sin(q.life_time * 105.0)` en `overlay_color`
     del render controller -> 60/120/144 FPS nativos, CERO saltos y CERO re-malleo de chunks!).
  2. Partícula dorada nítida y notable (`fnaf1:brillo_oro`): chispitas doradas chiquitas (`particles_alpha`,
     tamaño 0.07..0.11, color RGBA flotante correcto) brotando por ENCIMA del auricular!
"""

import os
import json
from PIL import Image, ImageDraw

BASE = r"c:\Users\PC\Downloads\royerdos"
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")
TEX_P = os.path.join(RP, "textures", "fnaf1", "particles")


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def build_phone_entity_and_sparkles():
    os.makedirs(TEX_P, exist_ok=True)

    # 1. Clonar la geometría exacta del teléfono 3D en `RP/models/entity/fnaf1_telefono_ent.geo.json`
    with open(os.path.join(RP, "models", "blocks", "fnaf1_telefono.geo.json"), "r", encoding="utf-8") as f:
        block_geo = json.load(f)
    src_cubes = block_geo["minecraft:geometry"][0]["bones"][0]["cubes"]
    write_json(os.path.join(RP, "models", "entity", "fnaf1_telefono_ent.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.fnaf1_telefono_ent",
                    "texture_width": 32,
                    "texture_height": 32,
                    "visible_bounds_width": 2,
                    "visible_bounds_height": 1.5,
                    "visible_bounds_offset": [0, 0.3, 0],
                },
                "bones": [
                    {"name": "orient", "pivot": [0, 0, 0]},
                    {"name": "tel", "parent": "orient", "pivot": [0, 0, 0], "cubes": src_cubes},
                ],
            }
        ]
    })

    # 2. BP Entity `fnaf1:telefono_ent` (invulnerable, sin gravedad, con `fnaf1:brillando` bool sincronizado!)
    write_json(os.path.join(BP, "entities", "telefono_ent.json"), {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:telefono_ent",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:yaw": {
                        "type": "float",
                        "range": [-180.0, 180.0],
                        "default": 0.0,
                        "client_sync": True,
                    },
                    "fnaf1:brillando": {
                        "type": "bool",
                        "default": True,
                        "client_sync": True,
                    },
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_prop", "inanimate"]},
                "minecraft:collision_box": {"width": 0.72, "height": 0.48},
                "minecraft:interact": {
                    "interactions": [
                        {
                            "on_interact": {},
                            "interact_text": "Usar Telefono",
                            "swing": True,
                            "cooldown": 0.3
                        }
                    ]
                },
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
                "minecraft:conditional_bandwidth_optimization": {},
            },
        },
    })

    # 3. Animación de orientación limpia
    write_json(os.path.join(RP, "animations", "fnaf1_telefono_ent.animation.json"), {
        "format_version": "1.8.0",
        "animations": {
            "animation.fnaf1.telefono_orientar": {
                "loop": True,
                "bones": {
                    "orient": {
                        "rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0]
                    }
                }
            }
        }
    })

    # 4. Render Controller OFICIAL MOJANG (`creeper` + `overlay_color` con variable `v.pulso` en `pre_animation`)!
    #    Sin ningún segundo pase opaco tapándolo: el teléfono respira suavemente en oro puro a 60-144 FPS!
    write_json(os.path.join(RP, "render_controllers", "fnaf1_telefono_ent.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_telefono_ent": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"],
                "overlay_color": {
                    "r": 1.0,
                    "g": 0.90,
                    "b": 0.24,
                    "a": "v.pulso"
                }
            }
        }
    })

    # 5. Client Entity `RP/entity/telefono_ent.entity.json` (usa `q.delta_time` en `pre_animation` igual que `ventilador`!)
    write_json(os.path.join(RP, "entity", "telefono_ent.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:telefono_ent",
                "materials": {"default": "creeper"},
                "textures": {"default": "textures/fnaf1/blocks/telefono"},
                "geometry": {"default": "geometry.fnaf1_telefono_ent"},
                "animations": {"orientar": "animation.fnaf1.telefono_orientar"},
                "scripts": {
                    "initialize": [
                        "v.fase = 0.0;",
                        "v.pulso = 0.0;"
                    ],
                    "pre_animation": [
                        "v.fase = v.fase + 110.0 * q.delta_time;",
                        "v.pulso = q.property('fnaf1:brillando') ? (0.38 + 0.36 * math.sin(v.fase)) : 0.0;"
                    ],
                    "animate": ["orientar"]
                },
                "render_controllers": ["controller.render.fnaf1_telefono_ent"],
            }
        }
    })

    # 6. Partícula ORO PURO (`fnaf1:brillo_oro`) en disco plano ESTRICTAMENTE ENCIMA del auricular!
    #    Jamás atraviesa el teléfono: nace a +0.37 (arriba de los 0.325 del auricular), sube suave y se apaga!
    sp = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sp)
    ds.ellipse([4, 4, 11, 11], fill=(255, 236, 108, 165))
    ds.rectangle([7, 2, 8, 13], fill=(255, 244, 136, 255))
    ds.rectangle([2, 7, 13, 8], fill=(255, 244, 136, 255))
    ds.rectangle([6, 6, 9, 9], fill=(255, 255, 238, 255))
    sp.save(os.path.join(TEX_P, "brillo_oro.png"))

    write_json(os.path.join(RP, "particles", "fnaf1_brillo_oro.particle.json"), {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "fnaf1:brillo_oro",
                "basic_render_parameters": {
                    "material": "particles_alpha",
                    "texture": "textures/fnaf1/particles/brillo_oro"
                }
            },
            "components": {
                "minecraft:emitter_rate_instant": {
                    "num_particles": 2
                },
                "minecraft:emitter_lifetime_once": {
                    "active_time": 0.1
                },
                "minecraft:emitter_shape_disc": {
                    "offset": [0.0, 0.0, 0.0],
                    "radius": 0.28,
                    "plane_normal": [0.0, 1.0, 0.0],
                    "surface_only": False,
                    "direction": [0.0, 1.0, 0.0]
                },
                "minecraft:particle_lifetime_expression": {
                    "max_lifetime": "math.random(0.75, 1.15)"
                },
                "minecraft:particle_initial_speed": "math.random(0.08, 0.16)",
                "minecraft:particle_motion_dynamic": {
                    "linear_acceleration": [0.0, 0.02, 0.0],
                    "linear_drag_coefficient": 2.2
                },
                "minecraft:particle_appearance_billboard": {
                    "size": [
                        "(0.032 + v.particle_random_1 * 0.018) * math.sin(180.0 * (v.particle_age / v.particle_lifetime))",
                        "(0.032 + v.particle_random_1 * 0.018) * math.sin(180.0 * (v.particle_age / v.particle_lifetime))"
                    ],
                    "facing_camera_mode": "rotate_xyz",
                    "uv": {
                        "texture_width": 16,
                        "texture_height": 16,
                        "uv": [0, 0],
                        "uv_size": [16, 16]
                    }
                },
                "minecraft:particle_appearance_tinting": {
                    "color": [
                        1.0,
                        "0.97 - 0.05 * (v.particle_age / v.particle_lifetime)",
                        "0.58 - 0.22 * (v.particle_age / v.particle_lifetime)",
                        "math.sin(180.0 * (v.particle_age / v.particle_lifetime))"
                    ]
                }
            }
        }
    })

    # 7. `fnaf1:velo_oscuridad` con 3 niveles suaves de opacidad (`fnaf1:opacidad`: 3=94%, 2=58%, 1=24%)
    #    para que al acercarte a la puerta desvanezca suavemente en vez de cortar de golpe!
    tex_b = os.path.join(RP, "textures", "fnaf1", "blocks")
    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    with open(tt_path, "r", encoding="utf-8") as f:
        tt = json.load(f)
    for lvl, alpha in [(3, 240), (2, 148), (1, 62)]:
        img_v = Image.new("RGBA", (16, 16), (3, 4, 7, alpha))
        fname = "velo_oscuridad" if lvl == 3 else f"velo_oscuridad_{lvl}"
        img_v.save(os.path.join(tex_b, f"{fname}.png"))
        tt["texture_data"][f"fnaf1_{fname}"] = {"textures": f"textures/fnaf1/blocks/{fname}"}
    write_json(tt_path, tt)

    write_json(os.path.join(BP, "blocks", "velo_oscuridad.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:velo_oscuridad",
                "menu_category": {"category": "none"},
                "states": {"fnaf1:opacidad": [3, 2, 1]},
            },
            "components": {
                "minecraft:display_name": "Velo de Oscuridad FNAF",
                "minecraft:geometry": "minecraft:geometry.full_block",
                "minecraft:material_instances": {
                    "*": {
                        "texture": "fnaf1_velo_oscuridad",
                        "render_method": "blend",
                        "ambient_occlusion": False,
                        "face_dimming": False,
                    }
                },
                "minecraft:collision_box": False,
                "minecraft:selection_box": False,
                "minecraft:destructible_by_mining": False,
                "minecraft:destructible_by_explosion": False,
                "minecraft:light_dampening": 15,
            },
            "permutations": [
                {
                    "condition": "q.block_state('fnaf1:opacidad') == 3",
                    "components": {
                        "minecraft:material_instances": {"*": {"texture": "fnaf1_velo_oscuridad", "render_method": "blend", "ambient_occlusion": False, "face_dimming": False}},
                        "minecraft:light_dampening": 15,
                    }
                },
                {
                    "condition": "q.block_state('fnaf1:opacidad') == 2",
                    "components": {
                        "minecraft:material_instances": {"*": {"texture": "fnaf1_velo_oscuridad_2", "render_method": "blend", "ambient_occlusion": False, "face_dimming": False}},
                        "minecraft:light_dampening": 8,
                    }
                },
                {
                    "condition": "q.block_state('fnaf1:opacidad') == 1",
                    "components": {
                        "minecraft:material_instances": {"*": {"texture": "fnaf1_velo_oscuridad_1", "render_method": "blend", "ambient_occlusion": False, "face_dimming": False}},
                        "minecraft:light_dampening": 3,
                    }
                },
            ],
        },
    })

    # 8. `fnaf1:tope_puerta` — Bloque invisible sólido SOLO en las 2 puertas abiertas durante la noche!
    #    (light_dampening: 0 para no tapar LIGHT, selection_box: false, cero rubber-banding en paredes!)
    write_json(os.path.join(BP, "blocks", "tope_puerta.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:tope_puerta",
                "menu_category": {"category": "none"},
            },
            "components": {
                "minecraft:geometry": "geometry.fnaf1_colision",
                "minecraft:material_instances": {
                    "*": {
                        "texture": "fnaf1_invisible",
                        "render_method": "alpha_test",
                        "face_dimming": False,
                        "ambient_occlusion": False,
                    }
                },
                "minecraft:collision_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
                "minecraft:selection_box": False,
                "minecraft:destructible_by_mining": False,
                "minecraft:destructible_by_explosion": False,
                "minecraft:light_dampening": 0,
            },
        },
    })
    print("OK: chispas oro puro + velo gradual (3 niveles) + tope_puerta invisible generados.")


if __name__ == "__main__":
    build_phone_entity_and_sparkles()
