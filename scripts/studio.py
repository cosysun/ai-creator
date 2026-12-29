"""Episode-scoped content review, recording-first speech and motion production."""

import argparse, hashlib, json, math, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from difflib import unified_diff

import creator as ws
import director
import cinetic
import film_qa as qa
import knowledge_motion as km
import motion_review as mr
import visual_style as style
import minimax_voice as minimax
from lint_script import inspect
from editorial import assess
from narration import (
    FPS,
    RATE,
    MODELS,
    align,
    audio,
    clean,
    parse_srt,
    recognize,
    script_lines,
    srt,
    require_files,
    write_audio,
)

ROOT = ws.ROOT


def read(path):
    return ws.regular(path).read_text(encoding="utf-8-sig")


def digest(path):
    h = hashlib.sha256()
    with ws.regular(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def identifier(name):
    if not name or len(name) > 80 or not ws.ID.fullmatch(name):
        raise ValueError("名称只接受小写英文、数字及单连字符")
    return name


def child(p, folder):
    path = p / folder
    if path.is_symlink() or not path.is_dir():
        raise ValueError(f"请检查本期目录 {folder}")
    return path


def script(p):
    return script_lines(read(p / "script.md"))


def review(p, compare=None):
    lines = script(p)
    size = sum(len(clean(line)) for line in lines)
    raw = read(p / "script.md")
    notes = inspect(raw)
    seen = {}
    for i, s in enumerate(lines, 1):
        key = clean(s)
        if key in seen:
            notes.append(f"第 {i} 句与第 {seen[key]} 句重复，确认是否刻意强调")
        if len(s) > 21:
            notes.append(f"第 {i} 句建议按呼吸分行，字幕过长")
        seen[key] = i
    notes.extend(assess(lines))
    if compare:
        old = script_lines(read(compare))
        delta = list(
            unified_diff(
                old, lines, fromfile="上一稿", tofile="当前稿", lineterm="", n=1
            )
        )
    else:
        delta = []
    return dict(
        revision=delta,
        opening=lines[0],
        closing=lines[-1],
        lines=len(lines),
        characters=size,
        estimated_seconds=[round(size / 5.5, 1), round(size / 4, 1)],
        suggestions=notes,
        approval=ws.approved(p, ws.check(p), "script.md"),
    )


def default_board(lines):
    groups = []
    for i in range(0, len(lines), 3):
        chunk = lines[i : i + 3]
        groups.append(
            dict(
                view="cards",
                count=len(chunk),
                title=re.split("[，。！？；]", chunk[0])[0][:12],
                label=f"第 {i//3+1} 幕",
            )
        )
    return dict(series="科技随手画", issue="01", scenes=groups)


def clone_audio(parent, args, lines):
    # Keep paid results across alignment errors. Never retry ambiguous requests.
    if not args.own_voice or not args.allow_cloud:
        raise ValueError("MiniMax 需要本人授权与云端合成许可 --own-voice --allow-cloud")
    if args.audio:
        raise ValueError("已有整段录音请用默认口播模式，克隆配音不接收录音")
    cfg = minimax.settings()
    body = minimax.request_body(cfg, lines, args.speed)
    request_hash = hashlib.sha256(
        json.dumps([cfg.url, body], sort_keys=True).encode()
    ).hexdigest()
    cache = parent / (".minimax-" + identifier(args.take))
    target = cache / "speech.mp3"
    if cache.exists() or cache.is_symlink():
        child(parent, cache.name)
        if read(cache / "request.sha256") != request_hash:
            raise ValueError("同名合成任务的文案、音色或参数不同，请使用新音轨名")
        if not target.is_file():
            raise ValueError(
                "上次提交结果未知，请先核对 MiniMax 调用记录，必要时换音轨名重试"
            )
        return ws.regular(target), cfg.model
    if args.srt:
        raise ValueError("新合成的时长尚未知，校时 SRT 仅用于恢复已有合成结果")
    if not shutil.which("ffmpeg"):
        raise ValueError("请先安装 FFmpeg")
    require_files(args.models / MODELS["recorded"], "model.int8.onnx", "tokens.txt")
    import numpy, sherpa_onnx, httpx  # check all runtime dependencies before a paid call

    cache.mkdir(mode=0o700)
    (cache / "request.sha256").write_text(request_hash, encoding="ascii")
    raw = minimax.synthesize(cfg, body)
    temp = cache / "speech.part"
    temp.write_bytes(raw)
    temp.rename(target)
    return target, cfg.model


def record(p, args):
    hashes = ws.fingerprints(p, "script.md")
    lines = script(p)
    parent = child(p, "recordings")
    dest = parent / identifier(args.take)
    if dest.exists() or dest.is_symlink():
        raise ValueError("音轨名已存在，请使用新名称")
    mode = args.mode
    words = []
    flags = []
    provider = {}
    if mode == "recorded":
        if not args.audio:
            raise ValueError(
                "优先使用本人整段口播，请指定 --audio。需要克隆时明确选择 --mode clone"
            )
        path = ws.regular(args.audio)
    elif mode == "clone":
        path, model = clone_audio(parent, args, lines)
        provider = {"provider": "minimax", "model": model}
    else:
        raise ValueError("仅支持本人录音或 MiniMax 克隆配音")
    samples = audio(path)
    frames = math.ceil(len(samples) * FPS / RATE)
    if args.srt:
        cues = parse_srt(read(args.srt), lines, frames)
    else:
        words = recognize(audio(path, 16000), args.models / MODELS["recorded"])
        cues, flags = align(lines, words, frames)
    if hashes != ws.fingerprints(p, "script.md"):
        raise ValueError("口播相关文件已变化，放弃本次生成")
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        d = Path(tmp)
        write_audio(d / "audio.wav", samples)
        (d / "captions.srt").write_text(srt(cues), encoding="utf-8")
        ws.save_json(d / "board.json", default_board(lines))
        if words:
            (d / "recognized.txt").write_text(
                "".join(w[0] for w in words) + "\n", encoding="utf-8"
            )
            diff = unified_diff(
                list(clean("".join(lines))), [w[0] for w in words], n=3, lineterm=""
            )
            (d / "asr.diff").write_text("\n".join(diff) + "\n", encoding="utf-8")
        ws.save_json(
            d / "alignment.json",
            dict(
                mode=mode,
                frames=frames,
                fps=FPS,
                hashes=hashes,
                audio_sha256=digest(d / "audio.wav"),
                cues=cues,
                issues=flags,
                recognized=words,
                **provider,
            ),
        )
        d.rename(dest)
    return dict(
        take=args.take,
        mode=mode,
        **provider,
        seconds=round(frames / FPS, 2),
        cues=len(cues),
        issues=flags,
    )


def load_take(p, name):
    d = child(child(p, "recordings"), identifier(name))
    data = json.loads(read(d / "alignment.json"))
    if data["hashes"] != ws.fingerprints(p, "script.md"):
        raise ValueError("稿件或上游资料已变化，请重新对齐")
    if digest(d / "audio.wav") != data["audio_sha256"]:
        raise ValueError("口播音频已变化，请重新对齐")
    return d, data


def timeline(board, cues, frames, mode, preview=True):
    if not isinstance(board, dict) or not isinstance(board.get("scenes"), list):
        raise ValueError("缺少分镜列表")
    fields = {
        "cards": (),
        "checklist": (),
        "chat": ("user", "reply", "tag"),
        "clock": ("mood", "time", "tag"),
        "empty": ("tag", "note"),
        "tool": ("request", "when", "time", "app", "result"),
        "check": ("time", "day", "checks"),
    }
    sizes = {
        "cards": [1, 2, 3, 4],
        "checklist": [1, 2, 3, 4],
        "chat": [3],
        "clock": [1, 2],
        "empty": [4],
        "tool": [4],
        "check": [3],
    }
    pos = 0
    scenes = []
    for i, scene in enumerate(board["scenes"], 1):
        if not isinstance(scene, dict):
            raise ValueError("分镜必须是对象")
        v = scene.get("view")
        count = scene.get("count")
        if (
            not isinstance(v, str)
            or v not in sizes
            or type(count) != int
            or count not in sizes[v]
            or pos + count > len(cues)
        ):
            raise ValueError(f"第 {i} 幕类型或句数无效")
        for key in ("title", "label") + fields[v]:
            if not scene.get(key):
                raise ValueError(f"第 {i} 幕缺少 {key}")
        for key, val in scene.items():
            if key == "checks":
                if (
                    not isinstance(val, list)
                    or len(val) != (2 if v == "check" else count)
                    or not all(isinstance(t, str) and 0 < len(t) <= 12 for t in val)
                ):
                    raise ValueError("清单项目与数量不匹配")
            elif key != "count" and not isinstance(val, str):
                raise ValueError(f"第 {i} 幕的 {key} 应为文本")
        if (
            v == "checklist"
            and not scene.get("checks")
            and any(len(line["text"]) > 10 for line in cues[pos : pos + count])
        ):
            raise ValueError("长句清单需填写 checks 短标签")
        if v == "clock" and (scene["mood"], scene["time"], count) not in [
            ("late", "09:00", 2),
            ("ring", "07:00", 1),
        ]:
            raise ValueError("示例闹钟只支持九点惊醒或七点响铃")
        chunk = cues[pos : pos + count]
        pos += count
        scenes.append(
            {
                **scene,
                "id": f"s{i}",
                "lines": chunk,
                "start": chunk[0]["at"] if i > 1 else 0,
                "stop": cues[pos]["at"] if pos < len(cues) else frames,
            }
        )
    if pos != len(cues) or not scenes:
        raise ValueError("分镜没有覆盖全部口播")
    # Legacy takes are still renderable. Only recorded and clone are accepted for new takes.
    credit = {"recorded": "录音轨", "clone": "AI 克隆配音", "tts": "AI 配音"}[mode]
    if len(str(board.get("series", ""))) > 7 or len(str(board.get("issue", ""))) > 4:
        raise ValueError("栏目名最多 7 字，期号最多 4 位")
    return dict(
        series=str(board.get("series", "科技随手画")),
        issue=str(board.get("issue", "01")),
        frames=frames,
        fps=FPS,
        scenes=scenes,
        credit=("审片预览" if preview else "情景演示") + "　·　" + credit,
    )


def render(p, args):
    take, data = load_take(p, args.take)
    if args.final and ws.approved(p, ws.check(p), "script.md") != "valid":
        raise ValueError("正式导出需要当前脚本的有效确认，可先渲染预览")
    if args.final and data["issues"] and not args.srt:
        raise ValueError("有待校对句，请用 --srt 指定复核后的字幕")
    lines = script(p)
    cues = parse_srt(
        read(args.srt) if args.srt else srt(data["cues"]), lines, data["frames"]
    )
    if any(len(c["text"]) > 32 for c in cues):
        raise ValueError("单句超过 32 字，请分行或拆句并重新校时")
    stage = getattr(args, "stage", None)
    react = getattr(args, "react_stage", None)
    picture = getattr(args, "cinetic", None)
    warnings = []
    if picture:
        stage_hash = cinetic.ENGINE + ":" + digest(picture)
    elif react:
        stage_hash = km.fingerprint(ROOT, react)
        plan = km.load(p, len(cues))
    elif stage:
        stage_hash = digest(stage)
    else:
        board = json.loads(read(args.board or take / "board.json"))
        cut = timeline(board, cues, data["frames"], data["mode"], not args.final)
        warnings = director.board_notes(board, lines)
        if all(scene["view"] == "cards" for scene in board["scenes"]) and not any(
            scene.get("checks") for scene in board["scenes"]
        ):
            if args.final:
                raise ValueError("默认信息卡只用于校时。请提供独立 --board 或 --stage")
            cut["credit"] = cut["credit"].replace("审片预览", "仅供校时")
    design = stage_hash if (stage or react or picture) else board
    # Old previews remain available; only planned, current previews qualify for formal review.
    narrative = None
    motion_basis = None
    if not args.final and (p / mr.NAME).is_file():
        try:
            narrative = mr.load(p, cues, data["frames"])
        except ValueError:
            warnings.append("连续动画计划未完成，本预览不可用于正式送审")
    if narrative is not None:
        motion_basis = mr.basis(narrative, design,
                                 data["audio_sha256"], cues, data["frames"], plan if react else None)
    parent = child(p, "exports")
    dest = parent / identifier(args.output)
    if dest.exists() or dest.is_symlink():
        raise ValueError("导出目录已存在，请换新名称")
    if args.final:
        if not getattr(args, "keyframes", None) or not getattr(args, "maker", "").strip():
            raise ValueError("需要 --keyframes 关键帧样张和 --maker 制作身份")
        book = style.load(p, len(cues))
        narrative = mr.load(p, cues, data["frames"])
        motion_basis = mr.basis(narrative, design,
                                 data["audio_sha256"], cues, data["frames"], plan if react else None)
        voiced_preview = mr.preview(p, getattr(args, "motion_preview", None), motion_basis)
        subject = dict(style=book, maker=args.maker, output=args.output, script=data["hashes"],
                       audio=data["audio_sha256"], cues=cues, keyframes=digest(args.keyframes),
                       design=design, motion=voiced_preview)
        if react:
            subject["knowledge"] = plan
        if picture:
            subject["cinetic"] = cinetic.ENGINE
        expected = qa.packet(subject, qa.VISUAL + style.checks(book) + mr.checks(narrative) + (km.checks(plan) if react else []))
        receipt = parent / (args.output + "-visual.json")
        if getattr(args, "prepare_review", False):
            return qa.prepare(receipt, expected)
        visual = qa.validate(qa.read(receipt), expected, [args.maker])
    elif getattr(args, "prepare_review", False):
        raise ValueError("--prepare-review 需搭配 --final")
    engine = ROOT / "motion"
    cli = engine / "node_modules/.bin/remotion"
    if not picture and not stage and not react and not cli.is_file():
        raise ValueError("请先执行 npm --prefix motion ci")
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        d = Path(temp)
        public = d / "public"
        public.mkdir()
        shutil.copyfile(take / "audio.wav", public / "audio.wav")
        if picture:
            cut = cinetic.compose(picture, d, cues, data["frames"])
            if cinetic.ENGINE + ":" + digest(picture) != stage_hash:
                raise ValueError("Cinetic 画面母版在制作期间改变")
        elif react:
            voice = {"recorded": "录音轨", "clone": "AI 克隆配音", "tts": "AI 配音"}[data["mode"]]
            cut = km.render(ROOT, react, d, public, cues, data["frames"], voice, args.final)
            if km.fingerprint(ROOT, react) != stage_hash or km.load(p, len(cues)) != plan:
                raise ValueError("React 场景或知识演示计划已变化")
        elif stage:
            voice = {"recorded": "录音轨", "clone": "AI 克隆配音", "tts": "AI 配音"}[data["mode"]]
            cut = director.produce(
                stage, d, public, cues=cues, count=data["frames"], audio=public/"audio.wav",
                credit=("情景演示" if args.final else "审片预览") + " · " + voice, full=args.final,
            )
            if digest(stage) != stage_hash:
                raise ValueError("场景代码已变化，未保存")
        else:
            for name in ["ink", "space"]:
                font = engine / "fonts" / f"{name}.ttf"
                if font.is_file():
                    shutil.copyfile(font, public / font.name)
                    cut.setdefault("fonts", []).append(name)
            ws.save_json(d / "timeline.json", cut)
            (d / "captions.srt").write_text(srt(cues), encoding="utf-8")
            opts = [
                str(cli),
                "render",
                "src/index.tsx",
                "Sketch",
                str(d / "film.mp4"),
                "--props=" + str(d / "timeline.json"),
                "--public-dir=" + str(public),
                "--codec=h264",
                "--crf=16",
                "--concurrency=3",
                "--jpeg-quality=95",
            ]
            if not args.final:
                opts.append("--scale=0.6666666666666666")
            subprocess.run(opts, cwd=engine, check=True, stdout=sys.stderr)
        if (
            digest(public / "audio.wav") != data["audio_sha256"]
            or digest(take / "audio.wav") != data["audio_sha256"]
            or data["hashes"] != ws.fingerprints(p, "script.md")
            or (args.final and ws.approved(p, ws.check(p), "script.md") != "valid")
        ):
            raise ValueError("渲染期间源文件已变化，未保存")
        if motion_basis is not None and mr.load(p, cues, data["frames"]) != narrative:
            raise ValueError("动画计划渲染期间已变化")
        if args.final and mr.preview(p, voiced_preview["name"], motion_basis) != voiced_preview:
            raise ValueError("带声预览渲染期间已变化")
        ws.save_json(
            d / "source.json",
            dict(
                take=args.take,
                mode=data["mode"],
                **{k: data[k] for k in ("provider", "model") if k in data},
                final=False, candidate=args.final,
                **(dict(visual=visual, film_sha256=digest(d / "film.mp4"),
                        srt_sha256=digest(d / "captions.srt")) if args.final else {}),
                hashes=data["hashes"],
                audio=data["audio_sha256"],
                **({"cinetic_report_sha256": digest(d / "cinetic/report.json")} if picture else {}),
                issues=data["issues"],
                corrected=bool(args.srt),
                **({"stage_sha256": stage_hash, "renderer": cut["renderer"]} if (stage or react or picture) else {}),
                warnings=warnings,
                **(dict(motion_preview_basis=motion_basis,
                        motion_preview_files={k: mr.sha(d / k) for k in ("film.mp4", "captions.srt")})
                   if not args.final and motion_basis is not None else {}),
            ),
        )
        shutil.rmtree(public)
        d.rename(dest)
    return dict(
        file=str((dest / "film.mp4").relative_to(ROOT)),
        preview=not args.final, final=False, candidate=args.final,
        warnings=warnings,
        issues=data["issues"],
    )


def main():
    cli = argparse.ArgumentParser(description="本地创作与口播制作")
    cmds = cli.add_subparsers(dest="cmd", required=True)
    review_cmd = cmds.add_parser("review")
    review_cmd.add_argument("--compare", type=Path)
    voice = cmds.add_parser("voice")
    start = cmds.add_parser("cinetic", help="由校时音轨创建 Cinetic 本期工程")
    start.add_argument("id")
    start.add_argument("take")
    start.add_argument("name")
    start.add_argument("--kit", action="store_true", help="同时创建 Remotion 套件工程")
    start.add_argument("--srt", type=Path)
    paint = cmds.add_parser("paint", help="执行受信任的本期 Cinetic 源码生成画面")
    paint.add_argument("id")
    paint.add_argument("name")
    paint.add_argument("output")
    paint.add_argument("--renderer", choices=("python", "canvas", "kit"), default="python")
    export = cmds.add_parser("render")
    for c in [review_cmd, voice, export]:
        c.add_argument("id")
    for c in [voice, export]:
        c.add_argument("take")
        c.add_argument("--srt", type=Path)
    voice.add_argument("--mode", choices=("recorded", "clone"), default="recorded")
    voice.add_argument("--models", type=Path, default=ROOT / "models")
    voice.add_argument("--audio", type=Path)
    voice.add_argument(
        "--allow-cloud",
        action="store_true",
        help="允许将本期口播稿提交到 MiniMax 合成，可能产生费用",
    )
    voice.add_argument("--own-voice", action="store_true")
    voice.add_argument("--speed", type=float, default=1.0)
    export.add_argument("output")
    mode = export.add_mutually_exclusive_group()
    mode.add_argument("--cinetic", type=Path, help="使用 Cinetic 画面母版，配音取自本期 take")
    mode.add_argument("--board", type=Path)
    mode.add_argument("--stage", type=Path, help="本期自定义 .mjs 动画，将执行可信本地代码")
    mode.add_argument("--react-stage", type=Path, help="可信的 motion/src 内 TSX 入口")
    export.add_argument("--final", action="store_true")
    export.add_argument("--maker", default="")
    export.add_argument("--keyframes", type=Path)
    export.add_argument("--prepare-review", action="store_true")
    export.add_argument("--motion-preview", help="本期同方案带声预览导出名，正式送审必需")
    for action in ("scan", "release"):
        sub = cmds.add_parser(action)
        sub.add_argument("id")
        sub.add_argument("output")
    args = cli.parse_args()
    try:
        p = ws.episode(ROOT, args.id)
        ws.check(p)
        if args.cmd in ("scan", "release"):
            dest = child(child(p, "exports"), identifier(args.output))
            result = qa.finish(p, dest, args.cmd == "release")
        elif args.cmd == "paint":
            work = child(child(p, "studio"), identifier(args.name))
            result = cinetic.paint(work, args.renderer, work / (identifier(args.output) + ".mp4"))
        elif args.cmd == "cinetic":
            _, data = load_take(p, args.take)
            if args.srt:
                data["cues"] = parse_srt(read(args.srt), script(p), data["frames"])
            result = cinetic.init(child(p, "studio") / identifier(args.name), data, args.kit)
        elif args.cmd == "review":
            result = review(p, args.compare)
        elif args.cmd == "voice":
            result = record(p, args)
        else:
            result = render(p, args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (
        KeyError,
        ValueError,
        RuntimeError,
        ImportError,
        OSError,
        subprocess.CalledProcessError,
    ) as e:
        print(f"制作失败：{e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
