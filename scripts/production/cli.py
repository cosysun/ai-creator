"""CLI for the v0.20 production engine."""

from __future__ import annotations

import argparse
import subprocess
from contextlib import ExitStack
import json
from pathlib import Path

from .capture import capture
from .real_scene import capture_demo, prepare
from .config import load
from .cover import load_cover, write_cover
from .final_video import inspect_video
from .qa import run as run_qa
from .sfx import write_library
from .tts import synthesize


def main(argv=None):
    parser = argparse.ArgumentParser(description="ai-creator v0.20 production engine")
    sub = parser.add_subparsers(dest="cmd", required=True)

    lay = sub.add_parser("layout", help="打印画幅安全区")
    lay.add_argument("config")

    tts = sub.add_parser("tts", help="TTS 合成或 mock")
    tts.add_argument("--provider", choices=["doubao", "minimax"], required=True)
    tts.add_argument("--text", required=True)
    tts.add_argument("--mock", action="store_true")
    tts.add_argument("--allow-cloud", action="store_true")
    tts.add_argument("--own-voice", action="store_true")
    tts.add_argument("--output", type=Path, help="保存新 MP3，不覆盖已有文件")
    tts.add_argument("--timestamps", type=Path, help="毫秒时间戳 JSON，默认与音频同名")
    tts.add_argument("--speaker")
    tts.add_argument("--speech-rate", type=int, default=5)

    sfx = sub.add_parser("sfx", help="写出程序化音效库")
    sfx.add_argument("folder")

    cover = sub.add_parser("cover", help="写出封面 HTML")
    cover.add_argument("config")
    cover.add_argument("output")

    qa = sub.add_parser("qa", help="预渲染质检")
    qa.add_argument("config")
    qa.add_argument("output")
    qa.add_argument("--cover")
    qa.add_argument("--audio", required=True, help="本地待检音轨或含音轨的视频")

    final = sub.add_parser("qa-video", help="逐帧扫描成片，检查真实音轨")
    final.add_argument("video")
    final.add_argument("--report", type=Path)

    smoke = sub.add_parser("smoke", help="无付费密钥的样例冒烟")
    smoke.add_argument("--output", default="/tmp/ai-creator-v019-smoke")

    cap = sub.add_parser("capture", help="截取公开网页或本地样例页")
    cap.add_argument("target")
    cap.add_argument("output")

    demo = sub.add_parser("record-demo", help="仅录制仓库自带的无账号样例")
    demo.add_argument("kind", choices=["web", "web-local", "terminal"])
    demo.add_argument("output")
    demo.add_argument("--size", default="16:9", help="16:9、3:4、9:16、stage 或 宽x高")
    scene = sub.add_parser("prepare-scene", help="按真实口播时间裁切并遮罩录屏")
    scene.add_argument("plan")
    scene.add_argument("output")

    args = parser.parse_args(argv)
    if args.cmd in ("record-demo", "prepare-scene"):
        try:
            if args.cmd == "record-demo":
                print(capture_demo(args.kind, args.output, args.size))
            else:
                print(prepare(args.plan, args.output))
        except subprocess.CalledProcessError as exc:
            hint = "，若守护进程受限请改用 web-local" if getattr(args, "kind", "") == "web" else ""
            parser.error(f"{Path(exc.cmd[0]).name} 执行失败，退出码 {exc.returncode}{hint}")
        except subprocess.TimeoutExpired as exc:
            parser.error(f"{Path(exc.cmd[0]).name} 超时，请检查工具或素材")
        except KeyError as exc:
            parser.error(f"缺少必填字段 {exc}")
        except (OSError, ValueError, TypeError, RuntimeError) as exc:
            parser.error(str(exc))
        return 0
    if args.cmd == "layout":
        cfg = load(args.config)
        print(json.dumps(cfg["layout"], ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "tts":
        if args.mock and args.output:
            parser.error("mock 不产生音频，请仅指定 --timestamps")
        if not args.mock:
            if not args.output or args.output.suffix.lower() != ".mp3":
                parser.error("真实合成需指定 --output 文件名.mp3")
            args.timestamps = args.timestamps or args.output.with_suffix(".json")
        if args.timestamps and args.timestamps.suffix.lower() != ".json":
            parser.error("--timestamps 需要 .json 文件")
        # Reserve both destinations before sending any billable request.
        reserved = []
        try:
            with ExitStack() as stack:
                for path in (args.output, args.timestamps):
                    if path:
                        path.parent.mkdir(parents=True, exist_ok=True)
                        handle = stack.enter_context(path.open("xb"))
                        reserved.append((path, handle))
                result = synthesize(
                    args.provider, args.text, allow_cloud=args.allow_cloud,
                    own_voice=args.own_voice, mock=args.mock,
                    speaker=args.speaker, speech_rate=args.speech_rate,
                )
                audio = result.get("audio") or b""
                if not args.mock and not audio:
                    raise ValueError("未收到音频，请核对调用记录")
                if args.output:
                    reserved[0][1].write(audio)
                safe = {k: v for k, v in result.items() if k != "audio"}
                safe.update(provider=args.provider, audio_bytes=len(audio),
                            timing="mock" if args.mock else ("provided" if result.get("words") else "needs_alignment"))
                payload = json.dumps(safe, ensure_ascii=False, indent=2)
                if args.timestamps:
                    reserved[-1][1].write((payload + "\n").encode("utf-8"))
        except BaseException:
            for path, _ in reserved:
                if path.stat().st_size == 0:
                    path.unlink()
            raise
        print(payload)
        return 0
    if args.cmd == "qa-video":
        report = inspect_video(args.video)
        payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            with args.report.open("x", encoding="utf-8") as handle:
                handle.write(payload + "\n")
        print(payload)
        return 0 if report["ok"] else 1
    if args.cmd == "sfx":
        write_library(args.folder)
        print(args.folder)
        return 0
    if args.cmd == "cover":
        write_cover(load_cover(args.config), args.output)
        print(args.output)
        return 0
    if args.cmd == "qa":
        report = run_qa(args.config, args.output, cover_path=args.cover, audio_path=args.audio)
        print(json.dumps({"ok": report["ok"], "issues": report["issues"]}, ensure_ascii=False))
        return 0 if report["ok"] else 1
    if args.cmd == "capture":
        print(json.dumps(capture(args.target, args.output), ensure_ascii=False))
        return 0
    if args.cmd == "smoke":
        root = Path(__file__).resolve().parents[2]
        capture(root / "examples" / "v019" / "fixtures" / "demo-page.html", Path(args.output) / "web-capture.png")

        root = Path(__file__).resolve().parents[2]
        out = Path(args.output)
        reports = []
        for name in ("episode-16x9.json", "episode-3x4.json", "episode-3x4-minimal.json", "episode-9x16.json"):
            reports.append(
                run_qa(root / "examples" / "v019" / name, out / name.replace(".json", ""), smoke=True, cover_path=root / "examples" / "v019" / "cover-3x4.json")
            )
        ok = all(item["ok"] for item in reports)
        print(json.dumps({"ok": ok, "reports": [{"ok": r["ok"], "issues": r["issues"], "aspect": r["aspect"]} for r in reports]}, ensure_ascii=False, indent=2))
        return 0 if ok else 1
    return 1
