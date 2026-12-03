"""
Subtítulos 3D de la VOZ del teléfono (v9.1): cada letra es una partícula propia que nace en el auricular.

Genera:
  RP/textures/fnaf1/particles/fuente_voz.png     atlas 384x192 (16x8 celdas de 24x24) con contorno oscuro
  RP/particles/fnaf1_letra_voz.particle.json     partícula `fnaf1:letra_voz` (movimiento paramétrico en el cliente)
  BP/scripts/fuente_voz.js                       mapa de glifos {caracter: [indice, avance_en_texels]}

Animación (todo calculado por el cliente a 60+ FPS con las variables que manda main.js):
  SUBIDA  la letra nace invisible en el auricular, crece y sube en curva (x/z ease-in-out, y ease-out-back
          con rebote leve) hasta su lugar del renglón mientras gana opacidad; luego flota muy suave.
  CAÍDA   al cerrar la frase cae con gravedad, deriva lateral, giro y se desvanece encogiéndose.

Fuente: glifos rasterizados de referencia/vanilla-items/minecraft.ttf (tamaño 16 = 2 texels por píxel de fuente);
las vocales acentuadas y la ñ se componen (letra base + acento dibujado) porque la TTF las trae comprimidas.
"""

import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TTF = os.path.join(BASE, "referencia", "vanilla-items", "minecraft.ttf")
CELDA = 24
COLS = 16
FILAS = 8
TAM_FUENTE = 16          # 2 texels por píxel de fuente
Y_TEXTO = 6              # fila donde se dibuja el tope del glifo (deja aire arriba para acentos)

ACENTOS = {
    "á": ("a", "agudo"), "é": ("e", "agudo"), "í": ("ı", "agudo"), "ó": ("o", "agudo"), "ú": ("u", "agudo"),
    "Á": ("A", "agudo"), "É": ("E", "agudo"), "Í": ("I", "agudo"), "Ó": ("O", "agudo"), "Ú": ("U", "agudo"),
    "ñ": ("n", "tilde"), "Ñ": ("N", "tilde"), "ü": ("u", "dieresis"), "Ü": ("U", "dieresis"),
}
EXTRA = "¡¿«»…°"

# Íconos dibujados a mano (1 carácter = 1 píxel de fuente = bloque 2x2 de texels)
ICONOS = {
    "☎": [
        " ###### ",
        "########",
        "##    ##",
        "   ##   ",
        " ###### ",
        " # ## # ",
        " ###### ",
    ],
    "♪": [
        "  ## ",
        "  # #",
        "  #  ",
        "  #  ",
        " ##  ",
        "###  ",
        " #   ",
    ],
}


def lista_caracteres():
    chars = [chr(c) for c in range(33, 127)]
    chars += list(ACENTOS.keys()) + list(EXTRA) + list(ICONOS.keys())
    assert len(chars) <= COLS * FILAS, len(chars)
    return chars


