"""
Generador de audios reales de Phone Guy en español (Noches 1 a 5) con:
  - Voz neuronal masculina `es-MX-JorgeNeural` via edge-tts
  - Timbre de teléfono vintage real (RING... RING... *clic*) + tono de colgado al final
  - Filtro de contestadora telefónica de los 90s (bandpass 320-3300 Hz + ruido analógico sutil) via ffmpeg -> .ogg Vorbis
  - Exporta:
      * RP/sounds/fnaf1/phone_n1.ogg .. phone_n5.ogg
      * RP/sounds/sound_definitions.json
      * BP/entities/texto_telefono.json + RP/entity/texto_telefono.entity.json (entidad invisible flotante para subtítulos 3D)
      * BP/scripts/telefono_guiones.js (guiones con timestamps EXACTOS al tick para animar las letras sobre el teléfono!)
"""

import os
import json
import wave
import asyncio
import tempfile
import subprocess
import numpy as np
import edge_tts
import imageio_ffmpeg

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(BASE, "mod-fnaf1")
BP = os.path.join(MOD, "BP")
RP = os.path.join(MOD, "RP")
SOUNDS_DIR = os.path.join(RP, "sounds", "fnaf1")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
VOICE = "es-MX-JorgeNeural"
SR = 22050

# Guiones 100% LITERALES (lo que se habla = exactamente lo que aparece en subtítulos, SIN saltarse palabras!)
# Divididos en frases naturales cortas para que cada palabra sincronice al milisegundo con la voz!
GUIONES = {
    1: [
        "¿Hola? ¿Hola, hola?",
        "Quería grabarte un mensaje para ayudarte",
        "a instalarte en tu primera noche.",
        "Yo trabajaba en esa oficina antes que tú.",
        "De hecho, estoy terminando mi última semana.",
        "Bienvenido a Freddy Fazbear's Pizza,",
        "un lugar mágico para niños y adultos.",
        "Los animatrónicos tienden a caminar de noche...",
        "Si te ven después de medianoche,",
        "creerán que eres un endoesqueleto sin traje.",
        "Solo revisa las cámaras y usa la luz de los pasillos,",
        "y cierra las puertas únicamente si es necesario.",
        "Recuerda que la energía es limitada.",
        "¡Buenas noches, y nos hablamos mañana!",
    ],
    2: [
        "¿Hola? ¿Hola?",
        "¡Oye, lograste sobrevivir a la primera noche!",
        "Esta noche los personajes se vuelven mucho más activos,",
        "así que mantente muy alerta.",
        "No olvides revisar la Cortina Pirata",
        "de vez en cuando en la cámara uno C.",
        "El animatrónico ahí adentro es único...",
        "se pone muy inquieto si dejas de mirar las cámaras.",
        "Si ves la cortina abierta y el cartel cambiado,",
        "cierra rápido la puerta izquierda. ¡Mucha suerte!",
    ],
    3: [
        "¿Hola? ¿Hola? ¡Oye, lo estás haciendo increíble!",
        "Casi nadie aguanta hasta la tercera noche.",
        "Esta noche Freddy suele volverse activo...",
        "casi siempre se mueve en la oscuridad.",
        "Un consejo: si encuentras a Freddy en una cámara,",
        "obsérvalo un momento, eso logra frenarlo.",
        "También escucha los ruidos de ollas en la cocina;",
        "la cámara seis no tiene video, solo audio.",
        "Controla tu energía y no entres en pánico.",
        "¡Hablamos mañana!",
    ],
    4: [
        "¿Hola? ¿Hola? Oye...",
        "qué alegría que hayas llegado hasta la cuarta noche.",
        "Quizá no pueda grabarte un mensaje mañana...",
        "esta ha sido una muy mala noche para mí.",
        "Me alegra haber dejado estos mensajes cuando pude.",
        "Oye... hazme un favor.",
        "Si algún día revisas los trajes vacíos atrás...",
        "espera... ¡están golpeando mi puerta!",
        "¡Oh no, se fue la luz! ¡Esa música otra vez!",
        "¡Aléjate... no, no puede ser!",
    ],
    5: [
        "Atención... transmisión de emergencia...",
        "quinta noche en Freddy Fazbear's Pizza.",
        "Ya no queda nadie más en la línea...",
        "estás completamente solo en la oficina.",
        "Freddy, Bonnie, Chica y Foxy",
        "están rondando los pasillos al límite.",
        "Vigila tus puertas, escucha cada paso en la oscuridad",
        "y sobrevive hasta las seis de la mañana.",
    ],
    6: [
        "Alerta máxima de seguridad.",
        "Modo especial veinte, veinte, veinte, veinte activado.",
        "Los cuatro animatrónicos operan a máxima agresividad",
        "desde la medianoche.",
        "Cada segundo y cada porcentaje de batería cuentan.",
        "¡Buena suerte, guardia!",
    ],
}


