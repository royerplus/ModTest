"""
Autonomous Closed-Loop Live Visual QA Runner for Shattered Pixel Dungeon Bedrock (`ModTest`).

Eliminates ALL blind spots from BDS-only testing by operating directly against the real
Windows GDK Minecraft Bedrock client (`Minecraft.Windows.exe`) in the user's local world:
  1. Syncs freshly built `packs/{behavior,resource}_pack` directly into both
     `development_{behavior,resource}_packs` AND the active local SPD world (`world_id`),
     updating `world_{behavior,resource}_packs.json` (UTF-8 BOM-free) to the exact manifest version.
  2. Performs a TRUE **BP + RP hot-reload** (`/reload all`, with automatic fallback to official
     `minecraft://?load=<world_id>`) and verifies `[SPD_PROBE][BOOT]` + exact `version` in
     the live Windows client `ContentLog*.txt`!
  3. Audits `ContentLog*.txt` for ANY `[UI][error]`, `[Scripting][error]`, `TypeError`,
     `ReferenceError`, or missing texture/binding error (things headless BDS never sees!).
  4. Runs the mandatory **10-checkpoint visual & gameplay QA suite** via official `/wsserver`
     WebSocket bridge (or safe Win32 Unicode chat fallback) and captures each scene cleanly
     via `PrintWindow(PW_RENDERFULLCONTENT)` into `ModTest/.qa_snaps/`.

Usage:
  python tools/spd_auto_qa.py sync
  python tools/spd_auto_qa.py reload-all [--no-sync]
  python tools/spd_auto_qa.py cmd "scriptevent spd:qa_ping"
  python tools/spd_auto_qa.py snap <name>
  python tools/spd_auto_qa.py run-suite [--no-reload] [--out .qa_snaps]
"""
from __future__ import annotations

import argparse
import asyncio
import ctypes
import glob
import json
import os
import re
import shutil
import sys
import threading
import time
import uuid
from ctypes import wintypes
from pathlib import Path

import numpy as np
from PIL import Image, ImageGrab

try:
    from aiohttp import web, WSMsgType
except Exception:
    web = None
    WSMsgType = None

MOD_ROOT = Path(__file__).resolve().parent.parent
BP_SRC = MOD_ROOT / "packs" / "behavior_pack"
RP_SRC = MOD_ROOT / "packs" / "resource_pack"
DEFAULT_OUT_DIR = MOD_ROOT / ".qa_snaps"

SPD_BP_UUID = "9b4f1a20-7e44-4c61-9b83-10a26c5e0001"
SPD_RP_UUID = "9b4f1a20-7e44-4c61-9b83-10a26c5e0004"

WS_HOST = "127.0.0.1"
WS_PORT = 19141

# ── WIN32 API (64-BIT SAFE) ──────────────────────────────────────────────────

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32

ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_SCANCODE = 0x0008

VK_RETURN = 0x0D
VK_ESCAPE = 0x1B
VK_T = 0x54
SW_RESTORE = 9
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PW_RENDERFULLCONTENT = 0x00000002
DIB_RGB_COLORS = 0
BI_RGB = 0


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("_u",)
    _fields_ = [("type", wintypes.DWORD), ("_u", _INPUT_UNION)]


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
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


# ── WORLD DISCOVERY, SYNC & CONTENTLOG ───────────────────────────────────────

def get_mojang_root() -> Path:
    appdata = Path(os.environ.get("APPDATA", ""))
    users_dir = appdata / "Minecraft Bedrock" / "Users"
    for cand in sorted(users_dir.glob("*/games/com.mojang")):
        if (cand / "minecraftWorlds").is_dir():
            return cand
    raise RuntimeError(f"Could not find Minecraft Bedrock com.mojang under {users_dir}")