def _icono(patron):
    ancho = len(patron[0])
    avance = (ancho + 1) * 2
    m = np.zeros((CELDA, CELDA), dtype=bool)
    x0 = ((CELDA - ancho * 2) // 2) & ~1
    y0 = Y_TEXTO + 2
    for fy, fila in enumerate(patron):
        for fx, c in enumerate(fila):
            if c == "#":
                _bloque(m, x0 + fx * 2, y0 + fy * 2)
    return m, avance


def _mascara(font, ch, x, y):
    im = Image.new("L", (CELDA, CELDA), 0)
    ImageDraw.Draw(im).text((x, y), ch, font=font, fill=255)
    return (np.asarray(im) > 127)


def _bloque(m, x, y):
    """Píxel de fuente = bloque 2x2 de texels."""
    for dy in (0, 1):
        for dx in (0, 1):
            if 0 <= y + dy < CELDA and 0 <= x + dx < CELDA:
                m[y + dy, x + dx] = True


def _glifo(font, ch):
    if ch in ICONOS:
        return _icono(ICONOS[ch])
    base, acento = ACENTOS.get(ch, (ch, None))
    avance = int(round(font.getlength(base if base != "ı" else "i")))
    x = ((CELDA - avance) // 2) & ~1
    if base == "ı":
        m = _mascara(font, "i", x, Y_TEXTO)
        filas = np.where(m.any(axis=1))[0]
        # quitar el punto de la i: el bloque de tinta superior separado del tallo
        hueco = [r for r in range(filas[0], filas[-1]) if not m[r].any()]
        if hueco:
            m[:hueco[-1] + 1] = False
    else:
        m = _mascara(font, base, x, Y_TEXTO)
    if acento:
        filas = np.where(m.any(axis=1))[0]
        cols = np.where(m.any(axis=0))[0]
        arriba = int(filas[0])
        c = int((cols[0] + cols[-1] + 1) // 2) & ~1
        if acento == "agudo":
            _bloque(m, c, arriba - 4)
            _bloque(m, c + 2, arriba - 6)
        elif acento == "tilde":
            _bloque(m, c - 4, arriba - 4)
            _bloque(m, c - 2, arriba - 6)
            _bloque(m, c, arriba - 4)
            _bloque(m, c + 2, arriba - 6)
        else:
            _bloque(m, c - 4, arriba - 4)
            _bloque(m, c + 2, arriba - 4)
    return m, avance


def atlas():
    font = ImageFont.truetype(TTF, TAM_FUENTE)
    chars = lista_caracteres()
    img = np.zeros((FILAS * CELDA, COLS * CELDA, 4), dtype=np.uint8)
    glifos = {}
    for i, ch in enumerate(chars):
        m, avance = _glifo(font, ch)
        # Contorno oscuro de 1 píxel de fuente (2 texels) para leerse sobre cualquier fondo
        cont = np.zeros_like(m)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                cont |= np.roll(np.roll(m, dy, axis=0), dx, axis=1)
        cont &= ~m
        celda = np.zeros((CELDA, CELDA, 4), dtype=np.uint8)
        celda[cont] = (22, 16, 12, 210)
        celda[m] = (255, 255, 255, 255)
        cy, cx = divmod(i, COLS)
        img[cy * CELDA:(cy + 1) * CELDA, cx * CELDA:(cx + 1) * CELDA] = celda
        glifos[ch] = [i, avance]
    espacio = int(round(font.getlength(" ")))
    return Image.fromarray(img, "RGBA"), glifos, espacio


# ── Partícula `fnaf1:letra_voz` ────────────────────────────────
# Variables que manda main.js por letra (MolangVariableMap; main.js las define TODAS en cada letra):
#   gu, gv        esquina UV de la celda del glifo (texels)
#   sx, sy, sz    destino de la letra relativo a la boca del teléfono (bloques)
#   rx, rz        vector "derecha" del renglón (deriva al caer y vibración del timbre)
#   ret           retraso de nacimiento dentro de la palabra (s)
#   tc            inicio de la caída / desvanecido, contado desde que nace la partícula (s)
#   vida          vida total (s)
#   fase          fase aleatoria de la flotación (grados)
#   esc           medio tamaño de la celda en bloques
#   fijo          1 = texto fijo (timbre / fin): aparece en su lugar, sin subir desde el teléfono
#   sin_caida     1 = al final solo se desvanece (no cae)
#   ent_t         duración del fundido de entrada (s)
#   dc            duración de la caída / fundido de salida (s)
#   cr, cg, cb    color del texto
#   pulso         1 = el brillo late (timbre sonando)
#   vibra         1 = vibra durante los timbrazos del audio (0-0.75 s y 1.2-1.95 s de la llamada)
#   t0            segundos de llamada transcurridos al nacer (para que pulso y vibración sean continuos)
SUBIDA = 0.55
CAIDA = 0.7


def particula():
    upd = (
        f"v.a = (v.fijo > 0.5) ? 1 : math.clamp((v.particle_age - v.ret) / {SUBIDA}, 0, 1);"
        " v.b = v.a - 1;"
        " v.c = 2 - 2 * v.a;"
        " v.eh = (v.a < 0.5) ? (4 * v.a * v.a * v.a) : (1 - v.c * v.c * v.c / 2);"
        " v.ey = 1 + 2.70158 * v.b * v.b * v.b + 1.70158 * v.b * v.b;"
        " v.f = math.max(0, v.particle_age - v.tc) * (1 - v.sin_caida);"
        " v.der = (v.particle_random_1 - 0.5) * 0.4;"
        " v.flota = 0.006 * math.sin(v.particle_age * 160 + v.fase) * v.a;"
        " v.tt = v.particle_age + v.t0;"
        " v.zumba = ((v.tt < 0.75) || (v.tt > 1.2 && v.tt < 1.95)) ? 1 : 0;"
        " v.vib = v.vibra * v.zumba * 0.012 * math.sin(v.tt * 3600);"
    )
    ren = (
        "v.fr = math.max(0, v.particle_age - v.tc);"
        " v.ent = math.clamp((v.particle_age - v.ret) / math.max(0.01, v.ent_t), 0, 1);"
        " v.alfa = v.ent * math.clamp(1 - v.fr / math.max(0.05, v.dc), 0, 1);"
        " v.crec = (v.fijo > 0.5) ? (0.85 + 0.15 * v.ent) : (0.55 + 0.45 * math.clamp((v.particle_age - v.ret) / 0.45, 0, 1));"
        " v.tam = v.esc * v.crec * (1 - 0.25 * (1 - v.sin_caida) * math.clamp(v.fr / math.max(0.05, v.dc), 0, 1));"
        " v.brillo = 1 - v.pulso * 0.3 * (0.5 + 0.5 * math.sin((v.particle_age + v.t0) * 900));"
    )
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "fnaf1:letra_voz",
                "basic_render_parameters": {"material": "particles_blend", "texture": "textures/fnaf1/particles/fuente_voz"},
            },
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": 1},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_point": {"offset": [0, 0, 0]},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "v.vida"},
                "minecraft:particle_initial_speed": 0.0,
                "minecraft:particle_initialization": {"per_update_expression": upd, "per_render_expression": ren},
                "minecraft:particle_motion_parametric": {
                    "relative_position": [
                        "v.sx * v.eh + v.rx * (v.der * v.f + v.vib)",
                        "v.sy * v.ey + v.flota - v.f * v.f",
                        "v.sz * v.eh + v.rz * (v.der * v.f + v.vib)",
                    ],
                    "rotation": "(v.particle_random_2 - 0.5) * 240 * v.f + (1 - v.a) * (v.particle_random_3 - 0.5) * 50",
                },
                "minecraft:particle_appearance_billboard": {
                    "size": ["v.tam", "v.tam"],
                    "facing_camera_mode": "rotate_xyz",
                    "uv": {"texture_width": COLS * CELDA, "texture_height": FILAS * CELDA,
                           "uv": ["v.gu", "v.gv"], "uv_size": [CELDA, CELDA]},
                },
                "minecraft:particle_appearance_tinting": {"color": ["v.cr * v.brillo", "v.cg * v.brillo", "v.cb * v.brillo", "v.alfa"]},
            },
        },
    }


