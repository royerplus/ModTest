"""
Generador de Atmósfera Dual (Terror en Cámaras Cercanas + Modo Alegre Pre-Juego) para mod-fnaf1:
  1. Nieblas de profundidad exacta en `RP/fogs/`:
     - `fnaf1:cam_esquina_fog`      (CAM 2B / CAM 4B apagada: fondo negro 3.2..9.4b -> oculta CAM 2A/4A al 100%!)
     - `fnaf1:cam_esquina_luz_fog`  (CAM 2B / CAM 4B con luz: ilumina la esquina 5.2..11.0b manteniendo fondo oscuro!)
     - `fnaf1:cam_pasillo_fog`      (CAM 2A / CAM 4A apagada: profundidad tenebrosa 5.5..15.5b)
     - `fnaf1:cam_pasillo_luz_fog`  (CAM 2A / CAM 4A con luz: 8.5..19.5b)
     - `fnaf1:dia_fog`              (Ambiente cálido, brillante y alegre antes de empezar la noche)
  2. Música tranquila y alegre pre-juego (`RP/sounds/fnaf1/day_lobby_music.ogg` -> `fnaf1.day_lobby_music`):
     - Loop limpio de ~28.8 s (96 BPM, Do mayor cálido): marimba amaderada + piano eléctrico suave +
       bajo pizzicato acogedor + destellos suaves de glockenspiel (pizzería familiar abierta de día!)
  3. Efectos visuales de luz alegre (`RP/particles/` + texturas PNG):
     - `fnaf1:luz_alegre`          Motes cálidos dorado-crema flotando en los haces de luz de día
     - `fnaf1:destello_escenario`  Destellos festivos suaves de colores cálidos en el Show Stage y comedor
"""

import json
import os
import subprocess
import tempfile
import wave

import imageio_ffmpeg
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
RP = os.path.join(MOD, "RP")
FOG_DIR = os.path.join(RP, "fogs")
PART_DIR = os.path.join(RP, "particles")
PTEX_DIR = os.path.join(RP, "textures", "fnaf1", "particles")
SND_DIR = os.path.join(RP, "sounds", "fnaf1")

SR = 22050
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


# ─────────────────────────────────────────────────────────────
# 1. NIEBLAS DE CÁMARAS CERCANAS (OSCURIDAD PROFUNDA) Y DÍA ALEGRE
# ─────────────────────────────────────────────────────────────

def build_fogs():
    fogs = {
        # CAM 2B y CAM 4B (las cámaras más cercanas a la oficina — fieles al FNAF 1 real):
        # 1.6..7.2 bloques -> la esquina (4..6.5b) se distingue tenebrosamente, pero el fondo del pasillo
        # (CAM 2A/4A) queda 100% tragado por negro absoluto (#010103); los animatrónicos emergen desde la oscuridad!
        "fnaf1_cam_esquina_fog.json": ("fnaf1:cam_esquina_fog", 1.6, 7.2, "#010103"),
        "fnaf1_cam_esquina_luz_fog.json": ("fnaf1:cam_esquina_luz_fog", 3.2, 8.6, "#020205"),
        # CAM 2A y CAM 4A (pasillos al frente): ocultan el extremo de CAM 2B/4B en oscuridad profunda (2.8..11.2b)
        "fnaf1_cam_pasillo_fog.json": ("fnaf1:cam_pasillo_fog", 2.8, 11.2, "#010103"),
        "fnaf1_cam_pasillo_luz_fog.json": ("fnaf1:cam_pasillo_luz_fog", 4.8, 13.0, "#030306"),
        # Modo día alegre antes de iniciar la noche: cálido, amplio y luminoso
        "fnaf1_dia_fog.json": ("fnaf1:dia_fog", 30.0, 92.0, "#FFF3D6"),
    }
    for fname, (ident, start, end, col) in fogs.items():
        write_json(os.path.join(FOG_DIR, fname), {
            "format_version": "1.16.100",
            "minecraft:fog_settings": {
                "description": {"identifier": ident},
                "distance": {
                    "air": {
                        "fog_start": start,
                        "fog_end": end,
                        "fog_color": col,
                        "render_distance_type": "fixed",
                    }
                },
            },
        })
    print(f"OK: {len(fogs)} archivos de niebla creados en RP/fogs/")


