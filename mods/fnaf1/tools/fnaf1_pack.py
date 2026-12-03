"""
Genera todos los archivos JSON del Behavior Pack (BP) y Resource Pack (RP) para FNAF 1 Oficina:
  - Manifests (BP con @minecraft/server 2.6.0 + RP)
  - Bloques constructivos y decorativos 3D interactivos:
      * fnaf1:piso_ajedrez        (piso blanco y negro clásico)
      * fnaf1:pared_pizzeria      (pared con franja roja y ajedrezado en medio)
      * fnaf1:pared_oscura        (ladrillo/hormigón oscuro superior)
      * fnaf1:panel_botones       (panel metálico 3D con botón PUERTA arriba y LUZ abajo, 4 estados LED!)
      * fnaf1:monitor             (monitor CRT + teclado 3D que puedes dejar en cualquier mesa y usar para entrar a cámaras!)
      * fnaf1:poster_celebrate    (póster 3D colgado en la pared — clic derecho = *BOOP* en la nariz de Freddy!)
      * fnaf1:cupcake             (Carl el Cupcake 3D con vela en el escritorio — interactivo!)
      * fnaf1:telefono            (teléfono retro 3D en el escritorio — reproduce mensaje del guardia / inicia noche!)
      * fnaf1:camara_techo        (cámara de vigilancia 3D montada en techo/pared con LED rojo)
      * fnaf1:puerta_colision     (bloque invisible sólido que se coloca automáticamente cuando baja la puerta)
  - Ítem portátil:
      * fnaf1:tablet_camaras      (tablet portátil para abrir/cerrar cámaras desde cualquier lugar de la oficina)
  - Entidades animadas 3D:
      * fnaf1:puerta              (compuerta blindada de acero 1x2.2 bloques con animación real de bajar con rebote / subir suave!)
      * fnaf1:ventilador          (ventilador negro 3D de escritorio con aspas girando y frenando en apagón!)
"""

import os
import json
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")

BP_UUID        = "f1a50101-8b2d-4c31-9e10-112233440001"
BP_DATA_UUID   = "f1a50101-8b2d-4c31-9e10-112233440002"
BP_SCRIPT_UUID = "f1a50101-8b2d-4c31-9e10-112233440003"
RP_UUID        = "f1a50201-8b2d-4c31-9e10-112233440001"
RP_RES_UUID    = "f1a50201-8b2d-4c31-9e10-112233440002"


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def cardinal_perms():
    return [
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'north'", "components": {"minecraft:transformation": {"rotation": [0, 0, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'east'",  "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'south'", "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'west'",  "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
    ]


# 1. MANIFESTS
def build_manifests():
    write_json(os.path.join(BP, "manifest.json"), {
        "format_version": 2,
        "header": {
            "name": "FNAF 1 Oficina Interactiva [BP]",
            "description": "Oficina de FNAF 1 con puertas blindadas animadas, botones de luz con parpadeo, monitor de camaras, ventilador, poster boop, cupcake, energia y reloj.",
            "uuid": BP_UUID,
            "version": [1, 0, 0],
            "min_engine_version": [1, 21, 100]
        },
        "modules": [
            {"type": "data", "uuid": BP_DATA_UUID, "version": [1, 0, 0]},
            {"type": "script", "language": "javascript", "entry": "scripts/main.js", "uuid": BP_SCRIPT_UUID, "version": [1, 0, 0]}
        ],
        "dependencies": [
            {"uuid": RP_UUID, "version": [1, 0, 0]},
            {"module_name": "@minecraft/server", "version": "2.6.0"}
        ]
    })
    write_json(os.path.join(RP, "manifest.json"), {
        "format_version": 2,
        "header": {
            "name": "FNAF 1 Oficina Interactiva [RP]",
            "description": "Texturas pixel-art, modelos 3D y animaciones de la Oficina de Freddy Fazbear's Pizza.",
            "uuid": RP_UUID,
            "version": [1, 0, 0],
            "min_engine_version": [1, 21, 100]
        },
        "modules": [
            {"type": "resources", "uuid": RP_RES_UUID, "version": [1, 0, 0]}
        ]
    })


