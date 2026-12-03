#!/usr/bin/env python3
"""Isolated Bedrock Dedicated Server (BDS 1.26.65.1+) Smoke Test Runner for ModTest.

NEVER mutates the source BDS installation directory (uses read-only directory junctions /
hardlinks into a fresh temporary sandbox, copies the REAL `packs/behavior_pack` and
`packs/resource_pack` with their real `manifest.json`, boots BDS, runs
`scriptevent spd:probe_smoke`, audits ALL stdout & ContentLog output for errors/warnings,
shuts BDS down cleanly, and deletes the temporary sandbox).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def default_bds_dir() -> Path:
    # Check env SPD_BDS_DIR first, then shared `../../compartido/bds_qa`, then legacy `../tools/bds_qa`
    env_dir = os.environ.get("SPD_BDS_DIR")
    if env_dir:
        return Path(env_dir)
    shared = repo_root().parents[1] / "compartido" / "bds_qa"
    if shared.exists():
        return shared
    return repo_root().parent / "tools" / "bds_qa"


def link_or_copy_readonly_dir(src: Path, dst: Path) -> None:
    if os.name == "nt":
        # Windows directory junction (no admin needed, zero disk duplication, never touches src)
        res = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(dst), str(src)],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            return
    shutil.copytree(src, dst)


def link_or_copy_file(src: Path, dst: Path) -> None:
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def prepare_sandbox(bds_src: Path, packs_dir: Path, sandbox: Path) -> tuple[Path, int]:
    exe_name = "bedrock_server.exe" if os.name == "nt" else "bedrock_server"
    src_exe = bds_src / exe_name
    if not src_exe.is_file():
        raise FileNotFoundError(f"BDS executable not found at {src_exe}")

    sandbox.mkdir(parents=True, exist_ok=True)
    link_or_copy_file(src_exe, sandbox / exe_name)

    # Link DLLs / shared libs / static read-only BDS folders (copy tiny config/ and allowlist/permissions)
    for item in bds_src.iterdir():
        name = item.name
        if name in (
            exe_name,
            "worlds",
            "logs",
            "behavior_packs",
            "resource_packs",
            "development_behavior_packs",
            "development_resource_packs",
            "development_skin_packs",
            "server.properties",
        ):
            continue
        if item.is_file() and name.lower().endswith((".dll", ".so", ".json", ".txt", ".wlist")):
            if name in ("allowlist.json", "permissions.json"):
                shutil.copy2(item, sandbox / name)
            else:
                link_or_copy_file(item, sandbox / name)
        elif item.is_dir() and name in ("definitions", "data", "world_templates"):
            link_or_copy_readonly_dir(item, sandbox / name)
        elif item.is_dir() and name == "config":
            shutil.copytree(item, sandbox / name)

    # Link Mojang built-in packs only (NEVER unrelated third-party packs!)
    (sandbox / "behavior_packs").mkdir(exist_ok=True)
    (sandbox / "resource_packs").mkdir(exist_ok=True)
    (sandbox / "development_behavior_packs").mkdir(exist_ok=True)
    (sandbox / "development_resource_packs").mkdir(exist_ok=True)
    builtin_prefixes = ("vanilla", "chemistry", "editor", "experimental", "server_")
    for pack_kind in ("behavior_packs", "resource_packs"):
        src_p = bds_src / pack_kind
        if src_p.is_dir():
            for child in src_p.iterdir():
                if child.is_dir() and child.name.startswith(builtin_prefixes):
                    link_or_copy_readonly_dir(child, sandbox / pack_kind / child.name)

    # Copy our REAL SPD Behavior Pack & Resource Pack into development_*_packs
    bp_src = packs_dir / "behavior_pack"
    rp_src = packs_dir / "resource_pack"
    shutil.copytree(bp_src, sandbox / "development_behavior_packs" / "spd_bp")
    shutil.copytree(rp_src, sandbox / "development_resource_packs" / "spd_rp")

    bp_manifest = json.loads((bp_src / "manifest.json").read_text(encoding="utf-8"))
    rp_manifest = json.loads((rp_src / "manifest.json").read_text(encoding="utf-8"))

    # Create fresh test world with our real BP + RP enabled and ZERO experiments
    world_dir = sandbox / "worlds" / "spd_smoke_world"
    world_dir.mkdir(parents=True, exist_ok=True)
    (world_dir / "world_behavior_packs.json").write_text(
        json.dumps([{"pack_id": bp_manifest["header"]["uuid"], "version": bp_manifest["header"]["version"]}], indent=2),
        encoding="utf-8",
    )
    (world_dir / "world_resource_packs.json").write_text(
        json.dumps([{"pack_id": rp_manifest["header"]["uuid"], "version": rp_manifest["header"]["version"]}], indent=2),
        encoding="utf-8",
    )

    # Pick an ephemeral high port so we never collide with anything
    port_v4 = 29132 + (os.getpid() % 1000)
    props = "\n".join(
        [
            "server-name=SPD_M1_Smoke",
            "gamemode=creative",
            "difficulty=peaceful",
            "allow-cheats=true",
            "max-players=2",
            "online-mode=false",
            f"server-port={port_v4}",
            f"server-portv6={port_v4 + 1}",
            "level-name=spd_smoke_world",
            "level-type=FLAT",
            "view-distance=6",
            "tick-distance=4",
            "content-log-file-enabled=true",
            "content-log-console-output-enabled=true",
            "content-log-level=info",
            "emit-server-telemetry=false",
            "enable-lan-visibility=false",
            "",
        ]
    )
    (sandbox / "server.properties").write_text(props, encoding="utf-8")
    return sandbox / exe_name, port_v4


def run_bds_smoke(bds_src: Path, packs_dir: Path, timeout_sec: int = 90) -> int:
    sandbox_parent = Path(tempfile.mkdtemp(prefix="spd_bds_smoke_"))
    sandbox = sandbox_parent / "bds"
    proc: subprocess.Popen[str] | None = None
    lines: list[str] = []
    boot_payload: dict[str, Any] | None = None
    smoke_payload: dict[str, Any] | None = None
    server_started = threading.Event()
    boot_seen = threading.Event()
    smoke_seen = threading.Event()

    try:
        exe_path, _port = prepare_sandbox(bds_src, packs_dir, sandbox)
        print(f"[bds_smoke] Launching isolated BDS from {sandbox}...")

        proc = subprocess.Popen(
            [str(exe_path)],
            cwd=str(sandbox),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )

        def reader() -> None:
            nonlocal boot_payload, smoke_payload
            assert proc is not None and proc.stdout is not None
            for raw in proc.stdout:
                line = raw.rstrip("\r\n")
                lines.append(line)
                if "Server started." in line:
                    server_started.set()
                m_boot = re.search(r"\[SPD_PROBE\]\[BOOT\]\s*(\{.*\})", line)
                if m_boot:
                    try:
                        boot_payload = json.loads(m_boot.group(1))
                    except json.JSONDecodeError:
                        pass
                    boot_seen.set()
                m_smoke = re.search(r"\[SPD_PROBE\]\[SMOKE_RESULT\]\s*(\{.*\})", line)
                if m_smoke:
                    try:
                        smoke_payload = json.loads(m_smoke.group(1))
                    except json.JSONDecodeError:
                        pass
                    smoke_seen.set()

        t = threading.Thread(target=reader, daemon=True)
        t.start()

        if not server_started.wait(timeout=min(45, timeout_sec)):
            print("[bds_smoke] FAIL: BDS did not emit 'Server started.' in time.")
            return 1

        # Wait for BOOT telemetry from scripts/main.js
        if not boot_seen.wait(timeout=15):
            assert proc.stdin is not None
            proc.stdin.write("stop\n")
            proc.stdin.flush()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
            t.join(timeout=3)
            print("[bds_smoke] FAIL: Did not receive [SPD_PROBE][BOOT] from scripts/main.js!")
            for l in lines:
                print("  BDS:", l)
            return 1

        print(f"[bds_smoke] BOOT telemetry: {json.dumps(boot_payload, ensure_ascii=False)}")

        # Trigger headless smoke test
        assert proc.stdin is not None
        proc.stdin.write("scriptevent spd:probe_smoke\n")
        proc.stdin.flush()

        if not smoke_seen.wait(timeout=30):
            print("[bds_smoke] FAIL: Did not receive [SPD_PROBE][SMOKE_RESULT]!")
            for l in lines[-40:]:
                print("  BDS:", l)
            return 1

        print(f"[bds_smoke] SMOKE result: {json.dumps(smoke_payload, ensure_ascii=False)}")

        # Clean graceful shutdown
        proc.stdin.write("stop\n")
        proc.stdin.flush()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        t.join(timeout=3)

        # Gather ContentLog files (both local sandbox logs and BDS stdout 'Writing log to:' path)
        content_log_lines: list[str] = []
        seen_log_paths: set[Path] = set()
        for ln in lines:
            m_log = re.search(r"Writing log to:\s*(.+\.txt)\s*$", ln)
            if m_log:
                p_log = Path(m_log.group(1).strip())
                # BDS may append `_1.txt` to the base name
                for cand in [p_log, p_log.with_name(p_log.stem + "_1" + p_log.suffix)]:
                    if cand.is_file() and cand not in seen_log_paths:
                        seen_log_paths.add(cand)
                        content_log_lines.extend(cand.read_text(encoding="utf-8", errors="replace").splitlines())
        logs_dir = sandbox / "logs"
        if logs_dir.is_dir():
            for lf in sorted(logs_dir.glob("ContentLog*.txt")):
                if lf not in seen_log_paths:
                    seen_log_paths.add(lf)
                    content_log_lines.extend(lf.read_text(encoding="utf-8", errors="replace").splitlines())

        # Audit all stdout + ContentLog lines for pack/script errors or warnings
        # Ignore benign BDS headless server startup info lines and our own [SPD_PROBE] console.warn lines
        error_lines: list[str] = []
        warning_lines: list[str] = []
        for src_name, src_lines in (("stdout", lines), ("ContentLog", content_log_lines)):
            for ln in src_lines:
                if "[SPD_PROBE]" in ln:
                    continue
                if re.search(r"\b(ERROR|Error|ScriptingError|ReferenceError|SyntaxError|TypeError)\b", ln):
                    if "ContentLog" in src_name or any(
                        tok in ln
                        for tok in (
                            "spd",
                            "Scripting",
                            "Blocks",
                            "Entity",
                            "Json",
                            "Manifest",
                            "Camera",
                            "Sound",
                            "Fog",
                            "Particle",
                            "Animation",
                            "Molang",
                            "ERROR",
                        )
                    ):
                        # Exclude benign BDS telemetry / network / missing optional vanilla files if unrelated
                        if "Failed to open curl" in ln or "Telemetry" in ln:
                            continue
                        error_lines.append(f"[{src_name}] {ln}")
                elif "ContentLog" in src_name and re.search(r"\bWARN(ING)?\b", ln, re.IGNORECASE):
                    if "spd" in ln.lower() or "behavior_packs" in ln.lower() or "resource_packs" in ln.lower():
                        warning_lines.append(f"[{src_name}] {ln}")

        quit_clean = any("Quit correctly" in ln for ln in lines)

        if warning_lines:
            print(f"[bds_smoke] {len(warning_lines)} SPD-related ContentLog warning(s):")
            for w in warning_lines[:30]:
                print(" ", w)
        if error_lines:
            print(f"[bds_smoke] FAIL: {len(error_lines)} error(s) detected in BDS logs:")
            for e in error_lines[:40]:
                print(" ", e)
            return 1
        if not smoke_payload or smoke_payload.get("ok") is not True:
            print(f"[bds_smoke] FAIL: SMOKE_RESULT was not ok: {smoke_payload}")
            return 1
        if not quit_clean:
            print("[bds_smoke] WARN: BDS exited without 'Quit correctly' line.")

        print(
            f"[bds_smoke] PASS — Real BDS verified: {smoke_payload['blocksOk']}/{smoke_payload['blocksTotal']} blocks, "
            f"{smoke_payload['entitiesOk']}/{smoke_payload['entitiesTotal']} entities, "
            f"{smoke_payload['soundDefsCount']} server sound defs ({smoke_payload['musicDefsCount']} music), "
            f"TextPrimitive={smoke_payload['textPrimitiveOk']}, 0 BDS errors, Quit={quit_clean}."
        )
        return 0
    finally:
        if proc is not None and proc.poll() is None:
            try:
                proc.kill()
                proc.wait(timeout=5)
            except OSError:
                pass
        # Clean up directory junctions safely before rmtree on Windows!
        if sandbox.exists():
            for j in [
                sandbox / "definitions",
                sandbox / "data",
                sandbox / "world_templates",
                *(list((sandbox / "behavior_packs").iterdir()) if (sandbox / "behavior_packs").exists() else []),
                *(list((sandbox / "resource_packs").iterdir()) if (sandbox / "resource_packs").exists() else []),
            ]:
                if j.exists():
                    try:
                        os.rmdir(j)  # removes junction without deleting target contents!
                    except OSError:
                        pass
        shutil.rmtree(sandbox_parent, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run isolated real BDS 1.26.65.1 smoke test for ModTest.")
    parser.add_argument("--bds-dir", type=Path, default=default_bds_dir())
    parser.add_argument("--packs-dir", type=Path, default=repo_root() / "packs")
    parser.add_argument("--timeout", type=int, default=90)
    args = parser.parse_args(argv)
    return run_bds_smoke(args.bds_dir.resolve(), args.packs_dir.resolve(), args.timeout)


if __name__ == "__main__":
    raise SystemExit(main())
