"""
Sintetiza los 4 sonidos originales (.ogg Vorbis, mono 22.05 kHz) para el sistema del Cajón Secreto,
Libro de Obsidiana y Cuarto Negro de Custom Night:

  1. `fnaf1.cajon_abrir`           — Apertura rápida de cajón metálico del archivador (rieles + pestillo + tope)
  2. `fnaf1.teletransporte_custom` — Efecto oscuro de teletransporte al vacío negro (succión + resonancia obsidiana + estática)
  3. `fnaf1.custom_room_music`     — Música atmosférica tenebrosa del cuarto negro (EMPIEZA EN SILENCIO Y ENTRA LENTAMENTE en ~4.5s!)
  4. `fnaf1.panel_blip`            — Blip retro seco estilo FNAF 1 al presionar < / > / READY en el panel interactivo

Uso:
    python tools/fnaf1_custom_room_audio.py
"""

import json
import os
import subprocess
import tempfile
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

SR = 22050
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = Path(__file__).resolve().parents[1]
RP = ROOT / "mod-fnaf1" / "RP"
OUT_DIR = RP / "sounds" / "fnaf1" / "custom"
FOLEY_DIR = ROOT / "referencia" / "foley-cc0"
SOUND_DEFS = RP / "sounds" / "sound_definitions.json"


def _t(sec):
    return np.arange(int(SR * sec), dtype=np.float64) / SR


def _lowpass(x, hz):
    a = (1.0 / SR) / (1.0 / (2.0 * np.pi * hz) + 1.0 / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc)
        y[i] = acc
    return y


def _highpass(x, hz):
    return x - _lowpass(x, hz)


def _banda(x, f0, q):
    w0 = 2.0 * np.pi * f0 / SR
    al = np.sin(w0) / (2.0 * q)
    c = np.cos(w0)
    b0, b2 = al / (1.0 + al), -al / (1.0 + al)
    a1, a2 = -2.0 * c / (1.0 + al), (1.0 - al) / (1.0 + al)
    y = np.empty_like(x)
    x1 = x2 = y1 = y2 = 0.0
    for i, v in enumerate(x):
        o = b0 * v + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1 = x1, v
        y2, y1 = y1, o
        y[i] = o
    return y


def _cargar_foley(nombre, vel=1.0):
    ruta = FOLEY_DIR / nombre
    if not ruta.is_file():
        return None
    p = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(ruta), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    )
    arr = np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)
    pico = np.max(np.abs(arr)) + 1e-9
    idx = np.where(np.abs(arr) > pico * 0.025)[0]
    if len(idx) > 0 and idx[0] > 4:
        arr = arr[max(0, idx[0] - 4):]
    arr = arr / (np.max(np.abs(arr)) + 1e-9)
    if abs(vel - 1.0) > 1e-3:
        n_out = max(16, int(round(len(arr) / vel)))
        arr = np.interp(np.linspace(0.0, len(arr) - 1.0, n_out), np.arange(len(arr)), arr)
    return arr


def _mezclar(dest, src, offset_seg, gain=1.0):
    if src is None:
        return
    i0 = int(round(offset_seg * SR))
    if i0 >= len(dest):
        return
    m = min(len(src), len(dest) - i0)
    if m > 0:
        dest[i0:i0 + m] += src[:m] * gain