# 2. MODELOS 3D DE BLOQUES + BLOQUES DEL BP
def build_blocks():
    # Textura invisible para colisión de puerta cerrada
    inv_p = os.path.join(RP, "textures", "fnaf1", "blocks", "invisible.png")
    os.makedirs(os.path.dirname(inv_p), exist_ok=True)
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(inv_p)

    # --- A. Bloques constructivos completos (piso ajedrez, pared pizzería, pared oscura) ---
    for bid, tex, label, col, snd in [
        ("piso_ajedrez",   "fnaf1_piso_ajedrez",   "Piso Ajedrezado FNAF", "#C8C8C4", "stone"),
        ("pared_pizzeria", "fnaf1_pared_pizzeria", "Pared Pizzeria FNAF",  "#553A3E", "stone"),
        ("pared_oscura",   "fnaf1_pared_oscura",   "Pared Oscura FNAF",    "#3A3A40", "stone"),
    ]:
        write_json(os.path.join(BP, "blocks", f"{bid}.json"), {
            "format_version": "1.21.90",
            "minecraft:block": {
                "description": {"identifier": f"fnaf1:{bid}", "menu_category": {"category": "construction"}},
                "components": {
                    "minecraft:display_name": label,
                    "minecraft:geometry": "minecraft:geometry.full_block",
                    "minecraft:material_instances": {"*": {"texture": tex, "render_method": "opaque"}},
                    "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.5},
                    "minecraft:destructible_by_explosion": {"explosion_resistance": 10},
                    "minecraft:map_color": col
                }
            }
        })

    # --- B. Bloque de colisión invisible de puerta cerrada ---
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_colision.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_colision", "texture_width": 16, "texture_height": 16},
            "bones": [{"name": "r", "pivot": [0, 0, 0], "cubes": [{"origin": [-0.5, 0, -0.5], "size": [1, 1, 1], "uv": [0, 0]}]}]
        }]
    })
    write_json(os.path.join(BP, "blocks", "puerta_colision.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {"identifier": "fnaf1:puerta_colision", "menu_category": {"category": "none"}},
            "components": {
                "minecraft:geometry": "geometry.fnaf1_colision",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_invisible", "render_method": "alpha_test", "face_dimming": False, "ambient_occlusion": False}},
                "minecraft:collision_box": {"origin": [-8, 0, -8], "size": [16, 16, 16]},
                "minecraft:selection_box": False,
                "minecraft:destructible_by_mining": False,
                "minecraft:destructible_by_explosion": False,
                "minecraft:light_dampening": 0
            }
        }
    })

    # --- C. Panel de Botones en pared (PUERTA arriba + LUZ abajo, 4 estados LED!) ---
    # Modelo pegado al fondo (+Z del bloque, mirando hacia -Z/frente) para quedar adosado a la pared
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_panel_botones.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_panel_botones",
                "texture_width": 32, "texture_height": 32,
                "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]
            },
            "bones": [{
                "name": "panel", "pivot": [0, 8, 6],
                "cubes": [
                    {
                        "origin": [-4, 2, 5.5], "size": [8, 12, 2.5],
                        "uv": {
                            "north": {"uv": [0, 0], "uv_size": [32, 32]},
                            "south": {"uv": [0, 0], "uv_size": [4, 4]},
                            "east":  {"uv": [0, 0], "uv_size": [4, 32]},
                            "west":  {"uv": [0, 0], "uv_size": [4, 32]},
                            "up":    {"uv": [0, 0], "uv_size": [32, 4]},
                            "down":  {"uv": [0, 0], "uv_size": [32, 4]}
                        }
                    }
                ]
            }]
        }]
    })
    btn_perms = list(cardinal_perms())
    for d_on in (0, 1):
        for l_on in (0, 1):
            emit = 6 if (d_on or l_on) else 0
            btn_perms.append({
                "condition": f"q.block_state('fnaf1:puerta') == {d_on} && q.block_state('fnaf1:luz') == {l_on}",
                "components": {
                    "minecraft:material_instances": {
                        "*": {"texture": f"fnaf1_botones_{d_on}{l_on}", "render_method": "alpha_test", "face_dimming": False, "ambient_occlusion": False}
                    },
                    "minecraft:light_emission": emit
                }
            })
    write_json(os.path.join(BP, "blocks", "panel_botones.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:panel_botones",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
                "states": {"fnaf1:puerta": [0, 1], "fnaf1:luz": [0, 1]}
            },
            "components": {
                "minecraft:display_name": "Panel Puerta y Luz FNAF",
                "minecraft:geometry": "geometry.fnaf1_panel_botones",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_botones_00", "render_method": "alpha_test"}},
                "minecraft:collision_box": {"origin": [-4, 2, 5.5], "size": [8, 12, 2.5]},
                "minecraft:selection_box": {"origin": [-4, 2, 5.5], "size": [8, 12, 2.5]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.0},
                "minecraft:light_dampening": 0,
                "fnaf1:panel_botones_cc": {}
            },
            "permutations": btn_perms
        }
    })

    # --- D. Monitor CRT de Seguridad colocable en la mesa (3D: pantalla CRT inclinada + base + teclado!) ---
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_monitor.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_monitor",
                "texture_width": 64, "texture_height": 64,
                "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]
            },
            "bones": [{
                "name": "monitor", "pivot": [0, 0, 0],
                "cubes": [
                    # Base / pedestal
                    {"origin": [-4, 0, -1], "size": [8, 2, 7], "uv": {"north": {"uv": [32, 32], "uv_size": [16, 8]}, "south": {"uv": [32, 32], "uv_size": [16, 8]}, "east": {"uv": [32, 32], "uv_size": [16, 8]}, "west": {"uv": [32, 32], "uv_size": [16, 8]}, "up": {"uv": [32, 32], "uv_size": [16, 16]}, "down": {"uv": [32, 32], "uv_size": [16, 16]}}},
                    # Caja frontal CRT (pantalla en cara north -Z)
                    {"origin": [-6.5, 2, -3.5], "size": [13, 11, 8], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [32, 32]},
                        "south": {"uv": [32, 0], "uv_size": [32, 32]},
                        "east":  {"uv": [32, 32], "uv_size": [16, 24]},
                        "west":  {"uv": [32, 32], "uv_size": [16, 24]},
                        "up":    {"uv": [32, 32], "uv_size": [24, 16]},
                        "down":  {"uv": [32, 32], "uv_size": [24, 16]}
                    }},
                    # Parte trasera del tubo CRT (más angosta, clásico monitor 90s!)
                    {"origin": [-4.5, 3.5, 4.5], "size": [9, 8, 3.5], "uv": {
                        "north": {"uv": [32, 0], "uv_size": [24, 24]},
                        "south": {"uv": [32, 0], "uv_size": [32, 32]},
                        "east":  {"uv": [32, 32], "uv_size": [12, 20]},
                        "west":  {"uv": [32, 32], "uv_size": [12, 20]},
                        "up":    {"uv": [32, 32], "uv_size": [20, 12]},
                        "down":  {"uv": [32, 32], "uv_size": [20, 12]}
                    }},
                    # Teclado frente al monitor
                    {"origin": [-6, 0, -7.8], "size": [12, 1.3, 4], "uv": {
                        "up":    {"uv": [0, 32], "uv_size": [32, 16]},
                        "north": {"uv": [0, 44], "uv_size": [32, 4]},
                        "south": {"uv": [0, 44], "uv_size": [32, 4]},
                        "east":  {"uv": [0, 44], "uv_size": [8, 4]},
                        "west":  {"uv": [0, 44], "uv_size": [8, 4]},
                        "down":  {"uv": [32, 32], "uv_size": [16, 8]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "monitor.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:monitor",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Monitor de Camaras FNAF",
                "minecraft:geometry": "geometry.fnaf1_monitor",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_monitor_crt", "render_method": "opaque", "face_dimming": False}},
                "minecraft:collision_box": {"origin": [-6.5, 0, -7.5], "size": [13, 13, 15]},
                "minecraft:selection_box": {"origin": [-6.5, 0, -7.5], "size": [13, 13, 15]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.0},
                "minecraft:light_emission": 4,
                "minecraft:light_dampening": 0,
                "fnaf1:monitor_cc": {}
            },
            "permutations": cardinal_perms()
        }
    })

    # --- E. Póster "CELEBRATE!" en pared (clic = *BOOP* en la nariz de Freddy!) ---
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_poster.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_poster",
                "texture_width": 64, "texture_height": 64,
                "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]
            },
            "bones": [{
                "name": "poster", "pivot": [0, 8, 7.5],
                "cubes": [{
                    "origin": [-7.5, 0.5, 7.2], "size": [15, 15, 0.8],
                    "uv": {
                        "north": {"uv": [0, 0], "uv_size": [64, 64]},
                        "south": {"uv": [0, 0], "uv_size": [4, 4]},
                        "east":  {"uv": [0, 0], "uv_size": [2, 64]},
                        "west":  {"uv": [0, 0], "uv_size": [2, 64]},
                        "up":    {"uv": [0, 0], "uv_size": [64, 2]},
                        "down":  {"uv": [0, 0], "uv_size": [64, 2]}
                    }
                }]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "poster_celebrate.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:poster_celebrate",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Poster CELEBRATE! FNAF",
                "minecraft:geometry": "geometry.fnaf1_poster",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_poster_celebrate", "render_method": "opaque"}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-7.5, 0.5, 7.0], "size": [15, 15, 1.0]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                "minecraft:light_dampening": 0,
                "fnaf1:poster_cc": {}
            },
            "permutations": cardinal_perms()
        }
    })

    # --- F. Carl el Cupcake 3D (para poner en el escritorio!) ---
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_cupcake.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_cupcake",
                "texture_width": 32, "texture_height": 32,
                "visible_bounds_width": 1, "visible_bounds_height": 1, "visible_bounds_offset": [0, 0.5, 0]
            },
            "bones": [{
                "name": "cupcake", "pivot": [0, 0, 0],
                "cubes": [
                    # Plato/base papelillo marrón
                    {"origin": [-3, 0, -3], "size": [6, 4.5, 6], "uv": {
                        "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                        "up":    {"uv": [0, 16], "uv_size": [16, 16]}, "down":  {"uv": [0, 16], "uv_size": [16, 16]}
                    }},
                    # Glaseado rosa con ojos y dientes en el frente (north -Z)
                    {"origin": [-3.6, 4.5, -3.6], "size": [7.2, 4.5, 7.2], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [18, 16]},
                        "south": {"uv": [18, 0], "uv_size": [6, 16]},
                        "east":  {"uv": [18, 0], "uv_size": [6, 16]},
                        "west":  {"uv": [18, 0], "uv_size": [6, 16]},
                        "up":    {"uv": [18, 0], "uv_size": [6, 12]},
                        "down":  {"uv": [18, 0], "uv_size": [6, 12]}
                    }},
                    # Vela rayada arriba
                    {"origin": [-0.8, 9.0, -0.8], "size": [1.6, 3.6, 1.6], "uv": {
                        "north": {"uv": [24, 0], "uv_size": [8, 16]}, "south": {"uv": [24, 0], "uv_size": [8, 16]},
                        "east":  {"uv": [24, 0], "uv_size": [8, 16]}, "west":  {"uv": [24, 0], "uv_size": [8, 16]},
                        "up":    {"uv": [24, 0], "uv_size": [8, 4]},  "down":  {"uv": [24, 0], "uv_size": [8, 4]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "cupcake.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:cupcake",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Carl el Cupcake",
                "minecraft:geometry": "geometry.fnaf1_cupcake",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_cupcake", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-3.5, 0, -3.5], "size": [7, 10, 7]},
                "minecraft:selection_box": {"origin": [-3.5, 0, -3.5], "size": [7, 12, 7]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                "minecraft:light_emission": 0,
                "minecraft:light_dampening": 0,
                "fnaf1:cupcake_cc": {}
            },
            "permutations": cardinal_perms()
        }
    })

    # --- G. Teléfono retro de oficina 3D (clic = Phone Guy / iniciar noche!) ---
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_telefono.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_telefono", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "tel", "pivot": [0, 0, 0],
                "cubes": [
                    # Cuerpo con teclado arriba
                    {"origin": [-4.5, 0, -4], "size": [9, 3, 8], "uv": {
                        "up": {"uv": [0, 0], "uv_size": [32, 32]},
                        "north": {"uv": [0, 0], "uv_size": [8, 8]}, "south": {"uv": [0, 0], "uv_size": [8, 8]},
                        "east": {"uv": [0, 0], "uv_size": [8, 8]}, "west": {"uv": [0, 0], "uv_size": [8, 8]},
                        "down": {"uv": [0, 0], "uv_size": [8, 8]}
                    }},
                    # Auricular sobre la base
                    {"origin": [-5.5, 3, 0.5], "size": [11, 2.2, 2.5], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [6, 6]}, "south": {"uv": [0, 0], "uv_size": [6, 6]},
                        "east": {"uv": [0, 0], "uv_size": [6, 6]}, "west": {"uv": [0, 0], "uv_size": [6, 6]},
                        "up": {"uv": [0, 0], "uv_size": [6, 6]}, "down": {"uv": [0, 0], "uv_size": [6, 6]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "telefono.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:telefono",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Telefono de Oficina FNAF",
                "minecraft:geometry": "geometry.fnaf1_telefono",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_telefono", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-5, 0, -4], "size": [10, 5, 8]},
                "minecraft:selection_box": {"origin": [-5, 0, -4], "size": [10, 5.5, 8]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.5},
                "minecraft:light_dampening": 0,
                "fnaf1:telefono_cc": {}
            },
            "permutations": cardinal_perms()
        }
    })

    # --- H. Cámara de seguridad de techo 3D ---
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_camara_techo.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_camara_techo", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "cam", "pivot": [0, 12, 0],
                "cubes": [
                    # Soporte de techo
                    {"origin": [-1.5, 11, 2], "size": [3, 5, 3], "uv": {"north": {"uv": [18, 18], "uv_size": [8, 8]}, "south": {"uv": [18, 18], "uv_size": [8, 8]}, "east": {"uv": [18, 18], "uv_size": [8, 8]}, "west": {"uv": [18, 18], "uv_size": [8, 8]}, "up": {"uv": [18, 18], "uv_size": [8, 8]}, "down": {"uv": [18, 18], "uv_size": [8, 8]}}},
                    # Cuerpo de cámara inclinado mirando hacia abajo/frente (-Z)
                    {"origin": [-3, 7, -4.5], "size": [6, 5, 9], "pivot": [0, 10, 2], "rotation": [20, 0, 0], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [16, 16]},
                        "south": {"uv": [16, 16], "uv_size": [16, 16]},
                        "east":  {"uv": [16, 16], "uv_size": [16, 16]},
                        "west":  {"uv": [16, 16], "uv_size": [16, 16]},
                        "up":    {"uv": [16, 16], "uv_size": [16, 16]},
                        "down":  {"uv": [16, 16], "uv_size": [16, 16]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "camara_techo.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:camara_techo",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Camara de Seguridad FNAF",
                "minecraft:geometry": "geometry.fnaf1_camara_techo",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_camara_techo", "render_method": "opaque"}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-4, 6, -5], "size": [8, 10, 10]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.5},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms()
        }
    })

    # --- terrain_texture.json & blocks.json ---
    write_json(os.path.join(RP, "textures", "terrain_texture.json"), {
        "resource_pack_name": "fnaf1",
        "texture_name": "atlas.terrain",
        "padding": 8,
        "num_mip_levels": 4,
        "texture_data": {
            "fnaf1_invisible":       {"textures": "textures/fnaf1/blocks/invisible"},
            "fnaf1_piso_ajedrez":    {"textures": "textures/fnaf1/blocks/piso_ajedrez"},
            "fnaf1_pared_pizzeria":  {"textures": "textures/fnaf1/blocks/pared_pizzeria"},
            "fnaf1_pared_oscura":    {"textures": "textures/fnaf1/blocks/pared_oscura"},
            "fnaf1_botones_00":      {"textures": "textures/fnaf1/blocks/panel_botones_00"},
            "fnaf1_botones_10":      {"textures": "textures/fnaf1/blocks/panel_botones_10"},
            "fnaf1_botones_01":      {"textures": "textures/fnaf1/blocks/panel_botones_01"},
            "fnaf1_botones_11":      {"textures": "textures/fnaf1/blocks/panel_botones_11"},
            "fnaf1_monitor_crt":     {"textures": "textures/fnaf1/blocks/monitor_crt"},
            "fnaf1_poster_celebrate":{"textures": "textures/fnaf1/blocks/poster_celebrate"},
            "fnaf1_cupcake":         {"textures": "textures/fnaf1/blocks/cupcake"},
            "fnaf1_telefono":        {"textures": "textures/fnaf1/blocks/telefono"},
            "fnaf1_camara_techo":    {"textures": "textures/fnaf1/blocks/camara_techo"},
        }
    })
    write_json(os.path.join(RP, "blocks.json"), {
        "format_version": [1, 1, 0],
        "fnaf1:piso_ajedrez":     {"sound": "stone"},
        "fnaf1:pared_pizzeria":   {"sound": "stone"},
        "fnaf1:pared_oscura":     {"sound": "stone"},
        "fnaf1:panel_botones":    {"sound": "metal"},
        "fnaf1:monitor":          {"sound": "metal"},
        "fnaf1:poster_celebrate": {"sound": "cloth"},
        "fnaf1:cupcake":          {"sound": "cloth"},
        "fnaf1:telefono":         {"sound": "metal"},
        "fnaf1:camara_techo":     {"sound": "metal"},
        "fnaf1:puerta_colision":  {"sound": "metal"},
    })


