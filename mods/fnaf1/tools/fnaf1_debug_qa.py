"""
Modo Debug QA automatizado para mod-fnaf1 en PC (Windows).
- Captura audio REAL de salida de Windows (WASAPI Loopback, cero dependencias pip extra).
- Captura pantallazos de la ventana de Minecraft Bedrock (Pillow ImageGrab + Win32).
- Lee y correlaciona marcadores `[FNAF1_QA]` y errores del motor desde ContentLog*.txt.
- Analiza automáticamente niveles RMS/dBFS por fase, reducción en cámaras (CAM 2B/1A/7),
  variación entre cámaras, balance L/R y huecos de silencio en transiciones.

Uso:
  python tools/fnaf1_debug_qa.py logs
  python tools/fnaf1_debug_qa.py capture --seconds 22 --out <carpeta> [--screenshots 4]
  python tools/fnaf1_debug_qa.py watch-qa --timeout 60 --out <carpeta> [--screenshots 1]
"""
import argparse
import ctypes
import glob
import json
import math
import os
import re
import sys
import time
import uuid
import wave
from ctypes import wintypes

import numpy as np

try:
    from PIL import ImageGrab
except Exception:
    ImageGrab = None


# ── WIN32 WASAPI LOOPBACK (CERO DEPENDENCIAS EXTERNAS) ────────────────────────

class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def from_str(cls, s):
        return cls.from_buffer_copy(uuid.UUID(s).bytes_le)


class WAVEFORMATEX(ctypes.Structure):
    _fields_ = [
        ("wFormatTag", wintypes.WORD),
        ("nChannels", wintypes.WORD),
        ("nSamplesPerSec", wintypes.DWORD),
        ("nAvgBytesPerSec", wintypes.DWORD),
        ("nBlockAlign", wintypes.WORD),
        ("wBitsPerSample", wintypes.WORD),
        ("cbSize", wintypes.WORD),
    ]


