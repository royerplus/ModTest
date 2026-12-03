"""
Generador v5 — PIZZERÍA REDISEÑADA (plano propio) + EXTERIOR. La oficina v9 se conserva idéntica.

Es la fuente única del plano: estructura, coordenadas, rutas de la IA, cámaras y luces salen de aquí.
Escribe:
  - BP/structures/fnaf1/pizzeria.mcstructure y pizzeria_exterior.mcstructure (el lote en 2 piezas de <=64)
  - BP/scripts/mapa_coords.js       claves generadas: size, lote, estructuras, cortinaPirate, cartelPirate,
                                     lucesAmbiente, camaras, eggs, efectosDia (el resto del archivo se respeta)
  - BP/scripts/animatronicos_ia.js  NODOS + ARISTAS
  - BP/scripts/main.js              LUZ_POR_CAMARA
y comprueba que nodos, recorridos, cámaras y luces queden libres (sale con error si algo choca).

Cámaras con el encuadre del juego original: cada una vigila la misma zona y mira en la misma dirección.
  1A escenario de frente · 1B comedor sobre las mesas · 1C cortina de la cueva de frente
  2A/4A pasillo hacia arriba (hacia el comedor) · 2B/4B la esquina pegada a la puerta, de cerca
  3 dentro del armario · 5 la mesa de cabezas del backstage · 6 solo audio · 7 corredor de baños

    python tools/fnaf1_estructura_v5.py
"""

import json
import math
import os
import re
import struct
import sys
import zlib

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(BASE, "mod-fnaf1", "BP")
SCRIPTS = os.path.join(BP, "scripts")
BLOCK_VERSION = 18168865

# ── LOTE: el edificio + acera + estacionamiento (coordenadas relativas al origen de siempre) ──────────
LOTE = (-1, -1, -4, 81, 14, 57)                      # x0, y0, z0, x1, y1, z1
PIEZAS = [("fnaf1:pizzeria", "pizzeria", -1, 62),     # (id, archivo, x0, x1): Bedrock admite <=64 de lado
          ("fnaf1:pizzeria_exterior", "pizzeria_exterior", 63, 81)]

OFICINA = (19, 41, 35, 51)
# clave: muros (x0, z0, x1, z1) inclusive, techo (y del bloque de techo), piso, nombre
SALAS = {
    "comedor":   dict(muros=(12, 9, 42, 29), techo=7, piso="ajedrez", nombre="Comedor"),
    "escenario": dict(muros=(17, 1, 37, 9), techo=7, piso="ajedrez", nombre="Escenario"),
    "bastidor":  dict(muros=(37, 1, 42, 9), techo=6, piso="andesita", nombre="Bastidor"),
    "backstage": dict(muros=(4, 1, 17, 9), techo=6, piso="andesita", nombre="Backstage"),
    "cueva":     dict(muros=(5, 15, 12, 25), techo=7, piso="ajedrez", nombre="Cueva pirata"),
    "banos":     dict(muros=(42, 1, 60, 14), techo=6, piso="bano", nombre="Baños"),
    "vestibulo": dict(muros=(42, 14, 56, 29), techo=6, piso="ajedrez", nombre="Vestíbulo"),
    "pasillo_o": dict(muros=(14, 29, 19, 52), techo=6, piso="ajedrez", nombre="Pasillo oeste"),
    "armario":   dict(muros=(7, 32, 14, 41), techo=6, piso="andesita", nombre="Armario"),
    "cocina":    dict(muros=(19, 29, 35, 41), techo=6, piso="cocina", nombre="Cocina"),
    "pasillo_e": dict(muros=(35, 29, 40, 52), techo=6, piso="ajedrez", nombre="Pasillo este"),
}

# (x0, z0, x1, z1, y0, y1, tipo): huecos en las líneas de muro. Las de las rutas miden 4 de alto.
ABERTURAS = [
    (18, 9, 36, 9, 1, 5, "boca"),          # boca del escenario
    (14, 9, 15, 9, 1, 4, "puerta"),        # comedor -> backstage
    (37, 5, 37, 6, 2, 4, "puerta"),        # escenario -> bastidor (a nivel de tarima)
    (12, 18, 12, 21, 2, 5, "cortina"),     # cueva pirata: el y=1 queda de escalón
    (42, 11, 42, 12, 1, 4, "puerta"),      # comedor -> baños
    (44, 9, 45, 9, 1, 3, "puerta"),        # corredor de baños -> hombres
    (56, 9, 57, 9, 1, 3, "puerta"),        # corredor de baños -> mujeres
    (42, 17, 42, 25, 1, 4, "arco"),        # vestíbulo -> comedor
    (15, 29, 18, 29, 1, 4, "arco"),        # comedor -> pasillo oeste
    (36, 29, 39, 29, 1, 4, "arco"),        # comedor -> pasillo este
    (14, 35, 14, 36, 1, 4, "puerta"),      # pasillo oeste -> armario
    (35, 33, 35, 34, 1, 4, "puerta"),      # pasillo este -> cocina
    (24, 29, 30, 29, 2, 3, "ventanilla"),  # ventanilla de la cocina (rejilla)
]
ENTRADA_Z = (21, 22)                       # puerta doble de vidrio en la fachada este (x=57)
VIDRIERAS_Z = list(range(16, 20)) + list(range(24, 28))

# ── NODOS DE LA IA ────────────────────────────────────────────────────────────────────────────────────
# (x, y, z, extra). camIdx = cámara que los ve; lookYaw/windowSide/doorSide/isKitchen como siempre.
NODOS = {
    # ESCENARIO (sobre la tarima y=2; bajan por el escalón y=1.5)
    "stage_bonnie":   (22.5, 2.0, 4.5, dict(camIdx=0, lookYaw=0)),
    "stage_freddy":   (27.5, 2.0, 4.5, dict(camIdx=0, lookYaw=0)),
    "stage_chica":    (32.5, 2.0, 4.5, dict(camIdx=0, lookYaw=0)),
    "stage_step_w":   (22.5, 1.5, 8.5, {}),
    "stage_step_c":   (27.5, 1.5, 8.5, {}),
    "stage_step_e":   (32.5, 1.5, 8.5, {}),
    "stage_front_w":  (22.5, 1.0, 11.0, dict(camIdx=0)),
    "stage_front_c":  (27.5, 1.0, 11.0, dict(camIdx=0)),
    "stage_front_e":  (32.5, 1.0, 11.0, dict(camIdx=0)),
    # COMEDOR (pasillos libres entre los bancos de mesas)
    "dining_nw":      (15.5, 1.0, 11.5, dict(camIdx=1)),
    "dining_w_mid":   (15.5, 1.0, 18.0, dict(camIdx=1)),
    "dining_sw":      (16.5, 1.0, 26.5, dict(camIdx=1)),
    "dining_c_mid":   (27.5, 1.0, 18.0, dict(camIdx=1)),
    "dining_c_south": (27.5, 1.0, 26.5, dict(camIdx=1)),
    "dining_ne":      (39.0, 1.0, 12.5, dict(camIdx=1)),
    "dining_e_mid":   (39.5, 1.0, 18.0, dict(camIdx=1)),
    "dining_se":      (38.5, 1.0, 26.5, dict(camIdx=1)),
    # BACKSTAGE (CAM 5): parado frente a la mesa de cabezas
    "backstage_door": (15.0, 1.0, 7.6, {}),
    "backstage_cam":  (10.5, 1.0, 5.5, dict(camIdx=8)),
    # CUEVA PIRATA (CAM 1C)
    "pirate_hide":    (9.0, 2.0, 20.0, dict(camIdx=2, lookYaw=-90)),
    "pirate_peek1":   (11.1, 2.0, 20.0, dict(camIdx=2)),
    "pirate_peek2":   (11.7, 2.0, 20.0, dict(camIdx=2)),
    "pirate_exit":    (14.5, 1.0, 20.0, dict(camIdx=2)),
    # CORREDOR DE BAÑOS (CAM 7)
    "restrooms_door": (43.6, 1.0, 12.0, {}),
    "restrooms_cam":  (52.5, 1.0, 12.0, dict(camIdx=10)),
    # PASILLO OESTE (CAM 2A) + ARMARIO (CAM 3) + ESQUINA OESTE (CAM 2B)
    "west_entry":     (16.6, 1.0, 30.5, dict(camIdx=3)),
    "west_closet_j":  (16.6, 1.0, 35.5, dict(camIdx=3)),
    "west_2a":        (16.6, 1.0, 37.0, dict(camIdx=3)),
    "supply_closet":  (10.5, 1.0, 36.5, dict(camIdx=5)),
    "west_window":    (17.7, 1.0, 44.5, dict(camIdx=4, windowSide="izq", lookYaw=-90)),
    "west_door":      (17.9, 1.0, 49.0, dict(camIdx=4, doorSide="izq", lookYaw=-90)),
    "west_2b":        (16.9, 1.0, 50.7, dict(camIdx=4)),
    # PASILLO ESTE (CAM 4A) + COCINA (CAM 6) + ESQUINA ESTE (CAM 4B)
    "east_entry":     (38.4, 1.0, 30.5, dict(camIdx=6)),
    "east_kitchen_j": (38.4, 1.0, 34.0, dict(camIdx=6)),
    "kitchen_cam":    (31.5, 1.0, 34.0, dict(camIdx=9, isKitchen=True)),
    "east_4a":        (38.4, 1.0, 37.0, dict(camIdx=6)),
    "east_window":    (37.3, 1.0, 44.5, dict(camIdx=7, windowSide="der", lookYaw=90)),
    "east_door":      (37.1, 1.0, 49.0, dict(camIdx=7, doorSide="der", lookYaw=90)),
    "east_4b":        (38.1, 1.0, 50.7, dict(camIdx=7)),
}
ARISTAS = [
    ("stage_bonnie", "stage_step_w"), ("stage_step_w", "stage_front_w"),
    ("stage_freddy", "stage_step_c"), ("stage_step_c", "stage_front_c"),
    ("stage_chica", "stage_step_e"), ("stage_step_e", "stage_front_e"),
    ("stage_front_w", "stage_front_c"), ("stage_front_c", "stage_front_e"),
    ("stage_front_w", "dining_nw"), ("stage_front_c", "dining_c_mid"), ("stage_front_e", "dining_ne"),
    ("dining_nw", "backstage_door"), ("backstage_door", "backstage_cam"),
    ("dining_nw", "dining_w_mid"), ("dining_w_mid", "dining_sw"),
    ("dining_w_mid", "pirate_exit"), ("pirate_exit", "pirate_peek2"), ("pirate_peek2", "pirate_peek1"),
    ("pirate_peek1", "pirate_hide"),
    ("dining_c_mid", "dining_c_south"), ("dining_sw", "dining_c_south"), ("dining_c_south", "dining_se"),
    ("dining_ne", "restrooms_door"), ("restrooms_door", "restrooms_cam"),
    ("dining_ne", "dining_e_mid"), ("dining_e_mid", "dining_se"),
    ("dining_sw", "west_entry"), ("west_entry", "west_closet_j"), ("west_closet_j", "supply_closet"),
    ("west_closet_j", "west_2a"), ("west_2a", "west_window"), ("west_window", "west_door"),
    ("west_door", "west_2b"),
    ("dining_se", "east_entry"), ("east_entry", "east_kitchen_j"), ("east_kitchen_j", "kitchen_cam"),
    ("east_kitchen_j", "east_4a"), ("east_4a", "east_window"), ("east_window", "east_door"),
    ("east_door", "east_4b"),
]

# ── CÁMARAS: (id, nombre, posición, punto al que miran, paneo ±grados) ───────────────────────────────
CAMARAS = [
    ("CAM 1A", "Show Stage",          (31.5, 5.8, 17.5), (27.5, 3.8, 5.0), 12),
    ("CAM 1B", "Gran Comedor",        (41.3, 5.8, 10.3), (25.0, 1.6, 24.0), 18),
    ("CAM 1C", "Pirate Cove",         (18.5, 5.5, 23.5), (11.5, 3.4, 20.0), 10),
    ("CAM 2A", "Pasillo Oeste",       (16.0, 4.5, 41.6), (16.6, 2.4, 30.0), 8),
    ("CAM 2B", "Esquina Oeste",       (15.6, 4.6, 45.3), (17.0, 2.0, 50.7), 6),
    ("CAM 3",  "Supply Closet",       (13.4, 4.5, 33.6), (10.5, 2.0, 37.0), 10),
    ("CAM 4A", "Pasillo Este",        (39.0, 4.5, 41.6), (38.4, 2.4, 30.0), 8),
    ("CAM 4B", "Esquina Este",        (39.4, 4.6, 45.3), (38.0, 2.0, 50.7), 6),
    ("CAM 5",  "Backstage",           (15.4, 4.5, 7.4), (9.0, 2.0, 4.5), 12),
    ("CAM 6",  "Cocina (SOLO AUDIO)", (27.5, 7.5, 35.5), None, 0),
    ("CAM 7",  "Corredor de Baños",   (59.4, 4.5, 11.8), (52.5, 2.0, 12.0), 10),
]

# Linterna de cada cámara (bloques de luz que se prenden al alumbrar): mismas posiciones que ve la cámara
LUZ_POR_CAMARA = [
    [(23, 5, 5), (27, 5, 5), (31, 5, 5)],        # 1A escenario
    [(22, 5, 19), (27, 5, 22), (33, 5, 19)],     # 1B comedor
    [(13, 4, 20), (10, 4, 20)],                  # 1C cueva
    [(16, 4, 34), (17, 4, 37)],                  # 2A pasillo oeste (sin derramar a 2B)
    [(17, 4, 49), (16, 4, 50)],                  # 2B esquina oeste
    [(11, 4, 37)],                               # 3 armario
    [(38, 4, 34), (37, 4, 37)],                  # 4A pasillo este (sin derramar a 4B)
    [(37, 4, 49), (38, 4, 50)],                  # 4B esquina este
    [(9, 4, 5), (12, 4, 5)],                     # 5 backstage
    [],                                          # 6 cocina (solo audio)
    [(52, 4, 11), (50, 4, 12)],                  # 7 baños
]