# 3. ITEM PORTÁTIL: TABLET DE CÁMARAS
def build_items():
    write_json(os.path.join(BP, "items", "tablet_camaras.json"), {
        "format_version": "1.21.50",
        "minecraft:item": {
            "description": {"identifier": "fnaf1:tablet_camaras", "menu_category": {"category": "items"}},
            "components": {
                "minecraft:icon": "fnaf1_tablet_camaras",
                "minecraft:display_name": {"value": "Monitor Portatil de Camaras"},
                "minecraft:max_stack_size": 1
            }
        }
    })
    write_json(os.path.join(RP, "textures", "item_texture.json"), {
        "resource_pack_name": "fnaf1",
        "texture_name": "atlas.items",
        "texture_data": {
            "fnaf1_tablet_camaras": {"textures": "textures/fnaf1/items/tablet_camaras"}
        }
    })


# 4. ENTIDADES ANIMADAS: PUERTA BLINDADA + VENTILADOR DE ESCRITORIO
def build_entities():
    # --- A. PUERTA BLINDADA ANIMADA (fnaf1:puerta) ---
    # 1 bloque de ancho (16 u) x 2 bloques de alto (32 u) x 3 u de grosor.
    # Cuando abierta: sube dentro del dintel del techo (y = +30 u, solo asoma el borde negro/amarillo 2 u!).
    # Cuando cerrada: baja de golpe hasta el suelo (y = 0) en 0.22s con pequeño rebote metálico!
    write_json(os.path.join(BP, "entities", "puerta.json"), {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:puerta",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:cerrada": {"type": "bool", "default": False, "client_sync": True},
                    "fnaf1:dir":     {"type": "int", "range": [0, 3], "default": 0, "client_sync": True}
                }
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_prop", "inanimate"]},
                "minecraft:collision_box": {"width": 0.0, "height": 0.0},
                "minecraft:health": {"value": 20, "max": 20},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
                "minecraft:conditional_bandwidth_optimization": {}
            }
        }
    })

    write_json(os.path.join(RP, "models", "entity", "fnaf1_puerta.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_puerta",
                "texture_width": 64, "texture_height": 64,
                "visible_bounds_width": 3, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]
            },
            "bones": [
                {"name": "orient", "pivot": [0, 0, 0]},
                {
                    "name": "hoja", "parent": "orient", "pivot": [0, 0, 0],
                    "cubes": [{
                        "origin": [-8, 0, -1.5], "size": [16, 32, 3],
                        "uv": {
                            "north": {"uv": [0, 0], "uv_size": [64, 64]},
                            "south": {"uv": [0, 0], "uv_size": [64, 64]},
                            "east":  {"uv": [0, 0], "uv_size": [4, 64]},
                            "west":  {"uv": [0, 0], "uv_size": [4, 64]},
                            "up":    {"uv": [0, 0], "uv_size": [64, 4]},
                            "down":  {"uv": [0, 56], "uv_size": [64, 8]}
                        }
                    }]
                }
            ]
        }]
    })

    write_json(os.path.join(RP, "animations", "fnaf1_puerta.animation.json"), {
        "format_version": "1.8.0",
        "animations": {
            "animation.fnaf1.puerta_orientar": {
                "loop": True,
                "bones": {
                    "orient": {"rotation": [0, "q.property('fnaf1:dir') * 90 - q.body_y_rotation", 0]}
                }
            },
            "animation.fnaf1.puerta_abierta": {
                "loop": True,
                "bones": {"hoja": {"position": [0, 30, 0]}}
            },
            "animation.fnaf1.puerta_cerrar": {
                "loop": "hold_on_last_frame",
                "animation_length": 0.28,
                "bones": {
                    "hoja": {
                        "position": {
                            "0.0":  [0, 30, 0],
                            "0.16": [0, 0, 0],
                            "0.21": [0, 1.4, 0],
                            "0.28": [0, 0, 0]
                        }
                    }
                }
            },
            "animation.fnaf1.puerta_cerrada": {
                "loop": True,
                "bones": {"hoja": {"position": [0, 0, 0]}}
            },
            "animation.fnaf1.puerta_abrir": {
                "loop": "hold_on_last_frame",
                "animation_length": 0.26,
                "bones": {
                    "hoja": {
                        "position": {
                            "0.0":  [0, 0, 0],
                            "0.20": [0, 31, 0],
                            "0.26": [0, 30, 0]
                        }
                    }
                }
            }
        }
    })

    write_json(os.path.join(RP, "animation_controllers", "fnaf1_puerta.ac.json"), {
        "format_version": "1.10.0",
        "animation_controllers": {
            "controller.animation.fnaf1.puerta": {
                "initial_state": "abierta",
                "states": {
                    "abierta":  {"animations": ["abierta"],  "transitions": [{"cerrando": "q.property('fnaf1:cerrada')"}]},
                    "cerrando": {"animations": ["cerrar"],   "transitions": [{"abriendo": "!q.property('fnaf1:cerrada')"}, {"cerrada": "q.any_animation_finished"}]},
                    "cerrada":  {"animations": ["cerrada"],  "transitions": [{"abriendo": "!q.property('fnaf1:cerrada')"}]},
                    "abriendo": {"animations": ["abrir"],    "transitions": [{"cerrando": "q.property('fnaf1:cerrada')"}, {"abierta": "q.any_animation_finished"}]}
                }
            }
        }
    })

    write_json(os.path.join(RP, "render_controllers", "fnaf1_puerta.render_controllers.json"), {
        "format_version": "1.10.0",
        "render_controllers": {
            "controller.render.fnaf1_puerta": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"]
            }
        }
    })

    write_json(os.path.join(RP, "entity", "puerta.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:puerta",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/fnaf1/entity/puerta_acero"},
                "geometry": {"default": "geometry.fnaf1_puerta"},
                "animations": {
                    "orientar": "animation.fnaf1.puerta_orientar",
                    "abierta":  "animation.fnaf1.puerta_abierta",
                    "cerrar":   "animation.fnaf1.puerta_cerrar",
                    "cerrada":  "animation.fnaf1.puerta_cerrada",
                    "abrir":    "animation.fnaf1.puerta_abrir",
                    "ctrl":     "controller.animation.fnaf1.puerta"
                },
                "scripts": {"animate": ["orientar", "ctrl"]},
                "render_controllers": ["controller.render.fnaf1_puerta"]
            }
        }
    })

    # --- B. VENTILADOR DE ESCRITORIO ANIMADO (fnaf1:ventilador) ---
    write_json(os.path.join(BP, "entities", "ventilador.json"), {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:ventilador",
                "is_spawnable": True,
                "is_summonable": True,
                "properties": {
                    "fnaf1:encendido": {"type": "bool", "default": True, "client_sync": True},
                    "fnaf1:dir":       {"type": "int", "range": [0, 3], "default": 0, "client_sync": True}
                }
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_prop", "inanimate"]},
                "minecraft:collision_box": {"width": 0.45, "height": 0.65},
                "minecraft:health": {"value": 10, "max": 10},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:body_rotation_blocked": {},
                "minecraft:conditional_bandwidth_optimization": {}
            }
        }
    })

    write_json(os.path.join(RP, "models", "entity", "fnaf1_ventilador.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_ventilador",
                "texture_width": 32, "texture_height": 32,
                "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]
            },
            "bones": [
                {"name": "orient", "pivot": [0, 0, 0]},
                {
                    "name": "cuerpo", "parent": "orient", "pivot": [0, 0, 0],
                    "cubes": [
                        # Base ovalada negra
                        {"origin": [-3, 0, -2.5], "size": [6, 1.2, 5], "uv": {"north": {"uv": [0, 0], "uv_size": [14, 14]}, "south": {"uv": [0, 0], "uv_size": [14, 14]}, "east": {"uv": [0, 0], "uv_size": [14, 14]}, "west": {"uv": [0, 0], "uv_size": [14, 14]}, "up": {"uv": [0, 0], "uv_size": [14, 14]}, "down": {"uv": [0, 0], "uv_size": [14, 14]}}},
                        # Cuello soporte
                        {"origin": [-0.8, 1.2, 0.2], "size": [1.6, 4.5, 1.6], "uv": {"north": {"uv": [0, 16], "uv_size": [8, 12]}, "south": {"uv": [0, 16], "uv_size": [8, 12]}, "east": {"uv": [0, 16], "uv_size": [8, 12]}, "west": {"uv": [0, 16], "uv_size": [8, 12]}, "up": {"uv": [0, 16], "uv_size": [8, 8]}, "down": {"uv": [0, 16], "uv_size": [8, 8]}}},
                        # Motor trasero
                        {"origin": [-1.8, 5.2, 0.2], "size": [3.6, 3.6, 3.2], "uv": {"north": {"uv": [0, 0], "uv_size": [14, 14]}, "south": {"uv": [0, 0], "uv_size": [14, 14]}, "east": {"uv": [0, 0], "uv_size": [14, 14]}, "west": {"uv": [0, 0], "uv_size": [14, 14]}, "up": {"uv": [0, 0], "uv_size": [14, 14]}, "down": {"uv": [0, 0], "uv_size": [14, 14]}}},
                        # Rejilla frontal y trasera de la jaula
                        {"origin": [-4.5, 2.5, -1.8], "size": [9, 9, 0], "uv": {"north": {"uv": [16, 0], "uv_size": [16, 16]}, "south": {"uv": [16, 0], "uv_size": [16, 16]}}},
                        {"origin": [-4.5, 2.5, 0.2],  "size": [9, 9, 0], "uv": {"north": {"uv": [16, 0], "uv_size": [16, 16]}, "south": {"uv": [16, 0], "uv_size": [16, 16]}}}
                    ]
                },
                {
                    "name": "aspas", "parent": "cuerpo", "pivot": [0, 7.0, -0.8],
                    "cubes": [{
                        "origin": [-3.8, 3.2, -0.8], "size": [7.6, 7.6, 0],
                        "uv": {"north": {"uv": [16, 16], "uv_size": [16, 16]}, "south": {"uv": [16, 16], "uv_size": [16, 16]}}
                    }]
                }
            ]
        }]
    })

    write_json(os.path.join(RP, "animations", "fnaf1_ventilador.animation.json"), {
        "format_version": "1.8.0",
        "animations": {
            "animation.fnaf1.ventilador_girar": {
                "loop": True,
                "bones": {
                    "orient": {"rotation": [0, "q.property('fnaf1:dir') * 90 - q.body_y_rotation", 0]},
                    "aspas":  {"rotation": [0, 0, "v.angulo"]}
                }
            }
        }
    })

    write_json(os.path.join(RP, "render_controllers", "fnaf1_ventilador.render_controllers.json"), {
        "format_version": "1.10.0",
        "render_controllers": {
            "controller.render.fnaf1_ventilador": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"]
            }
        }
    })

    write_json(os.path.join(RP, "entity", "ventilador.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:ventilador",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/fnaf1/entity/ventilador"},
                "geometry": {"default": "geometry.fnaf1_ventilador"},
                "animations": {"girar": "animation.fnaf1.ventilador_girar"},
                "scripts": {
                    "initialize": ["v.vel = 950.0;", "v.angulo = 0.0;"],
                    "pre_animation": [
                        "v.obj = q.property('fnaf1:encendido') ? 1150.0 : 0.0;",
                        "v.vel = v.vel + (v.obj - v.vel) * math.min(q.delta_time * 3.5, 1.0);",
                        "v.angulo = v.angulo + v.vel * q.delta_time;"
                    ],
                    "animate": ["girar"]
                },
                "render_controllers": ["controller.render.fnaf1_ventilador"]
            }
        }
    })


