"""Episode-specific art direction and side-by-side cut review."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

import shotcraft
from art_direction import digest
from creator import regular
from narration import FPS

FIELDS = ("美术方向", "参考画面", "色彩与光影", "字体与层级", "笔触与材质", "人物与场景",
          "数据可视化", "动作与转场", "禁止项")


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def load(episode, count):
    book = json.loads(regular(episode / "visual-bible.json").read_text(encoding="utf8"))
    if not isinstance(book, dict):
        raise ValueError("视觉手册必须是对象")
    missing = [k for k in FIELDS if not filled(book.get(k))]
    if missing:
        raise ValueError("请补全视觉手册：" + "、".join(missing))
    parts = book.get("段落")
    if not isinstance(parts, list) or not parts:
        raise ValueError("请在视觉手册中列出段落")
    last = 0
    for part in parts:
        if not isinstance(part, dict) or any(not filled(part.get(k)) for k in ("场景", "如何延续风格")):
            raise ValueError("每段需要场景和如何延续风格")
        end = part.get("截至句")
        if type(end) is not int or not last < end <= count:
            raise ValueError("截至句须按口播顺序递增且不能超出稿件")
        last = end
    if last != count:
        raise ValueError("视觉手册须覆盖至最后一句")
    if "art_direction" in book:
        art = book["art_direction"]
        if not isinstance(art, dict) or not filled(art.get("reason")):
            raise ValueError("选样信息缺失")
        frame = art.get("frame")
        if not filled(frame) or not re.fullmatch(r"art-[0-9]+/[0-9]+[.]png", frame):
            raise ValueError("选样路径无效")
        path = episode / frame
        if path.parent.is_symlink() or path.stem != art.get("id") or digest(path) != art.get("sha256"):
            raise ValueError("选定的关键帧已变化")
        if digest(episode / "script.md") != art.get("script_sha256"):
            raise ValueError("口播与选样版本不符")
    if "shotcraft" in book:
        shotcraft.validate(book["shotcraft"], count)
    return book


def checks(book):
    parts = book["段落"]
    rows = ["全片与参考画面的差异及处理", "开头与结尾的视觉呼应"]
    if "shotcraft" in book:
        rows.extend(shotcraft.checks(book["shotcraft"]))
    if "art_direction" in book:
        rows += ["与选样逐段核对主色和光源方向", "核对材质、角色轮廓与道具连续性",
                 "解释相邻作品重复选样的原因或确认未重复"]
    for i, part in enumerate(parts):
        if i:
            rows.append(f"切换 {i}→{i+1}｜{parts[i-1]['场景']} → {part['场景']}")
    return rows


def pairs(book, cues):
    # Inspect the outgoing and incoming shots, not just the transition frame.
    mid = [(c["at"] + c["end"]) / (2 * FPS) for c in cues]
    yield mid[0], mid[-1]
    for part in book["段落"][:-1]:
        n = part["截至句"]
        yield mid[n-1], mid[n]


def contact(film, times, dest):
    """Extract from the encoded movie. Exact frame pairs remain in scan.json."""
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        for i, seconds in enumerate(times):
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{seconds:.5f}",
                            "-i", str(film), "-frames:v", "1", "-vf", "scale=360:-2",
                            str(Path(tmp) / f"{i}.png")], check=True)
            regular(Path(tmp) / f"{i}.png")
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(Path(tmp) / "%d.png"),
                        "-vf", "tile=2x1:padding=4", "-frames:v", "1",
                        str(Path(tmp) / "pair.png")], check=True)
        with regular(Path(tmp) / "pair.png").open("rb") as src, dest.open("xb") as out:
            out.write(src.read())


def appearance(path, seconds=None):
    """Summarize area colours and local detail. No claim about character identity."""
    seek = [] if seconds is None else ["-ss", f"{seconds:.5f}"]
    data = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", *seek,
                                    "-i", str(regular(path).resolve()), "-frames:v", "1",
                                    "-vf", "scale=64:64", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
    if len(data) != 64 * 64 * 3:
        raise ValueError("缺少画风抽检帧")
    bins = [0] * 64
    gray = []
    for r, g, b in zip(data[::3], data[1::3], data[2::3]):
        bins[(r // 64) * 16 + (g // 64) * 4 + b // 64] += 1
        gray.append((r * 3 + g * 6 + b) // 10)
    detail = sum(abs(y - gray[i - 1]) for i, y in enumerate(gray) if i % 64) / (64 * 63)
    return bins, detail


def sample_style(episode, book, cues, film):
    reference = episode / book["art_direction"]["frame"]
    bins, detail = appearance(reference)
    results = []
    for part in book["段落"]:
        at = part["截至句"]
        cue = cues[at - 1]
        seconds = (cue["at"] + cue["end"]) / (2 * FPS)
        current, edges = appearance(film, seconds)
        distance = sum(abs(a - b) for a, b in zip(current, bins)) / (2 * 4096)
        results.append(dict(cue=at, seconds=seconds, color_distance=round(distance, 4),
                            detail_delta=round(edges - detail, 3)))
    return results
