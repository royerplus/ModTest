"""
Pisadas metálicas ORIGINALES de los animatrónicos (sintetizadas aquí con numpy + ffmpeg).

  fnaf1.paso_metal          4 variantes de caminata pesada: golpe sordo del pie contra el piso,
                            chasis de acero que vibra, tornillos y placas sueltas que repiquetean,
                            y un servo (variantes impares) o un escape neumático (pares)
  fnaf1.paso_metal_rapido   3 variantes de carrera: más secas, agudas y cortas

Uso:
    python tools/fnaf1_pasos_metal.py      (también lo llama tools/fnaf1_animatronics.py)

Escribe RP/sounds/fnaf1/animatronicos/*.ogg y las fusiona en RP/sounds/sound_definitions.json
(conserva todas las definiciones existentes).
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
RP_DEF = ROOT / "mod-fnaf1" / "RP"
FOLEY_DIR = ROOT / "referencia" / "foley-cc0"
CARPETA = "sounds/fnaf1/animatronicos"
_FOLEY_CACHE = {}


def _cargar_foley(nombre, velocidad=1.0):
    """Carga un sample real de foley CC0 (.ogg) a 22.05 kHz mono y lo remuestrea para ajustar peso/tono."""
    if nombre not in _FOLEY_CACHE:
        ruta = FOLEY_DIR / nombre
        p = subprocess.run(
            [FFMPEG, "-v", "error", "-i", str(ruta), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
            capture_output=True,
            check=True,
        )
        arr = np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)
        # Quitar silencio inicial para que el impacto arranque justo en t = 0
        pico = np.max(np.abs(arr)) + 1e-9
        idx = np.where(np.abs(arr) > pico * 0.025)[0]
        if len(idx) > 0 and idx[0] > 4:
            arr = arr[max(0, idx[0] - 4):]
        _FOLEY_CACHE[nombre] = arr / (np.max(np.abs(arr)) + 1e-9)

    base = _FOLEY_CACHE[nombre]
    if abs(velocidad - 1.0) < 1e-3:
        return base.copy()
    n_out = max(16, int(round(len(base) / velocidad)))
    pos = np.linspace(0.0, len(base) - 1.0, n_out)
    return np.interp(pos, np.arange(len(base)), base)


def _mezclar(dest, src, offset_seg, ganancia=1.0):
    i0 = int(round(offset_seg * SR))
    if i0 >= len(dest):
        return
    m = min(len(src), len(dest) - i0)
    if m > 0:
        dest[i0:i0 + m] += src[:m] * ganancia


def _t(seg):
    return np.arange(int(SR * seg)) / SR


def _un_polo(x, corte_hz, alto=False):
    a = (1.0 / SR) / (1.0 / (2 * np.pi * corte_hz) + 1.0 / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc)
        y[i] = acc
    return x - y if alto else y


def _banda(x, f0, q):
    """Pasa-banda resonante (biquad RBJ)."""
    w0 = 2 * np.pi * f0 / SR
    al = np.sin(w0) / (2 * q)
    c = np.cos(w0)
    b0, b2 = al / (1 + al), -al / (1 + al)
    a1, a2 = -2 * c / (1 + al), (1 - al) / (1 + al)
    y = np.empty_like(x)
    x1 = x2 = y1 = y2 = 0.0
    for i, v in enumerate(x):
        o = b0 * v + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1 = x1, v
        y2, y1 = y1, o
        y[i] = o
    return y


def pisada(semilla, corrida=False):
    """Pisada animatrónica METÁLICA, PESADA Y GRUESA (estilo endoesqueleto masivo de acero/hierro FNAF 1):
    Mezcla grabaciones reales de foley CC0 (acero industrial grueso `scifi_metal` + peso masivo
    `impact_punch_heavy` + impacto en concreto/loseta `footstep_concrete` + eco oscuro de pasillo).
    Cero sonidos de Minecraft, cero latas delgadas ni cascabeleo agudo."""
    rng = np.random.default_rng(semilla)
    dur = 0.38 if corrida else 0.68
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)

    i_m1 = int(semilla) % 5
    i_m2 = (int(semilla) + 2) % 5
    i_pun = (int(semilla) * 3) % 5
    i_con = (int(semilla) + 1) % 5

    if not corrida:
        # CAMINATA PESADA DE ANIMATRÓNICO (~250 kg de acero grueso sobre loseta):
        # 1) Protagonista: golpe real de acero industrial GRUESO y profundo (ralentizado 0.80-0.92x -> metal masivo!)
        metal_grueso = _cargar_foley(f"scifi_metal_00{i_m1}.ogg", rng.uniform(0.80, 0.92))
        metal_grueso = _un_polo(metal_grueso, 2600)
        _mezclar(x, metal_grueso, 0.000, 1.18)

        # 2) Peso contundente en el pecho y suelo (golpe masivo grave filtrado < 900 Hz)
        peso = _cargar_foley(f"impact_punch_heavy_00{i_pun}.ogg", rng.uniform(0.74, 0.84))
        peso = _un_polo(peso, 950)
        _mezclar(x, peso, 0.000, 0.88)

        # 3) Contacto real de pie rígido contra piso de concreto/loseta (oscuro y denso)
        piso = _cargar_foley(f"footstep_concrete_00{i_con}.ogg", rng.uniform(0.68, 0.78))
        piso = _un_polo(piso, 1900)
        _mezclar(x, piso, 0.000, 0.56)

        # 4) Segundo golpe más seco y grueso al asentar toda la planta / traba metálica (~82-104 ms después)
        retardo = rng.uniform(0.082, 0.104)
        metal_apoyo = _cargar_foley(f"scifi_metal_00{i_m2}.ogg", rng.uniform(1.02, 1.16))
        metal_apoyo = _un_polo(metal_apoyo, 2100)
        placa_oscura = _un_polo(_cargar_foley(f"impact_plate_heavy_00{i_m1}.ogg", rng.uniform(0.60, 0.70)), 1450)
        _mezclar(x, metal_apoyo, retardo, 0.48)
        _mezclar(x, placa_oscura, retardo, 0.30)

        # 5) Eco oscuro de pasillo de pizzería (baja los agudos para sensación enorme y pesada)
        seco = x.copy()
        for ms, g in ((22, 0.28), (44, 0.19), (74, 0.12), (112, 0.07)):
            d = int(SR * ms / 1000.0)
            if d < n:
                x[d:] += g * _un_polo(seco[:-d], 1750)
    else:
        # CARRERA PESADA POR EL PASILLO (pasos rápidos, contundentes y metálicos gruesos — ej. Foxy!)
        metal_run = _cargar_foley(f"scifi_metal_00{i_m1}.ogg", rng.uniform(1.02, 1.15))
        metal_run = _un_polo(metal_run, 3100)
        _mezclar(x, metal_run, 0.000, 1.22)

        peso_run = _cargar_foley(f"impact_punch_heavy_00{i_pun}.ogg", rng.uniform(0.92, 1.05))
        peso_run = _un_polo(peso_run, 1100)
        _mezclar(x, peso_run, 0.000, 0.80)

        piso_run = _cargar_foley(f"footstep_concrete_00{i_con}.ogg", rng.uniform(0.88, 1.02))
        piso_run = _un_polo(piso_run, 2300)
        _mezclar(x, piso_run, 0.000, 0.58)

        # Asentamiento rápido de acero grueso (32-44 ms después)
        retardo = rng.uniform(0.032, 0.044)
        metal_clunk = _cargar_foley(f"scifi_metal_00{i_m2}.ogg", rng.uniform(1.18, 1.32))
        metal_clunk = _un_polo(metal_clunk, 2400)
        placa_oscura = _un_polo(_cargar_foley(f"impact_plate_heavy_00{i_m2}.ogg", rng.uniform(0.75, 0.88)), 1650)
        _mezclar(x, metal_clunk, retardo, 0.45)
        _mezclar(x, placa_oscura, retardo, 0.28)

        # Eco tenso y oscuro de corredor
        seco = x.copy()
        for ms, g in ((17, 0.25), (34, 0.16), (56, 0.10)):
            d = int(SR * ms / 1000.0)
            if d < n:
                x[d:] += g * _un_polo(seco[:-d], 2100)

    # Saturación cálida analógica para cuerpo denso de hierro macizo (claro en PC y celular)
    x = np.tanh(x * 1.18)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.95
    fo = int(SR * 0.03)
    x[-fo:] *= np.linspace(1.0, 0.0, fo)
    return x.astype(np.float32)


def golpe_chasis(semilla, _variante):
    """Toque amortiguado de nudillo contra chapa hueca."""
    t = _t(.21)
    tono = np.random.default_rng(semilla).uniform(.94, 1.06)
    modos = [(167, .58, .048), (363, .31, .036), (708, .19, .043), (1215, .11, .024)]
    chapa = sum(a * np.sin(2 * np.pi * hz * tono * t) * np.exp(-t / cola) for hz, a, cola in modos)
    return chapa * np.minimum(t / .0015, 1) * np.minimum((t[-1] - t) / .012, 1)


def despertar_metal(semilla, _variante):
    """v11: encendido animatrónico metálico LEVE al despertar en el escenario:
    relé eléctrico suave + servo de cuello subiendo la cabeza + leve chasquido de párpados/óptica + tope metálico."""
    rng = np.random.default_rng(semilla)
    dur = 1.15
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)
    tono = rng.uniform(0.95, 1.05)

    # 1) t=0.00 s: chasquido breve de relé / desbloqueo mecánico del cuello
    m_clic = int(SR * 0.032)
    tc = np.arange(m_clic) / SR
    clic = (0.45 * np.sin(2 * np.pi * 1350 * tono * tc) + 0.30 * np.sin(2 * np.pi * 2420 * tono * tc)) * np.exp(-tc / 0.006)
    clic += 0.35 * _banda(rng.normal(0, 1, m_clic), 1950 * tono, 3.0) * np.exp(-tc / 0.004)
    x[:m_clic] += 0.36 * clic

    # 2) t=0.05..0.58 s: motor servo del cuello levantando la cabeza (zumbido de engranaje leve, cálido, no estridente)
    i0, i1 = int(SR * 0.05), int(SR * 0.58)
    ts = np.arange(i1 - i0) / SR
    u = ts / (ts[-1] + 1e-9)
    # Sube de 112 Hz a 192 Hz al acelerar el cuello y baja a 148 Hz al frenar arriba
    f_servo = tono * (112.0 + 82.0 * np.sin(np.pi * np.clip(u * 1.08, 0.0, 1.0)) ** 0.85)
    fase = 2 * np.pi * np.cumsum(f_servo) / SR
    diente = 1.0 + 0.22 * np.sin(2 * np.pi * (34.0 * tono) * ts)
    servo = (0.55 * np.sin(fase) + 0.34 * np.sin(2.0 * fase + 0.4) + 0.16 * np.sin(3.0 * fase)) * diente
    # Pequeño roce metálico de rodamientos filtrado
    roce = _banda(rng.normal(0, 1, len(ts)), 780 * tono, 2.2) * (0.28 + 0.18 * np.sin(2 * np.pi * 19.0 * ts))
    env_s = np.minimum(1.0, ts / 0.06) * np.minimum(1.0, (ts[-1] - ts) / 0.09)
    x[i0:i1] += 0.34 * _un_polo(servo + 0.45 * roce, 1650) * env_s

    # 3) t=0.39 s: doble chasquido fino y metálico de los párpados abriéndose + leve pulso eléctrico de los ojos rojos
    for off, gan, f_parp in ((0.39, 0.30, 1180.0), (0.43, 0.20, 1620.0)):
        j = int(SR * off)
        w = int(SR * 0.055)
        if j + w < n:
            tp = np.arange(w) / SR
            parp = (0.55 * np.sin(2 * np.pi * f_parp * tono * tp)
                    + 0.35 * np.sin(2 * np.pi * (f_parp * 1.78) * tono * tp)) * np.exp(-tp / 0.011)
            parp += 0.30 * _banda(rng.normal(0, 1, w), 2300 * tono, 3.5) * np.exp(-tp / 0.005)
            x[j:j + w] += gan * parp

    # Zumbido óptico muy sutil mientras brillan los ojos rojos (0.41..0.96 s)
    j0, j1 = int(SR * 0.41), int(SR * 0.96)
    to = np.arange(j1 - j0) / SR
    env_o = np.sin(np.pi * to / (to[-1] + 1e-9)) ** 1.3
    hum = 0.65 * np.sin(2 * np.pi * 248 * tono * to) + 0.25 * np.sin(2 * np.pi * 496 * tono * to)
    x[j0:j1] += 0.11 * hum * env_o

    # 4) t=0.52 s: tope amortiguado metálico cuando la cabeza llega arriba (foley real suavizado)
    idx_m = int(semilla) % 5
    metal = _cargar_foley(f"scifi_metal_00{idx_m}.ogg", rng.uniform(0.95, 1.08))
    metal = _un_polo(metal, 1350)
    m_env = np.exp(-np.arange(len(metal)) / (SR * 0.11))
    _mezclar(x, metal * m_env, 0.51, 0.26)

    # Eco muy suave del escenario
    seco = x.copy()
    for ms, g in ((26, 0.20), (54, 0.11)):
        d = int(SR * ms / 1000.0)
        if d < n:
            x[d:] += g * _un_polo(seco[:-d], 1500)

    x = np.tanh(x * 1.05)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.78
    fo = int(SR * 0.06)
    x[-fo:] *= np.linspace(1.0, 0.0, fo)
    return x.astype(np.float32)


def mano_puerta(semilla, _variante):
    """v12: golpe seco y agarre pesado de la mano metálica/acolchada del animatrónico contra la parte
    superior interna del marco de acero de la puerta de la oficina."""
    rng = np.random.default_rng(semilla)
    dur = 0.44
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)
    tono = rng.uniform(0.94, 1.06)
    idx_p = int(semilla) % 5
    idx_m = (int(semilla) + 2) % 5

    # 1) t=0.000 s: palmada pesada contra la placa de acero superior del marco de la puerta
    placa = _cargar_foley(f"impact_plate_heavy_00{idx_p}.ogg", rng.uniform(0.86, 0.98))
    placa = _un_polo(placa, 2400)
    _mezclar(x, placa, 0.000, 1.05)

    # Golpe grave sordo de masa y presión en el dintel
    fase = 2 * np.pi * np.cumsum(68.0 + 78.0 * np.exp(-t / 0.022)) / SR
    x += 0.50 * np.sin(fase) * np.minimum(1.0, t / 0.002) * np.exp(-t / 0.068)

    # 2) t=0.006 s: vibración metálica hueca del marco/hoja levantada arriba de la puerta
    metal = _cargar_foley(f"scifi_metal_00{idx_m}.ogg", rng.uniform(1.00, 1.14))
    metal = _un_polo(metal, 2600)
    m_env = np.exp(-np.arange(len(metal)) / (SR * 0.12))
    _mezclar(x, metal * m_env, 0.006, 0.62)

    for hz, gan, dec in ((198, 0.28, 0.075), (412, 0.20, 0.062), (835, 0.12, 0.048)):
        x += gan * np.sin(2 * np.pi * hz * tono * t + rng.uniform(0, 6.28)) * np.exp(-t / dec) * np.minimum(1.0, t / 0.003)

    # 3) t=0.042..0.115 s: dedos metálicos agarrando/apretando el borde superior al jalar su peso
    for off, f_d, gan in ((0.042, 1680, 0.24), (0.074, 2240, 0.20), (0.106, 1420, 0.16)):
        j = int(SR * off)
        w = int(SR * 0.028)
        if j + w < n:
            td = np.arange(w) / SR
            dedo = _banda(rng.normal(0, 1, w), f_d * tono, 3.2) * np.exp(-td / 0.007)
            dedo += 0.35 * np.sin(2 * np.pi * f_d * 0.6 * tono * td) * np.exp(-td / 0.009)
            x[j:j + w] += gan * dedo

    # 4) Reflexiones cortas de la oficina cerrada
    seco = x.copy()
    for ms, g in ((14, 0.28), (29, 0.19), (48, 0.12)):
        d = int(SR * ms / 1000.0)
        if d < n:
            x[d:] += g * _un_polo(seco[:-d], 2200)

    x = np.tanh(x * 1.12)
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.92
    fo = int(SR * 0.035)
    x[-fo:] *= np.linspace(1.0, 0.0, fo)
    return x.astype(np.float32)


def _norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


def _fft_filtro(x, lo_hz=None, hi_hz=None, roll=0.22):
    n = len(x)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    mask = np.ones_like(freqs)
    if lo_hz is not None and lo_hz > 0:
        w = max(10.0, lo_hz * roll)
        t = np.clip((freqs - (lo_hz - w)) / (2.0 * w), 0.0, 1.0)
        mask *= 0.5 - 0.5 * np.cos(np.pi * t)
    if hi_hz is not None and hi_hz < SR * 0.49:
        w = max(50.0, hi_hz * roll)
        t = np.clip(((hi_hz + w) - freqs) / (2.0 * w), 0.0, 1.0)
        mask *= 0.5 - 0.5 * np.cos(np.pi * t)
    return np.fft.irfft(spec * mask, n=n)


def _resonadores_fft(exc, modos):
    n = len(exc)
    n_fft = 1 << int(np.ceil(np.log2(n * 2)))
    spec = np.fft.rfft(exc, n_fft)
    freqs = np.fft.rfftfreq(n_fft, 1.0 / SR)
    resp = np.zeros_like(freqs, dtype=np.complex128)
    for f0, q, g in modos:
        bw = f0 / max(q, 1.0)
        resp += g / (1.0 + 1j * (freqs - f0) / (bw * 0.5))
    return np.fft.irfft(spec * resp, n_fft)[:n]


def _reverb_caverna_oscura(x, rt60=1.40, wet=0.58, damp_hz=1850.0, semilla=1987):
    rng = np.random.default_rng(semilla)
    ir_len = int(SR * min(2.2, rt60 * 1.15))
    t_ir = np.arange(ir_len) / SR
    ir = np.zeros(ir_len, dtype=np.float64)
    for ms, g in ((12, 0.25), (23, -0.21), (37, 0.18), (54, -0.14), (75, 0.11)):
        d = int(SR * ms / 1000.0)
        if d < ir_len:
            ir[d] += g
    ruido = rng.normal(0.0, 1.0, ir_len)
    tau = rt60 / 6.9
    brote = np.minimum(1.0, t_ir / 0.028)
    b_ag = _fft_filtro(ruido, 700.0, damp_hz * 1.65, roll=0.28) * np.exp(-t_ir / (tau * 0.34))
    b_md = _fft_filtro(ruido, 140.0, damp_hz * 0.90, roll=0.28) * np.exp(-t_ir / (tau * 0.72))
    b_gr = _fft_filtro(ruido, 34.0, 260.0, roll=0.28) * np.exp(-t_ir / tau)
    difusa = (0.36 * b_ag + 0.68 * b_md + 0.84 * b_gr) * brote
    difusa = difusa / (np.sqrt(np.sum(difusa**2)) + 1e-9) * 0.86
    ir += difusa
    n_fft = 1 << int(np.ceil(np.log2(len(x) + ir_len)))
    humedo = np.fft.irfft(np.fft.rfft(x, n_fft) * np.fft.rfft(ir, n_fft), n_fft)[:len(x)]
    return x + wet * humedo


def revelar_puerta(semilla, _variante):
    """Stinger original inspirado en el 'windowscare' clasico de FNAF 1 (~1.95s):
    succion oscura invertida de metal/caverna (0 -> 0.28s) que rompe sin cortes en un impacto
    hueco apagado (< 3.6 kHz, sin siseo brillante), armonicos metalicos tritonales irregulares
    y un temblor subgrave abisal de ~50 Hz."""
    rng = np.random.default_rng(semilla)
    dur = 1.95
    subida_s = 0.28
    n = int(SR * dur)
    t = np.arange(n) / SR
    n_sw = int(SR * subida_s)

    # A) Impacto hueco oscuro principal (entra sin costura al culminar la succion)
    rem_len = n - n_sw + int(SR * 0.20)
    t_f = np.arange(rem_len) / SR

    golpe = np.zeros(rem_len, dtype=np.float64)
    _mezclar(golpe, _fft_filtro(_cargar_foley("impact_punch_heavy_001.ogg", 0.44), 30, 520, roll=0.28), 0.000, 1.40)
    _mezclar(golpe, _fft_filtro(_cargar_foley("impact_plate_heavy_000.ogg", 0.56), 140, 3200, roll=0.28), 0.000, 0.90)
    _mezclar(golpe, _fft_filtro(_cargar_foley("scifi_metal_002.ogg", 0.62), 140, 3400, roll=0.28), 0.004, 0.78)
    _mezclar(golpe, _fft_filtro(_cargar_foley("impact_plate_heavy_002.ogg", 0.42), 90, 2600, roll=0.28), 0.012, 0.65)
    f_sub = 46.0 + 54.0 * np.exp(-t_f / 0.042)
    golpe += 1.12 * np.sin(2.0 * np.pi * np.cumsum(f_sub) / SR) * np.minimum(1.0, t_f / 0.005) * np.exp(-t_f / 0.38)
    golpe = _norm(golpe)

    # Resonador de lamina metalica hueca excitada por impactos reales y aire oscuro
    exc = _fft_filtro(rng.normal(0.0, 1.0, rem_len), 160, 3300, roll=0.28) * (
        1.00 * np.exp(-t_f / 0.14) + 0.38 * np.exp(-t_f / 0.48)
    )
    _mezclar(exc, _cargar_foley("impact_plate_heavy_001.ogg", 0.58), 0.000, 0.95)
    _mezclar(exc, _cargar_foley("scifi_metal_000.ogg", 0.68), 0.003, 0.75)
    modos_lamina = [
        (178.0, 14, 0.95), (222.0, 16, 1.00), (312.0, 18, 1.25), (304.0, 18, 0.78),
        (416.0, 16, 0.72), (615.0, 20, 1.10), (712.0, 18, 0.72),
        (1018.0, 22, 0.95), (1216.0, 24, 1.15), (1254.0, 22, 0.88),
        (1395.0, 22, 0.86), (1442.0, 20, 0.68), (1692.0, 20, 0.82),
        (2870.0, 12, 0.42), (3230.0, 10, 0.30),
    ]
    lamina = _norm(_resonadores_fft(exc, modos_lamina)) * np.minimum(1.0, t_f / 0.006)

    # Armonicos metalicos con batido irregular en la cola oscura
    brillo = np.zeros(rem_len, dtype=np.float64)
    golpe_fm = _fft_filtro(rng.normal(0.0, 1.0, rem_len), 180, 1800, roll=0.28) * 1.4 * np.exp(-t_f / 0.15)
    for f0, a, tau, bat_hz in (
        (222.0, 0.78, 0.62, 3.8), (312.0, 0.92, 0.60, 2.7), (615.0, 0.82, 0.54, 3.4),
        (1018.0, 0.75, 0.52, 3.1), (1216.0, 0.90, 0.56, 2.5), (1254.0, 0.68, 0.46, 4.1),
        (1395.0, 0.68, 0.50, 3.9), (1692.0, 0.62, 0.48, 3.2),
    ):
        f = f0 * (1.0 - 0.012 * (1.0 - np.exp(-t_f / 0.50)))
        ph = 2.0 * np.pi * np.cumsum(f) / SR + rng.uniform(0, 6.28)
        ond = 0.68 + 0.32 * np.sin(2.0 * np.pi * bat_hz * t_f + rng.uniform(0, 6.28))
        brillo += a * ond * np.sin(ph + golpe_fm * 0.38) * np.exp(-t_f / tau)
    brillo = _norm(brillo) * np.minimum(1.0, t_f / 0.008)

    adelante_seco = 1.00 * golpe + 1.15 * lamina + 0.65 * brillo
    adelante = _reverb_caverna_oscura(adelante_seco, rt60=1.38, wet=0.58, damp_hz=1850.0, semilla=semilla)

    # B) Succion oscura invertida (reverberacion metalica en reversa entrando al impacto)
    ov_len = int(SR * 0.045)
    rev_tot = n_sw + ov_len
    t_r = np.arange(rev_tot) / SR
    rev_exc = _fft_filtro(rng.normal(0.0, 1.0, rev_tot), 170, 3400, roll=0.28) * np.exp(-t_r / (subida_s * 0.55))
    _mezclar(rev_exc, _fft_filtro(_cargar_foley("impact_plate_heavy_001.ogg", 0.58), 160, 3400, roll=0.28), 0.000, 0.90)
    _mezclar(rev_exc, _fft_filtro(_cargar_foley("scifi_metal_000.ogg", 0.54), 140, 3200, roll=0.28), 0.000, 0.75)
    rev_res = _resonadores_fft(rev_exc, [
        (178, 10, 0.92), (288, 12, 0.80), (420, 12, 0.68),
        (940, 14, 0.84), (1255, 16, 1.15), (1390, 16, 0.98),
        (2875, 11, 0.72), (3230, 10, 0.52),
    ])
    rev_wet = _reverb_caverna_oscura(_norm(rev_res), rt60=0.90, wet=0.70, damp_hz=2100.0, semilla=semilla + 99)
    succion = _norm(rev_wet[::-1][:rev_tot])
    u = np.linspace(0.0, 1.0, n_sw)
    env_sw = np.ones(rev_tot, dtype=np.float64)
    env_sw[:n_sw] = (0.20 + 0.80 * (u ** 1.25)) * np.minimum(1.0, u / 0.03)
    env_sw[n_sw:] = np.cos(0.5 * np.pi * np.linspace(0.0, 1.0, ov_len))
    succion *= env_sw

    # C) Temblor subgrave abisal (~50 Hz) latiendo en la cola
    f_ab = 49.0 + 2.4 * np.sin(2.0 * np.pi * 1.7 * t)
    ph_ab = 2.0 * np.pi * np.cumsum(f_ab) / SR
    sub_env = np.minimum(1.0, t / 0.12) * np.exp(-np.maximum(0.0, t - subida_s) / 0.95)
    latido = 0.70 + 0.30 * np.sin(2.0 * np.pi * 1.35 * np.maximum(0.0, t - subida_s) + 0.3)
    sub_temblor = (np.sin(ph_ab) + 0.24 * np.sin(2.0 * ph_ab)) * sub_env * latido

    # D) Ensamble sin cortes y masterizacion oscura (< 3.6 kHz, terror analogico FNAF 1)
    out = np.zeros(n, dtype=np.float64)
    out[:rev_tot] += 0.95 * succion
    fwd = _norm(adelante)
    fi = int(SR * 0.012)
    fwd[:fi] *= np.linspace(0.0, 1.0, fi)
    i_hit = n_sw - int(SR * 0.015)
    m_hit = min(len(fwd), n - i_hit)
    out[i_hit:i_hit + m_hit] += 1.12 * fwd[:m_hit]
    out += 0.48 * _norm(sub_temblor)

    out = _fft_filtro(out, 32.0, 3600.0, roll=0.35)
    # Recorta los primeros 110 ms bajitos del inicio para que arranque fuerte al instante
    corte = int(SR * 0.11)
    out = out[corte:]
    fi_ini = int(SR * 0.004)
    out[:fi_ini] *= np.linspace(0.0, 1.0, fi_ini)
    out = _norm(out)
    out = np.tanh(out * 1.72) / np.tanh(1.72)
    out = _norm(out) * 0.98
    fo = int(SR * 0.26)
    out[-fo:] *= np.linspace(1.0, 0.0, fo) ** 1.8
    # +50% (+3.5 dB) de presencia con limitador lookahead transparente (Bedrock limita playSound volume a 1.0)
    y = out * 1.68
    win = int(SR * 0.005)
    pad = np.pad(np.abs(y), (win, win), mode="edge")
    env = np.maximum.reduce([pad[i:i + len(y)] for i in range(0, 2 * win + 1, 4)])
    alpha = np.exp(-1.0 / (SR * 0.035))
    sm = np.zeros_like(env)
    cur = 0.0
    for i, v in enumerate(env):
        cur = v if v > cur else cur * alpha + v * (1.0 - alpha)
        sm[i] = cur
    ceil = 0.92
    out = y * np.where(sm > ceil, ceil / (sm + 1e-9), 1.0)
    out = np.tanh(out * 1.05) / np.tanh(1.05) * ceil
    return out.astype(np.float32)


def golpe_vidrio(semilla, fuerte=True):
    """v13: impacto GRUESO, PESADO y PROFUNDO del animatrónico contra el vidrio grueso de seguridad
    de la oficina (cero timbre agudo/finito de copa; puro golpe macizo, retumbe grave de panel
    laminado, vibración pesada del marco de acero y crujido denso/seco de vidrio grueso)."""
    rng = np.random.default_rng(semilla)
    dur = 1.15 if fuerte else 0.85
    t = _t(dur)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)
    k = 1.0 if fuerte else 0.78

    i_p = int(semilla) % 5
    i_pl = (int(semilla) + 1) % 5
    i_m = (int(semilla) + 2) % 5

    # 1) Golpe corporal/puño masivo (~250 kg contra el vidrio blindado)
    peso = _fft_filtro(_cargar_foley(f"impact_punch_heavy_00{i_p}.ogg", rng.uniform(0.58, 0.70)), 28, 720, roll=0.25)
    _mezclar(x, peso, 0.000, 1.45 * k)
    fase = 2 * np.pi * np.cumsum(38.0 + 62.0 * np.exp(-t / 0.028)) / SR
    x += 0.92 * k * np.sin(fase) * np.minimum(1.0, t / 0.0018) * np.exp(-t / 0.13)

    # 2) Retumbe GRUESO y opaco del panel laminado pesado (modos graves/medios-graves, nada agudo!)
    for f, a, d in ((94, 0.72, 0.28), (148, 0.58, 0.22), (218, 0.42, 0.16), (312, 0.28, 0.12), (445, 0.16, 0.085)):
        f *= rng.uniform(0.96, 1.04)
        x += 0.78 * k * a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / d) * np.minimum(1.0, t / 0.0025)

    # 3) Sacudida pesada del marco de acero y la pared de la oficina (foley industrial ralentizado y oscuro)
    placa = _fft_filtro(_cargar_foley(f"impact_plate_heavy_00{i_pl}.ogg", rng.uniform(0.64, 0.76)), 75, 1950, roll=0.25)
    metal = _fft_filtro(_cargar_foley(f"scifi_metal_00{i_m}.ogg", rng.uniform(0.66, 0.78)), 90, 2100, roll=0.25)
    _mezclar(x, placa, 0.002, 0.95 * k)
    _mezclar(x, metal, 0.005, 0.62 * k)

    # Golpe seco de contacto inicial (cuerpo grueso, filtrado < 2.2 kHz)
    m = int(SR * 0.016)
    ch = _fft_filtro(rng.normal(0, 1, m), 180, 2200, roll=0.25) * np.exp(-np.arange(m) / (SR * 0.004))
    x[:m] += 0.85 * k * ch

    # 4) Crujido GRUESO de vidrio laminado de seguridad rajándose (solo golpe fuerte; medios densos 700-2400 Hz)
    if fuerte:
        tc = 0.022
        for i in range(int(rng.integers(6, 10))):
            tc += rng.uniform(0.008, 0.020) * (1.0 + i * 0.30)
            j, w = int(tc * SR), int(SR * 0.014)
            if j + w >= n:
                break
            tw = np.arange(w) / SR
            snap = _banda(rng.normal(0, 1, w), rng.uniform(820, 1950), 2.2) * np.exp(-tw / 0.0032)
            snap += 0.35 * _banda(rng.normal(0, 1, w), rng.uniform(1800, 2650), 3.0) * np.exp(-tw / 0.0018)
            x[j:j + w] += snap * rng.uniform(0.55, 0.95) * np.exp(-i * 0.16)

    # 5) Eco oscuro y pesado del corredor/oficina (pasa-bajos < 1.8 kHz para grosor)
    seco = x.copy()
    for ms, g in ((19, 0.32), (38, 0.22), (64, 0.14), (98, 0.08)):
        d = int(SR * ms / 1000)
        if d < n:
            x[d:] += g * _un_polo(seco[:-d], 1650)

    x = _fft_filtro(x, 30.0, 2800.0, roll=0.30)
    x = _norm(x)
    x = np.tanh(x * 1.55) / np.tanh(1.55)
    x = _norm(x) * (0.97 if fuerte else 0.86)
    fo = int(SR * 0.06)
    x[-fo:] *= np.linspace(1.0, 0.0, fo)
    return x.astype(np.float32)


def paso_entrada(semilla, _variante):
    """Pisada metalica PESADA, FUERTE y MUY METALICA para cuando el animatronico entra / embiste en la oficina:
    planchas de acero sin amortiguar (brillo hasta 7.6 kHz) + chasis inarmonico + retumbe grave de piso."""
    rng = np.random.default_rng(semilla)
    t = _t(0.44)
    n = len(t)
    x = np.zeros(n, dtype=np.float64)

    i_p1 = int(semilla) % 5
    i_p2 = (int(semilla) + 2) % 5
    i_m1 = (int(semilla) + 1) % 5
    i_m2 = (int(semilla) + 3) % 5
    i_pun = (int(semilla) * 3) % 5
    i_con = (int(semilla) + 4) % 5

    # 1) Golpe metalico fuerte de plancha de acero y endoesqueleto pesado
    placa = _fft_filtro(_cargar_foley(f"impact_plate_heavy_00{i_p1}.ogg", rng.uniform(0.86, 1.02)), 140, 7600, roll=0.22)
    acero = _fft_filtro(_cargar_foley(f"scifi_metal_00{i_m1}.ogg", rng.uniform(0.92, 1.08)), 160, 7400, roll=0.22)
    _mezclar(x, placa, 0.000, 1.38)
    _mezclar(x, acero, 0.000, 1.25)

    # 2) Peso contundente contra el piso de la oficina
    peso = _fft_filtro(_cargar_foley(f"impact_punch_heavy_00{i_pun}.ogg", rng.uniform(0.76, 0.88)), 36, 1100, roll=0.22)
    piso = _fft_filtro(_cargar_foley(f"footstep_concrete_00{i_con}.ogg", rng.uniform(0.78, 0.90)), 90, 4200, roll=0.22)
    _mezclar(x, peso, 0.000, 1.15)
    _mezclar(x, piso, 0.000, 0.70)
    f_sub = 38.0 + 58.0 * np.exp(-t / 0.020)
    x += 0.78 * np.sin(2.0 * np.pi * np.cumsum(f_sub) / SR) * np.minimum(1.0, t / 0.0012) * np.exp(-t / 0.095)

    # 3) Resonancia inarmonica de chasis de hierro y articulaciones metalicas
    clang = np.zeros(n, dtype=np.float64)
    det = rng.uniform(0.94, 1.07)
    for f0, a, tau in (
        (295, 0.55, 0.095), (542, 0.48, 0.082), (918, 0.42, 0.072),
        (1465, 0.36, 0.060), (2290, 0.28, 0.046), (3480, 0.18, 0.032),
        (4820, 0.11, 0.022),
    ):
        f = f0 * det * rng.uniform(0.985, 1.015)
        clang += a * np.sin(2.0 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    x += 0.62 * clang * np.minimum(1.0, t / 0.001)

    # 4) Segundo apoyo/traba metalica rapida (34-48 ms despues)
    ret = rng.uniform(0.034, 0.048)
    placa2 = _fft_filtro(_cargar_foley(f"impact_plate_heavy_00{i_p2}.ogg", rng.uniform(1.12, 1.28)), 260, 7200, roll=0.22)
    acero2 = _fft_filtro(_cargar_foley(f"scifi_metal_00{i_m2}.ogg", rng.uniform(1.15, 1.32)), 240, 6800, roll=0.22)
    _mezclar(x, placa2, ret, 0.62)
    _mezclar(x, acero2, ret, 0.52)

    # 5) Reflexiones secas de piso/muros de la oficina
    seco = x.copy()
    for ms, g in ((14, 0.30), (27, 0.20), (43, 0.13), (66, 0.08)):
        d = int(SR * ms / 1000.0)
        if d < n:
            x[d:] += g * _fft_filtro(seco[:-d], 120, 4600, roll=0.22)

    x = _fft_filtro(x, 36, 8800, roll=0.22)
    x = _norm(x)
    x = np.tanh(x * 1.68) / np.tanh(1.68)
    x = _norm(x) * 0.98
    fo = int(SR * 0.035)
    x[-fo:] *= np.linspace(1.0, 0.0, fo) ** 1.5
    return x.astype(np.float32)


def _a_ogg(muestras, ruta_ogg, tmp):
    wav = os.path.join(tmp, os.path.basename(ruta_ogg) + ".wav")
    pcm = np.clip(muestras * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    os.makedirs(os.path.dirname(ruta_ogg), exist_ok=True)
    # bitexact: mismo .ogg byte a byte en cada corrida (la sincronización no recopia sin cambios)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "5",
                    "-fflags", "+bitexact", "-flags:a", "+bitexact", ruta_ogg], check=True)


LOTE = {
    # nombre: (semillas, variante, mín. distancia, máx. distancia, volumen, sintetizador)
    "paso_metal": ((101, 102, 103, 104), False, 2.5, 18.0, 0.9, pisada),
    "paso_metal_rapido": ((201, 202, 203), True, 3.0, 24.0, 1.0, pisada),
    "paso_metal_entrada": ((501, 502, 503), True, 10.0, 28.0, 1.0, paso_entrada),
    "golpe_chasis": ((401, 402), False, 1.5, 12.0, 0.8, golpe_chasis),
    "revelar_puerta": ((410,), False, 16.0, 38.0, 1.0, revelar_puerta),
    # v10: golpes contra el vidrio de la oficina (fuerte = primer impacto con crujido, suave = segundo)
    "golpe_vidrio": ((301, 302, 303), True, 4.0, 40.0, 1.0, golpe_vidrio),
    "golpe_vidrio_suave": ((311, 312), False, 4.0, 34.0, 0.9, golpe_vidrio),
    # v11: encendido metálico leve al levantar la cabeza y encender ojos rojos en el escenario
    "despertar_metal": ((421, 422, 423), False, 3.0, 22.0, 0.65, despertar_metal),
    # v12: mano del animatrónico apoyándose/agarrando la parte superior interna de la puerta al entrar
    "mano_puerta": ((431, 432, 433), False, 4.0, 24.0, 0.95, mano_puerta),
}


def instalar(rp=RP_DEF):
    rp = Path(rp)
    defs = {}
    with tempfile.TemporaryDirectory() as tmp:
        for nombre, (semillas, corrida, dmin, dmax, vol, sintetizar) in LOTE.items():
            archivos = []
            for i, s in enumerate(semillas):
                base = f"{nombre}_{i + 1}"
                _a_ogg(sintetizar(s, corrida), str(rp / CARPETA / f"{base}.ogg"), tmp)
                archivos.append({"name": f"{CARPETA}/{base}", "volume": vol, "load_on_low_memory": True})
            defs[f"fnaf1.{nombre}"] = {"category": "hostile", "min_distance": dmin,
                                       "max_distance": dmax, "sounds": archivos}
    # Alias exclusivos de oficina (luz LIGHT encendida): mismos .ogg pero con canal independiente para stopsound inmediato
    defs["fnaf1.paso_luz"] = {
        "category": "hostile",
        "min_distance": 6.0,
        "max_distance": 26.0,
        "sounds": [
            {"name": f"{CARPETA}/paso_metal_{i}", "volume": 0.95, "load_on_low_memory": True}
            for i in range(1, 5)
        ],
    }
    defs["fnaf1.paso_luz_rapido"] = {
        "category": "hostile",
        "min_distance": 6.0,
        "max_distance": 26.0,
        "sounds": [
            {"name": f"{CARPETA}/paso_metal_rapido_{i}", "volume": 1.0, "load_on_low_memory": True}
            for i in range(1, 4)
        ],
    }
    ruta = rp / "sounds" / "sound_definitions.json"
    sd = json.loads(ruta.read_text(encoding="utf-8"))
    sd.setdefault("sound_definitions", {}).update(defs)
    ruta.write_text(json.dumps(sd, indent=2, ensure_ascii=False), encoding="utf-8")
    return sorted(defs)


if __name__ == "__main__":
    print("Pasos:", ", ".join(instalar()))
