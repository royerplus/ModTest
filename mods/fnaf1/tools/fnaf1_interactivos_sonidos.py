"""
Sintetizador de sonidos interactivos para peluches (4 sonidos bonitos únicos) y maquinitas arcade (3 juegos 8-bit).
Genera .ogg limpios en RP/sounds/fnaf1/interactivos/ y los registra en RP/sounds/sound_definitions.json.
"""
import json
import os
import subprocess
import tempfile
import wave

import imageio_ffmpeg
import numpy as np

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RP = os.path.join(BASE, "mod-fnaf1", "RP")
OUT_DIR = os.path.join(RP, "sounds", "fnaf1", "interactivos")
SDEF = os.path.join(RP, "sounds", "sound_definitions.json")
SR = 24000


def _save_ogg(sig, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sig = np.asarray(sig, dtype=np.float32)
    peak = float(np.max(np.abs(sig))) + 1e-6
    if peak > 0.92:
        sig = sig * (0.92 / peak)
    pcm = np.clip(sig * 32767.0, -32768, 32767).astype(np.int16)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_p = tf.name
    try:
        with wave.open(wav_p, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())
        subprocess.run(
            [FFMPEG, "-y", "-v", "error", "-i", wav_p, "-c:a", "libvorbis", "-q:a", "4", path],
            check=True,
        )
    finally:
        if os.path.exists(wav_p):
            os.remove(wav_p)


def _plush_puff(n, seed):
    """Pequeño 'plaf' suave de felpa aplastándose."""
    rng = np.random.default_rng(seed)
    t = np.arange(n, dtype=np.float32) / SR
    noise = rng.normal(0, 1, n).astype(np.float32)
    # Suavizado pasa-bajos simple
    k = np.exp(-np.arange(18) / 4.5).astype(np.float32)
    k /= k.sum()
    soft = np.convolve(noise, k, mode="same")
    env = np.exp(-t * 36.0) * (1.0 - np.exp(-t * 280.0))
    thump = np.sin(2 * np.pi * (145.0 * np.exp(-t * 14.0)) * t) * np.exp(-t * 28.0)
    return 0.24 * soft * env + 0.26 * thump


def _squeak(dur, f0, f1, f2, seed, harmonics=(1.0, 0.35, 0.14), double_chirp=False):
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur, 1e-4)
    # Curva suave f0 -> f1 (pico) -> f2
    freq = np.where(u < 0.42, f0 + (f1 - f0) * np.sin((u / 0.42) * np.pi * 0.5),
                    f1 + (f2 - f1) * ((u - 0.42) / 0.58))
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    wave_s = np.zeros(n, dtype=np.float32)
    for h_idx, amp in enumerate(harmonics, start=1):
        wave_s += amp * np.sin(phase * h_idx)
    env = np.sin(np.clip(u, 0, 1) * np.pi) ** 0.7 * np.exp(-u * 1.15)
    out = 0.58 * wave_s * env + _plush_puff(n, seed)
    if double_chirp:
        # Segundo gorjeo chiquito muy tierno (Chica!)
        d2 = int(SR * 0.12)
        t2 = np.arange(d2, dtype=np.float32) / SR
        u2 = t2 / 0.12
        fr2 = (f1 * 1.05) + (f1 * 0.30) * np.sin(u2 * np.pi)
        ph2 = 2.0 * np.pi * np.cumsum(fr2) / SR
        ch2 = (0.45 * np.sin(ph2) + 0.15 * np.sin(2 * ph2)) * (np.sin(u2 * np.pi) ** 0.8)
        off = int(SR * 0.15)
        if off + d2 < n:
            out[off:off + d2] += ch2
    return out


def _square(freq, dur, duty=0.5, vol=0.28):
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    ph = (t * freq) % 1.0
    s = np.where(ph < duty, 1.0, -1.0).astype(np.float32)
    env = np.minimum(1.0, t / 0.004) * np.exp(-t * 5.2)
    return s * env * vol


def _tri(freq, dur, vol=0.30):
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    ph = (t * freq) % 1.0
    s = (4.0 * np.abs(ph - 0.5) - 1.0).astype(np.float32)
    env = np.minimum(1.0, t / 0.005) * np.exp(-t * 3.8)
    return s * env * vol


def _sweep(f0, f1, dur, vol=0.25, square=True):
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(dur, 1e-4)
    freq = f0 * ((f1 / max(f0, 1.0)) ** u)
    ph = np.cumsum(freq / SR) % 1.0
    s = np.where(ph < 0.35, 1.0, -1.0).astype(np.float32) if square else np.sin(2 * np.pi * ph)
    env = np.minimum(1.0, t / 0.003) * (1.0 - u) ** 0.7
    return s * env * vol


def _mix(buf, seg, t0):
    i0 = int(t0 * SR)
    i1 = min(len(buf), i0 + len(seg))
    if i1 > i0:
        buf[i0:i1] += seg[:i1 - i0]


def _arcade_coin(buf, t0=0.0):
    """Clásico 'B5 -> E6' de moneda en maquinita retro 1980s."""
    _mix(buf, _square(987.77, 0.075, duty=0.25, vol=0.26), t0)
    _mix(buf, _square(1318.51, 0.22, duty=0.25, vol=0.26), t0 + 0.07)


