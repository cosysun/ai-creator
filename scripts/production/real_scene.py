"""Native demo capture and local, narration-aligned evidence preparation."""
import json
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


def capture_demo(kind, output):
    """Only run repository demos. A user-supplied tape would be arbitrary shell code."""
    if kind not in ("web", "web-local", "terminal"):
        raise ValueError("unknown demo")
    tool = {"web": "playwright-cli", "web-local": "node", "terminal": "vhs"}[kind]
    binary = shutil.which(tool)
    if not binary:
        raise RuntimeError(f"缺少 {tool}，安装说明见 docs/REAL-SCENES.md")
    folder = Path(output).resolve()
    folder.mkdir(parents=True, exist_ok=False, mode=0o700)
    if kind == "web-local":
        result = folder / "web.webm"
        subprocess.run([binary, str(ROOT / "scripts/record-demo.cjs")], cwd=folder, check=True, timeout=60)
    elif kind == "terminal":
        result = folder / "terminal.mp4"
        subprocess.run([binary, str(EXAMPLES / "terminal.tape")], cwd=folder, check=True, timeout=120)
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
                    run("resize", "1280", "720")
                    run("video-start", result.name, "--cursor", "--fps=30", "--size=1280x720")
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


def mask_filter(rect):
    if not isinstance(rect, list) or len(rect) != 4 or any(type(x) is not int for x in rect):
        raise ValueError("遮罩须为整数 [x,y,w,h]")
    x, y, w, h = rect
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > 10000 or y + h > 10000:
        raise ValueError("遮罩越界")
    return (f"drawbox=x=iw*{x}/10000:y=ih*{y}/10000:"
            f"w=iw*{w}/10000:h=ih*{h}/10000:color=black:t=fill")


def prepare(plan_path, output):
    plan_path = Path(plan_path).resolve(strict=True)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if plan.get("review") not in ("clear", "masked"):
        raise ValueError("先人工核验隐私与使用权，指定 review")
    masks = plan.get("masks", [])
    if not isinstance(masks, list) or bool(masks) != (plan["review"] == "masked"):
        raise ValueError("遮罩与 review 不一致")
    filters = [mask_filter(rect) for rect in masks]
    start, end, offset = (plan[k] for k in ("start_ms", "end_ms", "source_ms"))
    if any(type(t) is not int or t < 0 for t in (start, end, offset)) or end <= start:
        raise ValueError("时间应为非负整数毫秒且结束晚于开始")
    src, voice = [(plan_path.parent / plan[key]).resolve(strict=True) for key in ("video", "narration")]
    if not src.is_file() or not voice.is_file():
        raise ValueError("需要本地媒体文件")
    seconds = (end - start) / 1000
    if end / 1000 > duration(voice, "a:0") or offset / 1000 + seconds > duration(src, "v:0") + 0.001:
        raise ValueError("口播或实景素材时长不足")
    dest = Path(output).resolve()
    dest.mkdir(parents=True, exist_ok=False, mode=0o700)
    clip = dest / "scene.mp4"
    filters += ["scale=trunc(iw/2)*2:trunc(ih/2)*2", "fps=30", "format=yuv420p"]
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", "-ss", str(offset / 1000),
        "-i", str(src), "-ss", str(start / 1000), "-i", str(voice), "-t", str(seconds),
        "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "-1", "-map_chapters", "-1",
        "-vf", ",".join(filters), "-c:v", "libx264", "-crf", "17", "-c:a", "aac",
        "-b:a", "192k", "-movflags", "+faststart", str(clip)], check=True)
    if any(abs(duration(clip, stream) - seconds) > 0.05 for stream in ("v:0", "a:0")):
        raise ValueError("导出时长不符，禁止交付")
    props = {"src": "scene.mp4", "startMs": start, "endMs": end}
    (dest / "props.json").write_text(json.dumps(props, indent=2) + "\n", encoding="utf-8")
    return clip
