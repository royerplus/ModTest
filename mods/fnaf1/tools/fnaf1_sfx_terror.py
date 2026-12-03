"""
Sonidos de terror y ambiente ORIGINALES inspirados en FNAF 1 (.ogg Vorbis, 22.05 kHz mono)
+ silenciador oficial en RP para musica y ambiente vanilla de Minecraft Bedrock.

Genera RP/sounds/fnaf1/terror/*.ogg y RP/sounds/fnaf1/silencio.ogg, y fusiona sus
definiciones en RP/sounds/sound_definitions.json preservando todos los demas sonidos:

  fnaf1.freddy_risa          3 variantes: risa grave ralentizada y hueca con eco de pasillo (Freddy)
  fnaf1.foxy_canto           1 variante (7.6 s): tarareo pirata lejano y tenebroso desde Pirate Cove
  fnaf1.foxy_corrida         1 variante (2.25 s): pisadas rapidas y pesadas acelerando por el Pasillo Oeste
  fnaf1.foxy_golpe_puerta    3 variantes: estrellon violento de metal contra la puerta blindada izquierda
  fnaf1.cocina_ollas         4 variantes: estruendo metalico de ollas, sartenes y bandejas en CAM 6 (Chica)
  fnaf1.toreador_cocina      1 variante (11.0 s): Toreador March amortiguada por microfono CCTV de CAM 6 (Freddy)
  fnaf1.puerta_cerrar        1 variante: cierre neumatico pesado + tranca de acero (puertas de oficina)
  fnaf1.puerta_abrir         1 variante: destrabe metalico + subida hidraulica de puerta blindada
  fnaf1.luz_zumbido          1 variante (2.2 s): zumbido electrico de balastro fluorescente en pasillo (LIGHT)
  fnaf1.apagon_corte         1 variante (3.4 s): corte electrico y desaceleracion de turbina/ventilador (0%)
  fnaf1.cam_blip             1 variante (0.15 s): blip seco de conmutador CRT al cambiar camara
  fnaf1.cam_estatica         2 variantes (0.85 s): interferencia/garble analogico al moverse animatronicos
  fnaf1.gemido_animatronico  2 variantes (1.5 s): respiracion/gemido robotico rasposo de Bonnie/Chica cerca
  fnaf1.jumpscare            1 variante (1.65 s): alarido mecanico saturado de jumpscare FNAF 1
  fnaf1.circo_lejano         1 variante (12.0 s): melodia fantasmal de carrusel lejano (easter egg nocturno)

Uso:
    python tools/fnaf1_sfx_terror.py
"""

import asyncio
import json
import os
import subprocess
import tempfile
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np

SR = 22050
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = Path(__file__).resolve().parents[1]
RP_DEF = ROOT / "mod-fnaf1" / "RP"
FOLEY_DIR = ROOT / "referencia" / "foley-cc0"
CARPETA = "sounds/fnaf1/terror"
_FOLEY_CACHE = {}

# Claves vanilla de musica y ambiente de Minecraft Bedrock que se silencian limpiamente en el RP
VANILLA_SILENCIAR = [
    "music.game",
    "music.game.creative",
    "music.game.water",
    "music.game.nether",
    "music.game.nether_wastes",
    "music.game.crimson_forest",
    "music.game.soulsand_valley",
    "music.game.basalt_deltas",
    "music.game.end",
    "music.game.endboss",
    "music.game.credits",
    "music.game.frozen_peaks",
    "music.game.meadow",
    "music.game.swamp_music",
    "music.game_and_wild_equal_chance",
    "music.game_and_wild_favor_game",
    "music.overworld.bamboo_jungle",
    "music.overworld.cherry_grove",
    "music.overworld.deep_dark",
    "music.overworld.desert",
    "music.overworld.dripstone_caves",
    "music.overworld.flower_forest",
    "music.overworld.forest",
    "music.overworld.frozen_peaks",
    "music.overworld.grove",
    "music.overworld.jagged_peaks",
    "music.overworld.jungle",
    "music.overworld.jungle_edge",
    "music.overworld.lush_caves",
    "music.overworld.meadow",
    "music.overworld.mesa",
    "music.overworld.old_growth_taiga",
    "music.overworld.pale_garden",
    "music.overworld.snowy_slopes",
    "music.overworld.stony_peaks",
    "music.overworld.sulfur_caves",
    "music.overworld.swamp",
    "music.overworld.taiga",
    "ambient.cave",
    "ambient.weather.rain",
    "ambient.weather.thunder",
    "ambient.weather.lightning.impact",
    "ambient.underwater.enter",
    "ambient.underwater.exit",
    "ambient.underwater.loop",
    "ambient.underwater.additions",
    "ambient.basalt_deltas.loop",
    "ambient.crimson_forest.loop",
    "ambient.nether_wastes.loop",
    "ambient.soulsand_valley.loop",
    "ambient.warped_forest.loop",
]


def _t(seg):
    return np.arange(int(SR * seg), dtype=np.float64) / SR


def _norm(x, pico=1.0):
    m = float(np.max(np.abs(x))) + 1e-9
    return (x / m) * pico


def _fade(x, fin=0.01, fout=0.04):
    y = x.copy()
    ni = min(len(y), int(SR * fin))
    no = min(len(y), int(SR * fout))
    if ni > 0:
        y[:ni] *= np.linspace(0.0, 1.0, ni)
    if no > 0:
        y[-no:] *= np.linspace(1.0, 0.0, no)
    return y


def _cargar_audio(ruta, velocidad=1.0, recortar_inicio=True):
    clave = str(ruta)
    if clave not in _FOLEY_CACHE:
        p = subprocess.run(
            [FFMPEG, "-v", "error", "-i", clave, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
            capture_output=True,
            check=True,
        )
        arr = np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)
        if recortar_inicio:
            pico = float(np.max(np.abs(arr))) + 1e-9
            idx = np.where(np.abs(arr) > pico * 0.02)[0]
            if len(idx) > 0 and idx[0] > 4:
                arr = arr[max(0, idx[0] - 4):]
        _FOLEY_CACHE[clave] = arr / (float(np.max(np.abs(arr))) + 1e-9)
    base = _FOLEY_CACHE[clave]
    if abs(velocidad - 1.0) < 1e-3:
        return base.copy()
    n_out = max(16, int(round(len(base) / velocidad)))
    pos = np.linspace(0.0, len(base) - 1.0, n_out)
    return np.interp(pos, np.arange(len(base)), base)