def particula_onomatopeya():
    """Partícula `fnaf1:letra_ono`: mismo motor paramétrico a 60+ FPS que el teléfono, pero con perspectiva FIJA
    (`facing_camera_mode: direction_z` apuntando a [v.nx, 0, v.nz]) para onomatopeyas tipo cómic que NO siguen la cámara."""
    upd = (
        "v.a = math.clamp((v.particle_age - v.ret) / math.max(0.05, v.sub_t), 0, 1);"
        " v.b = v.a - 1;"
        " v.c = 2 - 2 * v.a;"
        " v.eh = (v.a < 0.5) ? (4 * v.a * v.a * v.a) : (1 - v.c * v.c * v.c / 2);"
        " v.ey = 1 + 2.70158 * v.b * v.b * v.b + 1.70158 * v.b * v.b;"
        " v.f = math.max(0, v.particle_age - v.tc) * (1 - v.sin_caida);"
        " v.der = (v.particle_random_1 - 0.5) * 0.35;"
        " v.flota = v.flota_a * math.sin(v.particle_age * 220 + v.fase) * v.a;"
        " v.sube = v.sube_extra * math.max(0, v.particle_age - v.ret);"
        " v.vib = v.vibra * math.max(0, 1 - v.particle_age / 0.38) * 0.022 * math.sin(v.particle_age * 4200 + v.fase);"
    )
    ren = (
        "v.fr = math.max(0, v.particle_age - v.tc);"
        " v.ent = math.clamp((v.particle_age - v.ret) / math.max(0.01, v.ent_t), 0, 1);"
        " v.alfa = v.ent * math.clamp(1 - v.fr / math.max(0.05, v.dc), 0, 1);"
        " v.pop = math.clamp((v.particle_age - v.ret) / math.max(0.04, v.sub_t * 0.85), 0, 1);"
        " v.pb = v.pop - 1;"
        " v.crec = 0.35 + 0.65 * (1 + 2.2 * v.pb * v.pb * v.pb + 1.2 * v.pb * v.pb);"
        " v.tam = v.esc * v.crec * (1 - 0.22 * math.clamp(v.fr / math.max(0.05, v.dc), 0, 1));"
        " v.brillo = 1 - v.pulso * 0.18 * (0.5 + 0.5 * math.sin(v.particle_age * 420 + v.fase));"
    )
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "fnaf1:letra_ono",
                "basic_render_parameters": {"material": "particles_blend", "texture": "textures/fnaf1/particles/fuente_voz"},
            },
            "components": {
                "minecraft:emitter_rate_instant": {"num_particles": 1},
                "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_point": {"offset": [0, 0, 0]},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "v.vida"},
                "minecraft:particle_initial_speed": 0.0,
                "minecraft:particle_initialization": {"per_update_expression": upd, "per_render_expression": ren},
                "minecraft:particle_motion_parametric": {
                    "relative_position": [
                        "v.sx * v.eh + v.rx * (v.der * v.f + v.vib)",
                        "v.sy * v.ey + v.flota + v.sube - 0.85 * v.f * v.f",
                        "v.sz * v.eh + v.rz * (v.der * v.f + v.vib)",
                    ],
                    "rotation": "(v.particle_random_2 - 0.5) * 160 * v.f + (1 - v.a) * (v.particle_random_3 - 0.5) * 36",
                },
                "minecraft:particle_appearance_billboard": {
                    "size": ["v.tam", "v.tam"],
                    "facing_camera_mode": "rotate_xyz",
                    "uv": {"texture_width": COLS * CELDA, "texture_height": FILAS * CELDA,
                           "uv": ["v.gu", "v.gv"], "uv_size": [CELDA, CELDA]},
                },
                "minecraft:particle_appearance_tinting": {"color": ["v.cr * v.brillo", "v.cg * v.brillo", "v.cb * v.brillo", "v.alfa"]},
            },
        },
    }