def synth_cajon_abrir():
    """Apertura RÁPIDA de cajón metálico de archivador (~0.38s):
    clic de pestillo -> deslizamiento veloz en riel de acero con balines -> golpe seco contra el tope."""
    rng = np.random.default_rng(198701)
    dur = 0.40
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)

    # 1) Clic seco del seguro/manija al jalar (t = 0.000s)
    m_clk = int(SR * 0.025)
    tc = np.arange(m_clk) / SR
    clk = _banda(rng.normal(0, 1, m_clk) * np.exp(-tc / 0.003), 1850, 3.2)
    x[:m_clk] += 0.65 * clk / (np.max(np.abs(clk)) + 1e-9)

    # 2) Deslizamiento metálico rápido en rieles (0.015s .. 0.235s)
    i0, i1 = int(0.015 * SR), int(0.240 * SR)
    m = i1 - i0
    tr = np.arange(m) / SR
    ruido = rng.normal(0, 1, m)
    # Ruido de rodamientos / riel de acero subiendo y frenando rápido
    rieles = (
        0.55 * _banda(ruido, 1250, 2.5)
        + 0.45 * _banda(ruido, 2850, 3.5)
        + 0.30 * _banda(ruido, 4600, 4.0)
    )
    # Vibración de balines (~65 Hz modulando el deslizamiento)
    balines = 0.72 + 0.28 * np.sin(2.0 * np.pi * (85.0 - 30.0 * tr / (m / SR)) * tr)
    env_r = np.sin(np.pi * tr / (m / SR)) ** 0.7
    x[i0:i1] += 0.58 * env_r * balines * rieles / (np.max(np.abs(rieles)) + 1e-9)

    # 3) Golpe seco de acero al llegar al tope abierto (t = 0.225s) con foley real de placa
    tope = _cargar_foley("impact_plate_heavy_001.ogg", vel=1.18)
    if tope is not None:
        _mezclar(x, _lowpass(tope, 2600), 0.225, 0.92)
    else:
        u = np.maximum(t - 0.225, 0.0)
        x += 0.8 * np.sin(2 * np.pi * 160 * u) * np.exp(-u / 0.035) * (t >= 0.225)

    # Resonancia corta de chapa metálica del cajón
    seco = x.copy()
    for ms, g in ((14, 0.18), (27, 0.11)):
        d = int(SR * ms / 1000.0)
        x[d:] += g * _lowpass(seco[:-d], 2400)

    x = np.tanh(x * 1.15)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.90
    fo = int(SR * 0.025)
    x[-fo:] *= np.linspace(1.0, 0.0, fo)
    return x


def synth_teletransporte_custom():
    """Teletransporte oscuro de libro de obsidiana (~1.40s):
    succión inversa -> golpe profundo de vacío + armónico cristalino de obsidiana + rasgón VHS."""
    rng = np.random.default_rng(198702)
    dur = 1.42
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)

    # 1) Succión / barrido inverso oscuro (0.00s .. 0.42s)
    m_sw = int(0.42 * SR)
    ts = np.arange(m_sw) / SR
    p = ts / 0.42
    whoosh_n = rng.normal(0, 1, m_sw)
    whoosh = _banda(whoosh_n, 420, 1.4) * (p ** 2.2) + 0.5 * _banda(whoosh_n, 1650, 2.2) * (p ** 3.2)
    f_rise = 55.0 + 210.0 * (p ** 2.6)
    ph_r = 2.0 * np.pi * np.cumsum(f_rise) / SR
    whoosh += 0.35 * np.sin(ph_r) * (p ** 2.0)
    x[:m_sw] += 0.65 * whoosh / (np.max(np.abs(whoosh)) + 1e-9)

    # 2) Impacto dimensional profundo al llegar al vacío (t = 0.40s)
    u = np.maximum(t - 0.40, 0.0)
    on = (t >= 0.40).astype(np.float64)
    f_drop = 38.0 + 95.0 * np.exp(-u / 0.08)
    ph_d = 2.0 * np.pi * np.cumsum(f_drop) / SR
    boom = np.sin(ph_d) * np.minimum(1.0, u / 0.004) * np.exp(-u / 0.34) * on
    x += 0.92 * np.tanh(boom * 1.4)

    # 3) Resonancia cristalina/oscura de obsidiana (quinta + novena menor misteriosa, decay ~0.85s)
    notas = [(146.83, 0.36, 0.55), (220.0, 0.28, 0.48), (311.13, 0.22, 0.42), (622.25, 0.14, 0.32), (880.0, 0.09, 0.25)]
    obs = np.zeros(n, dtype=np.float64)
    for hz, amp, dec in notas:
        obs += amp * (
            0.6 * np.sin(2.0 * np.pi * hz * u)
            + 0.4 * np.sin(2.0 * np.pi * hz * 1.004 * u + 0.9)
        ) * np.exp(-u / dec) * on
    x += 0.52 * obs

    # 4) Breve rasgón de estática VHS al cruzar (0.39s .. 0.68s)
    i0, i1 = int(0.39 * SR), int(0.68 * SR)
    ms = i1 - i0
    tv = np.arange(ms) / SR
    vhs = _banda(rng.normal(0, 1, ms), 2600, 1.8) * np.exp(-tv / 0.085)
    x[i0:i1] += 0.38 * vhs / (np.max(np.abs(vhs)) + 1e-9)

    # Cola de reverberación abisal oscura
    seco = x.copy()
    for ms_d, g in ((47, 0.32), (91, 0.24), (153, 0.17), (239, 0.11)):
        d = int(SR * ms_d / 1000.0)
        if d < n:
            x[d:] += g * _lowpass(seco[:-d], 2200)

    x = np.tanh(x * 1.12)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.92
    fo = int(SR * 0.08)
    x[-fo:] *= np.linspace(1.0, 0.0, fo)
    return x


