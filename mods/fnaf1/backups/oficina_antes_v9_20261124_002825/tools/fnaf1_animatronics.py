"""
Generador de los 4 Animatrónicos Oficiales de FNAF 1 (Freddy, Bonnie, Chica, Foxy):
  - Texturas pixel-art detalladas 64x64 con articulaciones de endoesqueleto metálico,
    ojos tenebrosos en cuencas oscuras, accesorios icónicos (sombrero/micrófono, guitarra,
    babero "LET'S EAT!!!" + cupcake, parche + garfio pirata + piernas metálicas expuestas).
  - Modelos 3D multi-hueso articulados (`root -> orient -> pelvis -> torso -> neck -> head_aim -> head -> jaw/ear_l/ear_r`,
    `arm_l -> forearm_l`, `arm_r -> forearm_r`, `leg_l -> shin_l`, `leg_r -> shin_r`) de ~2.25 bloques de altura!
  - Animaciones robóticas pulidas (NO NPC):
      estado 0: Actuación mecánica en Show Stage (o escondido en Pirate Cove)
      estado 1: Caminata robótica pesada con golpe de talón, rodillas rígidas, balanceo hidráulico y vibración de mandíbula
      estado 2: Corrida agresiva mecánica de Foxy (inclinado hacia adelante con garfio al frente)
      estado 3: Pose mirando fijamente a cámara (cabeza inclinada, espasmos de servo ocasionales)
      estado 4: Acechando en ventana / puerta de oficina
      estado 5: Jumpscare violento animado (mandíbula abierta, cabeza y brazos sacudiéndose)
  - Propiedades sincronizadas: `fnaf1:estado` (0..5), `fnaf1:yaw` (-180..180), `fnaf1:head_yaw`, `fnaf1:head_pitch`.
"""

import os
import json
import random
from PIL import Image, ImageDraw

BASE = r"c:\Users\PC\Downloads\royerdos"
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")
TEX_E = os.path.join(RP, "textures", "fnaf1", "entity")


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(round(v))))


def add_noise(img, amount=6, seed=11):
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


def box_uv(u, v, uw, vh):
    return {
        "north": {"uv": [u, v], "uv_size": [uw, vh]},
        "south": {"uv": [u, v], "uv_size": [uw, vh]},
        "east":  {"uv": [u, v], "uv_size": [uw, vh]},
        "west":  {"uv": [u, v], "uv_size": [uw, vh]},
        "up":    {"uv": [u, v], "uv_size": [uw, vh]},
        "down":  {"uv": [u, v], "uv_size": [uw, vh]},
    }


