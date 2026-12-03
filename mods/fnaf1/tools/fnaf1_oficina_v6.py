"""
Generador v6 — Oficina FNAF 1 Hiperdetallada + Vidrio Antiluz + Niebla CAM 6:
  1. Silla de oficina ejecutiva GRANDE y detallada (`fnaf1:silla_oficina` mejorada: respaldo alto 23.5u,
     reposabrazos acolchados, pistón cromado y base de 5 ruedas).
  2. `fnaf1:estante_oficina`     -> Estantería metálica industrial con cintas VHS, cajas "87" y carpetas.
  3. `fnaf1:archivador_oficina`  -> Archivador metálico de 2 cajones con manijas, etiquetas y taza/archivos arriba.
  4. `fnaf1:ducto_ventilacion`   -> Rejilla 3D de ventilación metálica con lamas oscuras y tornillos.
  5. `fnaf1:tapete_oficina`      -> Tapete/alfombra de seguridad delgada y elegante con borde cosido (no lana!).
  6. `fnaf1:cables_pared`        -> Tubería conduit industrial + cables de seguridad de colores pegados a la pared.
  7. `fnaf1:reloj_pared`         -> Reloj analógico clásico de pared noventero marcando casi medianoche.
  8. `fnaf1:vidrio_oficina`      -> Cristal transparente limpio CON `light_dampening: 15` (bloquea 100% la fuga de luz
                                    de la oficina hacia los pasillos -> obliga a usar el botón LIGHT!).
  9. Mejora de `fnaf1:lampara_oficina` (light_emission 10 al estar encendida, 0 en apagón).
 10. Nieblas `fnaf1_horror_fog.json` (4.8..10.8: oficina clara, pasillos oscuridad total) y
     `fnaf1_cam6_fog.json` (0.0..0.25 negro sólido para que al spamear CAM 6 jamás se vea la cocina!).
"""

import os
import json
import random
from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")
TEX_B = os.path.join(RP, "textures", "fnaf1", "blocks")


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def add_noise(img, amount=5, seed=91):
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            d = rng.randint(-amount, amount)
            px[x, y] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)), a)
    return img


def uv_all(u, v, uw, vh):
    face = {"uv": [u, v], "uv_size": [uw, vh]}
    return {"north": face, "south": face, "east": face, "west": face, "up": face, "down": face}


def cardinal_perms():
    return [
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'north'", "components": {"minecraft:transformation": {"rotation": [0, 0, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'east'",  "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'south'", "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'west'",  "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
    ]