def _foley(nombre, velocidad=1.0):
    return _cargar_audio(FOLEY_DIR / nombre, velocidad=velocidad, recortar_inicio=True)


def _mezclar(dest, src, offset_seg, ganancia=1.0):
    i0 = int(round(offset_seg * SR))
    if i0 >= len(dest):
        return
    m = min(len(src), len(dest) - i0)
    if m > 0:
        dest[i0:i0 + m] += src[:m] * ganancia


def _fft_filtro(x, lo_hz=None, hi_hz=None, roll=0.24):
    n = len(x)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    mask = np.ones_like(freqs)
    if lo_hz is not None and lo_hz > 0:
        w = max(8.0, lo_hz * roll)
        t = np.clip((freqs - (lo_hz - w)) / (2.0 * w), 0.0, 1.0)
        mask *= 0.5 - 0.5 * np.cos(np.pi * t)
    if hi_hz is not None and hi_hz < SR * 0.49:
        w = max(30.0, hi_hz * roll)
        t = np.clip(((hi_hz + w) - freqs) / (2.0 * w), 0.0, 1.0)
        mask *= 0.5 - 0.5 * np.cos(np.pi * t)
    return np.fft.irfft(spec * mask, n=n)


def _resonadores_fft(exc, modos):
    n = len(exc)
    n_fft = 1 << int(np.ceil(np.log2(max(n * 2, 64))))
    spec = np.fft.rfft(exc, n_fft)
    freqs = np.fft.rfftfreq(n_fft, 1.0 / SR)
    resp = np.zeros_like(freqs, dtype=np.complex128)
    for f0, q, g in modos:
        bw = max(8.0, f0 / max(q, 0.8))
        resp += g / (1.0 + 1j * (freqs - f0) / (bw * 0.5))
    return np.fft.irfft(spec * resp, n_fft)[:n]


def _reverb_pasillo(x, rt60=1.25, wet=0.52, damp_hz=2100.0, semilla=1987):
    rng = np.random.default_rng(semilla)
    ir_len = int(SR * min(2.4, rt60 * 1.15))
    t_ir = np.arange(ir_len) / SR
    ir = np.zeros(ir_len, dtype=np.float64)
    for ms, g in ((17, 0.30), (31, -0.24), (53, 0.20), (83, -0.15), (127, 0.11)):
        d = int(SR * ms / 1000.0)
        if d < ir_len:
            ir[d] += g
    ruido = rng.normal(0.0, 1.0, ir_len)
    tau = rt60 / 6.9
    brote = np.minimum(1.0, t_ir / 0.024)
    b_ag = _fft_filtro(ruido, 650.0, damp_hz * 1.5, roll=0.28) * np.exp(-t_ir / (tau * 0.38))
    b_md = _fft_filtro(ruido, 140.0, damp_hz, roll=0.28) * np.exp(-t_ir / (tau * 0.78))
    b_gr = _fft_filtro(ruido, 40.0, 280.0, roll=0.28) * np.exp(-t_ir / tau)
    difusa = (0.34 * b_ag + 0.72 * b_md + 0.80 * b_gr) * brote
    difusa = difusa / (np.sqrt(np.sum(difusa ** 2)) + 1e-9) * 0.84
    ir += difusa
    n_fft = 1 << int(np.ceil(np.log2(len(x) + ir_len)))
    humedo = np.fft.irfft(np.fft.rfft(x, n_fft) * np.fft.rfft(ir, n_fft), n_fft)[:len(x)]
    return x + wet * humedo


def _pulso_glotal(f_inst, rng, jitter=0.008):
    """Excitacion glotal realista (diente de sierra suavizado con jitter vocal y riqueza armonica)."""
    n = len(f_inst)
    f_jit = f_inst * (1.0 + _fft_filtro(rng.normal(0.0, jitter, n), None, 35.0))
    fase = np.cumsum(f_jit) / SR
    frac = fase - np.floor(fase)
    # Forma glotal LF simplificada: subida suave + cierre abrupto -> armonicos naturales de voz humana
    seno = np.maximum(0.0, np.sin(np.pi * np.clip(frac / 0.65, 0.0, 1.0)))
    g = np.where(frac < 0.65, seno ** 1.4, -0.35 * np.exp(-(frac - 0.65) / 0.06))
    return g - np.mean(g)


def _tts_a_pcm(texto, voz, rate="+0%", pitch="+0Hz", tmp=None):
    """Sintetiza voz humana neural con edge-tts y la decodifica a float64 mono 22.05 kHz."""
    mp3 = os.path.join(tmp, f"tts_{abs(hash((texto, voz, rate, pitch)))}.mp3")
    asyncio.run(edge_tts.Communicate(texto, voice=voz, rate=rate, pitch=pitch).save(mp3))
    p = subprocess.run(
        [FFMPEG, "-v", "error", "-i", mp3, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    )
    arr = np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)
    pk = float(np.max(np.abs(arr))) + 1e-9
    nz = np.where(np.abs(arr) > pk * 0.025)[0]
    if len(nz) > 0:
        arr = arr[max(0, nz[0] - 80):min(len(arr), nz[-1] + 240)]
    return arr / (float(np.max(np.abs(arr))) + 1e-9)


def _ralentizar(arr, factor):
    """Simula bajar la velocidad de cinta analogica (baja tono + alarga duracion, exacto como FNAF 1)."""
    n_out = max(32, int(round(len(arr) / factor)))
    return np.interp(np.linspace(0.0, len(arr) - 1.0, n_out), np.arange(len(arr)), arr)


# ─────────────────────────────────────────────────────────────
# 1. FREDDY: Risa grave ralentizada y cavernosa (estilo FNAF 1)
# ─────────────────────────────────────────────────────────────