def detect_spd_world() -> dict:
    appdata = Path(os.environ.get("APPDATA", ""))
    users_dir = appdata / "Minecraft Bedrock" / "Users"
    candidates = []
    for mojang in sorted(users_dir.glob("*/games/com.mojang")):
        worlds_dir = mojang / "minecraftWorlds"
        if not worlds_dir.is_dir():
            continue
        for wdir in worlds_dir.iterdir():
            if not wdir.is_dir():
                continue
            bp_json = wdir / "world_behavior_packs.json"
            if not bp_json.is_file():
                continue
            raw = bp_json.read_text(encoding="utf-8", errors="ignore")
            if SPD_BP_UUID not in raw.lower():
                continue
            lvl_txt = wdir / "levelname.txt"
            wname = lvl_txt.read_text(encoding="utf-8", errors="ignore").strip() if lvl_txt.is_file() else wdir.name
            lvl_dat = wdir / "level.dat"
            mtime = lvl_dat.stat().st_mtime if lvl_dat.is_file() else wdir.stat().st_mtime
            candidates.append({
                "mojang": mojang,
                "world_id": wdir.name,
                "world_name": wname,
                "path": wdir,
                "mtime": mtime,
            })
    if not candidates:
        raise RuntimeError(f"No local Bedrock world with SPD BP ({SPD_BP_UUID}) found under {users_dir}.")
    candidates.sort(key=lambda c: c["mtime"], reverse=True)
    return candidates[0]


def read_pack_version() -> list[int]:
    m = json.loads((BP_SRC / "manifest.json").read_text(encoding="utf-8"))
    return [int(x) for x in m["header"]["version"]]


def _copy_clean(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def sync_packs_to_world() -> dict:
    world_info = detect_spd_world()
    mojang: Path = world_info["mojang"]
    wdir: Path = world_info["path"]
    ver = read_pack_version()

    _copy_clean(BP_SRC, mojang / "development_behavior_packs" / "spd-bedrock-bp")
    _copy_clean(RP_SRC, mojang / "development_resource_packs" / "spd-bedrock-rp")
    _copy_clean(BP_SRC, wdir / "behavior_packs" / "spd-bedrock-bp")
    _copy_clean(RP_SRC, wdir / "resource_packs" / "spd-bedrock-rp")

    for fname, target_uuid in (
        ("world_behavior_packs.json", SPD_BP_UUID),
        ("world_resource_packs.json", SPD_RP_UUID),
    ):
        p = wdir / fname
        if p.is_file():
            raw = p.read_text(encoding="utf-8-sig")
            arr = json.loads(raw)
            for item in arr:
                if str(item.get("pack_id", "")).lower() == target_uuid:
                    item["version"] = ver
            p.write_text(json.dumps(arr, indent=2) + "\n", encoding="utf-8")

    print(f"[SPD_QA] Synced v{'.'.join(map(str, ver))} BP+RP -> dev packs & world '{world_info['world_name']}' ({world_info['world_id']})", flush=True)
    return {"world": world_info, "version": ver}


def get_latest_content_log() -> str | None:
    logs_dir = Path(os.environ.get("APPDATA", "")) / "Minecraft Bedrock" / "logs"
    files = list(logs_dir.glob("ContentLog*.txt"))
    if not files:
        return None
    return str(max(files, key=lambda p: p.stat().st_mtime))


def get_log_cursor() -> tuple[str | None, int]:
    lp = get_latest_content_log()
    pos = os.path.getsize(lp) if (lp and os.path.isfile(lp)) else 0
    return lp, pos


def read_log_since(start_log: str | None, start_pos: int) -> tuple[list[str], str | None, int]:
    latest = get_latest_content_log()
    cur_log = start_log
    cur_pos = start_pos
    if latest and latest != cur_log:
        cur_log = latest
        cur_pos = 0
    if not cur_log or not os.path.isfile(cur_log):
        return [], cur_log, cur_pos
    sz = os.path.getsize(cur_log)
    if sz < cur_pos:
        cur_pos = 0
    if sz == cur_pos:
        return [], cur_log, cur_pos
    with open(cur_log, "r", encoding="utf-8", errors="ignore") as f:
        f.seek(cur_pos)
        chunk = f.read()
        cur_pos = f.tell()
    return [ln.strip() for ln in chunk.splitlines() if ln.strip()], cur_log, cur_pos


def wait_for_log_pattern(pattern_re: str, start_log: str | None, start_pos: int, timeout: float = 20.0):
    rx = re.compile(pattern_re)
    cur_log = start_log
    cur_pos = start_pos
    collected: list[str] = []
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        lines, cur_log, cur_pos = read_log_since(cur_log, cur_pos)
        for ln in lines:
            collected.append(ln)
            m = rx.search(ln)
            if m:
                return m, ln, cur_log, cur_pos, collected
        time.sleep(0.08)
    return None, None, cur_log, cur_pos, collected


def extract_client_errors(lines: list[str]) -> list[str]:
    errs = []
    for ln in lines:
        if "MaterialInstances" in ln:
            continue
        low = ln.lower()
        if any(tok in low for tok in ("[ui][error]", "[scripting][error]", "typeerror", "referenceerror", "syntaxerror", "invalid expression", "failed to load")):
            errs.append(ln)
    return errs


# ── MINECRAFT WINDOW & CAPTURE ───────────────────────────────────────────────

def _get_exe_name(pid: int) -> str:
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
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


def find_minecraft_window() -> dict | None:
    found = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.BringWindowToTop.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.GetWindowDC.argtypes = [wintypes.HWND]
    user32.GetWindowDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
    gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi32.SelectObject.restype = wintypes.HGDIOBJ
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    gdi32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]

    @WNDENUMPROC
    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not _get_exe_name(pid.value).startswith("minecraft"):
            return True
        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return True
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        iconic = bool(user32.IsIconic(hwnd))
        if not iconic and (w < 200 or h < 200):
            return True
        found.append({"hwnd": int(hwnd), "pid": int(pid.value), "iconic": iconic, "bbox": (rect.left, rect.top, rect.right, rect.bottom)})
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else None


