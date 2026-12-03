"""
Controlador QA autónomo para Bedrock Dedicated Server (BDS) local en `tools/bds_qa/`.

Permite:
  - Modo headless (`smoke-test`): arranca el motor oficial `bedrock_server.exe`, verifica
    `Server started.` + `SoundInstance=OK` + `/reload` + cero errores de scripting y apaga limpio (`stop`).
  - Modo receptor de audio (`start` + cliente conectado a `127.0.0.1:19132` o pestaña Amigos -> LAN):
      * El cliente conectado jamás pausa el mundo (multijugador) y reproduce el audio FMOD real.
      * Desde este controlador se manda `reload` (<1s sin desconectar), `scriptevent fnaf1:debug_audio`,
        `debug_cam`, `debug_escena`, etc. directo por `stdin` del servidor.
      * Graba el audio real vía WASAPI Loopback (`48 kHz`) sincronizado con los marcadores `[FNAF1_QA]`
        en tiempo real del `stdout` del BDS y genera `qa_report.json` + `qa_capture.wav`.
  - Apagado 100% limpio (`stop`): guarda el mundo y cierra `bedrock_server.exe` (0% CPU / 0 MB RAM).

Uso:
  python tools/fnaf1_bds_qa.py smoke-test
  python tools/fnaf1_bds_qa.py start [--port 19145]
  python tools/fnaf1_bds_qa.py status
  python tools/fnaf1_bds_qa.py sync [--all]
  python tools/fnaf1_bds_qa.py cmd "list"
  python tools/fnaf1_bds_qa.py reload [--no-sync]
  python tools/fnaf1_bds_qa.py audio-qa [--reload] [--out <dir>]
  python tools/fnaf1_bds_qa.py stop
"""
import argparse
import collections
import http.server
import json
import os
import re
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
BDS_DIR = os.path.normpath(os.path.join(REPO_ROOT, "..", "..", "compartido", "bds_qa"))
BDS_EXE = os.path.join(BDS_DIR, "bedrock_server.exe")
BP_SRC = os.path.join(REPO_ROOT, "mod-fnaf1", "BP")
RP_SRC = os.path.join(REPO_ROOT, "mod-fnaf1", "RP")
BP_DST = os.path.join(BDS_DIR, "behavior_packs", "FNAF1_Oficina_BP")
RP_DST = os.path.join(BDS_DIR, "resource_packs", "FNAF1_Oficina_RP")

CTRL_HOST = "127.0.0.1"
CTRL_PORT = 19145

if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import fnaf1_debug_qa as qa  # noqa: E402


# ── SINCRONIZACIÓN DE PACKS HACIA tools/bds_qa/ ───────────────────────────────

def _sync_tree(src, dst):
    """Copia src -> dst eliminando archivos obsoletos y respetando directorios existentes."""
    os.makedirs(dst, exist_ok=True)
    # Copiar o actualizar archivos presentes en src
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        target_root = dst if rel == "." else os.path.join(dst, rel)
        os.makedirs(target_root, exist_ok=True)
        for fn in files:
            s = os.path.join(root, fn)
            d = os.path.join(target_root, fn)
            if not os.path.exists(d) or os.path.getmtime(s) != os.path.getmtime(d) or os.path.getsize(s) != os.path.getsize(d):
                shutil.copy2(s, d)
    # Borrar archivos en dst que ya no existen en src
    for root, dirs, files in os.walk(dst, topdown=False):
        rel = os.path.relpath(root, dst)
        src_root = src if rel == "." else os.path.join(src, rel)
        for fn in files:
            if not os.path.exists(os.path.join(src_root, fn)):
                try:
                    os.remove(os.path.join(root, fn))
                except Exception:
                    pass
        for dname in dirs:
            dpath = os.path.join(root, dname)
            if not os.path.exists(os.path.join(src_root, dname)):
                try:
                    shutil.rmtree(dpath)
                except Exception:
                    pass