def freddy_risa(semilla, tmp):
    """Risa profunda, descendente y hueca de Freddy Fazbear (5B, 5D y 5E aprobadas):
    risa humana real (Dominio Publico) sin intro teatral, con caida de tono descendente
    ('HO—Ho—ho—ho...'), resonancia hueca de traje animatronico y eco cavernoso oscuro."""
    del tmp  # 100% offline usando referencia/foley-cc0/evil_laughter_pd.ogg
    variante = int(semilla) % 3
    perfiles = [
        # 5B: 4 risas descendentes huecas (clasica FNAF 1)
        (13.55, 14.37, 0.72, 0.56, 1.20, 2.10, 0.72, 1500.0, 804),
        # 5D: 5 risas mas profundas y lentas (pasillo oscuro)
        (13.55, 14.56, 0.68, 0.52, 1.25, 2.20, 0.73, 1450.0, 812),
        # 5E: 4 risas descendentes mas cercanas/presentes
        (9.21,   9.95, 0.75, 0.58, 1.10, 1.85, 0.65, 1720.0, 813),
    ]
    t0, t1, sp_ini, sp_fin, tail_s, rt60, wet, hi_hz, sem_rev = perfiles[variante]
    src = _cargar_audio(FOLEY_DIR / "evil_laughter_pd.ogg", velocidad=1.0, recortar_inicio=False)
    seg = _fade(src[int(t0 * SR):int(t1 * SR)].copy(), 0.015, 0.060)
    curva_vel = np.linspace(sp_ini, sp_fin, len(seg))
    pos_out = np.cumsum(1.0 / curva_vel)
    pos_out -= pos_out[0]
    n_out = int(pos_out[-1]) + 1
    warped = np.interp(np.arange(n_out), pos_out, seg) * np.linspace(1.06, 0.72, n_out)

    x = np.zeros(len(warped) + int(SR * tail_s), dtype=np.float64)
    x[:len(warped)] = warped
    x = _reverb_pasillo(x, rt60=rt60, wet=wet, damp_hz=hi_hz * 0.82, semilla=sem_rev)
    # EQ de cavidad hueca de traje animatronico (145 Hz cuerpo + 285 Hz hueco + recorte >1.4 kHz)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    gain = np.ones_like(freqs)
    for f0, bw, gdb in ((145.0, 65.0, 4.0), (285.0, 95.0, 2.5), (700.0, 200.0, 1.5), (1400.0, 450.0, -4.5)):
        g = 10.0 ** (gdb / 20.0)
        gain *= 1.0 + (g - 1.0) * np.exp(-0.5 * ((freqs - f0) / bw) ** 2)
    x = np.fft.irfft(spec * gain, n=len(x))
    x = _fft_filtro(x, 45.0, hi_hz, roll=0.30)
    x = np.tanh(_norm(x) * 1.32) / np.tanh(1.32)
    return _fade(_norm(x, 0.93), 0.010, 0.42).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 2. FOXY: Tarareo pirata desde Pirate Cove (`pirate_song2`)
# ─────────────────────────────────────────────────────────────

def foxy_canto(tmp):
    """Tarareo pirata fantasmal y amortiguado detras de la cortina de Pirate Cove (6A aprobado):
    canturreo humano suave ('mm, mm, da-de-dum...') con timbre natural, swing perezoso,
    respiraciones sutiles, filtro de cortina y eco oscuro de pasillo."""
    clips = {
        "dum_long": _tts_a_pcm("duuuum", "en-US-AndrewNeural", rate="-30%", pitch="-10Hz", tmp=tmp),
        "dum_2":    _tts_a_pcm("dumm",   "en-US-AndrewNeural", rate="-22%", pitch="-8Hz",  tmp=tmp),
        "da_soft":  _tts_a_pcm("da",     "en-US-AndrewNeural", rate="-18%", pitch="-6Hz",  tmp=tmp),
        "de_soft":  _tts_a_pcm("duh",    "en-US-AndrewNeural", rate="-20%", pitch="-7Hz",  tmp=tmp),
        "mm_soft":  _tts_a_pcm("hmmm",   "en-US-AndrewNeural", rate="-32%", pitch="-10Hz", tmp=tmp),
    }

    def _limpiar_silaba(arr, frac=0.78):
        m = max(64, int(len(arr) * frac))
        return _fade(arr[:m].copy(), 0.018, 0.085)

    syl_dum  = _limpiar_silaba(clips["dum_long"], 0.80)
    syl_dum2 = _limpiar_silaba(clips["dum_2"], 0.78)
    syl_mm   = _limpiar_silaba(clips["mm_soft"], 0.82)
    syl_da   = _limpiar_silaba(clips["da_soft"], 0.72)
    syl_de   = _limpiar_silaba(clips["de_soft"], 0.74)

    dur = 8.1
    n = int(SR * dur)
    out = np.zeros(n, dtype=np.float64)
    secuencia = [
        (0.35, syl_mm,    0.0, 0.82),
        (0.98, syl_mm,   +2.0, 0.85),
        (1.52, syl_da,   +3.0, 0.78),
        (1.79, syl_de,   +2.0, 0.75),
        (2.07, syl_dum,   0.0, 0.88),
        (3.16, syl_da,    0.0, 0.74),
        (3.44, syl_de,   +2.0, 0.76),
        (3.70, syl_da,   +3.0, 0.82),
        (4.00, syl_de,   +2.0, 0.76),
        (4.26, syl_da,    0.0, 0.75),
        (4.56, syl_dum2, -2.0, 0.86),
        (5.66, syl_de,   -2.0, 0.68),
        (5.97, syl_da,    0.0, 0.70),
        (6.30, syl_mm,   -3.0, 0.72),
    ]
    for t0, src_syl, semi, amp in secuencia:
        ratio = 2.0 ** (semi / 12.0)
        seg = _fade(_ralentizar(src_syl, ratio * 0.92), 0.022, 0.095)
        _mezclar(out, seg, t0, amp)

    rng = np.random.default_rng(631)
    t = np.arange(n) / SR
    for tb in (2.86, 5.38):
        benv = np.exp(-0.5 * ((t - tb) / 0.11) ** 2)
        bair = _fft_filtro(rng.normal(0.0, 1.0, n), 420.0, 1650.0, roll=0.35)
        out += (bair / (np.std(bair) + 1e-9)) * 0.042 * benv

    x = _reverb_pasillo(out, rt60=1.95, wet=0.68, damp_hz=1300.0, semilla=631)
    x = _fft_filtro(x, 95.0, 1440.0, roll=0.34)
    x = np.tanh(_norm(x) * 1.15) / np.tanh(1.15)
    air = _fft_filtro(rng.normal(0.0, 1.0, n), 280.0, 1700.0) * 0.009
    return _fade(_norm(x * 0.85 + air, 0.86), 0.08, 0.60).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 3. FOXY: Corrida frenetica por el Pasillo Oeste (`run.wav`)
