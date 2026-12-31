"""CLI for the v0.19 production engine."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .capture import capture
from .config import load
from .cover import load_cover, write_cover
from .qa import run as run_qa
from .sfx import write_library
from .tts import synthesize


def main(argv=None):
    parser = argparse.ArgumentParser(description="ai-creator v0.19 production engine")
    sub = parser.add_subparsers(dest="cmd", required=True)

    lay = sub.add_parser("layout", help="打印画幅安全区")
    lay.add_argument("config")

    tts = sub.add_parser("tts", help="TTS 合成或 mock")
    tts.add_argument("--provider", choices=["doubao", "minimax"], required=True)
    tts.add_argument("--text", required=True)
    tts.add_argument("--mock", action="store_true")
    tts.add_argument("--allow-cloud", action="store_true")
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

    smoke = sub.add_parser("smoke", help="无付费密钥的样例冒烟")
    smoke.add_argument("--output", default="/tmp/ai-creator-v019-smoke")

    cap = sub.add_parser("capture", help="截取公开网页或本地样例页")
    cap.add_argument("target")
    cap.add_argument("output")

    args = parser.parse_args(argv)
    if args.cmd == "layout":
        cfg = load(args.config)
        print(json.dumps(cfg["layout"], ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "tts":
        result = synthesize(
            args.provider,
            args.text,
            allow_cloud=args.allow_cloud,
            mock=args.mock,
            speaker=args.speaker,
            speech_rate=args.speech_rate,
        )
        safe = {k: v for k, v in result.items() if k != "audio"}
        safe["audio_bytes"] = len(result.get("audio") or b"")
        print(json.dumps(safe, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "sfx":
        write_library(args.folder)
        print(args.folder)
        return 0
    if args.cmd == "cover":
        write_cover(load_cover(args.config), args.output)
        print(args.output)
        return 0
    if args.cmd == "qa":
        report = run_qa(args.config, args.output, cover_path=args.cover)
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
                run_qa(root / "examples" / "v019" / name, out / name.replace(".json", ""), cover_path=root / "examples" / "v019" / "cover-3x4.json")
            )
        ok = all(item["ok"] for item in reports)
        print(json.dumps({"ok": ok, "reports": [{"ok": r["ok"], "issues": r["issues"], "aspect": r["aspect"]} for r in reports]}, ensure_ascii=False, indent=2))
        return 0 if ok else 1
    return 1