MAX_LETRAS_PALABRA = 15
BASE_GLIFO = 160  # 160^3 = 4,096,000 < 2^24 (16,777,216): 100% exacto en float32 de Molang
VOZ_TEXEL_PX = 0.0095 * 16.0  # 0.152 px de modelo por texel del atlas
QUAD_PX = CELDA * VOZ_TEXEL_PX  # 3.648 px de modelo (idéntico al tamaño visual de fnaf1:letra_voz!)

# Colores multiplicativos EXACTOS de la partícula original `fnaf1:letra_voz` (contorno oscuro intacto, sin lavar con overlay!)
COLOR_VOZ_NORMAL = (1.0, 0.96, 0.88)
VARIANTES_TEXTO_FIJO = {
    1: ((1.0, 0.8, 0.28),  "☎ ♪ Ring... Ring... ♪"),
    2: ((0.95, 0.5, 0.44), "☎ Llamada colgada"),
    3: ((0.74, 0.74, 0.76), "☎ Llamada finalizada..."),
}


def _tenido_multiplicativo(crop_rgba, rgb):
    """Replica exactamente el multiplicador RGB de `particle_appearance_tinting` manteniendo el contorno oscuro nítido."""
    arr = np.asarray(crop_rgba, dtype=np.float32).copy()
    arr[:, :, 0] = np.clip(np.round(arr[:, :, 0] * rgb[0]), 0, 255)
    arr[:, :, 1] = np.clip(np.round(arr[:, :, 1] * rgb[1]), 0, 255)
    arr[:, :, 2] = np.clip(np.round(arr[:, :, 2] * rgb[2]), 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def construir_entidad_voz(rp, bp, img_atlas, glifos):
    """Genera la entidad 3D `fnaf1:voz_palabra` (1 entidad por palabra, hasta 15 letras) que rota EN VIVO
    a 60-144 FPS hacia la cámara del jugador (`q.rotation_to_camera(1) + 180 - q.body_y_rotation`) conservando
    idénticos los colores multiplicativos originales y curvas de subida/rebote/flotación/timbre/caída."""
    num_base = len(glifos)
    dir_tex = os.path.join(rp, "textures", "fnaf1", "voz")
    os.makedirs(dir_tex, exist_ok=True)

    # 1. Cortar los glifos base 24x24 con el tinte cálido exacto de la voz normal [1.0, 0.96, 0.88]
    celdas_base = {}
    for i in range(num_base):
        cy, cx = divmod(i, COLS)
        crop = img_atlas.crop((cx * CELDA, cy * CELDA, (cx + 1) * CELDA, (cy + 1) * CELDA))
        celdas_base[i] = crop
        _tenido_multiplicativo(crop, COLOR_VOZ_NORMAL).save(os.path.join(dir_tex, f"g{i}.png"), optimize=True)

    # 1b. Variantes pre-teñidas exactas para timbre (1), colgada (2) y finalizada (3) (~27 PNGs extra, ~3.7 KB)
    variantes_map = {}
    next_idx = num_base
    for modo, (rgb, texto) in VARIANTES_TEXTO_FIJO.items():
        vmap = {}
        for ch in texto:
            if ch in glifos and ch not in vmap:
                base_i = glifos[ch][0]
                vmap[ch] = next_idx
                _tenido_multiplicativo(celdas_base[base_i], rgb).save(os.path.join(dir_tex, f"g{next_idx}.png"), optimize=True)
                next_idx += 1
        variantes_map[str(modo)] = vmap

    num_glifos = next_idx
    assert num_glifos <= BASE_GLIFO, f"Demasiados glifos ({num_glifos} > {BASE_GLIFO})"

    # 2. Entidad BP (`BP/entities/voz_palabra.json`) — 17 propiedades sincronizadas, 0 colisión, sin físicas
    props = {
        "fnaf1:n":    {"type": "int",   "range": [0, MAX_LETRAS_PALABRA], "default": 0,    "client_sync": True},
        "fnaf1:lat0": {"type": "float", "range": [-500.0, 500.0],         "default": 0.0,  "client_sync": True},
        "fnaf1:y":    {"type": "float", "range": [0.0, 64.0],             "default": 5.44, "client_sync": True},
        "fnaf1:tc":   {"type": "float", "range": [0.0, 30.0],             "default": 1.0,  "client_sync": True},
        "fnaf1:esc":  {"type": "float", "range": [0.25, 3.0],             "default": 1.0,  "client_sync": True},
        "fnaf1:modo": {"type": "int",   "range": [0, 3],                  "default": 0,    "client_sync": True},
        "fnaf1:vida": {"type": "float", "range": [0.1, 30.0],             "default": 2.0,  "client_sync": True},
        "fnaf1:t0":   {"type": "float", "range": [0.0, 600.0],            "default": 0.0,  "client_sync": True},
        "fnaf1:seed": {"type": "float", "range": [0.0, 360.0],            "default": 0.0,  "client_sync": True},
    }
    max_pack_g = BASE_GLIFO ** 3 - 1
    for i in range(5):
        props[f"fnaf1:g{i}"] = {"type": "int", "range": [0, max_pack_g], "default": 0, "client_sync": True}
    for i in range(3):
        props[f"fnaf1:w{i}"] = {"type": "int", "range": [0, 1048575], "default": 0, "client_sync": True}

    bp_ent = {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:voz_palabra",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": props,
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_hud", "inanimate"]},
                "minecraft:collision_box": {"width": 0.0, "height": 0.0},
                "minecraft:health": {"value": 1, "max": 1},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:body_rotation_blocked": {},
                "minecraft:fire_immune": {},
            },
        },
    }
    with open(os.path.join(bp, "entities", "voz_palabra.json"), "w", encoding="utf-8") as f:
        json.dump(bp_ent, f, indent=2, ensure_ascii=False)

    # 3. Geometría RP (`RP/models/entity/fnaf1_voz_palabra.geo.json`): pivote + 15 cuadros l0..l14 cara "north"
    half = round(QUAD_PX / 2.0, 4)
    bones = [{"name": "pivote", "pivot": [0, 0, 0]}]
    for k in range(MAX_LETRAS_PALABRA):
        bones.append({
            "name": f"l{k}",
            "parent": "pivote",
            "pivot": [0, 0, 0],
            "cubes": [{
                "origin": [-half, -half, -0.02],
                "size": [round(QUAD_PX, 4), round(QUAD_PX, 4), 0.04],
                "uv": {"north": {"uv": [0, 0], "uv_size": [CELDA, CELDA]}},
            }],
        })
    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.fnaf1_voz_palabra",
                "texture_width": CELDA,
                "texture_height": CELDA,
                "visible_bounds_width": 6,
                "visible_bounds_height": 4,
                "visible_bounds_offset": [0, 1.2, 0],
            },
            "bones": bones,
        }],
    }
    with open(os.path.join(rp, "models", "entity", "fnaf1_voz_palabra.geo.json"), "w", encoding="utf-8") as f:
        json.dump(geo, f, indent=2, ensure_ascii=False)

    # 4. Animación RP (`RP/animations/fnaf1_voz_palabra.animation.json`): cara frontal mirando hacia la cámara (+180°)
    anim_bones = {
        "pivote": {
            "rotation": [0, "q.rotation_to_camera(1) + 180 - q.body_y_rotation", 0],
        }
    }
    for k in range(MAX_LETRAS_PALABRA):
        anim_bones[f"l{k}"] = {
            "position": [f"v.px{k}", f"v.py{k}", round(0.02 * k, 4)],
            "rotation": [0, 0, f"v.rz{k}"],
            "scale": [f"v.sc{k}", f"v.sc{k}", f"v.sc{k}"],
        }
    anim = {
        "format_version": "1.8.0",
        "animations": {
            "animation.fnaf1.voz_palabra": {
                "loop": True,
                "bones": anim_bones,
            }
        },
    }
    with open(os.path.join(rp, "animations", "fnaf1_voz_palabra.animation.json"), "w", encoding="utf-8") as f:
        json.dump(anim, f, indent=2, ensure_ascii=False)

    # 5. Render Controllers (`RP/render_controllers/fnaf1_voz_palabra.render_controllers.json`):
    # overlay negro puro (0,0,0) con alpha `v.osc`: lerp(tex, 0, a) == tex * (1 - a) -> brillo multiplicativo EXACTO!
    arr_g = [f"Texture.g{i}" for i in range(num_glifos)]
    rcs = {}
    for k in range(MAX_LETRAS_PALABRA):
        rcs[f"controller.render.fnaf1_voz_l{k}"] = {
            "arrays": {"textures": {"Array.g": arr_g}},
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}],
            "textures": [f"Array.g[v.g{k}]"],
            "part_visibility": [{"*": False}, {"pivote": True}, {f"l{k}": f"v.vis{k} > 0"}],
            "ignore_lighting": True,
            "overlay_color": {"r": 0.0, "g": 0.0, "b": 0.0, "a": "v.osc"},
        }
    with open(os.path.join(rp, "render_controllers", "fnaf1_voz_palabra.render_controllers.json"), "w", encoding="utf-8") as f:
        json.dump({"format_version": "1.8.0", "render_controllers": rcs}, f, indent=2, ensure_ascii=False)

    # 6. Entidad RP (`RP/entity/voz_palabra.entity.json`): desempaquetado + física exacta a 60-144 FPS
    init_stmts = [
        "v.t_ini = -1;",
        "v.age = -1;",
        "v.n = 0;",
        "v.osc = 0.0;",
    ]
    for k in range(MAX_LETRAS_PALABRA):
        init_stmts += [
            f"v.g{k} = 0;",
            f"v.vis{k} = 0;",
            f"v.px{k} = 0;",
            f"v.py{k} = 0;",
            f"v.rz{k} = 0;",
            f"v.sc{k} = 0;",
        ]

    pre_stmts = [
        "v.n = q.property('fnaf1:n');",
        "v.t_ini = (v.n > 0 && v.t_ini < 0) ? q.life_time : v.t_ini;",
        "v.age = (v.t_ini >= 0) ? (q.life_time - v.t_ini) : -1;",
        "t.modo = q.property('fnaf1:modo');",
        "t.fijo = (t.modo > 0) ? 1 : 0;",
        "t.sin_c = t.fijo;",
        "t.esc = q.property('fnaf1:esc');",
        "t.y = q.property('fnaf1:y');",
        "t.tc0 = q.property('fnaf1:tc');",
        "t.vida = q.property('fnaf1:vida');",
        "t.t0 = q.property('fnaf1:t0');",
        "t.seed = q.property('fnaf1:seed');",
        "t.dc = (t.modo == 0) ? 0.70 : ((t.modo == 2) ? 0.45 : ((t.modo == 3) ? 0.35 : 0.22));",
        "t.tt = math.max(0, v.age) + t.t0;",
        "t.zumba = (t.modo == 1 && ((t.tt < 0.75) || (t.tt > 1.2 && t.tt < 1.95))) ? 1 : 0;",
        "t.vib = t.zumba * 0.192 * math.sin(t.tt * 3600);",
        "t.pulso = (t.modo == 1) ? (0.5 + 0.5 * math.sin(t.tt * 900)) : 0;",
        "v.osc = (t.modo == 1) ? (0.30 * t.pulso) : 0.0;",
    ]
    for i in range(5):
        pre_stmts.append(f"t.gp{i} = q.property('fnaf1:g{i}');")
    for i in range(3):
        pre_stmts.append(f"t.wp{i} = q.property('fnaf1:w{i}');")
    pre_stmts.append("t.cur = q.property('fnaf1:lat0');")

    max_g = num_glifos - 1
    for k in range(MAX_LETRAS_PALABRA):
        gp, gs = divmod(k, 3)
        wp, ws = divmod(k, 5)
        div_g = BASE_GLIFO ** gs
        div_w = 16 ** ws
        ret_k = round(k * 0.028, 4)
        tc_off = round(k * 0.012, 4)
        pre_stmts += [
            f"v.g{k} = math.clamp(math.mod(math.floor(t.gp{gp} / {div_g}), {BASE_GLIFO}), 0, {max_g});",
            f"t.w = math.mod(math.floor(t.wp{wp} / {div_w}), 16);",
            f"t.lx = (t.cur + t.w) * {VOZ_TEXEL_PX} * t.esc;",
            "t.cur = t.cur + t.w * 2;",
            f"t.ret = t.fijo ? 0 : {ret_k};",
            f"t.tc = t.tc0 + {tc_off};",
            "t.el = v.age - t.ret;",
            f"v.vis{k} = (v.n > {k} && v.age >= t.ret && v.age < t.vida) ? 1 : 0;",
            f"t.a = t.fijo ? 1 : math.clamp(t.el / {SUBIDA}, 0, 1);",
            "t.b = t.a - 1;",
            "t.c = 2 - 2 * t.a;",
            "t.eh = (t.a < 0.5) ? (4 * t.a * t.a * t.a) : (1 - t.c * t.c * t.c / 2);",
            "t.ey = 1 + 2.70158 * t.b * t.b * t.b + 1.70158 * t.b * t.b;",
            "t.f = t.sin_c ? 0 : math.max(0, v.age - t.tc);",
            "t.fr = math.max(0, v.age - t.tc);",
            "t.ent = math.clamp(t.el / (t.fijo ? 0.12 : 0.22), 0, 1);",
            "t.sal = math.clamp(1 - t.fr / t.dc, 0, 1);",
            "t.crec = t.fijo ? (t.ent * (0.85 + 0.15 * t.ent)) : (t.ent * (0.55 + 0.45 * math.clamp(t.el / 0.42, 0, 1)));",
            f"v.sc{k} = v.vis{k} ? (t.esc * t.crec * t.sal) : 0;",
            f"v.px{k} = -(t.lx * t.eh + math.sin(t.seed * 3.1 + {k * 97}) * 3.2 * t.f + t.vib);",
            f"v.py{k} = t.y * t.ey + 0.096 * math.sin(v.age * 160 + t.seed + {k * 53}) * t.a - 16.0 * t.f * t.f;",
            f"v.rz{k} = math.sin(t.seed * 7.3 + {k * 131}) * 120 * t.f + (1 - t.a) * math.sin(t.seed * 5.7 + {k * 83}) * 25;",
        ]

    rp_ent = {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:voz_palabra",
                "materials": {"default": "entity_alphatest"},
                "textures": {f"g{i}": f"textures/fnaf1/voz/g{i}" for i in range(num_glifos)},
                "geometry": {"default": "geometry.fnaf1_voz_palabra"},
                "animations": {"anim": "animation.fnaf1.voz_palabra"},
                "scripts": {
                    "initialize": init_stmts,
                    "pre_animation": pre_stmts,
                    "animate": ["anim"],
                },
                "render_controllers": [{f"controller.render.fnaf1_voz_l{k}": f"v.vis{k} > 0"} for k in range(MAX_LETRAS_PALABRA)],
            }
        },
    }
    with open(os.path.join(rp, "entity", "voz_palabra.entity.json"), "w", encoding="utf-8") as f:
        json.dump(rp_ent, f, indent=2, ensure_ascii=False)
    return variantes_map, num_glifos


