"""
Controlador QA 100% autónomo para mod-fnaf1 en Minecraft Bedrock (Windows GDK).

Capacidades:
  - Detecta automáticamente el mundo activo con FNAF1_Oficina_BP (`minecraftWorlds/*/world_behavior_packs.json`).
  - Detecta la ventana real de `Minecraft.Windows.exe` (verificando el ejecutable del proceso, jamás pestañas del navegador).
  - Verifica foco estricto antes de cualquier tecla + escritura `KEYEVENTF_UNICODE` (inmune a teclado español/inglés).
  - Máquina de estados sin clics ciegos: usa `debug_ping` -> `[FNAF1_QA] PONG` en `ContentLog` para detectar pausa/juego activo.
  - Puente oficial WebSocket (`/wsserver ws://127.0.0.1:19139`) vía `aiohttp` para mandar comandos en <50 ms con respuesta JSON.
  - Recarga rápida de scripts BP (`reload-bp` -> `/reload`).
  - Recarga completa BP + RP (`reload-all` -> `/reload all`, con respaldo automático `minecraft://?load=<id>`).
  - Reinicio total del juego directo al mundo (`relaunch-world` -> cierra proceso, sincroniza packs, abre `minecraft://?load=<id>`).
  - Pipelines completos `run-audio-qa` (WASAPI + capturas + dB/silencios) y `run-visual-qa` (recorrido de escenas/cámaras + capturas).

Uso:
  python tools/fnaf1_auto_qa.py status
  python tools/fnaf1_auto_qa.py cmd "scriptevent fnaf1:debug_status"
  python tools/fnaf1_auto_qa.py reload-bp [--no-sync]
  python tools/fnaf1_auto_qa.py reload-all [--no-sync]
  python tools/fnaf1_auto_qa.py relaunch-world [--no-sync]
  python tools/fnaf1_auto_qa.py run-audio-qa [--reload none|bp|all|relaunch] [--screenshots 3.5] [--out <dir>]
  python tools/fnaf1_auto_qa.py run-visual-qa --scenes "oficina_noche,luz_izq,cam:2b,cam:1a,cam:7,cam:off" [--reload none|bp|all|relaunch] [--out <dir>]
"""
import argparse
import asyncio
import ctypes
import glob
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from ctypes import wintypes

from aiohttp import web, WSMsgType

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import fnaf1_debug_qa as qa  # noqa: E402

BP_UUID = "f1a50101-8b2d-4c31-9e10-112233440001"
WS_HOST = "127.0.0.1"
WS_PORT = 19139


# ── DESCUBRIMIENTO DE MUNDO ACTIVO Y CONTENTLOG ───────────────────────────────

def detect_fnaf1_world():
    """Encuentra el mundo local más reciente que tiene activo FNAF1_Oficina_BP."""
    appdata = os.environ.get("APPDATA", "")
    pattern = os.path.join(
        appdata, "Minecraft Bedrock", "Users", "*", "games", "com.mojang", "minecraftWorlds", "*"
    )
    candidates = []
    for wdir in glob.glob(pattern):
        if not os.path.isdir(wdir):
            continue
        bp_json = os.path.join(wdir, "world_behavior_packs.json")
        if not os.path.isfile(bp_json):
            continue
        try:
            raw = open(bp_json, "r", encoding="utf-8", errors="ignore").read()
            if BP_UUID not in raw.lower():
                continue
        except Exception:
            continue
        lvl_txt = os.path.join(wdir, "levelname.txt")
        wname = ""
        if os.path.isfile(lvl_txt):
            try:
                wname = open(lvl_txt, "r", encoding="utf-8", errors="ignore").read().strip()
            except Exception:
                pass
        lvl_dat = os.path.join(wdir, "level.dat")
        mtime = os.path.getmtime(lvl_dat) if os.path.isfile(lvl_dat) else os.path.getmtime(wdir)
        candidates.append({
            "world_id": os.path.basename(wdir),
            "world_name": wname,
            "path": wdir,
            "mtime": mtime,
        })
    if not candidates:
        return None
    candidates.sort(key=lambda c: c["mtime"], reverse=True)
    return candidates[0]


def get_log_cursor():
    lp = qa.get_latest_content_log()
    pos = os.path.getsize(lp) if (lp and os.path.isfile(lp)) else 0
    return lp, pos