def make_n4_door_bangs(length, sr=SR):
    """Golpes metálicos fuertes estilo Foxy aporreando la puerta durante la llamada de Noche 4!"""
    out = np.zeros(length, dtype=np.float32)
    rng = np.random.default_rng(4044)
    for sec in (0.35, 0.85, 1.32, 2.25, 2.75):
        idx = int(sec * sr)
        dur = int(0.32 * sr)
        if idx >= length:
            break
        n = min(dur, length - idx)
        t = np.arange(n) / sr
        thump = np.sin(2 * np.pi * (85 * np.exp(-t * 6) + 38) * t) * np.exp(-t * 14)
        clang = (np.sin(2 * np.pi * 410 * t) + 0.6 * np.sin(2 * np.pi * 760 * t)) * np.exp(-t * 22)
        grit = rng.normal(0, 1, n) * np.exp(-t * 28)
        out[idx:idx + n] += (0.55 * thump + 0.30 * clang + 0.25 * grit).astype(np.float32)
    return out


def make_n4_toreador_and_scream(length, sr=SR):
    """Cajita de música lejana de Freddy + corte de grito robótico y estática al final de Noche 4!"""
    out = np.zeros(length, dtype=np.float32)
    rng = np.random.default_rng(4049)
    # Notas suaves de Toreador March de fondo en los primeros 70% de la línea
    notes = [(0.1, 659.25), (0.45, 739.99), (0.75, 659.25), (1.05, 554.37), (1.40, 554.37), (1.75, 622.25)]
    for sec, freq in notes:
        idx = int(sec * sr)
        if idx >= length:
            break
        n = min(int(0.45 * sr), length - idx)
        t = np.arange(n) / sr
        tone = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2.0 * t)) * np.exp(-t * 7.5)
        out[idx:idx + n] += (0.16 * tone).astype(np.float32)
    # Grito robótico + estática brusca en los últimos 0.65s antes de colgarse la línea!
    sc_len = min(int(0.65 * sr), length)
    s0 = max(0, length - sc_len)
    ts = np.arange(sc_len) / sr
    mod = np.sin(2 * np.pi * 55 * ts)
    screech = (
        0.35 * np.sin(2 * np.pi * (820 + 260 * mod) * ts)
        + 0.28 * np.sin(2 * np.pi * (1480 - 310 * mod) * ts)
        + 0.42 * rng.normal(0, 1, sc_len)
    ) * np.minimum(1.0, ts * 18) * np.exp(-ts * 1.4)
    out[s0:s0 + sc_len] += screech.astype(np.float32)
    return out


def make_n5_eerie_bed(length, sr=SR):
    """Fondo inquietante de interferencia radial + campana fantasmal para Noche 5."""
    t = np.arange(length) / sr
    rng = np.random.default_rng(5055)
    drone = 0.08 * np.sin(2 * np.pi * 110 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.45 * t))
    whine = 0.05 * np.sin(2 * np.pi * (460 + 25 * np.sin(2 * np.pi * 1.7 * t)) * t)
    burst = rng.normal(0, 0.05, length) * (0.5 + 0.5 * np.sin(2 * np.pi * 2.3 * t))
    return (drone + whine + burst).astype(np.float32)