# ─────────────────────────────────────────────────────────────
# 2. MÚSICA TRANQUILA Y ALEGRE PRE-JUEGO (`fnaf1.day_lobby_music`)
# ─────────────────────────────────────────────────────────────

def _midi_hz(m):
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def _reverb(x, delays_ms=(44, 92, 162, 248), decays=(0.30, 0.20, 0.13, 0.08)):
    # Reverb circular: envuelve los ecos del final hacia el inicio para un loop 100% continuo sin hueco!
    y = x.copy()
    for dms, dec in zip(delays_ms, decays):
        d = int(SR * dms / 1000.0)
        if 0 < d < len(y):
            y += np.roll(x, d) * dec
    return y


def _add_note(buf, t0, freq, dur, amp, timbre="marimba"):
    n_tot = len(buf)
    i0 = int(t0 * SR)
    tail = 0.55 if timbre in ("epiano", "bell") else 0.28
    m = min(int((dur + tail) * SR), n_tot)
    if m <= 0 or i0 < 0:
        return
    tt = np.arange(m, dtype=np.float64) / SR
    if timbre == "marimba":
        # Madera cálida y alegre: fundamental + 4to armónico breve
        sig = (np.sin(2 * np.pi * freq * tt) +
               0.24 * np.sin(2 * np.pi * freq * 4.0 * tt) * np.exp(-tt / 0.045) +
               0.09 * np.sin(2 * np.pi * freq * 2.0 * tt) * np.exp(-tt / 0.12))
        env = (1.0 - np.exp(-tt / 0.004)) * np.exp(-tt / max(0.18, dur * 0.95))
    elif timbre == "epiano":
        # Piano eléctrico cálido tipo Rhodes (acordes suaves acogedores)
        trem = 1.0 + 0.05 * np.sin(2 * np.pi * 4.2 * tt)
        sig = (np.sin(2 * np.pi * freq * tt) +
               0.28 * np.sin(2 * np.pi * freq * 2.0 * tt) * np.exp(-tt / 0.35) +
               0.10 * np.sin(2 * np.pi * freq * 3.0 * tt) * np.exp(-tt / 0.14)) * trem
        att = 1.0 - np.exp(-tt / 0.014)
        rel = np.where(tt < dur, np.exp(-tt / 1.4), np.exp(-dur / 1.4) * np.exp(-(tt - dur) / 0.20))
        env = att * rel
    elif timbre == "bass":
        # Contrabajo pizzicato dulce y redondo
        sig = np.sin(2 * np.pi * freq * tt) + 0.32 * np.sin(2 * np.pi * freq * 2.0 * tt) * np.exp(-tt / 0.14)
        env = (1.0 - np.exp(-tt / 0.008)) * np.exp(-tt / max(0.24, dur * 0.85))
    else:  # bell / glockenspiel suave
        sig = (np.sin(2 * np.pi * freq * tt) +
               0.30 * np.sin(2 * np.pi * freq * 2.76 * tt) * np.exp(-tt / 0.12))
        env = (1.0 - np.exp(-tt / 0.003)) * np.exp(-tt / 0.42)
    nota = sig * env * amp
    fin = i0 + m
    if fin <= n_tot:
        buf[i0:fin] += nota
    else:
        # Envolver la cola de la última nota al compás 0 -> loop musical exacto sin pausa al reiniciar!
        p1 = n_tot - i0
        buf[i0:] += nota[:p1]
        buf[:m - p1] += nota[p1:]


