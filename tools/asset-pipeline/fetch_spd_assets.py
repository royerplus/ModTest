#!/usr/bin/env python3
"""Deterministic, idempotent sparse-checkout fetcher for upstream Shattered Pixel Dungeon v4.0.3.

Fetches pinned commit 0fbf411d7e785c4cd99e2459d5361e2c534d65f6 from
https://github.com/00-Evan/shattered-pixel-dungeon.git into .cache/spd-upstream
using `git sparse-checkout init --no-cone` with leading-slash patterns so only the
required assets, license, credits, and metadata sources are checked out locally.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

UPSTREAM_URL = "https://github.com/00-Evan/shattered-pixel-dungeon.git"
UPSTREAM_VERSION = "v4.0.3"
PINNED_COMMIT = "0fbf411d7e785c4cd99e2459d5361e2c534d65f6"
EXPECTED_LICENSE_SHA256 = (
    "d0495053051967ebe76fb1facd287d79d1ed800da1be75cf501a556bc39a0472"
)

SPARSE_PATTERNS: tuple[str, ...] = (
    "/LICENSE.txt",
    "/core/src/main/assets/",
    "/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/scenes/AboutScene.java",
    "/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/Assets.java",
    "/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/Chrome.java",
    "/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/sprites/",
    "/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/tiles/",
    "/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/messages/",
    "/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/levels/Terrain.java",
    "/core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/effects/FloatingText.java",
)

SENTINEL_FILES: tuple[str, ...] = (
    "LICENSE.txt",
    "core/src/main/assets/messages/scenes/scenes.properties",
    "core/src/main/assets/messages/scenes/scenes_es.properties",
    "core/src/main/assets/messages/scenes/scenes_pt.properties",
    "core/src/main/assets/messages/scenes/scenes_fr.properties",
    "core/src/main/assets/sounds/click.mp3",
    "core/src/main/assets/sounds/door_open.mp3",
    "core/src/main/assets/music/theme_1.ogg",
    "core/src/main/assets/music/sewers_1.ogg",
    "core/src/main/assets/environment/tiles_sewers.png",
    "core/src/main/assets/interfaces/chrome.png",
    "core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/scenes/AboutScene.java",
    "core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/Assets.java",
    "core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/Chrome.java",
    "core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/sprites/ItemSpriteSheet.java",
    "core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/tiles/DungeonTileSheet.java",
    "core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/messages/Messages.java",
    "core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/messages/Languages.java",
    "core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/levels/Terrain.java",
    "core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/effects/FloatingText.java",
)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _handle_remove_readonly(func, path, exc_info) -> None:
    """Clear read-only attribute on Windows (.git/objects/pack/*) before retrying unlink."""
    try:
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        func(path)
    except OSError:
        raise


def rmtree_force(path: Path, ignore_errors: bool = False) -> None:
    if not path.exists():
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(
            path,
            ignore_errors=ignore_errors,
            onexc=None if ignore_errors else _handle_remove_readonly,
        )
    else:
        shutil.rmtree(
            path,
            ignore_errors=ignore_errors,
            onerror=None if ignore_errors else _handle_remove_readonly,
        )


def run_git(
    args: list[str], cwd: Path, check: bool = True
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=check,
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_cache(cache_dir: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []

    if not (cache_dir / ".git").exists():
        return False, ["missing .git directory"]

    head_proc = run_git(["rev-parse", "HEAD"], cwd=cache_dir, check=False)
    if head_proc.returncode != 0:
        return False, [f"git rev-parse HEAD failed: {head_proc.stderr.strip()}"]

    head_sha = head_proc.stdout.strip()
    if head_sha != PINNED_COMMIT:
        errors.append(f"HEAD mismatch: got {head_sha!r}, expected {PINNED_COMMIT!r}")

    sparse_proc = run_git(["sparse-checkout", "list"], cwd=cache_dir, check=False)
    if sparse_proc.returncode != 0:
        errors.append(
            f"git sparse-checkout list failed: {sparse_proc.stderr.strip()}"
        )
    else:
        actual_patterns = tuple(
            line.strip() for line in sparse_proc.stdout.splitlines() if line.strip()
        )
        if actual_patterns != SPARSE_PATTERNS:
            errors.append(
                f"sparse-checkout pattern mismatch: got {len(actual_patterns)} patterns, "
                f"expected {len(SPARSE_PATTERNS)}"
            )

    status_proc = run_git(["status", "--porcelain"], cwd=cache_dir, check=False)
    if status_proc.returncode != 0:
        errors.append(f"git status failed: {status_proc.stderr.strip()}")
    elif status_proc.stdout.strip():
        errors.append("working tree inside cache is dirty")

    for rel in SENTINEL_FILES:
        target = cache_dir / rel
        if not target.is_file() or target.stat().st_size == 0:
            errors.append(f"missing or empty sentinel file: {rel}")

    license_path = cache_dir / "LICENSE.txt"
    if license_path.is_file():
        actual_sha = sha256_file(license_path)
        if actual_sha != EXPECTED_LICENSE_SHA256:
            errors.append(
                f"LICENSE.txt SHA-256 mismatch: got {actual_sha}, expected {EXPECTED_LICENSE_SHA256}"
            )

    return len(errors) == 0, errors


def fetch_fresh(cache_dir: Path) -> None:
    cache_dir.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = cache_dir.parent / f".{cache_dir.name}.staging.{os.getpid()}"
    if staging_dir.exists():
        rmtree_force(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)

    try:
        run_git(["init", "-q"], cwd=staging_dir)
        # Keep upstream LF line endings byte-identical across Windows/macOS/Linux
        run_git(["config", "core.autocrlf", "false"], cwd=staging_dir)
        run_git(["config", "core.eol", "lf"], cwd=staging_dir)
        run_git(["remote", "add", "origin", UPSTREAM_URL], cwd=staging_dir)
        run_git(["sparse-checkout", "init", "--no-cone"], cwd=staging_dir)
        run_git(["sparse-checkout", "set", *SPARSE_PATTERNS], cwd=staging_dir)
        run_git(
            [
                "fetch",
                "--depth",
                "1",
                "--filter=blob:none",
                "origin",
                PINNED_COMMIT,
            ],
            cwd=staging_dir,
        )
        run_git(["checkout", "--detach", "FETCH_HEAD"], cwd=staging_dir)

        ok, errors = verify_cache(staging_dir)
        if not ok:
            raise RuntimeError(
                "Freshly fetched SPD cache failed verification:\n  - "
                + "\n  - ".join(errors)
            )

        if cache_dir.exists():
            rmtree_force(cache_dir)
        staging_dir.rename(cache_dir)
    except Exception:
        if staging_dir.exists():
            rmtree_force(staging_dir, ignore_errors=True)
        raise


def count_checked_out_files(cache_dir: Path) -> int:
    total = 0
    for root, dirs, files in os.walk(cache_dir):
        if ".git" in dirs:
            dirs.remove(".git")
        total += len(files)
    return total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            f"Fetch upstream Shattered Pixel Dungeon {UPSTREAM_VERSION} "
            f"({PINNED_COMMIT}) via sparse-checkout."
        )
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force a clean re-fetch even if the cache is already valid.",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=repo_root() / ".cache" / "spd-upstream",
        help="Target cache directory (default: <repo>/.cache/spd-upstream).",
    )
    args = parser.parse_args(argv)
    cache_dir: Path = args.cache_dir.resolve()

    if not args.force:
        ok, reasons = verify_cache(cache_dir)
        if ok:
            file_count = count_checked_out_files(cache_dir)
            print(
                f"[fetch_spd_assets] Cache already verified at {PINNED_COMMIT} "
                f"({UPSTREAM_VERSION}, {file_count} files in {cache_dir}); skipping network fetch."
            )
            return 0
        if cache_dir.exists():
            print(
                "[fetch_spd_assets] Existing cache incomplete or mismatched ("
                + "; ".join(reasons)
                + "); refreshing...",
                file=sys.stderr,
            )

    print(
        f"[fetch_spd_assets] Fetching {UPSTREAM_URL} @ {PINNED_COMMIT} ({UPSTREAM_VERSION}) -> {cache_dir}"
    )
    try:
        fetch_fresh(cache_dir)
    except subprocess.CalledProcessError as exc:
        print(
            f"[fetch_spd_assets] Git command failed ({' '.join(exc.cmd)}):\n{exc.stderr}",
            file=sys.stderr,
        )
        return 1
    except Exception as exc:
        print(f"[fetch_spd_assets] Error: {exc}", file=sys.stderr)
        return 1

    ok, errors = verify_cache(cache_dir)
    if not ok:
        print(
            "[fetch_spd_assets] Post-fetch verification failed:\n  - "
            + "\n  - ".join(errors),
            file=sys.stderr,
        )
        return 1

    file_count = count_checked_out_files(cache_dir)
    print(
        f"[fetch_spd_assets] Verified SPD {UPSTREAM_VERSION} at {PINNED_COMMIT} "
        f"({file_count} files, {len(SENTINEL_FILES)} sentinels OK)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