# ─────────────────────────────────────────────────────────────
# 1. TEXTURAS 64x64 DETALLADAS (ATLAS UNIFICADO PARA LOS 4)
#    Mapa de zonas 64x64:
#      (0..15,  0..15)  -> Cara superior (ojos hundidos oscuros, cejas, frente)
#      (16..31, 0..15)  -> Cabeza lados/atrás/pelaje principal
#      (32..47, 0..15)  -> Hocico/pico + nariz + dientes
#      (48..63, 0..15)  -> Mandíbula inferior + interior oscuro + dientes
#      (0..15,  16..31) -> Torso frente (panza / babero LET'S EAT / rasgado Foxy + moño)
#      (16..31, 16..31) -> Torso espalda/lados + brazos/piernas blindaje
#      (32..47, 16..31) -> Endoesqueleto metálico oscuro (articulaciones, cuello, rodillas)
#      (48..63, 16..31) -> Orejas (exterior + interior)
#      (0..31,  32..47) -> Accesorio A (sombrero Freddy / guitarra Bonnie / cupcake Chica / garfio Foxy)
#      (32..63, 32..47) -> Accesorio B (micrófono / pantalones Foxy / parche / pies)
# ─────────────────────────────────────────────────────────────
def build_animatronic_textures():
    os.makedirs(TEX_E, exist_ok=True)

    specs = [
        {
            "id": "freddy", "seed": 501,
            "fur": (118, 68, 32, 255), "fur_dk": (84, 46, 20, 255),
            "belly": (158, 108, 64, 255), "snout": (152, 102, 58, 255),
            "eye_iris": (78, 162, 232, 255), "bowtie": (22, 22, 26, 255),
            "acc_a": (20, 20, 24, 255), "acc_b": (172, 178, 188, 255),
        },
        {
            "id": "bonnie", "seed": 502,
            "fur": (84, 72, 146, 255), "fur_dk": (56, 46, 108, 255),
            "belly": (132, 122, 184, 255), "snout": (126, 116, 178, 255),
            "eye_iris": (196, 52, 92, 255), "bowtie": (184, 28, 34, 255),
            "acc_a": (176, 26, 36, 255), "acc_b": (224, 220, 212, 255),
        },
        {
            "id": "chica", "seed": 503,
            "fur": (204, 166, 36, 255), "fur_dk": (162, 124, 22, 255),
            "belly": (224, 220, 210, 255), "snout": (218, 118, 24, 255),
            "eye_iris": (172, 68, 188, 255), "bowtie": (224, 220, 210, 255),
            "acc_a": (214, 76, 134, 255), "acc_b": (216, 116, 24, 255),
        },
        {
            "id": "foxy", "seed": 504,
            "fur": (152, 46, 34, 255), "fur_dk": (108, 28, 20, 255),
            "belly": (184, 112, 82, 255), "snout": (176, 86, 62, 255),
            "eye_iris": (236, 196, 48, 255), "bowtie": (72, 46, 28, 255),
            "acc_a": (186, 192, 202, 255), "acc_b": (88, 56, 32, 255),
        },
    ]

    for sp in specs:
        img = Image.new("RGBA", (64, 64), sp["fur"])
        d = ImageDraw.Draw(img)
        cid = sp["id"]

        # 1) CARA SUPERIOR (0..15, 0..15)
        d.rectangle([0, 0, 15, 15], fill=sp["fur"])
        # Cejas gruesas / expresión tenebrosa
        d.rectangle([2, 3, 6, 4], fill=(24, 18, 18, 255))
        d.rectangle([9, 3, 13, 4], fill=(24, 18, 18, 255))
        # Cuencas de ojos huecas negras (2..6, 5..10) y (9..13, 5..10)
        d.rectangle([2, 5, 6, 10], fill=(10, 10, 12, 255))
        d.rectangle([9, 5, 13, 10], fill=(10, 10, 12, 255))
        # Ojo izquierdo (en cara mirando -Z: x=9..13 es ojo izquierdo del personaje, x=2..6 derecho)
        if cid == "foxy":
            # Parche pirata negro sobre el ojo derecho (2..6) + cinta diagonal!
            d.rectangle([1, 4, 7, 10], fill=(18, 18, 22, 255))
            d.line([(0, 2), (15, 7)], fill=(20, 20, 24, 255), width=1)
            # Ojo amarillo pirata brillante en el izquierdo
            d.rectangle([10, 6, 12, 9], fill=sp["eye_iris"])
            d.point((11, 7), fill=(12, 10, 10, 255))
            d.point((11, 6), fill=(255, 252, 232, 255))
        else:
            # Ojos animatrónicos inquietantes con aro de color y pupila blanca brillante!
            d.rectangle([3, 6, 5, 9], fill=sp["eye_iris"])
            d.rectangle([10, 6, 12, 9], fill=sp["eye_iris"])
            d.point((4, 7), fill=(12, 12, 14, 255))
            d.point((11, 7), fill=(12, 12, 14, 255))
            d.point((4, 6), fill=(245, 248, 255, 255))
            d.point((11, 6), fill=(245, 248, 255, 255))
        # Sombras en mejillas
        d.rectangle([0, 12, 15, 15], fill=sp["fur_dk"])

        # 2) CABEZA LADOS / ATRÁS (16..31, 0..15)
        d.rectangle([16, 0, 31, 15], fill=sp["fur"])
        d.rectangle([16, 12, 31, 15], fill=sp["fur_dk"])
        if cid == "foxy":
            # Rasguños y pelaje desgastado en Foxy
            d.rectangle([19, 3, 22, 6], fill=(54, 58, 66, 255))
            d.rectangle([25, 8, 28, 11], fill=(54, 58, 66, 255))

        # 3) HOCICO / PICO + NARIZ (32..47, 0..15)
        d.rectangle([32, 0, 47, 15], fill=sp["snout"])
        if cid != "chica":
            # Nariz negra brillante arriba
            d.rectangle([37, 2, 42, 6], fill=(18, 16, 20, 255))
            d.point((38, 3), fill=(92, 94, 102, 255))
            # Pecas animatrónicas
            for fx, fy in [(34, 8), (36, 9), (43, 8), (45, 9)]:
                d.point((fx, fy), fill=(42, 28, 20, 255))
        else:
            # Fosas nasales del pico de Chica
            d.point((38, 4), fill=(116, 54, 12, 255))
            d.point((41, 4), fill=(116, 54, 12, 255))
        # Dientes superiores blancos/marfil (o afilados en Foxy!)
        for tx in range(34, 46, 2):
            d.rectangle([tx, 12, tx, 15], fill=(226, 222, 206, 255))

        # 4) MANDÍBULA INFERIOR + DIENTES (48..63, 0..15)
        d.rectangle([48, 0, 63, 15], fill=sp["fur_dk"])
        d.rectangle([50, 0, 61, 6], fill=(24, 14, 16, 255)) # boca interior oscura
        for tx in range(51, 61, 2):
            d.rectangle([tx, 1, tx, 4], fill=(224, 220, 202, 255))
        if cid == "foxy":
            # Diente de oro clásico de Foxy!
            d.rectangle([53, 1, 53, 4], fill=(226, 184, 42, 255))

        # 5) TORSO FRENTE (0..15, 16..31)
        d.rectangle([0, 16, 15, 31], fill=sp["fur"])
        if cid == "chica":
            # Babero blanco "LET'S EAT!!!" con puntitos de confeti!
            d.rectangle([2, 17, 13, 27], fill=(230, 226, 216, 255), outline=(186, 182, 172, 255))
            # Letras amarillas/moradas pixel-art + confeti
            d.rectangle([4, 19, 11, 20], fill=(214, 166, 28, 255))
            d.rectangle([3, 22, 12, 24], fill=(176, 46, 168, 255))
            for cx, cy, col in [(4, 25, (214, 42, 46, 255)), (7, 26, (48, 168, 214, 255)), (10, 25, (236, 196, 42, 255)), (12, 18, (214, 42, 46, 255))]:
                d.point((cx, cy), fill=col)
        elif cid == "foxy":
            # Pecho rasgado dejando ver costillas metálicas del endoesqueleto!
            d.rectangle([3, 18, 12, 30], fill=sp["belly"])
            d.rectangle([5, 20, 10, 27], fill=(32, 34, 40, 255))
            for ry in (21, 23, 25):
                d.line([(5, ry), (10, ry)], fill=(124, 130, 142, 255))
        else:
            # Panza más clara + moño (negro Freddy / rojo Bonnie) + botones
            d.rectangle([3, 19, 12, 30], fill=sp["belly"])
            d.rectangle([5, 17, 10, 19], fill=sp["bowtie"])
            d.rectangle([7, 18, 8, 18], fill=(232, 232, 238, 255) if cid == "freddy" else (240, 90, 96, 255))
            d.point((7, 22), fill=(24, 24, 28, 255))
            d.point((7, 26), fill=(24, 24, 28, 255))

        # 6) TORSO LADOS / BRAZOS / PIERNAS BLINDAJE (16..31, 16..31)
        d.rectangle([16, 16, 31, 31], fill=sp["fur"])
        d.rectangle([16, 16, 31, 18], fill=sp["fur_dk"])
        d.rectangle([16, 29, 31, 31], fill=sp["fur_dk"])
        if cid == "foxy":
            d.rectangle([19, 21, 24, 26], fill=(44, 48, 56, 255))

        # 7) ENDOESQUELETO METÁLICO OSCURO (32..47, 16..31)
        d.rectangle([32, 16, 47, 31], fill=(56, 60, 68, 255))
        for y in range(17, 31, 3):
            d.line([(32, y), (47, y)], fill=(86, 92, 104, 255))
        for x in range(34, 47, 4):
            d.line([(x, 16), (x, 31)], fill=(34, 36, 42, 255))

        # 8) OREJAS (48..63, 16..31)
        d.rectangle([48, 16, 63, 31], fill=sp["fur"])
        d.rectangle([51, 19, 60, 28], fill=sp["fur_dk"])

        # 9) ACCESORIO A (0..31, 32..47)
        d.rectangle([0, 32, 31, 47], fill=sp["acc_a"])
        if cid == "bonnie":
            # Cuerpo guitarra eléctrica roja con golpeador blanco y cuerdas
            d.rectangle([4, 34, 15, 45], fill=(176, 26, 36, 255), outline=(92, 14, 20, 255))
            d.rectangle([7, 38, 12, 43], fill=(228, 224, 216, 255))
            # Mástil de guitarra (16..31)
            d.rectangle([16, 32, 31, 47], fill=(54, 40, 32, 255))
            for y in range(34, 47, 3):
                d.line([(16, y), (31, y)], fill=(196, 198, 204, 255))
        elif cid == "chica":
            # Cupcake rosa con ojos + vela (0..15) y plato metálico (16..31)
            d.rectangle([0, 32, 15, 47], fill=(214, 78, 136, 255))
            d.rectangle([0, 41, 15, 47], fill=(154, 102, 58, 255))
            d.rectangle([3, 35, 5, 38], fill=(238, 214, 58, 255))
            d.rectangle([10, 35, 12, 38], fill=(238, 214, 58, 255))
            d.rectangle([16, 32, 31, 47], fill=(172, 178, 188, 255))
        elif cid == "foxy":
            # Garfio plateado afilado brillante
            d.rectangle([0, 32, 31, 47], fill=(186, 192, 204, 255))
            d.rectangle([0, 42, 31, 47], fill=(116, 122, 134, 255))

        # 10) ACCESORIO B (32..63, 32..47)
        d.rectangle([32, 32, 63, 47], fill=sp["acc_b"])
        if cid == "freddy":
            # Micrófono plateado/negro
            d.rectangle([32, 32, 47, 47], fill=(168, 174, 184, 255))
            d.rectangle([48, 32, 63, 47], fill=(26, 28, 34, 255))
        elif cid == "foxy":
            # Pantalones piratas cafés rasgados
            d.rectangle([32, 32, 63, 47], fill=(86, 54, 30, 255))
            for x in range(34, 62, 5):
                d.rectangle([x, 42, x + 2, 47], fill=(42, 28, 18, 255))

        add_noise(img, 5, seed=sp["seed"])
        img.save(os.path.join(TEX_E, f"{cid}.png"))