CLSID_MMDeviceEnumerator = GUID.from_str("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
IID_IMMDeviceEnumerator  = GUID.from_str("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
IID_IAudioClient         = GUID.from_str("{1CB9AD4C-DBFA-4c32-B178-C2F568A703B2}")
IID_IAudioCaptureClient  = GUID.from_str("{C8ADBD64-E71E-48a0-A4DE-185C395CD317}")
AUDCLNT_SHAREMODE_SHARED = 0
AUDCLNT_STREAMFLAGS_LOOPBACK = 0x00020000
AUDCLNT_BUFFERFLAGS_SILENT = 0x2


def _vtbl(ptr, idx, restype, *argtypes):
    vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    fn = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtbl[idx])
    return lambda *args: fn(ptr, *args)


class WasapiLoopbackRecorder:
    """Graba audio de salida del sistema (Minecraft FMOD real) con reloj exacto sin saltos."""

    def __init__(self):
        self.ole32 = ctypes.OleDLL("ole32")
        self.ole32.CoInitializeEx(None, 0)
        self.enum_ptr = ctypes.c_void_p()
        self.dev_ptr = ctypes.c_void_p()
        self.ac_ptr = ctypes.c_void_p()
        self.cap_ptr = ctypes.c_void_p()
        self.pwfx = ctypes.POINTER(WAVEFORMATEX)()
        self.sr = 48000
        self.channels = 2
        self.bits = 32
        self.chunks = []
        self._started = False

    def start(self):
        hr = self.ole32.CoCreateInstance(
            ctypes.byref(CLSID_MMDeviceEnumerator), None, 23,
            ctypes.byref(IID_IMMDeviceEnumerator), ctypes.byref(self.enum_ptr)
        )
        if hr != 0:
            raise RuntimeError(f"CoCreateInstance failed: {hr:#x}")

        hr = _vtbl(self.enum_ptr, 4, ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(
            0, 0, ctypes.byref(self.dev_ptr)
        )
        if hr != 0:
            raise RuntimeError(f"GetDefaultAudioEndpoint failed: {hr:#x}")

        hr = _vtbl(self.dev_ptr, 3, ctypes.c_long, ctypes.POINTER(GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))(
            ctypes.byref(IID_IAudioClient), 23, None, ctypes.byref(self.ac_ptr)
        )
        if hr != 0:
            raise RuntimeError(f"IMMDevice::Activate failed: {hr:#x}")

        hr = _vtbl(self.ac_ptr, 8, ctypes.c_long, ctypes.POINTER(ctypes.POINTER(WAVEFORMATEX)))(ctypes.byref(self.pwfx))
        if hr != 0:
            raise RuntimeError(f"GetMixFormat failed: {hr:#x}")
        wf = self.pwfx.contents
        self.sr = int(wf.nSamplesPerSec)
        self.channels = int(wf.nChannels)
        self.bits = int(wf.wBitsPerSample)

        hr = _vtbl(
            self.ac_ptr, 3, ctypes.c_long, ctypes.c_int, wintypes.DWORD,
            ctypes.c_longlong, ctypes.c_longlong, ctypes.POINTER(WAVEFORMATEX), ctypes.c_void_p
        )(AUDCLNT_SHAREMODE_SHARED, AUDCLNT_STREAMFLAGS_LOOPBACK, 10_000_000, 0, self.pwfx, None)
        if hr != 0:
            raise RuntimeError(f"IAudioClient::Initialize failed: {hr:#x}")

        hr = _vtbl(self.ac_ptr, 14, ctypes.c_long, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p))(
            ctypes.byref(IID_IAudioCaptureClient), ctypes.byref(self.cap_ptr)
        )
        if hr != 0:
            raise RuntimeError(f"GetService(IAudioCaptureClient) failed: {hr:#x}")

        self._get_next_pkt = _vtbl(self.cap_ptr, 5, ctypes.c_long, ctypes.POINTER(wintypes.UINT))
        self._get_buf = _vtbl(
            self.cap_ptr, 3, ctypes.c_long,
            ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.UINT),
            ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p, ctypes.c_void_p
        )
        self._rel_buf = _vtbl(self.cap_ptr, 4, ctypes.c_long, wintypes.UINT)

        hr = _vtbl(self.ac_ptr, 10, ctypes.c_long)()
        if hr != 0:
            raise RuntimeError(f"IAudioClient::Start failed: {hr:#x}")
        self._started = True

    def poll(self):
        if not self._started:
            return
        pkt = wintypes.UINT(0)
        self._get_next_pkt(ctypes.byref(pkt))
        while pkt.value > 0:
            data_p = ctypes.c_void_p()
            nframes = wintypes.UINT(0)
            flags = wintypes.DWORD(0)
            if self._get_buf(ctypes.byref(data_p), ctypes.byref(nframes), ctypes.byref(flags), None, None) == 0:
                nf = int(nframes.value)
                if nf > 0:
                    if flags.value & AUDCLNT_BUFFERFLAGS_SILENT or not data_p.value:
                        arr = np.zeros((nf, self.channels), dtype=np.float32)
                    else:
                        nbytes = nf * self.channels * (self.bits // 8)
                        raw = ctypes.string_at(data_p.value, nbytes)
                        if self.bits == 32:
                            arr = np.frombuffer(raw, dtype=np.float32).reshape(nf, self.channels).copy()
                        elif self.bits == 16:
                            arr = (np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0).reshape(nf, self.channels)
                        else:
                            arr = np.zeros((nf, self.channels), dtype=np.float32)
                    self.chunks.append(arr)
                self._rel_buf(nframes.value)
            self._get_next_pkt(ctypes.byref(pkt))

    def stop_and_get(self):
        if self._started:
            self.poll()
            try:
                _vtbl(self.ac_ptr, 11, ctypes.c_long)()
            except Exception:
                pass
            self._started = False
        if not self.chunks:
            return np.zeros((0, self.channels), dtype=np.float32)
        return np.concatenate(self.chunks, axis=0)


def save_wav(path, audio_f32, sr):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    pcm = np.clip(audio_f32, -1.0, 1.0)
    pcm16 = (pcm * 32767.0).astype(np.int16)
    ch = pcm16.shape[1] if pcm16.ndim == 2 else 1
    with wave.open(path, "wb") as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())


# ── CAPTURA DE VENTANA DE MINECRAFT ───────────────────────────────────────────

