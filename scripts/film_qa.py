"""Local review packets. A pass attests review, never inferred from a scan."""
import hashlib
import json
import subprocess
import shutil
from pathlib import Path

import creator as ws
import cinetic
import visual_style as style
import knowledge_motion as km
import motion_review as mr

VISUAL = ["关键知识点的可见推理与静音理解", "配音逐句试听", "构图层次与手机可读性", "视觉解释与叙事变化", "重音停顿与动作", "返工复核"]
FILM = ["关键知识点的实际动画是否讲清", "全片连续观看与逐句听校", "字幕断句错字与音画同步", "数字图表与事实", "遮挡安全区与闪烁", "节奏与视觉重复", "异常时间码逐项处置", "返工复核"]


def sha(path):
    h = hashlib.sha256()
    with ws.regular(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(ws.regular(path).read_text(encoding="utf8"))


def packet(subject, checks):
    stamp = hashlib.sha256(json.dumps(subject, sort_keys=True).encode()).hexdigest()
    result = dict(subject=subject, fingerprint=stamp, reviewer="", run_ref="",
                  verdict="pending", issues=[], evidence=dict.fromkeys(checks, ""))
    if subject.get("cinetic"):
        result["cinetic"] = cinetic.form()
        result["evidence"].update(dict.fromkeys(cinetic.rubric() + cinetic.LOCAL, ""))
    return result


def prepare(path, form):
    with path.open("x", encoding="utf8") as out:
        json.dump(form, out, ensure_ascii=False, indent=2)
    return dict(review=str(path), status="pending")


def validate(form, expected, excluded):
    if not isinstance(form, dict) or any(form.get(k) != expected[k] for k in ("subject", "fingerprint")):
        raise ValueError("审查对象不符或已变化，请重新送审")
    if "cinetic" in expected:
        cinetic.check(form)
    if form.get("verdict") != "pass" or form.get("issues") != []:
        raise ValueError("未通过审查，请处理遗留问题")
    evidence = form.get("evidence")
    if not isinstance(evidence, dict) or any(
        not isinstance(x, str) or not x.strip()
        for x in [form.get("reviewer"), form.get("run_ref"),
                  *(evidence.get(k) for k in expected["evidence"])]
    ):
        raise ValueError("缺少审查身份、回执或逐项证据")
    comparisons = [k for k in expected["evidence"] if k.startswith(("切换 ", "全片与参考", "开头与结尾", "连续动作 "))]
    if "cinetic" in expected:
        comparisons += cinetic.rubric() + cinetic.LOCAL
    observations = {"".join(evidence[k].split()).casefold() for k in comparisons}
    if len(observations) != len(comparisons):
        raise ValueError("请逐组说明画面差异，不能重复使用同一评语")
    if form["reviewer"].strip().casefold() in {x.strip().casefold() for x in excluded}:
        raise ValueError("必须由独立人员或 Agent 审查")
    return form


def scan(path):
    path = str(Path(path).resolve(strict=True))
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration,width,height",
        "-of", "json", path]))
    streams = {s["codec_type"]: s for s in info["streams"]}
    if not {"audio", "video"} <= streams.keys():
        raise ValueError("缺少音轨或画面")
    log = subprocess.run([
        "ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror", "-i", path,
        "-map", "0:v:0", "-map", "0:a:0", "-vf",
        "blackdetect=d=0.4,freezedetect=n=-50dB:d=3",
        "-af", "silencedetect=n=-45dB:d=1.5", "-f", "null", "-"
    ], capture_output=True, text=True, check=True).stderr
    return dict(streams=streams, events=[line.split("] ", 1)[-1] for line in log.splitlines()
                                         if any(k in line for k in ("black_start:", "freeze_", "silence_"))] + mr.scan(path))