# ─────────────────────────────────────────────────────────────

def foxy_corrida():
    """Carrera frenetica y pesada de Foxy acercandose a toda velocidad por el Pasillo Oeste:
    10 pisadas metalicas rapidas y contundentes en crescendo brutal (~2.25 s)."""
    rng = np.random.default_rng(19874)
    dur = 2.25
    n = int(SR * dur)
    x = np.zeros(n, dtype=np.float64)

    # Tiempos ligeramente irregulares y acelerados, subiendo en volumen/brillo al acercarse a la puerta
    tiempos = [0.02, 0.24, 0.45, 0.65, 0.85, 1.04, 1.23, 1.42, 1.61, 1.80, 1.98]
    for idx, t0 in enumerate(tiempos):
        prog = idx / max(1, len(tiempos) - 1)
        gan = 0.42 + 0.68 * (prog ** 1.15)
        corte_hi = 2200.0 + 4200.0 * prog  # empieza mas lejano/oscuro y termina pegado a la puerta!
        i_c = idx % 5
        i_m = (idx + 2) % 5
        i_p = (idx * 3 + 1) % 5
        piso = _fft_filtro(_foley(f"footstep_concrete_00{i_c}.ogg", rng.uniform(0.95, 1.12)), 85, corte_hi)
        metal = _fft_filtro(_foley(f"scifi_metal_00{i_m}.ogg", rng.uniform(1.06, 1.22)), 140, corte_hi)
        peso = _fft_filtro(_foley(f"impact_punch_heavy_00{i_p}.ogg", rng.uniform(0.88, 1.02)), 38, 1050)
        placa = _fft_filtro(_foley(f"impact_plate_heavy_00{i_m}.ogg", rng.uniform(1.05, 1.20)), 220, corte_hi)
        _mezclar(x, piso, t0, 0.90 * gan)
        _mezclar(x, metal, t0, 1.15 * gan)
        _mezclar(x, peso, t0, 1.05 * gan)
        _mezclar(x, placa, t0 + 0.025, 0.48 * gan)

    x = _reverb_pasillo(x, rt60=0.85, wet=0.38, damp_hz=2600.0, semilla=404)
    x = np.tanh(_norm(x) * 1.55) / np.tanh(1.55)
    return _fade(_norm(x, 0.97), 0.005, 0.10).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 4. FOXY: Estrellon violento contra la puerta blindada (`knock2`)
# ─────────────────────────────────────────────────────────────

def foxy_golpe_puerta(semilla):
    """Golpe brutal y resonante de Foxy estampandose contra la puerta de acero cerrada:
    impacto subgrave de tonelada + plancha de acero hueca + vibracion de rieles metalicos."""
    rng = np.random.default_rng(semilla)
    dur = 0.72
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)

    i_p1 = int(semilla) % 5
    i_p2 = (int(semilla) + 2) % 5
    i_m1 = (int(semilla) + 1) % 5
    i_pun = (int(semilla) * 3) % 5

    # 1) Impacto masivo de cuerpo y gancho metalico contra la hoja de acero blindado
    peso = _fft_filtro(_foley(f"impact_punch_heavy_00{i_pun}.ogg", rng.uniform(0.55, 0.66)), 28, 820)
    placa1 = _fft_filtro(_foley(f"impact_plate_heavy_00{i_p1}.ogg", rng.uniform(0.70, 0.82)), 90, 5200)
    acero = _fft_filtro(_foley(f"scifi_metal_00{i_m1}.ogg", rng.uniform(0.76, 0.90)), 120, 5600)
    _mezclar(x, peso, 0.000, 1.55)
    _mezclar(x, placa1, 0.000, 1.40)
    _mezclar(x, acero, 0.003, 1.15)

    # Boom subgrave de puerta gigante sacudiendo el muro de la oficina
    f_sub = 34.0 + 78.0 * np.exp(-t / 0.022)
    x += 1.05 * np.sin(2 * np.pi * np.cumsum(f_sub) / SR) * np.minimum(1.0, t / 0.0012) * np.exp(-t / 0.14)

    # 2) Resonancia hueca de hoja gruesa de acero + traqueteo violento en las guias/rieles
    det = rng.uniform(0.95, 1.05)
    for f0, a, tau in ((112, 0.62, 0.22), (186, 0.50, 0.18), (318, 0.40, 0.14),
                       (565, 0.34, 0.11), (920, 0.26, 0.085), (1490, 0.18, 0.06)):
        x += a * np.sin(2 * np.pi * f0 * det * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)

    # Traqueteo secundario de la puerta rebotando en el marco (32 ms y 76 ms despues)
    placa2 = _fft_filtro(_foley(f"impact_plate_heavy_00{i_p2}.ogg", rng.uniform(1.08, 1.24)), 220, 4800)
    _mezclar(x, placa2, rng.uniform(0.030, 0.044), 0.72)
    _mezclar(x, placa2, rng.uniform(0.072, 0.095), 0.36)

    x = _reverb_pasillo(x, rt60=0.90, wet=0.40, damp_hz=2300.0, semilla=semilla + 17)
    x = _fft_filtro(x, 30.0, 6200.0)
    x = np.tanh(_norm(x) * 1.72) / np.tanh(1.72)
    return _fade(_norm(x, 0.98), 0.002, 0.07).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 5. CHICA EN COCINA (CAM 6): Estruendo de ollas y sartenes
# ─────────────────────────────────────────────────────────────