def wait_for_log_pattern(pattern_re, start_log, start_pos, timeout=15.0, poll_s=0.08):
    """Espera a que aparezca una regex en ContentLog (actual o uno nuevo recién creado)."""
    rx = re.compile(pattern_re) if isinstance(pattern_re, str) else pattern_re
    cur_log = start_log
    cur_pos = start_pos
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        latest = qa.get_latest_content_log()
        if latest and latest != cur_log:
            cur_log = latest
            cur_pos = 0
        if cur_log and os.path.isfile(cur_log):
            sz = os.path.getsize(cur_log)
            if sz < cur_pos:
                cur_pos = 0
            if sz > cur_pos:
                with open(cur_log, "r", encoding="utf-8", errors="ignore") as f:
                    f.seek(cur_pos)
                    chunk = f.read()
                    cur_pos = f.tell()
                for ln in chunk.splitlines():
                    m = rx.search(ln)
                    if m:
                        return m, ln, cur_log, cur_pos
        time.sleep(poll_s)
    return None, None, cur_log, cur_pos


# ── WIN32 SENDINPUT (64-BIT SAFE) + VENTANA REAL DE MINECRAFT ─────────────────

user32 = ctypes.windll.user32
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
WM_CLOSE = 0x0010
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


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
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _anonymous_ = ("_u",)
    _fields_ = [
        ("type", wintypes.DWORD),
        ("_u", _INPUT_UNION),
    ]


def _get_process_image_name(pid):
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(512)
        size = wintypes.DWORD(len(buf))
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value)
        return ""
    finally:
        kernel32.CloseHandle(h)


def find_minecraft_window():
    """Localiza la ventana visible o minimizada de `Minecraft.Windows.exe` (jamás navegadores ni editores)."""
    found = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]

    @WNDENUMPROC
    def enum_cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        img = _get_process_image_name(pid.value).lower()
        if not img.startswith("minecraft"):
            return True
        iconic = bool(user32.IsIconic(hwnd))
        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return True
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        if not iconic and (w < 200 or h < 200):
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        found.append({
            "hwnd": int(hwnd),
            "pid": int(pid.value),
            "exe": img,
            "title": buf.value,
            "iconic": iconic,
            "bbox": (rect.left, rect.top, rect.right, rect.bottom),
        })
        return True

    user32.EnumWindows(enum_cb, 0)
    return found[0] if found else None


def has_interactive_desktop():
    """True si el proceso corre en el escritorio interactivo del usuario (donde funcionan foco/capturas)."""
    return bool(user32.GetForegroundWindow())


def is_minecraft_process_running():
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq Minecraft.Windows.exe", "/NH"],
            text=True, errors="ignore"
        )
        return "minecraft.windows.exe" in out.lower()
    except Exception:
        return False


