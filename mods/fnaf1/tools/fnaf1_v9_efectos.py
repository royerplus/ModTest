"""
Efectos v9 de la Oficina: partículas custom + sonidos ambientales ORIGINALES sintetizados.

Partículas (todas con colisión `expire_on_contact` -> nunca atraviesan bloques):
  fnaf1:polvo_luz    motas de polvo flotando en el haz de la lámpara (iluminadas por el mundo)
  fnaf1:chispa       chispazo eléctrico con estela, gravedad y rebote corto
  fnaf1:destello     destello breve del arco eléctrico
  fnaf1:gota         gota de agua cayendo de la tubería
  fnaf1:salpicadura  micro-salpicadura al tocar el piso

Sonidos (.ogg Vorbis, mono 22.05 kHz, generados aquí con numpy + ffmpeg):
  fnaf1.oficina_zumbido   zumbido de red eléctrica/balastro (loop 6.5 s)
  fnaf1.ventilacion_aire  aire de ventilación (loop 8 s)
  fnaf1.chispa            3 variantes de chisporroteo
  fnaf1.tuberia           3 variantes: golpe metálico, crujido, tic-tic de dilatación
  fnaf1.gota              2 variantes de gota
  fnaf1.lampara_parpadeo  zumbido de arco al parpadear la lámpara
"""

import os
import subprocess
import tempfile
import wave

import numpy as np
import imageio_ffmpeg

import fnaf1_v9_tex as T

SR = 22050
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


# ─────────────────────────────────────────────────────────────
# Partículas
# ─────────────────────────────────────────────────────────────

def _particula(ident, textura, material, componentes):
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": ident,
                "basic_render_parameters": {"material": material, "texture": textura},
            },
            "components": componentes,
        },
    }