def cocina_ollas(semilla):
    """Estruendo metalico caotico y realista de ollas, bandejas y sartenes cayendo en la cocina
    (foley real de metal/chapa + rebotes secos sobre azulejo; cero campanas agudas)."""
    rng = np.random.default_rng(semilla)
    dur = 1.60
    n = int(SR * dur)
    x = np.zeros(n, dtype=np.float64)

    # 4-5 golpes escalonados de ollas, bandejas y sartenes golpeandose entre si
    instantes = sorted(rng.uniform(0.02, 0.82, int(rng.integers(4, 6))))
    for k, t0 in enumerate(instantes):
        i_p = (int(semilla) + k) % 5
        i_m = (int(semilla) + k * 2 + 1) % 5
        amp = rng.uniform(0.65, 1.05) * (1.0 if k == 0 else 0.84)
        pl = _fft_filtro(_foley(f"impact_plate_heavy_00{i_p}.ogg", rng.uniform(1.35, 2.05)), 280, 6200)
        ac = _fft_filtro(_foley(f"scifi_metal_00{i_m}.ogg", rng.uniform(1.45, 2.15)), 340, 6400)
        _mezclar(x, pl, t0, 1.10 * amp)
        _mezclar(x, ac, t0 + 0.008, 0.85 * amp)
        # Resonancia hueca corta de cacerola de acero inoxidable (cola corta, sin sonar a campana!)
        i0 = int(t0 * SR)
        m = min(int(0.28 * SR), n - i0)
        if m > 64:
            tk = np.arange(m) / SR
            base = rng.uniform(410, 820)
            cacerola = sum(
                a * np.sin(2 * np.pi * base * r * tk + rng.uniform(0, 6.28)) * np.exp(-tk / tau)
                for r, a, tau in ((1.0, 0.45, 0.065), (1.63, 0.38, 0.052), (2.41, 0.30, 0.042), (3.58, 0.22, 0.030))
            )
            x[i0:i0 + m] += 0.42 * amp * cacerola

    # Rebote final de tapa/bandeja sobre el suelo de azulejo
    tb = instantes[-1] + 0.16
    dt = 0.092
    for r in range(6):
        if tb >= dur - 0.14:
            break
        pl_reb = _fft_filtro(_foley(f"impact_plate_heavy_00{(int(semilla) + r) % 5}.ogg", rng.uniform(1.8, 2.4)), 480, 5800)
        _mezclar(x, pl_reb[:int(SR * 0.09)], tb, 0.55 * (0.78 ** r))
        tb += dt
        dt *= 0.74

    # Eco crudo de cocina de azulejos pasado por microfono CCTV (CAM 6 solo audio)
    x = _reverb_pasillo(x, rt60=1.05, wet=0.52, damp_hz=3200.0, semilla=semilla + 88)
    x = _fft_filtro(x, 240.0, 4600.0, roll=0.25)
    return _fade(_norm(x, 0.90), 0.004, 0.12).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 6. FREDDY EN COCINA (CAM 6): Toreador March amortiguada
# ─────────────────────────────────────────────────────────────

def toreador_cocina(rp_dir):
    """Version amortiguada y distante de Toreador March como si sonara por el microfono
    de solo-audio de CAM 6 cuando Freddy esta escondido en la Cocina!"""
    orig = rp_dir / "sounds" / "fnaf1" / "toreador_musicbox.ogg"
    if orig.exists():
        raw = _cargar_audio(orig, velocidad=1.0, recortar_inicio=False)
        raw = raw[:int(SR * 11.0)]
    else:
        raw = _t(6.0) * 0.0
    x = _fft_filtro(raw, 340.0, 2150.0, roll=0.30)
    x = _reverb_pasillo(x, rt60=1.35, wet=0.62, damp_hz=1700.0, semilla=606)
    rng = np.random.default_rng(606)
    # Leve estatica de microfono CCTV antiguo
    x = _norm(x, 0.76) + _fft_filtro(rng.normal(0.0, 1.0, len(x)), 450.0, 3200.0) * 0.024
    return _fade(_norm(x, 0.78), 0.12, 0.45).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 7. PUERTAS BLINDADAS DE LA OFICINA (cerrar / abrir)
# ─────────────────────────────────────────────────────────────

def puerta_acero(cerrar=True):
    """Puerta de seguridad neumatica de acero FNAF 1 (reemplaza piston + yunque de Minecraft)."""
    rng = np.random.default_rng(701 if cerrar else 702)
    dur = 0.56 if cerrar else 0.48
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)

    if cerrar:
        # 0.00..0.11 s: deslizamiento neumatico/hidraulico rapido bajando la hoja
        m_sw = int(SR * 0.13)
        ts = np.arange(m_sw) / SR
        aire = _fft_filtro(rng.normal(0, 1, m_sw), 280, 2400) * np.sin(np.pi * ts / 0.13)
        rail = np.sin(2 * np.pi * (240 - 110 * ts / 0.13) * ts) * 0.35
        x[:m_sw] += 0.52 * _norm(aire + rail)

        # 0.10 s: GOLPE SECO Y PESADO de acero blindado trancando contra el suelo!
        _mezclar(x, _fft_filtro(_foley("impact_plate_heavy_000.ogg", 0.78), 75, 4200), 0.095, 1.35)
        _mezclar(x, _fft_filtro(_foley("impact_punch_heavy_002.ogg", 0.68), 32, 850), 0.095, 1.25)
        _mezclar(x, _fft_filtro(_foley("scifi_metal_003.ogg", 0.84), 110, 3800), 0.102, 0.92)
        # Traba de seguro metalico (0.145 s)
        _mezclar(x, _fft_filtro(_foley("impact_plate_heavy_003.ogg", 1.35), 360, 5200), 0.148, 0.48)
    else:
        # 0.00 s: destrabe metalico + golpe breve
        _mezclar(x, _fft_filtro(_foley("impact_plate_heavy_004.ogg", 1.18), 180, 4000), 0.000, 0.85)
        # 0.04..0.34 s: subida neumatica/mecanica por los rieles
        i0, m_up = int(SR * 0.03), int(SR * 0.30)
        tu = np.arange(m_up) / SR
        u = tu / 0.30
        motor = (np.sin(2 * np.pi * np.cumsum(135 + 145 * u) / SR) * 0.45 +
                 _fft_filtro(rng.normal(0, 1, m_up), 380, 2800) * 0.60) * (np.sin(np.pi * u) ** 0.6)
        x[i0:i0 + m_up] += 0.62 * _norm(motor)
        # 0.28 s: tope superior amortiguado
        _mezclar(x, _fft_filtro(_foley("scifi_metal_001.ogg", 1.05), 110, 2600), 0.27, 0.72)

    x = np.tanh(_norm(x) * 1.45) / np.tanh(1.45)
    return _fade(_norm(x, 0.94), 0.003, 0.05).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 8. ZUMBIDO FLUORESCENTE DE LUZ DE PASILLO (`BallastHum`)