def make_ringtone(sr=SR):
    """Genera 2 timbres clásicos de teléfono de oficina (440+480Hz @ 20Hz) + clic al contestar (2.4s)."""
    def ring_burst(dur):
        t = np.arange(int(sr * dur)) / sr
        tone = 0.5 * np.sin(2 * np.pi * 440 * t) + 0.5 * np.sin(2 * np.pi * 480 * t)
        mod = 0.5 * (1.0 + np.sin(2 * np.pi * 20 * t))
        env = np.minimum(1.0, t * 40) * np.minimum(1.0, (dur - t) * 40)
        return (tone * mod * env * 0.35).astype(np.float32)

    sil_short = np.zeros(int(sr * 0.45), dtype=np.float32)
    sil_pick = np.zeros(int(sr * 0.25), dtype=np.float32)
    # Clic mecánico al levantar el auricular
    tc = np.arange(int(sr * 0.04)) / sr
    click = (np.random.default_rng(42).uniform(-1, 1, len(tc)) * np.exp(-tc * 90) * 0.55).astype(np.float32)
    return np.concatenate([ring_burst(0.75), sil_short, ring_burst(0.75), sil_pick, click, np.zeros(int(sr * 0.16), dtype=np.float32)])


def make_hangup(sr=SR):
    """Clic de colgar + 2 beeps suaves de línea cortada."""
    tc = np.arange(int(sr * 0.05)) / sr
    click = (np.random.default_rng(77).uniform(-1, 1, len(tc)) * np.exp(-tc * 70) * 0.5).astype(np.float32)
    tb = np.arange(int(sr * 0.18)) / sr
    beep = (np.sin(2 * np.pi * 480 * tb) * 0.22).astype(np.float32)
    sil = np.zeros(int(sr * 0.12), dtype=np.float32)
    return np.concatenate([sil, click, sil, beep, sil, beep])


def mp3_to_float_pcm(mp3_path, sr=SR):
    raw = subprocess.check_output([
        FFMPEG, "-y", "-i", mp3_path,
        "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"
    ], stderr=subprocess.DEVNULL)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def write_wav(path, samples, sr=SR):
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


async def synth_line_with_words(text, out_mp3, rate="+4%", pitch="-4Hz"):
    """Sintetiza la frase y captura los timestamps EXACTOS de cada palabra (WordBoundary) desde edge-tts!"""
    comm = edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch, boundary="WordBoundary")
    audio_bytes = bytearray()
    word_events = []  # lista de (offset_sec, word_text)
    async for chunk in comm.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_bytes.extend(chunk["data"])
        elif ctype == "WordBoundary":
            off_sec = chunk.get("offset", 0) / 10_000_000.0
            word_events.append((off_sec, chunk.get("text", "")))
    with open(out_mp3, "wb") as f:
        f.write(audio_bytes)
    return word_events


def build_word_schedule(sentence, word_events, base_sec, trim_start_sec, dur_sec):
    """Mapea CADA palabra del texto original (con signos ¿¡.,! intactos!) al tick exacto en que se pronuncia."""
    tokens = sentence.split(" ")
    n = len(tokens)
    if n == 0:
        return []
    # Si edge-tts entregó los límites de palabras, alinear proporcionalmente a los tokens con puntuación intacta!
    if word_events:
        m = len(word_events)
        sched = []
        for i, tok in enumerate(tokens):
            ev_idx = min(m - 1, int(round(i * (m - 1) / max(1, n - 1)))) if n > 1 else 0
            rel_s = max(0.0, word_events[ev_idx][0] - trim_start_sec)
            tick = int(round((base_sec + min(dur_sec, rel_s)) * 20))
            sched.append([tick, tok])
        # Garantizar orden no decreciente
        for i in range(1, len(sched)):
            if sched[i][0] < sched[i - 1][0]:
                sched[i][0] = sched[i - 1][0]
        return sched
    # Respaldo ponderado por longitud de cada palabra
    weights = [max(2, len(t)) for t in tokens]
    total_w = sum(weights)
    acc = 0.0
    sched = []
    for tok, w in zip(tokens, weights):
        tick = int(round((base_sec + dur_sec * (acc / total_w)) * 20))
        sched.append([tick, tok])
        acc += w
    return sched


