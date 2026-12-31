"""Native demo capture and local, narration-aligned evidence preparation."""
import json
from contextlib import contextmanager
import re
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples/v020"


SIZES = {"16:9": "1280x720", "3:4": "1080x1440", "9:16": "1080x1920", "stage": "960x760"}


def dimensions(size):
    value = SIZES.get(size, size)
    if not re.fullmatch(r"[0-9]{3,4}x[0-9]{3,4}", value):
        raise ValueError("尺寸应为 16:9、3:4、9:16、stage 或 宽x高")
    w, h = map(int, value.split("x"))
    if not all(320 <= n <= 4096 and n % 2 == 0 for n in (w, h)):
        raise ValueError("宽高须为 320–4096 的偶数")
    return w, h


@contextmanager
def staging(output):
    target = Path(output).absolute()
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"目录已存在，请换用新路径：{target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".scene-") as tmp:
        work = Path(tmp)
        ready = work / "ready"
        ready.mkdir(mode=0o700)
        yield work, ready
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"目标路径已被占用：{target}")
        ready.rename(target)


def capture_demo(kind, output, size="16:9"):
    width, height = dimensions(size)
    with staging(output) as (folder, ready):
        result = _record(kind, folder, width, height)
        duration(result, "v:0")
        result.rename(ready / result.name)
    return Path(output).absolute() / result.name