# ─────────────────────────────────────────────────────────────
# 2. MODELOS 3D ARTICULADOS MULTI-HUESO (ALTURA ~36u = 2.25 BLOQUES!)
#    Frente del modelo = -Z (verificado con ventilador!)
# ─────────────────────────────────────────────────────────────
def build_animatronic_geos():
    for cid in ("freddy", "bonnie", "chica", "foxy"):
        is_foxy = (cid == "foxy")
        is_chica = (cid == "chica")
        is_bonnie = (cid == "bonnie")
        is_freddy = (cid == "freddy")

        # Piernas (muslo + espinilla articulada + pie robótico pesado)
        # Foxy tiene piernas de endoesqueleto metálico expuestas y pantalones rasgados!
        thigh_uv = box_uv(32, 32, 16, 16) if is_foxy else box_uv(16, 16, 16, 16)
        shin_uv  = box_uv(32, 16, 16, 16) if is_foxy else box_uv(16, 16, 16, 16)
        foot_uv  = box_uv(32, 32, 16, 16) if is_chica else (box_uv(32, 16, 16, 16) if is_foxy else box_uv(16, 16, 16, 16))
        endo_uv  = box_uv(32, 16, 16, 16)

        leg_l_cubes = [
            # Articulación cadera metálica
            {"origin": [1.5, 14.0, -1.5], "size": [3.0, 2.5, 3.0], "uv": endo_uv},
            # Muslo blindado (o pantalón pirata Foxy)
            {"origin": [0.8, 8.2, -2.5], "size": [4.6, 6.4, 5.0], "uv": thigh_uv},
            # Rodilla metálica expuesta
            {"origin": [1.6, 6.8, -1.6], "size": [3.0, 2.0, 3.2], "uv": endo_uv},
        ]
        shin_l_cubes = [
            {"origin": [1.1 if not is_foxy else 2.1, 1.8, -2.2 if not is_foxy else -1.2],
             "size": [4.0 if not is_foxy else 2.0, 5.5, 4.4 if not is_foxy else 2.4], "uv": shin_uv},
            # Pie robótico pesado mirando hacia -Z!
            {"origin": [0.6, 0.0, -4.4], "size": [5.0, 2.2, 6.8], "uv": foot_uv},
        ]
        leg_r_cubes = [
            {"origin": [-4.5, 14.0, -1.5], "size": [3.0, 2.5, 3.0], "uv": endo_uv},
            {"origin": [-5.4, 8.2, -2.5], "size": [4.6, 6.4, 5.0], "uv": thigh_uv},
            {"origin": [-4.6, 6.8, -1.6], "size": [3.0, 2.0, 3.2], "uv": endo_uv},
        ]
        shin_r_cubes = [
            {"origin": [-5.1 if not is_foxy else -4.1, 1.8, -2.2 if not is_foxy else -1.2],
             "size": [4.0 if not is_foxy else 2.0, 5.5, 4.4 if not is_foxy else 2.4], "uv": shin_uv},
            {"origin": [-5.6, 0.0, -4.4], "size": [5.0, 2.2, 6.8], "uv": foot_uv},
        ]

        # Pelvis + Torso ancho imponente
        pelvis_uv = box_uv(32, 32, 16, 16) if is_foxy else box_uv(16, 16, 16, 16)
        pelvis_cubes = [
            {"origin": [-5.2, 14.2, -3.2], "size": [10.4, 3.4, 6.4], "uv": pelvis_uv},
            # Espina metálica entre pelvis y torso
            {"origin": [-2.2, 17.2, -2.0], "size": [4.4, 1.8, 4.0], "uv": endo_uv},
        ]
        torso_uv = {
            "north": {"uv": [0, 16], "uv_size": [16, 16]},
            "south": {"uv": [16, 16], "uv_size": [16, 16]},
            "east":  {"uv": [16, 16], "uv_size": [16, 16]},
            "west":  {"uv": [16, 16], "uv_size": [16, 16]},
            "up":    {"uv": [16, 16], "uv_size": [16, 16]},
            "down":  {"uv": [16, 16], "uv_size": [16, 16]},
        }
        torso_cubes = [
            {"origin": [-5.8, 18.6, -3.8], "size": [11.6, 10.6, 7.6], "uv": torso_uv},
            # Hombros metálicos visibles
            {"origin": [-7.4, 26.2, -1.6], "size": [2.2, 2.2, 3.2], "uv": endo_uv},
            {"origin": [5.2,  26.2, -1.6], "size": [2.2, 2.2, 3.2], "uv": endo_uv},
        ]

        # Cuello metálico + Cabeza + Hocico/Pico + Mandíbula articulada + Orejas + Accesorios de cabeza
        neck_cubes = [
            {"origin": [-1.8, 29.0, -1.8], "size": [3.6, 2.2, 3.6], "uv": endo_uv},
        ]
        head_uv = {
            "north": {"uv": [0, 0],  "uv_size": [16, 16]},
            "south": {"uv": [16, 0], "uv_size": [16, 16]},
            "east":  {"uv": [16, 0], "uv_size": [16, 16]},
            "west":  {"uv": [16, 0], "uv_size": [16, 16]},
            "up":    {"uv": [16, 0], "uv_size": [16, 16]},
            "down":  {"uv": [16, 0], "uv_size": [16, 16]},
        }
        head_cubes = [
            # Cráneo superior (9.4 x 7.0 x 8.8)
            {"origin": [-4.7, 32.0, -4.4], "size": [9.4, 7.0, 8.8], "uv": head_uv},
        ]
        # Hocico / Pico sobresaliendo hacia -Z
        if is_chica:
            head_cubes.append({"origin": [-2.2, 32.4, -7.2], "size": [4.4, 2.4, 3.2], "uv": box_uv(32, 0, 16, 16)})
            # Mechón de plumas arriba de la cabeza de Chica
            head_cubes.append({"origin": [-1.0, 39.0, -1.5], "size": [2.0, 2.6, 3.0], "uv": box_uv(16, 0, 16, 16)})
        elif is_foxy:
            # Hocico afilado de zorro + mechones laterales de mejillas
            head_cubes.append({"origin": [-2.4, 32.2, -8.2], "size": [4.8, 2.8, 4.2], "uv": box_uv(32, 0, 16, 16)})
            head_cubes.append({"origin": [-6.2, 32.0, -2.5], "size": [1.8, 2.8, 3.0], "uv": box_uv(16, 0, 16, 16)})
            head_cubes.append({"origin": [4.4,  32.0, -2.5], "size": [1.8, 2.8, 3.0], "uv": box_uv(16, 0, 16, 16)})
        else:
            # Hocico redondeado ancho de Freddy / Bonnie
            head_cubes.append({"origin": [-3.4, 32.2, -6.6], "size": [6.8, 3.0, 2.6], "uv": box_uv(32, 0, 16, 16)})

        if is_freddy:
            # Sombrero de copa negro icónico de Freddy!
            head_cubes.append({"origin": [-3.2, 39.0, -3.2], "size": [6.4, 0.9, 6.4], "uv": box_uv(0, 32, 16, 16)})
            head_cubes.append({"origin": [-2.1, 39.9, -2.1], "size": [4.2, 3.4, 4.2], "uv": box_uv(0, 32, 16, 16)})

        # Mandíbula articulada (se abre en jumpscare, al cantar y al pisar fuerte!)
        jaw_depth = 7.4 if is_foxy else (6.6 if is_chica else 6.2)
        jaw_width = 4.4 if is_chica else 7.8
        jaw_cubes = [
            {"origin": [-jaw_width / 2.0, 30.2, -jaw_depth], "size": [jaw_width, 2.1, jaw_depth + 1.8], "uv": box_uv(48, 0, 16, 16)},
        ]

        # Orejas articuladas (Freddy redondas, Bonnie largas de conejo, Foxy puntiagudas de zorro, Chica vacías)
        ear_l_cubes, ear_r_cubes = [], []
        ear_uv = box_uv(48, 16, 16, 16)
        if is_freddy:
            ear_l_cubes.append({"origin": [3.5,  37.8, -1.0], "size": [3.0, 3.0, 1.8], "uv": ear_uv})
            ear_r_cubes.append({"origin": [-6.5, 37.8, -1.0], "size": [3.0, 3.0, 1.8], "uv": ear_uv})
        elif is_bonnie:
            ear_l_cubes.append({"origin": [1.4,  39.0, -1.2], "size": [2.6, 4.2, 2.0], "uv": ear_uv})
            ear_l_cubes.append({"origin": [1.6,  43.4, -1.4], "size": [2.2, 4.0, 1.8], "uv": ear_uv})
            ear_r_cubes.append({"origin": [-4.0, 39.0, -1.2], "size": [2.6, 4.2, 2.0], "uv": ear_uv})
            ear_r_cubes.append({"origin": [-3.8, 43.4, -1.4], "size": [2.2, 4.0, 1.8], "uv": ear_uv})
        elif is_foxy:
            ear_l_cubes.append({"origin": [2.4,  38.6, -1.0], "size": [2.6, 4.4, 1.8], "pivot": [3.4, 38.6, 0], "rotation": [0, 0, 16], "uv": ear_uv})
            ear_r_cubes.append({"origin": [-5.0, 38.6, -1.0], "size": [2.6, 4.4, 1.8], "pivot": [-3.4, 38.6, 0], "rotation": [0, 0, -16], "uv": ear_uv})

        # Brazos + Antebrazos + Accesorios en mano derecha (x < 0 = lado derecho del personaje mirando -Z!)
        arm_uv = box_uv(16, 16, 16, 16)
        arm_l_cubes = [
            {"origin": [6.2, 21.8, -2.0], "size": [3.8, 6.2, 4.0], "uv": arm_uv},
            {"origin": [6.9, 20.6, -1.3], "size": [2.4, 1.8, 2.6], "uv": endo_uv}, # codo metálico
        ]
        forearm_l_cubes = [
            {"origin": [6.4, 14.8, -1.8], "size": [3.4, 6.2, 3.6], "uv": arm_uv},
            {"origin": [6.6, 12.6, -1.6], "size": [3.0, 2.4, 3.2], "uv": arm_uv}, # mano izquierda
        ]

        arm_r_cubes = [
            {"origin": [-10.0, 21.8, -2.0], "size": [3.8, 6.2, 4.0], "uv": arm_uv},
            {"origin": [-9.3,  20.6, -1.3], "size": [2.4, 1.8, 2.6], "uv": endo_uv},
        ]
        forearm_r_cubes = [
            {"origin": [-9.8, 14.8, -1.8], "size": [3.4, 6.2, 3.6], "uv": arm_uv},
        ]
        if is_foxy:
            # ¡GARFIO PIRATA PLATEADO EN LA MANO DERECHA DE FOXY!
            hook_uv = box_uv(0, 32, 16, 16)
            forearm_r_cubes.extend([
                {"origin": [-9.5, 13.4, -1.5], "size": [2.8, 1.6, 3.0], "uv": endo_uv},
                {"origin": [-8.6, 10.6, -1.0], "size": [1.0, 3.0, 1.2], "uv": hook_uv},
                {"origin": [-8.6, 9.8,  -3.6], "size": [1.0, 1.2, 3.4], "uv": hook_uv},
                {"origin": [-8.6, 10.8, -4.4], "size": [1.0, 2.2, 1.0], "uv": hook_uv},
            ])
        else:
            forearm_r_cubes.append({"origin": [-9.6, 12.6, -1.6], "size": [3.0, 2.4, 3.2], "uv": arm_uv})
            if is_freddy:
                # Micrófono de Freddy
                forearm_r_cubes.extend([
                    {"origin": [-8.8, 12.8, -4.6], "size": [1.2, 1.2, 3.6], "uv": box_uv(48, 32, 16, 16)},
                    {"origin": [-9.3, 12.3, -6.2], "size": [2.2, 2.2, 2.2], "uv": box_uv(32, 32, 16, 16)},
                ])
            elif is_chica:
                # Plato + Cupcake de Chica!
                forearm_r_cubes.extend([
                    {"origin": [-10.8, 13.4, -5.8], "size": [5.4, 0.7, 5.4], "uv": box_uv(16, 32, 16, 16)},
                    {"origin": [-9.8,  14.1, -4.8], "size": [3.4, 3.4, 3.4], "uv": box_uv(0, 32, 16, 16)},
                ])
            elif is_bonnie:
                # Guitarra eléctrica roja cruzada al frente de Bonnie!
                forearm_r_cubes.extend([
                    {"origin": [-10.2, 12.2, -5.8], "size": [6.2, 7.2, 1.6], "pivot": [-8, 15, -5], "rotation": [0, 0, -24], "uv": box_uv(0, 32, 16, 16)},
                    {"origin": [-4.4,  15.0, -5.4], "size": [10.0, 1.8, 1.0], "pivot": [-8, 15, -5], "rotation": [0, 0, -24], "uv": box_uv(16, 32, 16, 16)},
                ])

        geo = {
            "format_version": "1.12.0",
            "minecraft:geometry": [{
                "description": {
                    "identifier": f"geometry.fnaf1_{cid}",
                    "texture_width": 64, "texture_height": 64,
                    "visible_bounds_width": 4, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.8, 0]
                },
                "bones": [
                    {"name": "root",      "pivot": [0, 0, 0]},
                    {"name": "orient",    "parent": "root",      "pivot": [0, 0, 0]},
                    {"name": "pelvis",    "parent": "orient",    "pivot": [0, 15.5, 0], "cubes": pelvis_cubes},
                    {"name": "torso",     "parent": "pelvis",    "pivot": [0, 18.5, 0], "cubes": torso_cubes},
                    {"name": "neck",      "parent": "torso",     "pivot": [0, 29.2, 0], "cubes": neck_cubes},
                    {"name": "head_aim",  "parent": "neck",      "pivot": [0, 31.2, 0]},
                    {"name": "head",      "parent": "head_aim",  "pivot": [0, 31.2, 0], "cubes": head_cubes},
                    {"name": "jaw",       "parent": "head",      "pivot": [0, 31.8, 0.5], "cubes": jaw_cubes},
                    {"name": "ear_l",     "parent": "head",      "pivot": [3.0, 38.6, 0], "cubes": ear_l_cubes},
                    {"name": "ear_r",     "parent": "head",      "pivot": [-3.0, 38.6, 0], "cubes": ear_r_cubes},
                    {"name": "arm_l",     "parent": "torso",     "pivot": [6.8, 27.0, 0], "cubes": arm_l_cubes},
                    {"name": "forearm_l", "parent": "arm_l",     "pivot": [8.1, 21.2, 0], "cubes": forearm_l_cubes},
                    {"name": "arm_r",     "parent": "torso",     "pivot": [-6.8, 27.0, 0], "cubes": arm_r_cubes},
                    {"name": "forearm_r", "parent": "arm_r",     "pivot": [-8.1, 21.2, 0], "cubes": forearm_r_cubes},
                    {"name": "leg_l",     "parent": "pelvis",    "pivot": [3.1, 15.0, 0], "cubes": leg_l_cubes},
                    {"name": "shin_l",    "parent": "leg_l",     "pivot": [3.1, 7.6, 0],  "cubes": shin_l_cubes},
                    {"name": "leg_r",     "parent": "pelvis",    "pivot": [-3.1, 15.0, 0], "cubes": leg_r_cubes},
                    {"name": "shin_r",    "parent": "leg_r",     "pivot": [-3.1, 7.6, 0],  "cubes": shin_r_cubes},
                ]
            }]
        }
        write_json(os.path.join(RP, "models", "entity", f"fnaf1_{cid}.geo.json"), geo)