class MinecraftWindowDriver:
    """Driver seguro de foco y teclado Unicode para Minecraft Bedrock en Windows."""

    def __init__(self):
        self.win = None

    def refresh(self):
        self.win = find_minecraft_window()
        return self.win

    def focus(self, timeout=2.5):
        win = self.refresh()
        if not win:
            raise RuntimeError("No se encontró la ventana activa de Minecraft.Windows.exe.")
        hwnd = win["hwnd"]
        if user32.GetForegroundWindow() == hwnd:
            return True

        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
            time.sleep(0.25)

        fg = user32.GetForegroundWindow()
        fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
        cur_tid = kernel32.GetCurrentThreadId()
        mc_tid = user32.GetWindowThreadProcessId(hwnd, None)

        attached_fg = False
        attached_mc = False
        try:
            if fg_tid and fg_tid != cur_tid:
                attached_fg = bool(user32.AttachThreadInput(cur_tid, fg_tid, True))
            if mc_tid and mc_tid != cur_tid:
                attached_mc = bool(user32.AttachThreadInput(cur_tid, mc_tid, True))
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            if attached_mc:
                user32.AttachThreadInput(cur_tid, mc_tid, False)
            if attached_fg:
                user32.AttachThreadInput(cur_tid, fg_tid, False)

        t0 = time.perf_counter()
        while time.perf_counter() - t0 < timeout:
            if user32.GetForegroundWindow() == hwnd:
                time.sleep(0.18)
                return True
            time.sleep(0.05)
        raise RuntimeError(
            "Windows no permitió enfocar Minecraft.Windows.exe; abortado para evitar escribir en otra ventana."
        )

    def assert_focused(self):
        if not self.win:
            raise RuntimeError("Minecraft no está enlazado.")
        fg = user32.GetForegroundWindow()
        if fg != self.win["hwnd"]:
            raise RuntimeError("Minecraft perdió el foco durante la secuencia — envío abortado por seguridad.")

    def _send_inputs(self, arr):
        self.assert_focused()
        n = user32.SendInput(len(arr), arr, ctypes.sizeof(INPUT))
        if n != len(arr):
            raise RuntimeError(f"SendInput solo aceptó {n}/{len(arr)} eventos (sizeof(INPUT)={ctypes.sizeof(INPUT)}).")

    def send_vk(self, vk, hold_s=0.045):
        scan = user32.MapVirtualKeyW(vk, 0)
        down = (INPUT * 1)()
        down[0].type = INPUT_KEYBOARD
        down[0].ki = KEYBDINPUT(wVk=0, wScan=scan, dwFlags=KEYEVENTF_SCANCODE, time=0, dwExtraInfo=0)
        up = (INPUT * 1)()
        up[0].type = INPUT_KEYBOARD
        up[0].ki = KEYBDINPUT(wVk=0, wScan=scan, dwFlags=KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0)
        self._send_inputs(down)
        time.sleep(hold_s)
        self._send_inputs(up)

    def send_unicode_text(self, text, char_delay=0.009):
        for ch in text:
            code = ord(ch)
            pair = (INPUT * 2)()
            pair[0].type = INPUT_KEYBOARD
            pair[0].ki = KEYBDINPUT(wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE, time=0, dwExtraInfo=0)
            pair[1].type = INPUT_KEYBOARD
            pair[1].ki = KEYBDINPUT(
                wVk=0, wScan=code, dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, time=0, dwExtraInfo=0
            )
            self._send_inputs(pair)
            if char_delay > 0:
                time.sleep(char_delay)

    def send_chat_command(self, cmd_line):
        """Abre el chat con `T`, escribe `/<comando>` con KEYEVENTF_UNICODE y presiona Enter."""
        cmd = cmd_line.strip()
        if not cmd.startswith("/"):
            cmd = "/" + cmd
        self.focus()
        self.send_vk(VK_T)
        time.sleep(0.28)
        self.send_unicode_text(cmd)
        time.sleep(0.08)
        self.send_vk(VK_RETURN)
        time.sleep(0.22)

    def ping_in_game(self, wait_s=1.4):
        """Envía `debug_ping` por chat y comprueba si llega `[FNAF1_QA] PONG` en ContentLog."""
        tok = uuid.uuid4().hex[:8]
        lp, pos = get_log_cursor()
        self.send_chat_command(f"scriptevent fnaf1:debug_ping {tok}")
        m, _, _, _ = wait_for_log_pattern(rf"\[FNAF1_QA\]\s+PONG.*token={tok}", lp, pos, timeout=wait_s)
        return m is not None

    def ensure_in_game_unpaused(self, allow_initial_reload=True):
        """
        Garantiza que Minecraft esté enfocado, dentro del mundo y SIN pausa:
          1) Prueba `debug_ping`.
          2) Si no responde, envía `ESC` (cierra menú de pausa/chat) y reintenta `debug_ping`.
          3) Si sigue sin responder y `allow_initial_reload=True`, envía `/reload` una vez por si el BP viejo no tenía `debug_ping`.
        """
        self.focus()
        if self.ping_in_game(wait_s=1.3):
            return True

        # Probable pantalla de pausa (pause_menu_on_focus_lost:1) o chat/formulario abierto -> 1 ESC
        for _ in range(2):
            self.focus()
            self.send_vk(VK_ESCAPE)
            time.sleep(0.65)
            if self.ping_in_game(wait_s=1.4):
                return True

        if allow_initial_reload:
            lp, pos = get_log_cursor()
            self.send_chat_command("reload")
            m, _, _, _ = wait_for_log_pattern(r"SoundInstance=(OK|NO)", lp, pos, timeout=10.0)
            if m:
                time.sleep(0.4)
                if self.ping_in_game(wait_s=1.6):
                    return True

        raise RuntimeError(
            "No se recibió [FNAF1_QA] PONG de Minecraft. Verifica que el juego esté dentro del mundo (no en el menú principal)."
        )


# ── PUENTE WEBSOCKET OFICIAL DE BEDROCK (/wsserver) ───────────────────────────

