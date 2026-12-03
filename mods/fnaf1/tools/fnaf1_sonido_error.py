"""
Sintetiza el sonido clásico de error/botón bloqueado de FNAF 1 (sin energía o deshabilitado):
  - `fnaf1.boton_error` -> `RP/sounds/fnaf1/oficina/boton_error.ogg`

Inspirado en el icónico `error.wav` de FNAF 1: doble pulso seco, grave y amortiguado tipo panel
eléctrico industrial rechazando la activación ("bup-bup" / "bzz-bzz"), nítido tanto en PC como
en bocinas de celular.

Uso:
    python tools/fnaf1_sonido_error.py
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
OUT_OGG = RP / "sounds" / "fnaf1" / "oficina" / "boton_error.ogg"
SOUND_DEFS = RP / "sounds" / "sound_definitions.json"


def _lowpass(x, cutoff_hz):
    a = (1.0 / SR) / (1.0 / (2.0 * np.pi * cutoff_hz) + 1.0 / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc)
        y[i] = acc
    return y


def _highpass(x, cutoff_hz):
    return x - _lowpass(x, cutoff_hz)


def _pulse(dur, freq_hz, drop_hz=6.0):
    t = np.arange(int(SR * dur)) / SR
    f = freq_hz - drop_hz * (t / max(dur, 1e-6))
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    # Onda cuadrada/diente suavizada estilo buzzer electromecánico de panel de seguridad de los 80s-90s
    raw = (
        1.00 * np.sin(ph)
        + 0.62 * np.sin(2.0 * ph + 0.15)
        + 0.48 * np.sin(3.0 * ph)
        + 0.28 * np.sin(4.0 * ph + 0.3)
        + 0.22 * np.sin(5.0 * ph)
    )
    raw = np.tanh(raw * 1.45)
    # Filtro pasabajo amortiguado (~580 Hz) para el tono seco y sordo característico de FNAF 1,
    # conservando cuerpo en 220-550 Hz para que suene claro en celular.
    sig = _lowpass(_lowpass(raw, 620.0), 760.0)
    sig = _highpass(sig, 72.0)

    # Envolvente nítida con ataque rápido (3 ms) y corte firme al final (10 ms)
    n = len(t)
    env = np.ones(n)
    atk = max(1, int(0.003 * SR))
    rel = max(1, int(0.012 * SR))
    env[:atk] = np.linspace(0.0, 1.0, atk)
    env[-rel:] = np.linspace(1.0, 0.0, rel)
    return sig * env


def synth_error_sound():
    rng = np.random.default_rng(1987)
    dur_total = 0.27
    n = int(SR * dur_total)
    out = np.zeros(n, dtype=np.float64)

    # Pequeño clic mecánico seco del interruptor al presionar el botón (t = 0.000s)
    m_clk = int(SR * 0.014)
    tc = np.arange(m_clk) / SR
    clk = rng.normal(0, 1, m_clk) * np.exp(-tc / 0.0025)
    clk = _highpass(_lowpass(clk, 2600.0), 500.0)
    out[:m_clk] += 0.34 * clk / (np.max(np.abs(clk)) + 1e-9)

    # Pulso 1 (0.004s .. 0.092s): tono grave seco (~138 Hz)
    p1 = _pulse(0.088, 138.0, drop_hz=5.0)
    i1 = int(0.004 * SR)
    out[i1:i1 + len(p1)] += 0.92 * p1

    # Pequeña pausa seca (24 ms) -> Pulso 2 (0.116s .. 0.224s): ligeramente más grave (~126 Hz), clásico rechazo FNAF 1
    p2 = _pulse(0.108, 126.0, drop_hz=8.0)
    i2 = int(0.116 * SR)
    out[i2:i2 + len(p2)] += 1.00 * p2

    # Cola muy corta de resonancia de carcasa metálica
    out = np.tanh(out * 1.15)
    peak = np.max(np.abs(out)) + 1e-9
    out = 0.88 * out / peak
    return np.clip(out * 32767.0, -32768, 32767).astype(np.int16)


def save_ogg(samples_i16, out_path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = tf.name
    try:
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(samples_i16.tobytes())
        subprocess.run(
            [
                FFMPEG, "-y", "-loglevel", "error",
                "-i", wav_path,
                "-c:a", "libvorbis", "-q:a", "4",
                str(out_path),
            ],
            check=True,
        )
    finally:
        if os.path.exists(wav_path):
            os.unlink(wav_path)


def register_sound_def():
    data = json.loads(SOUND_DEFS.read_text(encoding="utf-8"))
    defs = data.setdefault("sound_definitions", {})
    defs["fnaf1.boton_error"] = {
        "category": "block",
        "min_distance": 4.0,
        "max_distance": 24.0,
        "sounds": [
            {
                "name": "sounds/fnaf1/oficina/boton_error",
                "volume": 1.0,
                "stream": False,
                "load_on_low_memory": True,
            }
        ],
    }
    SOUND_DEFS.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    samples = synth_error_sound()
    save_ogg(samples, OUT_OGG)
    register_sound_def()
    print(f"OK: {OUT_OGG} ({OUT_OGG.stat().st_size} bytes) + fnaf1.boton_error registrado.")


if __name__ == "__main__":
    main()
