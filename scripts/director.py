"""Episode-specific animation, with or without a recorded narration."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import creator as ws
from narration import FPS, clean, srt

ROOT = ws.ROOT


def board_notes(board, lines):
    notes = []
    pos, layouts = 0, []
    for i, scene in enumerate(board["scenes"], 1):
        view = scene["view"]
        layouts.append(view)
        if len(layouts) >= 3 and len(set(layouts[-3:])) == 1:
            notes.append(f"第 {i} 幕连续使用同一布局")
        group = lines[pos:pos + scene["count"]]
        if view in ("cards", "checklist"):
            shown = scene.get("checks") or group
            if any(clean(a) == clean(b) for a, b in zip(shown, group)):
                notes.append(f"第 {i} 幕主画面与口播重复")
        if clean(scene["title"]) in [clean(line) for line in group]:
            notes.append(f"第 {i} 幕标题照抄口播")
        pos += len(group)
    return notes


def frames(stage, config, public, dest):
    stage = ws.regular(stage)
    if stage.suffix != ".mjs":
        raise ValueError("请明确传入可信的本地 .mjs 场景")
    ws.save_json(dest / "stage-input.json", config)
    result = subprocess.run(["node", str(ROOT / "motion/stage.mjs"), str(stage.resolve()),
                    str(public.resolve()), str((dest / "stage-input.json").resolve())],
                   stderr=subprocess.PIPE, stdout=sys.stderr, text=True)
    if result.returncode:
        lines = result.stderr.splitlines()
        message = next((line for line in lines if "Error:" in line), result.stderr[-500:])
        raise ValueError("场景生成失败 " + message)
    return json.loads((public / "stage.json").read_text(encoding="utf-8"))


def encode(public, dest, cut, audio=None, full=False):
    # Linux FFmpeg builds often provide librsvg. On Mac reuse the Remotion CLI.
    codecs = subprocess.check_output(["ffmpeg", "-v", "error", "-decoders"])
    if b"librsvg" in codecs:
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-framerate", str(FPS),
               "-i", str(public / "stage/%d.svg")]
        if audio:
            cmd += ["-protocol_whitelist", "file,pipe", "-i", str(audio),
                    "-map", "0:v:0", "-map", "1:a:0", "-af", "apad", "-shortest",
                    "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
                "-movflags", "+faststart", "-t", str(cut["frames"]/FPS), str(dest/"film.mp4")]
        subprocess.run(cmd, check=True)
        return "ffmpeg"
    engine = ROOT / "motion"
    cli = engine / "node_modules/.bin/remotion"
    if not cli.is_file():
        raise ValueError("当前 FFmpeg 无 librsvg，请先执行 npm --prefix motion ci")
    if audio and audio.resolve() != (public / "audio.wav").resolve():
        shutil.copyfile(audio, public / "audio.wav")
    ws.save_json(dest / "props.json", dict(frames=cut["frames"], fps=FPS,
                                          width=1080 if full else 720, audio=bool(audio)))
    subprocess.run([str(cli), "render", "src/stage.tsx", "Stage",
                    str((dest/"film.mp4").resolve()), "--codec=h264", "--crf=16",
                    "--public-dir="+str(public.resolve()),
                    "--props="+str((dest/"props.json").resolve())],
                   cwd=engine, check=True, stdout=sys.stderr)
    return "remotion"


def produce(stage, dest, public, *, cues=None, count=None, audio=None,
            credit="创意试片 · 无口播", full=False):
    conf = dict(width=1080 if full else 720, fps=FPS, frames=count, cues=cues, credit=credit)
    cut = frames(stage, conf, public, dest)
    if cues is not None and (cut["cues"] != cues or cut["frames"] != count):
        raise ValueError("画面与录音时间轴不匹配")
    (dest / "captions.srt").write_text(srt(cut["cues"]), encoding="utf-8")
    cut["renderer"] = encode(public, dest, cut, audio, full)
    ws.save_json(dest / "timeline.json", cut)
    return cut


def animatic(stage, out, score=None):
    if out.exists() or out.is_symlink():
        raise ValueError("输出已存在，请换一个试片目录")
    if score and ws.regular(score).suffix.lower() != ".wav":
        raise ValueError("配乐仅支持本地 WAV")
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dest = Path(tmp)
        public = dest / "public"
        public.mkdir()
        cut = produce(stage, dest, public, audio=score, credit="模拟演示  ·  无口播试片")
        shutil.rmtree(public)
        dest.rename(out)
    return dict(file=str(out / "film.mp4"), seconds=cut["frames"]/FPS, preview=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="生成独立创意试片，不调用语音服务")
    parser.add_argument("--stage", type=Path, required=True, help="可信的本地 .mjs，执行前审阅代码")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--score", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(animatic(args.stage, args.out, args.score), ensure_ascii=False))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