def particulas(R):
    t_polvo = R.tex_particula("polvo", T.particula_suave(8).imagen())
    t_chispa = R.tex_particula("chispa", T.particula_chispa(8).imagen())
    t_gota = R.tex_particula("gota", T.particula_gota(8).imagen())
    uv8 = {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}
    vida = "(v.particle_age / v.particle_lifetime)"

    R.rp["particles/fnaf1_polvo_luz.particle.json"] = _particula("fnaf1:polvo_luz", t_polvo, "particles_blend", {
        "minecraft:emitter_rate_steady": {"spawn_rate": 5, "max_particles": 24},
        "minecraft:emitter_lifetime_once": {"active_time": 3.2},
        "minecraft:emitter_shape_box": {"offset": [0, 0, 0], "half_dimensions": [0.9, 0.72, 0.4], "surface_only": False},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(3.8, 6.0)"},
        "minecraft:particle_initial_speed": 0.0,
        "minecraft:particle_motion_dynamic": {
            "linear_acceleration": [
                "math.sin(v.particle_age * 47.0 + v.particle_random_1 * 360.0) * 0.022",
                "-0.0035 + v.particle_random_2 * 0.006",
                "math.cos(v.particle_age * 39.0 + v.particle_random_3 * 360.0) * 0.022",
            ],
            "linear_drag_coefficient": 0.7,
        },
        "minecraft:particle_motion_collision": {"collision_radius": 0.01, "expire_on_contact": True},
        "minecraft:particle_appearance_billboard": {
            "size": ["0.011 + v.particle_random_4 * 0.012", "0.011 + v.particle_random_4 * 0.012"],
            "facing_camera_mode": "rotate_xyz", "uv": uv8},
        "minecraft:particle_appearance_tinting": {"color": [1.0, 0.93, 0.78, f"0.55 * math.sin(180.0 * {vida})"]},
        "minecraft:particle_appearance_lighting": {},
    })

    R.rp["particles/fnaf1_chispa.particle.json"] = _particula("fnaf1:chispa", t_chispa, "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": "math.random_integer(7, 14)"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_sphere": {"radius": 0.04, "direction": "outwards", "surface_only": False},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.25, 0.65)"},
        "minecraft:particle_initial_speed": "math.random(1.1, 2.7)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -11.0, 0], "linear_drag_coefficient": 1.4},
        "minecraft:particle_motion_collision": {"collision_radius": 0.015, "coefficient_of_restitution": 0.25,
                                                "collision_drag": 4.0, "expire_on_contact": False},
        "minecraft:particle_appearance_billboard": {
            "size": [0.014, f"0.022 + 0.05 * (1.0 - {vida})"],
            "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "derive_from_velocity", "min_speed_threshold": 0.01},
            "uv": uv8},
        "minecraft:particle_appearance_tinting": {"color": [
            1.0, f"1.0 - 0.45 * {vida}", f"0.85 - 0.8 * {vida}", f"1.0 - {vida}"]},
    })

    R.rp["particles/fnaf1_destello.particle.json"] = _particula("fnaf1:destello", t_polvo, "particles_add", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {"offset": [0, 0, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.09},
        "minecraft:particle_initial_speed": 0.0,
        "minecraft:particle_appearance_billboard": {"size": [0.16, 0.16], "facing_camera_mode": "rotate_xyz", "uv": uv8},
        "minecraft:particle_appearance_tinting": {"color": [0.85, 0.92, 1.0, f"1.0 - {vida}"]},
    })

    R.rp["particles/fnaf1_gota.particle.json"] = _particula("fnaf1:gota", t_gota, "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": 1},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {"offset": [0, 0, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 2.0},
        "minecraft:particle_initial_speed": 0.0,
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -13.0, 0], "linear_drag_coefficient": 0.1},
        "minecraft:particle_motion_collision": {"collision_radius": 0.02, "expire_on_contact": True},
        "minecraft:particle_appearance_billboard": {"size": [0.028, 0.05], "facing_camera_mode": "lookat_y", "uv": uv8},
        "minecraft:particle_appearance_tinting": {"color": [0.78, 0.88, 0.95, 0.85]},
        "minecraft:particle_appearance_lighting": {},
    })

    R.rp["particles/fnaf1_salpicadura.particle.json"] = _particula("fnaf1:salpicadura", t_gota, "particles_alpha", {
        "minecraft:emitter_rate_instant": {"num_particles": "math.random_integer(4, 7)"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_disc": {"offset": [0, 0.03, 0], "radius": 0.03, "plane_normal": [0, 1, 0], "direction": "outwards"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "math.random(0.2, 0.35)"},
        "minecraft:particle_initial_speed": "math.random(0.5, 0.9)",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -9.0, 0]},
        "minecraft:particle_motion_collision": {"collision_radius": 0.01, "expire_on_contact": True},
        "minecraft:particle_appearance_billboard": {"size": [0.014, 0.014], "facing_camera_mode": "rotate_xyz", "uv": uv8},
        "minecraft:particle_appearance_tinting": {"color": [0.8, 0.9, 0.96, f"0.8 * (1.0 - {vida})"]},
        "minecraft:particle_appearance_lighting": {},
    })


# ─────────────────────────────────────────────────────────────
# Síntesis de audio (todo original)
# ─────────────────────────────────────────────────────────────

def _t(seg):
    return np.arange(int(SR * seg)) / SR


def _env(n, ataque=0.005, caida=0.2):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(ataque, 1e-4)) * np.exp(-t / max(caida, 1e-4))


def _fade(x, fin=0.25, fout=0.25):
    n = len(x)
    a, b = int(SR * fin), int(SR * fout)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def _filtro_paso(x, corte_hz, alto=False):
    """Filtro de un polo (suave) sin dependencias externas."""
    rc = 1.0 / (2 * np.pi * corte_hz)
    dt = 1.0 / SR
    a = dt / (rc + dt)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc)
        y[i] = acc
    return x - y if alto else y


def _norm(x, pico=0.8):
    m = np.max(np.abs(x)) + 1e-9
    return (x / m * pico).astype(np.float32)


