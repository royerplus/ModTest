"""
Actualizador v2 de bloques 3D, puerta blindada grande (2x3 bloques) y props de detalle para FNAF 1.
Se ejecuta después de fnaf1_pack.py y añade:
  - fnaf1:boton_puerta    (Botón ROJO/VERDE dedicado -> 1 clic derecho abre/cierra puerta!)
  - fnaf1:boton_luz       (Botón BLANCO/CIAN dedicado -> 1 clic derecho prende/apaga luz del pasillo!)
  - fnaf1:dibujos_ninos   (Hojas de dibujos infantiles en las paredes de la oficina y pasillos)
  - fnaf1:poster_reglas   (Póster "RULES FOR SAFETY" del Pasillo Este)
  - fnaf1:cartel_pirate   (Cartel "SORRY! OUT OF ORDER" de Pirate Cove sobre poste/muro)
  - fnaf1:banderines      (Banderines triangulares de fiesta colgando del techo)
  - fnaf1:estrella_techo  (Estrella dorada colgando del techo en comedor, escenario y Pirate Cove)
  - fnaf1:pila_monitores  (Pila de 2 monitores CRT clásicos de FNAF 1 en el escritorio)
  - Actualiza `fnaf1:puerta` a hoja blindada grande de 2x3 bloques (32 x 48 u) con animación de 0.28s!
"""

import os
import json

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def cardinal_perms():
    return [
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'north'", "components": {"minecraft:transformation": {"rotation": [0, 0, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'east'",  "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'south'", "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'west'",  "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
    ]


