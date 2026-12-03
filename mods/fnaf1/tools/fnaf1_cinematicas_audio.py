"""
Sintetizador de Audio Retro & Terror FNAF 1 (.ogg Vorbis, 22.05 kHz mono) para Cinemáticas y Eventos Raros:
  - fnaf1.tv_static         Estática analógica CRT de 3.2 s con zumbido de 60 Hz y chirrido de barrido
  - fnaf1.tv_click          Chasquido de tubo CRT + microestática al tocar la tele sin evento disponible
  - fnaf1.gameover_drone    Drone metálico tenebroso en Backstage (7.0 s) para la cinemática de Game Over
  - fnaf1.creepy_start_hum  Subgrave inquietante de 10.2 s con golpe eléctrico a los 9.5 s (Bonnie sin ojos)
  - fnaf1.golden_giggle     Risita infantil espectral con eco metálico (póster Golden Freddy CAM 2B)
  - fnaf1.golden_scream     Alarido distorsionado grave y bit-crushed de Golden Freddy (`Creepy End`)
  - fnaf1.robot_voice       Voz robótica corrupta con modulación en anillo para alucinaciones `IT'S ME`
  - fnaf1.kids_cheer        Festejo retro de niños ("Yaaay!") para la cinemática de las 6:00 AM
  - fnaf1.ending_musicbox   Melodía nostálgica de cajita de música para Cheques N5/N6 y Carta de Despido N7
  - fnaf1.cine_newspaper    Crujido de papel vintage + microfilme CRT + eco lejano de pizzería
"""

import json
import os
import subprocess
import tempfile
import wave

import imageio_ffmpeg
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
RP = os.path.join(MOD, "RP")
SND_DIR = os.path.join(RP, "sounds", "fnaf1", "cine")
SR = 22050
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def _t(sec):
    return np.arange(int(SR * sec), dtype=np.float64) / SR


def _norm(x, peak=0.82):
    m = float(np.max(np.abs(x))) + 1e-9
    return (x / m) * peak


def _fade(x, fin=0.02, fout=0.05):
    n = len(x)
    y = x.copy()
    ni = min(n, int(SR * fin))
    no = min(n, int(SR * fout))
    if ni > 0:
        y[:ni] *= np.linspace(0.0, 1.0, ni)
    if no > 0:
        y[-no:] *= np.linspace(1.0, 0.0, no)
    return y


def _bp(x, f_lo, f_hi):
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    mask = (freqs >= f_lo) & (freqs <= f_hi)
    # Transición suave
    return np.fft.irfft(spec * mask, n=len(x))


def _reverb(x, delays_ms=(38, 79, 131, 211), decays=(0.42, 0.30, 0.21, 0.14)):
    y = x.copy()
    for dms, dec in zip(delays_ms, decays):
        d = int(SR * dms / 1000.0)
        if d < len(y):
            y[d:] += x[:-d] * dec
    return y


def synth_tv_static():
    t = _t(3.2)
    rng = np.random.default_rng(1987)
    white = rng.normal(0.0, 1.0, len(t))
    band = _bp(white, 380, 5600)
    buzz60 = 0.22 * np.sin(2 * np.pi * 60 * t) + 0.14 * np.sin(2 * np.pi * 120 * t)
    # Ráfagas de sincronización vertical (15 Hz sutil)
    sync = 0.12 * np.sin(2 * np.pi * 15.5 * t) * rng.normal(0.5, 0.5, len(t))
    crackle = (rng.random(len(t)) > 0.996).astype(float) * rng.uniform(-1.5, 1.5, len(t))
    x = band * 0.65 + buzz60 + sync + crackle * 0.4
    return _norm(_fade(x, 0.015, 0.08), 0.78)


def synth_tv_click():
    t = _t(0.45)
    rng = np.random.default_rng(102)
    thunk = np.sin(2 * np.pi * (145 * np.exp(-t * 18) + 42) * t) * np.exp(-t / 0.045)
    hiss = _bp(rng.normal(0, 1, len(t)), 900, 4800) * np.exp(-t / 0.08) * 0.35
    degauss = np.sin(2 * np.pi * 60 * t) * np.exp(-t / 0.18) * 0.22
    return _norm(_fade(thunk + hiss + degauss, 0.002, 0.06), 0.68)


