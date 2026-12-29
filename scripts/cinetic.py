"""Local adapter for the two unmodified Cinetic skills. Never signs a review."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import creator as ws
from narration import FPS, srt

SKILLS = Path(__file__).resolve().parents[1] / ".agents" / "skills"
STUDIO = SKILLS / "cinetic-studio" / "scripts"
KIT = SKILLS / "cinetic" / "kit"
REVISION = "07e41b240ad41e3831732b2257e491882b6c4ef3"
ENGINE = "cinetic-" + REVISION
PASSES = ("motion-1", "motion-2", "polish-1", "polish-2")
LOCAL = ["中文字体与字幕断句", "静音复述知识与因果", "口播与动作同步",
         "数字图表与事实复算", "手机竖屏及平台遮挡"]


def init(folder, data, kit=False):
    """Create an editable source project outside the vendor directory."""
    if folder.exists() or folder.is_symlink():
        raise ValueError("请换用新的画面工程名")
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        work = Path(tmp) / "work"
        if kit:
            subprocess.run(["node", KIT / "scripts/new-film.mjs", work,
                            "--name", "cinetic", "--no-install"], check=True,
                           stdout=sys.stderr)
            shutil.copyfile(KIT / "package-lock.json", work / "package-lock.json")
            for file, old, new in [
                ("src/films.ts", "component: Film, duration, fps: 30",
                 f"component: Film, duration, fps: {FPS}, width: 1080, height: 1920"),
                ("src/films/main/Film.tsx", "end: 90,", f"end: {data['frames']},"),
            ]:
                path = work / file
                text = path.read_text(encoding="utf8")
                if text.count(old) != 1:
                    raise ValueError("上游模板发生变化，请检查适配器")
                path.write_text(text.replace(old, new), encoding="utf8")
        else:
            work.mkdir()
        ws.save_json(work / "timing.json", dict(
            engine=ENGINE, fps=FPS, width=1080, height=1920,
            frames=data["frames"], cues=data["cues"], audio=data["audio_sha256"]))
        (work / "captions.srt").write_text(srt(data["cues"]), encoding="utf8")
        (work / "BEATS.md").write_text(
            "# 观众看完能复述什么\n\n## 开头、转折和可见结果\n\n"
            "## 每段的起止帧、主体动作、构图和交接\n\n## 素材来源与许可\n\n"
            "## 动效两轮与精修两轮的时间码、问题和复验\n", encoding="utf8")
        work.rename(folder)
    return dict(project=str(folder), renderer="remotion" if kit else "studio",
                frames=data["frames"], fps=FPS)


def rubric():
    text = (SKILLS / "cinetic/references/taste.md").read_text(encoding="utf8")
    rows = re.findall(r"^\| (\d+) \| \*\*(.+?)\*\* \|", text, re.M)
    if [int(n) for n, _ in rows] != list(range(1, 21)):
        raise ValueError("请核对上游审美量表")
    return [f"{int(n):02d} {label}" for n, label in rows]


def form():
    return dict(scores={key: None for key in rubric()},
                passes=dict.fromkeys(PASSES, ""))


def check(form):
    block = form.get("cinetic")
    if not isinstance(block, dict):
        raise ValueError("缺少 Cinetic 独立评审")
    scores = block.get("scores")
    if not isinstance(scores, dict) or set(scores) != set(rubric()) or any(
        type(v) is not int or v not in (0, 1) for v in scores.values()
    ):
        raise ValueError("请逐项填写 20 项审美评分，每项 0 或 1")
    total = sum(scores.values())
    if form.get("issues") != []:
        total = min(total, 14)
    if total < 17:
        action = "重构" if total <= 12 else "返工复评"
        raise ValueError(f"Cinetic {total}/20，需{action}")
    passes = block.get("passes")
    if not isinstance(passes, dict) or any(
        not isinstance(passes.get(k), str) or not passes[k].strip() for k in PASSES
    ) or len({passes[k].strip().casefold() for k in PASSES}) != 4:
        raise ValueError("需要两轮动效和两轮精修的不同复核记录")
    return total


def compose(source, dest, cues, frames):
    """Accept only a local picture master. The episode take owns the soundtrack."""
    picture = ws.regular(source).resolve()
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe", "-select_streams", "v:0", "-show_streams",
        "-of", "json", picture]))
    videos = info.get("streams", [])
    if not videos or videos[0].get("codec_name") != "h264":
        raise ValueError("请提供 H.264 画面母版")
    film = dest / "film.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
                    "-protocol_whitelist", "file,pipe", "-i", picture, "-i", dest / "public/audio.wav",
                    "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "-1",
                    "-map_chapters", "-1", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-movflags", "+faststart", film], check=True)
    out = dest / "cinetic"
    review = subprocess.run([sys.executable, STUDIO / "review.py", film, "--out", out,
                    "--size", "1080x1920", "--fps", str(FPS), "--seconds",
                    str(frames / FPS), "--strict-cadence", "--auto", "--html"],
                   stdout=subprocess.DEVNULL)
    if not (out / "report.json").exists():
        review.check_returncode()
    report = json.loads((out / "report.json").read_text(encoding="utf8"))
    if report["errors"] or report["frames"] != frames or abs(report["audio"]["offset_ms"]) > 1000 / FPS:
        raise ValueError(f"Cinetic 音画校验未通过，检查时间轴和报告 {report['errors']}")
    review.check_returncode()
    (dest / "captions.srt").write_text(srt(cues), encoding="utf8")
    cut = dict(renderer=ENGINE, frames=frames, fps=FPS, cues=cues)
    ws.save_json(dest / "timeline.json", cut)
    return cut


def paint(work, renderer, output):
    """Run a trusted local episode entry. Never run project code on import."""
    if output.exists() or output.is_symlink():
        raise ValueError("画面母版已存在，请换新名称")
    timing = json.loads(ws.regular(work / "timing.json").read_text(encoding="utf8"))
    if timing["engine"] != ENGINE or timing["fps"] != FPS:
        raise ValueError("Cinetic 版本或帧率不匹配")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        picture = Path(tmp).resolve() / "picture.mp4"
        if renderer == "kit":
            command = ["node", "scripts/frames.mjs", "render", "--final",
                       "--muted", "--out", str(picture.relative_to(work.resolve()))]
        elif renderer == "canvas":
            command = [sys.executable, STUDIO / "canvas_movie.py",
                       "film.html", "--movie", picture]
        else:
            command = [sys.executable, "-c", """
import sys, json
sys.path.insert(0, sys.argv[1])
import stage
from scene import scene
with open("timing.json", encoding="utf8") as f:
    spec = json.load(f)
stage.render(scene, sys.argv[2], spec["frames"] / spec["fps"],
             width=spec["width"], height=spec["height"], fps=spec["fps"])
""", STUDIO, picture]
        subprocess.run(command, cwd=work, check=True, stdout=sys.stderr)
        with ws.regular(picture).open("rb") as src, output.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    return dict(picture=str(output), frames_expected=timing["frames"])