# ─────────────────────────────────────────────────────────────
# 3. ANIMACIONES ROBÓTICAS PULIDAS (MECANISMO DE SERVOS REALES)
# ─────────────────────────────────────────────────────────────
def build_robotic_animations():
    write_json(os.path.join(RP, "animations", "fnaf1_animatronic.animation.json"), {
        "format_version": "1.8.0",
        "animations": {
            # Orientación continua sin retraso + apuntado independiente de cabeza a cámara/guardia!
            "animation.fnaf1.anim_orientar": {
                "loop": True,
                "bones": {
                    "orient":   {"rotation": [0, "q.property('fnaf1:yaw') - q.body_y_rotation", 0]},
                    "head_aim": {"rotation": ["q.property('fnaf1:head_pitch')", "q.property('fnaf1:head_yaw')", 0]}
                }
            },

            # ESTADO 0: SHOW STAGE — Actuación animatrónica lenta con mandíbula y brazos mecánicos
            "animation.fnaf1.anim_stage": {
                "loop": True,
                "animation_length": 3.6,
                "bones": {
                    "pelvis": {"position": [0, 0, 0], "rotation": [0, 0, 0]},
                    "torso": {
                        "rotation": {
                            "0.0": [0, -7, -1.5],
                            "0.9": [2, 0, 0],
                            "1.8": [0, 7, 1.5],
                            "2.7": [2, 0, 0],
                            "3.6": [0, -7, -1.5]
                        }
                    },
                    "head": {
                        "rotation": {
                            "0.0": [-3, -10, -2],
                            "0.6": [2, -4, 1],
                            "1.5": [-4, 9, 3],
                            "2.4": [3, 4, -2],
                            "3.6": [-3, -10, -2]
                        }
                    },
                    "jaw": {
                        "rotation": {
                            "0.0": [2, 0, 0],
                            "0.5": [14, 0, 0],
                            "0.9": [4, 0, 0],
                            "1.4": [16, 0, 0],
                            "1.9": [2, 0, 0],
                            "2.6": [12, 0, 0],
                            "3.6": [2, 0, 0]
                        }
                    },
                    "arm_r":     {"rotation": {"0.0": [-24, 0, 6], "1.8": [-36, 0, 10], "3.6": [-24, 0, 6]}},
                    "forearm_r": {"rotation": {"0.0": [-42, 0, 0], "1.8": [-54, 0, 0],  "3.6": [-42, 0, 0]}},
                    "arm_l":     {"rotation": {"0.0": [-14, 0, -6], "1.8": [-22, 0, -8], "3.6": [-14, 0, -6]}},
                    "forearm_l": {"rotation": {"0.0": [-28, 0, 0], "1.8": [-36, 0, 0],  "3.6": [-28, 0, 0]}},
                    "ear_l":     {"rotation": {"0.0": [0, 0, 0], "1.8": [6, 0, 4], "3.6": [0, 0, 0]}},
                    "ear_r":     {"rotation": {"0.0": [0, 0, 0], "1.8": [6, 0, -4], "3.6": [0, 0, 0]}}
                }
            },

            # ESTADO 1: CAMINATA ROBÓTICA PESADA (1.4s por ciclo L+R — rígida, pesada, golpe de talón!)
            "animation.fnaf1.anim_walk": {
                "loop": True,
                "animation_length": 1.4,
                "bones": {
                    # Caída pesada en cada pisada (0.42s izq y 1.12s der) + balanceo rígido de cadera
                    "pelvis": {
                        "position": {
                            "0.00": [0, 0.2, 0],
                            "0.22": [0, 0.9, 0],
                            "0.42": [0, -1.0, 0],
                            "0.56": [0, -0.2, 0],
                            "0.70": [0, 0.2, 0],
                            "0.92": [0, 0.9, 0],
                            "1.12": [0, -1.0, 0],
                            "1.26": [0, -0.2, 0],
                            "1.40": [0, 0.2, 0]
                        },
                        "rotation": {
                            "0.00": [3, 0, -3.5],
                            "0.35": [4, 4, -4.5],
                            "0.45": [6, 3, -1.0],
                            "0.70": [3, 0, 3.5],
                            "1.05": [4, -4, 4.5],
                            "1.15": [6, -3, 1.0],
                            "1.40": [3, 0, -3.5]
                        }
                    },
                    # Torso pesado e inclinado ligeramente al frente con sacudida al pisar
                    "torso": {
                        "rotation": {
                            "0.00": [4, -3, -2],
                            "0.42": [8, 4, 2],
                            "0.56": [5, 3, 1],
                            "0.70": [4, 3, 2],
                            "1.12": [8, -4, -2],
                            "1.26": [5, -3, -1],
                            "1.40": [4, -3, -2]
                        }
                    },
                    # Cabeza inquietantemente fija mirando adelante con ligero espasmo mecánico!
                    "head": {
                        "rotation": {
                            "0.00": [-3, 2, -2],
                            "0.42": [2, -2, 3],
                            "0.68": [-3, -1, 1],
                            "1.12": [2, 2, -4],
                            "1.40": [-3, 2, -2]
                        }
                    },
                    # Mandíbula vibra ligeramente en cada pisada de 200 kg!
                    "jaw": {
                        "rotation": {
                            "0.00": [4, 0, 0],
                            "0.42": [11, 0, 0],
                            "0.54": [4, 0, 0],
                            "1.12": [11, 0, 0],
                            "1.24": [4, 0, 0],
                            "1.40": [4, 0, 0]
                        }
                    },
                    # Pierna izquierda: levanta rígida -> dobla rodilla -> golpea talón -> empuja atrás
                    "leg_l": {
                        "rotation": {
                            "0.00": [14, 0, 0],
                            "0.22": [-26, 0, 0],
                            "0.42": [-22, 0, 0],
                            "0.70": [0, 0, 0],
                            "1.12": [20, 0, 0],
                            "1.40": [14, 0, 0]
                        }
                    },
                    "shin_l": {
                        "rotation": {
                            "0.00": [12, 0, 0],
                            "0.22": [38, 0, 0],
                            "0.42": [6, 0, 0],
                            "0.70": [4, 0, 0],
                            "1.12": [16, 0, 0],
                            "1.40": [12, 0, 0]
                        }
                    },
                    # Pierna derecha: desfasada exactamente medio ciclo (0.70s)
                    "leg_r": {
                        "rotation": {
                            "0.00": [0, 0, 0],
                            "0.42": [20, 0, 0],
                            "0.70": [14, 0, 0],
                            "0.92": [-26, 0, 0],
                            "1.12": [-22, 0, 0],
                            "1.40": [0, 0, 0]
                        }
                    },
                    "shin_r": {
                        "rotation": {
                            "0.00": [4, 0, 0],
                            "0.42": [16, 0, 0],
                            "0.70": [12, 0, 0],
                            "0.92": [38, 0, 0],
                            "1.12": [6, 0, 0],
                            "1.40": [4, 0, 0]
                        }
                    },
                    # Brazos robóticos rígidos semiflexionados (NO balanceo humano flojo!)
                    "arm_l": {
                        "rotation": {
                            "0.00": [-18, 0, -9],
                            "0.42": [-8, 0, -11],
                            "0.70": [-14, 0, -9],
                            "1.12": [-26, 0, -7],
                            "1.40": [-18, 0, -9]
                        }
                    },
                    "forearm_l": {"rotation": [-36, 0, 0]},
                    "arm_r": {
                        "rotation": {
                            "0.00": [-14, 0, 9],
                            "0.42": [-26, 0, 7],
                            "0.70": [-18, 0, 9],
                            "1.12": [-8, 0, 11],
                            "1.40": [-14, 0, 9]
                        }
                    },
                    "forearm_r": {"rotation": [-40, 0, 0]},
                    "ear_l": {"rotation": {"0.00": [0, 0, 0], "0.42": [10, 0, 4], "0.70": [0, 0, 0], "1.12": [10, 0, -4], "1.40": [0, 0, 0]}},
                    "ear_r": {"rotation": {"0.00": [0, 0, 0], "0.42": [10, 0, -4], "0.70": [0, 0, 0], "1.12": [10, 0, 4], "1.40": [0, 0, 0]}}
                }
            },

            # ESTADO 2: CORRIDA AGRESIVA DE FOXY (0.42s — zancada brutal + garfio atacando por el Pasillo Oeste y la puerta!)
            "animation.fnaf1.anim_run": {
                "loop": True,
                "animation_length": 0.42,
                "bones": {
                    "pelvis": {
                        "position": {"0.00": [0, -1.4, 0], "0.10": [0, 1.8, 0], "0.21": [0, -1.4, 0], "0.31": [0, 1.8, 0], "0.42": [0, -1.4, 0]},
                        "rotation": [16, 0, 0]
                    },
                    "torso":     {"rotation": {"0.00": [22, -10, -5], "0.21": [22, 10, 5], "0.42": [22, -10, -5]}},
                    "head":      {"rotation": {"0.00": [-26, 4, -4], "0.21": [-26, -4, 4], "0.42": [-26, 4, -4]}},
                    "jaw":       {"rotation": {"0.00": [24, 0, 0], "0.21": [38, 0, 0], "0.42": [24, 0, 0]}},
                    "ear_l":     {"rotation": [-28, 0, 8]},
                    "ear_r":     {"rotation": [-28, 0, -8]},
                    "leg_l":     {"rotation": {"0.00": [-54, 0, 0], "0.21": [44, 0, 0],  "0.42": [-54, 0, 0]}},
                    "shin_l":    {"rotation": {"0.00": [22, 0, 0],  "0.14": [72, 0, 0],  "0.32": [10, 0, 0], "0.42": [22, 0, 0]}},
                    "leg_r":     {"rotation": {"0.00": [44, 0, 0],  "0.21": [-54, 0, 0], "0.42": [44, 0, 0]}},
                    "shin_r":    {"rotation": {"0.00": [10, 0, 0],  "0.21": [22, 0, 0],  "0.35": [72, 0, 0], "0.42": [10, 0, 0]}},
                    "arm_r":     {"rotation": {"0.00": [-74, 0, 12], "0.21": [-98, 0, 18], "0.42": [-74, 0, 12]}}, # ¡Garfio lanzándose al frente!
                    "forearm_r": {"rotation": [-18, 0, 0]},
                    "arm_l":     {"rotation": {"0.00": [34, 0, -14], "0.21": [-48, 0, -14], "0.42": [34, 0, -14]}},
                    "forearm_l": {"rotation": [-56, 0, 0]}
                }
            },

            # ESTADO 3: POSE MIRANDO FIJAMENTE A CÁMARA (inmóvil inquietante + espasmo de servo!)
            "animation.fnaf1.anim_cam": {
                "loop": True,
                "animation_length": 3.4,
                "bones": {
                    "pelvis":    {"position": [0, 0, 0], "rotation": [0, 0, 0]},
                    "torso":     {"rotation": {"0.0": [4, 0, -2], "1.7": [5, 0, -1], "3.4": [4, 0, -2]}},
                    "head": {
                        "rotation": {
                            "0.00": [0, 0, 14],
                            "1.40": [0, 0, 14],
                            "1.48": [-4, -12, -10],
                            "1.58": [2, 8, 16],
                            "1.68": [0, 0, 14],
                            "3.40": [0, 0, 14]
                        }
                    },
                    "jaw": {
                        "rotation": {
                            "0.00": [8, 0, 0],
                            "1.48": [20, 0, 0],
                            "1.70": [10, 0, 0],
                            "3.40": [8, 0, 0]
                        }
                    },
                    "arm_l":     {"rotation": [-12, 0, -8]},
                    "forearm_l": {"rotation": [-24, 0, 0]},
                    "arm_r":     {"rotation": [-18, 0, 8]},
                    "forearm_r": {"rotation": [-32, 0, 0]}
                }
            },

            # ESTADO 4: ACECHANDO EN LA VENTANA / PUERTA DE LA OFICINA!
            "animation.fnaf1.anim_window": {
                "loop": True,
                "animation_length": 2.4,
                "bones": {
                    "torso":     {"rotation": [10, 0, 0]},
                    "head": {
                        "rotation": {
                            "0.00": [-6, 0, -12],
                            "1.10": [-6, 0, -12],
                            "1.18": [-2, 10, 12],
                            "1.28": [-6, 0, -12],
                            "2.40": [-6, 0, -12]
                        }
                    },
                    "jaw":       {"rotation": {"0.0": [12, 0, 0], "1.2": [22, 0, 0], "2.4": [12, 0, 0]}},
                    "arm_l":     {"rotation": [-42, 0, -12]},
                    "forearm_l": {"rotation": [-34, 0, 0]},
                    "arm_r":     {"rotation": [-46, 0, 12]},
                    "forearm_r": {"rotation": [-38, 0, 0]}
                }
            },

            # ESTADO 5: JUMPSCARE VIOLENTO ANIMADO!
            "animation.fnaf1.anim_jumpscare": {
                "loop": True,
                "animation_length": 0.32,
                "bones": {
                    "pelvis":    {"position": {"0.00": [0, 1.5, -4], "0.16": [0, 2.8, -6], "0.32": [0, 1.5, -4]}},
                    "torso":     {"rotation": {"0.00": [16, -12, -8], "0.16": [22, 12, 8], "0.32": [16, -12, -8]}},
                    "head":      {"rotation": {"0.00": [-14, -18, 18], "0.08": [6, 18, -18], "0.16": [-16, -14, -14], "0.24": [4, 16, 16], "0.32": [-14, -18, 18]}},
                    "jaw":       {"rotation": {"0.00": [44, 0, 0], "0.16": [26, 0, 0], "0.32": [44, 0, 0]}},
                    "arm_l":     {"rotation": {"0.00": [-115, 0, -28], "0.16": [-85, 0, -10], "0.32": [-115, 0, -28]}},
                    "forearm_l": {"rotation": [-20, 0, 0]},
                    "arm_r":     {"rotation": {"0.00": [-85, 0, 10], "0.16": [-115, 0, 28], "0.32": [-85, 0, 10]}},
                    "forearm_r": {"rotation": [-20, 0, 0]}
                }
            }
        }
    })

    # Animation controller compartido por los 4 animatrónicos con transiciones suaves!
    states_map = {
        "stage":     (0, "stage",     0.25),
        "walk":      (1, "walk",      0.18),
        "run":       (2, "run",       0.12),
        "cam":       (3, "cam",       0.22),
        "window":    (4, "window",    0.18),
        "jumpscare": (5, "jumpscare", 0.05),
    }
    ac_states = {}
    for st_name, (st_idx, anim_key, blend) in states_map.items():
        trans = []
        for other_name, (other_idx, _, _) in states_map.items():
            if other_idx != st_idx:
                trans.append({other_name: f"q.property('fnaf1:estado') == {other_idx}"})
        ac_states[st_name] = {
            "animations": [anim_key],
            "blend_transition": blend,
            "transitions": trans
        }

    write_json(os.path.join(RP, "animation_controllers", "fnaf1_animatronic.animation_controllers.json"), {
        "format_version": "1.10.0",
        "animation_controllers": {
            "controller.animation.fnaf1_animatronic": {
                "initial_state": "stage",
                "states": ac_states
            }
        }
    })

    write_json(os.path.join(RP, "render_controllers", "fnaf1_animatronic.render_controllers.json"), {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.fnaf1_animatronic": {
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["Texture.default"]
            }
        }
    })