class BedrockWsBridge:
    """Servidor WebSocket local ligero (aiohttp) para ejecutar comandos en Bedrock sin tocar teclado."""

    def __init__(self, host=WS_HOST, port=WS_PORT):
        self.host = host
        self.port = port
        self.loop = None
        self.thread = None
        self._runner = None
        self._ws = None
        self._pending = {}
        self._connected_ev = threading.Event()
        self._ready_ev = threading.Event()

    def start(self):
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        if not self._ready_ev.wait(timeout=5.0):
            raise RuntimeError("No se pudo iniciar el servidor WebSocket local.")

    def _run_loop(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self._start_server())
        self._ready_ev.set()
        self.loop.run_forever()

    async def _start_server(self):
        app = web.Application()
        app.router.add_get("/", self._handle_ws)
        app.router.add_get("/api/status", self._handle_api_status)
        app.router.add_post("/api/cmd", self._handle_api_cmd)
        self._runner = web.AppRunner(app)
        await self._runner.setup()
        site = web.TCPSite(self._runner, self.host, self.port)
        await site.start()

    async def _handle_api_status(self, _request):
        return web.json_response({
            "connected": self.is_connected(),
            "ws_url": f"ws://{self.host}:{self.port}",
            "world": detect_fnaf1_world(),
            "latest_content_log": qa.get_latest_content_log(),
        })

    async def _handle_api_cmd(self, request):
        if not self.is_connected():
            return web.json_response(
                {"ok": False, "error": f"Minecraft no conectado. Ejecuta en chat: /wsserver ws://{self.host}:{self.port}"},
                status=503,
            )
        try:
            data = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "JSON inválido"}, status=400)
        cmd = str(data.get("command", "")).strip().lstrip("/")
        if not cmd:
            return web.json_response({"ok": False, "error": "Falta 'command'"}, status=400)
        timeout = float(data.get("timeout", 8.0))
        try:
            body = await self._send_cmd_async(cmd, timeout)
            return web.json_response({"ok": True, "command": cmd, "body": body})
        except Exception as e:
            return web.json_response({"ok": False, "command": cmd, "error": str(e)}, status=504)

    async def _handle_ws(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self._ws = ws
        self._connected_ev.set()
        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                    except Exception:
                        continue
                    hdr = data.get("header") or {}
                    req_id = hdr.get("requestId")
                    if req_id and req_id in self._pending:
                        fut = self._pending.pop(req_id)
                        if not fut.done():
                            fut.set_result(data.get("body") or {})
        finally:
            if self._ws is ws:
                self._ws = None
                self._connected_ev.clear()
        return ws

    def wait_connected(self, timeout=6.0):
        return self._connected_ev.wait(timeout=timeout)

    def is_connected(self):
        return self._ws is not None and not self._ws.closed

    def run_command(self, cmd_line, timeout=6.0):
        if not self.is_connected():
            raise RuntimeError("WebSocket de Bedrock no conectado.")
        cmd = cmd_line.strip().lstrip("/")
        fut_res = asyncio.run_coroutine_threadsafe(self._send_cmd_async(cmd, timeout), self.loop)
        return fut_res.result(timeout=timeout + 1.0)

    async def _send_cmd_async(self, cmd, timeout):
        req_id = str(uuid.uuid4())
        fut = self.loop.create_future()
        self._pending[req_id] = fut
        payload = {
            "header": {
                "version": 1,
                "requestId": req_id,
                "messagePurpose": "commandRequest",
                "messageType": "commandRequest",
            },
            "body": {
                "version": 1,
                "commandLine": cmd,
                "origin": {"type": "player"},
            },
        }
        await self._ws.send_str(json.dumps(payload))
        try:
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            self._pending.pop(req_id, None)

    def stop(self):
        if self.loop and self.loop.is_running():
            async def _shutdown():
                if self._ws and not self._ws.closed:
                    try:
                        await self._ws.close()
                    except Exception:
                        pass
                if self._runner:
                    await self._runner.cleanup()
                self.loop.stop()

            asyncio.run_coroutine_threadsafe(_shutdown(), self.loop)
            if self.thread:
                self.thread.join(timeout=3.0)


def try_connect_ws(driver, bridge):
    """Intenta enlazar Bedrock a nuestro servidor WebSocket local; devuelve True si conecta."""
    if bridge.is_connected():
        return True
    try:
        driver.send_chat_command(f"wsserver ws://{bridge.host}:{bridge.port}")
        return bridge.wait_connected(timeout=4.0)
    except Exception:
        return False


def exec_mc_command(cmd_line, driver, bridge=None):
    """Ejecuta un comando vía WebSocket si está conectado, o por chat Unicode seguro como respaldo."""
    if bridge and bridge.is_connected():
        try:
            body = bridge.run_command(cmd_line, timeout=6.0)
            return {"via": "ws", "body": body}
        except Exception:
            pass
    driver.send_chat_command(cmd_line)
    return {"via": "chat"}


# ── SINCRONIZACIÓN, RECARGAS (BP / BP+RP) Y RELANZAMIENTO AL MUNDO ────────────

def run_build_sync():
    print("[AUTO] Ejecutando tools/fnaf1_build_sync.py ...")
    res = subprocess.run(
        [sys.executable, os.path.join(SCRIPT_DIR, "fnaf1_build_sync.py")],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if res.stdout:
        print(res.stdout.strip())
    if res.returncode != 0:
        if res.stderr:
            print(res.stderr.strip(), file=sys.stderr)
        raise RuntimeError(f"fnaf1_build_sync.py falló con código {res.returncode}")


def launch_world_uri(world_id):
    uri = f"minecraft://?load={world_id}"
    print(f"[AUTO] Abriendo mundo directamente vía URI oficial: {uri}")
    os.startfile(uri)


def close_minecraft_cleanly(timeout=8.0):
    win = find_minecraft_window()
    if win:
        print(f"[AUTO] Cerrando Minecraft.Windows.exe (PID {win['pid']}) de forma ordenada...")
        user32.PostMessageW(win["hwnd"], WM_CLOSE, 0, 0)
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < timeout:
            if not is_minecraft_process_running():
                time.sleep(0.8)
                return True
            time.sleep(0.25)
    if is_minecraft_process_running():
        print("[AUTO] Proceso aún vivo -> terminando Minecraft.Windows.exe...")
        subprocess.run(["taskkill", "/IM", "Minecraft.Windows.exe", "/F"], capture_output=True)
        time.sleep(1.5)
    return True


def do_reload_bp(driver, bridge=None, sync=True):
    if sync:
        run_build_sync()
    driver.ensure_in_game_unpaused(allow_initial_reload=True)
    lp, pos = get_log_cursor()
    info = exec_mc_command("reload", driver, bridge)
    print(f"[AUTO] /reload enviado ({info['via']}); esperando reinicio de scripts...")
    m, ln, _, _ = wait_for_log_pattern(r"SoundInstance=(OK|NO)", lp, pos, timeout=15.0)
    if not m:
        raise RuntimeError("Timeout esperando confirmación de /reload en ContentLog.")
    print(f"[AUTO] BP recargado: {ln.strip()}")
    time.sleep(0.5)
    return m.group(1)


def do_reload_all(driver, bridge=None, sync=True):
    """Recarga BP + RP usando `/reload all` (sale y vuelve a entrar al mundo); respaldo con `minecraft://?load=`."""
    if sync:
        run_build_sync()
    driver.ensure_in_game_unpaused(allow_initial_reload=True)
    lp, pos = get_log_cursor()
    info = exec_mc_command("reload all", driver, bridge)
    print(f"[AUTO] /reload all enviado ({info['via']}); esperando recarga de RP + BP...")
    m, ln, _, _ = wait_for_log_pattern(r"SoundInstance=(OK|NO)", lp, pos, timeout=22.0)
    if not m:
        w = detect_fnaf1_world()
        if w:
            print("[AUTO] /reload all no reingresó aún -> activando respaldo minecraft://?load= ...")
            launch_world_uri(w["world_id"])
            m, ln, _, _ = wait_for_log_pattern(r"SoundInstance=(OK|NO)", lp, pos, timeout=30.0)
    if not m:
        raise RuntimeError("Timeout esperando recarga completa de RP+BP en ContentLog.")
    print(f"[AUTO] BP + RP recargados: {ln.strip()}")
    time.sleep(1.5)
    driver.ensure_in_game_unpaused(allow_initial_reload=False)
    return m.group(1)


def do_relaunch_world(driver, sync=True):
    """Cierra Minecraft, sincroniza packs (sin bloqueos de archivo) y reabre directo en el mundo."""
    w = detect_fnaf1_world()
    if not w:
        raise RuntimeError("No se encontró ningún mundo con FNAF1_Oficina_BP instalado.")
    close_minecraft_cleanly()
    if sync:
        run_build_sync()
    lp, pos = get_log_cursor()
    launch_world_uri(w["world_id"])
    print(f"[AUTO] Esperando arranque de '{w['world_name']}' ({w['world_id']})...")
    m, ln, _, _ = wait_for_log_pattern(r"SoundInstance=(OK|NO)", lp, pos, timeout=55.0)
    if not m:
        raise RuntimeError("Timeout esperando arranque del mundo tras minecraft://?load=.")
    print(f"[AUTO] Mundo cargado: {ln.strip()}")
    time.sleep(2.0)
    driver.ensure_in_game_unpaused(allow_initial_reload=False)
    return m.group(1)


# ── CLIENTE / DAEMON PERSISTENTE PARA /wsserver (FUNCIONA SIN ACCESO A ESCRITORIO) ─

def _http_json(method, path, payload=None, port=WS_PORT, timeout=12.0):
    import urllib.request
    import urllib.error
    url = f"http://{WS_HOST}:{port}{path}"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="ignore")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"ok": False, "error": raw}