def build_v2_blocks_and_big_door():
    # 1. Modelo compacto de botón de pared (1 solo botón grande y nítido en cada bloque -> imposible fallar el clic!)
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_boton_pared.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_boton_pared",
                "texture_width": 32, "texture_height": 32,
                "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]
            },
            "bones": [{
                "name": "btn", "pivot": [0, 8, 6],
                "cubes": [{
                    "origin": [-5, 3, 5.2], "size": [10, 10, 2.8],
                    "uv": {
                        "north": {"uv": [0, 0], "uv_size": [32, 32]},
                        "south": {"uv": [0, 0], "uv_size": [4, 4]},
                        "east":  {"uv": [0, 0], "uv_size": [4, 32]},
                        "west":  {"uv": [0, 0], "uv_size": [4, 32]},
                        "up":    {"uv": [0, 0], "uv_size": [32, 4]},
                        "down":  {"uv": [0, 0], "uv_size": [32, 4]}
                    }
                }]
            }]
        }]
    })

    # Botón PUERTA dedicado (fnaf1:boton_puerta)
    for bkey, label, cc_id, t0, t1 in [
        ("boton_puerta", "Boton PUERTA FNAF", "fnaf1:boton_puerta_cc", "fnaf1_boton_puerta_0", "fnaf1_boton_puerta_1"),
        ("boton_luz",    "Boton LUZ FNAF",    "fnaf1:boton_luz_cc",    "fnaf1_boton_luz_0",    "fnaf1_boton_luz_1"),
    ]:
        perms = list(cardinal_perms())
        perms.append({
            "condition": "q.block_state('fnaf1:activo') == 0",
            "components": {
                "minecraft:material_instances": {"*": {"texture": t0, "render_method": "alpha_test", "face_dimming": False, "ambient_occlusion": False}},
                "minecraft:light_emission": 2
            }
        })
        perms.append({
            "condition": "q.block_state('fnaf1:activo') == 1",
            "components": {
                "minecraft:material_instances": {"*": {"texture": t1, "render_method": "alpha_test", "face_dimming": False, "ambient_occlusion": False}},
                "minecraft:light_emission": 9
            }
        })
        write_json(os.path.join(BP, "blocks", f"{bkey}.json"), {
            "format_version": "1.21.90",
            "minecraft:block": {
                "description": {
                    "identifier": f"fnaf1:{bkey}",
                    "menu_category": {"category": "items"},
                    "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
                    "states": {"fnaf1:activo": [0, 1]}
                },
                "components": {
                    "minecraft:display_name": label,
                    "minecraft:geometry": "geometry.fnaf1_boton_pared",
                    "minecraft:material_instances": {"*": {"texture": t0, "render_method": "alpha_test"}},
                    "minecraft:collision_box": {"origin": [-5, 3, 5.2], "size": [10, 10, 2.8]},
                    "minecraft:selection_box": {"origin": [-5, 3, 5.2], "size": [10, 10, 2.8]},
                    "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.0},
                    "minecraft:light_dampening": 0,
                    cc_id: {}
                },
                "permutations": perms
            }
        })

    # 2. Dibujos de niños + Póster de reglas (reutilizan geometry.fnaf1_poster con alpha_test!)
    for bid, label, tex in [
        ("dibujos_ninos", "Dibujos Infantiles FNAF", "fnaf1_dibujos_ninos"),
        ("poster_reglas", "Poster Reglas FNAF",      "fnaf1_poster_reglas"),
    ]:
        write_json(os.path.join(BP, "blocks", f"{bid}.json"), {
            "format_version": "1.21.90",
            "minecraft:block": {
                "description": {
                    "identifier": f"fnaf1:{bid}",
                    "menu_category": {"category": "items"},
                    "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
                },
                "components": {
                    "minecraft:display_name": label,
                    "minecraft:geometry": "geometry.fnaf1_poster",
                    "minecraft:material_instances": {"*": {"texture": tex, "render_method": "alpha_test"}},
                    "minecraft:collision_box": False,
                    "minecraft:selection_box": {"origin": [-7.5, 0.5, 7.0], "size": [15, 15, 1.0]},
                    "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                    "minecraft:light_dampening": 0
                },
                "permutations": cardinal_perms()
            }
        })

    # 3. Cartel "SORRY! OUT OF ORDER" de Pirate Cove sobre poste de madera 3D
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_cartel_pirate.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_cartel_pirate", "texture_width": 64, "texture_height": 64},
            "bones": [{
                "name": "sign", "pivot": [0, 0, 0],
                "cubes": [
                    # Poste central
                    {"origin": [-1, 0, -1], "size": [2, 6, 2], "uv": {"north": {"uv": [0, 0], "uv_size": [6, 16]}, "south": {"uv": [0, 0], "uv_size": [6, 16]}, "east": {"uv": [0, 0], "uv_size": [6, 16]}, "west": {"uv": [0, 0], "uv_size": [6, 16]}, "up": {"uv": [0, 0], "uv_size": [6, 6]}, "down": {"uv": [0, 0], "uv_size": [6, 6]}}},
                    # Tablero frontal
                    {"origin": [-7, 5, -1.5], "size": [14, 11, 2.2], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [64, 64]},
                        "south": {"uv": [0, 0], "uv_size": [12, 12]},
                        "east":  {"uv": [0, 0], "uv_size": [6, 64]},
                        "west":  {"uv": [0, 0], "uv_size": [6, 64]},
                        "up":    {"uv": [0, 0], "uv_size": [64, 6]},
                        "down":  {"uv": [0, 0], "uv_size": [64, 6]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "cartel_pirate.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:cartel_pirate",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Cartel Pirate Cove FNAF",
                "minecraft:geometry": "geometry.fnaf1_cartel_pirate",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_cartel_pirate", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-7, 0, -2], "size": [14, 16, 4]},
                "minecraft:selection_box": {"origin": [-7, 0, -2], "size": [14, 16, 4]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.6},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms()
        }
    })

    # 4. Banderines colgantes (tira horizontal pegada al techo) y Estrella dorada colgante en X
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_banderines.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_banderines", "texture_width": 32, "texture_height": 16},
            "bones": [{
                "name": "ban", "pivot": [0, 16, 0],
                "cubes": [{
                    "origin": [-8, 8, 0], "size": [16, 8, 0],
                    "uv": {"north": {"uv": [0, 0], "uv_size": [32, 16]}, "south": {"uv": [0, 0], "uv_size": [32, 16]}}
                }]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "banderines.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:banderines",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Banderines de Fiesta FNAF",
                "minecraft:geometry": "geometry.fnaf1_banderines",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_banderines", "render_method": "alpha_test", "face_dimming": False}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-8, 8, -1], "size": [16, 8, 2]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.2},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms()
        }
    })

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_estrella.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_estrella", "texture_width": 16, "texture_height": 16},
            "bones": [{
                "name": "star", "pivot": [0, 16, 0],
                "cubes": [
                    {"origin": [-6, 2, 0], "size": [12, 14, 0], "pivot": [0, 9, 0], "rotation": [0, 45, 0],  "uv": {"north": {"uv": [0, 0], "uv_size": [16, 16]}, "south": {"uv": [0, 0], "uv_size": [16, 16]}}},
                    {"origin": [-6, 2, 0], "size": [12, 14, 0], "pivot": [0, 9, 0], "rotation": [0, -45, 0], "uv": {"north": {"uv": [0, 0], "uv_size": [16, 16]}, "south": {"uv": [0, 0], "uv_size": [16, 16]}}}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "estrella_techo.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {"identifier": "fnaf1:estrella_techo", "menu_category": {"category": "items"}},
            "components": {
                "minecraft:display_name": "Estrella Colgante FNAF",
                "minecraft:geometry": "geometry.fnaf1_estrella",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_estrella_techo", "render_method": "alpha_test", "face_dimming": False}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-5, 2, -5], "size": [10, 14, 10]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.2},
                "minecraft:light_dampening": 0
            }
        }
    })

    # 5. Pila de 2 monitores CRT (clásico de la esquina izquierda del escritorio de FNAF 1!)
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_pila_monitores.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_pila_monitores", "texture_width": 64, "texture_height": 64},
            "bones": [{
                "name": "stack", "pivot": [0, 0, 0],
                "cubes": [
                    # Monitor inferior grande
                    {"origin": [-6.5, 0, -5], "size": [13, 8.5, 10], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [32, 30]},
                        "south": {"uv": [32, 0], "uv_size": [32, 30]},
                        "east":  {"uv": [32, 0], "uv_size": [20, 30]},
                        "west":  {"uv": [32, 0], "uv_size": [20, 30]},
                        "up":    {"uv": [32, 0], "uv_size": [24, 24]},
                        "down":  {"uv": [32, 0], "uv_size": [24, 24]}
                    }},
                    # Monitor superior ligeramente girado para look realista!
                    {"origin": [-5.2, 8.5, -4], "size": [10.4, 7.2, 8.5], "pivot": [0, 8.5, 0], "rotation": [0, 12, 0], "uv": {
                        "north": {"uv": [0, 32], "uv_size": [32, 30]},
                        "south": {"uv": [32, 32], "uv_size": [32, 30]},
                        "east":  {"uv": [32, 32], "uv_size": [20, 30]},
                        "west":  {"uv": [32, 32], "uv_size": [20, 30]},
                        "up":    {"uv": [32, 32], "uv_size": [24, 24]},
                        "down":  {"uv": [32, 32], "uv_size": [24, 24]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "pila_monitores.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:pila_monitores",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Pila de Monitores CRT",
                "minecraft:geometry": "geometry.fnaf1_pila_monitores",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_pila_monitores", "render_method": "opaque", "face_dimming": False}},
                "minecraft:collision_box": {"origin": [-6.5, 0, -5], "size": [13, 15.5, 10]},
                "minecraft:selection_box": {"origin": [-6.5, 0, -5], "size": [13, 15.5, 10]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 1.0},
                "minecraft:light_emission": 3,
                "minecraft:light_dampening": 0,
                "fnaf1:monitor_cc": {}
            },
            "permutations": cardinal_perms()
        }
    })

    # 6. ACTUALIZAR PUERTA BLINDADA A 2 BLOQUES DE ANCHO x 3 BLOQUES DE ALTO (32 x 48 u)!
    write_json(os.path.join(RP, "models", "entity", "fnaf1_puerta.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_puerta",
                "texture_width": 64, "texture_height": 64,
                "visible_bounds_width": 5, "visible_bounds_height": 7, "visible_bounds_offset": [0, 2.5, 0]
            },
            "bones": [
                {"name": "orient", "pivot": [0, 0, 0]},
                {
                    "name": "hoja", "parent": "orient", "pivot": [0, 0, 0],
                    "cubes": [{
                        "origin": [-16, 0, -2.5], "size": [32, 48, 5],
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
                "bones": {"orient": {"rotation": [0, "q.property('fnaf1:dir') * 90 - q.body_y_rotation", 0]}}
            },
            "animation.fnaf1.puerta_abierta": {
                "loop": True,
                "bones": {"hoja": {"position": [0, 45, 0]}}
            },
            "animation.fnaf1.puerta_cerrar": {
                "loop": "hold_on_last_frame",
                "animation_length": 0.28,
                "bones": {
                    "hoja": {
                        "position": {
                            "0.0":  [0, 45, 0],
                            "0.16": [0, 0, 0],
                            "0.22": [0, 1.8, 0],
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
                            "0.20": [0, 46.5, 0],
                            "0.26": [0, 45, 0]
                        }
                    }
                }
            }
        }
    })

    # 7. Actualizar terrain_texture.json, blocks.json y .lang
    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    tt = json.load(open(tt_path, encoding="utf-8"))
    tt["texture_data"].update({
        "fnaf1_boton_puerta_0": {"textures": "textures/fnaf1/blocks/boton_puerta_0"},
        "fnaf1_boton_puerta_1": {"textures": "textures/fnaf1/blocks/boton_puerta_1"},
        "fnaf1_boton_luz_0":    {"textures": "textures/fnaf1/blocks/boton_luz_0"},
        "fnaf1_boton_luz_1":    {"textures": "textures/fnaf1/blocks/boton_luz_1"},
        "fnaf1_dibujos_ninos":  {"textures": "textures/fnaf1/blocks/dibujos_ninos"},
        "fnaf1_poster_reglas":  {"textures": "textures/fnaf1/blocks/poster_reglas"},
        "fnaf1_cartel_pirate":  {"textures": "textures/fnaf1/blocks/cartel_pirate"},
        "fnaf1_banderines":     {"textures": "textures/fnaf1/blocks/banderines"},
        "fnaf1_estrella_techo": {"textures": "textures/fnaf1/blocks/estrella_techo"},
        "fnaf1_pila_monitores": {"textures": "textures/fnaf1/blocks/pila_monitores"},
    })
    write_json(tt_path, tt)

    blk_path = os.path.join(RP, "blocks.json")
    blks = json.load(open(blk_path, encoding="utf-8"))
    blks.update({
        "fnaf1:boton_puerta":   {"sound": "metal"},
        "fnaf1:boton_luz":      {"sound": "metal"},
        "fnaf1:dibujos_ninos":  {"sound": "cloth"},
        "fnaf1:poster_reglas":  {"sound": "cloth"},
        "fnaf1:cartel_pirate":  {"sound": "wood"},
        "fnaf1:banderines":     {"sound": "cloth"},
        "fnaf1:estrella_techo": {"sound": "cloth"},
        "fnaf1:pila_monitores": {"sound": "metal"},
    })
    write_json(blk_path, blks)

    extra_lang = "\n".join([
        "tile.fnaf1:boton_puerta.name=Boton PUERTA FNAF",
        "tile.fnaf1:boton_luz.name=Boton LUZ FNAF",
        "tile.fnaf1:dibujos_ninos.name=Dibujos Infantiles FNAF",
        "tile.fnaf1:poster_reglas.name=Poster Reglas FNAF",
        "tile.fnaf1:cartel_pirate.name=Cartel Pirate Cove FNAF",
        "tile.fnaf1:banderines.name=Banderines de Fiesta FNAF",
        "tile.fnaf1:estrella_techo.name=Estrella Colgante FNAF",
        "tile.fnaf1:pila_monitores.name=Pila de Monitores CRT",
    ]) + "\n"
    for loc in ["es_ES.lang", "es_MX.lang", "en_US.lang"]:
        lp = os.path.join(RP, "texts", loc)
        cur = open(lp, encoding="utf-8").read()
        if "boton_puerta" not in cur:
            open(lp, "a", encoding="utf-8").write(extra_lang)

    # Subir versión del manifest a 1.1.0
    for mf in [os.path.join(BP, "manifest.json"), os.path.join(RP, "manifest.json")]:
        d = json.load(open(mf, encoding="utf-8"))
        d["header"]["version"] = [1, 1, 0]
        for m in d["modules"]:
            m["version"] = [1, 1, 0]
        for dep in d.get("dependencies", []):
            if "uuid" in dep:
                dep["version"] = [1, 1, 0]
        write_json(mf, d)

    print("OK: Bloques 3D v2 y puerta blindada grande 2x3 generados.")


if __name__ == "__main__":
    build_v2_blocks_and_big_door()