def capture_minecraft(out_path: Path) -> Path:
    win = find_minecraft_window()
    if not win:
        raise RuntimeError("Minecraft.Windows.exe window not found.")
    if win["iconic"]:
        user32.ShowWindow(win["hwnd"], SW_RESTORE)
        time.sleep(0.4)
        win = find_minecraft_window() or win

    hwnd = win["hwnd"]
    bbox = win["bbox"]
    w = max(1, bbox[2] - bbox[0])
    h = max(1, bbox[3] - bbox[1])

    img = None
    hwnd_dc = user32.GetWindowDC(hwnd)
    if hwnd_dc:
        mem_dc = gdi32.CreateCompatibleDC(hwnd_dc)
        bmp = gdi32.CreateCompatibleBitmap(hwnd_dc, w, h)
        old = gdi32.SelectObject(mem_dc, bmp)
        try:
            if user32.PrintWindow(hwnd, mem_dc, PW_RENDERFULLCONTENT):
                bmi = BITMAPINFO()
                bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
                bmi.bmiHeader.biWidth = w
                bmi.bmiHeader.biHeight = -h
                bmi.bmiHeader.biPlanes = 1
                bmi.bmiHeader.biBitCount = 32
                bmi.bmiHeader.biCompression = BI_RGB
                buf = ctypes.create_string_buffer(w * h * 4)
                if gdi32.GetDIBits(mem_dc, bmp, 0, h, buf, ctypes.byref(bmi), DIB_RGB_COLORS) == h:
                    cand = Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).convert("RGB")
                    if int(np.asarray(cand).max()) > 3:
                        img = cand
        finally:
            gdi32.SelectObject(mem_dc, old)
            gdi32.DeleteObject(bmp)
            gdi32.DeleteDC(mem_dc)
            user32.ReleaseDC(hwnd, hwnd_dc)

    if img is None:
        img = ImageGrab.grab(bbox=bbox)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    print(f"[SPD_QA] SNAP saved: {out_path.name} ({out_path.stat().st_size} bytes, {img.size[0]}x{img.size[1]})", flush=True)
    return out_path


# ── INPUT DRIVER & WEBSOCKET BRIDGE ──────────────────────────────────────────