def cmd_ws_server(args):
    bridge = BedrockWsBridge(host=WS_HOST, port=args.port)
    bridge.start()
    print(f"[WS-HUB] Escuchando en ws://{WS_HOST}:{args.port}", flush=True)
    print(f"[WS-HUB] En Minecraft escribe UNA sola vez: /wsserver ws://{WS_HOST}:{args.port}", flush=True)
    prev = False
    try:
        while True:
            cur = bridge.is_connected()
            if cur != prev:
                print(f"[WS-HUB] Minecraft {'CONECTADO' if cur else 'DESCONECTADO'}", flush=True)
                prev = cur
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        bridge.stop()
    return 0


def cmd_ws_status(args):
    try:
        code, data = _http_json("GET", "/api/status", port=args.port, timeout=3.0)
        print(json.dumps({"hub_running": True, "http": code, **data}, indent=2, ensure_ascii=False))
        return 0 if data.get("connected") else 2
    except Exception as e:
        print(json.dumps({"hub_running": False, "error": str(e)}, indent=2, ensure_ascii=False))
        return 1


def cmd_ws_cmd(args):
    code, data = _http_json("POST", "/api/cmd", {"command": args.command}, port=args.port, timeout=12.0)
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0 if code == 200 and data.get("ok") else 1


def cmd_ws_reload(args, full_all=False):
    if not args.no_sync:
        run_build_sync()
    lp, pos = get_log_cursor()
    cmd = "reload all" if full_all else "reload"
    code, data = _http_json("POST", "/api/cmd", {"command": cmd}, port=args.port, timeout=12.0)
    if code != 200 or not data.get("ok"):
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 1
    print(f"[WS-QA] /{cmd} enviado; esperando confirmación en ContentLog...")
    m, ln, _, _ = wait_for_log_pattern(r"SoundInstance=(OK|NO)", lp, pos, timeout=30.0 if full_all else 15.0)
    if not m:
        print("[WS-QA] Timeout esperando SoundInstance= en ContentLog.", file=sys.stderr)
        return 1
    print(f"[WS-QA] Recarga confirmada: {ln.strip()}")
    return 0


