"""Pre-render QA: storyboard sheet, loudness, subtitle safe zone, lint/typecheck."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

from .audio import measure_loudness, tone_wav, master
from .chrome import dump_dom, screenshot
from .config import validate
from .cover import write_cover, validate_cover
from .diversity import check_diversity
from .html_render import write_scene
from .brandkit import hex_rgb
from .layout import subtitle_in_safe_zone
from .sfx import write_library

ROOT = Path(__file__).resolve().parents[2]


def sample_indices(size, frames=10):
    if not size:
        raise ValueError("没有可抽样的镜头")
    count = max(8, min(12, int(frames)))
    if size < count:
        return [i % size for i in range(count)]
    return [round(i * (size - 1) / (count - 1)) for i in range(count)]


def storyboard(config, out_dir, frames=10):
    spec = config["layout"]
    scenes = config["scenes"]
    out_dir = Path(out_dir)
    html_dir = out_dir / "html"
    png_dir = out_dir / "frames"
    html_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    indices = sample_indices(len(scenes), frames)
    chosen = [scenes[i] for i in indices]
    paths = []
    for i, scene in enumerate(chosen, 1):
        html_path = write_scene(config, scene, scene.get("index") or (indices[i - 1] + 1), html_dir / f"{i:02d}.html")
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
    return {"overview": str(overview), "frames": [str(p) for p in paths], "count": len(paths),
            "indices": indices, "scene_ids": [scene["id"] for scene in chosen]}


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
    issues = []
    if not all(math.isfinite(x) for x in stats.values()):
        issues.append("音轨静音、过短或响度数据无效")
    if stats["input_tp"] > -0.1:
        issues.append("音频削波或 true-peak 过高")
    if not -18 <= stats["input_i"] <= -12:
        issues.append(f"响度偏离目标：{stats['input_i']} LUFS")
    return {"path": str(path), "stats": {k: v if math.isfinite(v) else None for k, v in stats.items()},
            "issues": issues, "clipped": stats["input_tp"] > -0.1}


def _png_rgb(path):
    import numpy as np

    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "csv=p=0",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    width, height = [int(x) for x in probe.stdout.strip().split(",")]
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        check=True,
        capture_output=True,
    ).stdout
    arr = np.frombuffer(raw, dtype=np.uint8)
    return arr.reshape(height, width, 3)


def blank_delta(spec, override=None):
    if override is not None:
        return int(override)
    if spec.get("blank_delta") is not None:
        return int(spec["blank_delta"])
    theme = (spec.get("theme") or {}).get("name") or ""
    paper = hex_rgb(spec.get("paper") or "#FAF8F4")
    if theme == "editorial-minimal" or min(paper) >= 245:
        return 4
    return 4


def stage_coverage(png_path, spec, paper=None, thresh=None):
    import numpy as np

    frame = _png_rgb(png_path)
    stage = spec["stage"]
    crop = frame[stage["y"] : stage["y"] + stage["h"], stage["x"] : stage["x"] + stage["w"]]
    if crop.size == 0:
        return 0.0
    paper_rgb = paper or hex_rgb(spec.get("paper") or "#FAF8F4")
    delta_cut = blank_delta(spec, thresh)
    delta = np.abs(crop.astype("int16") - np.array(paper_rgb, dtype="int16"))
    covered = (delta.max(axis=2) > delta_cut).mean()
    return float(covered)


def check_blank_frames(config, frame_paths, indices=None):
    spec = config["layout"]
    issues = []
    scenes = config["scenes"]
    if indices is None:
        indices = range(len(frame_paths))
    for index, png in zip(indices, frame_paths, strict=True):
        scene = scenes[index]
        if scene.get("transition"):
            continue
        enter = float(scene.get("enter_delay_s", 0.0))
        if enter > 0.15:
            issues.append(f"{scene['id']} 主视觉进入晚于 t_beat+0.15s")
        coverage = stage_coverage(png, spec, thresh=spec.get("blank_delta"))
        if coverage < 0.20:
            issues.append(f"{scene['id']} 舞台覆盖率 {coverage:.0%} < 20%")
    return issues


def check_phone_readability(config, html_dir):
    spec = config["layout"]
    issues = []
    html_files = sorted(Path(html_dir).glob("*.html"))
    audit = ROOT / "scripts" / "audit-page.mjs"
    for html_path in html_files:
        proc = subprocess.run(
            [
                "node",
                str(audit),
                "--file",
                str(html_path),
                "--width",
                str(spec["width"]),
                "--height",
                str(spec["height"]),
                "--badge-min",
                str(spec.get("badge_min") or 24),
                "--body-min",
                str(spec.get("body_min") or 28),
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            continue
        try:
            payload = json.loads(proc.stdout.strip().splitlines()[-1])
            issues.extend(f"{html_path.name}: {item}" for item in payload.get("issues") or [])
        except (json.JSONDecodeError, IndexError):
            # Fallback: require declared minima in HTML when Playwright is absent.
            text = html_path.read_text(encoding="utf-8")
            if f"font-size:{spec.get('badge_min') or 24}px" not in text and ".pill" in text:
                issues.append(f"{html_path.name}: 徽章字号未达到下限")
            dumped = dump_dom(html_path, spec["width"], spec["height"])
            if "data-role=\"headline\"" in text and "overflow:hidden" not in text:
                issues.append(f"{html_path.name}: 标题缺少溢出约束")
            if dumped.count("console.error") > 0:
                issues.append(f"{html_path.name}: 页面报错")
    return issues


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


def run(config_path, out_dir, cover_path=None, *, audio_path=None, smoke=False):
    if bool(audio_path) == smoke:
        raise ValueError("正式质检必须指定真实音轨 --audio，测试音仅限 smoke")
    config = validate(json.loads(Path(config_path).read_text(encoding="utf-8")))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if smoke:
        write_library(out_dir / "sfx")
        speech = tone_wav(out_dir / "speech.wav", seconds=2.4)
        audio_path = out_dir / "master.wav"
        master(speech, audio_path, events=[{"sfx": "pop", "start_ms": 400}], bgm=True)
    audio_report = check_audio(audio_path)
    audio_report["source"] = "smoke" if smoke else "input"
    board = storyboard(config, out_dir / "storyboard")
    subtitle_issues = check_subtitles(config)
    audio_issues = audio_report["issues"]
    diversity_issues = check_diversity(config["scenes"])
    blank_issues = check_blank_frames(config, [Path(p) for p in board["frames"]], board["indices"])
    phone_issues = check_phone_readability(config, out_dir / "storyboard" / "html")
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
    issues = subtitle_issues + audio_issues + lint_issues + diversity_issues + blank_issues + phone_issues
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