def arcade_cohete():
    """Juego 0 (COHETE): moneda + disparos láser pew-pew + explosión retro + fanfarria."""
    buf = np.zeros(int(SR * 2.55), dtype=np.float32)
    _arcade_coin(buf, 0.0)
    for t_pew in (0.34, 0.56, 0.78, 1.16, 1.38):
        _mix(buf, _sweep(1480.0, 290.0, 0.14, vol=0.22, square=True), t_pew)
    # Mini explosión 8-bit
    rng = np.random.default_rng(701)
    n_ex = int(SR * 0.22)
    t_ex = np.arange(n_ex, dtype=np.float32) / SR
    ex = np.repeat(rng.choice([-1.0, 1.0], n_ex // 6 + 1), 6)[:n_ex] * np.exp(-t_ex * 12.0) * 0.20
    _mix(buf, ex, 0.94)
    _mix(buf, ex * 0.85, 1.56)
    # Power-up arpegio triunfal
    for i, f in enumerate((523.25, 659.25, 783.99, 1046.50, 1318.51)):
        _mix(buf, _square(f, 0.14, duty=0.5, vol=0.22), 1.78 + i * 0.085)
    return buf


def arcade_pizza():
    """Juego 1 (PIZZA): moneda + melodía alegre atrapa-rebanadas + bonus jingle."""
    buf = np.zeros(int(SR * 2.55), dtype=np.float32)
    _arcade_coin(buf, 0.0)
    notas = [
        (0.32, 523.25, 0.10), (0.44, 659.25, 0.10), (0.56, 783.99, 0.12),
        (0.74, 587.33, 0.10), (0.86, 739.99, 0.10), (0.98, 880.00, 0.12),
        (1.20, 659.25, 0.10), (1.32, 783.99, 0.10), (1.44, 1046.50, 0.16),
    ]
    for t0, f, d in notas:
        _mix(buf, _square(f, d, duty=0.5, vol=0.22), t0)
        _mix(buf, _tri(f * 0.5, d * 1.2, vol=0.20), t0)
    # 2 'bocados' rápidos
    _mix(buf, _sweep(360.0, 820.0, 0.09, vol=0.22), 1.68)
    _mix(buf, _sweep(440.0, 980.0, 0.09, vol=0.22), 1.80)
    # Jingle de premio
    for i, f in enumerate((783.99, 987.77, 1174.66, 1567.98)):
        _mix(buf, _square(f, 0.18, duty=0.25, vol=0.21), 1.94 + i * 0.09)
    return buf


def arcade_estrella():
    """Juego 2 (ESTRELLA): moneda + rebotes brillantes chiptune + high-score."""
    buf = np.zeros(int(SR * 2.55), dtype=np.float32)
    _arcade_coin(buf, 0.0)
    for idx, (t0, f0, f1) in enumerate([
        (0.32, 420, 1120), (0.52, 520, 1340), (0.72, 620, 1560),
        (0.95, 520, 1280), (1.16, 680, 1680), (1.38, 820, 1980),
    ]):
        _mix(buf, _sweep(f0, f1, 0.15, vol=0.21, square=(idx % 2 == 0)), t0)
        _mix(buf, _tri(f1 * 0.5, 0.14, vol=0.16), t0 + 0.04)
    for i, f in enumerate((659.25, 880.00, 1046.50, 1318.51, 1760.00)):
        _mix(buf, _square(f, 0.16, duty=0.25, vol=0.22), 1.66 + i * 0.11)
    return buf


def main():
    sonidos = {
        # 4 sonidos bonitos únicos de peluche (Freddy honk tierno, Bonnie boop grave, Chica pío-pío, Foxy pícaro)
        "peluche_freddy": (0.85, _squeak(0.30, 410.0, 560.0, 465.0, 5101, harmonics=(1.0, 0.42, 0.18))),
        "peluche_bonnie": (0.85, _squeak(0.28, 300.0, 515.0, 390.0, 5102, harmonics=(1.0, 0.28, 0.10))),
        "peluche_chica":  (0.85, _squeak(0.34, 720.0, 1060.0, 860.0, 5103, harmonics=(1.0, 0.22, 0.08), double_chirp=True)),
        "peluche_foxy":   (0.85, _squeak(0.29, 490.0, 790.0, 580.0, 5104, harmonics=(1.0, 0.36, 0.16))),
        # 3 sonidos 8-bit de maquinitas arcade
        "arcade_jugar_0": (0.72, arcade_cohete()),
        "arcade_jugar_1": (0.72, arcade_pizza()),
        "arcade_jugar_2": (0.72, arcade_estrella()),
    }

    with open(SDEF, encoding="utf-8") as f:
        sdef = json.load(f)
    defs = sdef.setdefault("sound_definitions", {})

    for clave, (vol, sig) in sonidos.items():
        ogg_path = os.path.join(OUT_DIR, f"{clave}.ogg")
        _save_ogg(sig, ogg_path)
        defs[f"fnaf1.{clave}"] = {
            "category": "block",
            "min_distance": 2.0,
            "max_distance": 16.0,
            "sounds": [{
                "name": f"sounds/fnaf1/interactivos/{clave}",
                "volume": vol,
                "load_on_low_memory": True,
            }],
        }

    with open(SDEF, "w", encoding="utf-8") as f:
        json.dump(sdef, f, indent=2, ensure_ascii=False)
    print(f"OK: {len(sonidos)} sonidos interactivos generados y registrados en sound_definitions.json")


if __name__ == "__main__":
    main()