def cmd_ws_audio_qa(args):
    if args.reload == "bp":
        rc = cmd_ws_reload(args, full_all=False)
        if rc != 0:
            return rc
        time.sleep(0.4)
    os.makedirs(args.out, exist_ok=True)
    holder = {"rc": 1}

    def _watcher():
        holder["rc"] = qa.run_recording_session(
            args.out, max_seconds=25.0, wait_for_start=True, screenshot_every=0.0
        )

    t_watch = threading.Thread(target=_watcher, daemon=True)
    t_watch.start()
    time.sleep(0.45)

    code, data = _http_json(
        "POST", "/api/cmd", {"command": "execute as @p run scriptevent fnaf1:debug_audio"}, port=args.port, timeout=12.0
    )
    if code != 200 or not data.get("ok"):
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 1
    t_watch.join(timeout=65.0)
    return int(holder["rc"])


# ── COMANDOS CLI ──────────────────────────────────────────────────────────────

def cmd_status(_args):
    w = detect_fnaf1_world()
    win = find_minecraft_window()
    lp = qa.get_latest_content_log()
    tail = qa.read_filtered_log(lp, tail=10)
    si_line = next((ln for ln in reversed(qa.read_filtered_log(lp, tail=200)) if "SoundInstance=" in ln), None)
    hub_connected = False
    hub_running = False
    try:
        _, hdata = _http_json("GET", "/api/status", port=WS_PORT, timeout=1.0)
        hub_running = True
        hub_connected = bool(hdata.get("connected"))
    except Exception:
        pass
    data = {
        "sizeof_INPUT": ctypes.sizeof(INPUT),
        "interactive_desktop": has_interactive_desktop(),
        "ws_hub_running": hub_running,
        "ws_bedrock_connected": hub_connected,
        "minecraft_running": is_minecraft_process_running(),
        "minecraft_window": win,
        "fnaf1_world": w,
        "latest_content_log": lp,
        "last_sound_instance_log": si_line,
        "recent_log_tail": tail,
    }
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0


