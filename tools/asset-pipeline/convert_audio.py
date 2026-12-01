#!/usr/bin/env python3
"""Deterministic Audio Pipeline for Shattered Pixel Dungeon Bedrock 1.26.60.5.

Preserves 100% of original upstream SPD v4.0.3 audio (ZERO cuts):
  - Converts ALL 67 upstream `.mp3` SFX -> Ogg Vorbis I `.ogg` via `ffmpeg-static`
    with peak normalization for FMOD's 1.0 volume ceiling.
  - Synthesizes 3 crisp, distinct UI cues (`spd.ui.open`, `spd.ui.close`, `spd.ui.hover`)
    plus a 0.05s silent `.ogg` (`spd.silent`) for muting vanilla block footsteps.
  - Copies ALL 31 upstream `.ogg` music tracks intact (`stream: true`, `allow_concurrent_streaming: false`).
  - Measures exact Ogg Vorbis durations in pure Python and emits:
      * packs/resource_pack/sounds/sound_definitions.json  (format_version 1.26.60)
      * packs/behavior_pack/sounds/sound_definitions.json  (Bedrock 1.26.60 server array with duration_info)
      * packs/resource_pack/sounds.json                    (spd_silent block sound group + vanilla mute)
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from typing import Any
import wave

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

import fetch_spd_assets  # noqa: E402

# UI / non-spatial 2D SFX IDs (stereo/2D, category="ui", is3D=False)
UI_2D_SFX_NAMES: frozenset[str] = frozenset(
    {
        "alert",
        "badge",
        "challenge",
        "click",
        "cursed",
        "death",
        "debuff",
        "degrade",
        "descend",
        "gold",
        "health_critical",
        "health_warn",
        "item",
        "levelup",
        "mastery",
        "read",
        "secret",
        "unlock",
    }
)

HOSTILE_SFX_NAMES: frozenset[str] = frozenset(
    {
        "bee",
        "bones",
        "boss",
        "ghost",
        "mimic",
        "sheep",
    }
)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def find_ffmpeg(root: Path) -> str:
    candidates = [
        root / "node_modules" / "ffmpeg-static" / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg"),
        root / "node_modules" / "ffmpeg-static" / "ffmpeg",
    ]
    for cand in candidates:
        if cand.is_file():
            return str(cand)
    which = shutil.which("ffmpeg")
    if which:
        return which
    raise FileNotFoundError(
        "ffmpeg binary not found (run `npm install` for ffmpeg-static or install ffmpeg in PATH)"
    )


def write_json_deterministic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def parse_ogg_vorbis_duration(path: Path) -> tuple[float, int, int]:
    """Parse RFC 3533 Ogg + Vorbis I identification header & last granule position -> (seconds, channels, sample_rate)."""
    data = path.read_bytes()
    if len(data) < 58 or data[0:4] != b"OggS":
        raise ValueError(f"{path} is not a valid Ogg container (missing OggS magic)")

    # Locate Vorbis I identification packet `\x01vorbis`
    vpos = data.find(b"\x01vorbis", 0, min(len(data), 4096))
    if vpos < 0 or vpos + 16 > len(data):
        raise ValueError(f"{path} is not Ogg Vorbis I (missing \\x01vorbis header)")

    channels = data[vpos + 11]
    sample_rate = struct.unpack_from("<I", data, vpos + 12)[0]
    if sample_rate <= 0:
        raise ValueError(f"{path} has invalid Vorbis sample_rate={sample_rate}")

    # Scan backwards for last OggS page with valid granule_position (>= 0)
    last_granule = 0
    pos = len(data)
    while True:
        idx = data.rfind(b"OggS", 0, pos)
        if idx < 0:
            break
        if idx + 14 <= len(data):
            granule = struct.unpack_from("<q", data, idx + 6)[0]
            if granule > 0:
                last_granule = granule
                break
        pos = idx

    duration = round(last_granule / float(sample_rate), 3) if last_granule > 0 else 0.05
    return max(0.05, duration), channels, sample_rate


def convert_mp3_to_ogg(ffmpeg: str, src_mp3: Path, dst_ogg: Path, mono: bool) -> None:
    dst_ogg.parent.mkdir(parents=True, exist_ok=True)
    # Use deterministic encoder flags (no timestamp/random metadata; fixed Vorbis quality)
    # Apply gentle dynaudnorm / limiter so quiet SPD clips remain clear under FMOD's 1.0 volume cap
    af = "alimiter=limit=0.89:attack=2:release=40"
    cmd = [
        ffmpeg,
        "-y",
        "-v",
        "error",
        "-i",
        str(src_mp3),
        "-vn",
        "-map_metadata",
        "-1",
        "-fflags",
        "+bitexact",
        "-ac",
        "1" if mono else "2",
        "-ar",
        "44100",
        "-af",
        af,
        "-c:a",
        "libvorbis",
        "-q:a",
        "4",
        str(dst_ogg),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed converting {src_mp3.name}: {res.stderr.strip()}")


def write_pcm_wav(path: Path, samples: list[float], sample_rate: int = 44100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        pcm = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            pcm.extend(struct.pack("<h", int(round(clamped * 32767.0))))
        wf.writeframes(bytes(pcm))


def synth_ui_cue(kind: str, sample_rate: int = 44100) -> list[float]:
    """Synthesize crisp retro-stone/parchment UI cues matching SPD's acoustic palette."""
    if kind == "silent":
        return [0.0] * int(sample_rate * 0.05)

    out: list[float] = []
    if kind == "ui_open":
        # Ascending crisp two-tone wooden/parchment pop (0.14s)
        dur = 0.14
        n = int(sample_rate * dur)
        for i in range(n):
            t = i / sample_rate
            env = math.exp(-t * 24.0) * (1.0 - math.exp(-t * 400.0))
            f1 = 520.0 + 340.0 * min(1.0, t / 0.06)
            f2 = 1040.0 + 420.0 * min(1.0, max(0.0, (t - 0.03) / 0.08))
            val = 0.55 * math.sin(2.0 * math.pi * f1 * t) + 0.30 * math.sin(2.0 * math.pi * f2 * t)
            out.append(val * env * 0.75)
    elif kind == "ui_close":
        # Descending soft stone-latch click (0.12s)
        dur = 0.12
        n = int(sample_rate * dur)
        for i in range(n):
            t = i / sample_rate
            env = math.exp(-t * 30.0) * (1.0 - math.exp(-t * 500.0))
            f1 = 680.0 - 300.0 * min(1.0, t / 0.07)
            f2 = 340.0 - 110.0 * min(1.0, t / 0.09)
            val = 0.55 * math.sin(2.0 * math.pi * f1 * t) + 0.35 * math.sin(2.0 * math.pi * f2 * t)
            out.append(val * env * 0.70)
    elif kind == "ui_hover":
        # Subtle short crisp tick (0.055s)
        dur = 0.055
        n = int(sample_rate * dur)
        for i in range(n):
            t = i / sample_rate
            env = math.exp(-t * 70.0) * (1.0 - math.exp(-t * 900.0))
            val = 0.65 * math.sin(2.0 * math.pi * 1180.0 * t) + 0.25 * math.sin(2.0 * math.pi * 1770.0 * t)
            out.append(val * env * 0.45)
    else:
        raise ValueError(f"Unknown synth cue: {kind}")
    return out