def synth_day_lobby_music():
    """
    Melodía original cálida, alegre y relajante de pizzería familiar abierta de día (28.8 s, 100 BPM = 12 compases de 4/4).
    Progresión soleada en Do Mayor: C - G - Am - F | C - F - Dm7 - G7 | C - Em - F - G7
    """
    beat = 0.60  # 100 BPM relajado
    total_beats = 48  # 12 compases exactos = 28.80 s
    total_sec = total_beats * beat
    buf = np.zeros(int(SR * total_sec), dtype=np.float64)

    # Acordes cálidos (1 compás = 4 beats)
    chords = [
        (0,  [60, 64, 67, 72], 48),  # C
        (4,  [59, 62, 67, 71], 43),  # G
        (8,  [57, 60, 64, 69], 45),  # Am
        (12, [53, 57, 60, 65], 41),  # F
        (16, [60, 64, 67, 72], 48),  # C
        (20, [53, 57, 60, 65], 41),  # F
        (24, [57, 60, 62, 65], 50),  # Dm7
        (28, [55, 59, 62, 65], 43),  # G7
        (32, [60, 64, 67, 72], 48),  # C
        (36, [59, 64, 67, 71], 52),  # Em
        (40, [53, 57, 60, 65], 41),  # F
        (44, [55, 59, 62, 67], 43),  # G
    ]
    for b0, notes, bass_n in chords:
        # Acorde sostenido en piano eléctrico (beat 0) + acento suave en beat 2.5
        for n in notes:
            _add_note(buf, b0 * beat, _midi_hz(n), 2.1 * beat, 0.11, "epiano")
            _add_note(buf, (b0 + 2.5) * beat, _midi_hz(n), 1.3 * beat, 0.075, "epiano")
        # Bajo caminante alegre y tranquilo (beats 0, 2, 3)
        _add_note(buf, b0 * beat, _midi_hz(bass_n), 1.4 * beat, 0.26, "bass")
        _add_note(buf, (b0 + 2.0) * beat, _midi_hz(bass_n + 7), 0.9 * beat, 0.20, "bass")
        _add_note(buf, (b0 + 3.0) * beat, _midi_hz(bass_n + 4 if bass_n in (48, 43, 41) else bass_n + 3), 0.8 * beat, 0.16, "bass")

    # Melodía principal juguetona y serena en marimba cálida
    melody = [
        # Frase 1 (C - G - Am - F)
        (0.0, 72, 0.8), (1.0, 76, 0.8), (2.0, 79, 1.0), (3.0, 76, 0.7), (3.5, 74, 0.6),
        (4.0, 74, 1.2), (5.5, 71, 0.7), (6.5, 74, 1.2),
        (8.0, 72, 0.9), (9.0, 76, 0.9), (10.0, 72, 0.8), (11.0, 69, 0.9),
        (12.0, 69, 1.0), (13.0, 72, 0.9), (14.0, 74, 1.5),
        # Frase 2 (C - F - Dm7 - G7)
        (16.0, 76, 0.9), (17.0, 79, 0.9), (18.0, 84, 1.1), (19.0, 81, 0.8),
        (20.0, 81, 1.0), (21.0, 79, 0.8), (22.0, 77, 0.9), (23.0, 76, 0.9),
        (24.0, 74, 0.9), (25.0, 77, 0.9), (26.0, 76, 0.8), (27.0, 74, 0.8),
        (28.0, 74, 1.4), (30.0, 71, 0.8), (31.0, 74, 0.8),
        # Frase 3 (C - Em - F - G -> resuelve suave al inicio)
        (32.0, 76, 0.9), (33.0, 72, 0.8), (34.0, 79, 1.1), (35.0, 76, 0.8),
        (36.0, 79, 1.0), (37.0, 76, 0.8), (38.0, 74, 0.9), (39.0, 71, 0.9),
        (40.0, 72, 0.9), (41.0, 74, 0.9), (42.0, 76, 1.0), (43.0, 77, 0.8),
        (44.0, 74, 1.3), (46.0, 71, 0.9), (47.0, 74, 0.8),
    ]
    for b, note, dur in melody:
        _add_note(buf, b * beat, _midi_hz(note), dur * beat, 0.30, "marimba")

    # Destellos dulces de glockenspiel en los compases clave (sensación luminosa y feliz!)
    bells = [
        (2.0, 84), (6.5, 86), (10.0, 88), (14.0, 89),
        (18.0, 88), (22.0, 89), (26.0, 86), (30.0, 83),
        (34.0, 88), (38.0, 86), (42.0, 84), (46.0, 86),
    ]
    for b, note in bells:
        _add_note(buf, b * beat, _midi_hz(note), 0.9 * beat, 0.12, "bell")

    buf = _reverb(buf)
    # Loop circular sin hueco: solo micro-suavizado de 6 ms en el corte para evitar clics bajo `playMusic({ loop: true })`
    ni = int(SR * 0.006)
    buf[:ni] *= np.linspace(0.0, 1.0, ni)
    buf[-ni:] *= np.linspace(1.0, 0.0, ni)
    peak = float(np.max(np.abs(buf))) + 1e-9
    buf = (buf / peak) * 0.76

    os.makedirs(SND_DIR, exist_ok=True)
    out_ogg = os.path.join(SND_DIR, "day_lobby_music.ogg")
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = os.path.join(tmp, "day_lobby_music.wav")
        pcm = np.clip(buf * 32767.0, -32768, 32767).astype(np.int16)
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", wav_path, "-c:a", "libvorbis", "-q:a", "4", out_ogg], check=True)

    sd_path = os.path.join(RP, "sounds", "sound_definitions.json")
    sd = json.load(open(sd_path, "r", encoding="utf-8"))
    # Formato oficial de Mojang (`bedrock-samples/resource_pack/sounds/sound_definitions.json`) para `player.playMusic(..., { loop: true })`
    sd.setdefault("sound_definitions", {})["fnaf1.day_lobby_music"] = {
        "category": "music",
        "max_distance": None,
        "min_distance": None,
        "sounds": [
            {
                "allow_concurrent_streaming": False,
                "is3D": False,
                "load_on_low_memory": True,
                "name": "sounds/fnaf1/day_lobby_music",
                "stream": True,
                "volume": 0.85,
            }
        ],
    }
    write_json(sd_path, sd)
    print(f"OK: day_lobby_music.ogg ({total_sec:.1f}s) generado y registrado como fnaf1.day_lobby_music")