# Luces ambiente (x, y, z, día, noche, lámpara). Si hay lámpara de tubo, va en el bloque de arriba (y+1) con
# esa orientación y el script la prende/apaga junto con su luz. La oficina conserva las suyas tal cual.
LUCES = [
    # Comedor (CAM 1B): día alegre, de noche solo dos luces de seguridad
    (16, 5, 13, 14, 0, "north"), (27, 5, 13, 15, 1, "north"), (38, 5, 13, 14, 0, "north"),
    (21, 5, 19, 15, 0, "north"), (27, 5, 19, 15, 1, "north"), (33, 5, 19, 15, 0, "north"),
    (16, 5, 26, 14, 0, "north"), (27, 5, 26, 15, 0, "north"), (38, 5, 26, 14, 0, "north"),
    # Escenario (CAM 1A): reflectores de día, resplandor tenue de noche
    (22, 6, 4, 15, 2, None), (27, 6, 4, 15, 3, None), (32, 6, 4, 15, 2, None), (27, 5, 8, 14, 0, None),
    # Cueva pirata (CAM 1C)
    (9, 6, 21, 13, 2, None), (14, 5, 20, 14, 2, None),
    # Backstage (CAM 5)
    (10, 4, 6, 13, 2, "north"), (15, 4, 4, 12, 1, "east"),
    # Bastidor
    (39, 4, 6, 12, 1, "east"),
    # Baños (CAM 7)
    (46, 4, 5, 13, 2, "north"), (56, 4, 5, 13, 1, "north"), (47, 4, 11, 13, 1, "north"), (55, 4, 12, 13, 0, "north"),
    # Vestíbulo
    (45, 4, 18, 14, 1, "north"), (52, 4, 19, 14, 0, "north"), (45, 4, 25, 14, 0, "north"), (52, 4, 25, 14, 1, "north"),
    # Cocina (CAM 6: solo audio)
    (24, 4, 33, 13, 0, "north"), (31, 4, 37, 13, 0, "north"),
    # Armario (CAM 3)
    (11, 4, 38, 12, 2, "east"),
    # Pasillo oeste (CAM 2A / 2B): de noche, oscuridad total
    (16, 4, 33, 13, 0, "east"), (17, 4, 39, 13, 0, "east"), (16, 4, 49, 13, 0, "east"),
    # Pasillo este (CAM 4A / 4B)
    (38, 4, 33, 13, 0, "east"), (37, 4, 39, 13, 0, "east"), (38, 4, 49, 13, 0, "east"),
]

# >>> LUCES_DIA (lo genera tools/fnaf1_luz_dia_optimizar.py; no editar a mano)
# Relleno de luz SOLO DE DÍA (noche 0): debajo o cerca de una lámpara visible. Sala por sala.
LUCES_DIA = [
    # comedor
    (36, 2, 23, 15, 0, None), (20, 2, 24, 15, 0, None), (17, 2, 13, 15, 0, None), (34, 2, 14, 15, 0, None), (25, 2, 15, 15, 0, None), (30, 2, 24, 15, 0, None),
    (40, 2, 15, 15, 0, None), (15, 2, 20, 15, 0, None), (15, 2, 26, 15, 0, None), (29, 2, 12, 15, 0, None), (25, 2, 26, 15, 0, None), (38, 2, 27, 15, 0, None),
    (22, 2, 11, 15, 0, None), (27, 2, 20, 15, 0, None), (39, 2, 19, 15, 0, None), (21, 2, 18, 15, 0, None), (38, 2, 11, 15, 0, None), (32, 2, 18, 15, 0, None),
    (14, 2, 14, 15, 0, None), (34, 2, 27, 15, 0, None), (40, 2, 24, 15, 0, None), (20, 2, 28, 15, 0, None), (23, 2, 23, 15, 0, None), (29, 2, 28, 15, 0, None),
    (33, 2, 10, 15, 0, None), (15, 2, 10, 15, 0, None), (29, 2, 16, 15, 0, None), (17, 2, 17, 15, 0, None), (36, 2, 17, 15, 0, None), (14, 2, 23, 15, 0, None),
    (26, 2, 10, 15, 0, None), (34, 2, 20, 15, 0, None), (13, 2, 17, 15, 0, None), (17, 2, 22, 15, 0, None), (41, 2, 11, 15, 0, None), (24, 2, 19, 15, 0, None),
    (19, 2, 13, 15, 0, None), (40, 2, 21, 15, 0, None), (30, 2, 21, 15, 0, None), (27, 2, 23, 15, 0, None), (19, 2, 19, 15, 0, None), (21, 2, 16, 15, 0, None),
    (31, 2, 13, 15, 0, None), (33, 2, 23, 15, 0, None), (37, 2, 13, 15, 0, None), (17, 2, 26, 15, 0, None), (24, 2, 13, 15, 0, None), (23, 2, 26, 15, 0, None),
    (13, 2, 27, 15, 0, None), (21, 2, 20, 15, 0, None), (26, 2, 18, 15, 0, None), (31, 2, 26, 15, 0, None), (36, 2, 26, 15, 0, None), (40, 2, 27, 15, 0, None),
    (16, 2, 15, 15, 0, None), (18, 2, 10, 15, 0, None), (27, 2, 13, 15, 0, None), (27, 2, 27, 15, 0, None), (35, 2, 11, 15, 0, None), (25, 2, 21, 15, 0, None),
    # escenario
    (32, 3, 4, 15, 0, None), (22, 3, 4, 15, 0, None), (28, 3, 5, 15, 0, None), (35, 3, 5, 15, 0, None), (19, 3, 4, 15, 0, None), (25, 3, 4, 15, 0, None),
    (21, 3, 7, 15, 0, None), (30, 3, 7, 15, 0, None), (34, 3, 3, 15, 0, None), (30, 3, 4, 15, 0, None), (24, 3, 6, 15, 0, None), (27, 3, 4, 15, 0, None),
    (34, 3, 7, 15, 0, None), (27, 3, 7, 15, 0, None), (18, 3, 6, 15, 0, None), (23, 3, 8, 15, 0, None), (32, 3, 6, 15, 0, None), (36, 3, 7, 15, 0, None),
    (19, 3, 8, 15, 0, None), (20, 3, 4, 15, 0, None), (21, 3, 4, 15, 0, None), (23, 3, 4, 15, 0, None),
    # vestibulo
    (49, 2, 22, 15, 0, None), (51, 2, 16, 15, 0, None), (52, 2, 26, 15, 0, None), (45, 2, 17, 15, 0, None), (45, 2, 26, 15, 0, None), (54, 2, 20, 15, 0, None),
    (44, 2, 21, 15, 0, None), (48, 2, 27, 15, 0, None), (55, 2, 24, 15, 0, None), (48, 2, 19, 15, 0, None), (55, 2, 16, 15, 0, None), (46, 2, 24, 15, 0, None),
    (54, 2, 28, 15, 0, None), (48, 2, 15, 15, 0, None), (51, 2, 19, 15, 0, None), (52, 2, 23, 15, 0, None), (43, 2, 16, 15, 0, None), (43, 2, 25, 15, 0, None),
    (49, 2, 25, 15, 0, None), (53, 2, 17, 15, 0, None), (44, 2, 28, 15, 0, None), (46, 2, 20, 15, 0, None), (49, 2, 17, 15, 0, None), (50, 2, 27, 15, 0, None),
    # banos
    (53, 2, 7, 15, 0, None), (47, 2, 5, 15, 0, None), (54, 2, 11, 15, 0, None), (57, 2, 4, 15, 0, None), (48, 2, 11, 15, 0, None), (44, 2, 7, 15, 0, None),
    (58, 2, 10, 15, 0, None), (52, 3, 3, 15, 0, None), (45, 2, 2, 15, 0, None), (50, 2, 7, 15, 0, None), (45, 2, 12, 15, 0, None), (51, 2, 13, 15, 0, None),
    (58, 2, 7, 15, 0, None), (49, 3, 3, 15, 0, None),
    # pasillo_o
    (16, 2, 42, 15, 0, None), (17, 2, 35, 15, 0, None), (17, 2, 49, 15, 0, None),
    # pasillo_e
    (38, 2, 42, 15, 0, None), (37, 2, 35, 15, 0, None), (37, 2, 49, 15, 0, None),
    # cocina
    (24, 2, 38, 15, 0, None), (31, 2, 36, 15, 0, None), (22, 2, 33, 15, 0, None), (33, 2, 33, 15, 0, None), (27, 2, 33, 15, 0, None), (32, 2, 39, 15, 0, None),
    (21, 2, 39, 15, 0, None), (27, 2, 39, 15, 0, None), (23, 2, 31, 15, 0, None),
    # backstage
    (8, 2, 4, 15, 0, None), (14, 2, 4, 15, 0, None), (8, 2, 7, 15, 0, None),
    # bastidor
    (40, 3, 5, 15, 0, None),
    # armario
    (10, 2, 36, 15, 0, None),
    # cueva
    (9, 3, 21, 15, 0, None),
]
# <<< LUCES_DIA
LUCES = LUCES + LUCES_DIA        # el relleno de día viaja con las demás (de noche vale 0: la noche no cambia)

# Easter eggs y cinemáticas que dependen del plano
EGGS = {
    "posterCam2B": (15, 3, 51),      # poster_celebrate en la esquina oeste, de frente a la CAM 2B
    "posterCam4A": (36, 3, 37),      # poster_reglas en el pasillo este, a la vista de la CAM 4A
    "posterCam4B": (39, 3, 51),      # poster_reglas en la esquina este, de frente a la CAM 4B
    "cabezasCam5": [(7, 2, 2), (9, 2, 2), (11, 2, 2), (5, 3, 4), (5, 3, 6), (5, 3, 8)],
    "luzBackstage": (9, 4, 4),
    "gameOver": {"inicio": (12.6, 2.45, 7.4), "final": (10.2, 2.3, 5.6), "objetivo": (8.5, 2.2, 2.6)},
    "vhsPasilloEste": {"p0": (38.4, 2.6, 30.5), "p1": (38.4, 2.35, 43.0)},
}
EFECTOS_DIA = {
    "particulas": [(27.5, 3.05, 45.1), (27.5, 3.6, 19.0), (20.5, 3.4, 19.0), (34.5, 3.4, 19.0), (12.5, 3.3, 20.0)],
    "destellos": [(27.5, 4.1, 5.5), (27.5, 4.0, 12.5)],
}
CORTINA_PIRATE = (12.25, 2.0, 20.0, 1)   # entidad de 4x4: tapa el hueco z 18..21, y 2..5
CARTEL_PIRATE = (13, 1, 23)

# ── BLOQUES ───────────────────────────────────────────────────────────────────────────────────────────
AIR = ("minecraft:air", {})


def fx(ident, d=None, **extra):
    st = {} if d is None else {"minecraft:cardinal_direction": d}
    for k, v in extra.items():
        st["fnaf1:" + k] = v
    return (ident, st)


PISOS = {"ajedrez": ("fnaf1:piso_ajedrez", {}), "andesita": ("minecraft:polished_andesite", {}),
         "bano": ("fnaf1:piso_bano", {"fnaf1:var": 0}),
         "diorita": ("minecraft:polished_diorite", {}), "cocina": ("minecraft:smooth_stone", {})}
TECHO = ("fnaf1:techo_pizzeria", {})
PLENO = ("minecraft:polished_deepslate", {})
AZOTEA = ("fnaf1:techo_azotea", {"fnaf1:var": 0})
NEGRO = ("minecraft:black_concrete", {})
LADRILLO = ("minecraft:brick_block", {})
ZOCALO_EXT = ("minecraft:polished_blackstone", {})
CORNISA = ("minecraft:smooth_stone", {})
PASTO = ("minecraft:moss_block", {})
TIERRA = ("minecraft:dirt", {})
ACERA = ("minecraft:smooth_stone", {})
ASFALTO = ("minecraft:gray_concrete", {})
LINEA = ("minecraft:white_concrete", {})
BORDILLO = ("minecraft:polished_andesite", {})
VIDRIERA = ("minecraft:glass_pane", {})
TOLDO = ("minecraft:red_concrete", {})
TABLA = ("minecraft:spruce_planks", {})
ESCALON = ("minecraft:spruce_slab", {"minecraft:vertical_half": "bottom"})
TABLA_OSCURA = ("minecraft:dark_oak_planks", {})
MESA_TOP = ("minecraft:dark_oak_slab", {"minecraft:vertical_half": "top"})
BANCA = ("minecraft:dark_oak_slab", {"minecraft:vertical_half": "bottom"})
PATA = ("minecraft:dark_oak_fence", {})
LOSA = ("minecraft:smooth_stone_slab", {"minecraft:vertical_half": "top"})
ALFEIZAR = ("minecraft:smooth_stone_slab", {"minecraft:vertical_half": "bottom"})
BARRIL = ("minecraft:barrel", {"facing_direction": 1, "open_bit": False})
CALDERO = ("minecraft:cauldron", {})
YUNQUE = ("minecraft:anvil", {})
TOLVA = ("minecraft:hopper", {"facing_direction": 0, "toggle_bit": False})
HIERRO = ("minecraft:iron_block", {})
CUARZO = ("minecraft:quartz_block", {})
REJA = ("minecraft:iron_bars", {})
FAROL = ("minecraft:sea_lantern", {})
CONTENEDOR = ("minecraft:green_concrete", {})
CADENA = ("minecraft:chain", {"pillar_axis": "y"})
TAPA_INODORO = ("minecraft:iron_trapdoor", {"direction": 0, "open_bit": False, "upside_down_bit": False})
ESPEJO = ("minecraft:glass", {})
CORTINA = ("fnaf1:cortina_estrellas", {})
ESTRELLA = ("fnaf1:estrella_techo", {})
CABLES = ("fnaf1:cables_techo", {})
MESA = ("fnaf1:mesa_fiesta", {})


def horno(d):
    return ("minecraft:blast_furnace", {"minecraft:cardinal_direction": d})


def ahumador(d):
    return ("minecraft:smoker", {"minecraft:cardinal_direction": d})


def puerta_madera(alta, bisagra):
    return ("minecraft:dark_oak_door", {"direction": 2, "door_hinge_bit": bisagra, "open_bit": False,
                                         "upper_block_bit": alta})


def azar(*k):
    return (zlib.crc32(repr(k).encode("utf-8")) % 100003) / 100003.0


def _var(r, cortes=(0.88, 0.93, 0.97)):
    return 0 if r < cortes[0] else (1 if r < cortes[1] else (2 if r < cortes[2] else 3))


def muro_pizzeria(y, x=0, z=0):
    """Muro de la pizzería con 4 variantes de desgaste (zoclo / franja / muro oscuro)."""
    ident = "fnaf1:zocalo_gastado" if y == 1 else ("fnaf1:franja_gastada" if y == 2 else "fnaf1:pared_gastada")
    return (ident, {"fnaf1:var": _var(azar("muro", x, y, z))})


def piso_ajedrez(x, z):
    return ("fnaf1:piso_pizzeria", {"fnaf1:var": _var(azar("piso", x, z), (0.80, 0.89, 0.95))})


def techo(x, z):
    return ("fnaf1:techo_gastado", {"fnaf1:var": 1 if azar("techo", x, z) > 0.96 else 0})


def cardinal(yaw):
    a = ((yaw + 180) % 360) - 180
    if -45 <= a < 45:
        return "south"
    if 45 <= a < 135:
        return "west"
    if -135 <= a < -45:
        return "east"
    return "north"