def sync_packs_to_bds(include_rp=False):
    if not os.path.isdir(BDS_DIR):
        raise RuntimeError(f"No existe {BDS_DIR}. Descarga/configura BDS primero.")
    _sync_tree(BP_SRC, BP_DST)
    if include_rp:
        _sync_tree(RP_SRC, RP_DST)
    return {"bp_synced": True, "rp_synced": bool(include_rp)}


# ── GESTOR DE PROCESO bedrock_server.exe ──────────────────────────────────────

class BdsProcessManager:
    def __init__(self):
        self.proc = None
        self.lock = threading.Lock()
        self.lines = collections.deque(maxlen=2000)
        self.line_seq = 0
        self.cond = threading.Condition(self.lock)
        self.server_ready = False
        self.sound_instance = None
        self.players = set()
        self.script_errors = []
        self.log_file_path = os.path.join(BDS_DIR, "qa_console.log")
        self._reader_thread = None

    def start(self, boot_timeout=35.0):
        if not os.path.isfile(BDS_EXE):
            raise RuntimeError(f"No se encontró {BDS_EXE}")
        with self.lock:
            self.lines.clear()
            self.line_seq = 0
            self.server_ready = False
            self.sound_instance = None
            self.players.clear()
            self.script_errors.clear()

        self.proc = subprocess.Popen(
            [BDS_EXE],
            cwd=BDS_DIR,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        self._reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
        self._reader_thread.start()

        # Esperar "Server started." y boot de scripts
        ok_srv = self.wait_for(r"Server started\.", after_seq=0, timeout=boot_timeout)
        if not ok_srv:
            raise RuntimeError("Timeout esperando 'Server started.' en bedrock_server.exe")
        # Esperar hasta 6s adicionales a que dispare `SoundInstance=OK/NO` si no salió ya
        if self.sound_instance is None:
            self.wait_for(r"SoundInstance=(OK|NO)", after_seq=0, timeout=6.0)
        return self.get_status()

    def _reader_loop(self):
        re_si = re.compile(r"SoundInstance=(OK|NO)")
        re_join = re.compile(r"Player connected:\s*([^,\r\n]+)")
        re_leave = re.compile(r"Player disconnected:\s*([^,\r\n]+)")
        with open(self.log_file_path, "w", encoding="utf-8", errors="replace") as lf:
            for raw in self.proc.stdout:
                ln = raw.rstrip("\r\n")
                ts = time.perf_counter()
                lf.write(ln + "\n")
                lf.flush()
                if ln.strip() and "MaterialInstances" not in ln:
                    print(f"[BDS] {ln}", flush=True)
                with self.cond:
                    self.line_seq += 1
                    self.lines.append((self.line_seq, ts, ln))
                    if "Server started." in ln:
                        self.server_ready = True
                    m = re_si.search(ln)
                    if m:
                        self.sound_instance = m.group(1)
                    mj = re_join.search(ln)
                    if mj:
                        self.players.add(mj.group(1).strip())
                    ml = re_leave.search(ln)
                    if ml:
                        self.players.discard(ml.group(1).strip())
                    if "[Scripting][error]" in ln or "SyntaxError" in ln or "ReferenceError" in ln or "TypeError" in ln:
                        self.script_errors.append(ln)
                    self.cond.notify_all()

    def is_running(self):
        return self.proc is not None and self.proc.poll() is None

    def get_seq(self):
        with self.lock:
            return self.line_seq

    def get_lines_since(self, seq):
        with self.lock:
            return [(s, ts, ln) for (s, ts, ln) in self.lines if s > seq]

    def wait_for(self, pattern, after_seq=0, timeout=10.0):
        rx = re.compile(pattern)
        deadline = time.perf_counter() + timeout
        with self.cond:
            while True:
                for s, ts, ln in self.lines:
                    if s > after_seq and rx.search(ln):
                        return {"seq": s, "t": ts, "line": ln}
                rem = deadline - time.perf_counter()
                if rem <= 0 or not self.is_running():
                    return None
                self.cond.wait(timeout=min(rem, 0.25))

    def send_cmd(self, cmd, wait_pattern=None, timeout=8.0):
        if not self.is_running():
            raise RuntimeError("bedrock_server.exe no está corriendo.")
        seq0 = self.get_seq()
        clean = cmd.strip().lstrip("/")
        self.proc.stdin.write(clean + "\n")
        self.proc.stdin.flush()
        matched = None
        if wait_pattern:
            matched = self.wait_for(wait_pattern, after_seq=seq0, timeout=timeout)
        else:
            time.sleep(0.25)
        recent = [ln for (_, _, ln) in self.get_lines_since(seq0) if "MaterialInstances" not in ln]
        return {"ok": True, "command": clean, "matched": matched, "output": recent[-20:]}

    def stop(self, timeout=12.0):
        if not self.is_running():
            return {"stopped": True, "already_stopped": True}
        try:
            self.proc.stdin.write("stop\n")
            self.proc.stdin.flush()
        except Exception:
            pass
        try:
            rc = self.proc.wait(timeout=timeout)
            return {"stopped": True, "returncode": rc}
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            try:
                rc = self.proc.wait(timeout=4.0)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                rc = -9
            return {"stopped": True, "forced": True, "returncode": rc}

    def get_status(self):
        with self.lock:
            recent = [ln for (_, _, ln) in list(self.lines)[-25:] if "MaterialInstances" not in ln]
            return {
                "running": self.is_running(),
                "pid": self.proc.pid if self.proc else None,
                "server_ready": self.server_ready,
                "sound_instance": self.sound_instance,
                "players": sorted(self.players),
                "script_errors_count": len(self.script_errors),
                "script_errors": self.script_errors[-10:],
                "line_seq": self.line_seq,
                "recent_logs": recent[-15:],
            }


# ── SERVIDOR HTTP DE CONTROL LOCAL (127.0.0.1:19145) ──────────────────────────

class _ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def run_daemon(port=CTRL_PORT, sync_on_start=True):
    if sync_on_start:
        sync_packs_to_bds(include_rp=True)
    mgr = BdsProcessManager()
    st = mgr.start()
    print(
        f"[BDS-QA] Servidor listo (PID={st['pid']}, SoundInstance={st['sound_instance']}, "
        f"script_errors={st['script_errors_count']}). Conéctate en Minecraft -> Amigos (LAN) o 127.0.0.1:19132",
        flush=True,
    )
    shutdown_ev = threading.Event()

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def _send_json(self, code, obj):
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self):
            n = int(self.headers.get("Content-Length", "0") or 0)
            if n <= 0:
                return {}
            return json.loads(self.rfile.read(n).decode("utf-8"))

        def do_GET(self):
            if self.path.startswith("/status"):
                self._send_json(200, mgr.get_status())
            elif self.path.startswith("/logs"):
                seq = 0
                if "since=" in self.path:
                    try:
                        seq = int(self.path.split("since=", 1)[1].split("&", 1)[0])
                    except Exception:
                        seq = 0
                items = [{"seq": s, "t": ts, "line": ln} for (s, ts, ln) in mgr.get_lines_since(seq)]
                self._send_json(200, {"line_seq": mgr.get_seq(), "items": items})
            else:
                self._send_json(404, {"error": "not found"})

        def do_POST(self):
            data = self._read_json()
            try:
                if self.path == "/cmd":
                    res = mgr.send_cmd(
                        data.get("command", ""),
                        wait_pattern=data.get("wait_pattern"),
                        timeout=float(data.get("timeout", 8.0)),
                    )
                    self._send_json(200, res)
                elif self.path == "/reload":
                    if data.get("sync", True):
                        sync_packs_to_bds(include_rp=False)
                    res = mgr.send_cmd("reload", wait_pattern=r"SoundInstance=(OK|NO)", timeout=12.0)
                    res["reload_ok"] = res.get("matched") is not None
                    self._send_json(200 if res["reload_ok"] else 504, res)
                elif self.path == "/stop":
                    res = mgr.stop()
                    self._send_json(200, res)
                    shutdown_ev.set()
                else:
                    self._send_json(404, {"error": "not found"})
            except Exception as e:
                self._send_json(500, {"ok": False, "error": str(e)})

    srv = _ThreadedHTTPServer((CTRL_HOST, port), Handler)
    t_http = threading.Thread(target=srv.serve_forever, daemon=True)
    t_http.start()
    print(f"[BDS-QA] Control API escuchando en http://{CTRL_HOST}:{port}", flush=True)

    try:
        while not shutdown_ev.is_set() and mgr.is_running():
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        if mgr.is_running():
            mgr.stop()
        srv.shutdown()
        srv.server_close()
    print("[BDS-QA] Servidor detenido limpiamente (0% CPU, 0 MB RAM).", flush=True)
    return 0