# 5. LANG
def build_lang():
    lines = [
        "entity.fnaf1:puerta.name=Puerta Blindada FNAF",
        "entity.fnaf1:ventilador.name=Ventilador de Oficina FNAF",
        "item.spawn_egg.entity.fnaf1:ventilador.name=Ventilador de Oficina FNAF",
        "item.fnaf1:tablet_camaras=Monitor Portatil de Camaras",
        "tile.fnaf1:piso_ajedrez.name=Piso Ajedrezado FNAF",
        "tile.fnaf1:pared_pizzeria.name=Pared Pizzeria FNAF",
        "tile.fnaf1:pared_oscura.name=Pared Oscura FNAF",
        "tile.fnaf1:panel_botones.name=Panel Puerta y Luz FNAF",
        "tile.fnaf1:monitor.name=Monitor de Camaras FNAF",
        "tile.fnaf1:poster_celebrate.name=Poster CELEBRATE! FNAF",
        "tile.fnaf1:cupcake.name=Carl el Cupcake",
        "tile.fnaf1:telefono.name=Telefono de Oficina FNAF",
        "tile.fnaf1:camara_techo.name=Camara de Seguridad FNAF",
    ]
    txt = "\n".join(lines) + "\n"
    for loc in ["es_ES.lang", "es_MX.lang", "en_US.lang"]:
        write_text(os.path.join(RP, "texts", loc), txt)
    write_json(os.path.join(RP, "texts", "languages.json"), ["es_ES", "es_MX", "en_US"])


if __name__ == "__main__":
    build_manifests()
    build_blocks()
    build_items()
    build_entities()
    build_lang()
    print("OK: Todos los bloques 3D, entidades animadas y manifests de FNAF 1 generados.")