def _apply_reload_mode(mode, driver, bridge, sync):
    if mode == "bp":
        do_reload_bp(driver, bridge, sync=sync)
    elif mode == "all":
        do_reload_all(driver, bridge, sync=sync)
    elif mode == "relaunch":
        do_relaunch_world(driver, sync=sync)
    else:
        if sync:
            run_build_sync()
        driver.ensure_in_game_unpaused(allow_initial_reload=True)


def cmd_single(args):
    driver = MinecraftWindowDriver()
    driver.ensure_in_game_unpaused(allow_initial_reload=True)
    res = exec_mc_command(args.command, driver, None)
    print(json.dumps({"ok": True, "command": args.command, **res}, ensure_ascii=False))
    return 0


def cmd_reload(args, mode):
    driver = MinecraftWindowDriver()
    if mode == "bp":
        si = do_reload_bp(driver, None, sync=not args.no_sync)
    elif mode == "all":
        si = do_reload_all(driver, None, sync=not args.no_sync)
    else:
        si = do_relaunch_world(driver, sync=not args.no_sync)
    print(json.dumps({"ok": True, "mode": mode, "SoundInstance": si}, ensure_ascii=False))
    return 0


def cmd_run_audio_qa(args):
    driver = MinecraftWindowDriver()
    bridge = BedrockWsBridge()
    bridge.start()
    try:
        _apply_reload_mode(args.reload, driver, bridge, sync=not args.no_sync)
        ws_ok = try_connect_ws(driver, bridge)
        print(f"[AUTO] WebSocket /wsserver: {'CONECTADO' if ws_ok else 'respaldo por chat Unicode'}")

        # Lanzar watcher WASAPI + ContentLog en hilo de fondo y disparar `debug_audio` 0.35s después
        os.makedirs(args.out, exist_ok=True)
        holder = {"rc": 1}

        def _watcher():
            holder["rc"] = qa.run_recording_session(
                args.out, max_seconds=25.0, wait_for_start=True, screenshot_every=args.screenshots
            )

        t_watch = threading.Thread(target=_watcher, daemon=True)
        t_watch.start()
        time.sleep(0.45)

        driver.focus()
        exec_mc_command("execute as @p run scriptevent fnaf1:debug_audio", driver, bridge)
        t_watch.join(timeout=65.0)
        return int(holder["rc"])
    finally:
        bridge.stop()


def cmd_run_visual_qa(args):
    driver = MinecraftWindowDriver()
    bridge = BedrockWsBridge()
    bridge.start()
    try:
        _apply_reload_mode(args.reload, driver, bridge, sync=not args.no_sync)
        ws_ok = try_connect_ws(driver, bridge)
        print(f"[AUTO] WebSocket /wsserver: {'CONECTADO' if ws_ok else 'respaldo por chat Unicode'}")

        os.makedirs(args.out, exist_ok=True)
        scenes = [s.strip() for s in args.scenes.split(",") if s.strip()]
        results = []
        for idx, sc in enumerate(scenes):
            driver.focus()
            if sc.lower().startswith("cam:"):
                cam_arg = sc.split(":", 1)[1].strip()
                exec_mc_command(f"execute as @p run scriptevent fnaf1:debug_cam {cam_arg}", driver, bridge)
            else:
                exec_mc_command(f"execute as @p run scriptevent fnaf1:debug_escena {sc}", driver, bridge)
            time.sleep(args.settle)
            safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", sc)
            out_png = os.path.join(args.out, f"scene_{idx:02d}_{safe_name}.png")
            shot = qa.grab_minecraft_screenshot(out_png)
            results.append({"scene": sc, "screenshot": shot})
            print(f"[AUTO] Capturada escena '{sc}' -> {out_png}")

        rep = {
            "ws_connected": ws_ok,
            "scenes": results,
            "recent_log_tail": qa.read_filtered_log(qa.get_latest_content_log(), tail=20),
        }
        rep_path = os.path.join(args.out, "visual_report.json")
        with open(rep_path, "w", encoding="utf-8") as f:
            json.dump(rep, f, indent=2, ensure_ascii=False)
        print(f"[AUTO] Reporte visual guardado en: {rep_path}")
        return 0
    finally:
        bridge.stop()