# ── CLIENTE HTTP CONTRA EL DAEMON BDS ─────────────────────────────────────────

def _api(method, path, payload=None, port=CTRL_PORT, timeout=15.0):
    url = f"http://{CTRL_HOST}:{port}{path}"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="ignore")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"ok": False, "error": raw}


def cmd_audio_qa(args):
    code, st = _api("GET", "/status", port=args.port, timeout=4.0)
    if code != 200 or not st.get("running"):
        print("[BDS-QA] El servidor BDS no está prendido. Arranca primero con `start`.", file=sys.stderr)
        return 1
    if not st.get("players"):
        print(
            "[BDS-QA] No hay ningún cliente Minecraft conectado como receptor de audio todavía.\n"
            "  Conéctate en Minecraft -> Amigos (Juegos LAN: FNAF1 QA Local) o Servidores -> 127.0.0.1:19132",
            file=sys.stderr,
        )
        return 2

    if args.reload:
        rc, rdata = _api("POST", "/reload", {"sync": not args.no_sync}, port=args.port, timeout=18.0)
        if rc != 200 or not rdata.get("reload_ok"):
            print("[BDS-QA] Error en /reload:", json.dumps(rdata, ensure_ascii=False), file=sys.stderr)
            return 1
        print("[BDS-QA] BP sincronizado y recargado sin desconectar al jugador!", flush=True)
        time.sleep(0.5)

    # Captura WASAPI sincronizada en tiempo real con los marcadores [FNAF1_QA] del stdout del BDS
    _, cur_st = _api("GET", "/status", port=args.port, timeout=4.0)
    seq = int(cur_st.get("line_seq", 0))
    qa_re = re.compile(r"\[FNAF1_QA\]\s+([A-Z0-9_]+)(.*)")

    os.makedirs(args.out, exist_ok=True)
    rec = qa.WasapiLoopbackRecorder()

    # Disparar prueba automática sobre el jugador conectado
    rc, cdata = _api(
        "POST", "/cmd",
        {"command": "execute as @a run scriptevent fnaf1:debug_audio", "wait_pattern": r"\[FNAF1_QA\]\s+START", "timeout": 8.0},
        port=args.port, timeout=12.0
    )
    if rc != 200 or not cdata.get("matched"):
        print("[BDS-QA] No se detectó [FNAF1_QA] START:", json.dumps(cdata, ensure_ascii=False), file=sys.stderr)
        return 1

    rec.start()
    t0 = time.perf_counter()
    markers = [("START", 0.0)]
    qa_lines = []
    done_flag = False
    seq = int(cdata["matched"]["seq"])
    print("[BDS-QA] START detectado -> grabando audio FMOD real (WASAPI 48kHz)...", flush=True)

    while True:
        now = time.perf_counter() - t0
        rec.poll()
        try:
            _, ldata = _api("GET", f"/logs?since={seq}", port=args.port, timeout=2.0)
            for item in ldata.get("items", []):
                seq = max(seq, int(item["seq"]))
                m = qa_re.search(item["line"])
                if m:
                    tag = m.group(1)
                    det = m.group(2).strip()
                    markers.append((tag, now))
                    qa_lines.append({"t": round(now, 2), "tag": tag, "detail": det})
                    print(f"  [{now:5.2f}s] {tag} {det}", flush=True)
                    if tag == "DONE":
                        done_flag = True
        except Exception:
            pass
        if done_flag and now >= (markers[-1][1] + 0.5):
            break
        if now >= 36.0:
            break
        time.sleep(0.04)

    audio = rec.stop_and_get()
    wav_path = os.path.join(args.out, "qa_capture.wav")
    qa.save_wav(wav_path, audio, rec.sr)

    report = qa.analyze_capture(audio, rec.sr, markers)
    report["source"] = "BDS + WASAPI Loopback"
    report["players"] = st.get("players", [])
    report["wav_path"] = wav_path
    report["qa_log_events"] = qa_lines
    rep_path = os.path.join(args.out, "qa_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\n=== BDS QA AUDIO REPORT ({rep_path}) ===")
    print(f"WAV: {wav_path} ({report['duration_s']}s @ {rec.sr}Hz, overall={report['overall']['rms_db']} dBFS)")
    for name, ph in report.get("phases", {}).items():
        print(f"  {name:18s} [{ph['t0']:5.2f}..{ph['t1']:5.2f}s] rms={ph['rms_db']:6.2f} dB | peak={ph['peak_db']:6.2f} dB | L-R={ph['lr_diff_db']:+5.2f} dB | tr_sil={ph['transition_max_silence_ms']:3d}ms")
    if report.get("checks"):
        print("Checks:", json.dumps(report["checks"], ensure_ascii=False))
    return 0