def construir(R=None, rp=None, bp=None):
    rp = rp or os.path.join(BASE, "mod-fnaf1", "RP")
    bp = bp or os.path.join(BASE, "mod-fnaf1", "BP")
    img, glifos, espacio = atlas()
    ruta_png = os.path.join(rp, "textures", "fnaf1", "particles", "fuente_voz.png")
    os.makedirs(os.path.dirname(ruta_png), exist_ok=True)
    img.save(ruta_png)
    with open(os.path.join(rp, "particles", "fnaf1_letra_voz.particle.json"), "w", encoding="utf-8") as f:
        json.dump(particula(), f, indent=2, ensure_ascii=False)
    with open(os.path.join(rp, "particles", "fnaf1_letra_ono.particle.json"), "w", encoding="utf-8") as f:
        json.dump(particula_onomatopeya(), f, indent=2, ensure_ascii=False)
    variantes, total_g = construir_entidad_voz(rp, bp, img, glifos)
    datos = {
        "celda": CELDA, "cols": COLS, "espacio": espacio, "subida": SUBIDA, "caida": CAIDA,
        "baseGlifo": BASE_GLIFO, "glifos": glifos, "variantes": variantes,
    }
    with open(os.path.join(bp, "scripts", "fuente_voz.js"), "w", encoding="utf-8") as f:
        f.write("// Fuente pixel de los subtítulos 3D de la voz del teléfono (tools/fnaf1_v9_voz3d.py).\n")
        f.write("// glifos: caracter -> [índice de celda en el atlas 16x8 de 24x24 texels, avance en texels]\n")
        f.write("export const FUENTE_VOZ = ")
        f.write(json.dumps(datos, ensure_ascii=False))
        f.write(";\n")
    return total_g


if __name__ == "__main__":
    n = construir()
    print(f"OK voz3d: atlas fuente_voz.png, fnaf1:voz_palabra ({n} glifos 60-144 FPS), fuente_voz.js")