def synth_custom_room_music():
    """Música atmosférica inquietante del Cuarto Negro de Custom Night (26.0 s):
    - Empieza desde silencio absoluto y ENTRA MUY LENTAMENTE (fade-in suave de 5.0 segundos!)
    - Drone subgrave oscuro + pad analógico en Re menor/frigio + arpegio lejano de cajita/celesta solitaria."""
    rng = np.random.default_rng(198703)
    dur = 26.0
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)

    # 1) Drone abisal lento (D1 36.7 Hz + A1 55.0 Hz + D2 73.4 Hz con respiración lenta)
    resp = 0.72 + 0.28 * np.sin(2.0 * np.pi * t / 9.5)
    drone = (
        0.55 * np.sin(2.0 * np.pi * 36.71 * t)
        + 0.42 * np.sin(2.0 * np.pi * 55.00 * t + 0.4)
        + 0.32 * np.sin(2.0 * np.pi * 73.42 * t + 1.1)
        + 0.18 * np.sin(2.0 * np.pi * 73.95 * t)  # ligero desafine inquietante
    ) * resp
    x += 0.48 * _lowpass(drone, 240)

    # 2) Pad oscuro analógico de terror (acordes largos Dm -> Bbmaj7 -> Eb/D -> A7sus4)
    acordes = [
        (0.0,  6.5, (146.83, 174.61, 220.00, 293.66)),  # Dm
        (6.5,  6.5, (116.54, 174.61, 220.00, 261.63)),  # Bbmaj7
        (13.0, 6.5, (155.56, 174.61, 220.00, 311.13)),  # Eb tensión oscura
        (19.5, 6.5, (110.00, 146.83, 220.00, 277.18)),  # A oscura
    ]
    pad = np.zeros(n, dtype=np.float64)
    for t0, ln, freqs in acordes:
        i0 = int(t0 * SR)
        m = min(n - i0, int((ln + 1.0) * SR))
        if m <= 0:
            continue
        tc = np.arange(m) / SR
        env = np.minimum(1.0, tc / 1.8) * np.minimum(1.0, (m / SR - tc) / 1.8)
        seg = np.zeros(m, dtype=np.float64)
        for f in freqs:
            seg += (
                0.55 * np.sin(2.0 * np.pi * f * tc)
                + 0.30 * np.sin(2.0 * np.pi * f * 1.0035 * tc + 0.7)
                + 0.15 * np.sin(2.0 * np.pi * f * 2.0 * tc + 1.4)
            )
        pad[i0:i0 + m] += seg * env * 0.25
    x += 0.46 * _lowpass(pad, 680)

    # 3) Motivo lento y solitario de celesta/cajita espectral (entra suavemente después de t=3.2s)
    melodia = [
        (3.4,  587.33), (5.0,  659.25), (6.6,  698.46), (8.6,  587.33),
        (10.8, 523.25), (12.4, 587.33), (14.4, 466.16), (16.4, 440.00),
        (18.6, 587.33), (20.2, 622.25), (22.0, 554.37), (23.8, 440.00),
    ]
    bells = np.zeros(n, dtype=np.float64)
    for t0, hz in melodia:
        i0 = int(t0 * SR)
        m = min(n - i0, int(2.6 * SR))
        if m <= 0:
            continue
        tb = np.arange(m) / SR
        env = np.minimum(1.0, tb / 0.015) * np.exp(-tb / 0.85)
        nota = (
            0.70 * np.sin(2.0 * np.pi * hz * tb)
            + 0.22 * np.sin(2.0 * np.pi * hz * 2.002 * tb) * np.exp(-tb / 0.38)
            + 0.08 * np.sin(2.0 * np.pi * hz * 3.98 * tb) * np.exp(-tb / 0.16)
        ) * env
        bells[i0:i0 + m] += nota * 0.32
    # Eco cavernoso oscuro sobre la melodía
    for ms_d, g in ((190, 0.36), (385, 0.22), (610, 0.13)):
        d = int(SR * ms_d / 1000.0)
        if d < n:
            bells[d:] += g * _lowpass(bells[:-d], 1800)
    x += 0.42 * bells

    # 4) Brisa de vacío/cinta analógica muy tenue
    aire = _banda(rng.normal(0, 1, n), 340, 1.1)
    x += 0.045 * aire / (np.max(np.abs(aire)) + 1e-9)

    # FADE-IN LENTO DE 5.2 SEGUNDOS (entra suavemente después del sonido del teletransporte!)
    fi = int(5.2 * SR)
    x[:fi] *= (np.linspace(0.0, 1.0, fi) ** 1.8)
    fo = int(1.4 * SR)
    x[-fo:] *= np.linspace(1.0, 0.0, fo)

    x = np.tanh(x * 1.05)
    return x / (np.max(np.abs(x)) + 1e-9) * 0.78