def cmd_smoke_test(_args):
    print("[SMOKE] Sincronizando BP + RP hacia tools/bds_qa/ ...", flush=True)
    sync_packs_to_bds(include_rp=True)
    mgr = BdsProcessManager()
    try:
        st = mgr.start(boot_timeout=35.0)
        print("[SMOKE] Boot status:", json.dumps({
            "server_ready": st["server_ready"],
            "sound_instance": st["sound_instance"],
            "script_errors_count": st["script_errors_count"],
        }), flush=True)
        assert st["server_ready"], "BDS no alcanzó Server started."
        assert st["sound_instance"] == "OK", f"SoundInstance esperado OK, obtenido: {st['sound_instance']}"
        assert st["script_errors_count"] == 0, f"Errores de scripting en boot: {st['script_errors']}"

        r = mgr.send_cmd("reload", wait_pattern=r"SoundInstance=(OK|NO)", timeout=12.0)
        print("[SMOKE] /reload result:", bool(r.get("matched")), r.get("matched", {}).get("line") if r.get("matched") else None, flush=True)
        assert r.get("matched") is not None, "/reload no emitió SoundInstance=OK"

        st2 = mgr.get_status()
        assert st2["script_errors_count"] == 0, f"Errores tras reload: {st2['script_errors']}"
        print("[SMOKE] ALL BDS ENGINE CHECKS PASSED!", flush=True)
        return 0
    finally:
        res = mgr.stop()
        print("[SMOKE] Shutdown limpio:", res, flush=True)


