"""
Sincronizador v9 de subtítulos del Teléfono contra la VOZ REAL de cada .ogg.

Qué hace:
  1. Decodifica RP/sounds/fnaf1/phone_nX.ogg con el ffmpeg de imageio_ffmpeg.
  2. Mide la energía RMS en ventanas de 10 ms y detecta los tramos con voz
     (piso de ruido del archivo + 12 dB, une huecos < 60 ms, ignora clics < 30 ms).
  3. Para cada frase del guion guarda:
        vozIni -> tick (con decimales) donde REALMENTE empieza a sonar la voz
        vozFin -> tick donde REALMENTE termina la última sílaba
  4. Ajusta el tick de cada palabra al arranque de voz real más cercano (±2.5 ticks),
     manteniendo el orden y dejando la primera palabra exactamente en vozIni.
  5. Reescribe BP/scripts/telefono_guiones.js con el mismo formato + los campos nuevos.

Se puede volver a ejecutar cuando se regeneren los audios (fnaf1_phone_audio.py).
"""

import json
import os
import subprocess

import numpy as np
import imageio_ffmpeg

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
JS_PATH = os.path.join(MOD, "BP", "scripts", "telefono_guiones.js")
SND_DIR = os.path.join(MOD, "RP", "sounds", "fnaf1")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

SR = 16000
HOP_S = 0.010            # 10 ms por ventana
TICKS_POR_S = 20.0
UMBRAL_DB = 12.0         # voz = piso de ruido + 12 dB
HUECO_MAX = 6            # une huecos de hasta 60 ms dentro de una palabra
TRAMO_MIN = 3            # descarta clics de menos de 30 ms
SNAP_TICKS = 2.5         # distancia máxima para alinear una palabra a un arranque real


def leer_guiones():
    src = open(JS_PATH, "r", encoding="utf-8").read()
    return json.loads(src[src.index("{"):src.rindex("}") + 1])


def decodificar(path):
    raw = subprocess.check_output(
        [FFMPEG, "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    )
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def tramos_de_voz(pcm):
    hop = int(SR * HOP_S)
    n = len(pcm) // hop
    marcos = pcm[: n * hop].reshape(n, hop)
    rms = np.sqrt(np.mean(marcos ** 2, axis=1))
    db = 20.0 * np.log10(rms + 1e-6)
    piso = float(np.percentile(db, 10))
    voz = db > piso + UMBRAL_DB

    tramos = []
    i = 0
    while i < n:
        if voz[i]:
            j = i
            while j < n and voz[j]:
                j += 1
            if tramos and i - tramos[-1][1] <= HUECO_MAX:
                tramos[-1][1] = j
            else:
                tramos.append([i, j])
            i = j
        else:
            i += 1
    tramos = [t for t in tramos if t[1] - t[0] >= TRAMO_MIN]
    a_tick = HOP_S * TICKS_POR_S
    return [(a * a_tick, b * a_tick) for a, b in tramos], piso


def sincronizar_linea(linea, tramos):
    ini_tick = float(linea["inicioTick"])
    fin_tick = float(linea["finTick"])
    dentro = [(a, b) for a, b in tramos if b > ini_tick - 1.0 and a < fin_tick]
    if not dentro:
        return None
    voz_ini = max(ini_tick - 1.0, dentro[0][0])
    voz_fin = min(fin_tick, dentro[-1][1])

    # Los ticks originales de edge-tts (WordBoundary) se guardan una sola vez en `palabrasTTS`
    # para que re-ejecutar esta herramienta nunca degrade los datos.
    base = linea.get("palabrasTTS") or linea.get("palabras") or []
    if not base:
        return round(voz_ini, 1), round(voz_fin, 1), [], []
    ticks = [float(tk) for tk, _ in base]
    textos = [txt for _, txt in base]

    # Cada arranque real de voz (tras una pausa) captura COMO MÁXIMO una palabra: la más cercana.
    asignado = {}
    for a, _ in dentro[1:]:
        candidatas = [k for k in range(1, len(ticks)) if k not in asignado and abs(ticks[k] - a) <= SNAP_TICKS]
        if candidatas:
            k = min(candidatas, key=lambda i: abs(ticks[i] - a))
            asignado[k] = a

    nuevas = []
    for k, txt in enumerate(textos):
        t = voz_ini if k == 0 else asignado.get(k, ticks[k])
        t = min(max(t, voz_ini), voz_fin)
        if nuevas and t < nuevas[-1][0]:
            t = nuevas[-1][0]
        nuevas.append([round(t, 1), txt])
    original = [[tk, txt] for tk, txt in base]
    return round(voz_ini, 1), round(voz_fin, 1), nuevas, original


def main():
    guiones = leer_guiones()
    for clave, guion in guiones.items():
        ogg = os.path.join(SND_DIR, f"phone_n{clave}.ogg")
        if not os.path.isfile(ogg):
            print(f"AVISO: falta {ogg}, se deja la noche {clave} sin cambios")
            continue
        tramos, piso = tramos_de_voz(decodificar(ogg))
        print(f"Noche {clave}: {len(tramos)} tramos de voz (piso {piso:.1f} dB)")
        for linea in guion["lineas"]:
            if linea.get("esTimbre"):
                continue
            res = sincronizar_linea(linea, tramos)
            if not res:
                print(f"  AVISO sin voz detectada: {linea['texto']}")
                continue
            voz_ini, voz_fin, palabras, original = res
            linea["vozIni"] = voz_ini
            linea["vozFin"] = voz_fin
            if palabras:
                linea["palabras"] = palabras
                linea["palabrasTTS"] = original
            print(
                f"  {linea['inicioTick']:>4}->{voz_ini:6.1f}  fin {linea['finTick']:>4}->{voz_fin:6.1f}  "
                f"{linea['texto'][:46]}"
            )

    with open(JS_PATH, "w", encoding="utf-8") as f:
        f.write("// Guiones del Teléfono sincronizados con la voz REAL de cada .ogg (tools/fnaf1_subtitulos_sync.py).\n")
        f.write("// vozIni / vozFin = ticks (20/s) medidos sobre el audio; palabras = [tick, texto].\n")
        f.write("export const GUIONES_TELEFONO = ")
        f.write(json.dumps(guiones, indent=2, ensure_ascii=False))
        f.write(";\n")
    print(f"OK: {JS_PATH} actualizado con vozIni/vozFin medidos.")


if __name__ == "__main__":
    main()