def yaw_pitch(pos, obj):
    dx, dy, dz = (obj[i] - pos[i] for i in range(3))
    yaw = math.degrees(math.atan2(-dx, dz))
    pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
    return yaw, pitch


def bloque_camara(pos):
    return (math.floor(pos[0]), math.ceil(pos[1]), math.floor(pos[2]))


# ── CONSTRUCCIÓN ──────────────────────────────────────────────────────────────────────────────────────
def huella_edificio():
    h = set()
    for s in SALAS.values():
        x0, z0, x1, z1 = s["muros"]
        h.update((x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1))
    x0, z0, x1, z1 = OFICINA
    h.update((x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1))
    return h


def construir_grid():
    """Devuelve (grid, luces_oficina) del lote completo (usado también por los previsualizadores)."""
    g = {}
    luces_oficina = []

    def fill(x0, y0, z0, x1, y1, z1, blk):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    g[(x, y, z)] = blk

    lx0, ly0, lz0, lx1, ly1, lz1 = LOTE
    # 1. Lote despejado: tierra, pasto y aire hasta arriba (la estructura limpia el terreno)
    for x in range(lx0, lx1 + 1):
        for z in range(lz0, lz1 + 1):
            g[(x, -1, z)] = TIERRA
            g[(x, 0, z)] = PASTO
            for y in range(1, ly1 + 1):
                g[(x, y, z)] = AIR

    # 2. Masa del edificio: todo muro y luego se vacía cada sala
    huella = huella_edificio()
    for (x, z) in huella:
        g[(x, 0, z)] = piso_ajedrez(x, z)
        for y in range(1, 7):
            g[(x, y, z)] = muro_pizzeria(y, x, z)
        g[(x, 7, z)] = PLENO
        g[(x, 8, z)] = AZOTEA
    for s in SALAS.values():
        x0, z0, x1, z1 = s["muros"]
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                g[(x, 0, z)] = piso_ajedrez(x, z) if s["piso"] == "ajedrez" else PISOS[s["piso"]]
        for x in range(x0 + 1, x1):
            for z in range(z0 + 1, z1):
                for y in range(1, s["techo"]):
                    g[(x, y, z)] = AIR
                g[(x, s["techo"], z)] = techo(x, z)
                for y in range(s["techo"] + 1, 8):
                    g[(x, y, z)] = PLENO

    # tabiques de los baños (antes de abrir sus puertas): corredor al sur, hombres al oeste, mujeres al este
    for x in range(43, 60):
        for y in range(1, 6):
            g[(x, y, 9)] = muro_pizzeria(y, x, 9)
    for z in range(2, 9):
        for y in range(1, 6):
            g[(51, y, z)] = muro_pizzeria(y, 51, z)

    # 3. Huecos
    for x0, z0, x1, z1, y0, y1, tipo in ABERTURAS:
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                for y in range(y0, y1 + 1):
                    g[(x, y, z)] = REJA if tipo == "ventanilla" else AIR
                if tipo == "cortina":
                    g[(x, 1, z)] = ESCALON
                if tipo == "puerta" and y0 == 2:
                    g[(x, 1, z)] = TABLA

    amueblar(g)
    for (x, y, z) in REJILLAS:
        g[(x, y, z)] = ("fnaf1:techo_gastado", {"fnaf1:var": 3})
    azulejar_banos(g)
    oficina_v9(g, luces_oficina)
    exterior(g, huella)

    # 4. Cámaras de vigilancia (modelo colgado justo encima del punto de vista)
    for cid, nombre, pos, obj, pan in CAMARAS:
        if obj is None:
            continue
        yaw, _ = yaw_pitch(pos, obj)
        g[bloque_camara(pos)] = fx("fnaf1:camara_techo", cardinal(yaw))
    # CAM 6 (solo audio): celda de aire sellada con concreto negro en el entretecho de la cocina
    cx, cy, cz = (math.floor(v) for v in CAMARAS[9][2])
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        g[(cx + d[0], cy + d[1], cz + d[2])] = NEGRO
    g[(cx, cy, cz)] = AIR

    # 5. Luces ambiente en su nivel de noche (el script las cambia a día/noche) y su lámpara de tubo encima
    for x, y, z, dia, noche, lampara in LUCES:
        for celda in [(x, y, z)] + ([(x, y + 1, z)] if lampara else []):
            if g.get(celda, AIR)[0] != "minecraft:air":
                raise SystemExit(f"Luz/lámpara sobre un bloque ocupado: {celda} = {g[celda][0]}")
        g[(x, y, z)] = (f"minecraft:light_block_{noche}", {}) if noche > 0 else AIR
        if lampara == "colgante":
            g[(x, y + 1, z)] = fx("fnaf1:lampara_colgante", encendida=1 if noche > 0 else 0)
        elif lampara:
            g[(x, y + 1, z)] = fx("fnaf1:lampara_tubo", lampara, encendida=1 if noche > 0 else 0)
    return g, luces_oficina


# Rejillas de ventilación del techo (puestas a mano: una o dos por sala, nunca al azar)
REJILLAS = [(21, 7, 11), (34, 7, 27), (49, 6, 24), (17, 6, 36), (37, 6, 36), (24, 6, 38), (8, 6, 4), (11, 6, 35),
            (49, 6, 6), (54, 6, 6), (52, 6, 12)]
# Puertas animadas de los cubículos (entidad fnaf1:puerta_cubiculo): frente del cubículo en z=4.0
PUERTAS_CUBICULO = [(x + 0.5, 1.0, 3.95) for x in (48, 49, 50, 52, 53, 54, 55)]


def azulejar_banos(g):
    """Muros de los baños con azulejo solo en la cara que da al baño (las otras siguen como pizzería)."""
    x0, z0, x1, z1 = SALAS["banos"]["muros"]
    def dentro(x, y, z):
        return x0 < x < x1 and z0 < z < z1 and _es_hueco(g.get((x, y, z), AIR))
    caras = {(0, -1): 1, (0, 1): 2, (1, 0): 3, (-1, 0): 4}     # norte, sur, este, oeste (CARA_ESTADO)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in range(1, 6):
                ident = g.get((x, y, z), AIR)[0]
                if ident not in ("fnaf1:zocalo_gastado", "fnaf1:franja_gastada", "fnaf1:pared_gastada"):
                    continue
                lados = [c for (dx, dz), c in caras.items() if dentro(x + dx, y, z + dz)]
                if not lados:
                    continue
                cara = lados[0] if len(lados) == 1 else 0
                tipo = "fnaf1:azulejo_bano" if y == 1 else ("fnaf1:azulejo_franja" if y == 2 else "fnaf1:pintura_bano")
                r = azar("azulejo", x, y, z)
                g[(x, y, z)] = (tipo, {"fnaf1:var": 0 if r < 0.86 else (1 if r < 0.93 else 2), "fnaf1:cara": cara})


def _es_hueco(spec):
    """Celda que no es muro (aire, luz o mueble/decoración): por ahí se ve la cara del muro."""
    ident = spec[0]
    return not ident.startswith(("fnaf1:zocalo_gastado", "fnaf1:franja_gastada", "fnaf1:pared_gastada",
                                 "fnaf1:azulejo", "fnaf1:pintura_bano"))


def _pieza_telon(y):
    return 0 if y == 2 else (2 if y == 6 else 1)


def escenario_v5():
    """Escenario v5 (bloques de tools/fnaf1_escenario_v5.py). Devuelve las piezas en orden [(celda, bloque)] y las
    celdas que se prenden de día y se apagan de noche (MAPA_FNAF1.lucesEscenario -> BP/scripts/escenario.js)."""
    piezas, prenden = [], []
    # Tarima de duela oscura (el frente a z=7 muestra el faldón negro) y escalón iluminado a todo lo ancho
    for x in range(18, 37):
        for z in range(2, 8):
            piezas.append(((x, 1, z), ("fnaf1:piso_escenario", {"fnaf1:var": int(azar("tarima", x, z) * 4)})))
        piezas.append(((x, 1, 8), fx("fnaf1:escalon_escenario", "south", encendida=1)))
        prenden.append((x, 1, 8))
    # Telón de fondo plisado (z=2) y piernas del mismo telón a los lados (x=18 / x=36, z=3-4)
    for x in range(18, 37):
        for y in range(2, 7):
            piezas.append(((x, y, 2), fx("fnaf1:telon_escenario", "south", pieza=_pieza_telon(y),
                                         var=int(azar("telon", x, y) * 4))))
    for z in (3, 4):
        for y in range(2, 7):
            for x, d in ((18, "east"), (36, "west")):
                piezas.append(((x, y, z), fx("fnaf1:telon_escenario", d, pieza=_pieza_telon(y),
                                             var=int(azar("telon", x, y, z) * 4))))
    # Cortinas rojas recogidas a los lados de la boca (sin colisión: no estorban)
    for y in range(2, 7):
        piezas.append(((18, y, 8), fx("fnaf1:cortina_lateral", "south", lado=0, pieza=y - 2)))
        piezas.append(((36, y, 8), fx("fnaf1:cortina_lateral", "south", lado=1, pieza=y - 2)))
    # Boca: marco de ladrillo con la misma piel del muro de la pizzería (zoclo, franja o ladrillo según la altura), en
    # relieve y con dos filetes en relieve. Sin líneas rojas ni luces: el marco de foquitos fue demasiado.
    def capa(y):
        return 0 if y == 1 else (1 if y == 2 else 2)
    for y in range(1, 6):
        piezas.append(((17, y, 9), fx("fnaf1:moldura_boca", "south", pieza=0, capa=capa(y))))
        piezas.append(((37, y, 9), fx("fnaf1:moldura_boca", "south", pieza=1, capa=capa(y))))
    piezas.append(((17, 6, 9), fx("fnaf1:moldura_boca", "south", pieza=2, capa=2)))
    piezas.append(((37, 6, 9), fx("fnaf1:moldura_boca", "south", pieza=3, capa=2)))
    for x in range(18, 37):
        piezas.append(((x, 6, 9), fx("fnaf1:moldura_boca", "south", pieza=4, capa=2)))
    prenden += [(x, 6, 8) for x in (21, 24, 27, 30, 33)]           # barra de reflectores
    # Bastidor (el cuartito junto al escenario): cabina del show a nivel de tarima. Consola contra el muro este (solo
    # decoración), banquito, rack en la esquina, cajas de equipo, tablero de luces y rollo de cable junto a la puerta.
    # El centro queda libre.
    for x in range(38, 42):
        for z in range(2, 9):
            piezas.append(((x, 1, z), ("fnaf1:piso_escenario", {"fnaf1:var": int(azar("bastidor", x, z) * 4)})))
    for pieza, z in CONSOLA_SHOW:
        piezas.append(((41, 2, z), fx("fnaf1:consola_show", "west", pieza=pieza, encendida=1)))
        prenden.append((41, 2, z))
    piezas.append(((40, 2, 4), fx("fnaf1:taburete_show", "east")))
    for pieza in (0, 1):
        piezas.append(((41, 2 + pieza, 2), fx("fnaf1:rack_show", "south", pieza=pieza, encendida=1)))
        prenden.append((41, 2 + pieza, 2))
    piezas.append(((38, 2, 2), fx("fnaf1:caja_show", "south", var=1)))
    piezas.append(((39, 2, 2), fx("fnaf1:caja_show", "south", var=0)))
    piezas.append(((40, 3, 2), fx("fnaf1:tablero_luces", "south")))
    piezas.append(((38, 3, 7), fx("fnaf1:rollo_cable", "east")))
    # Más detalle: corcho con el programa sobre la consola, EN FUNCION sobre la puerta (de día prendido, de noche
    # apagado), reloj, reflector de pie guardado, cables por el piso del rack a la consola y canaleta en el techo
    for pieza, z in CONSOLA_SHOW:
        piezas.append(((41, 4, z), fx("fnaf1:corcho_show", "west", pieza=pieza)))
    for pieza, z in ((0, 6), (1, 5)):                    # mirando al este, la izquierda del que lo lee es el sur
        piezas.append(((38, 5, z), fx("fnaf1:letrero_funcion", "east", pieza=pieza, encendida=1)))
        prenden.append((38, 5, z))
    piezas.append(((39, 4, 2), fx("fnaf1:reloj_cabina", "south")))
    piezas.append(((41, 2, 8), fx("fnaf1:reflector_pie", "north")))
    piezas.append(((41, 2, 3), ("fnaf1:cables_piso", {})))
    for z in range(2, 7):
        piezas.append(((41, 5, z), ("fnaf1:canaleta_show", {})))
    return piezas, prenden


# Consola del show en el bastidor: (pieza, z) en x=41, y=2
CONSOLA_SHOW = ((0, 4), (1, 5))