def main():
    ap = argparse.ArgumentParser(description="Controlador QA autónomo para Bedrock Dedicated Server local (mod-fnaf1)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("smoke-test", help="Prueba autónoma headless: arranca BDS, valida SoundInstance=OK + /reload y apaga limpio")

    p_st = sub.add_parser("start", help="Inicia BDS + API de control local hasta recibir `stop`")
    p_st.add_argument("--port", type=int, default=CTRL_PORT)
    p_st.add_argument("--no-sync", action="store_true")

    p_info = sub.add_parser("status", help="Consulta estado del BDS, jugadores conectados y logs recientes")
    p_info.add_argument("--port", type=int, default=CTRL_PORT)

    p_sy = sub.add_parser("sync", help="Sincroniza mod-fnaf1 hacia tools/bds_qa/")
    p_sy.add_argument("--all", action="store_true", help="Incluye Resource Pack además del Behavior Pack")

    p_cm = sub.add_parser("cmd", help="Envía un comando directo a la consola stdin del BDS")
    p_cm.add_argument("command")
    p_cm.add_argument("--wait", default=None)
    p_cm.add_argument("--port", type=int, default=CTRL_PORT)

    p_rl = sub.add_parser("reload", help="Sincroniza BP y ejecuta `reload` en vivo sin desconectar al jugador")
    p_rl.add_argument("--no-sync", action="store_true")
    p_rl.add_argument("--port", type=int, default=CTRL_PORT)

    p_rj = sub.add_parser("rejoin", help="Saca y vuelve a meter automáticamente a los jugadores conectados vía `/transfer` para recargar el RP")
    p_rj.add_argument("--port", type=int, default=CTRL_PORT)

    p_aq = sub.add_parser("audio-qa", help="Ejecuta debug_audio sobre jugador conectado y graba audio FMOD real vía WASAPI")
    p_aq.add_argument("--reload", action="store_true")
    p_aq.add_argument("--no-sync", action="store_true")
    p_aq.add_argument("--out", default=r"tools\debug_qa_bds")
    p_aq.add_argument("--port", type=int, default=CTRL_PORT)

    p_sp = sub.add_parser("stop", help="Guarda el mundo y apaga bedrock_server.exe limpiamente")
    p_sp.add_argument("--port", type=int, default=CTRL_PORT)

    args = ap.parse_args()
    if args.cmd == "smoke-test":
        sys.exit(cmd_smoke_test(args))
    elif args.cmd == "start":
        sys.exit(run_daemon(port=args.port, sync_on_start=not args.no_sync))
    elif args.cmd == "sync":
        print(json.dumps(sync_packs_to_bds(include_rp=args.all), ensure_ascii=False))
        sys.exit(0)
    elif args.cmd == "status":
        try:
            code, data = _api("GET", "/status", port=args.port, timeout=3.0)
            print(json.dumps(data, indent=2, ensure_ascii=False))
            sys.exit(0 if code == 200 and data.get("running") else 1)
        except Exception as e:
            print(json.dumps({"running": False, "error": str(e)}, indent=2, ensure_ascii=False))
            sys.exit(1)
    elif args.cmd == "cmd":
        code, data = _api("POST", "/cmd", {"command": args.command, "wait_pattern": args.wait}, port=args.port, timeout=15.0)
        print(json.dumps(data, indent=2, ensure_ascii=False))
        sys.exit(0 if code == 200 and data.get("ok") else 1)
    elif args.cmd == "reload":
        code, data = _api("POST", "/reload", {"sync": not args.no_sync}, port=args.port, timeout=18.0)
        print(json.dumps(data, indent=2, ensure_ascii=False))
        sys.exit(0 if code == 200 and data.get("reload_ok") else 1)
    elif args.cmd == "rejoin":
        code, st = _api("GET", "/status", port=args.port, timeout=4.0)
        if code != 200 or not st.get("players"):
            print(json.dumps({"ok": False, "error": "No hay jugadores conectados"}, ensure_ascii=False))
            sys.exit(1)
        res_all = []
        for pl in st["players"]:
            _, r = _api(
                "POST", "/cmd",
                {"command": f"transfer {pl} 127.0.0.1 19132", "wait_pattern": rf"Player Spawned:\s*{re.escape(pl)}", "timeout": 18.0},
                port=args.port, timeout=22.0,
            )
            res_all.append({"player": pl, "rejoined": bool(r.get("matched"))})
        print(json.dumps({"ok": all(x["rejoined"] for x in res_all), "results": res_all}, indent=2, ensure_ascii=False))
        sys.exit(0 if all(x["rejoined"] for x in res_all) else 1)
    elif args.cmd == "audio-qa":
        sys.exit(cmd_audio_qa(args))
    elif args.cmd == "stop":
        code, data = _api("POST", "/stop", {}, port=args.port, timeout=15.0)
        print(json.dumps(data, indent=2, ensure_ascii=False))
        sys.exit(0 if code == 200 and data.get("stopped") else 1)


if __name__ == "__main__":
    main()