def synth_gameover_drone():
    t = _t(7.0)
    rng = np.random.default_rng(505)
    # Subgrave opresivo + armónicos metálicos levemente desafinados (atmósfera Backstage)
    sub = 0.55 * np.sin(2 * np.pi * 46.0 * t) + 0.35 * np.sin(2 * np.pi * 47.2 * t)
    metal = 0.25 * np.sin(2 * np.pi * 118.0 * t + 0.8 * np.sin(2 * np.pi * 0.35 * t))
    metal += 0.18 * np.sin(2 * np.pi * 179.5 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.22 * t))
    room = _bp(rng.normal(0, 1, len(t)), 140, 1100) * 0.16
    # Parpadeo eléctrico esporádico
    flick = 0.15 * np.sin(2 * np.pi * 120 * t) * (np.sin(2 * np.pi * 1.7 * t) > 0.75)
    x = _reverb(sub + metal + room + flick)
    return _norm(_fade(x, 0.25, 0.65), 0.74)


def synth_creepy_start_hum():
    t = _t(10.2)
    rng = np.random.default_rng(1000)
    # Crecimiento lento e inquietante durante 9.5 s
    env = np.clip(t / 9.5, 0.0, 1.0) ** 1.4
    hum = (0.5 * np.sin(2 * np.pi * 52 * t) + 0.32 * np.sin(2 * np.pi * 53.6 * t) +
           0.20 * np.sin(2 * np.pi * 105.5 * t)) * (0.28 + 0.72 * env)
    eerie = _bp(rng.normal(0, 1, len(t)), 240, 920) * (0.08 + 0.22 * env)
    # A los 9.50 s: ¡destello abrupto de pupilas blancas con chasquido eléctrico agudo!
    idx_flash = int(SR * 9.50)
    m = len(t) - idx_flash
    tf = np.arange(m) / SR
    snap = (np.sin(2 * np.pi * 1480 * tf) * 0.55 + np.sin(2 * np.pi * 2240 * tf) * 0.35 +
            _bp(rng.normal(0, 1, m), 700, 6200) * 0.65) * np.exp(-tf / 0.22)
    x = hum + eerie
    x[idx_flash:] += snap * 1.4
    return _norm(_fade(x, 0.12, 0.08), 0.84)


def synth_golden_giggle():
    t = _t(1.6)
    x = np.zeros_like(t)
    # 5 sílabas agudas espectrales descendentes tipo risita infantil en eco
    bursts = [(0.08, 760, 0.11), (0.24, 880, 0.11), (0.41, 720, 0.12), (0.59, 640, 0.13), (0.78, 560, 0.16)]
    for t0, f0, dur in bursts:
        i0 = int(t0 * SR)
        m = min(int(dur * SR), len(t) - i0)
        tt = np.arange(m) / SR
        pitch = f0 * (1.0 - 0.16 * (tt / dur))
        # Formante vocal brillante + ligera vibración espectral
        sig = (np.sin(2 * np.pi * pitch * tt) +
               0.55 * np.sin(2 * np.pi * pitch * 2.02 * tt) +
               0.28 * np.sin(2 * np.pi * pitch * 3.05 * tt))
        env = np.sin(np.pi * tt / dur) ** 0.7
        x[i0:i0 + m] += sig * env
    x = _reverb(x, delays_ms=(75, 165, 290, 440), decays=(0.48, 0.34, 0.22, 0.14))
    return _norm(_fade(x, 0.01, 0.20), 0.78)


def synth_golden_scream():
    t = _t(2.8)
    rng = np.random.default_rng(19870)
    # Alarido metálico grave, ralentizado y distorsionado (inconfundible estilo Golden Freddy!)
    f_sweep = 260.0 * np.exp(-t * 0.42) + 88.0
    mod = np.sin(2 * np.pi * 43.0 * t) * 4.5 + np.sin(2 * np.pi * 17.0 * t) * 2.2
    carrier = np.sin(2 * np.pi * f_sweep * t + mod)
    carrier2 = np.sin(2 * np.pi * (f_sweep * 1.49) * t + mod * 0.7)
    noise = _bp(rng.normal(0, 1, len(t)), 280, 4200) * 0.75
    raw = (carrier * 0.85 + carrier2 * 0.6 + noise) * (1.0 + 0.35 * np.sin(2 * np.pi * 24 * t))
    # Bit-crush y saturación dura analógica
    crushed = np.tanh(raw * 3.8)
    crushed = np.round(crushed * 12.0) / 12.0
    env = np.exp(-np.maximum(0.0, t - 0.4) / 1.8)
    return _norm(_fade(crushed * env, 0.008, 0.18), 0.90)