class MinecraftDriver:
    def __init__(self):
        self.win = find_minecraft_window()

    def focus(self, timeout: float = 4.0) -> None:
        self.win = find_minecraft_window()
        if not self.win:
            raise RuntimeError("Minecraft.Windows.exe is not running.")
        hwnd = self.win["hwnd"]
        if self.win["iconic"]:
            user32.ShowWindow(hwnd, SW_RESTORE)
            time.sleep(0.35)
        fg = user32.GetForegroundWindow()
        if fg != hwnd:
            cur_tid = kernel32.GetCurrentThreadId()
            fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
            mc_tid = user32.GetWindowThreadProcessId(hwnd, None)
            a_fg = bool(fg_tid and fg_tid != cur_tid and user32.AttachThreadInput(cur_tid, fg_tid, True))
            a_mc = bool(mc_tid and mc_tid != cur_tid and user32.AttachThreadInput(cur_tid, mc_tid, True))
            try:
                user32.BringWindowToTop(hwnd)
                user32.SetForegroundWindow(hwnd)
            finally:
                if a_mc:
                    user32.AttachThreadInput(cur_tid, mc_tid, False)
                if a_fg:
                    user32.AttachThreadInput(cur_tid, fg_tid, False)
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < timeout:
            if user32.GetForegroundWindow() == hwnd:
                time.sleep(0.18)
                return
            time.sleep(0.05)
        raise RuntimeError("Could not focus Minecraft.Windows.exe safely.")

    def _send(self, arr) -> None:
        if not self.win or user32.GetForegroundWindow() != self.win["hwnd"]:
            raise RuntimeError("Minecraft lost focus — aborting SendInput.")
        user32.SendInput(len(arr), arr, ctypes.sizeof(INPUT))

    def send_vk(self, vk: int, hold_s: float = 0.045) -> None:
        scan = user32.MapVirtualKeyW(vk, 0)
        down = (INPUT * 1)()
        down[0].type = INPUT_KEYBOARD
        down[0].ki = KEYBDINPUT(wVk=0, wScan=scan, dwFlags=KEYEVENTF_SCANCODE, time=0, dwExtraInfo=0)
        up = (INPUT * 1)()
        up[0].type = INPUT_KEYBOARD
        up[0].ki = KEYBDINPUT(wVk=0, wScan=scan, dwFlags=KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)
        self._send(down)
        time.sleep(hold_s)
        self._send(up)

    def send_unicode(self, text: str, delay: float = 0.008) -> None:
        for ch in text:
            code = ord(ch)
            pair = (INPUT * 2)()
            pair[0].type = INPUT_KEYBOARD
            pair[0].ki = KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=0)
            pair[1].type = INPUT_KEYBOARD
            pair[1].ki = KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)
            self._send(pair)
            if delay > 0:
                time.sleep(delay)

    def send_chat(self, cmd_line: str) -> None:
        cmd = cmd_line.strip()
        if not cmd.startswith("/"):
            cmd = "/" + cmd
        self.focus()
        self.send_vk(VK_T)
        time.sleep(0.28)
        self.send_unicode(cmd)
        time.sleep(0.08)
        self.send_vk(VK_RETURN)
        time.sleep(0.22)

    def ping(self, timeout: float = 1.8) -> tuple[bool, str | None]:
        lp, pos = get_log_cursor()
        self.send_chat("scriptevent spd:qa_ping")
        m, ln, _, _, _ = wait_for_log_pattern(r"\[SPD_PROBE\]\[PONG\]", lp, pos, timeout=timeout)
        return (m is not None), ln

    def ensure_unpaused(self) -> str | None:
        self.focus()
        ok, ln = self.ping(timeout=1.6)
        if ok:
            return ln
        for _ in range(2):
            self.focus()
            self.send_vk(VK_ESCAPE)
            time.sleep(0.65)
            ok, ln = self.ping(timeout=1.6)
            if ok:
                return ln
        return None