def amueblar(g):
    # ESCENARIO v5: tarima de duela, escalón iluminado, telón plisado con estrellas, cortinas rojas recogidas y marco
    # de foquitos en la boca. Se quedan las bocinas, las estrellas colgantes y la barra de reflectores.
    for celda, spec in escenario_v5()[0]:
        g[celda] = spec
    for x in (20, 25, 30, 34):
        g[(x, 6, 6)] = ESTRELLA
    for x in (19, 35):                                  # torre de sonido (bajos + caja chica) en las esquinas del frente
        g[(x, 2, 7)] = fx("fnaf1:bocina_show", "south", var=0)
    for x in (20, 34):                                  # monitores de piso chiquitos mirando a la banda
        g[(x, 2, 7)] = fx("fnaf1:bocina_show", "north", var=1)
    for i, x in enumerate((21, 24, 27, 30, 33)):        # barra de reflectores: se prende de día con el marco
        g[(x, 6, 8)] = fx("fnaf1:luces_escenario", "south", var=i % 3, encendida=1)
    # BASTIDOR: la cabina del show se arma en escenario_v5()

    # COMEDOR: dos bancos de mesas largas de fiesta (pasillos libres al oeste, al centro y al este)
    for x0 in (18, 31):
        for zf in (15, 21):
            for x in range(x0, x0 + 7):
                g[(x, 1, zf)] = MESA
                if x - x0 != 3:
                    g[(x, 1, zf - 1)] = fx("fnaf1:silla_fiesta", "south")
                    g[(x, 1, zf + 1)] = fx("fnaf1:silla_fiesta", "north")
            g[(x0 + 1, 2, zf)] = fx("fnaf1:pizza_mesa", "south", porciones=0)
            g[(x0 + 5, 2, zf)] = fx("fnaf1:pizza_mesa", "north", porciones=0)
    for x0 in (18, 31):
        for zf in (15, 21):
            g[(x0 + 2, 2, zf)] = fx("fnaf1:platos_fiesta", "south")
            g[(x0 + 4, 2, zf)] = fx("fnaf1:platos_fiesta", "north")
            g[(x0 + 3, 2, zf)] = fx("fnaf1:gorro_fiesta", "south")
    g[(21, 2, 21)] = fx("fnaf1:pastel", "south")           # la mesa del cumpleaños
    g[(18, 2, 21)] = fx("fnaf1:gorro_fiesta", "east")
    g[(34, 2, 15)] = fx("fnaf1:cupcake", "south")
    g[(37, 2, 21)] = fx("fnaf1:cajas_pizza", "west")
    g[(24, 2, 15)] = fx("fnaf1:cupcake", "north")
    for x, z in ((17, 15), (25, 21), (30, 15)):
        g[(x, 1, z)] = fx("fnaf1:globos", "south")
    g[(25, 1, 22)] = fx("fnaf1:regalos", "south", var=0)
    g[(17, 1, 21)] = fx("fnaf1:regalos", "east", var=2)
    for x, z in ((13, 10), (13, 28), (41, 28)):
        g[(x, 1, z)] = fx("fnaf1:bote_basura", "south", var=0)
    g[(41, 3, 13)] = fx("fnaf1:pizarra_menu", "west")
    g[(41, 5, 21)] = fx("fnaf1:letrero_salida", "west", encendida=1)
    for x in range(14, 41):
        for z in (12, 24):
            if g.get((x, 6, z), AIR)[0] == "minecraft:air":
                g[(x, 6, z)] = fx("fnaf1:banderines", "south")
    for x, z in ((24, 18), (31, 18), (27, 27)):
        g[(x, 6, z)] = ESTRELLA
    g[(13, 3, 12)] = fx("fnaf1:poster_celebrate", "east")
    g[(13, 3, 27)] = fx("fnaf1:dibujos_ninos", "east")
    g[(41, 3, 15)] = fx("fnaf1:poster_reglas", "west")
    g[(41, 3, 27)] = fx("fnaf1:dibujos_ninos", "west")
    g[(21, 3, 28)] = fx("fnaf1:poster_celebrate", "north")
    g[(33, 3, 28)] = fx("fnaf1:dibujos_ninos", "north")
    for z in (15, 24):
        g[(13, 3, z)] = fx("fnaf1:aplique_pared", "east")
    g[(41, 3, 10)] = fx("fnaf1:aplique_pared", "west")
    g[(41, 3, 26)] = fx("fnaf1:aplique_pared", "west")

    # CUEVA PIRATA: tarima, cortinas por dentro, cartel afuera
    for x in range(6, 12):
        for z in range(16, 25):
            g[(x, 1, z)] = TABLA_OSCURA
    for y in range(2, 7):
        for z in range(16, 25):
            g[(6, y, z)] = CORTINA
        for x in range(7, 12):
            g[(x, y, 16)] = CORTINA
            g[(x, y, 24)] = CORTINA
    g[(8, 2, 17)] = BARRIL
    g[(9, 6, 19)] = ESTRELLA
    g[(10, 6, 22)] = CABLES
    g[CARTEL_PIRATE] = fx("fnaf1:cartel_pirate", "east", itsme=0)

    # BACKSTAGE: mesa de cabezas contra el muro norte, estante al oeste
    for x in range(6, 13):
        for z in (2, 3):
            g[(x, 1, z)] = MESA_TOP
    for x, z in ((6, 3), (12, 3)):
        g[(x, 1, z)] = PATA
    g[(7, 2, 2)] = fx("fnaf1:cabeza_repuesto", "south", tipo=0)
    g[(9, 2, 2)] = fx("fnaf1:cabeza_repuesto", "south", tipo=2)
    g[(11, 2, 2)] = fx("fnaf1:cabeza_repuesto", "south", tipo=1)
    g[(10, 2, 3)] = YUNQUE
    for z in range(3, 9):
        g[(5, 1, z)] = BARRIL if z % 2 else TABLA_OSCURA
        g[(5, 2, z)] = LOSA
    g[(5, 3, 4)] = fx("fnaf1:cabeza_repuesto", "east", tipo=1)
    g[(5, 3, 6)] = fx("fnaf1:cabeza_repuesto", "east", tipo=0)
    g[(5, 3, 8)] = fx("fnaf1:cabeza_repuesto", "east", tipo=2)
    g[(16, 2, 3)] = fx("fnaf1:caja_electrica", "west")
    g[(14, 1, 2)] = fx("fnaf1:cajas_pizza", "south")
    g[(15, 1, 2)] = BARRIL
    g[(13, 1, 2)] = fx("fnaf1:estante_metal", "south", var=1)
    g[(16, 3, 6)] = fx("fnaf1:panel_herramientas", "west")
    g[(8, 2, 3)] = fx("fnaf1:partes_robot", "south")
    g[(12, 2, 2)] = fx("fnaf1:partes_robot", "west")
    g[(8, 5, 6)] = CABLES
    g[(13, 5, 3)] = CABLES

    # BAÑOS v5: corredor (CAM 7) con las dos puertas; hombres al oeste y mujeres al este.
    # Cubículos de 1 de ancho y 2 de fondo: inodoro en z=2, puerta animada (entidad) en la línea z=4.0.
    g[(46, 3, 10)] = fx("fnaf1:letrero_banos", "south", genero=0)
    g[(55, 3, 10)] = fx("fnaf1:letrero_banos", "south", genero=1)
    for x, lados in ((48, 1), (49, 0), (50, 0), (52, 0), (53, 0), (54, 0), (55, 1)):
        g[(x, 1, 2)] = fx("fnaf1:cubiculo_bano", "south", pieza=0, lados=lados, descarga=0)
        g[(x, 2, 2)] = fx("fnaf1:cubiculo_bano", "south", pieza=1, lados=lados, descarga=0)
        g[(x, 1, 3)] = ("fnaf1:tope_cubiculo", {})
    for x in (44, 46):
        g[(x, 1, 2)] = fx("fnaf1:urinario", "south")
    for xm, d in ((43, "east"), (59, "west")):
        for z in (5, 7):
            g[(xm, 1, z)] = fx("fnaf1:lavabo", d, agua=0)
            g[(xm, 2, z)] = fx("fnaf1:espejo_bano", d)
        g[(xm, 2, 3)] = fx("fnaf1:secador_manos", d, encendido=0)
    g[(46, 1, 8)] = fx("fnaf1:bote_basura", "north", var=0)
    g[(52, 1, 8)] = fx("fnaf1:bote_basura", "north", var=0)         # en la esquina, lejos de la puerta
    for x in (46, 56):
        g[(x, 0, 5)] = ("fnaf1:piso_bano", {"fnaf1:var": 1})               # coladeras
    g[(44, 1, 13)] = fx("fnaf1:cubeta_trapeador", "north")
    g[(48, 1, 13)] = fx("fnaf1:letrero_piso_mojado", "north")
    g[(50, 3, 13)] = fx("fnaf1:poster_reglas", "north")
    g[(43, 1, 13)] = fx("fnaf1:bote_basura", "north", var=0)

    # VESTÍBULO v5 (interior): muros negros como el resto de la pizzería y arco liso. La fachada, la puerta y las
    # vitrinas son de la otra IA. Recepción y premios (norte): caja registradora, vitrinas, máquina de fichas y
    # timbre; peluches y menú detrás
    g[(48, 1, 18)] = fx("fnaf1:mostrador_recepcion", "south", tipo=0)
    for x in range(49, 53):
        g[(x, 1, 18)] = fx("fnaf1:vitrina_premios", "south")
    g[(53, 1, 18)] = fx("fnaf1:mostrador_recepcion", "south", tipo=1)
    g[(54, 1, 18)] = fx("fnaf1:mostrador_recepcion", "south", tipo=2)
    for x in range(49, 55):
        g[(x, 1, 15)] = fx("fnaf1:estante_peluches", "south", var=x % 2)
        g[(x, 2, 15)] = fx("fnaf1:estante_peluches", "south", var=(x + 1) % 2)
    g[(48, 3, 15)] = fx("fnaf1:pizarra_menu", "south")
    g[(47, 1, 18)] = fx("fnaf1:globos", "south", var=1)              # rojo, crema y negro
    # Rincón de espera (noroeste): palma, bancas donde sentarse, bote y dibujos
    g[(43, 1, 15)] = fx("fnaf1:maceta_planta", "south")
    for x in (44, 45, 46):
        g[(x, 1, 15)] = fx("fnaf1:banca_espera", "south")
    g[(47, 1, 15)] = fx("fnaf1:bote_basura", "south", var=2)         # negro
    g[(45, 3, 15)] = fx("fnaf1:dibujos_ninos", "south")
    # Maquinitas (sur): 4 contra el muro, cada una con su alfombra negra enfrente, y palma en la esquina
    for x in (46, 48, 50, 52):
        g[(x, 1, 27)] = ("fnaf1:tapete_negro", {})
    for i, x in enumerate((46, 48, 50, 52)):
        g[(x, 1, 28)] = fx("fnaf1:maquinita", "north", pieza=0, var=i % 3)
        g[(x, 2, 28)] = fx("fnaf1:maquinita", "north", pieza=1, var=i % 3)
    g[(43, 1, 28)] = fx("fnaf1:maceta_planta", "north")
    # SALIDA por dentro, centrado sobre la puerta doble (z=21-22) y sus dos pilares
    for p, z in enumerate((20, 21, 22, 23)):
        g[(55, 4, z)] = fx("fnaf1:salida_grande", "west", parte=p, encendida=1)
    # Arco al comedor (z=17-25) con sus esquinas redondeadas y la marquesina BIENVENIDOS centrada encima (7 de 9)
    g[(42, 4, 17)] = fx("fnaf1:esquina_arco", "north")
    g[(42, 4, 25)] = fx("fnaf1:esquina_arco", "south")
    for p, z in enumerate(range(24, 17, -1)):          # mirando al oeste se lee de sur (z=24) a norte (z=18)
        g[(43, 5, z)] = fx("fnaf1:letrero_bienvenidos", "east", parte=p)

    # COCINA (solo audio): hornos, mesada bajo la ventanilla, isla, refrigerador y alacena
    for z in range(31, 40):
        if z in (32, 34, 36, 38):
            g[(20, 1, z)] = fx("fnaf1:horno_pizza", "east")
        else:
            g[(20, 1, z)] = ahumador("east")
            g[(20, 2, z)] = LOSA
    for x in range(22, 34):
        g[(x, 1, 30)] = HIERRO
        g[(x, 2, 30)] = ALFEIZAR
    for x in range(24, 29):
        for z in (36, 37):
            g[(x, 1, z)] = CUARZO
    g[(25, 2, 36)] = fx("fnaf1:pizza_mesa", "west", porciones=0)
    g[(27, 2, 37)] = fx("fnaf1:cajas_pizza", "west")
    for z in (39, 40):
        g[(34, 1, z)] = fx("fnaf1:refrigerador", "west", pieza=0)
        g[(34, 2, z)] = fx("fnaf1:refrigerador", "west", pieza=1)
    for x in range(22, 31, 2):
        g[(x, 1, 40)] = fx("fnaf1:estante_metal", "north", var=2)
    g[(23, 1, 30)] = CALDERO
    g[(28, 4, 33)] = CADENA
    g[(28, 5, 33)] = CADENA
    g[(22, 5, 37)] = CABLES

    # ARMARIO: estante, cubeta, tablero y cajas
    for z in range(34, 40):
        g[(8, 1, z)] = fx("fnaf1:estante_metal", "east", var=0 if z % 3 else 1)
    g[(9, 1, 40)] = fx("fnaf1:cubeta_trapeador", "east")
    g[(8, 1, 40)] = BARRIL
    g[(10, 2, 33)] = fx("fnaf1:caja_electrica", "south")
    g[(12, 1, 40)] = fx("fnaf1:cajas_pizza", "north")
    g[(11, 1, 40)] = TOLVA
    g[(13, 1, 40)] = CALDERO
    g[(10, 5, 38)] = CABLES
    g[(12, 4, 39)] = CADENA
    g[(12, 5, 39)] = CADENA

    # PASILLOS: carteles, tableros, cables y aditivos 3D auténticos de FNAF 1 para CAM 2B y CAM 4B!
    for lado, xw, d in (("o", 15, "east"), ("e", 39, "west")):
        g[(xw, 3, 32)] = fx("fnaf1:poster_celebrate", d)
        g[(xw, 3, 40)] = fx("fnaf1:dibujos_ninos", d)
        g[(xw, 2, 42)] = fx("fnaf1:caja_electrica", d)

    # ── CAM 2B (Esquina Oeste — X=15..18, Z=46..51) ─────────────────────────────
    # Cartel grande "LET'S PARTY!" (cambia a Headrip / Golden Freddy en easter eggs!)
    g[EGGS["posterCam2B"]] = fx("fnaf1:poster_celebrate", "north", grande=1, estilo=1)
    # Notas y volantes inclinados pegados con cinta en pared oeste y pared fondo
    g[(15, 3, 47)] = fx("fnaf1:notas_pared", "east", var=0)
    g[(15, 3, 49)] = fx("fnaf1:notas_pared", "east", var=1)
    g[(17, 3, 51)] = fx("fnaf1:notas_pared", "north", var=3)
    g[(18, 3, 51)] = fx("fnaf1:notas_pared", "north", var=0)
    # Mazos 3D de cables eléctricos negros colgando de la pared y la esquina superior
    g[(15, 4, 48)] = fx("fnaf1:cables_colgantes", "east", var=0)
    g[(15, 4, 50)] = fx("fnaf1:cables_colgantes", "east", var=1)
    g[(17, 4, 51)] = fx("fnaf1:cables_colgantes", "north", var=1)
    # Estrellas de papel blancas/caladas colgando con hilos del techo en la esquina
    g[(15, 5, 50)] = fx("fnaf1:estrellas_esquina", "north", var=0)
    g[(17, 5, 50)] = fx("fnaf1:estrellas_esquina", "north", var=1)
    # Aditivos de piso: bolitas de papel 3D facetadas, hojas tiradas y vaso rayado Fazbear!
    g[(15, 1, 51)] = fx("fnaf1:papeles_suelo", "north", var=1)
    g[(16, 1, 49)] = fx("fnaf1:papeles_suelo", "east", var=0)
    g[(15, 1, 48)] = fx("fnaf1:papeles_suelo", "south", var=2)
    g[(17, 1, 51)] = fx("fnaf1:papeles_suelo", "west", var=3)

    # ── CAM 4B (Esquina Este — X=36..39, Z=46..51) ──────────────────────────────
    # Cartel grande "RULES FOR SAFETY" (cambia a los 4 recortes de periódico en easter eggs!)
    g[EGGS["posterCam4B"]] = fx("fnaf1:poster_reglas", "north", grande=2)
    # Notas, avisos de seguridad y dibujos viejos pegados con cinta
    g[(39, 3, 47)] = fx("fnaf1:notas_pared", "west", var=2)
    g[(39, 3, 49)] = fx("fnaf1:notas_pared", "west", var=0)
    g[(37, 3, 51)] = fx("fnaf1:notas_pared", "north", var=1)
    g[(36, 3, 51)] = fx("fnaf1:notas_pared", "north", var=3)
    # Mazos 3D de cables eléctricos negros colgando en la esquina este
    g[(39, 4, 48)] = fx("fnaf1:cables_colgantes", "west", var=0)
    g[(39, 4, 50)] = fx("fnaf1:cables_colgantes", "west", var=1)
    g[(37, 4, 51)] = fx("fnaf1:cables_colgantes", "north", var=1)
    # Estrellas de papel colgando del techo en la esquina
    g[(39, 5, 50)] = fx("fnaf1:estrellas_esquina", "north", var=0)
    g[(37, 5, 50)] = fx("fnaf1:estrellas_esquina", "north", var=1)
    # Aditivos de piso: bolitas de papel 3D, recortes de periódico y vaso rayado Fazbear!
    g[(39, 1, 51)] = fx("fnaf1:papeles_suelo", "west", var=3)
    g[(38, 1, 49)] = fx("fnaf1:papeles_suelo", "north", var=0)
    g[(39, 1, 48)] = fx("fnaf1:papeles_suelo", "north", var=2)
    g[(37, 1, 51)] = fx("fnaf1:papeles_suelo", "east", var=1)

    g[EGGS["posterCam4A"]] = fx("fnaf1:poster_reglas", "east")
    for x, z in ((17, 35), (16, 44), (38, 35), (39, 44)):
        g[(x, 5, z)] = CABLES
    g[(18, 5, 31)] = CADENA
    g[(36, 5, 31)] = CADENA
    g[(36, 1, 31)] = fx("fnaf1:letrero_piso_mojado", "south")


