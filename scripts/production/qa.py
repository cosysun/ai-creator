"""Pre-render QA: storyboard sheet, loudness, subtitle safe zone, lint/typecheck."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from .audio import measure_loudness, read_wav, tone_wav, master
from .chrome import screenshot
from .config import validate
from .cover import write_cover, validate_cover
from .html_render import write_scene
from .layout import subtitle_in_safe_zone
from .sfx import write_library

ROOT = Path(__file__).resolve().parents[2]


def storyboard(config, out_dir, frames=10):
    spec = config["layout"]
    scenes = config["scenes"]
    out_dir = Path(out_dir)
    html_dir = out_dir / "html"
    png_dir = out_dir / "frames"
    html_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    count = max(8, min(12, int(frames)))
    chosen = []
    if len(scenes) >= count:
        step = len(scenes) / count
        chosen = [scenes[min(len(scenes) - 1, int(i * step))] for i in range(count)]
    else:
        chosen = list(scenes)
        while len(chosen) < count:
            chosen.append(scenes[len(chosen) % len(scenes)])
    paths = []
    for i, scene in enumerate(chosen, 1):
        html_path = write_scene(config, scene, scene.get("index") or i, html_dir / f"{i:02d}.html")
        png = screenshot(html_path, png_dir / f"{i:02d}.png", spec["width"], spec["height"])
        paths.append(png)
    overview = out_dir / "overview.png"
    cols = 4
    rows = (len(paths) + cols - 1) // cols
    listing = out_dir / "frames.txt"
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in paths), encoding="utf-8")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(listing),
            "-vf",
            f"scale=320:-1,tile={cols}x{rows}",
            str(overview),
        ],
        check=True,
    )
    return {"overview": str(overview), "frames": [str(p) for p in paths], "count": len(paths)}


def check_subtitles(config):
    spec = config["layout"]
    issues = []
    box = dict(spec["subtitle"])
    if not subtitle_in_safe_zone(box, spec):
        issues.append("字幕锚点超出安全区")
    for scene in config["scenes"]:
        caption = scene.get("caption") or ""
        if caption.endswith(("，", "。", ",", ".")):
            issues.append(f"{scene['id']} 字幕未去掉句末标点")
    return issues


def check_audio(path):
    stats = measure_loudness(path)
    samples, _ = read_wav(path)
    peak = float(abs(samples).max()) if len(samples) else 0
    issues = []
    if peak >= 0.999 or stats["input_tp"] > -0.1:
        issues.append("音频削波或 true-peak 过高")
    if stats["input_i"] > -12 or stats["input_i"] < -18:
        issues.append(f"响度偏离目标：{stats['input_i']} LUFS")
    return {"stats": stats, "peak": peak, "issues": issues}


def run_lint():
    proc = subprocess.run(
        [sys.executable, "-m", "compileall", "-q", str(ROOT / "scripts"), str(ROOT / "tests")],
        capture_output=True,
        text=True,
    )
    issues = []
    if proc.returncode:
        issues.append("Python compileall 失败")
    motion = ROOT / "motion"
    tsc = motion / "node_modules" / ".bin" / "tsc"
    if tsc.exists():
        chk = subprocess.run([str(tsc), "--noEmit"], cwd=motion, capture_output=True, text=True)
        if chk.returncode:
            issues.append("motion TypeScript 检查失败")
    return issues


def run(config_path, out_dir, cover_path=None):
    config = validate(json.loads(Path(config_path).read_text(encoding="utf-8")))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_library(out_dir / "sfx")
    speech = tone_wav(out_dir / "speech.wav", seconds=2.4)
    audio_report = master(speech, out_dir / "master.wav", events=[{"sfx": "pop", "start_ms": 400}], bgm=True)
    board = storyboard(config, out_dir / "storyboard")
    subtitle_issues = check_subtitles(config)
    audio_issues = check_audio(out_dir / "master.wav")["issues"]
    cover_png = None
    if cover_path:
        cover = validate_cover(json.loads(Path(cover_path).read_text(encoding="utf-8")))
        html_path = write_cover(cover, out_dir / "cover.html")
        # Resolve host asset relative to repo for the screenshot HTML.
        html = Path(html_path).read_text(encoding="utf-8").replace(
            'src="assets/v019/host-avatar.svg"',
            f'src="{(ROOT / "assets/v019/host-avatar.svg").as_uri()}"',
        )
        Path(html_path).write_text(html, encoding="utf-8")
        cover_png = screenshot(html_path, out_dir / "cover.png", cover["width"], cover["height"])
    lint_issues = run_lint()
    issues = subtitle_issues + audio_issues + lint_issues
    report = {
        "ok": not issues and not audio_report["clipped"],
        "issues": issues,
        "storyboard": board,
        "audio": audio_report,
        "cover": str(cover_png) if cover_png else None,
        "aspect": config["aspect"],
        "format": config["format"],
    }
    (out_dir / "qa-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report
