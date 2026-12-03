"""
Generador v4 de FNAF 1:
  1. Nieblas de terror reales en Bedrock (RP/fogs/):
     - fnaf1:horror_fog  -> Oscuridad claustrofóbica de pizzería nocturna (#030206, 3.2..13.0)
     - fnaf1:luz_fog     -> Apertura rápida al presionar LIGHT (#06050a, 6.5..17.5)
     - fnaf1:cam_fog     -> Bruma oscura verdosa de monitor CCTV (#09100d, 4.5..22.0)
     - fnaf1:apagon_fog  -> Apagón total 0% energía (#010102, 0.8..5.5)
  2. Emisiones de luz reducidas en monitor, pila_monitores, cupcake y botones (para que NO arruinen la oscuridad).
  3. Cortinas de terciopelo morado con estrellas doradas:
     - Bloque `fnaf1:cortina_estrellas` (textura 32x32 con pliegues y estrellas)
     - Entidad animada 3D `fnaf1:cortina_pirate` (4 fases: 0=cerrada, 1=asomando, 2=abierta, 3=abierta total/vacía)
     - Cartel `fnaf1:cartel_pirate` ahora interactivo con estado `fnaf1:itsme` ("SORRY! OUT OF ORDER" <-> "IT'S ME")!
  4. Pizza 3D comestible en 4 rebanadas reales (`fnaf1:pizza_mesa`, estado `fnaf1:porciones: 0..4` + `fnaf1:pizza_cc`).
  5. 6 props temáticos 3D para dar vida y terror a TODAS las salas de cámaras:
     - `fnaf1:cabeza_repuesto` (3 variantes: 0=Freddy, 1=Bonnie, 2=Endoesqueleto) -> Backstage CAM 5
     - `fnaf1:cajas_pizza`     (pila torcida de 3 cajas de pizza Freddy's) -> Cocina, Comedor, Pasillos
     - `fnaf1:cubeta_trapeador` (cubeta amarilla + trapeador inclinado) -> Supply Closet CAM 3 y Baños
     - `fnaf1:caja_electrica`  (tablero industrial de fusibles con LEDs tenues) -> Backstage, Closet, Pasillos
     - `fnaf1:cables_techo`    (cables negros colgantes del techo) -> Oficina, Pasillos, Backstage
     - `fnaf1:letrero_banos`   (placas MEN / WOMEN para el corredor de Baños CAM 7)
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
TEX_E = os.path.join(RP, "textures", "fnaf1", "entity")


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(round(v))))


def add_noise(img, amount=6, seed=7):
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            d = rng.randint(-amount, amount)
            px[x, y] = (clamp(r + d), clamp(g + d), clamp(b + d), a)
    return img


def cardinal_perms():
    return [
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'north'", "components": {"minecraft:transformation": {"rotation": [0, 0, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'east'",  "components": {"minecraft:transformation": {"rotation": [0, 270, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'south'", "components": {"minecraft:transformation": {"rotation": [0, 180, 0]}}},
        {"condition": "q.block_state('minecraft:cardinal_direction') == 'west'",  "components": {"minecraft:transformation": {"rotation": [0, 90, 0]}}},
    ]


# ─────────────────────────────────────────────────────────────
# 1. NIEBLAS DE TERROR BEDROCK (RP/fogs/)
# ─────────────────────────────────────────────────────────────
def build_fogs():
    presets = [
        ("fnaf1_horror_fog.json", "fnaf1:horror_fog", 3.0, 12.5, "#030206"),
        ("fnaf1_luz_fog.json",    "fnaf1:luz_fog",    6.5, 17.5, "#06050a"),
        ("fnaf1_cam_fog.json",    "fnaf1:cam_fog",    4.5, 22.0, "#08100d"),
        ("fnaf1_apagon_fog.json", "fnaf1:apagon_fog", 0.8,  5.5, "#010102"),
    ]
    for fname, fid, start, end, color in presets:
        write_json(os.path.join(RP, "fogs", fname), {
            "format_version": "1.16.100",
            "minecraft:fog_settings": {
                "description": {"identifier": fid},
                "distance": {
                    "air": {
                        "fog_start": start,
                        "fog_end": end,
                        "fog_color": color,
                        "render_distance_type": "fixed",
                    }
                }
            }
        })


# ─────────────────────────────────────────────────────────────
# 2. REDUCIR EMISIONES DE LUZ EN BLOQUES DE OFICINA
# ─────────────────────────────────────────────────────────────
def tune_office_light_emissions():
    adjustments = {
        "monitor.json": 2,
        "pila_monitores.json": 1,
        "cupcake.json": 0,
    }
    for fname, lvl in adjustments.items():
        p = os.path.join(BP, "blocks", fname)
        if os.path.isfile(p):
            d = json.load(open(p, encoding="utf-8"))
            d["minecraft:block"]["components"]["minecraft:light_emission"] = lvl
            write_json(p, d)

    for fname in ("boton_puerta.json", "boton_luz.json"):
        p = os.path.join(BP, "blocks", fname)
        if os.path.isfile(p):
            d = json.load(open(p, encoding="utf-8"))
            for perm in d["minecraft:block"].get("permutations", []):
                cond = perm.get("condition", "")
                if "== 0" in cond:
                    perm["components"]["minecraft:light_emission"] = 1
                elif "== 1" in cond:
                    perm["components"]["minecraft:light_emission"] = 6
            write_json(p, d)


# ─────────────────────────────────────────────────────────────
# 3. TEXTURAS PIXEL-ART v4
# ─────────────────────────────────────────────────────────────
def draw_star(draw, cx, cy, col=(236, 198, 66, 255), big=False):
    draw.point((cx, cy), fill=col)
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        draw.point((cx + dx, cy + dy), fill=col)
    if big:
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            draw.point((cx + dx, cy + dy), fill=(195, 155, 42, 255))
        for dx, dy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            draw.point((cx + dx, cy + dy), fill=(252, 224, 110, 255))


def build_v4_textures():
    os.makedirs(TEX_B, exist_ok=True)
    os.makedirs(TEX_E, exist_ok=True)

    # A) CORTINA DE TERCIOPELO MORADO CON ESTRELLAS DORADAS (32x32 bloque + 64x64 entidad!)
    for sz, out_path, seed in [
        (32, os.path.join(TEX_B, "cortina_estrellas.png"), 401),
        (64, os.path.join(TEX_E, "cortina_pirate.png"), 402),
    ]:
        c = Image.new("RGBA", (sz, sz), (62, 22, 84, 255))
        dc = ImageDraw.Draw(c)
        fold_w = 8 if sz == 32 else 8
        for x in range(sz):
            phase = (x % fold_w) / float(fold_w)
            # Sombreado de pliegue vertical realista de terciopelo!
            if phase < 0.25:
                col = (40, 13, 58, 255)
            elif phase < 0.55:
                col = (74, 26, 102, 255)
            elif phase < 0.8:
                col = (94, 34, 126, 255)
            else:
                col = (52, 18, 72, 255)
            dc.line([(x, 0), (x, sz - 1)], fill=col)
        # Borde dorado inferior y cenefa superior
        dc.rectangle([0, sz - 3, sz - 1, sz - 1], fill=(168, 128, 34, 255))
        dc.rectangle([0, 0, sz - 1, 2], fill=(34, 10, 48, 255))
        # Estrellas doradas distribuidas!
        rng = random.Random(seed)
        stars = (
            [(5, 7, True), (19, 5, False), (26, 14, True), (11, 19, False), (4, 26, False), (22, 25, True)]
            if sz == 32 else
            [(6, 8, True), (20, 6, False), (34, 12, True), (50, 9, True),
             (12, 24, True), (28, 22, False), (44, 26, True), (58, 20, False),
             (8, 40, False), (22, 38, True), (38, 42, True), (54, 38, False),
             (14, 54, True), (32, 52, False), (48, 54, True)]
        )
        for sx, sy, big in stars:
            draw_star(dc, sx, sy, big=big)
        add_noise(c, 5, seed=seed)
        c.save(out_path)

    # B) CARTEL PIRATE COVE ALTERNO "IT'S ME" (32x32)
    its = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    di = ImageDraw.Draw(its)
    di.rectangle([1, 2, 30, 26], fill=(142, 118, 86, 255), outline=(66, 48, 30, 255))
    di.rectangle([3, 4, 28, 24], fill=(224, 212, 184, 255), outline=(92, 68, 46, 255))
    # Texto oscuro sangriento pixel-art "IT'S ME"
    red = (146, 18, 22, 255)
    # I T ' S
    di.rectangle([6, 7, 7, 13], fill=red)
    di.rectangle([9, 7, 13, 8], fill=red); di.rectangle([11, 7, 11, 13], fill=red)
    di.rectangle([15, 7, 15, 9], fill=red)
    di.rectangle([17, 7, 21, 8], fill=red); di.rectangle([17, 10, 21, 10], fill=red); di.rectangle([17, 12, 21, 13], fill=red)
    di.rectangle([17, 8, 18, 10], fill=red); di.rectangle([20, 10, 21, 12], fill=red)
    # M E
    di.rectangle([9, 16, 10, 22], fill=red); di.rectangle([14, 16, 15, 22], fill=red)
    di.point((11, 17), fill=red); di.point((12, 18), fill=red); di.point((13, 17), fill=red)
    di.rectangle([18, 16, 19, 22], fill=red); di.rectangle([19, 16, 22, 17], fill=red)
    di.rectangle([19, 19, 21, 19], fill=red); di.rectangle([19, 21, 22, 22], fill=red)
    # Manchas oscuras
    for mx, my in [(5, 20), (25, 8), (24, 21), (7, 16)]:
        di.rectangle([mx, my, mx + 1, my + 1], fill=(88, 14, 18, 255))
    di.rectangle([14, 26, 17, 31], fill=(82, 54, 32, 255))
    add_noise(its, 5, seed=403)
    its.save(os.path.join(TEX_B, "cartel_pirate_itsme.png"))

    # C) CABEZAS DE REPUESTO (Backstage CAM 5) — 3 texturas 32x32 (Freddy, Bonnie, Endo)
    for name, main_c, snout_c, ear_c, eye_c, hat_c, seed in [
        ("cabeza_freddy.png", (116, 68, 34, 255), (156, 108, 66, 255), (96, 54, 26, 255), (16, 14, 18, 255), (22, 22, 26, 255), 410),
        ("cabeza_bonnie.png", (84, 72, 142, 255), (126, 114, 176, 255), (72, 60, 128, 255), (16, 14, 18, 255), (156, 36, 48, 255), 411),
        ("cabeza_endo.png",   (118, 124, 134, 255), (86, 92, 102, 255), (68, 72, 80, 255), (210, 42, 42, 255), (50, 54, 62, 255), 412),
    ]:
        img = Image.new("RGBA", (32, 32), main_c)
        d = ImageDraw.Draw(img)
        # Cara frontal (0..15, 0..15)
        d.rectangle([0, 0, 15, 15], fill=main_c)
        # Cuencas de ojos huecas y tenebrosas!
        d.rectangle([2, 3, 6, 7], fill=(10, 10, 12, 255))
        d.rectangle([9, 3, 13, 7], fill=(10, 10, 12, 255))
        if name == "cabeza_endo.png":
            d.rectangle([4, 5, 4, 5], fill=eye_c)
            d.rectangle([11, 5, 11, 5], fill=eye_c)
            # Dientes metálicos
            for tx in range(3, 13, 2):
                d.rectangle([tx, 11, tx, 13], fill=(214, 218, 224, 255))
        else:
            # Puntito blanco inquietante dentro de la cuenca oscura
            d.point((4, 5), fill=(180, 185, 195, 255))
            d.point((11, 5), fill=(180, 185, 195, 255))
            # Hocico + nariz negra
            d.rectangle([3, 8, 12, 13], fill=snout_c)
            d.rectangle([6, 8, 9, 10], fill=(18, 16, 20, 255))
            # Dientes animatrónicos
            for tx in range(4, 12, 2):
                d.point((tx, 14), fill=(210, 206, 194, 255))
        # Laterales/atrás (16..31, 0..15)
        d.rectangle([16, 0, 31, 15], fill=ear_c)
        d.rectangle([16, 12, 31, 15], fill=(40, 36, 38, 255))
        # Orejas (0..15, 16..31)
        d.rectangle([0, 16, 15, 31], fill=ear_c)
        d.rectangle([3, 19, 12, 28], fill=snout_c)
        # Sombrero / detalle metal (16..31, 16..31)
        d.rectangle([16, 16, 31, 31], fill=hat_c)
        add_noise(img, 5, seed=seed)
        img.save(os.path.join(TEX_B, name))

    # D) PILA DE CAJAS DE PIZZA FREDDY'S (32x32)
    cp = Image.new("RGBA", (32, 32), (222, 214, 198, 255))
    dcp = ImageDraw.Draw(cp)
    # Tapa arriba (0..15, 0..15): caja blanca/crema con logo rojo y cuadro ajedrezado
    dcp.rectangle([0, 0, 15, 15], fill=(224, 216, 202, 255), outline=(172, 162, 146, 255))
    dcp.rectangle([2, 2, 13, 13], outline=(182, 34, 38, 255))
    dcp.ellipse([4, 4, 11, 11], fill=(186, 38, 40, 255))
    dcp.rectangle([6, 6, 9, 9], fill=(238, 194, 62, 255))
    # Bordes laterales de caja (0..15, 16..31): cartón + franja roja
    dcp.rectangle([0, 16, 15, 31], fill=(196, 184, 164, 255))
    dcp.rectangle([0, 20, 15, 24], fill=(176, 34, 38, 255))
    # Cartón inferior (16..31, 0..31)
    dcp.rectangle([16, 0, 31, 31], fill=(176, 160, 136, 255))
    add_noise(cp, 5, seed=415)
    cp.save(os.path.join(TEX_B, "cajas_pizza.png"))

    # E) CUBETA Y TRAPEADOR DE LIMPIEZA (Supply Closet CAM 3) (32x32)
    cb = Image.new("RGBA", (32, 32), (0, 0, 0, 255))
    dcb = ImageDraw.Draw(cb)
    # Cubeta amarilla industrial (0..15, 0..15)
    dcb.rectangle([0, 0, 15, 15], fill=(208, 166, 34, 255))
    dcb.rectangle([0, 0, 15, 2], fill=(154, 120, 22, 255))
    dcb.rectangle([0, 13, 15, 15], fill=(138, 106, 20, 255))
    # Agua gris-azulada interior (16..31, 0..15)
    dcb.rectangle([16, 0, 31, 15], fill=(66, 94, 112, 255))
    dcb.rectangle([18, 2, 29, 13], fill=(82, 116, 138, 255))
    # Palo de madera del trapeador (0..15, 16..31)
    dcb.rectangle([0, 16, 15, 31], fill=(142, 98, 56, 255))
    dcb.line([(4, 16), (4, 31)], fill=(112, 74, 40, 255))
    # Mechudo de tela sucia (16..31, 16..31)
    dcb.rectangle([16, 16, 31, 31], fill=(168, 162, 146, 255))
    for x in range(17, 31, 2):
        dcb.line([(x, 16), (x, 31)], fill=(122, 116, 104, 255))
    add_noise(cb, 5, seed=416)
    cb.save(os.path.join(TEX_B, "cubeta_trapeador.png"))

    # F) CAJA ELÉCTRICA / TABLERO DE FUSIBLES (32x32)
    ce = Image.new("RGBA", (32, 32), (56, 60, 68, 255))
    dce = ImageDraw.Draw(ce)
    dce.rectangle([1, 1, 30, 30], fill=(74, 80, 88, 255), outline=(36, 40, 46, 255))
    dce.rectangle([4, 4, 27, 27], fill=(58, 62, 70, 255), outline=(42, 46, 52, 255))
    # Franja de peligro amarilla/negra arriba
    for x in range(5, 27, 4):
        dce.rectangle([x, 5, x + 1, 8], fill=(214, 172, 28, 255))
        dce.rectangle([x + 2, 5, x + 3, 8], fill=(24, 24, 28, 255))
    # Interruptores internos y LEDs
    for row in (12, 16, 20):
        dce.rectangle([7, row, 12, row + 2], fill=(26, 28, 32, 255))
        dce.rectangle([15, row, 20, row + 2], fill=(26, 28, 32, 255))
    dce.rectangle([23, 12, 25, 14], fill=(210, 36, 36, 255))  # LED rojo
    dce.rectangle([23, 17, 25, 19], fill=(218, 152, 28, 255)) # LED ámbar
    dce.rectangle([7, 24, 24, 25], fill=(116, 122, 132, 255))
    add_noise(ce, 4, seed=417)
    ce.save(os.path.join(TEX_B, "caja_electrica.png"))

    # G) CABLES COLGANTES DE TECHO (32x32 con transparencia)
    cab = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    dcab = ImageDraw.Draw(cab)
    # Caja de empalme arriba
    dcab.rectangle([11, 0, 20, 4], fill=(42, 44, 50, 255))
    # Cables negros curvos/colgantes + chispita de cobre en un extremo
    dcab.line([(13, 4), (7, 14), (10, 24), (14, 29)], fill=(20, 20, 24, 255), width=2)
    dcab.line([(16, 4), (18, 16), (15, 26)], fill=(28, 28, 34, 255), width=2)
    dcab.line([(19, 4), (25, 13), (22, 22), (17, 28)], fill=(18, 18, 22, 255), width=2)
    dcab.line([(8, 15), (16, 20), (24, 14)], fill=(34, 34, 40, 255), width=1)
    dcab.rectangle([14, 26, 16, 28], fill=(186, 114, 48, 255))  # punta de cobre expuesta
    add_noise(cab, 3, seed=418)
    cab.save(os.path.join(TEX_B, "cables_techo.png"))

    # H) LETREROS DE BAÑOS (MEN / WOMEN) (32x32)
    for fname, bg_c, icon_c, is_women, seed in [
        ("letrero_men.png",   (36, 62, 112, 255), (214, 220, 232, 255), False, 419),
        ("letrero_women.png", (118, 42, 68, 255), (232, 214, 224, 255), True,  420),
    ]:
        lb = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lb)
        dl.rectangle([4, 4, 27, 27], fill=(28, 30, 36, 255), outline=(140, 144, 154, 255))
        dl.rectangle([6, 6, 25, 25], fill=bg_c)
        # Silueta estilizada
        dl.rectangle([14, 8, 17, 11], fill=icon_c) # cabeza
        if is_women:
            dl.polygon([(15, 12), (16, 12), (20, 20), (11, 20)], fill=icon_c)
            dl.rectangle([13, 20, 14, 24], fill=icon_c)
            dl.rectangle([17, 20, 18, 24], fill=icon_c)
        else:
            dl.rectangle([13, 12, 18, 18], fill=icon_c)
            dl.rectangle([11, 13, 12, 17], fill=icon_c)
            dl.rectangle([19, 13, 20, 17], fill=icon_c)
            dl.rectangle([13, 18, 15, 24], fill=icon_c)
            dl.rectangle([16, 18, 18, 24], fill=icon_c)
        add_noise(lb, 4, seed=seed)
        lb.save(os.path.join(TEX_B, fname))


# ─────────────────────────────────────────────────────────────
# 4. BLOQUES 3D + PIZZA COMESTIBLE + CORTINA ANIMADA PIRATE COVE
# ─────────────────────────────────────────────────────────────
def build_v4_blocks_and_curtain():
    # A) BLOQUE CORTINA DE TERCIOPELO CON ESTRELLAS (fnaf1:cortina_estrellas)
    write_json(os.path.join(BP, "blocks", "cortina_estrellas.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {"identifier": "fnaf1:cortina_estrellas", "menu_category": {"category": "construction"}},
            "components": {
                "minecraft:display_name": "Cortina de Estrellas FNAF",
                "minecraft:geometry": "minecraft:geometry.full_block",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_cortina_estrellas", "render_method": "opaque"}},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.6},
            }
        }
    })

    # B) ACTUALIZAR CARTEL PIRATE COVE con estado interactivo `fnaf1:itsme` + `fnaf1:cartel_pirate_cc`
    write_json(os.path.join(BP, "blocks", "cartel_pirate.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:cartel_pirate",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
                "states": {"fnaf1:itsme": [0, 1]}
            },
            "components": {
                "minecraft:display_name": "Cartel Pirate Cove FNAF",
                "minecraft:geometry": "geometry.fnaf1_cartel_pirate",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_cartel_pirate", "render_method": "alpha_test"}},
                "minecraft:collision_box": {"origin": [-4, 0, -2], "size": [8, 16, 4]},
                "minecraft:selection_box": {"origin": [-6, 0, -2], "size": [12, 16, 4]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.6},
                "minecraft:light_dampening": 0,
                "fnaf1:cartel_pirate_cc": {}
            },
            "permutations": cardinal_perms() + [
                {"condition": "q.block_state('fnaf1:itsme') == 0", "components": {"minecraft:material_instances": {"*": {"texture": "fnaf1_cartel_pirate", "render_method": "alpha_test"}}}},
                {"condition": "q.block_state('fnaf1:itsme') == 1", "components": {"minecraft:material_instances": {"*": {"texture": "fnaf1_cartel_pirate_itsme", "render_method": "alpha_test"}}}},
            ]
        }
    })

    # C) PIZZA 3D COMESTIBLE EN 4 REBANADAS REALES (fnaf1:pizza_mesa)
    #    4 cuadrantes sobre la bandeja (NW, NE, SW, SE) que desaparecen uno por uno!
    base_props = [
        # Bandeja metálica base (10.5 x 0.4 x 10.5)
        {"origin": [-6.7, 0, -5.2], "size": [10.4, 0.4, 10.4], "uv": {
            "up":    {"uv": [16, 0], "uv_size": [16, 12]}, "down":  {"uv": [16, 0], "uv_size": [16, 12]},
            "north": {"uv": [16, 12], "uv_size": [16, 4]}, "south": {"uv": [16, 12], "uv_size": [16, 4]},
            "east":  {"uv": [16, 12], "uv_size": [16, 4]}, "west":  {"uv": [16, 12], "uv_size": [16, 4]}
        }},
        # Vaso rojo de refresco al lado
        {"origin": [4.2, 0, -4.5], "size": [2.8, 4.5, 2.8], "uv": {
            "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
            "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
            "up":    {"uv": [0, 16], "uv_size": [16, 4]},  "down":  {"uv": [0, 16], "uv_size": [16, 4]}
        }},
        # Gorrito de cumpleaños (2 pisos)
        {"origin": [3.8, 0, 1.5], "size": [3.6, 2.5, 3.6], "uv": {
            "north": {"uv": [16, 20], "uv_size": [16, 12]}, "south": {"uv": [16, 20], "uv_size": [16, 12]},
            "east":  {"uv": [16, 20], "uv_size": [16, 12]}, "west":  {"uv": [16, 20], "uv_size": [16, 12]},
            "up":    {"uv": [16, 16], "uv_size": [16, 16]}, "down":  {"uv": [16, 16], "uv_size": [16, 16]}
        }},
        {"origin": [4.6, 2.5, 2.3], "size": [2.0, 2.5, 2.0], "uv": {
            "north": {"uv": [16, 16], "uv_size": [16, 12]}, "south": {"uv": [16, 16], "uv_size": [16, 12]},
            "east":  {"uv": [16, 16], "uv_size": [16, 12]}, "west":  {"uv": [16, 16], "uv_size": [16, 12]},
            "up":    {"uv": [16, 16], "uv_size": [16, 4]},  "down":  {"uv": [16, 16], "uv_size": [16, 4]}
        }},
    ]
    # En la cara superior de Bedrock, V recorre Z en sentido inverso.
    slices = [
        # Cuadrante 1 (NW)
        {"origin": [-6.4, 0.4, -4.9], "size": [4.8, 0.95, 4.8], "uv": {
            "up": {"uv": [0, 8], "uv_size": [8, -8]}, "down": {"uv": [16, 0], "uv_size": [8, 8]},
            "north": {"uv": [16, 0], "uv_size": [8, 3]}, "south": {"uv": [16, 0], "uv_size": [8, 3]},
            "east":  {"uv": [16, 0], "uv_size": [8, 3]}, "west":  {"uv": [16, 0], "uv_size": [8, 3]}
        }},
        # Cuadrante 2 (NE)
        {"origin": [-1.5, 0.4, -4.9], "size": [4.8, 0.95, 4.8], "uv": {
            "up": {"uv": [8, 8], "uv_size": [8, -8]}, "down": {"uv": [16, 0], "uv_size": [8, 8]},
            "north": {"uv": [16, 0], "uv_size": [8, 3]}, "south": {"uv": [16, 0], "uv_size": [8, 3]},
            "east":  {"uv": [16, 0], "uv_size": [8, 3]}, "west":  {"uv": [16, 0], "uv_size": [8, 3]}
        }},
        # Cuadrante 3 (SW)
        {"origin": [-6.4, 0.4, 0.0], "size": [4.8, 0.95, 4.8], "uv": {
            "up": {"uv": [0, 16], "uv_size": [8, -8]}, "down": {"uv": [16, 0], "uv_size": [8, 8]},
            "north": {"uv": [16, 0], "uv_size": [8, 3]}, "south": {"uv": [16, 0], "uv_size": [8, 3]},
            "east":  {"uv": [16, 0], "uv_size": [8, 3]}, "west":  {"uv": [16, 0], "uv_size": [8, 3]}
        }},
        # Cuadrante 4 (SE)
        {"origin": [-1.5, 0.4, 0.0], "size": [4.8, 0.95, 4.8], "uv": {
            "up": {"uv": [8, 16], "uv_size": [8, -8]}, "down": {"uv": [16, 0], "uv_size": [8, 8]},
            "north": {"uv": [16, 0], "uv_size": [8, 3]}, "south": {"uv": [16, 0], "uv_size": [8, 3]},
            "east":  {"uv": [16, 0], "uv_size": [8, 3]}, "west":  {"uv": [16, 0], "uv_size": [8, 3]}
        }},
    ]
    for eaten in range(5):  # 0 = 4 rebanadas, 4 = 0 rebanadas
        rem = 4 - eaten
        write_json(os.path.join(RP, "models", "blocks", f"fnaf1_pizza_mesa_{eaten}.geo.json"), {
            "format_version": "1.12.0",
            "minecraft:geometry": [{
                "description": {"identifier": f"geometry.fnaf1_pizza_mesa_{eaten}", "texture_width": 32, "texture_height": 32},
                "bones": [{"name": "pizza", "pivot": [0, 0, 0], "cubes": base_props + slices[:rem]}]
            }]
        })

    pizza_perms = list(cardinal_perms())
    for eaten in range(5):
        pizza_perms.append({
            "condition": f"q.block_state('fnaf1:porciones') == {eaten}",
            "components": {"minecraft:geometry": f"geometry.fnaf1_pizza_mesa_{eaten}"}
        })

    write_json(os.path.join(BP, "blocks", "pizza_mesa.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:pizza_mesa",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
                "states": {"fnaf1:porciones": [0, 1, 2, 3, 4]}
            },
            "components": {
                "minecraft:display_name": "Pizza Comestible FNAF",
                "minecraft:geometry": "geometry.fnaf1_pizza_mesa_0",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_pizza_mesa", "render_method": "opaque"}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-7, 0, -5], "size": [14, 5, 10]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.3},
                "minecraft:light_dampening": 0,
                "fnaf1:pizza_cc": {}
            },
            "permutations": pizza_perms
        }
    })

    # D) CABEZA DE REPUESTO ANIMATRÓNICA (3 variantes: 0=Freddy, 1=Bonnie, 2=Endo)
    #    Modelo Freddy (orejas redondas + sombrero) y modelo Bonnie (orejas largas)
    def make_head_geo(gid, bunny_ears=False, top_hat=False):
        cubes = [
            # Cráneo principal (9x9x9)
            {"origin": [-4.5, 0, -4.5], "size": [9, 9, 9], "uv": {
                "north": {"uv": [0, 0], "uv_size": [16, 16]},
                "south": {"uv": [16, 0], "uv_size": [16, 16]},
                "east":  {"uv": [16, 0], "uv_size": [16, 16]},
                "west":  {"uv": [16, 0], "uv_size": [16, 16]},
                "up":    {"uv": [16, 0], "uv_size": [16, 16]},
                "down":  {"uv": [16, 0], "uv_size": [16, 16]}
            }},
        ]
        if bunny_ears:
            cubes.extend([
                {"origin": [-4.0, 9, -1.0], "size": [2.4, 5.5, 2.0], "uv": {
                    "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                    "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                    "up":    {"uv": [0, 16], "uv_size": [16, 16]}, "down":  {"uv": [0, 16], "uv_size": [16, 16]}
                }},
                {"origin": [1.6, 9, -1.0], "size": [2.4, 5.5, 2.0], "uv": {
                    "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                    "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                    "up":    {"uv": [0, 16], "uv_size": [16, 16]}, "down":  {"uv": [0, 16], "uv_size": [16, 16]}
                }},
            ])
        else:
            cubes.extend([
                {"origin": [-6.0, 7.5, -1.0], "size": [2.6, 2.8, 2.0], "uv": {
                    "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                    "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                    "up":    {"uv": [0, 16], "uv_size": [16, 16]}, "down":  {"uv": [0, 16], "uv_size": [16, 16]}
                }},
                {"origin": [3.4, 7.5, -1.0], "size": [2.6, 2.8, 2.0], "uv": {
                    "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                    "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                    "up":    {"uv": [0, 16], "uv_size": [16, 16]}, "down":  {"uv": [0, 16], "uv_size": [16, 16]}
                }},
            ])
        if top_hat:
            cubes.extend([
                {"origin": [-3.0, 9.0, -3.0], "size": [6.0, 0.8, 6.0], "uv": {
                    "north": {"uv": [16, 16], "uv_size": [16, 16]}, "south": {"uv": [16, 16], "uv_size": [16, 16]},
                    "east":  {"uv": [16, 16], "uv_size": [16, 16]}, "west":  {"uv": [16, 16], "uv_size": [16, 16]},
                    "up":    {"uv": [16, 16], "uv_size": [16, 16]}, "down":  {"uv": [16, 16], "uv_size": [16, 16]}
                }},
                {"origin": [-2.0, 9.8, -2.0], "size": [4.0, 3.0, 4.0], "uv": {
                    "north": {"uv": [16, 16], "uv_size": [16, 16]}, "south": {"uv": [16, 16], "uv_size": [16, 16]},
                    "east":  {"uv": [16, 16], "uv_size": [16, 16]}, "west":  {"uv": [16, 16], "uv_size": [16, 16]},
                    "up":    {"uv": [16, 16], "uv_size": [16, 16]}, "down":  {"uv": [16, 16], "uv_size": [16, 16]}
                }},
            ])
        write_json(os.path.join(RP, "models", "blocks", f"{gid.replace('geometry.', '')}.geo.json"), {
            "format_version": "1.12.0",
            "minecraft:geometry": [{
                "description": {"identifier": gid, "texture_width": 32, "texture_height": 32},
                "bones": [{"name": "head", "pivot": [0, 0, 0], "cubes": cubes}]
            }]
        })

    make_head_geo("geometry.fnaf1_cabeza_freddy", bunny_ears=False, top_hat=True)
    make_head_geo("geometry.fnaf1_cabeza_bonnie", bunny_ears=True, top_hat=False)
    make_head_geo("geometry.fnaf1_cabeza_endo",   bunny_ears=False, top_hat=False)

    write_json(os.path.join(BP, "blocks", "cabeza_repuesto.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:cabeza_repuesto",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
                "states": {"fnaf1:tipo": [0, 1, 2]}
            },
            "components": {
                "minecraft:display_name": "Cabeza de Repuesto FNAF",
                "minecraft:geometry": "geometry.fnaf1_cabeza_freddy",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_cabeza_freddy", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-4.5, 0, -4.5], "size": [9, 10, 9]},
                "minecraft:selection_box": {"origin": [-4.5, 0, -4.5], "size": [9, 11, 9]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.5},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms() + [
                {"condition": "q.block_state('fnaf1:tipo') == 0", "components": {
                    "minecraft:geometry": "geometry.fnaf1_cabeza_freddy",
                    "minecraft:material_instances": {"*": {"texture": "fnaf1_cabeza_freddy", "render_method": "opaque"}}
                }},
                {"condition": "q.block_state('fnaf1:tipo') == 1", "components": {
                    "minecraft:geometry": "geometry.fnaf1_cabeza_bonnie",
                    "minecraft:material_instances": {"*": {"texture": "fnaf1_cabeza_bonnie", "render_method": "opaque"}}
                }},
                {"condition": "q.block_state('fnaf1:tipo') == 2", "components": {
                    "minecraft:geometry": "geometry.fnaf1_cabeza_endo",
                    "minecraft:material_instances": {"*": {"texture": "fnaf1_cabeza_endo", "render_method": "opaque"}}
                }},
            ]
        }
    })

    # E) PILA DE CAJAS DE PIZZA (fnaf1:cajas_pizza)
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_cajas_pizza.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_cajas_pizza", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "cajas", "pivot": [0, 0, 0],
                "cubes": [
                    {"origin": [-6, 0, -6], "size": [12, 2.4, 12], "uv": {
                        "up": {"uv": [0, 0], "uv_size": [16, 16]}, "down": {"uv": [16, 0], "uv_size": [16, 16]},
                        "north": {"uv": [0, 16], "uv_size": [16, 12]}, "south": {"uv": [0, 16], "uv_size": [16, 12]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 12]}, "west":  {"uv": [0, 16], "uv_size": [16, 12]}
                    }},
                    {"origin": [-6, 2.4, -6], "size": [12, 2.4, 12], "pivot": [0, 2.4, 0], "rotation": [0, 11, 0], "uv": {
                        "up": {"uv": [0, 0], "uv_size": [16, 16]}, "down": {"uv": [16, 0], "uv_size": [16, 16]},
                        "north": {"uv": [0, 16], "uv_size": [16, 12]}, "south": {"uv": [0, 16], "uv_size": [16, 12]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 12]}, "west":  {"uv": [0, 16], "uv_size": [16, 12]}
                    }},
                    {"origin": [-6, 4.8, -6], "size": [12, 2.4, 12], "pivot": [0, 4.8, 0], "rotation": [0, -8, 0], "uv": {
                        "up": {"uv": [0, 0], "uv_size": [16, 16]}, "down": {"uv": [16, 0], "uv_size": [16, 16]},
                        "north": {"uv": [0, 16], "uv_size": [16, 12]}, "south": {"uv": [0, 16], "uv_size": [16, 12]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 12]}, "west":  {"uv": [0, 16], "uv_size": [16, 12]}
                    }},
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "cajas_pizza.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:cajas_pizza",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Pila de Cajas de Pizza",
                "minecraft:geometry": "geometry.fnaf1_cajas_pizza",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_cajas_pizza", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-6, 0, -6], "size": [12, 7.2, 12]},
                "minecraft:selection_box": {"origin": [-6, 0, -6], "size": [12, 7.2, 12]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms()
        }
    })

    # F) CUBETA Y TRAPEADOR (fnaf1:cubeta_trapeador)
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_cubeta_trapeador.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_cubeta_trapeador", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "cubeta", "pivot": [0, 0, 0],
                "cubes": [
                    # Cubeta amarilla (9x8x9)
                    {"origin": [-4.5, 0, -4.5], "size": [9, 8, 9], "uv": {
                        "up":    {"uv": [16, 0], "uv_size": [16, 16]}, "down":  {"uv": [0, 0], "uv_size": [16, 16]},
                        "north": {"uv": [0, 0], "uv_size": [16, 16]},  "south": {"uv": [0, 0], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 0], "uv_size": [16, 16]},  "west":  {"uv": [0, 0], "uv_size": [16, 16]}
                    }},
                    # Mechudo asomando
                    {"origin": [-2.2, 6.5, -2.2], "size": [4.4, 3.0, 4.4], "uv": {
                        "north": {"uv": [16, 16], "uv_size": [16, 16]}, "south": {"uv": [16, 16], "uv_size": [16, 16]},
                        "east":  {"uv": [16, 16], "uv_size": [16, 16]}, "west":  {"uv": [16, 16], "uv_size": [16, 16]},
                        "up":    {"uv": [16, 16], "uv_size": [16, 16]}, "down":  {"uv": [16, 16], "uv_size": [16, 16]}
                    }},
                    # Palo de madera inclinado sobresaliendo
                    {"origin": [-0.7, 7, -0.7], "size": [1.4, 15, 1.4], "pivot": [0, 7, 0], "rotation": [12, 0, -14], "uv": {
                        "north": {"uv": [0, 16], "uv_size": [16, 16]}, "south": {"uv": [0, 16], "uv_size": [16, 16]},
                        "east":  {"uv": [0, 16], "uv_size": [16, 16]}, "west":  {"uv": [0, 16], "uv_size": [16, 16]},
                        "up":    {"uv": [0, 16], "uv_size": [16, 16]}, "down":  {"uv": [0, 16], "uv_size": [16, 16]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "cubeta_trapeador.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:cubeta_trapeador",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Cubeta y Trapeador",
                "minecraft:geometry": "geometry.fnaf1_cubeta_trapeador",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_cubeta_trapeador", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-4.5, 0, -4.5], "size": [9, 9, 9]},
                "minecraft:selection_box": {"origin": [-4.5, 0, -4.5], "size": [9, 16, 9]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms()
        }
    })

    # G) CAJA ELÉCTRICA DE PARED (fnaf1:caja_electrica)
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_caja_electrica.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_caja_electrica", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "box", "pivot": [0, 8, 6],
                "cubes": [{
                    "origin": [-6, 1, 4], "size": [12, 14, 4],
                    "uv": {
                        "north": {"uv": [0, 0], "uv_size": [32, 32]},
                        "south": {"uv": [0, 0], "uv_size": [6, 6]},
                        "east":  {"uv": [0, 0], "uv_size": [4, 32]},
                        "west":  {"uv": [0, 0], "uv_size": [4, 32]},
                        "up":    {"uv": [0, 0], "uv_size": [32, 4]},
                        "down":  {"uv": [0, 0], "uv_size": [32, 4]}
                    }
                }]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "caja_electrica.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:caja_electrica",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}}
            },
            "components": {
                "minecraft:display_name": "Tablero Electrico FNAF",
                "minecraft:geometry": "geometry.fnaf1_caja_electrica",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_caja_electrica", "render_method": "opaque"}},
                "minecraft:collision_box": {"origin": [-6, 1, 4], "size": [12, 14, 4]},
                "minecraft:selection_box": {"origin": [-6, 1, 4], "size": [12, 14, 4]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.8},
                "minecraft:light_emission": 1,
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms()
        }
    })

    # H) CABLES COLGANTES DEL TECHO (fnaf1:cables_techo) — planos cruzados 3D alpha_test!
    write_json(os.path.join(RP, "models", "blocks", "fnaf1_cables_techo.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.fnaf1_cables_techo", "texture_width": 32, "texture_height": 32},
            "bones": [{
                "name": "cables", "pivot": [0, 16, 0],
                "cubes": [
                    {"origin": [-8, 0, -0.15], "size": [16, 16, 0.3], "pivot": [0, 16, 0], "rotation": [0, 35, 0], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [32, 32]}, "south": {"uv": [0, 0], "uv_size": [32, 32]}
                    }},
                    {"origin": [-8, 0, -0.15], "size": [16, 16, 0.3], "pivot": [0, 16, 0], "rotation": [0, -55, 0], "uv": {
                        "north": {"uv": [0, 0], "uv_size": [32, 32]}, "south": {"uv": [0, 0], "uv_size": [32, 32]}
                    }}
                ]
            }]
        }]
    })
    write_json(os.path.join(BP, "blocks", "cables_techo.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {"identifier": "fnaf1:cables_techo", "menu_category": {"category": "items"}},
            "components": {
                "minecraft:display_name": "Cables Colgantes FNAF",
                "minecraft:geometry": "geometry.fnaf1_cables_techo",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_cables_techo", "render_method": "alpha_test", "face_dimming": False}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-5, 4, -5], "size": [10, 12, 10]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.2},
                "minecraft:light_dampening": 0
            }
        }
    })

    # I) LETRERO DE BAÑOS (MEN=0 / WOMEN=1) — reutiliza geometry.fnaf1_poster
    write_json(os.path.join(BP, "blocks", "letrero_banos.json"), {
        "format_version": "1.21.90",
        "minecraft:block": {
            "description": {
                "identifier": "fnaf1:letrero_banos",
                "menu_category": {"category": "items"},
                "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"], "y_rotation_offset": 180}},
                "states": {"fnaf1:genero": [0, 1]}
            },
            "components": {
                "minecraft:display_name": "Letrero Banos FNAF",
                "minecraft:geometry": "geometry.fnaf1_poster",
                "minecraft:material_instances": {"*": {"texture": "fnaf1_letrero_men", "render_method": "alpha_test"}},
                "minecraft:collision_box": False,
                "minecraft:selection_box": {"origin": [-6, 2, 7], "size": [12, 12, 1]},
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.3},
                "minecraft:light_dampening": 0
            },
            "permutations": cardinal_perms() + [
                {"condition": "q.block_state('fnaf1:genero') == 0", "components": {"minecraft:material_instances": {"*": {"texture": "fnaf1_letrero_men", "render_method": "alpha_test"}}}},
                {"condition": "q.block_state('fnaf1:genero') == 1", "components": {"minecraft:material_instances": {"*": {"texture": "fnaf1_letrero_women", "render_method": "alpha_test"}}}},
            ]
        }
    })

    # J) ENTIDAD ANIMADA 3D: CORTINA DE PIRATE COVE (`fnaf1:cortina_pirate`)
    #    4 bloques de ancho (64u) x 4 bloques de alto (64u) en 2 hojas que se abren suavemente en 4 fases!
    write_json(os.path.join(BP, "entities", "cortina_pirate.json"), {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:cortina_pirate",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    "fnaf1:dir":  {"type": "int", "range": [0, 3], "default": 0, "client_sync": True},
                    "fnaf1:fase": {"type": "int", "range": [0, 3], "default": 0, "client_sync": True}
                }
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_curtain", "inanimate"]},
                "minecraft:collision_box": {"width": 0.1, "height": 0.1},
                "minecraft:health": {"value": 1, "max": 1},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {}
            }
        }
    })

    write_json(os.path.join(RP, "models", "entity", "fnaf1_cortina_pirate.geo.json"), {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_cortina_pirate",
                "texture_width": 64, "texture_height": 64,
                "visible_bounds_width": 7, "visible_bounds_height": 7, "visible_bounds_offset": [0, 2.5, 0]
            },
            "bones": [
                {"name": "orient", "pivot": [0, 0, 0]},
                # Cenefa superior fija (64u de ancho)
                {
                    "name": "cenefa", "parent": "orient", "pivot": [0, 60, 0],
                    "cubes": [{
                        "origin": [-32, 57, -3.5], "size": [64, 7, 7],
                        "uv": {
                            "north": {"uv": [0, 0], "uv_size": [64, 12]}, "south": {"uv": [0, 0], "uv_size": [64, 12]},
                            "east":  {"uv": [0, 0], "uv_size": [8, 12]},  "west":  {"uv": [0, 0], "uv_size": [8, 12]},
                            "up":    {"uv": [0, 0], "uv_size": [64, 8]},  "down":  {"uv": [0, 0], "uv_size": [64, 8]}
                        }
                    }]
                },
                # Hoja izquierda (-32..0) con pivote en el borde izquierdo (-32) para encogerse natural al abrirse!
                {
                    "name": "hoja_izq", "parent": "orient", "pivot": [-32, 30, 0],
                    "cubes": [{
                        "origin": [-32, 0, -2.5], "size": [32.5, 58, 5],
                        "uv": {
                            "north": {"uv": [0, 0], "uv_size": [32, 64]}, "south": {"uv": [0, 0], "uv_size": [32, 64]},
                            "east":  {"uv": [0, 0], "uv_size": [6, 64]},  "west":  {"uv": [0, 0], "uv_size": [6, 64]},
                            "up":    {"uv": [0, 0], "uv_size": [32, 6]},  "down":  {"uv": [0, 58], "uv_size": [32, 6]}
                        }
                    }]
                },
                # Hoja derecha (0..32) con pivote en el borde derecho (+32)
                {
                    "name": "hoja_der", "parent": "orient", "pivot": [32, 30, 0],
                    "cubes": [{
                        "origin": [-0.5, 0, -2.5], "size": [32.5, 58, 5],
                        "uv": {
                            "north": {"uv": [32, 0], "uv_size": [32, 64]}, "south": {"uv": [32, 0], "uv_size": [32, 64]},
                            "east":  {"uv": [32, 0], "uv_size": [6, 64]},  "west":  {"uv": [32, 0], "uv_size": [6, 64]},
                            "up":    {"uv": [32, 0], "uv_size": [32, 6]},  "down":  {"uv": [32, 58], "uv_size": [32, 6]}
                        }
                    }]
                }
            ]
        }]
    })

    write_json(os.path.join(RP, "animations", "fnaf1_cortina_pirate.animation.json"), {
        "format_version": "1.8.0",
        "animations": {
            "animation.fnaf1.cortina_orientar": {
                "loop": True,
                "bones": {"orient": {"rotation": [0, "q.property('fnaf1:dir') * 90 - q.body_y_rotation", 0]}}
            },
            # Fase 0: Completamente cerrada
            "animation.fnaf1.cortina_f0": {
                "loop": True,
                "bones": {
                    "hoja_izq": {"scale": [1.0, 1.0, 1.0]},
                    "hoja_der": {"scale": [1.0, 1.0, 1.0]}
                }
            },
            # Fase 1: Asomando (pequeña abertura central tenebrosa para Foxy!)
            "animation.fnaf1.cortina_f1": {
                "loop": True,
                "bones": {
                    "hoja_izq": {"scale": [0.76, 1.0, 1.15]},
                    "hoja_der": {"scale": [0.76, 1.0, 1.15]}
                }
            },
            # Fase 2: Medio abierta (Foxy listo para correr!)
            "animation.fnaf1.cortina_f2": {
                "loop": True,
                "bones": {
                    "hoja_izq": {"scale": [0.48, 1.0, 1.32]},
                    "hoja_der": {"scale": [0.48, 1.0, 1.32]}
                }
            },
            # Fase 3: Abierta de par en par (Pirate Cove vacía -> "IT'S ME"!)
            "animation.fnaf1.cortina_f3": {
                "loop": True,
                "bones": {
                    "hoja_izq": {"scale": [0.24, 1.0, 1.48]},
                    "hoja_der": {"scale": [0.24, 1.0, 1.48]}
                }
            }
        }
    })

    write_json(os.path.join(RP, "animation_controllers", "fnaf1_cortina_pirate.animation_controllers.json"), {
        "format_version": "1.10.0",
        "animation_controllers": {
            "controller.animation.fnaf1_cortina": {
                "initial_state": "f0",
                "states": {
                    "f0": {
                        "animations": ["f0"], "blend_transition": 0.35,
                        "transitions": [
                            {"f1": "q.property('fnaf1:fase') == 1"},
                            {"f2": "q.property('fnaf1:fase') == 2"},
                            {"f3": "q.property('fnaf1:fase') == 3"}
                        ]
                    },
                    "f1": {
                        "animations": ["f1"], "blend_transition": 0.35,
                        "transitions": [
                            {"f0": "q.property('fnaf1:fase') == 0"},
                            {"f2": "q.property('fnaf1:fase') == 2"},
                            {"f3": "q.property('fnaf1:fase') == 3"}
                        ]
                    },
                    "f2": {
                        "animations": ["f2"], "blend_transition": 0.35,
                        "transitions": [
                            {"f0": "q.property('fnaf1:fase') == 0"},
                            {"f1": "q.property('fnaf1:fase') == 1"},
                            {"f3": "q.property('fnaf1:fase') == 3"}
                        ]
                    },
                    "f3": {
                        "animations": ["f3"], "blend_transition": 0.35,
                        "transitions": [
                            {"f0": "q.property('fnaf1:fase') == 0"},
                            {"f1": "q.property('fnaf1:fase') == 1"},
                            {"f2": "q.property('fnaf1:fase') == 2"}
                        ]
                    }
                }
            }
        }
    })

    write_json(os.path.join(RP, "render_controllers", "fnaf1_cortina_pirate.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_cortina": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"]
            }
        }
    })

    write_json(os.path.join(RP, "entity", "cortina_pirate.entity.json"), {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:cortina_pirate",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/fnaf1/entity/cortina_pirate"},
                "geometry": {"default": "geometry.fnaf1_cortina_pirate"},
                "animations": {
                    "orientar": "animation.fnaf1.cortina_orientar",
                    "f0": "animation.fnaf1.cortina_f0",
                    "f1": "animation.fnaf1.cortina_f1",
                    "f2": "animation.fnaf1.cortina_f2",
                    "f3": "animation.fnaf1.cortina_f3",
                    "ctrl": "controller.animation.fnaf1_cortina"
                },
                "scripts": {"animate": ["orientar", "ctrl"]},
                "render_controllers": ["controller.render.fnaf1_cortina"]
            }
        }
    })

    # K) Actualizar terrain_texture.json, blocks.json y .lang
    tt_path = os.path.join(RP, "textures", "terrain_texture.json")
    tt = json.load(open(tt_path, encoding="utf-8"))
    tt["texture_data"].update({
        "fnaf1_cortina_estrellas":   {"textures": "textures/fnaf1/blocks/cortina_estrellas"},
        "fnaf1_cartel_pirate_itsme": {"textures": "textures/fnaf1/blocks/cartel_pirate_itsme"},
        "fnaf1_cabeza_freddy":       {"textures": "textures/fnaf1/blocks/cabeza_freddy"},
        "fnaf1_cabeza_bonnie":       {"textures": "textures/fnaf1/blocks/cabeza_bonnie"},
        "fnaf1_cabeza_endo":         {"textures": "textures/fnaf1/blocks/cabeza_endo"},
        "fnaf1_cajas_pizza":         {"textures": "textures/fnaf1/blocks/cajas_pizza"},
        "fnaf1_cubeta_trapeador":    {"textures": "textures/fnaf1/blocks/cubeta_trapeador"},
        "fnaf1_caja_electrica":      {"textures": "textures/fnaf1/blocks/caja_electrica"},
        "fnaf1_cables_techo":        {"textures": "textures/fnaf1/blocks/cables_techo"},
        "fnaf1_letrero_men":         {"textures": "textures/fnaf1/blocks/letrero_men"},
        "fnaf1_letrero_women":       {"textures": "textures/fnaf1/blocks/letrero_women"},
    })
    write_json(tt_path, tt)

    blk_path = os.path.join(RP, "blocks.json")
    blks = json.load(open(blk_path, encoding="utf-8"))
    blks.update({
        "fnaf1:cortina_estrellas": {"sound": "cloth"},
        "fnaf1:cabeza_repuesto":   {"sound": "stone"},
        "fnaf1:cajas_pizza":       {"sound": "wood"},
        "fnaf1:cubeta_trapeador":  {"sound": "metal"},
        "fnaf1:caja_electrica":    {"sound": "metal"},
        "fnaf1:cables_techo":      {"sound": "cloth"},
        "fnaf1:letrero_banos":     {"sound": "metal"},
    })
    write_json(blk_path, blks)

    extra_lang = "\n".join([
        "tile.fnaf1:cortina_estrellas.name=Cortina de Estrellas FNAF",
        "tile.fnaf1:cabeza_repuesto.name=Cabeza de Repuesto FNAF",
        "tile.fnaf1:cajas_pizza.name=Pila de Cajas de Pizza",
        "tile.fnaf1:cubeta_trapeador.name=Cubeta y Trapeador",
        "tile.fnaf1:caja_electrica.name=Tablero Electrico FNAF",
        "tile.fnaf1:cables_techo.name=Cables Colgantes FNAF",
        "tile.fnaf1:letrero_banos.name=Letrero Banos FNAF",
    ]) + "\n"
    for loc in ["es_ES.lang", "es_MX.lang", "en_US.lang"]:
        lp = os.path.join(RP, "texts", loc)
        cur = open(lp, encoding="utf-8").read()
        if "cortina_estrellas" not in cur:
            open(lp, "a", encoding="utf-8").write(extra_lang)

    print("OK: Fogs v4, cortina animada Pirate Cove, pizza comestible 4 rebanadas y 6 props de salas generados.")


if __name__ == "__main__":
    build_fogs()
    tune_office_light_emissions()
    build_v4_textures()
    build_v4_blocks_and_curtain()