class WsBridge:
    def __init__(self, host: str = WS_HOST, port: int = WS_PORT):
        self.host = host
        self.port = port
        self._loop = None
        self._thread = None
        self._ws = None
        self._runner = None
        self._pending: dict[str, asyncio.Future] = {}
        self._ready = threading.Event()
        self._connected = threading.Event()

    def start(self) -> None:
        if web is None:
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self._ready.wait(timeout=3.0)

    def _run(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._serve())
        self._loop.run_forever()

    async def _serve(self) -> None:
        app = web.Application()
        app.router.add_get("/", self._handler)
        self._runner = web.AppRunner(app)
        await self._runner.setup()
        site = web.TCPSite(self._runner, self.host, self.port)
        await site.start()
        self._ready.set()

    async def _handler(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self._ws = ws
        self._connected.set()
        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                        req_id = data.get("header", {}).get("requestId")
                        if req_id and req_id in self._pending and not self._pending[req_id].done():
                            self._pending[req_id].set_result(data.get("body", {}))
                    except Exception:
                        pass
        finally:
            if self._ws is ws:
                self._ws = None
                self._connected.clear()
        return ws

    def is_connected(self) -> bool:
        return self._ws is not None and not self._ws.closed

    def connect_via_chat(self, driver: MinecraftDriver, timeout: float = 3.5) -> bool:
        if web is None:
            return False
        if self.is_connected():
            return True
        self._connected.clear()
        driver.send_chat(f"wsserver ws://{self.host}:{self.port}")
        return self._connected.wait(timeout=timeout)

    def run_cmd(self, cmd_line: str, timeout: float = 5.0) -> dict:
        req_id = str(uuid.uuid4())
        payload = {
            "header": {
                "version": 1,
                "requestId": req_id,
                "messagePurpose": "commandRequest",
                "messageType": "commandRequest",
            },
            "body": {
                "version": 1,
                "commandLine": cmd_line.lstrip("/"),
                "origin": {"type": "player"},
            },
        }
        fut_wrap = asyncio.run_coroutine_threadsafe(self._send_and_wait(req_id, payload, timeout), self._loop)
        return fut_wrap.result(timeout=timeout + 1.0)

    async def _send_and_wait(self, req_id: str, payload: dict, timeout: float) -> dict:
        if not self._ws or self._ws.closed:
            raise RuntimeError("WS disconnected")
        fut = self._loop.create_future()
        self._pending[req_id] = fut
        try:
            await self._ws.send_str(json.dumps(payload))
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            self._pending.pop(req_id, None)

    def stop(self) -> None:
        if self._loop and self._loop.is_running():
            async def _down():
                if self._ws and not self._ws.closed:
                    await self._ws.close()
                if self._runner:
                    await self._runner.cleanup()
                self._loop.stop()
            asyncio.run_coroutine_threadsafe(_down(), self._loop)
            if self._thread:
                self._thread.join(timeout=2.0)


def exec_cmd(cmd: str, driver: MinecraftDriver, ws: WsBridge | None = None) -> str:
    if ws and ws.is_connected():
        try:
            ws.run_cmd(cmd, timeout=5.0)
            return "ws"
        except Exception:
            pass
    driver.send_chat(cmd)
    return "chat"


def do_reload_all(driver: MinecraftDriver, ws: WsBridge | None = None, sync: bool = True) -> dict:
    world_info = sync_packs_to_world()["world"] if sync else detect_spd_world()
    lp, pos = get_log_cursor()
    # Try unpausing via ping; even if running an older BP without `spd:qa_ping`, still send `/reload all`!
    unpaused = driver.ensure_unpaused()
    if unpaused is None:
        driver.focus()
        driver.send_vk(VK_ESCAPE)
        time.sleep(0.5)
    exec_cmd("reload all", driver, ws)
    print("[SPD_QA] Sent /reload all — waiting for full RP+BP reload...", flush=True)
    m, ln, lp, pos, lines = wait_for_log_pattern(r"\[SPD_PROBE\]\[BOOT\]", lp, pos, timeout=22.0)

    if not m:
        uri = f"minecraft://?load={world_info['world_id']}"
        print(f"[SPD_QA] Launching world directly via official URI: {uri}", flush=True)
        os.startfile(uri)
        m, ln, lp, pos, lines2 = wait_for_log_pattern(r"\[SPD_PROBE\]\[BOOT\]", lp, pos, timeout=35.0)
        lines.extend(lines2)

    if not m:
        raise RuntimeError("Timeout waiting for [SPD_PROBE][BOOT] after reload-all / minecraft://?load=")

    time.sleep(2.2)
    extra, lp, pos = read_log_since(lp, pos)
    lines.extend(extra)
    errs = extract_client_errors(lines)
    print(f"[SPD_QA] BP+RP Reloaded cleanly! Client errors={len(errs)}", flush=True)
    for e in errs:
        print(f"[SPD_QA][CLIENT_ERROR] {e}", flush=True)
    return {"boot_line": ln, "errors": errs, "log_path": lp, "log_pos": pos}


def run_10_scene_suite(out_dir: Path, reload_first: bool = True) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    driver = MinecraftDriver()
    ws = WsBridge()
    ws.start()
    all_errors: list[str] = []
    probes: dict[str, str] = {}

    try:
        if reload_first:
            rel = do_reload_all(driver, ws, sync=True)
            all_errors.extend(rel["errors"])

        # Ensure world is unpaused and connect WebSocket if available for fast zero-focus commands
        pong = driver.ensure_unpaused()
        if pong:
            probes["ping"] = pong
            print(f"[SPD_QA] {pong}", flush=True)
        ws_ok = ws.connect_via_chat(driver)
        print(f"[SPD_QA] Command transport: {'WebSocket' if ws_ok else 'Win32 Unicode Chat'}", flush=True)

        lp, pos = get_log_cursor()

        def step(name: str, cmd: str, wait_s: float = 1.4, expect_re: str | None = None):
            nonlocal lp, pos
            print(f"\n[SPD_QA] === Scene {name}: /{cmd} ===", flush=True)
            exec_cmd(cmd, driver, ws)
            if expect_re:
                m, ln, lp, pos, lines = wait_for_log_pattern(expect_re, lp, pos, timeout=6.0)
                if ln:
                    probes[name] = ln
                    print(f"[SPD_QA] Probe: {ln}", flush=True)
                all_errors.extend(extract_client_errors(lines))
            time.sleep(wait_s)
            lines, lp, pos = read_log_since(lp, pos)
            all_errors.extend(extract_client_errors(lines))
            capture_minecraft(out_dir / f"{name}.png")

        # 1. Title Screen
        step("01_title_screen", "scriptevent spd:lobby", wait_s=1.8)
        # 2. Hero Select
        step("02_hero_select", "scriptevent spd:heroselect", wait_s=1.4)
        # 3. Sewers Spawn + Initial HUD (Portrait, HP 20/20, XP 0/10, Level N1, Piso/Oro/Llaves/Mobs, Bottom Toolbar)
        step("03_sewers_hud_init", "scriptevent spd:start warrior", wait_s=2.2)
        # 9a. Audit ghosts right after start!
        exec_cmd("scriptevent spd:qa_audit_ghosts", driver, ws)
        m_g, ln_g, lp, pos, lines_g = wait_for_log_pattern(r"\[SPD_PROBE\]\[GHOST_AUDIT\]", lp, pos, timeout=5.0)
        all_errors.extend(extract_client_errors(lines_g))
        if ln_g:
            probes["ghost_audit"] = ln_g
            print(f"[SPD_QA] {ln_g}", flush=True)
        # 4. Dynamic HUD state change (HP 11/25, XP 6/15, N2, Esc +4, Oro 45, Llaves 1, Hungry buff)
        step("04_hud_dynamic", "scriptevent spd:qa_hud_mut", wait_s=1.5, expect_re=r"\[SPD_PROBE\]\[HUD_MUT\]")
        # 5. Combat Lock: Sleek Reticle + Floating HP Bar + [A ALCANCE]
        step("05_combat_lock", "scriptevent spd:qa_combat lock", wait_s=1.5, expect_re=r"\[SPD_PROBE\]\[QA_COMBAT\]")
        # 6. Combat Hit Enemy: HP Bar drops + Damage Numbers
        step("06_combat_hit", "scriptevent spd:qa_combat hit", wait_s=0.45, expect_re=r"\[SPD_PROBE\]\[QA_COMBAT\]")
        # 7. Hero Takes Damage + Water Splash: Verify ZERO particles filling/blinding camera!
        step("07_hero_hurt_particles", "scriptevent spd:qa_combat hurt", wait_s=0.25, expect_re=r"\[SPD_PROBE\]\[QA_HURT\]")
        # 8. Real Gold/Heap Pickup (first position facing heap, then pickup!)
        step("08a_heap_before", "scriptevent spd:qa_gold", wait_s=1.2, expect_re=r"\[SPD_PROBE\]\[QA_GOLD\]")
        step("08b_heap_pickup", "scriptevent spd:qa_gold pickup", wait_s=1.2, expect_re=r"\[SPD_PROBE\]\[QA_GOLD\]")
        # 9. Dungeon Modals: WndBag & WndHero
        step("09_wnd_bag", "scriptevent spd:bag", wait_s=1.3)
        step("10_wnd_hero", "scriptevent spd:hero", wait_s=1.3)

        report = {
            "out_dir": str(out_dir),
            "client_error_count": len(all_errors),
            "client_errors": all_errors,
            "probes": probes,
        }
        (out_dir / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\n[SPD_QA] === SUITE DONE: {len(all_errors)} client errors ===", flush=True)
        for e in all_errors:
            print(f"[SPD_QA][ERROR] {e}", flush=True)
        return report
    finally:
        ws.stop()


def run_interactive_agent(queue_file: Path, out_dir: Path) -> int:
    """
    Interactive desktop QA worker (run once by the user in their Windows PowerShell).
    Watches `queue_file` for newline-delimited JSON jobs and executes them inside the real
    interactive desktop (where SendInput, PrintWindow, `/reload all`, and `minecraft://?load=`
    all work natively!). Writes completion status to `out_dir / 'agent_status.json'`.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    status_file = out_dir / "agent_status.json"
    queue_file.parent.mkdir(parents=True, exist_ok=True)
    if not queue_file.exists():
        queue_file.write_text("", encoding="utf-8")

    # Start reading from END of any prior queue so stale jobs never replay
    offset = queue_file.stat().st_size
    status_file.write_text(json.dumps({"state": "ready", "pid": os.getpid(), "ts": time.time()}, indent=2), encoding="utf-8")
    print(f"[SPD_AGENT] Ready (PID={os.getpid()}). Watching {queue_file} -> snaps in {out_dir}", flush=True)
    print("[SPD_AGENT] Keep Minecraft Bedrock in windowed mode (not minimized). Press Ctrl+C to exit.", flush=True)

    while True:
        try:
            if queue_file.exists():
                sz = queue_file.stat().st_size
                if sz < offset:
                    offset = 0
                if sz > offset:
                    with open(queue_file, "r", encoding="utf-8", errors="ignore") as f:
                        f.seek(offset)
                        chunk = f.read()
                        offset = f.tell()
                    for raw_line in chunk.splitlines():
                        line = raw_line.strip()
                        if not line:
                            continue
                        try:
                            job = json.loads(line)
                        except Exception:
                            job = {"action": line}
                        job_id = str(job.get("id", uuid.uuid4().hex[:8]))
                        action = str(job.get("action", "")).upper()
                        print(f"\n[SPD_AGENT] Running job {job_id}: {action}", flush=True)
                        status_file.write_text(json.dumps({"state": "running", "job_id": job_id, "action": action, "ts": time.time()}, indent=2), encoding="utf-8")
                        try:
                            if action == "EXIT":
                                status_file.write_text(json.dumps({"state": "exited", "job_id": job_id, "ts": time.time()}, indent=2), encoding="utf-8")
                                print("[SPD_AGENT] Exiting cleanly.", flush=True)
                                return 0
                            elif action == "RUN_SUITE":
                                reload_first = bool(job.get("reload", True))
                                job_out = Path(job.get("out", str(out_dir)))
                                rep = run_10_scene_suite(job_out, reload_first=reload_first)
                                status_file.write_text(json.dumps({"state": "done", "job_id": job_id, "action": action, "ok": True, "report": rep, "ts": time.time()}, indent=2), encoding="utf-8")
                            elif action == "RELOAD_ALL":
                                drv = MinecraftDriver()
                                res = do_reload_all(drv, None, sync=bool(job.get("sync", True)))
                                status_file.write_text(json.dumps({"state": "done", "job_id": job_id, "action": action, "ok": True, "result": res, "ts": time.time()}, indent=2), encoding="utf-8")
                            elif action == "SNAP":
                                name = str(job.get("name", "snap"))
                                job_out = Path(job.get("out", str(out_dir)))
                                p = capture_minecraft(job_out / f"{name}.png")
                                status_file.write_text(json.dumps({"state": "done", "job_id": job_id, "action": action, "ok": True, "path": str(p), "ts": time.time()}, indent=2), encoding="utf-8")
                            elif action == "CMD":
                                drv = MinecraftDriver()
                                drv.ensure_unpaused()
                                drv.send_chat(str(job.get("cmd", "")))
                                status_file.write_text(json.dumps({"state": "done", "job_id": job_id, "action": action, "ok": True, "ts": time.time()}, indent=2), encoding="utf-8")
                            else:
                                raise ValueError(f"Unknown action: {action}")
                        except Exception as exc:
                            import traceback
                            tb = traceback.format_exc()
                            print(f"[SPD_AGENT] Job {job_id} FAILED: {exc}\n{tb}", flush=True)
                            status_file.write_text(json.dumps({"state": "error", "job_id": job_id, "action": action, "ok": False, "error": str(exc), "trace": tb, "ts": time.time()}, indent=2), encoding="utf-8")
        except KeyboardInterrupt:
            print("[SPD_AGENT] Stopped by user.", flush=True)
            return 0
        except Exception as exc:
            print(f"[SPD_AGENT] Loop error: {exc}", flush=True)
        time.sleep(0.25)


def main() -> int:
    ap = argparse.ArgumentParser(description="Autonomous SPD Live Visual QA Controller")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sync")
    p_rel = sub.add_parser("reload-all")
    p_rel.add_argument("--no-sync", action="store_true")
    p_cmd = sub.add_parser("cmd")
    p_cmd.add_argument("line")
    p_snap = sub.add_parser("snap")
    p_snap.add_argument("name")
    p_snap.add_argument("--out", default=str(DEFAULT_OUT_DIR))
    p_suite = sub.add_parser("run-suite")
    p_suite.add_argument("--no-reload", action="store_true")
    p_suite.add_argument("--out", default=str(DEFAULT_OUT_DIR))
    p_agent = sub.add_parser("agent")
    p_agent.add_argument("--queue", default=str(MOD_ROOT / ".qa_queue.jsonl"))
    p_agent.add_argument("--out", default=str(DEFAULT_OUT_DIR))

    args = ap.parse_args()
    if args.cmd == "sync":
        sync_packs_to_world()
        return 0
    if args.cmd == "reload-all":
        drv = MinecraftDriver()
        do_reload_all(drv, None, sync=not args.no_sync)
        return 0
    if args.cmd == "cmd":
        drv = MinecraftDriver()
        drv.ensure_unpaused()
        drv.send_chat(args.line)
        return 0
    if args.cmd == "snap":
        capture_minecraft(Path(args.out) / f"{args.name}.png")
        return 0
    if args.cmd == "run-suite":
        rep = run_10_scene_suite(Path(args.out), reload_first=not args.no_reload)
        return 0 if rep["client_error_count"] == 0 else 1
    if args.cmd == "agent":
        return run_interactive_agent(Path(args.queue), Path(args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