def oficina_v9(g, luces):
    """La Oficina del Guardia v9, copiada tal cual de fnaf1_estructura_v2 (no cambia ni un bloque)."""
    FLOOR = ("fnaf1:piso_ajedrez", {})
    WALL_MID = ("fnaf1:pared_pizzeria", {})
    WALL_DARK = ("fnaf1:pared_oscura", {})
    CEIL = ("minecraft:polished_deepslate", {})
    CHAIN = ("minecraft:chain", {"pillar_axis": "y"})

    def fill(x0, y0, z0, x1, y1, z1, blk):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    g[(x, y, z)] = blk

    def room(x0, z0, x1, z1, floor_blk=FLOOR, wall_h=6):
        fill(x0, 0, z0, x1, 0, z1, floor_blk)
        fill(x0, 1, z0, x1, wall_h - 1, z1, AIR)
        fill(x0, wall_h, z0, x1, wall_h, z1, CEIL)
        fill(x0, wall_h + 1, z0, x1, wall_h + 1, z1, PLENO)
        fill(x0, wall_h + 2, z0, x1, wall_h + 2, z1, AZOTEA)
        for x in range(x0, x1 + 1):
            for z in (z0, z1):
                g[(x, 1, z)] = WALL_DARK
                g[(x, 2, z)] = WALL_MID
                for y in range(3, wall_h):
                    g[(x, y, z)] = WALL_DARK
        for z in range(z0, z1 + 1):
            for x in (x0, x1):
                g[(x, 1, z)] = WALL_DARK
                g[(x, 2, z)] = WALL_MID
                for y in range(3, wall_h):
                    g[(x, y, z)] = WALL_DARK

    def add_light(x, y, z, dia, noche):
        luces.append({"x": x, "y": y, "z": z, "dia": dia, "noche": noche})
        g[(x, y, z)] = (f"minecraft:light_block_{noche}", {}) if noche > 0 else AIR

    room(19, 41, 35, 51, FLOOR, wall_h=6)

    def azar(*k):
        return (zlib.crc32(repr(k).encode("utf-8")) % 100003) / 100003.0

    def st(dir_=None, **extra):
        d = {} if dir_ is None else {"minecraft:cardinal_direction": dir_}
        for k, v in extra.items():
            d["fnaf1:" + k] = v
        return d

    def muro(x, y, z, cara):
        ident = "fnaf1:zocalo_oficina" if y == 1 else ("fnaf1:franja_oficina" if y == 2 else "fnaf1:pared_oficina")
        r = azar("muro", x, y, z)
        var = 0 if r < 0.55 else (1 if r < 0.72 else (2 if r < 0.86 else 3))
        g[(x, y, z)] = (ident, st(var=var, cara=cara))

    for y in range(1, 6):
        for z in range(41, 52):
            muro(19, y, z, 3)
            muro(35, y, z, 4)
        for x in range(20, 35):
            muro(x, y, 41, 2)
            muro(x, y, 51, 1)

    MARCO = lambda tipo: ("fnaf1:marco_acero", st(tipo=tipo))  # noqa: E731
    VIDRIO = ("fnaf1:vidrio_oficina", {})
    VELO = ("fnaf1:velo_oscuridad", {})
    for xw, xo in ((19, 18), (35, 36)):
        for z in (42, 46):
            for y in range(1, 5):
                g[(xw, y, z)] = MARCO(0)
        for z in (43, 44, 45):
            g[(xw, 1, z)] = MARCO(2)
            g[(xw, 2, z)] = VIDRIO
            g[(xw, 3, z)] = VIDRIO
            g[(xw, 4, z)] = MARCO(0)
            g[(xo, 2, z)] = VELO
            g[(xo, 3, z)] = VELO
        for z in (47, 50):
            for y in range(1, 5):
                g[(xw, y, z)] = MARCO(0)
        for z in (48, 49):
            for y in (1, 2, 3):
                g[(xw, y, z)] = AIR
                g[(xo, y, z)] = VELO
            g[(xw, 4, z)] = MARCO(1)
            g[(xw, 0, z)] = MARCO(2)

    for x in range(20, 35):
        for z in range(42, 51):
            r = azar("piso", x, z)
            transito = 46 <= z <= 49
            if r < (0.26 if transito else 0.10):
                var = 1
            elif r < (0.31 if transito else 0.14):
                var = 2
            elif r < (0.35 if transito else 0.18):
                var = 3
            else:
                var = 0
            g[(x, 0, z)] = ("fnaf1:piso_oficina", st(var=var))
            g[(x, 6, z)] = ("fnaf1:techo_oficina", {})
    g[(32, 0, 48)] = ("fnaf1:piso_oficina", st(var=4))
    g[(32, 0, 49)] = ("fnaf1:piso_oficina", st(var=2))

    for (x, z, d) in ((20, 42, "south"), (34, 42, "south"), (20, 50, "north"), (34, 50, "north")):
        for y in range(1, 6):
            g[(x, y, z)] = ("fnaf1:columna_esquina", st(d))

    for x in range(24, 31):
        ped = x in (24, 25, 29, 30)
        g[(x, 1, 42)] = ("fnaf1:escritorio_oficina", st("south", pieza=2 if ped else 0))
        g[(x, 1, 43)] = ("fnaf1:escritorio_oficina", st("south", pieza=3 if ped else 1))

    g[(24, 2, 42)] = ("fnaf1:pila_monitores", st("south", encendida=1))
    g[(24, 2, 43)] = ("fnaf1:teclado_mesa", st("south"))
    g[(25, 2, 42)] = ("fnaf1:papeles_mesa", st("south"))
    g[(28, 2, 42)] = ("fnaf1:cupcake", st("south"))
    g[(30, 2, 42)] = ("fnaf1:vaso_papeles", st("south"))

    g[(21, 4, 42)] = ("fnaf1:ducto_ventilacion", st("south"))
    g[(22, 3, 42)] = ("fnaf1:dibujos_pared", st("south", var=0))
    g[(23, 1, 42)] = ("fnaf1:basura_oficina", st("south"))
    g[(25, 3, 42)] = ("fnaf1:reloj_hora", st("south", hora=0))
    g[(25, 4, 42)] = ("fnaf1:cables_pared", st("south", tipo=0))
    g[(25, 5, 42)] = ("fnaf1:cables_pared", st("south", tipo=0))
    g[(27, 3, 42)] = ("fnaf1:poster_celebrate_grande", st("south"))
    g[(29, 3, 42)] = ("fnaf1:dibujos_pared", st("south", var=1))
    g[(30, 4, 42)] = ("fnaf1:dibujos_pared", st("south", var=3))
    g[(32, 4, 42)] = ("fnaf1:altavoz_pared", st("south"))
    g[(33, 3, 42)] = ("fnaf1:dibujos_ninos", st("south"))

    for (x, d) in ((20, "east"), (34, "west")):
        for z in (43, 44, 45):
            g[(x, 1, z)] = ("fnaf1:repisa_ventana", st(d))
            g[(x, 4, z)] = ("fnaf1:dintel_ventana", st(d))
        g[(x, 2, 46)] = ("fnaf1:boton_luz", st(d, activo=0))
        g[(x, 2, 47)] = ("fnaf1:boton_puerta", st(d, activo=0))
        g[(x, 3, 47)] = ("fnaf1:cables_pared", st(d, tipo=0))
        g[(x, 4, 47)] = ("fnaf1:cables_pared", st(d, tipo=1))
        g[(x, 4, 48)] = ("fnaf1:motor_puerta", st(d, pieza=0))
        g[(x, 4, 49)] = ("fnaf1:motor_puerta", st(d, pieza=1))

    g[(21, 1, 50)] = ("fnaf1:estante_oficina", st("north"))
    g[(22, 3, 50)] = ("fnaf1:tablero_corcho", st("north"))
    g[(23, 1, 50)] = ("fnaf1:archivador_oficina", st("north"))
    g[(25, 3, 50)] = ("fnaf1:poster_reglas", st("north"))
    g[(27, 2, 50)] = ("fnaf1:panel_energia", st("north", nivel=4))
    g[(27, 3, 50)] = ("fnaf1:cables_pared", st("north", tipo=1))
    g[(27, 4, 50)] = ("fnaf1:cables_pared", st("north", tipo=0))
    g[(27, 5, 50)] = ("fnaf1:cables_pared", st("north", tipo=0))
    g[(31, 2, 50)] = ("fnaf1:caja_electrica", st("north"))
    for y in (3, 4, 5):
        g[(31, y, 50)] = ("fnaf1:cables_pared", st("north", tipo=0))
    g[(32, 1, 50)] = ("fnaf1:cajas_pizza", st("north"))
    g[(33, 2, 50)] = ("fnaf1:extintor", st("north"))

    for x in range(20, 35):
        for z in (43, 47):
            cruce = 1 if x == 32 else (2 if x == 22 else 0)
            g[(x, 5, z)] = ("fnaf1:viga_techo", st("east", cruce=cruce))
    for z in range(42, 51):
        if z in (43, 47):
            continue
        g[(32, 5, z)] = ("fnaf1:tuberia_techo", st("north", tipo=1 if z == 45 else (2 if z == 48 else 0)))
        g[(22, 5, z)] = ("fnaf1:bandeja_cables", st("north"))
    g[(23, 5, 49)] = CABLES
    g[(30, 5, 45)] = CABLES

    g[(27, 5, 44)] = CHAIN
    g[(27, 4, 44)] = ("fnaf1:lampara_oficina", st(encendida=1))
    g[(27, 1, 46)] = ("fnaf1:silla_oficina", st("north"))

    add_light(27, 3, 44, dia=12, noche=11)
    add_light(23, 4, 46, dia=9, noche=6)
    add_light(31, 4, 46, dia=9, noche=6)
    add_light(21, 2, 46, dia=8, noche=6)
    add_light(33, 2, 46, dia=8, noche=6)
    add_light(27, 3, 49, dia=10, noche=8)
    add_light(22, 2, 49, dia=9, noche=7)
    add_light(32, 2, 49, dia=9, noche=7)


PUERTA_ENTRADA = (57.5, 1.0, 22.0, -90)   # entidad animada fnaf1:puerta_entrada (doble hoja vidrio/aluminio)
POSTES_EXTERIOR = [
    (63, 6, 1), (63, 6, 5), (63, 6, 32), (63, 6, 44),
    (80, 6, 8), (80, 6, 28), (80, 6, 42),
]
FAROLES_EXTERIOR = [
    (58, 7, 16), (58, 7, 27),            # flanqueando la marquesina principal
    (62, 5, 3), (62, 5, 12),             # ala derecha (flanqueando el letrero neón ARCADE)
    (60, 5, 16),                         # escalón sur del ala derecha
    (47, 5, 31),                         # fachada sur del vestíbulo (junto a PARTIES)
    (42, 4, 36),                         # puerta trasera de servicio (callejón)
]
# Pozos reales de luz nocturna (x, y, z, dia, noche) bajo postes, marquesina, toldo, vitrinas y tótem
LUCES_BLOQUE_EXTERIOR = [
    # Bajo los postes del estacionamiento (iluminan el asfalto de noche!)
    (64, 4, 1, 0, 15), (65, 2, 1, 0, 13),
    (64, 4, 5, 0, 15), (65, 2, 5, 0, 13),
    (64, 4, 32, 0, 15), (65, 2, 32, 0, 13),
    (64, 4, 44, 0, 15), (65, 2, 44, 0, 13),
    (79, 4, 8, 0, 15), (78, 2, 8, 0, 13),
    (79, 4, 28, 0, 15), (78, 2, 28, 0, 13),
    (79, 4, 42, 0, 15), (78, 2, 42, 0, 13),
    # Frente al logo gigante esculpido "FREDDY FAZBEAR'S PIZZA" (cuerpo inferior + cresta superior)
    (59, 7, 19, 0, 15), (59, 7, 22, 0, 15), (59, 7, 25, 0, 15),
    (59, 10, 21, 0, 14), (59, 10, 22, 0, 14),
    # Bajo el toldo a rayas iluminando la entrada doble, tapete y vidrieras
    (58, 3, 17, 0, 14), (58, 3, 21, 0, 15), (58, 3, 22, 0, 15), (58, 3, 26, 0, 14),
    (60, 2, 21, 0, 12), (60, 2, 22, 0, 12),
    (67, 3, 21, 0, 13), (67, 3, 22, 0, 13), (71, 4, 21, 0, 12), (71, 4, 32, 0, 12),
    # Frente al letrero vertical PIZZA
    (63, 5, 15, 0, 14),
    # Callejón de servicio (puerta STAFF + zona contenedores)
    (43, 3, 36, 0, 13), (47, 3, 43, 0, 12),
    # Brillo nocturno tenue de seguridad en el vestíbulo (visible a través de las vidrieras y la puerta!)
    (55, 3, 18, 0, 8), (55, 3, 22, 0, 8), (55, 3, 25, 0, 8),
    # Tótem del estacionamiento
    (79, 6, 19, 0, 14), (81, 6, 19, 0, 14),
]