def _record(kind, folder, width, height):
    """Only run repository demos. A user-supplied tape would be arbitrary shell code."""
    if kind not in ("web", "web-local", "terminal"):
        raise ValueError("unknown demo")
    tool = {"web": "playwright-cli", "web-local": "node", "terminal": "vhs"}[kind]
    binary = shutil.which(tool)
    if not binary:
        raise RuntimeError(f"缺少 {tool}，安装说明见 docs/REAL-SCENES.md")
    if kind == "web-local":
        result = folder / "web.webm"
        subprocess.run([binary, str(ROOT / "scripts/record-demo.cjs"), str(width), str(height)], cwd=folder, check=True, timeout=60)
    elif kind == "terminal":
        result = folder / "terminal.mp4"
        tape = (EXAMPLES / "terminal.tape").read_text(encoding="utf-8")
        for name, value in (("Width", width), ("Height", height), ("FontSize", max(12, min(36, width // 32)))):
            tape = re.sub(rf"(?m)^Set {name} [0-9]+$", f"Set {name} {value}", tape)
        (folder / "demo.tape").write_text(tape, encoding="utf-8")
        subprocess.run([binary, "demo.tape"], cwd=folder, check=True, timeout=120)
    else:
        result = folder / "web.webm"
        session = "-s=demo" + uuid.uuid4().hex[:10]

        def run(*args, check=True):
            return subprocess.run([binary, session, *args], cwd=folder, check=check, timeout=45)

        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            # Serve the local page to Chromium without exposing the project directory.
            from functools import partial
            from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
            from threading import Thread

            shutil.copyfile(EXAMPLES / "web.html", Path(tmp) / "index.html")
            handler = partial(SimpleHTTPRequestHandler, directory=tmp)
            with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                Thread(target=server.serve_forever, daemon=True).start()
                try:
                    options = {"headless": True}
                    if os.environ.get("AI_CREATOR_CHROME"):
                        options["executablePath"] = os.environ["AI_CREATOR_CHROME"]
                    config = {"browser": {"browserName": "chromium", "launchOptions": options}}
                    (folder / "browser.json").write_text(json.dumps(config), encoding="utf-8")
                    run("open", f"http://127.0.0.1:{server.server_port}/", "--config=browser.json")
                    run("resize", str(width), str(height))
                    run("video-start", result.name, "--cursor", "--fps=30", f"--size={width}x{height}")
                    try:
                        time.sleep(1)
                        run("press", "Enter")
                        time.sleep(2)
                    finally:
                        run("video-stop")
                finally:
                    server.shutdown()
                    run("close", check=False)
    if not result.is_file() or not result.stat().st_size:
        raise RuntimeError("录制工具没有生成视频")
    return result


def duration(path, track):
    info = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", track, "-show_entries",
         "stream=index,duration:format=duration", "-of", "json", str(path)],
        check=True, text=True, capture_output=True)
    data = json.loads(info.stdout)
    if not data.get("streams"):
        raise ValueError(f"缺少媒体轨 {track}")
    value = data["streams"][0].get("duration")
    seconds = float(data["format"]["duration"] if value in (None, "N/A") else value)
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("无法确定时长")
    return seconds


def rectangle(rect):
    if not isinstance(rect, list) or len(rect) != 4 or any(type(x) is not int for x in rect):
        raise ValueError("矩形须为整数 [x,y,w,h]")
    x, y, w, h = rect
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > 10000 or y + h > 10000:
        raise ValueError("矩形越界")
    return x, y, w, h


def mask_filter(rect):
    x, y, w, h = rectangle(rect)
    return (f"drawbox=x=iw*{x}/10000:y=ih*{y}/10000:"
            f"w=iw*{w}/10000:h=ih*{h}/10000:color=black:t=fill")


def focus_track(plan, length):
    cues = plan.get("focus", [])
    if not isinstance(cues, list):
        raise ValueError("focus 必须是数组")
    previous = 0
    for cue in cues:
        if not isinstance(cue, dict) or set(cue) != {"at", "rect", "zoom"}:
            raise ValueError("焦点需要 at、rect、zoom")
        at = cue["at"]
        if (not isinstance(at, list) or len(at) != 4 or any(type(t) is not int for t in at)
                or not previous <= at[0] < at[1] < at[2] < at[3] <= length):
            raise ValueError("焦点时刻须递增，在片段内且不可重叠")
        _, _, w, h = rectangle(cue["rect"])
        zoom = cue["zoom"]
        if type(zoom) not in (int, float) or not 1 <= zoom <= min(3, 10000 / max(w, h)):
            raise ValueError("放大倍率须在 1–3 内且保留完整目标")
        previous = at[3]
    return cues


def prepare(plan_path, output):
    plan_path = Path(plan_path).resolve(strict=True)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if not isinstance(plan, dict):
        raise ValueError("计划文件必须为 JSON 对象")
    if plan.get("review") not in ("clear", "masked"):
        raise ValueError("先人工核验隐私与使用权，指定 review")
    masks = plan.get("masks", [])
    if not isinstance(masks, list) or bool(masks) != (plan["review"] == "masked"):
        raise ValueError("遮罩与 review 不一致")
    filters = [mask_filter(rect) for rect in masks]
    # Coordinates are relative to the upright source. Redact before cropping.
    if "crop" in plan:
        x, y, w, h = rectangle(plan["crop"])
        filters.append(f"crop=iw*{w}/10000:ih*{h}/10000:iw*{x}/10000:ih*{y}/10000:exact=1")
    fps = plan.get("fps", 30)
    if type(fps) is not int or not 1 <= fps <= 120:
        raise ValueError("fps 必须是 1–120 的整数")
    start, end, offset = (plan[k] for k in ("start_ms", "end_ms", "source_ms"))
    if any(type(t) is not int or t < 0 for t in (start, end, offset)) or end <= start:
        raise ValueError("时间应为非负整数毫秒且结束晚于开始")
    focus = focus_track(plan, end - start)
    src, voice = [(plan_path.parent / plan[key]).resolve(strict=True) for key in ("video", "narration")]
    if not src.is_file() or not voice.is_file():
        raise ValueError("需要本地媒体文件")
    seconds = (end - start) / 1000
    if end / 1000 > duration(voice, "a:0") or offset / 1000 + seconds > duration(src, "v:0") + 0.001:
        raise ValueError("口播或实景素材时长不足")
    with staging(output) as (_, dest):
        _export(src, voice, start, end, offset, seconds, filters, fps, dest, focus)
    return Path(output).absolute() / "scene.mp4"


def _export(src, voice, start, end, offset, seconds, filters, fps, dest, focus):
    clip = dest / "scene.mp4"
    filters += ["scale=trunc(iw/2)*2:trunc(ih/2)*2", f"fps={fps}", "format=yuv420p"]
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", "-ss", str(offset / 1000),
        "-i", str(src), "-ss", str(start / 1000), "-i", str(voice), "-t", str(seconds),
        "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "-1", "-map_chapters", "-1",
        "-vf", ",".join(filters), "-c:v", "libx264", "-crf", "17", "-c:a", "aac",
        "-b:a", "192k", "-movflags", "+faststart", str(clip)], check=True)
    if any(abs(duration(clip, stream) - seconds) > max(0.05, 1 / fps) for stream in ("v:0", "a:0")):
        raise ValueError("导出时长不符，禁止交付")
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=width,height", "-of", "json", str(clip)],
                           check=True, text=True, capture_output=True)
    size = json.loads(probe.stdout)["streams"][0]
    props = {"src": "scene.mp4", "startMs": start, "endMs": end, "fps": fps,
             "width": size["width"], "height": size["height"]}
    if focus:
        props["focus"] = focus
    (dest / "props.json").write_text(json.dumps(props, indent=2) + "\n", encoding="utf-8")