def zumbido_oficina():
    t = _t(6.5)
    rng = np.random.default_rng(11)
    hum = (0.55 * np.sin(2 * np.pi * 120 * t) + 0.32 * np.sin(2 * np.pi * 240 * t + 0.4)
           + 0.16 * np.sin(2 * np.pi * 360 * t + 1.1) + 0.08 * np.sin(2 * np.pi * 480 * t + 2.0)
           + 0.05 * np.sin(2 * np.pi * 60 * t))
    hum *= 0.9 + 0.1 * np.sin(2 * np.pi * 0.37 * t)
    ruido = _filtro_paso(_filtro_paso(rng.normal(0, 1, len(t)), 2600), 500, alto=True)
    buzz = ruido * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 60 * t))) * 0.22
    return _fade(_norm(hum + buzz, 0.55), 0.25, 0.25)


def ventilacion_aire():
    t = _t(8.0)
    rng = np.random.default_rng(12)
    marron = np.cumsum(rng.normal(0, 1, len(t)))
    marron -= _filtro_paso(marron, 0.8)
    aire = _filtro_paso(marron, 420)
    aire *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.21 * t + 0.6) * np.sin(2 * np.pi * 0.07 * t)
    tono = 0.05 * np.sin(2 * np.pi * 93 * t)
    return _fade(_norm(aire + tono, 0.45), 0.4, 0.4)


def chispa(seed):
    rng = np.random.default_rng(seed)
    dur = rng.uniform(0.35, 0.6)
    n = int(SR * dur)
    x = np.zeros(n)
    k = 0
    while k < n:
        k += int(rng.exponential(SR * 0.012))
        if k >= n:
            break
        largo = int(SR * rng.uniform(0.001, 0.006))
        seg = rng.normal(0, 1, min(largo, n - k)) * rng.uniform(0.3, 1.0)
        x[k:k + len(seg)] += seg * np.exp(-np.arange(len(seg)) / (SR * 0.002))
    zap_n = int(SR * 0.09)
    zt = np.arange(zap_n) / SR
    zap = rng.normal(0, 1, zap_n) * np.exp(-zt / 0.025) + 0.6 * np.sin(2 * np.pi * (3200 - 9000 * zt) * zt) * np.exp(-zt / 0.03)
    x[:zap_n] += zap
    x = _filtro_paso(x, 900, alto=True)
    x *= np.exp(-np.arange(n) / (SR * dur * 0.45))
    return _norm(x, 0.85)


def tuberia(tipo):
    rng = np.random.default_rng(30 + tipo)
    if tipo == 0:   # golpe metálico resonante
        t = _t(1.8)
        modos = [(118, 0.9, 0.5), (271, 0.6, 0.35), (433, 0.45, 0.28), (692, 0.3, 0.2), (1013, 0.2, 0.12)]
        x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in modos)
        x += 0.8 * np.sin(2 * np.pi * 55 * t) * np.exp(-t / 0.08)
        x += rng.normal(0, 1, len(t)) * np.exp(-t / 0.01) * 0.4
        return _norm(_fade(x, 0.0, 0.3), 0.8)
    if tipo == 1:   # crujido por fricción (stick-slip)
        t = _t(1.6)
        x = np.zeros(len(t))
        k = 0
        periodo = SR / 38.0
        while k < len(t):
            frac = k / len(t)
            k += int(periodo * (1.0 + 0.6 * np.sin(frac * 6.0)) * rng.uniform(0.8, 1.2))
            if k >= len(t):
                break
            m = min(int(SR * 0.012), len(t) - k)
            tt = np.arange(m) / SR
            x[k:k + m] += np.sin(2 * np.pi * rng.uniform(380, 520) * tt) * np.exp(-tt / 0.004)
        x *= np.sin(np.pi * np.arange(len(t)) / len(t)) ** 0.7
        return _norm(_filtro_paso(x, 2400), 0.7)
    t = _t(1.4)     # tic-tic de dilatación térmica
    x = np.zeros(len(t))
    for k, inst in enumerate(sorted(rng.uniform(0.05, 1.25, 6))):
        i = int(inst * SR)
        m = min(int(SR * 0.05), len(t) - i)
        tt = np.arange(m) / SR
        x[i:i + m] += (np.sin(2 * np.pi * 1850 * tt) + 0.5 * np.sin(2 * np.pi * 3100 * tt)) * np.exp(-tt / 0.006) * rng.uniform(0.5, 1.0)
    return _norm(x, 0.65)


