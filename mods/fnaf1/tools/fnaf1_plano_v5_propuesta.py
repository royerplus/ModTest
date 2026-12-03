"""Propuesta de plano v5 de la pizzería (diseño propio). La oficina queda EXACTAMENTE donde está
(muros x19..35, z41..51) con sus ventanas, puertas y nodos de ventana/puerta.

Coordenadas relativas al mismo origen de siempre (bloques, 1 bloque = 1 m). Los rectángulos son de MUROS
(inclusive); el interior es un bloque hacia adentro.

    python plano_v5.py <salida.png>
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

# ── SALAS ─────────────────────────────────────────────────────────────────────────────────────
# clave: (nombre, (x0, z0, x1, z1) muros, techo_y, color, cámara)
SALAS = {
    "comedor":   ("Comedor", (12, 9, 42, 31), 7, (70, 52, 92), "1B"),
    "escenario": ("Escenario", (17, 1, 37, 9), 7, (112, 48, 70), "1A"),
    "bastidor":  ("Bastidor", (37, 1, 42, 9), 6, (58, 48, 58), None),
    "backstage": ("Backstage", (4, 1, 17, 9), 6, (66, 66, 60), "5"),
    "cueva":     ("Cueva pirata", (5, 14, 12, 26), 6, (84, 46, 96), "1C"),
    "banos":     ("Baños", (42, 1, 56, 14), 6, (52, 74, 84), "7"),
    "vestibulo": ("Vestíbulo + entrada", (42, 14, 56, 31), 6, (92, 70, 46), None),
    "pasillo_o": ("Pasillo oeste", (14, 31, 19, 57), 6, (52, 56, 70), "2A/2B"),
    "armario":   ("Armario", (7, 34, 14, 43), 6, (62, 58, 52), "3"),
    "cocina":    ("Cocina", (19, 31, 35, 41), 6, (66, 76, 62), "6"),
    "pasillo_e": ("Pasillo este", (35, 31, 40, 57), 6, (52, 56, 70), "4A/4B"),
    "oficina":   ("OFICINA (igual)", (19, 41, 35, 51), 6, (40, 92, 70), None),
    "maquinas":  ("Cuarto eléctrico", (19, 51, 35, 57), 6, (70, 60, 40), None),
}

# ── ABERTURAS ─ (x0, z0, x1, z1, tipo) en la línea de muro; alto 4 en rutas (y 1..4) ──────────
ABERTURAS = [
    (18, 9, 36, 9, "arco"),        # boca del escenario hacia el comedor (19 de ancho)
    (17, 5, 17, 6, "puerta"),      # escenario -> backstage (ala oeste)
    (37, 5, 37, 6, "puerta"),      # escenario -> bastidor (ala este)
    (13, 9, 14, 9, "puerta"),      # comedor -> backstage
    (12, 17, 12, 23, "cortina"),   # cueva pirata (cortina)
    (42, 11, 42, 12, "puerta"),    # comedor -> baños
    (47, 4, 47, 5, "puerta"),      # pasillo de baños -> hombres
    (47, 10, 47, 11, "puerta"),    # pasillo de baños -> mujeres
    (42, 18, 42, 27, "arco"),      # vestíbulo -> comedor (arco ancho)
    (56, 21, 56, 23, "vidrio"),    # ENTRADA principal (puertas de vidrio)
    (15, 31, 18, 31, "arco"),      # comedor -> pasillo oeste
    (36, 31, 39, 31, "arco"),      # comedor -> pasillo este
    (14, 37, 14, 38, "puerta"),    # pasillo oeste -> armario
    (35, 35, 35, 36, "puerta"),    # pasillo este -> cocina
    (24, 31, 30, 31, "ventanilla"),  # ventanilla de la cocina (persiana bajada de noche)
    (16, 57, 17, 57, "salida"),    # salida de emergencia oeste (decorativa, cerrada)
    (37, 57, 38, 57, "salida"),    # salida de emergencia este (decorativa, cerrada)
    (19, 54, 19, 55, "candado"),   # puerta con candado al cuarto eléctrico
    (19, 43, 19, 45, "ventana"), (35, 43, 35, 45, "ventana"),   # ventanas de la oficina (iguales)
    (19, 48, 19, 49, "oficina"), (35, 48, 35, 49, "oficina"),   # puertas de la oficina (iguales)
]

# tabiques internos de los baños (x0, z0, x1, z1)
TABIQUES = [(47, 2, 47, 13), (48, 7, 55, 8)]

# ── NODOS DE LA IA (propuesta) ─────────────────────────────────────────────────────────────────
NODOS = {
    "stage_bonnie": (22.5, 4.5), "stage_freddy": (27.5, 4.5), "stage_chica": (32.5, 4.5),
    "stage_front_w": (22.5, 11.5), "stage_front_c": (27.5, 11.5), "stage_front_e": (32.5, 11.5),
    "dining_nw": (15.5, 11.5), "dining_w_mid": (15.5, 20.0), "dining_sw": (16.5, 28.5),
    "dining_c_mid": (27.5, 20.0), "dining_c_south": (27.5, 28.5),
    "dining_ne": (39.5, 11.5), "dining_e_mid": (39.5, 20.0), "dining_se": (37.5, 28.5),
    "backstage_door": (13.5, 9.0), "backstage_cam": (10.0, 5.5),
    "pirate_hide": (8.5, 20.0), "pirate_exit": (14.5, 20.0),
    "restrooms_door": (42.0, 11.5), "restrooms_cam": (44.9, 7.5),
    "west_entry": (16.5, 32.5), "west_2a": (16.5, 36.0), "west_closet_j": (16.8, 37.5),
    "supply_closet": (11.0, 39.0), "west_2b": (17.5, 44.5), "west_door": (17.9, 49.0),
    "east_entry": (37.5, 32.5), "east_kitchen_j": (37.3, 35.5), "kitchen_cam": (28.0, 36.0),
    "east_4a": (37.5, 39.0), "east_4b": (37.5, 44.5), "east_door": (37.1, 49.0),
}
ARISTAS = [
    ("stage_bonnie", "stage_front_w"), ("stage_freddy", "stage_front_c"), ("stage_chica", "stage_front_e"),
    ("stage_front_w", "stage_front_c"), ("stage_front_c", "stage_front_e"),
    ("stage_front_w", "dining_nw"), ("stage_front_c", "dining_c_mid"), ("stage_front_e", "dining_ne"),
    ("dining_nw", "backstage_door"), ("backstage_door", "backstage_cam"),
    ("dining_nw", "dining_w_mid"), ("dining_w_mid", "dining_sw"), ("dining_w_mid", "pirate_exit"),
    ("pirate_exit", "pirate_hide"), ("dining_c_mid", "dining_c_south"), ("dining_sw", "dining_c_south"),
    ("dining_c_south", "dining_se"), ("dining_ne", "restrooms_door"), ("restrooms_door", "restrooms_cam"),
    ("dining_ne", "dining_e_mid"), ("dining_e_mid", "dining_se"),
    ("dining_sw", "west_entry"), ("west_entry", "west_2a"), ("west_2a", "west_closet_j"),
    ("west_closet_j", "supply_closet"), ("west_closet_j", "west_2b"), ("west_2b", "west_door"),
    ("dining_se", "east_entry"), ("east_entry", "east_kitchen_j"), ("east_kitchen_j", "kitchen_cam"),
    ("east_kitchen_j", "east_4a"), ("east_4a", "east_4b"), ("east_4b", "east_door"),
]

# ── CÁMARAS (posición, punto al que miran, paneo ±) ──────────────────────────────────────────────
CAMARAS = [
    ("1A", (33.5, 5.6, 15.5), (27.5, 3.6, 5.0), 14),
    ("1B", (40.6, 6.2, 29.6), (25.0, 1.8, 18.0), 20),
    ("1C", (20.5, 5.4, 26.0), (11.0, 2.8, 20.0), 10),
    ("2A", (16.5, 4.6, 32.6), (16.6, 1.8, 46.0), 8),
    ("2B", (17.4, 4.6, 56.4), (17.2, 2.0, 46.5), 8),
    ("3", (8.6, 4.8, 35.6), (11.5, 1.8, 40.5), 12),
    ("4A", (38.5, 4.6, 32.6), (38.4, 1.8, 46.0), 8),
    ("4B", (37.6, 4.6, 56.4), (37.8, 2.0, 46.5), 8),
    ("5", (15.6, 4.6, 2.6), (9.5, 1.8, 6.5), 12),
    ("6", (31.5, 5.0, 38.6), None, 0),
    ("7", (45.0, 4.5, 2.6), (44.9, 1.8, 9.5), 8),
]

# ── EXTERIOR ──────────────────────────────────────────────────────────────────────────────────
ESTACIONAMIENTO = (60, 2, 77, 46)      # asfalto con líneas
ACERA = (57, -1, 59, 60)
FAROLAS = [(59, 6), (59, 18), (59, 28), (59, 40), (77, 12), (77, 34)]
CONTENEDORES = [(44, 50), (47, 50)]
AIRES = [(23, 3), (31, 3), (46, 20)]


def yaw_de(cam, obj):
    dx, dz = obj[0] - cam[0], obj[2] - cam[2]
    return math.degrees(math.atan2(-dx, dz))


def pitch_de(cam, obj):
    dx, dy, dz = (obj[i] - cam[i] for i in range(3))
    return -math.degrees(math.atan2(dy, math.hypot(dx, dz)))


def dibujar(salida):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import fnaf1_estructura_v2 as GEN  # plano actual, para comparar

    S = 10                     # píxeles por bloque
    X0, Z0, X1, Z1 = -3, -5, 81, 63
    W, H = (X1 - X0) * S, (Z1 - Z0) * S
    PANEL = 360
    img = Image.new("RGB", (W + PANEL, H + 70), (14, 16, 22))
    d = ImageDraw.Draw(img, "RGBA")
    try:
        f_t = ImageFont.truetype("arialbd.ttf", 22)
        f_n = ImageFont.truetype("arialbd.ttf", 13)
        f_s = ImageFont.truetype("arial.ttf", 11)
    except OSError:
        f_t = f_n = f_s = ImageFont.load_default()
    OY = 54

    def px(x, z):
        return ((x - X0) * S, (z - Z0) * S + OY)

    def rect(x0, z0, x1, z1, **kw):
        a, b = px(x0, z0)
        c, e = px(x1 + 1, z1 + 1)
        d.rectangle([a, b, c - 1, e - 1], **kw)

    d.text((14, 6), "Propuesta: pizzería nueva (plano propio) — vista desde arriba", fill=(240, 240, 240), font=f_t)
    d.text((16, 34), "1 cuadrito = 1 bloque · la oficina queda exactamente igual · todas las puertas de las rutas miden 4 de alto",
           fill=(190, 190, 190), font=f_s)
    # terreno exterior
    rect(X0, Z0, X1 - 1, Z1 - 1, fill=(30, 44, 30))
    rect(*ESTACIONAMIENTO, fill=(44, 46, 50))
    rect(*ACERA, fill=(92, 92, 88))
    for z in range(ESTACIONAMIENTO[1] + 1, ESTACIONAMIENTO[3], 3):
        for x0 in (61, 71):
            a, b = px(x0, z)
            c, _ = px(x0 + 6, z)
            d.line([a, b, c, b], fill=(220, 220, 210), width=2)
    d.text(px(64, 8), "ESTACIONAMIENTO", fill=(200, 200, 190), font=f_n)
    rect(78, Z0, X1 - 1, Z1 - 1, fill=(24, 24, 26))
    d.text(px(78.2, 26), "calle", fill=(150, 150, 150), font=f_s)
    # techo/contorno del edificio (sombra)
    for clave, (nombre, (x0, z0, x1, z1), techo, col, cam) in SALAS.items():
        rect(x0, z0, x1, z1, fill=(150, 150, 140))
    for clave, (nombre, (x0, z0, x1, z1), techo, col, cam) in SALAS.items():
        rect(x0 + 1, z0 + 1, x1 - 1, z1 - 1, fill=col)
    for x0, z0, x1, z1 in TABIQUES:
        rect(x0, z0, x1, z1, fill=(150, 150, 140))
    # escenario elevado y gradas
    rect(18, 2, 36, 7, fill=(150, 66, 86))
    rect(18, 8, 36, 8, fill=(128, 58, 76))
    rect(6, 15, 11, 25, fill=(108, 60, 120))
    # mesas del comedor
    for mx in (19, 31):
        for mz in (14, 19, 24):
            rect(mx, mz, mx + 5, mz, fill=(196, 196, 206))
    # aberturas
    COL = {"arco": (70, 52, 92), "puerta": (150, 110, 60), "cortina": (170, 70, 200), "vidrio": (120, 220, 240),
           "ventanilla": (200, 160, 60), "salida": (60, 220, 90), "candado": (200, 60, 50),
           "ventana": (140, 210, 255), "oficina": (90, 200, 140)}
    for x0, z0, x1, z1, tipo in ABERTURAS:
        rect(x0, z0, x1, z1, fill=COL[tipo])
    # rutas de la IA
    for a, b in ARISTAS:
        d.line([px(*NODOS[a]), px(*NODOS[b])], fill=(255, 255, 255, 70), width=2)
    for n, (x, z) in NODOS.items():
        cx, cy = px(x, z)
        d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(255, 255, 255, 150))
    # cámaras con su campo de visión (90° de ancho + paneo), recortado a las salas que vigilan
    from PIL import ImageChops
    SALAS_CAM = {"1A": ("comedor", "escenario"), "1B": ("comedor",), "1C": ("comedor", "cueva"),
                 "2A": ("pasillo_o",), "2B": ("pasillo_o",), "3": ("armario",), "4A": ("pasillo_e",),
                 "4B": ("pasillo_e",), "5": ("backstage",), "7": ("banos",)}
    etiquetas = []
    for cid, pos, obj, pan in CAMARAS:
        cx, cy = px(pos[0], pos[2])
        if obj is None:
            etiquetas.append((cx, cy, "CAM 6 (solo audio)"))
            d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(230, 160, 40), outline=(255, 255, 255))
            continue
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(capa, "RGBA")
        yaw = yaw_de(pos, obj)
        alc = 60 * S
        ang0 = math.degrees(math.atan2(math.cos(math.radians(yaw)), -math.sin(math.radians(yaw))))
        for extra, alfa in ((pan, 40), (0, 70)):
            a0, a1 = ang0 - 45 - extra, ang0 + 45 + extra
            pts = [(cx, cy)] + [(cx + alc * math.cos(math.radians(a)), cy + alc * math.sin(math.radians(a)))
                                for a in [a0 + (a1 - a0) * i / 24 for i in range(25)]]
            dc.polygon(pts, fill=(255, 236, 120, alfa))
        mascara = Image.new("L", img.size, 0)
        dm = ImageDraw.Draw(mascara)
        for clave in SALAS_CAM[cid]:
            x0, z0, x1, z1 = SALAS[clave][1]
            a, b = px(x0 + 1, z0 + 1)
            c, e = px(x1, z1)
            dm.rectangle([a, b, c - 1, e - 1], fill=255)
        alfa = ImageChops.multiply(capa.split()[3], mascara)
        capa.putalpha(alfa)
        img.paste(capa, (0, 0), capa)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(230, 40, 40), outline=(255, 255, 255))
        etiquetas.append((cx, cy, f"CAM {cid}"))
    # exterior: farolas, contenedores, aires, letrero, toldo
    for x, z in FAROLAS:
        cx, cy = px(x, z)
        d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(255, 220, 120, 40))
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(255, 230, 150))
    for x, z in CONTENEDORES:
        rect(x, z, x + 1, z + 2, fill=(40, 90, 60))
    d.text(px(42.5, 53.5), "contenedores", fill=(170, 200, 170), font=f_s)
    for x, z in AIRES:
        rect(x, z, x + 1, z + 1, fill=(170, 170, 176))
    rect(57, 19, 59, 25, fill=(170, 40, 60))          # toldo de la entrada

    a, b = px(56.4, 13)
    d.rectangle([a - 3, b, a + 3, px(56.4, 31)[1]], fill=(255, 80, 160))
    w = d.textlength("letrero luminoso en la fachada", font=f_s)
    d.rectangle([a + 4, b - 18, a + 10 + w, b - 3], fill=(0, 0, 0, 170))
    d.text((a + 7, b - 17), "letrero luminoso en la fachada", fill=(255, 150, 210), font=f_s)
    d.polygon([px(66, 22), px(60.5, 20.6), px(60.5, 23.4)], fill=(255, 255, 255))
    d.text(px(66.4, 21.2), "ENTRADA", fill=(255, 255, 255), font=f_n)
    # nombres de las salas
    for clave, (nombre, (x0, z0, x1, z1), techo, col, cam) in SALAS.items():
        ancho, fondo = x1 - x0 - 1, z1 - z0 - 1
        cx, cy = px((x0 + x1 + 1) / 2, (z0 + z1 + 1) / 2)
        t1 = nombre
        t2 = f"{ancho}×{fondo}  techo {techo - 1}"
        w1 = d.textlength(t1, font=f_n)
        w2 = d.textlength(t2, font=f_s)
        if clave in ("pasillo_o", "pasillo_e"):
            cy -= 40
        if clave == "comedor":
            cy -= 2
        d.text((cx - w1 / 2, cy - 14), t1, fill=(255, 255, 255), font=f_n)
        d.text((cx - w2 / 2, cy + 2), t2, fill=(215, 215, 215), font=f_s)
    for cx, cy, txt in etiquetas:
        w = d.textlength(txt, font=f_n)
        d.rectangle([cx + 7, cy - 19, cx + 13 + w, cy - 3], fill=(0, 0, 0, 170))
        d.text((cx + 10, cy - 19), txt, fill=(255, 245, 150), font=f_n)
    # escala y referencia de tamaño
    a, b = px(-2, 60)
    d.line([a, b, a + 5 * S, b], fill=(255, 255, 255), width=3)
    d.text((a, b + 4), "5 bloques", fill=(255, 255, 255), font=f_s)

    # ── panel derecho: plano actual + leyenda ──
    bx = W + 16
    d.text((bx, 64), "Ahora (55×54, sin entrada)", fill=(240, 240, 240), font=f_n)
    g, _ = GEN.construir_grid()
    s2 = 5
    oy2 = 86
    for x in range(55):
        for z in range(54):
            ident = g.get((x, 2, z), ("minecraft:air", {}))[0]
            if ident == "minecraft:air" or ident.startswith("minecraft:light"):
                col = (120, 110, 150)
            elif ident in ("fnaf1:pared_oscura", "fnaf1:pared_pizzeria", "fnaf1:zocalo_pizzeria"):
                col = (34, 34, 40)
            else:
                col = (170, 150, 120)
            if 19 <= x <= 35 and 41 <= z <= 51 and col != (34, 34, 40):
                col = (60, 140, 100)
            d.rectangle([bx + x * s2, oy2 + z * s2, bx + x * s2 + s2 - 1, oy2 + z * s2 + s2 - 1], fill=col)
    ly = oy2 + 54 * s2 + 22
    leyenda = [
        ((150, 110, 60), "puerta (4 de alto: caben los animatrónicos)"),
        ((70, 52, 92), "arco abierto"),
        ((120, 220, 240), "puertas de vidrio de la entrada"),
        ((170, 70, 200), "cortina de la cueva pirata"),
        ((200, 160, 60), "ventanilla de cocina (persiana)"),
        ((60, 220, 90), "salida de emergencia (letrero verde)"),
        ((200, 60, 50), "puerta con candado"),
        ((90, 200, 140), "oficina: no cambia nada"),
        ((230, 40, 40), "cámara + lo que alcanza a ver"),
        ((255, 255, 255), "rutas de los animatrónicos"),
    ]
    for col, txt in leyenda:
        d.rectangle([bx, ly + 3, bx + 14, ly + 13], fill=col)
        d.text((bx + 22, ly), txt, fill=(225, 225, 225), font=f_s)
        ly += 19
    img.save(salida)
    print("ok", img.size)


if __name__ == "__main__":
    dibujar(sys.argv[1])