# ─────────────────────────────────────────────────────────────

def luz_zumbido():
    """Zumbido electrico agudo de balastro fluorescente viejo al encender LIGHT (reemplaza horno!)."""
    rng = np.random.default_rng(808)
    dur = 2.2
    t = _t(dur)
    hum = (0.52 * np.sin(2 * np.pi * 120 * t) +
           0.40 * np.sin(2 * np.pi * 240 * t + 0.5) +
           0.28 * np.sin(2 * np.pi * 360 * t + 1.1) +
           0.18 * np.sin(2 * np.pi * 600 * t) +
           0.11 * np.sin(2 * np.pi * 840 * t))
    # Leve chisporroteo de tubo fluorescente inestable
    spark = _fft_filtro(rng.normal(0, 1, len(t)), 1400, 5200) * (0.28 + 0.72 * (rng.random(len(t)) > 0.985))
    flicker = 0.86 + 0.14 * np.sin(2 * np.pi * 7.3 * t) * np.sin(2 * np.pi * 19.0 * t)
    x = (hum + 0.35 * spark) * flicker
    return _fade(_norm(x, 0.72), 0.04, 0.14).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 9. APAGON 0% ENERGIA (`powerdown.wav`)
# ─────────────────────────────────────────────────────────────

def apagon_corte():
    """Corte total de electricidad: golpe de disyuntor + ventilador/generador cayendo a 0 Hz."""
    rng = np.random.default_rng(909)
    dur = 3.4
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)

    # Golpe seco de disyuntor general cayendo en t = 0
    _mezclar(x, _fft_filtro(_foley("impact_plate_heavy_001.ogg", 0.76), 60, 2600), 0.000, 1.15)
    _mezclar(x, _fft_filtro(_foley("impact_punch_heavy_000.ogg", 0.65), 32, 650), 0.000, 1.00)

    # Barrido descendente de turbina/balastro/ventilador muriendo lentamente (310 Hz -> 26 Hz)
    f_down = 26.0 + 284.0 * np.exp(-t / 0.92)
    ph = 2 * np.pi * np.cumsum(f_down) / SR
    spool = (0.62 * np.sin(ph) + 0.36 * np.sin(2.0 * ph + 0.4) + 0.18 * np.sin(3.0 * ph)) * np.exp(-t / 1.55)
    # Aire del ventilador frenandose
    viento = _fft_filtro(rng.normal(0, 1, n), 45, 780) * np.exp(-t / 1.30) * 0.45
    x += 0.85 * spool + viento
    x = _reverb_pasillo(x, rt60=1.20, wet=0.35, damp_hz=1500.0, semilla=909)
    return _fade(_norm(x, 0.92), 0.003, 0.35).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 10. BLIP DE CAMBIO DE CAMARA (`blip3.wav`) + ESTATICA (`garble`)
# ─────────────────────────────────────────────────────────────

def cam_blip():
    """Blip seco y caracteristico de conmutador CRT al cambiar de camara CCTV."""
    t = _t(0.14)
    rng = np.random.default_rng(1010)
    f = 1320.0 * np.exp(-t / 0.055) + 520.0
    tono = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.022)
    click = _fft_filtro(rng.normal(0, 1, len(t)), 900, 5600) * np.exp(-t / 0.006) * 0.55
    x = np.tanh((tono + click) * 1.4)
    return _fade(_norm(x, 0.84), 0.001, 0.02).astype(np.float32)