def exterior(g, huella):
    """Rediseño integral v5 (Ronda 2) del exterior: fachada 1980s, marquesina luminosa, toldo a rayas,
    ventanas comerciales con neón, puerta doble animada, vitrinas despejadas, estacionamiento alineado,
    callejón de servicio con contenedores cercados, azotea comercial HVAC y tótem vial."""
    lx0, ly0, lz0, lx1, ly1, lz1 = LOTE
    vecinos8 = [(dx, dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1) if dx or dz]
    piel = {(x + dx, z + dz) for (x, z) in huella for dx, dz in vecinos8} - huella

    def lad_ext(x, y, z):
        r = azar("ext_lad", x, y, z)
        v = 0 if r < 0.70 else (1 if r < 0.83 else (2 if r < 0.92 else 3))
        return ("fnaf1:ladrillo_exterior", {"fnaf1:var": v})

    # Variación sutil de membrana de grava en la azotea (Y=8, fuera de la oficina Y=0..6)
    for (x, z) in huella:
        if g.get((x, 8, z), AIR)[0] == "fnaf1:techo_azotea":
            g[(x, 8, z)] = ("fnaf1:techo_azotea", {"fnaf1:var": 1 if azar("azotea", x, z) > 0.76 else 0})

    for (x, z) in piel:
        g[(x, 0, z)] = ("fnaf1:zocalo_exterior", {"fnaf1:var": 0})
        g[(x, 1, z)] = ("fnaf1:zocalo_exterior", {"fnaf1:var": 1})
        for y in range(2, 7):
            g[(x, y, z)] = lad_ext(x, y, z)
        g[(x, 7, z)] = ("fnaf1:cornisa_exterior", {"fnaf1:var": 2})  # franja retro ajedrezada Fazbear
        g[(x, 8, z)] = ("fnaf1:cornisa_exterior", {"fnaf1:var": 0})  # pretil de concreto acanalado
        g[(x, 9, z)] = ("fnaf1:cornisa_exterior", {"fnaf1:var": 1})  # remate metálico oscuro
    edificio = huella | piel

    # 1. Frontón arquitectónico escalonado sobre la entrada principal (X=57, Z=16..27)
    for z in range(16, 28):
        g[(57, 10, z)] = lad_ext(57, 10, z)
        g[(57, 11, z)] = ("fnaf1:cornisa_exterior", {"fnaf1:var": 1})
    for z in range(19, 25):
        g[(57, 11, z)] = ("fnaf1:cornisa_exterior", {"fnaf1:var": 0})
        g[(57, 12, z)] = ("fnaf1:cornisa_exterior", {"fnaf1:var": 1})
    for z in range(17, 27):
        g[(57, 7, z)] = lad_ext(57, 7, z)
        g[(57, 8, z)] = lad_ext(57, 8, z)
        g[(57, 9, z)] = lad_ext(57, 9, z)

    # 2. Acera de concreto con juntas + bordillo amarillo (cubre también transición X=57 hacia el patio de servicio!)
    for x in range(lx0, lx1 + 1):
        for z in range(lz0, lz1 + 1):
            if (x, z) in edificio:
                continue
            cerca = any((x + dx, z + dz) in edificio for dx in (-2, -1, 0, 1, 2) for dz in (-2, -1, 0, 1, 2))
            if cerca or (57 <= x <= 63 and 1 <= z <= 52):
                v = 1 if azar("acera", x, z) > 0.85 else 0
                if x == 63 and 2 <= z <= 48 and z not in (20, 21, 22, 23):
                    v = 2  # borde amarillo de seguridad frente al estacionamiento
                g[(x, 0, z)] = ("fnaf1:acera_ext", {"fnaf1:var": v})

    # 3. Patio de servicio (asfalto limpio con grietas y maleza ocasional) y Estacionamiento simétrico
    for x in range(42, 57):
        for z in range(33, 53):
            if (x, z) not in edificio and g[(x, 0, z)][0] != "fnaf1:acera_ext":
                r_s = azar("oil", x, z)
                v_s = 6 if r_s > 0.96 else (4 if r_s > 0.94 else 0)
                g[(x, 0, z)] = ("fnaf1:asfalto_ext", {"fnaf1:var": v_s})

    for x in range(64, 80):
        for z in range(2, 49):
            v = 0
            # Paso peatonal cebra CENTRADO EXACTO con la puerta doble (Z=21..22 -> eje 22.0!)
            if 64 <= x <= 69 and z in (21, 22):
                v = 3
            # Líneas finas blancas cada 4 bloques simétricas alrededor del acceso [20..24]
            elif (64 <= x <= 68 or 75 <= x <= 79) and z in (4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48):
                v = 1
            # Cajones accesibles azules simétricos flanqueando el paso peatonal ([16..20] y [24..28])
            elif x == 66 and z in (18, 26):
                v = 5
            elif (x in (64, 79) or z in (2, 48)) and azar("weed_lot", x, z) > 0.92:
                v = 6  # grietas con pastito pixel-art en bordes del lote!
            elif azar("oil_lot", x, z) > 0.985 and (64 <= x <= 68 or 75 <= x <= 79):
                v = 4
            g[(x, 0, z)] = ("fnaf1:asfalto_ext", {"fnaf1:var": v})

    # Bordillos perimetrales del estacionamiento + seto perimetral continuo y bien anclado en Z=1 y Z=49
    for z in range(1, 50):
        g[(80, 0, z)] = ("fnaf1:acera_ext", {"fnaf1:var": 0})
    for x in range(64, 81):
        g[(x, 0, 1)] = ("fnaf1:acera_ext", {"fnaf1:var": 0})
        g[(x, 0, 49)] = ("fnaf1:acera_ext", {"fnaf1:var": 0})
    for x in range(64, 80):
        if x not in (71, 72):  # pequeño hueco limpio en el eje del carril
            g[(x, 1, 1)] = ("fnaf1:jardinera_ext", {})
            g[(x, 1, 49)] = ("fnaf1:jardinera_ext", {})

    # Topes de concreto 3D de 2 bloques centrados EXACTAMENTE en cada cajón de 4 bloques (1 bloque libre a cada línea!)
    for z0 in (4, 8, 12, 16, 24, 28, 32, 36, 40, 44):
        for dz in (1, 2):
            g[(64, 1, z0 + dz)] = fx("fnaf1:tope_estacionamiento", "east")
            g[(79, 1, z0 + dz)] = fx("fnaf1:tope_estacionamiento", "west")

    # 4. Postes de iluminación comercial 1980s (despejados de letreros, vitrinas y banca!)
    for (px, py, pz) in POSTES_EXTERIOR:
        d = "west" if px >= 75 else "east"
        g[(px, 1, pz)] = fx("fnaf1:poste_luz", d, pieza=0, encendida=0)
        for y in range(2, py):
            g[(px, y, pz)] = fx("fnaf1:poste_luz", d, pieza=1, encendida=0)
        g[(px, py, pz)] = fx("fnaf1:poste_luz", d, pieza=2, encendida=0)

    # 5. Tótem / monumento vial icónico con MEDALLÓN FREDDY IA CORONANDO LA CIMA (X=80, Z=19..20, Y=1..8!)
    for z in (18, 19, 20, 21):
        g[(80, 1, z)] = ("fnaf1:zocalo_exterior", {"fnaf1:var": 1}) if z in (19, 20) else ("fnaf1:jardinera_ext", {})
    for z in (19, 20):
        g[(80, 2, z)] = ("fnaf1:ladrillo_exterior", {"fnaf1:var": 0})
        for y in (3, 4):
            g[(80, y, z)] = fx("fnaf1:poste_luz", "east", pieza=1, encendida=0)
    # Mirando al este: Z=20 es izquierda (piezas 0 y 2), Z=19 es derecha (piezas 1 y 3)
    g[(80, 6, 20)] = fx("fnaf1:totem_entrada", "east", pieza=0)
    g[(80, 6, 19)] = fx("fnaf1:totem_entrada", "east", pieza=1)
    g[(80, 5, 20)] = fx("fnaf1:totem_entrada", "east", pieza=2)
    g[(80, 5, 19)] = fx("fnaf1:totem_entrada", "east", pieza=3)
    # Cresta pixel-art de Freddy Fazbear (coherente con el logo de fachada) coronando el tótem vial (Y=7..8)
    g[(80, 8, 20)] = fx("fnaf1:medallon_freddy", "east", pieza=0, libre=1)
    g[(80, 8, 19)] = fx("fnaf1:medallon_freddy", "east", pieza=1, libre=1)
    g[(80, 7, 20)] = fx("fnaf1:medallon_freddy", "east", pieza=2, libre=1)
    g[(80, 7, 19)] = fx("fnaf1:medallon_freddy", "east", pieza=3, libre=1)

    # 6. Ventanas comerciales de fachada con mullions, neón OPEN / PIZZA y horarios (sin calcomanías de animatrónicos)
    ventana_mid = {16: 1, 17: 3, 18: 1, 19: 6, 24: 1, 25: 1, 26: 4, 27: 1}
    for z in VIDRIERAS_Z:
        for y in (1, 2, 3):
            g[(56, y, z)] = AIR
        g[(57, 1, z)] = fx("fnaf1:ventana_fachada", "east", var=0)
        g[(57, 2, z)] = fx("fnaf1:ventana_fachada", "east", var=ventana_mid[z])
        g[(57, 3, z)] = fx("fnaf1:ventana_fachada", "east", var=2)

    # 7. Puerta doble comercial animada (vano limpio + topes invisibles; la entidad se spawnea en main.js)
    for z in ENTRADA_Z:
        for y in (1, 2, 3):
            g[(56, y, z)] = AIR
        g[(57, 1, z)] = ("fnaf1:tope_entrada", {})
        g[(57, 2, z)] = ("fnaf1:tope_entrada", {})
        g[(57, 3, z)] = AIR
        g[(58, 1, z)] = fx("fnaf1:tapete_entrada", "east")

    # 8. Toldo comercial a rayas (X=58, Y=4) + PÓRTICO CUBIERTO CON COLUMNAS RETRO Y NEÓN (X=59, Z=20..23)!
    for z in range(16, 28):
        v = 2 if z in (16, 27) else (1 if z in (21, 22) else 0)
        g[(58, 4, z)] = fx("fnaf1:toldo_pizzeria", "east", var=v)
    for z in (20, 23):  # Columnas retro del pórtico flanqueando la puerta doble (cero estorbo al abrir 94°!)
        g[(59, 1, z)] = ("fnaf1:columna_portico", {"fnaf1:pieza": 0})
        g[(59, 2, z)] = ("fnaf1:columna_portico", {"fnaf1:pieza": 1})
        g[(59, 3, z)] = ("fnaf1:columna_portico", {"fnaf1:pieza": 2})
    for z in range(20, 24):  # Techo proyectado del pórtico con franja ajedrezada + doble tubo neón + plafón cálido
        g[(59, 4, z)] = fx("fnaf1:portico_techo", "east", var=1 if z in (20, 23) else 0)

    # 8b. Placa eslogan icónica "WHERE FANTASY & FUN COME TO LIFE!" AL FRENTE SOBRE EL PÓRTICO (X=59, Y=5, Z=20..23 -> 100% visible!)
    for col in range(4):
        g[(59, 5, 23 - col)] = fx("fnaf1:mural_fazbear", "east", col=col)

    # 9. Logo gigante esculpido en pixel art "FREDDY FAZBEAR'S PIZZA" (X=58, Y=6..11, Z=18..25)
    # Filas 0..1 (Y=11..10) solo ocupan las 4 columnas centrales (Z=23..20, cresta de Freddy) dejando las esquinas de ladrillo limpias!
    for fila in range(6):
        y = 11 - fila
        cols = range(2, 6) if fila <= 1 else range(8)
        for col in cols:
            z = 25 - col
            g[(58, y, z)] = fx(f"fnaf1:letrero_fachada_{fila}", "east", col=col)

    # 9b. Franja continua de TUBOS DE NEÓN TRICOLOR 1980s (Y=8 sobre toda la fachada y alas + tramo parpadeante!)
    for z in range(1, 15):
        g[(62, 8, z)] = fx("fnaf1:neon_franja", "east", var=1 if z in (8, 9) else 0)
    for x in (59, 60):
        g[(x, 8, 16)] = fx("fnaf1:neon_franja", "south", var=0)
    for z in (16, 17, 26, 27, 28, 29):
        g[(58, 8, z)] = fx("fnaf1:neon_franja", "east", var=0)
    for x in range(43, 57):
        g[(x, 8, 31)] = fx("fnaf1:neon_franja", "south", var=1 if x == 49 else 0)
    for z in range(31, 53):
        g[(42, 8, z)] = fx("fnaf1:neon_franja", "east", var=1 if z in (41, 42) else 0)

    # 9c. Letreros luminosos pixel-art de alas: "ARCADE" centrado en bahía derecha (Z=9..6, libre de postes!) y "PARTIES" (sur)!
    for col in range(4):
        g[(62, 5, 9 - col)] = fx("fnaf1:letrero_ala_neon", "east", tipo=0, col=col)    # ARCADE (Z=9..6, entre pilastras 5 y 10!)
        g[(51 + col, 5, 31)] = fx("fnaf1:letrero_ala_neon", "south", tipo=1, col=col)  # PARTIES (X=51..54)

    # 10. Pilastras 3D completas, vitrinas 100% despejadas, letrero vertical PIZZA libre y mobiliario ordenado
    def pilastra(x, z, d, y_hi=6):
        g[(x, 1, z)] = fx("fnaf1:pilastra_ladrillo", d, var=2)
        for y in range(2, y_hi):
            g[(x, y, z)] = fx("fnaf1:pilastra_ladrillo", d, var=0)
        g[(x, y_hi, z)] = fx("fnaf1:pilastra_ladrillo", d, var=1)

    # Frente principal esquina sur (sin vitrinas exteriores)
    pilastra(58, 29, "east", y_hi=6)
    g[(58, 1, 15)] = ("fnaf1:jardinera_ext", {})  # sin bajante en Z=15 para que el toldo cierre perfecto!

    # Ala derecha (X=61 -> accesorios en X=62): 4 pilastras COMPLETAS + blade PIZZA libre en Z=15 (sin vitrinas exteriores)
    for z in (1, 5, 10, 14):
        pilastra(62, z, "east", y_hi=6)
    g[(62, 4, 15)] = fx("fnaf1:letrero_blade_pizza", "east", pieza=0)
    g[(62, 5, 15)] = fx("fnaf1:letrero_blade_pizza", "east", pieza=1)
    g[(62, 6, 15)] = fx("fnaf1:letrero_blade_pizza", "east", pieza=2)
    # Jardineras bajas en el ala derecha
    for z in (2, 4, 6, 8, 9, 11, 13):
        g[(62, 1, z)] = ("fnaf1:jardinera_ext", {})

    # Muro sur del vestíbulo (Z=30 -> accesorios en Z=31, sin vitrinas exteriores)
    for x in (44, 50, 56):
        pilastra(x, 31, "south", y_hi=6)
    for x in (45, 46, 54, 55):
        g[(x, 1, 31)] = ("fnaf1:jardinera_ext", {})

    # Ala izquierda / callejón de servicio (X=41 -> accesorios en X=42):
    # pilastras, puerta acero 2 piezas (arriba STAFF ONLY + abajo manija y rodapié), bolardos y bahía de contenedores!
    for z in (33, 39, 45, 51):
        pilastra(42, z, "east", y_hi=6)
    g[(42, 1, 36)] = fx("fnaf1:servicio_pared", "east", var=4)   # hoja baja con rodapié y manija
    g[(42, 2, 36)] = fx("fnaf1:servicio_pared", "east", var=3)   # hoja alta con letrero único STAFF ONLY
    g[(43, 1, 35)] = fx("fnaf1:mobiliario_ext", "east", var=4)   # bolardo amarillo de seguridad
    g[(43, 1, 37)] = fx("fnaf1:mobiliario_ext", "east", var=4)
    g[(42, 2, 42)] = fx("fnaf1:servicio_pared", "east", var=0)   # medidor eléctrico
    for y in (3, 4, 5, 6):
        g[(42, y, 42)] = fx("fnaf1:servicio_pared", "east", var=2)
    g[(42, 4, 48)] = fx("fnaf1:servicio_pared", "east", var=1)
    g[(42, 4, 34)] = fx("fnaf1:servicio_pared", "east", var=1)
    for y in range(1, 8):
        g[(42, y, 52)] = fx("fnaf1:servicio_pared", "east", var=2)  # bajante pluvial en esquina trasera

    # Bahía cercada de contenedores comerciales (visible en callejón de servicio X=45..49, Z=42..45!)
    for x in range(45, 50):
        g[(x, 1, 45)] = lad_ext(x, 1, 45)
        g[(x, 2, 45)] = ("fnaf1:zocalo_exterior", {"fnaf1:var": 1})
    for z in (43, 44):
        for x in (45, 49):
            g[(x, 1, z)] = lad_ext(x, 1, z)
            g[(x, 2, z)] = ("fnaf1:zocalo_exterior", {"fnaf1:var": 1})
    g[(46, 1, 44)] = fx("fnaf1:contenedor_ext", "north", var=0)
    g[(48, 1, 44)] = fx("fnaf1:contenedor_ext", "north", var=1)  # tapa semiabierta con bolsas
    g[(47, 1, 44)] = fx("fnaf1:contenedor_ext", "north", var=2)  # bolsas y cajas de pizza apiladas
    g[(46, 1, 43)] = fx("fnaf1:contenedor_ext", "east", var=2)
    g[(45, 1, 42)] = fx("fnaf1:mobiliario_ext", "north", var=4)  # bolardos amarillos protegiendo la bahía
    g[(49, 1, 42)] = fx("fnaf1:mobiliario_ext", "north", var=4)

    # Faroles de pared cuello de ganso en toda la fachada y callejón
    for (fx_, fy_, fz_) in FAROLES_EXTERIOR:
        d = "south" if fz_ in (16, 31) and fx_ in (60, 53, 47) else "east"
        g[(fx_, fy_, fz_)] = fx("fnaf1:farol_pared", d, encendida=1)

    # Mobiliario de banqueta frontal LIMPIO y bien espaciado + Teléfono público 1987!
    g[(60, 1, 30)] = fx("fnaf1:mobiliario_ext", "east", var=3)    # banca exterior (2 bloques con frente libre!)
    g[(60, 1, 31)] = fx("fnaf1:mobiliario_ext", "east", var=3)
    g[(60, 1, 16)] = fx("fnaf1:mobiliario_ext", "south", var=0)   # basurero Fazbear junto al muro escalón
    g[(59, 1, 16)] = fx("fnaf1:mobiliario_ext", "south", var=2)   # caja de periódico al lado del basurero
    g[(61, 1, 16)] = fx("fnaf1:telefono_publico", "south")        # teléfono público clásico de 1987!
    g[(63, 1, 2)]  = fx("fnaf1:mobiliario_ext", "east", var=1)    # hidrante rojo en esquina norte (cero coches!)
    g[(63, 1, 48)] = fx("fnaf1:mobiliario_ext", "east", var=1)    # hidrante rojo en esquina sur

    # 10b. Enredaderas / hiedra pixel-art trepando esquinas desgastadas (sabor FNAF 1980s sin tapar carteles!)
    for (vx, vz, vd, ys) in (
        (62, 0, "east", (2, 3, 4, 5, 6)),
        (42, 31, "east", (2, 3, 4, 5, 6)),
        (42, 32, "east", (4, 5, 6)),
        (42, 49, "east", (1, 2, 3, 4, 5)),
        (42, 50, "east", (3, 4, 5)),
        (58, 30, "east", (4, 5, 6)),
        (43, 31, "south", (1, 2, 3, 4, 5)),
    ):
        for y in ys:
            v = 0 if y == max(ys) else (2 if y == min(ys) and y <= 2 else 1)
            if g.get((vx, y, vz), AIR)[0] == "minecraft:air":
                g[(vx, y, vz)] = fx("fnaf1:enredadera_ext", vd, var=v)

    # 10c. Cerca de malla ciclónica cerrando el callejón de servicio (Z=53, X=42..56) con letreros FAZBEAR PRIVATE!
    for x in range(42, 57):
        g[(x, 1, 53)] = fx("fnaf1:cerca_malla", "south", var=1 if x == 56 else 0)
        g[(x, 2, 53)] = fx("fnaf1:cerca_malla", "south", var=2 if x in (46, 52) else (1 if x == 56 else 0))

    # 10d. DOS AUTOS SEDÁN OCHENTEROS 3D EN PIXEL-ART estacionados en sus cajones!
    # En Bedrock mirando al oeste ('west'), lado izquierdo (pieza 0,2,4) va al Norte (z0) y derecho (1,3,5) al Sur (z0+1)!
    def poner_auto(x_frente, z_norte, color):
        # 3 de largo (x_frente=cofre, +1=cabina, +2=cajuela) x 2 de ancho (z_norte, z_norte+1)
        g[(x_frente,     1, z_norte)]     = fx("fnaf1:auto_retro", "west", color=color, pieza=0)
        g[(x_frente,     1, z_norte + 1)] = fx("fnaf1:auto_retro", "west", color=color, pieza=1)
        g[(x_frente + 1, 1, z_norte)]     = fx("fnaf1:auto_retro", "west", color=color, pieza=2)
        g[(x_frente + 1, 1, z_norte + 1)] = fx("fnaf1:auto_retro", "west", color=color, pieza=3)
        g[(x_frente + 2, 1, z_norte)]     = fx("fnaf1:auto_retro", "west", color=color, pieza=4)
        g[(x_frente + 2, 1, z_norte + 1)] = fx("fnaf1:auto_retro", "west", color=color, pieza=5)

    # Estacionados limpiamente en X=66..68 (1 bloque detrás del tope de concreto en X=64 -> CERO colisión con el tope!)
    poner_auto(66, 29, color=0)   # Sedán azul del guardia nocturno (cajón [28..32]!)
    poner_auto(66, 9,  color=1)   # Sedán morado clásico FNAF easter egg (cajón [8..12]!)

    # Pilastras traseras (fachada norte Z=-1 y sur Z=54) para acabado 360°
    for x in range(8, 59, 6):
        if (x, 0) in piel:
            pilastra(x, -1, "north", y_hi=6)
    for x in (16, 22, 28, 34, 39):
        if (x, 53) in piel:
            pilastra(x, 54, "south", y_hi=6)
    g[(27, 4, 54)] = fx("fnaf1:servicio_pared", "south", var=1)

    # 11. Equipos HVAC industriales, ductos galvanizados, extractores de cocina y escotilla en azotea (Y=9)
    # Clúster 1: Comedor (bloque 2x2 HVAC + ductos)
    for ax in (21, 22):
        for az in (16, 17):
            g[(ax, 9, az)] = fx("fnaf1:unidad_ac", "east", var=0)
    for dx in (23, 24, 25):
        g[(dx, 9, 16)] = fx("fnaf1:unidad_ac", "east", var=1)
    for dz in (18, 19, 20):
        g[(22, 9, dz)] = fx("fnaf1:unidad_ac", "north", var=1)
    # Clúster 2: Cocina (extractores hongo + ducto + escotilla de acceso)
    for (ax, az) in ((25, 34), (27, 34), (29, 34)):
        g[(ax, 9, az)] = fx("fnaf1:unidad_ac", "east", var=2)
    for dx in (26, 28):
        g[(dx, 9, 34)] = fx("fnaf1:unidad_ac", "east", var=1)
    g[(32, 9, 36)] = fx("fnaf1:unidad_ac", "north", var=3)  # escotilla de techo
    # Clúster 3: Vestíbulo / Baños (unidad 2x2 HVAC + ducto largo)
    for ax in (47, 48):
        for az in (19, 20):
            g[(ax, 9, az)] = fx("fnaf1:unidad_ac", "east", var=0)
    for dx in (49, 50, 51):
        g[(dx, 9, 19)] = fx("fnaf1:unidad_ac", "east", var=1)
    g[(52, 9, 8)] = fx("fnaf1:unidad_ac", "east", var=2)    # extractor de baños