def gota(seed):
    rng = np.random.default_rng(seed)
    t = _t(0.45)
    f0 = rng.uniform(780, 1050)
    plink = np.sin(2 * np.pi * (f0 * t + 1400 * t * t)) * np.exp(-t / 0.035)
    splash = _filtro_paso(rng.normal(0, 1, len(t)), 1500, alto=True) * np.exp(-t / 0.012) * 0.35
    eco = np.zeros(len(t))
    d = int(SR * 0.06)
    eco[d:] = plink[:-d] * 0.25
    return _norm(plink + splash + eco, 0.7)


def lampara_parpadeo():
    t = _t(0.55)
    rng = np.random.default_rng(40)
    arco = (np.sin(2 * np.pi * 120 * t) + 0.6 * np.sin(2 * np.pi * 240 * t) + 0.35 * np.sign(np.sin(2 * np.pi * 120 * t)))
    corte = (rng.random(len(t) // 400 + 1) > 0.35).repeat(400)[:len(t)].astype(float)
    ruido = rng.normal(0, 1, len(t)) * 0.4
    x = (arco + ruido) * corte * np.exp(-t / 0.3)
    return _norm(_fade(x, 0.01, 0.08), 0.6)


def _a_ogg(muestras, ruta_ogg, tmp):
    wav = os.path.join(tmp, os.path.basename(ruta_ogg) + ".wav")
    pcm = np.clip(muestras * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    os.makedirs(os.path.dirname(ruta_ogg), exist_ok=True)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "4", ruta_ogg], check=True)


def sonidos(R, rp_dir):
    """Genera los .ogg y devuelve las definiciones para sound_definitions.json."""
    lote = {
        "oficina_zumbido": [zumbido_oficina()],
        "ventilacion_aire": [ventilacion_aire()],
        "chispa": [chispa(21), chispa(22), chispa(23)],
        "tuberia": [tuberia(0), tuberia(2)],
        "gota": [gota(51), gota(52)],
        "lampara_parpadeo": [lampara_parpadeo()],
    }
    config = {
        "oficina_zumbido": ("ambient", 9.5, 56.0, 0.55),
        "ventilacion_aire": ("ambient", 9.5, 56.0, 0.5),
        "chispa": ("block", 1.0, 16.0, 0.8),
        "tuberia": ("ambient", 2.0, 26.0, 0.75),
        "gota": ("ambient", 1.0, 12.0, 0.6),
        "lampara_parpadeo": ("block", 1.0, 16.0, 0.7),
    }
    defs = {}
    with tempfile.TemporaryDirectory() as tmp:
        for nombre, variantes in lote.items():
            archivos = []
            for i, x in enumerate(variantes):
                base = nombre if len(variantes) == 1 else f"{nombre}_{i + 1}"
                ruta = os.path.join(rp_dir, "sounds", "fnaf1", "oficina", base + ".ogg")
                _a_ogg(x, ruta, tmp)
                archivos.append({"name": f"sounds/fnaf1/oficina/{base}", "volume": config[nombre][3], "load_on_low_memory": True})
            cat, dmin, dmax, _ = config[nombre]
            defs[f"fnaf1.{nombre}"] = {"category": cat, "min_distance": dmin, "max_distance": dmax, "sounds": archivos}
    return defs


def construir_efectos(R):
    particulas(R)
    R.sonidos_pendientes = True
