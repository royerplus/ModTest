"""
Voluntary live screenshot watcher for Shattered Pixel Dungeon Bedrock QA (ModTest).
Runs in the user's Windows desktop session (`ModTest/capturar_spd.bat`).

Uses Win32 `PrintWindow(hwnd, hdc, PW_RENDERFULLCONTENT)` to capture `Minecraft.Windows.exe`
directly even when another window (e.g. chat) is in front (keep Minecraft un-minimized / F11 windowed).

Watches `%TEMP%/spd_bds_live/spd_snap_cmd.log` for `[SPD_QA] SNAP <name>` markers and writes
PNGs to `ModTest/.tmp-qa-snaps/<name>.png`.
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

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_LOG = os.path.join(os.environ.get("TEMP", "."), "spd_bds_live", "spd_snap_cmd.log")
DEFAULT_OUT = os.path.join(REPO_ROOT, ".tmp-qa-snaps")

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32
user32.SetProcessDPIAware()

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
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = BI_RGB
        buf = ctypes.create_string_buffer(w * h * 4)
        lines = gdi32.GetDIBits(mem_dc, bmp, 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS)
        if lines != h:
            return None
        img = Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).convert("RGB")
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
            print("[SPD_SNAP] AVISO: Minecraft esta minimizado (pulsa F11 para modo ventana y no minimizarlo!).", flush=True)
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
    ap = argparse.ArgumentParser(description="Capturador QA visual para Shattered Pixel Dungeon Bedrock")
    ap.add_argument("--log", default=DEFAULT_LOG)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--loop", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    os.makedirs(os.path.dirname(args.log), exist_ok=True)
    if not os.path.isfile(args.log):
        open(args.log, "a", encoding="utf-8").close()

    info = find_minecraft_hwnd()
    if info:
        hwnd, iconic, bbox = info
        print(f"[SPD_SNAP] Ventana Minecraft detectada (hwnd={hwnd}, minimizada={iconic}, rect={bbox})", flush=True)
    else:
        print("[SPD_SNAP] AVISO: aun no detecto Minecraft; usare ImageGrab si no aparece.", flush=True)

    # Write ready beacon + take immediate initial snap so agent can verify watcher is alive!
    ready_file = os.path.join(args.out, "_watcher_ready.txt")
    with open(ready_file, "w", encoding="utf-8") as rf:
        rf.write(f"ready pid={os.getpid()} ts={time.time()}\n")

    img0, mode0 = grab_minecraft_image()
    p0 = os.path.join(args.out, "00_initial.png")
    img0.save(p0)
    print(f"[SPD_SNAP] Captura inicial OK ({mode0}): {p0} ({img0.size[0]}x{img0.size[1]})", flush=True)
    print(f"[SPD_SNAP] Escuchando {args.log} -> {args.out}", flush=True)
    print("[SPD_SNAP] Listo! Puedes dejar el chat al frente y avisarme 'listo'.", flush=True)

    pos = os.path.getsize(args.log)
    rx = re.compile(r"\[SPD_QA\]\s+(SNAP_DONE|SNAP)\s*(.*)")

    while True:
        if os.path.isfile(args.log):
            sz = os.path.getsize(args.log)
            if sz < pos:
                pos = 0
            if sz > pos:
                with open(args.log, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(pos)
                    chunk = f.read()
                    pos = f.tell()
                for ln in chunk.splitlines():
                    m = rx.search(ln)
                    if not m:
                        continue
                    tag, arg = m.group(1), m.group(2).strip()
                    if tag == "SNAP":
                        safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", arg or f"snap_{int(time.time())}")
                        out_png = os.path.join(args.out, f"{safe}.png")
                        time.sleep(0.15)
                        img, mode = grab_minecraft_image()
                        img.save(out_png)
                        print(f"[SPD_SNAP] Capturada ({mode}): {out_png} ({img.size[0]}x{img.size[1]})", flush=True)
                    elif tag == "SNAP_DONE" and not args.loop:
                        return 0
        time.sleep(0.05)


if __name__ == "__main__":
    raise SystemExit(main())