def find_minecraft_bbox():
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def enum_cb(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n > 0:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                title = buf.value
                if "minecraft" in title.lower():
                    rect = wintypes.RECT()
                    if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                        if rect.right - rect.left > 200 and rect.bottom - rect.top > 200:
                            found.append((title, (rect.left, rect.top, rect.right, rect.bottom)))
        return True

    user32.EnumWindows(enum_cb, 0)
    return found[0] if found else (None, None)


def grab_minecraft_screenshot(out_path):
    if ImageGrab is None:
        return None
    title, bbox = find_minecraft_bbox()
    try:
        img = ImageGrab.grab(bbox=bbox) if bbox else ImageGrab.grab()
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        img.save(out_path)
        return {"path": out_path, "window": title or "fullscreen", "size": list(img.size)}
    except Exception as e:
        return {"error": str(e)}


# ── LECTOR DE CONTENTLOG DE BEDROCK ───────────────────────────────────────────

def get_latest_content_log():
    logs_dir = os.path.join(os.environ.get("APPDATA", ""), "Minecraft Bedrock", "logs")
    files = glob.glob(os.path.join(logs_dir, "ContentLog*.txt"))
    if not files:
        return None
    return max(files, key=os.path.getmtime)


def read_filtered_log(log_path, tail=80):
    if not log_path or not os.path.isfile(log_path):
        return []
    lines = []
    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
        for ln in f:
            s = ln.strip()
            if s and "MaterialInstances" not in s:
                lines.append(s)
    return lines[-tail:]


# ── ANÁLISIS CUANTITATIVO DE AUDIO ────────────────────────────────────────────

def db_of(rms):
    return round(20.0 * math.log10(max(rms, 1e-7)), 2)


def analyze_segment(audio, sr, t0_s, t1_s):
    i0 = max(0, int(round(t0_s * sr)))
    i1 = min(len(audio), int(round(t1_s * sr)))
    if i1 <= i0:
        return {"dur_s": 0.0, "rms_db": -140.0, "peak_db": -140.0, "lr_diff_db": 0.0, "max_silence_ms": 0}
    seg = audio[i0:i1]
    mono = seg.mean(axis=1) if seg.ndim == 2 else seg
    rms = float(np.sqrt(np.mean(mono ** 2)))
    peak = float(np.max(np.abs(mono)))
    lr_diff = 0.0
    if seg.ndim == 2 and seg.shape[1] >= 2:
        rl = float(np.sqrt(np.mean(seg[:, 0] ** 2)))
        rr = float(np.sqrt(np.mean(seg[:, 1] ** 2)))
        lr_diff = round(db_of(rl) - db_of(rr), 2)

    # Detectar huecos de silencio (> 20ms consecutivos bajo -62 dBFS)
    win = max(1, int(0.020 * sr))
    n_win = len(mono) // win
    max_sil_w = 0
    cur_sil = 0
    if n_win > 0:
        w_rms = np.sqrt(np.mean(mono[:n_win * win].reshape(n_win, win) ** 2, axis=1))
        for r in w_rms:
            if r < 0.0008:  # ~ -62 dBFS
                cur_sil += 1
                if cur_sil > max_sil_w:
                    max_sil_w = cur_sil
            else:
                cur_sil = 0

    return {
        "dur_s": round((i1 - i0) / sr, 2),
        "rms_db": db_of(rms),
        "peak_db": db_of(peak),
        "lr_diff_db": lr_diff,
        "max_silence_ms": max_sil_w * 20,
    }


def analyze_capture(audio, sr, markers):
    dur_s = len(audio) / sr if sr else 0.0
    report = {
        "duration_s": round(dur_s, 2),
        "sample_rate": sr,
        "channels": int(audio.shape[1]) if audio.ndim == 2 else 1,
        "overall": analyze_segment(audio, sr, 0.0, dur_s),
        "timeline_500ms_db": [],
        "phases": {},
        "checks": {},
    }

    # Perfil cada 0.5 s para inspección rápida
    step = 0.5
    t = 0.0
    while t + 0.25 <= dur_s:
        st = analyze_segment(audio, sr, t, min(dur_s, t + step))
        report["timeline_500ms_db"].append({"t": round(t, 1), "db": st["rms_db"], "sil_ms": st["max_silence_ms"]})
        t += step

    # Si tenemos marcadores `[FNAF1_QA]` del ContentLog, analizar cada fase con margen de 0.15s
    if len(markers) >= 2:
        for idx in range(len(markers)):
            name, t_start = markers[idx]
            t_end = markers[idx + 1][1] if idx + 1 < len(markers) else dur_s
            if name in ("START", "DONE"):
                continue
            # Evitar el instante exacto de click de borde (+0.15s..t_end-0.05s) para medir estado estable
            a0 = min(t_end, t_start + 0.15)
            a1 = max(a0, t_end - 0.05)
            seg_stats = analyze_segment(audio, sr, a0, a1)
            # También medir hueco justo en la transición (t_start-0.1s .. t_start+0.4s)
            tr_stats = analyze_segment(audio, sr, max(0.0, t_start - 0.10), min(dur_s, t_start + 0.40))
            seg_stats["transition_max_silence_ms"] = tr_stats["max_silence_ms"]
            seg_stats["t0"] = round(t_start, 2)
            seg_stats["t1"] = round(t_end, 2)
            report["phases"][name] = seg_stats

        ph = report["phases"]
        base_db = ph.get("OFFICE_BASE", {}).get("rms_db")
        cam_names = [k for k in ("LIGHT_TO_CAM_2B", "CAM_1A", "CAM_7") if k in ph]
        if base_db is not None and cam_names:
            drops = {k: round(ph[k]["rms_db"] - base_db, 2) for k in cam_names}
            cam_dbs = [ph[k]["rms_db"] for k in cam_names]
            spread = round(max(cam_dbs) - min(cam_dbs), 2)
            report["checks"]["camera_drop_db"] = drops
            report["checks"]["camera_spread_db"] = spread
            report["checks"]["cameras_reduced_ok"] = all(-15.0 <= d <= -4.5 for d in drops.values())
            report["checks"]["cameras_uniform_ok"] = spread <= 2.5
        if base_db is not None and "EXIT_TO_OFFICE" in ph:
            ret_diff = round(ph["EXIT_TO_OFFICE"]["rms_db"] - base_db, 2)
            report["checks"]["exit_recovery_diff_db"] = ret_diff
            report["checks"]["exit_recovery_ok"] = abs(ret_diff) <= 3.5
            report["checks"]["exit_transition_silence_ms"] = ph["EXIT_TO_OFFICE"]["transition_max_silence_ms"]

    return report


# ── COMANDOS CLI ──────────────────────────────────────────────────────────────

def cmd_logs(args):
    lp = get_latest_content_log()
    print(f"Latest ContentLog: {lp}")
    for ln in read_filtered_log(lp, tail=args.tail):
        print(" ", ln)


def run_recording_session(out_dir, max_seconds, wait_for_start=False, screenshot_every=0.0):
    os.makedirs(out_dir, exist_ok=True)
    log_path = get_latest_content_log()
    log_pos = os.path.getsize(log_path) if (log_path and os.path.isfile(log_path)) else 0
    qa_re = re.compile(r"\[FNAF1_QA\]\s+([A-Z0-9_]+)(.*)")

    if wait_for_start:
        print(f"[QA] Esperando marcador `[FNAF1_QA] START` en {log_path} (timeout {max_seconds}s)...")
        t_wait = time.perf_counter()
        started = False
        while time.perf_counter() - t_wait < max_seconds:
            cur_log = get_latest_content_log()
            if cur_log != log_path:
                log_path = cur_log
                log_pos = 0
            if log_path and os.path.isfile(log_path):
                sz = os.path.getsize(log_path)
                if sz > log_pos:
                    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
                        f.seek(log_pos)
                        chunk = f.read()
                        log_pos = f.tell()
                    for ln in chunk.splitlines():
                        m = qa_re.search(ln)
                        if m and m.group(1) == "START":
                            started = True
                            print(f"[QA] Detectado START -> iniciando grabación WASAPI!")
                            break
            if started:
                break
            time.sleep(0.05)
        if not started:
            print("[QA] Timeout esperando [FNAF1_QA] START.")
            return 1

    rec = WasapiLoopbackRecorder()
    rec.start()
    t0 = time.perf_counter()
    markers = [("START", 0.0)] if wait_for_start else []
    qa_lines = []
    shots = []
    next_shot = 0.5 if screenshot_every > 0 else float("inf")
    done_flag = False
    rec_limit = 38.0 if wait_for_start else max_seconds

    while True:
        now = time.perf_counter() - t0
        rec.poll()

        if now >= next_shot:
            sp = os.path.join(out_dir, f"qa_frame_{len(shots):02d}_{now:04.1f}s.png")
            info = grab_minecraft_screenshot(sp)
            if info:
                shots.append({"t": round(now, 2), **info})
            next_shot += screenshot_every

        if log_path and os.path.isfile(log_path):
            sz = os.path.getsize(log_path)
            if sz > log_pos:
                with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(log_pos)
                    chunk = f.read()
                    log_pos = f.tell()
                for ln in chunk.splitlines():
                    if "MaterialInstances" in ln:
                        continue
                    m = qa_re.search(ln)
                    if m:
                        tag = m.group(1)
                        markers.append((tag, now))
                        qa_lines.append({"t": round(now, 2), "tag": tag, "detail": m.group(2).strip()})
                        print(f"  [{now:5.2f}s] {tag} {m.group(2).strip()}")
                        if tag == "DONE":
                            done_flag = True

        if done_flag and now >= (markers[-1][1] + 0.5):
            break
        if now >= rec_limit:
            break
        time.sleep(0.015)

    audio = rec.stop_and_get()
    wav_path = os.path.join(out_dir, "qa_capture.wav")
    save_wav(wav_path, audio, rec.sr)

    report = analyze_capture(audio, rec.sr, markers)
    report["wav_path"] = wav_path
    report["log_path"] = log_path
    report["qa_log_events"] = qa_lines
    report["screenshots"] = shots
    report["recent_log_tail"] = read_filtered_log(log_path, tail=25)

    rep_path = os.path.join(out_dir, "qa_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\n=== QA REPORT ({rep_path}) ===")
    print(f"WAV: {wav_path} ({report['duration_s']}s @ {rec.sr}Hz, overall={report['overall']['rms_db']} dBFS)")
    if report["phases"]:
        print("Fases medidas:")
        for name, st in report["phases"].items():
            print(f"  {name:18s} [{st['t0']:5.2f}..{st['t1']:5.2f}s] rms={st['rms_db']:6.2f} dB | peak={st['peak_db']:6.2f} dB | L-R={st['lr_diff_db']:+5.2f} dB | tr_sil={st['transition_max_silence_ms']:3d}ms")
    if report["checks"]:
        print("Checks:", json.dumps(report["checks"], ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(description="Debug QA automatizado para mod-fnaf1 (WASAPI + Capturas + ContentLog)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_logs = sub.add_parser("logs", help="Muestra las últimas líneas relevantes del ContentLog")
    p_logs.add_argument("--tail", type=int, default=60)

    p_cap = sub.add_parser("capture", help="Graba audio WASAPI y analiza N segundos de inmediato")
    p_cap.add_argument("--seconds", type=float, default=20.0)
    p_cap.add_argument("--out", default=r"tools\debug_qa_out")
    p_cap.add_argument("--screenshots", type=float, default=0.0, help="Intervalo en segundos entre capturas (0=off)")

    p_watch = sub.add_parser("watch-qa", help="Espera [FNAF1_QA] START en ContentLog y graba automáticamente hasta DONE")
    p_watch.add_argument("--timeout", type=float, default=60.0)
    p_watch.add_argument("--out", default=r"tools\debug_qa_out")
    p_watch.add_argument("--screenshots", type=float, default=0.0, help="Intervalo en segundos entre capturas (0=off)")

    args = ap.parse_args()
    if args.cmd == "logs":
        cmd_logs(args)
    elif args.cmd == "capture":
        sys.exit(run_recording_session(args.out, args.seconds, wait_for_start=False, screenshot_every=args.screenshots))
    elif args.cmd == "watch-qa":
        sys.exit(run_recording_session(args.out, args.timeout, wait_for_start=True, screenshot_every=args.screenshots))


if __name__ == "__main__":
    main()