# ─────────────────────────────────────────────────────────────
# 3. PARTÍCULAS DE EFECTOS DE LUZ ALEGRE PRE-JUEGO
# ─────────────────────────────────────────────────────────────

def build_cheerful_particles():
    os.makedirs(PTEX_DIR, exist_ok=True)

    # Textura 1: Orbe/estrella luminosa cálida (16x16 RGBA suave) para `fnaf1:luz_alegre`
    sz = 16
    yy, xx = np.mgrid[0:sz, 0:sz]
    dx = (xx - 7.5) / 7.5
    dy = (yy - 7.5) / 7.5
    r = np.hypot(dx, dy)
    # Brillo suave + cruz estelar sutil
    core = np.exp(-r * r * 5.5)
    cross = np.exp(-(np.abs(dx) * 8.0 + np.abs(dy) * 1.4)) + np.exp(-(np.abs(dy) * 8.0 + np.abs(dx) * 1.4))
    alpha = np.clip((core * 0.92 + cross * 0.38) * 255.0, 0, 255)
    rgba = np.zeros((sz, sz, 4), dtype=np.uint8)
    rgba[:, :, 0] = 255
    rgba[:, :, 1] = 248
    rgba[:, :, 2] = 216
    rgba[:, :, 3] = alpha.astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(os.path.join(PTEX_DIR, "luz_alegre.png"))

    # Partícula 1: `fnaf1:luz_alegre` — Motas cálidas luminosas flotando en haces de luz diurna
    write_json(os.path.join(PART_DIR, "fnaf1_luz_alegre.particle.json"), {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "fnaf1:luz_alegre",
                "basic_render_parameters": {
                    "material": "particles_blend",
                    "texture": "textures/fnaf1/particles/luz_alegre",
                },
            },
            "components": {
                "minecraft:emitter_rate_steady": {
                    "spawn_rate": 4,
                    "max_particles": 18,
                },
                "minecraft:emitter_lifetime_once": {"active_time": 2.4},
                "minecraft:emitter_shape_box": {
                    "offset": [0, 0, 0],
                    "half_dimensions": [1.8, 0.7, 1.8],
                    "direction": [0, 1, 0],
                },
                "minecraft:particle_lifetime_expression": {"max_lifetime": "1.6 + v.particle_random_1 * 1.1"},
                "minecraft:particle_initial_speed": "0.14 + v.particle_random_2 * 0.12",
                "minecraft:particle_motion_dynamic": {
                    "linear_acceleration": [
                        "(v.particle_random_3 - 0.5) * 0.12",
                        0.06,
                        "(v.particle_random_4 - 0.5) * 0.12",
                    ],
                    "linear_drag_coefficient": 1.2,
                },
                "minecraft:particle_appearance_billboard": {
                    "size": [
                        "(0.055 + v.particle_random_2 * 0.045) * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                        "(0.055 + v.particle_random_2 * 0.045) * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                    ],
                    "facing_camera_mode": "rotate_xyz",
                },
                "minecraft:particle_appearance_tinting": {
                    "color": [
                        1.0,
                        "0.92 + 0.06 * v.particle_random_1",
                        "0.68 + 0.18 * v.particle_random_2",
                        "0.62 * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                    ]
                },
            },
        },
    })

    # Partícula 2: `fnaf1:destello_escenario` — Chispitas festivas alegres en el Show Stage y Comedor!
    write_json(os.path.join(PART_DIR, "fnaf1_destello_escenario.particle.json"), {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": "fnaf1:destello_escenario",
                "basic_render_parameters": {
                    "material": "particles_blend",
                    "texture": "textures/fnaf1/particles/luz_alegre",
                },
            },
            "components": {
                "minecraft:emitter_rate_steady": {
                    "spawn_rate": 5,
                    "max_particles": 24,
                },
                "minecraft:emitter_lifetime_once": {"active_time": 2.4},
                "minecraft:emitter_shape_box": {
                    "offset": [0, 0, 0],
                    "half_dimensions": [3.5, 0.9, 2.2],
                    "direction": [0, -0.3, 0],
                },
                "minecraft:particle_lifetime_expression": {"max_lifetime": "1.4 + v.particle_random_1 * 1.0"},
                "minecraft:particle_initial_speed": "0.18 + v.particle_random_2 * 0.14",
                "minecraft:particle_motion_dynamic": {
                    "linear_acceleration": [
                        "math.sin(v.particle_age * 240 + v.particle_random_3 * 360) * 0.25",
                        -0.08,
                        "math.cos(v.particle_age * 210 + v.particle_random_4 * 360) * 0.25",
                    ],
                    "linear_drag_coefficient": 1.6,
                },
                "minecraft:particle_appearance_billboard": {
                    "size": [
                        "(0.065 + v.particle_random_2 * 0.04) * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                        "(0.065 + v.particle_random_2 * 0.04) * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                    ],
                    "facing_camera_mode": "rotate_xyz",
                },
                "minecraft:particle_appearance_tinting": {
                    "color": [
                        "v.particle_random_3 < 0.33 ? 1.0 : (v.particle_random_3 < 0.66 ? 0.55 : 1.0)",
                        "v.particle_random_3 < 0.33 ? 0.88 : (v.particle_random_3 < 0.66 ? 0.90 : 0.62)",
                        "v.particle_random_3 < 0.33 ? 0.38 : (v.particle_random_3 < 0.66 ? 1.0 : 0.78)",
                        "0.72 * math.sin((v.particle_age / v.particle_lifetime) * 180)",
                    ]
                },
            },
        },
    })
    print("OK: Particulas fnaf1:luz_alegre y fnaf1:destello_escenario generadas")


if __name__ == "__main__":
    build_fogs()
    synth_day_lobby_music()
    build_cheerful_particles()