async def build_all_phone_calls():
    os.makedirs(SOUNDS_DIR, exist_ok=True)
    js_export = {}

    with tempfile.TemporaryDirectory() as tmp:
        ring = make_ringtone(SR)
        hang = make_hangup(SR)
        ring_dur = len(ring) / SR

        for night, lines in GUIONES.items():
            chunks = [ring]
            cur_sec = ring_dur
            timeline = []
            # Subtítulo inicial mientras suena el timbre!
            timeline.append({
                "inicioTick": 0,
                "finTick": max(10, int(round(ring_dur * 20))),
                "texto": "♪ Ring... Ring... ♪",
                "esTimbre": True,
            })

            pitch = "-14Hz" if night == 5 else ("-8Hz" if night == 6 else ("-6Hz" if night == 4 else "-3Hz"))
            rate = "-6%" if night == 5 else ("+6%" if night == 6 else "+4%")

            for idx, sentence in enumerate(lines):
                mp3 = os.path.join(tmp, f"n{night}_{idx}.mp3")
                word_events = await synth_line_with_words(sentence, mp3, rate=rate, pitch=pitch)
                pcm = mp3_to_float_pcm(mp3, SR)
                # Recortar silencios largos al inicio/final guardando el trim exacto para sincronía al milisegundo!
                nz = np.where(np.abs(pcm) > 0.015)[0]
                trim_start = 0
                if len(nz) > 0:
                    trim_start = max(0, int(nz[0]) - 600)
                    trim_end = min(len(pcm), int(nz[-1]) + 1000)
                    pcm = pcm[trim_start:trim_end]
                trim_start_sec = trim_start / SR

                # Efectos de sonido cinematográficos reales según cada noche!
                if night == 4 and idx == 7:
                    pcm = np.clip(pcm + make_n4_door_bangs(len(pcm), SR), -0.98, 0.98)
                elif night == 4 and idx == 8:
                    pcm = np.clip(pcm + make_n4_door_bangs(len(pcm), SR) * 0.65, -0.98, 0.98)
                elif night == 4 and idx == 9:
                    extra_tail = np.zeros(int(SR * 0.55), dtype=np.float32)
                    pcm = np.concatenate([pcm, extra_tail])
                    pcm = np.clip(pcm + make_n4_toreador_and_scream(len(pcm), SR), -0.98, 0.98)
                elif night == 5:
                    pcm = np.clip(pcm + make_n5_eerie_bed(len(pcm), SR), -0.98, 0.98)

                dur = len(pcm) / SR
                pause_sec = 0.10 if (night == 4 and idx == 9) else 0.18
                start_t = int(round(cur_sec * 20))
                end_t = int(round((cur_sec + dur + pause_sec) * 20))
                palabras = build_word_schedule(sentence, word_events, cur_sec, trim_start_sec, dur)
                timeline.append({
                    "inicioTick": start_t,
                    "finTick": end_t,
                    "texto": sentence,
                    "palabras": palabras,
                    "esTimbre": False,
                })
                chunks.append(pcm)
                chunks.append(np.zeros(int(SR * pause_sec), dtype=np.float32))
                cur_sec += dur + pause_sec

            chunks.append(hang)
            total_sec = cur_sec + len(hang) / SR

            full = np.concatenate(chunks)
            # Añadir ruido analógico sutil de línea telefónica de los 90s
            rng = np.random.default_rng(1000 + night)
            hiss_amp = 0.026 if night == 5 else (0.014 if night in (4, 6) else 0.008)
            full = np.clip(full + rng.normal(0, hiss_amp, len(full)).astype(np.float32), -0.98, 0.98)

            wav_path = os.path.join(tmp, f"phone_n{night}.wav")
            write_wav(wav_path, full, SR)

            ogg_path = os.path.join(SOUNDS_DIR, f"phone_n{night}.ogg")
            # Filtro telefónico real (bandpass 320..3300Hz + compresión suave + nivelado claro) -> Vorbis .ogg liviano!
            af = "highpass=f=320,lowpass=f=3300,acompressor=threshold=0.12:ratio=3:attack=10:release=120,volume=2.05,alimiter=limit=0.90:attack=3:release=40"
            if night == 5:
                af = "highpass=f=240,lowpass=f=2200,acrusher=bits=7:mode=log:aa=1,volume=1.40,alimiter=limit=0.90:attack=3:release=40"
            subprocess.run([
                FFMPEG, "-y", "-i", wav_path,
                "-af", af,
                "-c:a", "libvorbis", "-q:a", "3",
                ogg_path
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            sz_kb = os.path.getsize(ogg_path) / 1024.0
            print(f"OK: phone_n{night}.ogg ({sz_kb:.1f} KB, {total_sec:.1f}s, {len(lines)} lineas)")
            js_export[str(night)] = {
                "sonido": f"fnaf1.phone_n{night}",
                "duracionTicks": int(round((total_sec + 0.5) * 20)),
                "lineas": timeline,
            }

    # 1. RP/sounds/sound_definitions.json (MEZCLANDO para preservar música, ambiente y monitor_up/down!)
    sd_path = os.path.join(RP, "sounds", "sound_definitions.json")
    if os.path.exists(sd_path):
        with open(sd_path, "r", encoding="utf-8") as f:
            sound_defs = json.load(f)
    else:
        sound_defs = {"format_version": "1.14.0", "sound_definitions": {}}
    sound_defs.setdefault("sound_definitions", {})
    for night in range(1, 7):
        sound_defs["sound_definitions"][f"fnaf1.phone_n{night}"] = {
            "category": "record",
            "min_distance": 9.5,
            "max_distance": 56.0,
            "sounds": [
                {
                    "name": f"sounds/fnaf1/phone_n{night}",
                    "stream": True,
                    "volume": 1.0,
                    "load_on_low_memory": True
                }
            ]
        }
    with open(sd_path, "w", encoding="utf-8") as f:
        json.dump(sound_defs, f, indent=2, ensure_ascii=False)

    # 2. Entidad invisible flotante `fnaf1:texto_telefono` para subtítulos animados 3D arriba del teléfono!
    bp_ent = {
        "format_version": "1.21.50",
        "minecraft:entity": {
            "description": {
                "identifier": "fnaf1:texto_telefono",
                "is_spawnable": False,
                "is_summonable": True
            },
            "components": {
                "minecraft:type_family": {"family": ["fnaf1_hud", "inanimate"]},
                "minecraft:collision_box": {"width": 0.0, "height": 0.0},
                "minecraft:health": {"value": 1, "max": 1},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:nameable": {"always_show": True, "allow_name_tag_renaming": False}
            }
        }
    }
    with open(os.path.join(BP, "entities", "texto_telefono.json"), "w", encoding="utf-8") as f:
        json.dump(bp_ent, f, indent=2, ensure_ascii=False)

    rp_ent = {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "fnaf1:texto_telefono",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/fnaf1/blocks/invisible"},
                "geometry": {"default": "geometry.fnaf1_asiento"},
                "render_controllers": ["controller.render.fnaf1_asiento"]
            }
        }
    }
    with open(os.path.join(RP, "entity", "texto_telefono.entity.json"), "w", encoding="utf-8") as f:
        json.dump(rp_ent, f, indent=2, ensure_ascii=False)

    # 3. BP/scripts/telefono_guiones.js con timestamps exactos
    js_path = os.path.join(BP, "scripts", "telefono_guiones.js")
    with open(js_path, "w", encoding="utf-8") as f:
        f.write("// Guiones sincronizados al tick exacto con los audios .ogg de Phone Guy (Noches 1 a 5).\n")
        f.write("export const GUIONES_TELEFONO = ")
        f.write(json.dumps(js_export, indent=2, ensure_ascii=False))
        f.write(";\n")
    print("OK: sound_definitions.json, texto_telefono y telefono_guiones.js generados.")


if __name__ == "__main__":
    asyncio.run(build_all_phone_calls())