def synth_panel_blip():
    """Blip electrónico retro FNAF 1 (~0.085s) al hacer clic izquierdo en <, > o READY."""
    dur = 0.085
    t = _t(dur)
    f = 920.0 - 110.0 * (t / dur)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    sig = 0.75 * np.sin(ph) + 0.35 * np.sin(2.0 * ph) + 0.20 * np.sin(3.0 * ph)
    sig = _lowpass(np.tanh(sig * 1.35), 2600)
    env = np.minimum(1.0, t / 0.002) * np.exp(-t / 0.028)
    x = sig * env
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.85
    fo = int(SR * 0.010)
    x[-fo:] *= np.linspace(1.0, 0.0, fo)
    return x


def save_ogg(samples, out_path, q="4"):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = tf.name
    try:
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())
        subprocess.run(
            [FFMPEG, "-y", "-loglevel", "error", "-i", wav_path, "-c:a", "libvorbis", "-q:a", q, str(out_path)],
            check=True,
        )
    finally:
        if os.path.exists(wav_path):
            os.unlink(wav_path)


def main():
    save_ogg(synth_cajon_abrir(), OUT_DIR / "cajon_abrir.ogg", q="5")
    save_ogg(synth_teletransporte_custom(), OUT_DIR / "teletransporte_custom.ogg", q="5")
    save_ogg(synth_custom_room_music(), OUT_DIR / "custom_room_music.ogg", q="4")
    save_ogg(synth_panel_blip(), OUT_DIR / "panel_blip.ogg", q="4")

    data = json.loads(SOUND_DEFS.read_text(encoding="utf-8"))
    defs = data.setdefault("sound_definitions", {})
    defs["fnaf1.cajon_abrir"] = {
        "category": "block",
        "min_distance": 1.0,
        "max_distance": 14.0,
        "sounds": [{"name": "sounds/fnaf1/custom/cajon_abrir", "volume": 0.95, "stream": False, "load_on_low_memory": True}],
    }
    defs["fnaf1.teletransporte_custom"] = {
        "category": "ui",
        "sounds": [{"name": "sounds/fnaf1/custom/teletransporte_custom", "volume": 0.95, "stream": False, "load_on_low_memory": True}],
    }
    defs["fnaf1.custom_room_music"] = {
        "category": "record",
        "sounds": [{"name": "sounds/fnaf1/custom/custom_room_music", "volume": 0.82, "stream": True, "load_on_low_memory": True}],
    }
    defs["fnaf1.panel_blip"] = {
        "category": "ui",
        "sounds": [{"name": "sounds/fnaf1/custom/panel_blip", "volume": 0.85, "stream": False, "load_on_low_memory": True}],
    }
    SOUND_DEFS.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print("OK: 4 sonidos Custom Room generados y registrados en sound_definitions.json")


if __name__ == "__main__":
    main()