def synth_robot_voice():
    t = _t(1.5)
    rng = np.random.default_rng(666)
    # Voz robótica entrecortada con ring-modulator + glitch de estática (`IT'S ME`)
    syll = (np.sin(2 * np.pi * 9.5 * t) > -0.15).astype(float)
    f1 = 155.0 + 45.0 * np.sin(2 * np.pi * 6.2 * t)
    f2 = 410.0 + 180.0 * np.cos(2 * np.pi * 11.4 * t)
    v = np.sign(np.sin(2 * np.pi * f1 * t)) * 0.45 + np.sin(2 * np.pi * f2 * t) * 0.45
    ring = v * np.sin(2 * np.pi * 78.0 * t)
    glitch = _bp(rng.normal(0, 1, len(t)), 600, 3800) * 0.35
    x = _bp((ring + glitch) * (0.25 + 0.75 * syll), 220, 3400)
    x = np.round(np.tanh(x * 2.5) * 14.0) / 14.0
    return _norm(_fade(x, 0.015, 0.12), 0.80)


def synth_kids_cheer():
    t = _t(3.2)
    rng = np.random.default_rng(600)
    # Coro alegre retro de niños ("Yaaay!") con formantes vocales múltiples + campana festiva
    x = np.zeros_like(t)
    for k in range(14):
        t0 = rng.uniform(0.05, 0.42)
        dur = rng.uniform(1.1, 1.9)
        i0 = int(t0 * SR)
        m = min(int(dur * SR), len(t) - i0)
        tt = np.arange(m) / SR
        base = rng.uniform(410, 680)
        # Curva ascendente alegre "yaaaay!"
        f = base * (1.0 + 0.22 * np.sin(np.pi * tt / dur))
        voice = (0.6 * np.sin(2 * np.pi * f * tt) +
                 0.45 * np.sin(2 * np.pi * f * 2.0 * tt) +
                 0.25 * np.sin(2 * np.pi * f * 3.0 * tt))
        breath = _bp(rng.normal(0, 1, m), 1200, 4200) * 0.18
        env = (np.sin(np.pi * tt / dur) ** 0.55) * rng.uniform(0.5, 1.0)
        x[i0:i0 + m] += (voice + breath) * env
    # Aplausos y campana dulce de celebración
    for cl in np.linspace(0.45, 2.35, 24):
        i0 = int(cl * SR)
        m = min(int(0.05 * SR), len(t) - i0)
        if m > 0:
            x[i0:i0 + m] += _bp(rng.normal(0, 1, m), 1000, 4600) * np.exp(-np.arange(m) / (SR * 0.012)) * 0.35
    x = _reverb(x, delays_ms=(45, 95, 165), decays=(0.35, 0.22, 0.12))
    return _norm(_fade(x, 0.04, 0.45), 0.78)


def synth_ending_musicbox():
    t = _t(9.5)
    x = np.zeros_like(t)
    # Melodía nostálgica original en cajita de música (Sol mayor / Mi menor agridulce, estilo final FNAF 1)
    # (tiempo_s, midi_note, dur_s)
    seq = [
        (0.20, 67, 0.55), (0.75, 71, 0.55), (1.30, 74, 0.55), (1.85, 79, 0.90),
        (2.65, 76, 0.55), (3.20, 74, 0.55), (3.75, 71, 0.95),
        (4.60, 69, 0.55), (5.15, 72, 0.55), (5.70, 76, 0.55), (6.25, 74, 0.95),
        (7.10, 71, 0.55), (7.65, 69, 0.65), (8.25, 67, 1.15),
    ]
    for t0, note, dur in seq:
        freq = 440.0 * (2.0 ** ((note - 69) / 12.0))
        i0 = int(t0 * SR)
        m = min(int((dur + 0.85) * SR), len(t) - i0)
        if m <= 0:
            continue
        tt = np.arange(m) / SR
        # Timbre metálico cristalino de púa de caja de música + leve desafinación vintage
        plk = (np.sin(2 * np.pi * freq * tt) +
               0.35 * np.sin(2 * np.pi * freq * 2.003 * tt) * np.exp(-tt / 0.25) +
               0.18 * np.sin(2 * np.pi * freq * 3.98 * tt) * np.exp(-tt / 0.08))
        env = (1.0 - np.exp(-tt / 0.005)) * np.exp(-tt / 0.68)
        x[i0:i0 + m] += plk * env
    # Acompañamiento suave de bajos
    for t0, note in ((0.20, 55), (2.65, 52), (4.60, 57), (7.10, 50), (8.25, 55)):
        freq = 440.0 * (2.0 ** ((note - 69) / 12.0))
        i0 = int(t0 * SR)
        m = min(int(1.8 * SR), len(t) - i0)
        tt = np.arange(m) / SR
        x[i0:i0 + m] += 0.32 * np.sin(2 * np.pi * freq * tt) * np.exp(-tt / 1.1)
    x = _reverb(x, delays_ms=(62, 134, 240), decays=(0.40, 0.26, 0.16))
    return _norm(_fade(x, 0.04, 0.55), 0.74)


