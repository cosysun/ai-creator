"""Narrative motion plan and voiced-preview evidence; not an aesthetic verdict."""
import hashlib
import json
import subprocess

import creator as ws
from narration import FPS

FIELDS = ("看点", "画面增量", "主对象与起态", "主动作及因果", "结果与交接",
          "构图及注意力", "阅读停顿", "参考及借鉴边界")
NAME = "motion-plan.json"


def sha(path):
    h = hashlib.sha256()
    with ws.regular(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def load(p, cues, frames):
    plan = json.loads(ws.regular(p / NAME).read_text(encoding="utf8"))
    if not isinstance(plan, list) or not plan:
        raise ValueError("请补全连续动画计划")
    previous = 0
    result = []
    for i, item in enumerate(plan, 1):
        if not isinstance(item, dict) or any(not isinstance(item.get(k), str) or not item[k].strip() for k in FIELDS):
            raise ValueError(f"请补全连续动画计划第 {i} 段")
        a, b = item.get("起始句"), item.get("截至句")
        if type(a) is not int or type(b) is not int or a != previous + 1 or not a <= b <= len(cues):
            raise ValueError("连续动画计划必须按口播句序无间隙覆盖")
        start = 0 if a == 1 else cues[a-1]["at"]
        stop = frames if b == len(cues) else cues[b]["at"]
        if start >= stop:
            raise ValueError("连续动画计划时间范围无效")
        result.append(dict(item, start_frame=start, end_frame=stop))
        previous = b
    if previous != len(cues):
        raise ValueError("连续动画计划须覆盖最后一句")
    return result


def checks(plan):
    return [f"连续动作 {i}｜{row['起始句']}–{row['截至句']}句 / "
            f"{row['start_frame']/FPS:.2f}–{row['end_frame']/FPS:.2f}s："
            f"{row['看点']}（验证因果、变化、交接及阅读）"
            for i, row in enumerate(plan, 1)]


def basis(plan, design, audio, cues, frames, knowledge=None):
    return dict(plan=plan, design=design, audio=audio, cues=cues, frames=frames, knowledge=knowledge)


def preview(p, name, expected):
    if not isinstance(name, str) or len(name) > 80 or not ws.ID.fullmatch(name):
        raise ValueError("正式制作需 --motion-preview 本期带声预览导出名")
    dest = p / "exports" / name
    if dest.parent.is_symlink() or dest.is_symlink() or not dest.is_dir():
        raise ValueError("找不到本期带声预览")
    meta = json.loads(ws.regular(dest / "source.json").read_text(encoding="utf8"))
    if meta.get("candidate") or meta.get("motion_preview_basis") != expected:
        raise ValueError("带声预览与当前动画、时间轴或方案不一致，请重新预览")
    fingerprint = {k: sha(dest / k) for k in ("film.mp4", "captions.srt")}
    if meta.get("motion_preview_files") != fingerprint:
        raise ValueError("带声预览文件已变化")
    if str(expected.get("design", "")).startswith("cinetic-"):
        report = sha(dest / "cinetic/report.json")
        if report != meta.get("cinetic_report_sha256"):
            raise ValueError("Cinetic 预览报告已变化")
        fingerprint["cinetic/report.json"] = report
    return dict(name=name, files=fingerprint, basis=expected)


# Original low-resolution pixel-motion probe. It intentionally reports hints only.
# Main visual field excludes the bottom quarter (caption region) on portrait videos.
def intervals(raw, width=48, height=64, fps=4, min_seconds=2.5):
    size = width * height
    if len(raw) % size:
        raise ValueError("运动检测帧不完整")
    run = None
    found = []
    n = len(raw) // size
    prev = None
    for i in range(n):
        frame = raw[i*size:(i+1)*size]
        if prev is not None:
            delta = [abs(a-b) for a,b in zip(frame, prev)]
            changed = sum(d >= 12 for d in delta) / size
            # A tiny spinner or cursor is not evidence of overall movement.
            quiet = changed < 0.025 and sum(delta) / size < 2.0
            if quiet and run is None:
                run = i-1
            if not quiet and run is not None:
                if (i-1-run)/fps >= min_seconds:
                    found.append((run/fps, (i-1)/fps))
                run = None
        prev = frame
    if run is not None and (n-1-run)/fps >= min_seconds:
        found.append((run/fps, (n-1)/fps))
    return found


def scan(path):
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-an",
        "-vf", "fps=4,crop=iw:trunc(ih*0.75/2)*2:0:0,scale=48:64,format=gray",
        "-pix_fmt", "gray", "-f", "rawvideo", "-"
    ])
    return [f"near_static_start: {a:.2f} near_static_end: {b:.2f} (主画面低运动提示，需实播判断)"
            for a,b in intervals(raw)]