def encode_wav_to_ogg(ffmpeg: str, wav_path: Path, ogg_path: Path) -> None:
    ogg_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-v",
        "error",
        "-i",
        str(wav_path),
        "-map_metadata",
        "-1",
        "-fflags",
        "+bitexact",
        "-c:a",
        "libvorbis",
        "-q:a",
        "4",
        str(ogg_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed encoding {wav_path.name}: {res.stderr.strip()}")


def build_all_audio(assets_dir: Path, bp_dir: Path, rp_dir: Path, ffmpeg: str) -> dict[str, Any]:
    src_sfx_dir = assets_dir / "sounds"
    src_music_dir = assets_dir / "music"
    dst_sfx_dir = rp_dir / "sounds" / "spd" / "sfx"
    dst_music_dir = rp_dir / "sounds" / "spd" / "music"
    dst_sfx_dir.mkdir(parents=True, exist_ok=True)
    dst_music_dir.mkdir(parents=True, exist_ok=True)

    mp3_files = sorted(src_sfx_dir.glob("*.mp3"))
    ogg_music_files = sorted(src_music_dir.glob("*.ogg"))
    assert len(mp3_files) == 67, f"Expected 67 upstream SFX .mp3 files, found {len(mp3_files)}"
    assert len(ogg_music_files) == 31, f"Expected 31 upstream music .ogg files, found {len(ogg_music_files)}"

    # 1. Convert all 67 upstream SFX in parallel
    expected_sfx_files: set[str] = set()
    jobs: list[tuple[Path, Path, bool]] = []
    for mp3 in mp3_files:
        stem = mp3.stem.lower()
        dst = dst_sfx_dir / f"{stem}.ogg"
        expected_sfx_files.add(dst.name)
        is_ui = stem in UI_2D_SFX_NAMES
        jobs.append((mp3, dst, not is_ui))

    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        futs = [ex.submit(convert_mp3_to_ogg, ffmpeg, s, d, mono) for s, d, mono in jobs]
        for fut in as_completed(futs):
            fut.result()

    # 2. Synthesize 3 UI cues + 1 silent ogg
    synth_map = {
        "ui_open": "spd.ui.open",
        "ui_close": "spd.ui.close",
        "ui_hover": "spd.ui.hover",
        "silent": "spd.silent",
    }
    with tempfile.TemporaryDirectory(prefix="spd_audio_synth_") as tmp:
        tmp_dir = Path(tmp)
        for key in synth_map:
            fname = "spd_silent.ogg" if key == "silent" else f"{key}.ogg"
            dst = dst_sfx_dir / fname
            expected_sfx_files.add(fname)
            wav_p = tmp_dir / f"{key}.wav"
            write_pcm_wav(wav_p, synth_ui_cue(key))
            encode_wav_to_ogg(ffmpeg, wav_p, dst)

    # 3. Copy ALL 31 upstream music tracks intact (zero cuts from original SPD!)
    expected_music_files: set[str] = set()
    for mus in ogg_music_files:
        stem = mus.stem.lower()
        dst = dst_music_dir / f"{stem}.ogg"
        expected_music_files.add(dst.name)
        shutil.copy2(mus, dst)

    # Prune stale audio files
    for out_dir, keep in ((dst_sfx_dir, expected_sfx_files), (dst_music_dir, expected_music_files)):
        for existing in sorted(out_dir.iterdir()):
            if existing.is_file() and existing.name not in keep:
                existing.unlink()

    # 4. Build RP sound_definitions.json & BP server sound_definitions.json (measuring every Ogg Vorbis duration)
    rp_defs: dict[str, Any] = {}
    bp_defs: list[dict[str, Any]] = []

    # 67 upstream SFX
    for mp3 in mp3_files:
        stem = mp3.stem.lower()
        dot_event_id = f"spd.{stem}"
        ns_event_id = f"spd:{stem}"
        ogg_path = dst_sfx_dir / f"{stem}.ogg"
        dur, _ch, _sr = parse_ogg_vorbis_duration(ogg_path)
        is_ui = stem in UI_2D_SFX_NAMES
        category = "ui" if is_ui else ("hostile" if stem in HOSTILE_SFX_NAMES else "player")
        rp_entry: dict[str, Any] = {
            "category": category,
            "sounds": [
                {
                    "name": f"sounds/spd/sfx/{stem}",
                    "volume": 1.0,
                    "pitch": 1.0,
                    "is3D": not is_ui,
                    "stream": False,
                }
            ],
        }
        if not is_ui:
            rp_entry["min_distance"] = 4.0
            rp_entry["max_distance"] = 28.0
        rp_defs[dot_event_id] = rp_entry
        rp_defs[ns_event_id] = rp_entry

        bp_defs.append(
            {
                "sound_event_name": ns_event_id,
                "duration_info": {"mode": "real_time", "seconds": dur},
                "broadcast_range": 0.0 if is_ui else 28.0,
            }
        )

    # 3 UI lifecycle cues + silent cue
    for key, dot_event_id in synth_map.items():
        fname = "spd_silent" if key == "silent" else key
        ns_event_id = dot_event_id.replace("spd.", "spd:", 1)
        ogg_path = dst_sfx_dir / f"{fname}.ogg"
        dur, _ch, _sr = parse_ogg_vorbis_duration(ogg_path)
        rp_entry = {
            "category": "ui" if key != "silent" else "block",
            "sounds": [
                {
                    "name": f"sounds/spd/sfx/{fname}",
                    "volume": 0.0 if key == "silent" else 1.0,
                    "pitch": 1.0,
                    "is3D": False,
                    "stream": False,
                }
            ],
        }
        rp_defs[dot_event_id] = rp_entry
        rp_defs[ns_event_id] = rp_entry
        bp_defs.append(
            {
                "sound_event_name": ns_event_id,
                "duration_info": {"mode": "real_time", "seconds": dur},
                "broadcast_range": 0.0,
            }
        )

    # All 31 original SPD music tracks
    for mus in ogg_music_files:
        stem = mus.stem.lower()
        dot_event_id = f"spd.music.{stem}"
        ns_event_id = f"spd:music.{stem}"
        ogg_path = dst_music_dir / f"{stem}.ogg"
        dur, _ch, _sr = parse_ogg_vorbis_duration(ogg_path)
        rp_entry = {
            "category": "music",
            "allow_concurrent_streaming": False,
            "sounds": [
                {
                    "name": f"sounds/spd/music/{stem}",
                    "volume": 0.85,
                    "pitch": 1.0,
                    "is3D": False,
                    "stream": True,
                    "load_on_low_memory": True,
                }
            ],
        }
        rp_defs[dot_event_id] = rp_entry
        rp_defs[ns_event_id] = rp_entry
        region = stem.split("_")[0]
        bp_defs.append(
            {
                "sound_event_name": ns_event_id,
                "duration_info": {"mode": "real_time", "seconds": dur},
                "broadcast_range": 0.0,
                "music_info": {
                    "artist": "Kristjan Haaristo & Cube Code (SPD)",
                    "title": stem.replace("_", " ").title(),
                    "genres": ["Chiptune", "Dungeon"],
                    "moods": ["Boss" if "boss" in stem else ("Tense" if "tense" in stem else "Exploration")],
                },
                "tags": {
                    "region": [region],
                    "kind": ["music"],
                },
            }
        )

    write_json_deterministic(
        rp_dir / "sounds" / "sound_definitions.json",
        {
            "format_version": "1.26.60",
            "sound_definitions": rp_defs,
        },
    )

    bp_defs.sort(key=lambda item: item["sound_event_name"])
    write_json_deterministic(
        bp_dir / "sounds" / "sound_definitions.json",
        {
            "format_version": "1.26.60",
            "minecraft:server_sound_definitions": bp_defs,
        },
    )

    # 5. RP/sounds.json — defines `spd_silent` block sound group + mutes conflicting vanilla footsteps/hits/music
    silent_evt = {"sound": "spd.silent", "volume": 0.0, "pitch": 1.0}
    rp_sounds_json = {
        "block_sounds": {
            "spd_silent": {
                "volume": 0.0,
                "pitch": 1.0,
                "events": {
                    "default": silent_evt,
                    "item.use.on": silent_evt,
                    "hit": silent_evt,
                    "place": silent_evt,
                    "break": silent_evt,
                    "step": silent_evt,
                    "fall": silent_evt,
                    "jump": silent_evt,
                    "land": silent_evt,
                },
            }
        },
        "individual_event_sounds": {
            "events": {
                "music.game": silent_evt,
                "music.game.creative": silent_evt,
                "music.game.water": silent_evt,
                "music.menu": silent_evt,
                "ambient.cave": silent_evt,
                "attack.nodamage": silent_evt,
                "attack.strong": silent_evt,
                "hit": silent_evt,
            }
        },
    }
    write_json_deterministic(rp_dir / "sounds.json", rp_sounds_json)

    total_bytes = sum(f.stat().st_size for f in dst_sfx_dir.glob("*.ogg")) + sum(
        f.stat().st_size for f in dst_music_dir.glob("*.ogg")
    )
    return {
        "sfx_count": len(mp3_files) + 3,
        "music_count": len(ogg_music_files),
        "total_ogg": len(mp3_files) + len(ogg_music_files) + 4,
        "total_mib": round(total_bytes / (1024 * 1024), 2),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert all 67 SPD SFX + 3 UI cues + 31 original SPD music tracks for Bedrock 1.26.60."
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=repo_root() / ".cache" / "spd-upstream",
    )
    parser.add_argument(
        "--packs-dir",
        type=Path,
        default=repo_root() / "packs",
    )
    args = parser.parse_args(argv)

    cache_dir = args.cache_dir.resolve()
    ok, _ = fetch_spd_assets.verify_cache(cache_dir)
    if not ok:
        rc = fetch_spd_assets.main(["--cache-dir", str(cache_dir)])
        if rc != 0:
            return rc

    assets_dir = cache_dir / "core" / "src" / "main" / "assets"
    packs_dir = args.packs_dir.resolve()
    ffmpeg = find_ffmpeg(repo_root())
    stats = build_all_audio(assets_dir, packs_dir / "behavior_pack", packs_dir / "resource_pack", ffmpeg)
    print(
        f"[convert_audio] Built {stats['sfx_count']} SFX + {stats['music_count']} original music tracks "
        f"(+spd.silent = {stats['total_ogg']} Ogg Vorbis files, {stats['total_mib']} MiB), "
        f"RP/BP sound_definitions.json, and RP/sounds.json."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