# ─────────────────────────────────────────────────────────────
# 4. ENTIDADES BP + RP PARA FREDDY, BONNIE, CHICA Y FOXY
# ─────────────────────────────────────────────────────────────
def build_animatronic_entities():
    names = [
        ("freddy", "Freddy Fazbear"),
        ("bonnie", "Bonnie the Bunny"),
        ("chica",  "Chica the Chicken"),
        ("foxy",   "Foxy the Pirate"),
    ]
    for cid, label in names:
        write_json(os.path.join(BP, "entities", f"{cid}.json"), {
            "format_version": "1.21.50",
            "minecraft:entity": {
                "description": {
                    "identifier": f"fnaf1:{cid}",
                    "is_spawnable": True,
                    "is_summonable": True,
                    "properties": {
                        "fnaf1:estado":     {"type": "int",   "range": [0, 5],       "default": 0,   "client_sync": True},
                        "fnaf1:yaw":        {"type": "float", "range": [-180.0, 180.0], "default": 0.0, "client_sync": True},
                        "fnaf1:head_yaw":   {"type": "float", "range": [-75.0, 75.0],   "default": 0.0, "client_sync": True},
                        "fnaf1:head_pitch": {"type": "float", "range": [-45.0, 45.0],   "default": 0.0, "client_sync": True},
                    }
                },
                "components": {
                    "minecraft:type_family": {"family": ["fnaf1_animatronic", cid, "inanimate"]},
                    "minecraft:collision_box": {"width": 0.75, "height": 2.25},
                    "minecraft:health": {"value": 999, "max": 999},
                    "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                    "minecraft:physics": {"has_gravity": False, "has_collision": False},
                    "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                    "minecraft:knockback_resistance": {"value": 1.0},
                    "minecraft:fire_immune": {},
                    "minecraft:persistent": {}
                }
            }
        })

        write_json(os.path.join(RP, "entity", f"{cid}.entity.json"), {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": {
                    "identifier": f"fnaf1:{cid}",
                    "materials": {"default": "entity_alphatest"},
                    "textures": {"default": f"textures/fnaf1/entity/{cid}"},
                    "geometry": {"default": f"geometry.fnaf1_{cid}"},
                    "animations": {
                        "orientar":  "animation.fnaf1.anim_orientar",
                        "stage":     "animation.fnaf1.anim_stage",
                        "walk":      "animation.fnaf1.anim_walk",
                        "run":       "animation.fnaf1.anim_run",
                        "cam":       "animation.fnaf1.anim_cam",
                        "window":    "animation.fnaf1.anim_window",
                        "jumpscare": "animation.fnaf1.anim_jumpscare",
                        "ctrl":      "controller.animation.fnaf1_animatronic"
                    },
                    "scripts": {"animate": ["orientar", "ctrl"]},
                    "render_controllers": ["controller.render.fnaf1_animatronic"]
                }
            }
        })

    extra_lang = "\n".join([
        f"entity.fnaf1:{cid}.name={label}" for cid, label in names
    ]) + "\n"
    for loc in ["es_ES.lang", "es_MX.lang", "en_US.lang"]:
        lp = os.path.join(RP, "texts", loc)
        cur = open(lp, encoding="utf-8").read()
        if "entity.fnaf1:freddy.name" not in cur:
            open(lp, "a", encoding="utf-8").write(extra_lang)

    print("OK: 4 animatronicos 3D (Freddy, Bonnie, Chica, Foxy) + animaciones roboticas generados.")


if __name__ == "__main__":
    build_animatronic_textures()
    build_animatronic_geos()
    build_robotic_animations()
    build_animatronic_entities()