def cam_estatica(semilla):
    """Rafaga corta de interferencia/garble CRT cuando un animatronico cambia de camara."""
    rng = np.random.default_rng(semilla)
    dur = 0.85
    t = _t(dur)
    n = len(t)
    white = _fft_filtro(rng.normal(0, 1, n), 380, 5800)
    # Cortes bruscos de senal de video (efecto garble clasico FNAF 1)
    bloques = (rng.random(n // 320 + 1) > 0.32).repeat(320)[:n].astype(np.float64)
    buzz = np.sin(2 * np.pi * 60 * t) * 0.35 + np.sin(2 * np.pi * (185 + 90 * np.sin(2 * np.pi * 13 * t)) * t) * 0.28
    crackle = (rng.random(n) > 0.992).astype(np.float64) * rng.uniform(-1.6, 1.6, n)
    x = (0.72 * white + buzz + 0.5 * crackle) * (0.28 + 0.72 * bloques) * np.exp(-t / 0.55)
    return _fade(_norm(x, 0.82), 0.006, 0.10).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 11. GEMIDO / RESPIRACION ROBOTICA DE BONNIE Y CHICA
# ─────────────────────────────────────────────────────────────

def gemido_animatronico(semilla, tmp):
    """Respiracion/gemido robotico grave y rasposo (estilo Bonnie/Chica acechando en la puerta):
    voz grave humana ralentizada ~0.52x + aire hueco y eco oscuro."""
    if int(semilla) % 2 == 0:
        raw = _tts_a_pcm("hmmmmmm", "en-US-ChristopherNeural", rate="-40%", pitch="-24Hz", tmp=tmp)
        lento = _ralentizar(raw, 0.52)
    else:
        raw = _tts_a_pcm("mmmmhhh", "en-US-GuyNeural", rate="-38%", pitch="-22Hz", tmp=tmp)
        lento = _ralentizar(raw, 0.49)
    x = np.zeros(len(lento) + int(SR * 0.55), dtype=np.float64)
    x[:len(lento)] = lento
    x = _reverb_pasillo(x, rt60=0.95, wet=0.45, damp_hz=1650.0, semilla=semilla + 41)
    x = _fft_filtro(x, 60.0, 1850.0, roll=0.30)
    return _fade(_norm(x, 0.88), 0.04, 0.25).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 12. JUMPSCARE FNAF 1 (`XSCREAM` original)
# ─────────────────────────────────────────────────────────────

def jumpscare_fnaf1():
    """Alarido mecanico-inhumano brutal y saturado inspirado en el jumpscare de FNAF 1
    (reemplaza al combo Enderdragon + Ghast + Ravager de Minecraft)."""
    rng = np.random.default_rng(19879)
    dur = 1.65
    t = _t(dur)
    n = len(t)

    # 1) Nucleo de alarido FM inarmonico con modulacion rapida (el sonido chirriante metalico caracteristico!)
    f_base = 340.0 + 165.0 * np.exp(-t / 0.22) - 45.0 * (t / dur)
    mod1 = 5.4 * np.sin(2 * np.pi * 57.0 * t) + 2.8 * np.sin(2 * np.pi * 131.0 * t)
    mod2 = 3.2 * np.sin(2 * np.pi * 89.0 * t + 0.7)
    s1 = np.sin(2 * np.pi * np.cumsum(f_base) / SR + mod1)
    s2 = np.sin(2 * np.pi * np.cumsum(f_base * 1.414) / SR + mod2)
    s3 = np.sin(2 * np.pi * np.cumsum(f_base * 2.13) / SR + mod1 * 0.6)

    # 2) Formantes de grito desgarrado excitados por ruido + pulsos glotales agresivos
    exc_grito = 0.70 * _pulso_glotal(f_base * 0.92, rng, jitter=0.04) + 0.85 * rng.normal(0, 1, n)
    grito_form = _resonadores_fft(exc_grito, [
        (680, 5.5, 1.15), (1320, 6.5, 1.35), (2450, 7.0, 1.15), (3650, 6.0, 0.70)
    ])

    # 3) Choque inicial de metal/impacto en t=0 para el susto instantaneo
    choque = np.zeros(n, dtype=np.float64)
    _mezclar(choque, _foley("impact_plate_heavy_000.ogg", 0.82), 0.000, 1.1)
    _mezclar(choque, _foley("impact_punch_heavy_001.ogg", 0.64), 0.000, 1.2)

    # Modulacion pulsante brutal (~28 Hz) + clipping duro analogico de altavoz reventado
    pulso = 0.82 + 0.18 * np.sin(2 * np.pi * 27.5 * t)
    raw = (0.85 * s1 + 0.72 * s2 + 0.50 * s3 + 1.10 * _norm(grito_form)) * pulso + 0.65 * _norm(choque)
    env = np.minimum(1.0, t / 0.006) * np.exp(-np.maximum(0.0, t - 0.55) / 0.78)
    x = np.tanh(raw * env * 3.4)
    # Leve bit-crush retro de los 90s
    x = np.round(x * 16.0) / 16.0
    x = _fft_filtro(x, 60.0, 5800.0, roll=0.25)
    return _fade(_norm(x, 0.98), 0.003, 0.14).astype(np.float32)


# ─────────────────────────────────────────────────────────────
# 13. EASTER EGG: CARROUSEL / CIRCO LEJANO (`circus.wav`)
# ─────────────────────────────────────────────────────────────

def circo_lejano():
    """Melodia fantasmal y levemente desafinada de organo de carrusel lejano en la pizzeria vacia
    (easter egg raro nocturno como `circus.wav` de FNAF 1)."""
    rng = np.random.default_rng(19870)
    dur = 12.0
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)

    # Vals de feria melancolico y ligeramente siniestro en La menor (3/4 lento)
    seq = [
        (0.30, 69, 0.65), (1.00, 72, 0.55), (1.60, 76, 0.75), (2.40, 75, 0.55),
        (3.00, 72, 0.65), (3.70, 71, 0.75), (4.55, 69, 0.90),
        (5.65, 68, 0.65), (6.35, 71, 0.55), (6.95, 74, 0.75), (7.75, 72, 0.55),
        (8.35, 71, 0.65), (9.05, 68, 0.75), (9.90, 69, 1.35),
    ]
    for t0, midi, ndur in seq:
        # Desafinacion leve aleatoria tipica de organo mecanico antiguo
        f0 = 440.0 * (2.0 ** ((midi - 69 + rng.uniform(-0.18, 0.18)) / 12.0))
        i0 = int(t0 * SR)
        m = min(int((ndur + 0.35) * SR), n - i0)
        if m <= 0:
            continue
        ts = np.arange(m) / SR
        wob = 1.0 + 0.008 * np.sin(2 * np.pi * 4.2 * ts)
        ph = 2 * np.pi * np.cumsum(f0 * wob) / SR
        organ = (0.72 * np.sin(ph) + 0.34 * np.sin(2 * ph) + 0.16 * np.sin(3 * ph) +
                 0.09 * _fft_filtro(rng.normal(0, 1, m), f0 * 0.7, f0 * 2.5))
        env = np.minimum(1.0, ts / 0.05) * np.exp(-np.maximum(0.0, ts - ndur * 0.8) / 0.25)
        x[i0:i0 + m] += organ * env

    x = _reverb_pasillo(x, rt60=2.1, wet=0.76, damp_hz=1450.0, semilla=1987)
    x = _fft_filtro(x, 180.0, 2200.0, roll=0.32)
    return _fade(_norm(x, 0.68), 0.35, 1.10).astype(np.float32)


def _a_ogg(muestras, ruta_ogg, tmp, q=5):
    wav = os.path.join(tmp, os.path.basename(ruta_ogg) + ".wav")
    pcm = np.clip(muestras * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    os.makedirs(os.path.dirname(ruta_ogg), exist_ok=True)
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", str(q),
         "-fflags", "+bitexact", "-flags:a", "+bitexact", str(ruta_ogg)],
        check=True,
    )