def main():
    ap = argparse.ArgumentParser(description="Controlador QA 100% autónomo para mod-fnaf1 en Minecraft Bedrock")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Solo lectura: estado de Minecraft, mundo FNAF1 y último ContentLog")

    p_cmd = sub.add_parser("cmd", help="Envía un comando al mundo abierto (asegurando foco y sin pausa)")
    p_cmd.add_argument("command")

    for name, hlp in (
        ("reload-bp", "Sincroniza y recarga scripts BP con /reload"),
        ("reload-all", "Sincroniza y recarga BP + RP con /reload all (sale y reingresa)"),
        ("relaunch-world", "Cierra Minecraft, sincroniza y reabre directo en el mundo"),
    ):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("--no-sync", action="store_true")

    p_aud = sub.add_parser("run-audio-qa", help="Ciclo autónomo completo de QA de audio + capturas")
    p_aud.add_argument("--reload", choices=("none", "bp", "all", "relaunch"), default="none")
    p_aud.add_argument("--no-sync", action="store_true")
    p_aud.add_argument("--screenshots", type=float, default=3.5)
    p_aud.add_argument("--out", default=r"tools\debug_qa_out")

    p_vis = sub.add_parser("run-visual-qa", help="Recorre escenas/cámaras automáticamente y guarda capturas")
    p_vis.add_argument("--scenes", default="oficina_noche,luz_izq,cam:2b,cam:1a,cam:7,cam:off")
    p_vis.add_argument("--reload", choices=("none", "bp", "all", "relaunch"), default="none")
    p_vis.add_argument("--no-sync", action="store_true")
    p_vis.add_argument("--settle", type=float, default=1.35)
    p_vis.add_argument("--out", default=r"tools\debug_qa_visual")

    p_wss = sub.add_parser("ws-server", help="Inicia hub persistente /wsserver (funciona sin acceso a teclado/escritorio)")
    p_wss.add_argument("--port", type=int, default=WS_PORT)

    p_wst = sub.add_parser("ws-status", help="Consulta si el hub /wsserver está activo y conectado a Minecraft")
    p_wst.add_argument("--port", type=int, default=WS_PORT)

    p_wsc = sub.add_parser("ws-cmd", help="Envía un comando vía el hub /wsserver persistente")
    p_wsc.add_argument("command")
    p_wsc.add_argument("--port", type=int, default=WS_PORT)

    p_wsr = sub.add_parser("ws-reload-bp", help="Sincroniza y ejecuta /reload vía /wsserver persistente")
    p_wsr.add_argument("--no-sync", action="store_true")
    p_wsr.add_argument("--port", type=int, default=WS_PORT)

    p_wsra = sub.add_parser("ws-reload-all", help="Sincroniza y ejecuta /reload all (BP+RP) vía /wsserver persistente")
    p_wsra.add_argument("--no-sync", action="store_true")
    p_wsra.add_argument("--port", type=int, default=WS_PORT)

    p_wsa = sub.add_parser("ws-audio-qa", help="Corre prueba completa de audio WASAPI + ContentLog vía /wsserver")
    p_wsa.add_argument("--reload", choices=("none", "bp"), default="bp")
    p_wsa.add_argument("--no-sync", action="store_true")
    p_wsa.add_argument("--out", default=r"tools\debug_qa_out")
    p_wsa.add_argument("--port", type=int, default=WS_PORT)

    args = ap.parse_args()
    if args.cmd == "status":
        sys.exit(cmd_status(args))
    elif args.cmd == "cmd":
        sys.exit(cmd_single(args))
    elif args.cmd == "reload-bp":
        sys.exit(cmd_reload(args, "bp"))
    elif args.cmd == "reload-all":
        sys.exit(cmd_reload(args, "all"))
    elif args.cmd == "relaunch-world":
        sys.exit(cmd_reload(args, "relaunch"))
    elif args.cmd == "run-audio-qa":
        sys.exit(cmd_run_audio_qa(args))
    elif args.cmd == "run-visual-qa":
        sys.exit(cmd_run_visual_qa(args))
    elif args.cmd == "ws-server":
        sys.exit(cmd_ws_server(args))
    elif args.cmd == "ws-status":
        sys.exit(cmd_ws_status(args))
    elif args.cmd == "ws-cmd":
        sys.exit(cmd_ws_cmd(args))
    elif args.cmd == "ws-reload-bp":
        sys.exit(cmd_ws_reload(args, full_all=False))
    elif args.cmd == "ws-reload-all":
        sys.exit(cmd_ws_reload(args, full_all=True))
    elif args.cmd == "ws-audio-qa":
        sys.exit(cmd_ws_audio_qa(args))


if __name__ == "__main__":
    main()