# ── EXPORTAR .mcstructure ──────────────────────────────────────────────────────────────────────────────
class NBTWriter:
    def __init__(self):
        self.buf = bytearray()

    def byte(self, v):
        self.buf.extend(struct.pack("<b", v))

    def int(self, v):
        self.buf.extend(struct.pack("<i", v))

    def string(self, s):
        b = s.encode("utf-8")
        self.buf.extend(struct.pack("<H", len(b)))
        self.buf.extend(b)

    def tag_header(self, t, name):
        self.byte(t)
        self.string(name)

    def write_value(self, t, val):
        if t == 1:
            self.byte(val)
        elif t == 3:
            self.int(val)
        elif t == 8:
            self.string(val)
        elif t == 9:
            et, items = val
            self.byte(et)
            self.int(len(items))
            for it in items:
                self.write_value(et, it)
        elif t == 10:
            for k, (kt, kv) in val.items():
                self.tag_header(kt, k)
                self.write_value(kt, kv)
            self.byte(0)
        else:
            raise ValueError(t)


def state_nbt(v):
    if isinstance(v, bool):
        return (1, 1 if v else 0)
    if isinstance(v, int):
        return (3, v)
    if isinstance(v, str):
        return (8, v)
    raise ValueError(v)


def write_mcstructure(path, grid, x0, y0, z0, sx, sy, sz):
    pal_map, pal_list = {}, []
    l0, l1 = [], []
    for x in range(sx):
        for y in range(sy):
            for z in range(sz):
                spec = grid.get((x0 + x, y0 + y, z0 + z), AIR)
                key = (spec[0], tuple(sorted(spec[1].items())))
                if key not in pal_map:
                    pal_map[key] = len(pal_list)
                    pal_list.append(spec)
                l0.append(pal_map[key])
                l1.append(-1)
    nbt_pal = [{"name": (8, nm), "states": (10, {k: state_nbt(v) for k, v in st.items()}),
                "version": (3, BLOCK_VERSION)} for nm, st in pal_list]
    root = {
        "format_version": (3, 1),
        "size": (9, (3, [sx, sy, sz])),
        "structure": (10, {
            "block_indices": (9, (9, [(3, l0), (3, l1)])),
            "entities": (9, (10, [])),
            "palette": (10, {"default": (10, {"block_palette": (9, (10, nbt_pal)),
                                              "block_position_data": (10, {})})}),
        }),
        "structure_world_origin": (9, (3, [0, 0, 0])),
    }
    w = NBTWriter()
    w.tag_header(10, "")
    w.write_value(10, root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(bytes(w.buf))
    return len(w.buf), len(pal_list)


def exportar(g):
    lx0, ly0, lz0, lx1, ly1, lz1 = LOTE
    sy, sz = ly1 - ly0 + 1, lz1 - lz0 + 1
    for ident, archivo, x0, x1 in PIEZAS:
        sx = x1 - x0 + 1
        assert sx <= 64 and sz <= 64, (ident, sx, sz)
        ruta = os.path.join(BP, "structures", "fnaf1", archivo + ".mcstructure")
        nbytes, npal = write_mcstructure(ruta, g, x0, ly0, lz0, sx, sy, sz)
        print(f"OK: {ruta} ({nbytes} bytes, {sx}x{sy}x{sz}, {npal} bloques distintos)")


# ── VERIFICACIÓN ───────────────────────────────────────────────────────────────────────────────────────
_BLOQUES = None


def _bloques_fnaf():
    global _BLOQUES
    if _BLOQUES is None:
        _BLOQUES = {}
        d = os.path.join(BP, "blocks")
        for f in os.listdir(d):
            if f.endswith(".json"):
                b = json.load(open(os.path.join(d, f), encoding="utf-8"))["minecraft:block"]
                _BLOQUES[b["description"]["identifier"]] = b["components"]
    return _BLOQUES


def forma_solida(spec):
    """(y_min, y_max) dentro de la celda si estorba a un cuerpo; None si se atraviesa."""
    ident, st = spec
    if ident == "minecraft:air" or ident.startswith("minecraft:light_block") or ident.endswith("_carpet"):
        return None
    if ident.startswith("fnaf1:"):
        comps = _bloques_fnaf().get(ident, {})
        col = comps.get("minecraft:collision_box", True)
        if col is False or ident == "fnaf1:velo_oscuridad":
            return None
        if isinstance(col, dict):
            y0 = col.get("origin", [0, 0, 0])[1] / 16.0
            return (y0, y0 + col.get("size", [16, 16, 16])[1] / 16.0)
        return (0.0, 1.0)
    if ident.endswith("_slab"):
        return (0.5, 1.0) if st.get("minecraft:vertical_half") == "top" else (0.0, 0.5)
    return (0.0, 1.0)


def choca(g, x, y, z, radio=0.62, alto=3.4, pies=0.5):
    """Celdas que tocan el cuerpo de un animatrónico parado en (x, y, z). Ignora escalones de hasta `pies`."""
    golpes = []
    for cx in range(math.floor(x - radio), math.floor(x + radio) + 1):
        for cz in range(math.floor(z - radio), math.floor(z + radio) + 1):
            for cy in range(math.floor(y), math.floor(y + alto) + 1):
                f = forma_solida(g.get((cx, cy, cz), AIR))
                if not f:
                    continue
                lo, hi = cy + f[0], cy + f[1]
                if hi <= y + pies or lo >= y + alto:
                    continue
                golpes.append(((cx, cy, cz), g[(cx, cy, cz)][0]))
    return golpes


def verificar(g):
    errores = []
    for n, (x, y, z, extra) in NODOS.items():
        for celda, ident in choca(g, x, y, z):
            errores.append(f"nodo {n} choca con {ident} en {celda}")
        debajo = forma_solida(g.get((math.floor(x), math.floor(y - 0.01), math.floor(z)), AIR))
        if not debajo:
            errores.append(f"nodo {n} flota (no hay piso debajo)")
    for a, b in ARISTAS:
        (xa, ya, za, _), (xb, yb, zb, _) = NODOS[a], NODOS[b]
        pasos = max(2, int(math.hypot(xb - xa, zb - za) / 0.2))
        vistos = set()
        for i in range(pasos + 1):
            t = i / pasos
            for celda, ident in choca(g, xa + (xb - xa) * t, ya + (yb - ya) * t, za + (zb - za) * t):
                if celda not in vistos:
                    vistos.add(celda)
                    errores.append(f"recorrido {a}->{b} choca con {ident} en {celda}")
    for i, (cid, nombre, pos, obj, pan) in enumerate(CAMARAS):
        celda = tuple(math.floor(v) for v in pos)
        if g.get(celda, AIR)[0] != "minecraft:air":
            errores.append(f"{cid}: el punto de vista está dentro de {g[celda][0]}")
        if obj is None:
            continue
        if g.get(bloque_camara(pos), AIR)[0] != "fnaf1:camara_techo":
            errores.append(f"{cid}: falta el modelo de cámara en {bloque_camara(pos)}")
        d = math.dist(pos, obj)
        for k in range(1, int(d / 0.1)):
            t = k * 0.1 / d
            p = tuple(pos[j] + (obj[j] - pos[j]) * t for j in range(3))
            c = tuple(math.floor(v) for v in p)
            spec = g.get(c, AIR)
            if spec[0].startswith("fnaf1:") and forma_solida(spec) is None:
                continue
            f = forma_solida(spec)
            if f and c[1] + f[0] <= p[1] <= c[1] + f[1] and spec[0] not in ("minecraft:glass_pane",):
                errores.append(f"{cid}: algo tapa la vista hacia su zona: {spec[0]} en {c}")
                break
        for n, (x, y, z, extra) in NODOS.items():
            if extra.get("camIdx") == i and not extra.get("windowSide") and not extra.get("doorSide"):
                if math.dist((x, z), (pos[0], pos[2])) < 3.0:
                    errores.append(f"{cid}: el nodo {n} queda demasiado pegado a la cámara")
    for i, puntos in enumerate(LUZ_POR_CAMARA):
        for p in puntos:
            if g.get(p, AIR)[0] != "minecraft:air":
                errores.append(f"linterna de {CAMARAS[i][0]} sobre bloque ocupado {p}: {g[p][0]}")
    for clave in ("posterCam2B", "posterCam4A", "posterCam4B"):
        if "poster" not in g.get(EGGS[clave], AIR)[0]:
            errores.append(f"easter egg {clave}: no hay póster en {EGGS[clave]}")
    for p in EGGS["cabezasCam5"]:
        if g.get(p, AIR)[0] != "fnaf1:cabeza_repuesto":
            errores.append(f"easter egg cabezasCam5: no hay cabeza en {p}")
    if g.get(EGGS["luzBackstage"], AIR)[0] != "minecraft:air":
        errores.append("luzBackstage no está en una celda de aire")
    for p in ((17, 2, 44), (17, 3, 45), (17, 2, 48), (17, 3, 49), (37, 2, 44), (37, 3, 45), (37, 2, 48), (37, 3, 49)):
        if g.get(p, AIR)[0] != "minecraft:air":
            errores.append(f"luz de pasillo de la oficina ocupada en {p}")
    return errores


# ── ESCRITURA DE LOS SCRIPTS ───────────────────────────────────────────────────────────────────────────
def num(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    s = f"{v:.2f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def xyz(p, enteros=False):
    if enteros:
        return f"{{ x: {p[0]}, y: {p[1]}, z: {p[2]} }}"
    return f"{{ x: {num(float(p[0]))}, y: {num(float(p[1]))}, z: {num(float(p[2]))} }}"


def _fin_valor(src, i):
    """Índice justo después del valor JS que empieza en src[i] ('{' o '[' balanceados, o hasta la coma)."""
    if src[i] not in "{[":
        j = src.index(",", i)
        return j
    prof = 0
    j = i
    while j < len(src):
        c = src[j]
        if c == "/" and src[j:j + 2] == "//":
            j = src.index("\n", j)
            continue
        if c in "\"'":
            k = j + 1
            while src[k] != c:
                k += 2 if src[k] == "\\" else 1
            j = k + 1
            continue
        if c in "{[":
            prof += 1
        elif c in "}]":
            prof -= 1
            if prof == 0:
                return j + 1
        j += 1
    raise ValueError("valor sin cerrar")


def poner_clave(src, clave, valor):
    m = re.search(rf"\n  {re.escape(clave)}:\s*", src)
    if not m:
        fin = src.rindex("};")
        return src[:fin] + f"  {clave}: {valor},\n" + src[fin:]
    i = m.end()
    j = _fin_valor(src, i)
    if src[j] == ",":
        j += 1
    return src[:m.start()] + f"\n  {clave}: {valor}," + src[j:]


def escribir_mapa(luces_oficina_previas):
    ruta = os.path.join(SCRIPTS, "mapa_coords.js")
    src = open(ruta, encoding="utf-8").read()
    lx0, ly0, lz0, lx1, ly1, lz1 = LOTE
    src = re.sub(r"^// Coordenadas relativas.*$",
                 "// Coordenadas relativas de la Pizzería v5 (plano propio + exterior). Las claves de plano las escribe "
                 "tools/fnaf1_estructura_v5.py", src, count=1, flags=re.M)
    src = poner_clave(src, "size", f"{{ x: {lx1 - lx0 + 1}, y: {ly1 - ly0 + 1}, z: {lz1 - lz0 + 1} }}")
    src = poner_clave(src, "lote", f"{{ x0: {lx0}, y0: {ly0}, z0: {lz0}, x1: {lx1}, y1: {ly1}, z1: {lz1} }}")
    piezas = ", ".join(f'{{ id: "{ident}", dx: {x0}, dy: {ly0}, dz: {lz0} }}' for ident, _, x0, _ in PIEZAS)
    src = poner_clave(src, "estructuras", f"[{piezas}]")
    x, y, z, d = CORTINA_PIRATE
    src = poner_clave(src, "cortinaPirate", f"{{ x: {num(x)}, y: {num(y)}, z: {num(z)}, dir: {d} }}")
    src = poner_clave(src, "cartelPirate", xyz(CARTEL_PIRATE, True))
    lineas = ["["]
    for x, y, z, dia, noche, lampara in LUCES:
        extra = ", lampara: 1" if lampara else ""
        lineas.append(f"    {{ x: {x}, y: {y}, z: {z}, dia: {dia}, noche: {noche}{extra} }},")
    lineas.append("    // Oficina del Guardia (sin cambios)")
    for l in luces_oficina_previas:
        lineas.append(f"    {{ x: {l['x']}, y: {l['y']}, z: {l['z']}, dia: {l['dia']}, noche: {l['noche']} }},")
    lineas.append("  ]")
    src = poner_clave(src, "lucesAmbiente", "\n".join(lineas))
    lineas = ["["]
    for cid, nombre, pos, obj, pan in CAMARAS:
        if obj is None:
            lineas.append(f'    {{ id: "{cid}", nombre: "{nombre}", audioOnly: true, pos: {xyz(pos)}, '
                          f'yaw: 0, pitch: 85, pan: 0 }},')
            continue
        yaw, pitch = yaw_pitch(pos, obj)
        lineas.append(f'    {{ id: "{cid}", nombre: "{nombre}", pos: {xyz(pos)}, yaw: {round(yaw, 1)}, '
                      f'pitch: {round(pitch, 1)}, pan: {pan} }},')
    lineas.append("  ]")
    src = poner_clave(src, "camaras", "\n".join(lineas))
    e = EGGS
    eggs = ("{\n"
            f"    posterCam2B: {xyz(e['posterCam2B'], True)},\n"
            f"    posterCam4A: {xyz(e['posterCam4A'], True)},\n"
            f"    posterCam4B: {xyz(e['posterCam4B'], True)},\n"
            f"    cabezasCam5: [{', '.join(xyz(p, True) for p in e['cabezasCam5'])}],\n"
            f"    luzBackstage: {xyz(e['luzBackstage'], True)},\n"
            f"    gameOver: {{ inicio: {xyz(e['gameOver']['inicio'])}, final: {xyz(e['gameOver']['final'])}, "
            f"objetivo: {xyz(e['gameOver']['objetivo'])} }},\n"
            f"    vhsPasilloEste: {{ p0: {xyz(e['vhsPasilloEste']['p0'])}, p1: {xyz(e['vhsPasilloEste']['p1'])} }},\n"
            "  }")
    src = poner_clave(src, "eggs", eggs)
    puertas = ", ".join(f"{{ x: {num(x)}, y: {num(y)}, z: {num(z)}, yaw: 0, dir: 0 }}" for x, y, z in PUERTAS_CUBICULO)
    src = poner_clave(src, "puertasCubiculo", f"[{puertas}]")
    prenden = ", ".join(xyz(c, True) for c in escenario_v5()[1])
    src = poner_clave(src, "lucesEscenario", f"[{prenden}]")
    pe_x, pe_y, pe_z, pe_yaw = PUERTA_ENTRADA
    src = poner_clave(src, "puertaEntrada", f"{{ x: {num(pe_x)}, y: {num(pe_y)}, z: {num(pe_z)}, yaw: {pe_yaw} }}")
    lx_postes = ", ".join(xyz(p, True) for p in POSTES_EXTERIOR)
    lx_faroles = ", ".join(xyz(p, True) for p in FAROLES_EXTERIOR)
    lx_bloques = ", ".join(f"{{ x: {x}, y: {y}, z: {z}, dia: {d}, noche: {n} }}" for x, y, z, d, n in LUCES_BLOQUE_EXTERIOR)
    src = poner_clave(src, "lucesExterior",
                      f"{{\n    postes: [{lx_postes}],\n    faroles: [{lx_faroles}],\n    bloques: [{lx_bloques}],\n  }}")
    ef = ("{\n"
          f"    particulas: [{', '.join(xyz(p) for p in EFECTOS_DIA['particulas'])}],\n"
          f"    destellos: [{', '.join(xyz(p) for p in EFECTOS_DIA['destellos'])}],\n"
          "  }")
    src = poner_clave(src, "efectosDia", ef)
    open(ruta, "w", encoding="utf-8").write(src)
    print("OK:", ruta)


def luces_oficina_actuales():
    """Las luces de la oficina ya afinadas en mapa_coords.js (se conservan tal cual)."""
    src = open(os.path.join(SCRIPTS, "mapa_coords.js"), encoding="utf-8").read()
    out = []
    for m in re.finditer(r"\{ x: (\d+), y: (\d+), z: (\d+), dia: (\d+), noche: (\d+) \}", src):
        x, y, z, dia, noche = (int(v) for v in m.groups())
        if OFICINA[0] <= x <= OFICINA[2] and OFICINA[1] <= z <= OFICINA[3]:
            out.append(dict(x=x, y=y, z=z, dia=dia, noche=noche))
    if not out:
        raise SystemExit("No encontré las luces de la oficina en mapa_coords.js")
    return out


def escribir_nodos():
    ruta = os.path.join(SCRIPTS, "animatronicos_ia.js")
    src = open(ruta, encoding="utf-8").read()
    ini = src.index("export const NODOS = {")
    fin = src.index("const ADY = {};")
    lineas = ["export const NODOS = {"]
    for n, (x, y, z, extra) in NODOS.items():
        partes = [f"x: {num(x)}", f"y: {num(y)}", f"z: {num(z)}"]
        for k, v in extra.items():
            partes.append(f'{k}: "{v}"' if isinstance(v, str) else f"{k}: {num(v)}")
        lineas.append(f"  {n + ':':17s} {{ {', '.join(partes)} }},")
    lineas.append("};")
    lineas.append("")
    lineas.append("const ARISTAS = [")
    for a, b in ARISTAS:
        lineas.append(f'  ["{a}", "{b}"],')
    lineas.append("];")
    lineas.append("")
    lineas.append("")
    src = src[:ini] + "\n".join(lineas) + src[fin:]
    src = re.sub(r"^// Grafo exacto de nodos caminables.*$",
                 "// Grafo de nodos caminables de la pizzería v5 (lo escribe tools/fnaf1_estructura_v5.py)",
                 src, count=1, flags=re.M)
    open(ruta, "w", encoding="utf-8").write(src)
    print("OK:", ruta)


def escribir_luz_camaras():
    ruta = os.path.join(SCRIPTS, "main.js")
    src = open(ruta, encoding="utf-8").read()
    ini = src.index("const LUZ_POR_CAMARA = [")
    fin = src.index("];", ini) + 2
    lineas = ["const LUZ_POR_CAMARA = ["]
    for (cid, nombre, *_), puntos in zip(CAMARAS, LUZ_POR_CAMARA):
        cuerpo = ", ".join(xyz(p, True) for p in puntos)
        lineas.append(f"  [{cuerpo}],{' ' * max(1, 60 - len(cuerpo))}// {cid} {nombre}")
    lineas.append("]")
    src = src[:ini] + "\n".join(lineas) + ";" + src[fin:]
    open(ruta, "w", encoding="utf-8").write(src)
    print("OK:", ruta)


def main():
    g, _ = construir_grid()
    errores = verificar(g)
    import fnaf1_auditor_luz as AUDITOR_LUZ                  # luz de día bonita y la de noche intacta
    errores += AUDITOR_LUZ.auditar_plano(g, sys.modules[__name__])[0]
    for e in errores:
        print("ERR:", e)
    if errores:
        raise SystemExit(f"{len(errores)} problemas en el plano: no se escribió nada.")
    if "--solo-verificar" in sys.argv:
        print("Plano verificado: 0 problemas.")
        return
    previas = luces_oficina_actuales()
    exportar(g)
    escribir_mapa(previas)
    escribir_nodos()
    escribir_luz_camaras()
    print(f"Plano v5 listo: {len(NODOS)} nodos, {len(ARISTAS)} aristas, {len(CAMARAS)} cámaras, 0 problemas.")


if __name__ == "__main__":
    main()