def instalar(rp=RP_DEF):
    rp = Path(rp)
    defs = {}

    with tempfile.TemporaryDirectory() as tmp:
        # 0) Silencio de 50 ms para silenciar musica y ambiente vanilla de Minecraft Bedrock
        sil_ogg = rp / "sounds" / "fnaf1" / "silencio.ogg"
        _a_ogg(np.zeros(int(SR * 0.05), dtype=np.float32), sil_ogg, tmp, q=2)
        for vkey in VANILLA_SILENCIAR:
            cat = "music" if vkey.startswith("music.") else "ambient"
            defs[vkey] = {
                "category": cat,
                "sounds": [{"name": "sounds/fnaf1/silencio", "volume": 0.0, "load_on_low_memory": True}],
            }

        # 1) Todos los efectos de terror y ambiente FNAF 1
        lote = [
            ("freddy_risa", "hostile", 160.0, 200.0, 1.0, False, [freddy_risa(100, tmp), freddy_risa(101, tmp), freddy_risa(102, tmp)]),
            ("foxy_canto", "hostile", 12.0, 48.0, 0.9, True, [foxy_canto(tmp)]),
            ("foxy_corrida", "hostile", 16.0, 42.0, 1.0, False, [foxy_corrida()]),
            ("foxy_golpe_puerta", "hostile", 14.0, 36.0, 1.0, False, [foxy_golpe_puerta(201), foxy_golpe_puerta(202)]),
            ("cocina_ollas", "hostile", 160.0, 200.0, 0.95, False, [cocina_ollas(301), cocina_ollas(302), cocina_ollas(303), cocina_ollas(304)]),
            ("toreador_cocina", "record", 160.0, 200.0, 0.9, True, [toreador_cocina(rp)]),
            ("puerta_cerrar", "block", 8.0, 28.0, 1.0, False, [puerta_acero(True)]),
            ("puerta_abrir", "block", 8.0, 28.0, 0.95, False, [puerta_acero(False)]),
            ("luz_zumbido", "block", 8.0, 24.0, 0.72, False, [luz_zumbido()]),
            ("apagon_corte", "record", 160.0, 200.0, 1.0, False, [apagon_corte()]),
            ("cam_blip", "ui", None, None, 0.88, False, [cam_blip()]),
            ("cam_estatica", "ui", None, None, 0.85, False, [cam_estatica(401), cam_estatica(402)]),
            ("gemido_animatronico", "hostile", 8.0, 24.0, 0.9, False, [gemido_animatronico(502, tmp)]),
            ("jumpscare", "hostile", 160.0, 200.0, 1.0, False, [jumpscare_fnaf1()]),
            ("circo_lejano", "ambient", 160.0, 200.0, 0.78, True, [circo_lejano()]),
        ]

        for nombre, cat, dmin, dmax, vol, stream, muestras_lista in lote:
            archivos = []
            for i, arr in enumerate(muestras_lista):
                base = nombre if len(muestras_lista) == 1 else f"{nombre}_{i + 1}"
                _a_ogg(arr, rp / CARPETA / f"{base}.ogg", tmp)
                item = {"name": f"{CARPETA}/{base}", "volume": vol, "load_on_low_memory": True}
                if stream:
                    item["stream"] = True
                archivos.append(item)
            entry = {"category": cat, "sounds": archivos}
            if dmin is not None:
                entry["min_distance"] = dmin
            if dmax is not None:
                entry["max_distance"] = dmax
            defs[f"fnaf1.{nombre}"] = entry

        # Garantizar 2D UI (`is3D: false`, `stream: false`) para la estática de cámaras y su variante fija `cam_estatica_2`
        for s in defs["fnaf1.cam_estatica"]["sounds"]:
            s["stream"] = False
            s["is3D"] = False
        defs["fnaf1.cam_estatica_2"] = {
            "category": "ui",
            "sounds": [
                {
                    "name": f"{CARPETA}/cam_estatica_2",
                    "stream": False,
                    "volume": 0.85,
                    "load_on_low_memory": True,
                    "is3D": False,
                }
            ],
        }

    # Quitar tuberia_2 ("rugir tripas") si existia y actualizar distancias de oficina_zumbido / ventilacion_aire / ambience_office
    tub2 = rp / "sounds" / "fnaf1" / "oficina" / "tuberia_2.ogg"
    if tub2.exists():
        tub2.unlink()

    ruta_sd = rp / "sounds" / "sound_definitions.json"
    sd = json.loads(ruta_sd.read_text(encoding="utf-8"))
    sdefs = sd.setdefault("sound_definitions", {})
    sdefs.update(defs)

    # Limpiar tuberia_2 de sound_definitions.json
    if "fnaf1.tuberia" in sdefs:
        sdefs["fnaf1.tuberia"]["sounds"] = [
            s for s in sdefs["fnaf1.tuberia"].get("sounds", [])
            if (s.get("name") if isinstance(s, dict) else s) != "sounds/fnaf1/oficina/tuberia_2"
        ]

    # Oficina continua anclada al centro de oficina (9.5..56.0, stream:false -> sin recortes en camaras!)
    for k_amb in ("fnaf1.ambience_office", "fnaf1.oficina_zumbido", "fnaf1.ventilacion_aire"):
        if k_amb in sdefs:
            sdefs[k_amb]["min_distance"] = 9.5
            sdefs[k_amb]["max_distance"] = 56.0
            for s in sdefs[k_amb].get("sounds", []):
                if isinstance(s, dict):
                    s["stream"] = False

    # Musica de dia y Cuarto Custom: formato oficial Mojang (`bedrock-samples`) para `player.playMusic(..., { loop: true })`
    # `allow_concurrent_streaming: false` + `is3D: false` + loop nativo en FMOD -> CERO duplicaciones al pausar y CERO cortes en camaras!
    if "fnaf1.day_lobby_music" in sdefs:
        sdefs["fnaf1.day_lobby_music"] = {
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
    if "fnaf1.custom_room_music" in sdefs:
        sdefs["fnaf1.custom_room_music"] = {
            "category": "music",
            "max_distance": None,
            "min_distance": None,
            "sounds": [
                {
                    "allow_concurrent_streaming": False,
                    "is3D": False,
                    "load_on_low_memory": True,
                    "name": "sounds/fnaf1/custom/custom_room_music",
                    "stream": True,
                    "volume": 0.85,
                }
            ],
        }
    for n_ph in range(1, 7):
        k_ph = f"fnaf1.phone_n{n_ph}"
        if k_ph in sdefs:
            for s in sdefs[k_ph].get("sounds", []):
                if isinstance(s, dict):
                    s["allow_concurrent_streaming"] = False

    ruta_sd.write_text(json.dumps(sd, indent=2, ensure_ascii=False), encoding="utf-8")
    return sorted(k for k in defs if k.startswith("fnaf1.")), len(VANILLA_SILENCIAR)


if __name__ == "__main__":
    creados, n_sil = instalar()
    print(f"FNAF 1 SFX ({len(creados)}):", ", ".join(creados))
    print(f"Vanilla Minecraft ambient/music silenced: {n_sil} keys")
