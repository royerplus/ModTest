"""
Capturador voluntario de pantalla para QA visual de mod-fnaf1 (ejecutado por el usuario en su propio PowerShell).

Usa `PrintWindow(hwnd, hdc, PW_RENDERFULLCONTENT)` de Windows para capturar directamente la ventana
de `Minecraft.Windows.exe` incluso cuando tienes otra ventana (como el chat) al frente!
Si Minecraft está en pantalla completa exclusiva o `PrintWindow` falla, hace respaldo con `ImageGrab.grab()`.

Vigila `tools/bds_qa/qa_console.log` buscando `[FNAF1_QA] SNAP <nombre>` y guarda cada foto en `tools/qa_snaps/`.
Se cierra automáticamente al detectar `[FNAF1_QA] SNAP_DONE`.

Uso (en tu propia ventana de PowerShell):
  python tools/fnaf1_screen_watcher.py          # escucha los marcadores SNAP del BDS
  python tools/fnaf1_screen_watcher.py --test   # toma 1 captura de prueba inmediata para verificar
"""
import argparse
import ctypes
import os
import re
import sys
import time
from ctypes import wintypes

import numpy as np
from PIL import Image, ImageGrab

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "..", "..", "compartido", "bds_qa", "qa_console.log"))
OUT_DIR = os.path.join(SCRIPT_DIR, "qa_snaps")

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PW_RENDERFULLCONTENT = 0x00000002
DIB_RGB_COLORS = 0
BI_RGB = 0


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", BITMAPINFOHEADER),
        ("bmiColors", wintypes.DWORD * 3),
    ]


def _get_exe_name(pid):
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(512)
        sz = wintypes.DWORD(len(buf))
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(sz)):
            return os.path.basename(buf.value).lower()
        return ""
    finally:
        kernel32.CloseHandle(h)


def find_minecraft_hwnd():
    found = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]

    @WNDENUMPROC
    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        exe = _get_exe_name(pid.value)
        if not exe.startswith("minecraft"):
            return True
        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return True
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        iconic = bool(user32.IsIconic(hwnd))
        if not iconic and (w < 200 or h < 200):
            return True
        found.append((int(hwnd), iconic, (rect.left, rect.top, rect.right, rect.bottom)))
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else None


def capture_window_printwindow(hwnd, bbox):
    w = max(1, bbox[2] - bbox[0])
    h = max(1, bbox[3] - bbox[1])
    hwnd_dc = user32.GetWindowDC(hwnd)
    if not hwnd_dc:
        return None
    mem_dc = gdi32.CreateCompatibleDC(hwnd_dc)
    bmp = gdi32.CreateCompatibleBitmap(hwnd_dc, w, h)
    old = gdi32.SelectObject(mem_dc, bmp)
    try:
        ok = user32.PrintWindow(hwnd, mem_dc, PW_RENDERFULLCONTENT)
        if not ok:
            return None
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h  # top-down
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB
        buf = ctypes.create_string_buffer(w * h * 4)
        lines = gdi32.GetDIBits(mem_dc, bmp, 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS)
        if lines != h:
            return None
        img = Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).convert("RGB")
        # Comprobar que no devolvió frame completamente negro (pasa si está minimizada)
        if int(np.asarray(img).max()) <= 3:
            return None
        return img
    finally:
        gdi32.SelectObject(mem_dc, old)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(hwnd, hwnd_dc)


def grab_minecraft_image():
    info = find_minecraft_hwnd()
    if info:
        hwnd, iconic, bbox = info
        if iconic:
            print("[SNAP] AVISO: Minecraft está minimizado (pulsa F11 para ponerlo en ventana y no minimizarlo al cambiar al chat!).", flush=True)
        else:
            img = capture_window_printwindow(hwnd, bbox)
            if img is not None:
                return img, "PrintWindow (segundo plano OK)"
            try:
                return ImageGrab.grab(bbox=bbox), "ImageGrab (bbox)"
            except Exception:
                pass
    return ImageGrab.grab(), "ImageGrab (pantalla completa)"


def main():
    ap = argparse.ArgumentParser(description="Capturador sincronizado de Minecraft en segundo plano para [FNAF1_QA] SNAP")
    ap.add_argument("--out", default=OUT_DIR)
    ap.add_argument("--timeout", type=float, default=240.0)
    ap.add_argument("--loop", action="store_true", help="Se queda abierto indefinidamente esperando nuevas tandas SNAP")
    ap.add_argument("--test", action="store_true", help="Toma 1 captura inmediata de prueba y sale")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    if args.test:
        out_png = os.path.join(args.out, "test_capture.png")
        img, mode = grab_minecraft_image()
        img.save(out_png)
        print(f"[SNAP] Prueba OK ({mode}): {out_png} ({img.size[0]}x{img.size[1]})", flush=True)
        return 0

    if not os.path.isfile(LOG_PATH):
        print(f"[SNAP] Aún no existe {LOG_PATH}. Asegúrate de que el BDS esté prendido.")
        return 1

    info = find_minecraft_hwnd()
    if info:
        hwnd, iconic, bbox = info
        print(f"[SNAP] Ventana Minecraft detectada (hwnd={hwnd}, minimizada={iconic}, rect={bbox})", flush=True)
    else:
        print("[SNAP] AVISO: aún no detecto ventana de Minecraft; usaré ImageGrab si no aparece.", flush=True)

    pos = os.path.getsize(LOG_PATH)
    rx = re.compile(r"\[FNAF1_QA\]\s+(SNAP_START|SNAP_DONE|SNAP)\s*(.*)")
    print(f"[SNAP] Escuchando marcadores en {LOG_PATH} -> salida: {args.out}", flush=True)
    print("[SNAP] Ya puedes dejar el chat al frente y avisar 'ya'!", flush=True)
    t0 = time.perf_counter()
    count = 0

    while args.loop or (time.perf_counter() - t0 < args.timeout):
        if not os.path.isfile(LOG_PATH):
            time.sleep(0.2)
            continue
        sz = os.path.getsize(LOG_PATH)
        if sz < pos:
            pos = 0
        if sz > pos:
            with open(LOG_PATH, "r", encoding="utf-8", errors="ignore") as f:
                f.seek(pos)
                chunk = f.read()
                pos = f.tell()
            for ln in chunk.splitlines():
                m = rx.search(ln)
                if not m:
                    continue
                tag = m.group(1)
                arg = m.group(2).strip()
                if tag == "SNAP_START":
                    count = 0
                    print(f"[SNAP] Inicio de recorrido: {arg}", flush=True)
                elif tag == "SNAP":
                    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", arg or f"snap_{count:02d}")
                    out_png = os.path.join(args.out, f"{safe}.png")
                    time.sleep(0.18)
                    img, mode = grab_minecraft_image()
                    img.save(out_png)
                    count += 1
                    print(f"[SNAP] Capturada ({count}, {mode}): {out_png} ({img.size[0]}x{img.size[1]})", flush=True)
                elif tag == "SNAP_DONE":
                    print(f"[SNAP] Recorrido completo! {count} capturas guardadas en {args.out}", flush=True)
                    if not args.loop:
                        return 0
                    print("[SNAP] Modo continuo activo: esperando siguiente tanda (cierra esta ventana al terminar)...", flush=True)
        time.sleep(0.05)

    print("[SNAP] Timeout sin recibir SNAP_DONE.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
