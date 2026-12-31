"""Inspect the actual delivery file, independently of HTML storyboard QA."""

import json
from pathlib import Path
import re
import subprocess

from .qa import check_audio


def inspect_video(path):
    path = Path(path).resolve(strict=True)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
         "-of", "json", str(path)], check=True, text=True, capture_output=True)
    streams = json.loads(probe.stdout)["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    issues = []
    report = {"path": str(path), "issues": issues, "frames": 0, "blank_ranges": []}
    if audio is None:
        issues.append("缺少音轨")
    else:
        report["audio"] = check_audio(path)
        issues.extend(report["audio"]["issues"])
    if not video:
        issues.append("缺少视频轨")
    else:
        if audio and all(s.get("duration") not in (None, "N/A") for s in (video, audio)):
            delta = abs(float(video["duration"]) - float(audio["duration"]))
            report["duration_gap_s"] = round(delta, 4)
            if delta > 0.15:
                issues.append("音视频时长相差超过 150 ms")
        scan_frames(path, report)
    report["ok"] = not issues
    return report


def scan_frames(path, report):
    # Decode every frame. showinfo provides actual presentation times even for VFR.
    command = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror", "-i", str(path),
               "-map", "0:v:0", "-vf", "scale=160:90,format=gray,showinfo=checksum=1",
               "-f", "null", "-"]
    pattern = re.compile(r"pts_time:\s*(\S+).*stdev:\[\s*([0-9.]+)")
    ranges = report["blank_ranges"]
    current = None
    with subprocess.Popen(command, stderr=subprocess.PIPE, text=True, errors="replace") as proc:
        for line in proc.stderr:
            match = pattern.search(line)
            if not match:
                continue
            report["frames"] += 1
            if float(match[2]) > 2:
                current = None
                continue
            t = float(match[1])
            if current is None:
                current = {"first_s": t, "last_s": t, "frames": 0}
                ranges.append(current)
            current["last_s"] = t
            current["frames"] += 1
        if proc.wait() or not report["frames"]:
            report["issues"].append("视频解码失败或未获取帧统计")
    if ranges:
        report["issues"].append(f"发现 {len(ranges)} 段疑似纯色画面，需人工复核")