def synth_cine_newspaper():
    t = _t(5.5)
    rng = np.random.default_rng(1993)
    # Crujido nítido de hoja de periódico al abrir + zumbido sutil de proyector/microfilm CRT
    paper = _bp(rng.normal(0, 1, len(t)), 1100, 6400) * np.exp(-t / 0.16) * 0.85
    # Segundo doblez suave de papel a los 0.35s
    i2 = int(0.32 * SR)
    m2 = min(int(0.28 * SR), len(t) - i2)
    paper[i2:i2 + m2] += _bp(rng.normal(0, 1, m2), 1400, 6000) * np.exp(-np.arange(m2) / (SR * 0.07)) * 0.45
    # Ambiente lejano tenebroso de sala vacía
    drone = (0.28 * np.sin(2 * np.pi * 64 * t) + 0.16 * np.sin(2 * np.pi * 96.5 * t) +
             _bp(rng.normal(0, 1, len(t)), 180, 750) * 0.09)
    return _norm(_fade(paper + drone, 0.01, 0.45), 0.72)


def _to_ogg(samples, out_ogg, tmp_dir):
    wav_path = os.path.join(tmp_dir, os.path.basename(out_ogg) + ".wav")
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    os.makedirs(os.path.dirname(out_ogg), exist_ok=True)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", wav_path, "-c:a", "libvorbis", "-q:a", "4", out_ogg], check=True)


def main():
    tracks = {
        "tv_static": (synth_tv_static(), "ui", False, 0.85),
        "tv_click": (synth_tv_click(), "block", False, 0.85),
        "gameover_drone": (synth_gameover_drone(), "record", True, 0.90),
        "creepy_start_hum": (synth_creepy_start_hum(), "record", True, 0.95),
        "golden_giggle": (synth_golden_giggle(), "record", False, 0.95),
        "golden_scream": (synth_golden_scream(), "record", False, 1.00),
        "robot_voice": (synth_robot_voice(), "record", False, 0.92),
        "kids_cheer": (synth_kids_cheer(), "record", False, 0.92),
        "ending_musicbox": (synth_ending_musicbox(), "record", True, 0.90),
        "cine_newspaper": (synth_cine_newspaper(), "record", True, 0.85),
    }
    os.makedirs(SND_DIR, exist_ok=True)
    new_defs = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, (samples, cat, stream, vol) in tracks.items():
            ogg_path = os.path.join(SND_DIR, f"{name}.ogg")
            _to_ogg(samples, ogg_path, tmp)
            new_defs[f"fnaf1.{name}"] = {
                "category": cat,
                "sounds": [
                    {
                        "name": f"sounds/fnaf1/cine/{name}",
                        "stream": stream,
                        "volume": vol,
                        "load_on_low_memory": True,
                    }
                ],
            }

    sd_path = os.path.join(RP, "sounds", "sound_definitions.json")
    sd = json.load(open(sd_path, "r", encoding="utf-8"))
    sd.setdefault("sound_definitions", {}).update(new_defs)
    with open(sd_path, "w", encoding="utf-8") as f:
        json.dump(sd, f, indent=2, ensure_ascii=False)
    print(f"OK: {len(tracks)} sonidos cinematograficos .ogg generados y registrados en sound_definitions.json")


if __name__ == "__main__":
    main()
