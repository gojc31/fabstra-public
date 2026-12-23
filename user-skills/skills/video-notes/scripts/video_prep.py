#!/usr/bin/env python3
"""Local ffmpeg/ffprobe helper for the video-notes skill.

Subcommands:
  probe      Inspect duration, resolution, fps, audio, and size (JSON).
  frames     Extract full-resolution PNG frames at specific timestamps.
  keyframes  Extract evenly spaced PNG frames for motion QA or text-only review.
  shrink     Transcode an oversized recording to a compact MP4 with audio intact.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _find_tool(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(
        f"{name} not found on PATH. Install Gyan.FFmpeg or pass a smaller clip directly."
    )


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
        creationflags=CREATE_NO_WINDOW,
    )


def _parse_ts(token: str) -> float:
    token = token.strip()
    if not token:
        raise ValueError("Empty timestamp")
    parts = token.split(":")
    if len(parts) == 1:
        return float(parts[0])
    if len(parts) == 2:
        return int(parts[0]) * 60.0 + float(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600.0 + int(parts[1]) * 60.0 + float(parts[2])
    raise ValueError(f"Unsupported timestamp format: {token!r}")


def _fmt_ts(seconds: float) -> str:
    total = max(0.0, seconds)
    mins = int(total // 60)
    secs = total - mins * 60
    return f"{mins:02d}m{secs:05.2f}s".replace(".", "_")


def cmd_probe(args: argparse.Namespace) -> int:
    src = Path(args.video)
    if not src.is_file():
        print(json.dumps({"error": f"File not found: {src}"}))
        return 2
    ffprobe = _find_tool("ffprobe")
    proc = _run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration,size,format_name:stream=codec_type,codec_name,width,height,r_frame_rate,channels,sample_rate",
            "-of",
            "json",
            str(src),
        ]
    )
    if proc.returncode != 0:
        print(json.dumps({"error": proc.stderr.strip() or "ffprobe failed"}))
        return proc.returncode
    raw = json.loads(proc.stdout)
    fmt = raw.get("format", {})
    streams = raw.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    size_bytes = int(fmt.get("size") or src.stat().st_size)
    duration = float(fmt["duration"]) if fmt.get("duration") else None
    fps = None
    if v_stream and v_stream.get("r_frame_rate") and "/" in v_stream["r_frame_rate"]:
        num, den = v_stream["r_frame_rate"].split("/", 1)
        if float(den) > 0:
            fps = round(float(num) / float(den), 2)
    out = {
        "path": str(src.resolve()),
        "size_mb": round(size_bytes / (1024 * 1024), 2),
        "duration_sec": round(duration, 2) if duration is not None else None,
        "format": fmt.get("format_name"),
        "video": (
            {
                "codec": v_stream.get("codec_name"),
                "width": v_stream.get("width"),
                "height": v_stream.get("height"),
                "fps": fps,
            }
            if v_stream
            else None
        ),
        "audio": (
            {
                "codec": a_stream.get("codec_name"),
                "channels": a_stream.get("channels"),
                "sample_rate": a_stream.get("sample_rate"),
            }
            if a_stream
            else None
        ),
        "recommend_shrink": size_bytes > 20 * 1024 * 1024,
    }
    print(json.dumps(out, indent=2))
    return 0


def cmd_frames(args: argparse.Namespace) -> int:
    src = Path(args.video)
    if not src.is_file():
        print(json.dumps({"error": f"File not found: {src}"}))
        return 2
    ffmpeg = _find_tool("ffmpeg")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamps = [_parse_ts(t) for t in args.at.split(",") if t.strip()]
    if not timestamps:
        print(json.dumps({"error": "No valid timestamps provided in --at"}))
        return 2
    saved: list[dict[str, object]] = []
    for idx, ts in enumerate(timestamps, start=1):
        out_path = out_dir / f"frame_{idx:02d}_{_fmt_ts(ts)}.png"
        proc = _run(
            [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                f"{ts:.3f}",
                "-i",
                str(src),
                "-frames:v",
                "1",
                str(out_path),
            ]
        )
        if proc.returncode != 0 or not out_path.is_file():
            saved.append(
                {
                    "timestamp_sec": ts,
                    "path": None,
                    "error": proc.stderr.strip() or "No frame decoded (past EOF?)",
                }
            )
        else:
            saved.append({"timestamp_sec": ts, "path": str(out_path.resolve())})
    print(json.dumps({"frames": saved}, indent=2))
    return 0


def cmd_keyframes(args: argparse.Namespace) -> int:
    src = Path(args.video)
    if not src.is_file():
        print(json.dumps({"error": f"File not found: {src}"}))
        return 2
    if args.interval <= 0:
        print(json.dumps({"error": "--interval must be > 0"}))
        return 2
    ffmpeg = _find_tool("ffmpeg")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pattern = str(out_dir / "kf_%03d.png")
    vf = f"fps=1/{args.interval}"
    if args.max_width:
        vf += f",scale='min({args.max_width},iw)':-2"
    proc = _run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(src),
            "-vf",
            vf,
            "-vframes",
            str(args.max_frames),
            pattern,
        ]
    )
    if proc.returncode != 0:
        print(json.dumps({"error": proc.stderr.strip() or "ffmpeg keyframes failed"}))
        return proc.returncode
    files = sorted(str(p.resolve()) for p in out_dir.glob("kf_*.png"))
    print(json.dumps({"count": len(files), "interval_sec": args.interval, "frames": files}, indent=2))
    return 0


def cmd_shrink(args: argparse.Namespace) -> int:
    src = Path(args.video)
    if not src.is_file():
        print(json.dumps({"error": f"File not found: {src}"}))
        return 2
    ffmpeg = _find_tool("ffmpeg")
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    vf = f"scale=-2:'min({args.height},ih)'"
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(src),
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        str(args.crf),
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "96k",
        "-movflags",
        "+faststart",
        str(out_path),
    ]
    proc = _run(cmd)
    if proc.returncode != 0:
        print(json.dumps({"error": proc.stderr.strip() or "ffmpeg shrink failed"}))
        return proc.returncode
    out_mb = round(out_path.stat().st_size / (1024 * 1024), 2)
    in_mb = round(src.stat().st_size / (1024 * 1024), 2)
    print(
        json.dumps(
            {
                "in_mb": in_mb,
                "out_mb": out_mb,
                "out": str(out_path.resolve()),
            },
            indent=2,
        )
    )
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Local video helper for video-notes skill")
    sub = parser.add_subparsers(dest="command", required=True)

    p_probe = sub.add_parser("probe", help="Inspect video metadata")
    p_probe.add_argument("video")
    p_probe.set_defaults(func=cmd_probe)

    p_frames = sub.add_parser("frames", help="Extract PNG frames at timestamps")
    p_frames.add_argument("video")
    p_frames.add_argument("--at", required=True, help="Comma-separated timestamps, e.g. 00:08,00:24")
    p_frames.add_argument("--out-dir", required=True)
    p_frames.set_defaults(func=cmd_frames)

    p_kf = sub.add_parser("keyframes", help="Extract evenly spaced keyframes")
    p_kf.add_argument("video")
    p_kf.add_argument("--interval", type=float, default=3.0)
    p_kf.add_argument("--max-frames", type=int, default=24)
    p_kf.add_argument("--max-width", type=int, default=1280)
    p_kf.add_argument("--out-dir", required=True)
    p_kf.set_defaults(func=cmd_keyframes)

    p_shrink = sub.add_parser("shrink", help="Shrink oversized recording to compact MP4")
    p_shrink.add_argument("video")
    p_shrink.add_argument("--out", required=True)
    p_shrink.add_argument("--height", type=int, default=720)
    p_shrink.add_argument("--crf", type=int, default=26)
    p_shrink.set_defaults(func=cmd_shrink)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