def finish(p, dest, release=False):
    meta = read(dest / "source.json")
    if not meta.get("candidate") or meta["hashes"] != ws.fingerprints(p, "script.md") or (
        ws.approved(p, ws.check(p), "script.md") != "valid"
    ):
        raise ValueError("需要已确认的当前稿及通过视觉审查的候选片")
    visual = meta["visual"]
    subject = visual["subject"]
    is_cinetic = str(meta.get("renderer", "")).startswith("cinetic-")
    if is_cinetic or "cinetic" in subject or str(subject.get("design", "")).startswith("cinetic-"):
        if not (is_cinetic and subject.get("cinetic") == meta["renderer"] == cinetic.ENGINE
                and subject["design"] == meta["stage_sha256"]):
            raise ValueError("Cinetic 制作版本或视觉回执不一致")
    book = style.load(p, len(subject["cues"]))
    if subject.get("style") != book:
        raise ValueError("视觉手册已变化或旧片缺少手册，请重新送审")
    extra = style.checks(book)
    motion = subject.get("motion")
    if not motion:
        raise ValueError("旧候选缺少带声连续动画预审，请重新送审")
    basis = motion["basis"]
    plan = mr.load(p, subject["cues"], basis["frames"])
    current_basis = mr.basis(plan, subject["design"], subject["audio"], subject["cues"], basis["frames"], subject.get("knowledge"))
    if mr.preview(p, motion["name"], current_basis) != motion:
        raise ValueError("连续动画计划或预览已变化，请重新送审")
    extra += mr.checks(plan)
    if "knowledge" in subject:
        plan = km.load(p, len(subject["cues"]))
        if plan != subject["knowledge"]:
            raise ValueError("知识演示计划已变化，请重新送审")
        extra += km.checks(plan)
    validate(visual, packet(subject, VISUAL + extra), [subject["maker"]])
    film = dest / "film.mp4"
    files = {name: sha(dest / name) for name in ("film.mp4", "captions.srt", "source.json")}
    if files["film.mp4"] != meta["film_sha256"] or files["captions.srt"] != meta["srt_sha256"]:
        raise ValueError("成片或字幕已变化")
    if is_cinetic:
        files["cinetic/report.json"] = sha(dest / "cinetic/report.json")
        if meta.get("cinetic_report_sha256") != files["cinetic/report.json"]:
            raise ValueError("Cinetic 候选片报告已变化")
        extra += cinetic.LOCAL + ["Cinetic 审片报告与逐帧异常处置"]
    review = dest / "film-review.json"
    report = dest / "scan.json"
    if not release:
        result = scan(film)
        if "art_direction" in book:
            result["art_samples"] = style.sample_style(p, book, subject["cues"], film)
        if sha(film) != files["film.mp4"]:
            raise ValueError("扫描期间影片变化")
        if report.exists() or report.is_symlink():
            raise ValueError("已有扫描记录")
        result["comparisons"] = {}
        for i, times in enumerate(style.pairs(book, subject["cues"])):
            name = f"style-{i:03}.png"
            style.contact(film, times, dest / name)
            result["comparisons"][name] = dict(seconds=times, sha256=sha(dest / name))
        ws.save_json(report, result)
    comparisons = read(report)["comparisons"]
    for i, times in enumerate(style.pairs(book, subject["cues"])):
        name = f"style-{i:03}.png"
        if comparisons.get(name) != dict(seconds=list(times), sha256=sha(dest / name)):
            raise ValueError("跨场景对照图已变化")
    files["scan.json"] = sha(report)
    flags = [e for e in read(report)["events"] if "_start:" in e]
    expected = packet(files, FILM + flags + extra)
    if not release:
        return prepare(review, expected)
    qa = validate(read(review), expected, [visual["subject"]["maker"], visual["reviewer"]])
    if qa["run_ref"] == visual["run_ref"]:
        raise ValueError("终审需要单独的回执")
    output = dest / "approved.mp4"
    with film.open("rb") as src, output.open("xb") as dst:
        shutil.copyfileobj(src, dst)
    if sha(output) != files["film.mp4"]:
        output.unlink()
        raise ValueError("交付文件变化")
    meta.update(final=True, film_review=qa)
    ws.save_json(dest / "source.json", meta)
    return dict(file=str(output), final=True)


if __name__ == "__main__":
    import sys
    print(json.dumps(scan(sys.argv[1]), ensure_ascii=False, indent=2))