def build_props():
    os.makedirs(TEX_B, exist_ok=True)

    # ─────────────────────────────────────────────────────────
    # 1. SILLA EJECUTIVA GRANDE (`fnaf1:silla_oficina` — 15x23.5x15!)
    # ─────────────────────────────────────────────────────────
    ch = Image.new("RGBA", (64, 64), (34, 36, 42, 255))
    dc = ImageDraw.Draw(ch)
    # Cuero acanalado oscuro con costuras (0..31, 0..31)
    dc.rectangle([0, 0, 31, 31], fill=(38, 40, 48, 255), outline=(22, 24, 28, 255))
    for y in range(4, 30, 5):
        dc.line([(2, y), (29, y)], fill=(26, 28, 34, 255), width=1)
        dc.line([(2, y + 1), (29, y + 1)], fill=(52, 56, 66, 255), width=1)
    # Reposabrazos / bordes laterales acolchados (32..63, 0..31)
    dc.rectangle([32, 0, 63, 31], fill=(28, 30, 36, 255), outline=(18, 20, 24, 255))
    dc.rectangle([35, 3, 60, 28], fill=(42, 46, 54, 255))
    # Acero cromado del pistón y brazos (0..31, 32..63)
    dc.rectangle([0, 32, 31, 63], fill=(122, 130, 140, 255), outline=(72, 78, 86, 255))
    dc.rectangle([4, 34, 12, 61], fill=(168, 176, 188, 255))
    # Base negra de ruedas (32..63, 32..63)
    dc.rectangle([32, 32, 63, 63], fill=(22, 24, 28, 255), outline=(44, 48, 54, 255))
    add_noise(ch, 4, seed=801)
    ch.save(os.path.join(TEX_B, "silla_oficina.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_silla_oficina.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_silla_oficina", "texture_width": 64, "texture_height": 64},
            "bones": [{
                "name": "chair", "pivot": [0, 0, 0],
                "cubes": [
                    # Base giratoria en estrella con 4 patas y ruedas
                    {"origin": [-6.5, 1.0, -1.0], "size": [13.0, 1.4, 2.0], "uv": uv_all(32, 32, 32, 32)},
                    {"origin": [-1.0, 1.0, -6.5], "size": [2.0, 1.4, 13.0], "uv": uv_all(32, 32, 32, 32)},
                    {"origin": [-7.0, 0.0, -1.0], "size": [2.0, 1.5, 2.0], "uv": uv_all(32, 32, 32, 32)},
                    {"origin": [ 5.0, 0.0, -1.0], "size": [2.0, 1.5, 2.0], "uv": uv_all(32, 32, 32, 32)},
                    {"origin": [-1.0, 0.0, -7.0], "size": [2.0, 1.5, 2.0], "uv": uv_all(32, 32, 32, 32)},
                    {"origin": [-1.0, 0.0,  5.0], "size": [2.0, 1.5, 2.0], "uv": uv_all(32, 32, 32, 32)},
                    # Pistón hidráulico cromado central + soporte
                    {"origin": [-1.5, 2.0, -1.5], "size": [3.0, 6.2, 3.0], "uv": uv_all(0, 32, 32, 32)},
                    {"origin": [-3.8, 7.2, -3.8], "size": [7.6, 1.2, 7.6], "uv": uv_all(32, 32, 32, 32)},
                    # Asiento ejecutivo ancho acolchado
                    {"origin": [-6.6, 8.2, -6.2], "size": [13.2, 2.6, 12.6], "uv": uv_all(0, 0, 32, 32)},
                    # Reposabrazos izquierdo y derecho (postes cromados + cojines)
                    {"origin": [-7.2, 9.6, -1.8], "size": [1.2, 5.0, 2.0], "uv": uv_all(0, 32, 32, 32)},
                    {"origin": [ 6.0, 9.6, -1.8], "size": [1.2, 5.0, 2.0], "uv": uv_all(0, 32, 32, 32)},
                    {"origin": [-7.5, 14.2, -4.6], "size": [2.0, 1.5, 9.2], "uv": uv_all(32, 0, 32, 32)},
                    {"origin": [ 5.5, 14.2, -4.6], "size": [2.0, 1.5, 9.2], "uv": uv_all(32, 0, 32, 32)},
                    # Respaldo alto ejecutivo con soporte lumbar + cabecera acolchada (hasta Y=23.4!)
                    {"origin": [-6.4, 10.4, 4.4], "size": [12.8, 10.6, 2.6], "uv": uv_all(0, 0, 32, 32)},
                    {"origin": [-5.2, 20.8, 4.1], "size": [10.4, 2.8, 2.8], "uv": uv_all(32, 0, 32, 32)},
                    # Soporte trasero metálico del respaldo
                    {"origin": [-2.0, 8.4, 6.4], "size": [4.0, 6.5, 1.2], "uv": uv_all(0, 32, 32, 32)},
                ]
            }]
        }]
    })

    # ─────────────────────────────────────────────────────────
    # 2. ESTANTERÍA METÁLICA INDUSTRIAL (`fnaf1:estante_oficina`)
    # ─────────────────────────────────────────────────────────
    es = Image.new("RGBA", (64, 64), (54, 58, 64, 255))
    de = ImageDraw.Draw(es)
    # Metal gris oscuro de postes/repisas (0..31, 0..31)
    de.rectangle([0, 0, 31, 31], fill=(64, 68, 76, 255), outline=(36, 40, 46, 255))
    de.rectangle([2, 2, 29, 6], fill=(86, 92, 102, 255))
    # Caja de cartón archivo "87" (32..63, 0..31)
    de.rectangle([32, 0, 63, 31], fill=(166, 128, 82, 255), outline=(104, 78, 48, 255))
    de.rectangle([38, 8, 57, 18], fill=(230, 224, 206, 255), outline=(140, 130, 112, 255))
    de.line([(41, 12), (54, 12)], fill=(70, 66, 62, 255), width=2)
    de.line([(43, 15), (52, 15)], fill=(155, 42, 42, 255), width=1)
    # Cintas VHS de seguridad negras con etiqueta blanca (0..31, 32..63)
    de.rectangle([0, 32, 31, 63], fill=(26, 28, 32, 255), outline=(14, 16, 18, 255))
    for y in (36, 44, 52):
        de.rectangle([3, y, 28, y + 6], fill=(38, 40, 46, 255), outline=(18, 20, 24, 255))
        de.rectangle([6, y + 1, 22, y + 4], fill=(224, 218, 198, 255))
    # Carpetas de colores Fazbear (rojo, azul, amarillo) (32..63, 32..63)
    de.rectangle([32, 32, 42, 63], fill=(168, 44, 44, 255), outline=(90, 22, 22, 255))
    de.rectangle([43, 32, 53, 63], fill=(48, 84, 148, 255), outline=(26, 46, 86, 255))
    de.rectangle([54, 32, 63, 63], fill=(196, 156, 48, 255), outline=(112, 86, 24, 255))
    add_noise(es, 5, seed=802)
    es.save(os.path.join(TEX_B, "estante_oficina.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_estante_oficina.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_estante_oficina", "texture_width": 64, "texture_height": 64},
            "bones": [{
                "name": "shelf", "pivot": [0, 0, 0],
                "cubes": [
                    # 4 postes verticales de acero (altura completa 16)
                    {"origin": [-7.5, 0, -5.5], "size": [1.4, 16, 1.4], "uv": uv_all(0, 0, 32, 32)},
                    {"origin": [ 6.1, 0, -5.5], "size": [1.4, 16, 1.4], "uv": uv_all(0, 0, 32, 32)},
                    {"origin": [-7.5, 0,  6.1], "size": [1.4, 16, 1.4], "uv": uv_all(0, 0, 32, 32)},
                    {"origin": [ 6.1, 0,  6.1], "size": [1.4, 16, 1.4], "uv": uv_all(0, 0, 32, 32)},
                    # 3 repisas horizontales
                    {"origin": [-7.5, 1.2, -5.5], "size": [15.0, 1.1, 13.0], "uv": uv_all(0, 0, 32, 32)},
                    {"origin": [-7.5, 8.2, -5.5], "size": [15.0, 1.1, 13.0], "uv": uv_all(0, 0, 32, 32)},
                    {"origin": [-7.5, 14.9, -5.5], "size": [15.0, 1.1, 13.0], "uv": uv_all(0, 0, 32, 32)},
                    # Caja de archivo grande en repisa inferior
                    {"origin": [-6.2, 2.3, -4.0], "size": [7.2, 5.4, 9.2], "uv": uv_all(32, 0, 32, 32)},
                    # Pila de cintas VHS de cámaras en repisa inferior derecha
                    {"origin": [ 1.6, 2.3, -3.5], "size": [4.4, 4.6, 7.6], "uv": uv_all(0, 32, 32, 32)},
                    # Carpetas de colores en repisa media izquierda
                    {"origin": [-6.0, 9.3, -3.8], "size": [5.8, 5.0, 8.4], "uv": uv_all(32, 32, 32, 32)},
                    # Caja mediana en repisa media derecha
                    {"origin": [ 0.6, 9.3, -3.5], "size": [5.4, 4.5, 8.2], "uv": uv_all(32, 0, 32, 32)},
                    # Pila de cintas VHS arriba
                    {"origin": [-5.2, 16.0, -3.0], "size": [6.0, 3.2, 7.2], "uv": uv_all(0, 32, 32, 32)},
                    {"origin": [ 1.4, 16.0, -2.5], "size": [4.6, 3.8, 6.2], "uv": uv_all(32, 0, 32, 32)},
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "estante_oficina.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:estante_oficina",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
            },
            "components": {
                "minecraft:display_name": "Estanteria de Seguridad FNAF",
                "minecraft:geometry": "geometry.fnaf1_estante_oficina",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_estante_oficina", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-7.5, 0, -5.5], "size": [15, 16, 13]},
                "minecraft:selection_box": {"origin": [-7.5, 0, -5.5], "size": [15, 16, 13]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.8},
                "minecraft:light_dampening": 0,
            },
            "permutations": cardinal_perms(),
        },
    })

    # ─────────────────────────────────────────────────────────
    # 3. ARCHIVADOR METÁLICO DE 2 CAJONES (`fnaf1:archivador_oficina`)
    # ─────────────────────────────────────────────────────────
    ar = Image.new("RGBA", (64, 64), (72, 78, 84, 255))
    da = ImageDraw.Draw(ar)
    # Cuerpo acero gris azulado (0..31, 0..31)
    da.rectangle([0, 0, 31, 31], fill=(74, 80, 86, 255), outline=(44, 48, 54, 255))
    # Frente de cajones con manijas cromadas y portaetiquetas (32..63, 0..31)
    da.rectangle([32, 0, 63, 31], fill=(66, 72, 78, 255), outline=(36, 40, 46, 255))
    for y0 in (2, 17):
        da.rectangle([34, y0, 61, y0 + 12], fill=(82, 88, 94, 255), outline=(42, 46, 52, 255))
        da.rectangle([43, y0 + 2, 52, y0 + 5], fill=(224, 220, 206, 255), outline=(120, 124, 130, 255))
        da.rectangle([41, y0 + 7, 54, y0 + 9], fill=(166, 174, 184, 255), outline=(64, 68, 74, 255))
    # Carpeta manila + notas (0..31, 32..63)
    da.rectangle([0, 32, 31, 63], fill=(214, 186, 122, 255), outline=(146, 120, 74, 255))
    da.rectangle([4, 38, 26, 56], fill=(238, 234, 222, 255))
    # Taza de café del guardia (32..63, 32..63)
    da.rectangle([32, 32, 63, 63], fill=(216, 212, 204, 255), outline=(140, 136, 130, 255))
    da.rectangle([32, 42, 63, 52], fill=(158, 36, 40, 255))
    add_noise(ar, 4, seed=803)
    ar.save(os.path.join(TEX_B, "archivador_oficina.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_archivador_oficina.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_archivador_oficina", "texture_width": 64, "texture_height": 64},
            "bones": [{
                "name": "cabinet", "pivot": [0, 0, 0],
                "cubes": [
                    # Cuerpo principal del archivador
                    {"origin": [-7.0, 0, -6.5], "size": [14.0, 16.0, 14.0], "uv": {
                        "north": {"uv": [32, 0], "uv_size": [32, 32]},
                        "south": {"uv": [0, 0], "uv_size": [32, 32]},
                        "east":  {"uv": [0, 0], "uv_size": [32, 32]},
                        "west":  {"uv": [0, 0], "uv_size": [32, 32]},
                        "up":    {"uv": [0, 0], "uv_size": [32, 32]},
                        "down":  {"uv": [0, 0], "uv_size": [32, 32]},
                    }},
                    # Cajón inferior ligeramente entreabierto para realismo!
                    {"origin": [-6.2, 1.0, -7.8], "size": [12.4, 6.4, 1.4], "uv": uv_all(32, 16, 32, 16)},
                    # Carpeta manila encima
                    {"origin": [-5.5, 16.0, -4.5], "size": [7.5, 1.0, 9.0], "uv": uv_all(0, 32, 32, 32)},
                    # Taza de café del guardia encima
                    {"origin": [ 2.6, 16.0, -2.2], "size": [3.2, 3.6, 3.2], "uv": uv_all(32, 32, 32, 32)},
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "archivador_oficina.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:archivador_oficina",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
            },
            "components": {
                "minecraft:display_name": "Archivador de Oficina FNAF",
                "minecraft:geometry": "geometry.fnaf1_archivador_oficina",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_archivador_oficina", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-7, 0, -7], "size": [14, 16, 14]},
                "minecraft:selection_box": {"origin": [-7, 0, -7], "size": [14, 16, 14]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.8},
                "minecraft:light_dampening": 0,
            },
            "permutations": cardinal_perms(),
        },
    })

    # ─────────────────────────────────────────────────────────
    # 4. REJILLA DE VENTILACIÓN 3D (`fnaf1:ducto_ventilacion`)
    # ─────────────────────────────────────────────────────────
    vt = Image.new("RGBA", (32, 32), (82, 88, 94, 255))
    dv = ImageDraw.Draw(vt)
    dv.rectangle([0, 0, 31, 31], fill=(84, 90, 96, 255), outline=(44, 48, 54, 255), width=2)
    dv.rectangle([3, 3, 28, 28], fill=(18, 20, 24, 255))
    for y in range(5, 27, 4):
        dv.rectangle([4, y, 27, y + 1], fill=(104, 112, 120, 255))
    for cx, cy in [(2, 2), (29, 2), (2, 29), (29, 29)]:
        dv.point((cx, cy), fill=(160, 166, 174, 255))
    add_noise(vt, 4, seed=804)
    vt.save(os.path.join(TEX_B, "ducto_ventilacion.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_ducto_ventilacion.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_ducto_ventilacion", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "vent", "pivot": [0, 8, 8],
                "cubes": [
                    {"origin": [-7.0, 2.0, 6.2], "size": [14.0, 11.0, 1.8], "uv": uv_all(0, 0, 32, 32)},
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "ducto_ventilacion.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:ducto_ventilacion",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
            },
            "components": {
                "minecraft:display_name": "Rejilla de Ventilacion FNAF",
                "minecraft:geometry": "geometry.fnaf1_ducto_ventilacion",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_ducto_ventilacion", "render_method": "opaque"}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-7, 2, 6], "size": [14, 11, 2]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                "minecraft:light_dampening": 0,
            },
            "permutations": cardinal_perms(),
        },
    })

    # ─────────────────────────────────────────────────────────
    # 5. TAPETE / ALFOMBRA DE SEGURIDAD DELGADA (`fnaf1:tapete_oficina`)
    # ─────────────────────────────────────────────────────────
    tp = Image.new("RGBA", (32, 32), (44, 34, 38, 255))
    dt = ImageDraw.Draw(tp)
    # Textura de alfombra industrial burdeos oscuro / carbón con marco cosido y estrellitas sutiles Fazbear!
    dt.rectangle([0, 0, 31, 31], fill=(42, 36, 40, 255))
    dt.rectangle([1, 1, 30, 30], fill=(66, 28, 34, 255), outline=(28, 24, 28, 255))
    dt.rectangle([3, 3, 28, 28], fill=(54, 24, 30, 255), outline=(146, 118, 62, 255))
    for y in range(5, 27, 3):
        dt.line([(5, y), (26, y)], fill=(44, 20, 24, 255))
    # Pequeños destellos dorados sutiles en el tejido (estilo tapete clásico de pizzería/oficina 90s)
    for sx, sy in [(8, 8), (22, 10), (15, 16), (9, 23), (23, 22)]:
        dt.rectangle([sx, sy, sx + 1, sy + 1], fill=(168, 138, 68, 255))
    add_noise(tp, 5, seed=805)
    tp.save(os.path.join(TEX_B, "tapete_oficina.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_tapete_oficina.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_tapete_oficina", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "mat", "pivot": [0, 0, 0],
                "cubes": [
                    {"origin": [-8.0, 0.0, -8.0], "size": [16.0, 0.55, 16.0], "uv": uv_all(0, 0, 32, 32)},
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "tapete_oficina.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:tapete_oficina",
                "menu_category": {"category": "items"},
            },
            "components": {
                "minecraft:display_name": "Tapete de Oficina FNAF",
                "minecraft:geometry": "geometry.fnaf1_tapete_oficina",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_tapete_oficina", "render_method": "opaque"}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-8, 0, -8], "size": [16, 1, 16]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.3},
                "minecraft:light_dampening": 0,
            },
        },
    })

    # ─────────────────────────────────────────────────────────
    # 6. CABLES Y TUBERÍA CONDUIT EN PARED (`fnaf1:cables_pared`)
    # ─────────────────────────────────────────────────────────
    cp = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    dp = ImageDraw.Draw(cp)
    # Tubo metálico conduit (0..15, 0..15)
    dp.rectangle([0, 0, 15, 15], fill=(78, 84, 92, 255), outline=(44, 48, 54, 255))
    dp.rectangle([3, 0, 7, 15], fill=(112, 120, 130, 255))
    # Cable rojo (16..31, 0..15)
    dp.rectangle([16, 0, 31, 15], fill=(176, 36, 36, 255))
    # Cable azul (0..15, 16..31)
    dp.rectangle([0, 16, 15, 31], fill=(38, 84, 164, 255))
    # Cable negro/amarillo (16..31, 16..31)
    dp.rectangle([16, 16, 31, 31], fill=(30, 32, 36, 255))
    dp.rectangle([20, 16, 25, 31], fill=(198, 164, 44, 255))
    add_noise(cp, 4, seed=806)
    cp.save(os.path.join(TEX_B, "cables_pared.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_cables_pared.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_cables_pared", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "pipes", "pivot": [0, 8, 8],
                "cubes": [
                    # Tubo conduit vertical pegado a la pared
                    {"origin": [-5.0, 0.0, 6.4], "size": [1.8, 16.0, 1.6], "uv": uv_all(0, 0, 16, 16)},
                    {"origin": [ 3.2, 0.0, 6.4], "size": [1.8, 16.0, 1.6], "uv": uv_all(0, 0, 16, 16)},
                    # Cables sueltos cruzados y colgando
                    {"origin": [-2.2, 0.0, 6.8], "size": [1.1, 16.0, 1.0], "uv": uv_all(16, 0, 16, 16)},
                    {"origin": [ 0.5, 0.0, 6.9], "size": [1.1, 16.0, 1.0], "uv": uv_all(0, 16, 16, 16)},
                    {"origin": [-6.5, 11.0, 6.2], "size": [13.0, 1.2, 1.6], "uv": uv_all(16, 16, 16, 16)},
                    {"origin": [-6.5, 4.0, 6.2], "size": [13.0, 1.2, 1.6], "uv": uv_all(0, 0, 16, 16)},
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "cables_pared.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:cables_pared",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
            },
            "components": {
                "minecraft:display_name": "Cables y Tuberias de Pared FNAF",
                "minecraft:geometry": "geometry.fnaf1_cables_pared",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_cables_pared", "render_method": "opaque"}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-7, 0, 6], "size": [14, 16, 2]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.3},
                "minecraft:light_dampening": 0,
            },
            "permutations": cardinal_perms(),
        },
    })

    # ─────────────────────────────────────────────────────────
    # 7. RELOJ ANALÓGICO DE PARED (`fnaf1:reloj_pared`)
    # ─────────────────────────────────────────────────────────
    rk = Image.new("RGBA", (32, 32), (30, 32, 36, 255))
    dr = ImageDraw.Draw(rk)
    # Carátula blanca redonda (0..31, 0..31)
    dr.ellipse([2, 2, 29, 29], fill=(232, 228, 214, 255), outline=(24, 26, 30, 255), width=3)
    # Marcas de horas
    for px, py in [(15, 5), (26, 15), (15, 26), (5, 15), (21, 7), (24, 10), (24, 21), (21, 24), (10, 24), (7, 21), (7, 10), (10, 7)]:
        dr.rectangle([px, py, px + 1, py + 1], fill=(38, 40, 44, 255))
    # Manecillas marcando las 12:00 AM!
    dr.line([(15, 16), (15, 7)], fill=(20, 22, 26, 255), width=2)
    dr.line([(15, 16), (17, 8)], fill=(180, 32, 32, 255), width=1)
    dr.ellipse([14, 14, 17, 17], fill=(20, 22, 26, 255))
    rk.save(os.path.join(TEX_B, "reloj_pared.png"))

    write_json(os.path.join(RP, "models", "blocks", "fnaf1_reloj_pared.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_reloj_pared", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "clock", "pivot": [0, 8, 8],
                "cubes": [
                    {"origin": [-4.5, 3.5, 6.5], "size": [9.0, 9.0, 1.5], "uv": uv_all(0, 0, 32, 32)},
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "reloj_pared.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:reloj_pared",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
            },
            "components": {
                "minecraft:display_name": "Reloj de Pared FNAF",
                "minecraft:geometry": "geometry.fnaf1_reloj_pared",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_reloj_pared", "render_method": "opaque"}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-5, 3, 6], "size": [10, 10, 2]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.3},
                "minecraft:light_dampening": 0,
            },
            "permutations": cardinal_perms(),
        },
    })

    # ─────────────────────────────────────────────────────────
    # 8. VIDRIO ANTILUZ CRISTALINO (`fnaf1:vidrio_oficina` — light_dampening: 15!!)
    #    100% transparente para mirar afuera, pero BLOQUEA TOTALMENTE la fuga de luz
    #    de la oficina hacia los pasillos (¡obliga a usar LIGHT para ver a Bonnie/Chica!)
    # ─────────────────────────────────────────────────────────
    vg = Image.new("RGBA", (32, 32), (160, 190, 200, 26))
    dvg = ImageDraw.Draw(vg)
    # Marco fino industrial metálico en los bordes + reflejo sutil diagonal
    dvg.rectangle([0, 0, 31, 31], outline=(58, 66, 72, 220), width=1)
    dvg.line([(4, 10), (10, 4)], fill=(220, 240, 248, 88), width=1)
    dvg.line([(6, 12), (12, 6)], fill=(220, 240, 248, 52), width=1)
    dvg.line([(20, 27), (27, 20)], fill=(220, 240, 248, 56), width=1)
    vg.save(os.path.join(TEX_B, "vidrio_oficina.png"))

    write_json(os.path.join(BP, "blocks", "vidrio_oficina.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:vidrio_oficina",
                "menu_category": {"category": "construction"},
            },
            "components": {
                "minecraft:display_name": "Cristal de Seguridad FNAF",
                "minecraft:geometry": "minecraft:geometry.full_block",
                "minecraft:material_instances": {
                    "*": {
                        "texture": "fnaf1_vidrio_oficina",
                        "render_method": "blend",
                        "ambient_occlusion": False,
                        "face_dimming": False,
                    }
                },
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.6},
                "minecraft:light_dampening": 15,
            },
        },
    })

    # 9. Subir brillo cálido de `fnaf1:lampara_oficina` encendida a 10 (y 0 en apagón!)
    lam_path = os.path.join(BP, "blocks", "lampara_oficina.json")
    if os.path.exists(lam_path):
        with open(lam_path, "r", encoding="utf-8") as f:
            lam = json.load(f)
        lam["minecraft:block"]["components"]["minecraft:light_emission"] = 10
        for perm in lam["minecraft:block"].get("permutations", []):
            if "1" in perm.get("condition", ""):
                perm["components"]["minecraft:light_emission"] = 10
        write_json(lam_path, lam)

    # Registrar todas las nuevas texturas en RP/textures/terrain_texture.json
    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    with open(tt_path, "r", encoding="utf-8") as f:
        tt = json.load(f)
    for k, fname in [
        ("fnaf1_estante_oficina",    "estante_oficina"),
        ("fnaf1_archivador_oficina", "archivador_oficina"),
        ("fnaf1_ducto_ventilacion",  "ducto_ventilacion"),
        ("fnaf1_tapete_oficina",     "tapete_oficina"),
        ("fnaf1_cables_pared",       "cables_pared"),
        ("fnaf1_reloj_pared",        "reloj_pared"),
        ("fnaf1_vidrio_oficina",     "vidrio_oficina"),
    ]:
        tt["texture_data"][k] = {"textures": f"textures/fnaf1/blocks/{fname}"}
    write_json(tt_path, tt)

    # 10. Nieblas actualizadas:
    #     - `fnaf1_horror_fog.json` (4.8..10.8): oficina cálida y súper clara, pasillos a 10+ bloques oscuridad TOTAL!
    #     - `fnaf1_cam6_fog.json`   (0.0..0.25): negro sólido absoluto para CAM 6 (imposible ver la cocina al spamear!)
    write_json(os.path.join(RP, "fogs", "fnaf1_horror_fog.json"), {
        "format_version": "1.16.100",
        "minecraft:fog_settings": {
            "description": {"identifier": "fnaf1:horror_fog"},
            "distance": {
                "air": {
                    "fog_start": 4.8,
                    "fog_end": 10.8,
                    "fog_color": "#05060A",
                    "render_distance_type": "fixed",
                }
            },
        },
    })
    write_json(os.path.join(RP, "fogs", "fnaf1_cam6_fog.json"), {
        "format_version": "1.16.100",
        "minecraft:fog_settings": {
            "description": {"identifier": "fnaf1:cam6_fog"},
            "distance": {
                "air": {
                    "fog_start": 0.0,
                    "fog_end": 0.25,
                    "fog_color": "#050608",
                    "render_distance_type": "fixed",
                }
            },
        },
    })

    print("OK: 7 nuevos/mejorados props 3D de oficina + vidrio antiluz + fogs v6 generados.")


if __name__ == "__main__":
    build_props()
