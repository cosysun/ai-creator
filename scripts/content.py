"""Content Studio: local support for a writing agent. Never calls a model or approves a draft."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

import creator as ws
import craft
import creative_research as creative
import style_learning as style
import writing_quality as quality
import editorial_desk as desk
from editorial import assess, compare, metrics, similarity
from narration import clean, script_lines
from lint_script import inspect

ROOT = ws.ROOT


def read(path):
    return ws.regular(path).read_text(encoding="utf-8-sig")


def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def directory(base, *parts, create=False):
    for name in parts:
        base = base / name
        if base.is_symlink():
            raise ValueError("拒绝链接目录 " + name)
        if create:
            base.mkdir(exist_ok=True)
    return base


def new_file(path, text):
    with path.open("x", encoding="utf-8") as f:
        f.write(text)


def require(record, *keys):
    if not isinstance(record, dict) or not all(
        isinstance(record.get(k), str) and record[k].strip() for k in keys
    ):
        raise ValueError("缺少有效文字字段 " + ", ".join(keys))


def validate_material(item):
    require(item, "kind", "text", "source", "scope")
    if item["kind"] not in ("experience", "opinion", "style", "avoid"):
        raise ValueError("素材类型须为 experience、opinion、style 或 avoid")
    if not isinstance(item.get("tags"), list) or not item["tags"] or not all(
        isinstance(t, str) and clean(t) for t in item["tags"]
    ):
        raise ValueError("请列出可检索的 tags")


def remember(root, name, item, confirmed):
    if not confirmed:
        raise ValueError("仅在本人明确同意长期留存后使用 --confirmed")
    if not ws.ID.fullmatch(name) or len(name) > 80:
        raise ValueError("素材 ID 无效")
    validate_material(item)
    store = directory(root, "knowledge", "private", "materials", create=True)
    new_file(store / (name + ".json"), encode(dict(item, recorded_at=ws.now())))
    return dict(saved=name, private=True)


def matches(root, query):
    folder = directory(root, "knowledge", "private", "materials")
    ranked = []
    for path in sorted(folder.glob("*.json")):
        if path.is_symlink():
            continue
        item = json.loads(read(path))
        validate_material(item)
        words = {clean(s) for s in item["tags"]}
        hits = sum(tag in clean(query) for tag in words)
        if hits or "通用" in words:
            ranked.append((hits, path.stat().st_mtime_ns, path.stem, item))
    return [dict(item, id=name) for _, _, name, item in sorted(ranked, reverse=True)[:6]]


def methods(root):
    items = json.loads(read(directory(root, "knowledge") / "writing-methods.json"))
    private = directory(root, "knowledge", "private", "references")
    for path in sorted(private.glob("*.json")):
        items.append(json.loads(read(path)))
    for item in items:
        craft.validate_reference(item)
    return items


def add_reference(root, name, item):
    if not ws.ID.fullmatch(name) or len(name) > 80:
        raise ValueError("参考 ID 无效")
    key = craft.validate_reference(item)
    if any(craft.validate_reference(old) == key for old in methods(root)):
        raise ValueError("该作品已有研究记录，请检查旧条目")
    folder = directory(root, "knowledge", "private", "references", create=True)
    new_file(folder / (name + ".json"), encode(dict(item, recorded_at=ws.now())))
    return dict(saved=name, private=True)


def past_structure(other, raw, lines):
    # Only use labels from a matching archived script. Manual / old drafts
    # remain eligible for conservative text-based inference.
    try:
        versions = directory(other, "versions")
        candidates = [f for f in versions.glob("ai-v*.md") if re.fullmatch(r"ai-v[0-9]+", f.stem)]
        for saved in sorted(candidates, key=lambda f: int(f.stem[4:]), reverse=True):
            if read(saved) != raw:
                continue
            plan = json.loads(read(directory(versions, saved.stem) / "report.json"))["plan"]
            chosen = next(a for a in plan["angles"] if a["id"] == plan["selected"])
            return craft.structure(lines, chosen)
    except (StopIteration, OSError, TypeError, KeyError, ValueError, AttributeError):
        pass
    return craft.structure(lines)


def recent(root, skip):
    base = directory(root, "episodes")
    result = []
    for other in base.iterdir():
        if not other.is_dir() or other.is_symlink() or other.name == skip:
            continue
        try:
            data = ws.read_state(other)
            if ws.approved(other, data, "script.md") != "valid":
                continue
            stamp = next(a["at"] for a in reversed(data["approvals"]) if a["artifact"] == "script.md")
            raw = read(other / "script.md")
            lines = script_lines(raw)
            result.append(dict(id=other.name, approved_at=stamp,
                               opening="".join(lines[:3])[:48], closing=lines[-1], **past_structure(other, raw, lines)))
        except (ValueError, OSError, KeyError, TypeError):
            continue
    return sorted(result, key=lambda x: (x["approved_at"], x["id"]), reverse=True)[:10]


def brief(root, p, query, problems=()):
    title = ws.check(p)["title"]
    history = recent(root, p.name)
    reference_items = methods(root)
    ranking = craft.rank_methods(reference_items, title + " " + query)
    return dict(episode_id=p.name, title=title, recent=history, materials=matches(root, title + " " + query),
                **ranking, style_profile=style.profile(root, title + " " + query),
                creative_research=creative.find(root, title + " " + query, problems, reference_items),
                story_choices=craft.AXES, review_prompts=craft.PROMPTS,
                quality_contract=dict(dimensions=quality.DIMENSIONS, roles=sorted(quality.ROLES),
                                      modes=sorted(quality.MODES), cases=quality.cases(root)),
                editorial_desk=dict(roles=desk.ROLES, records=[dict(id=r["id"],role=r["data"]["role"],script_sha=r["data"]["script_sha"]) for r in desk.listing(p,"requests")]),
                story_counts=craft.diversity({"story": {}}, history)["counts"],
                version=ws.fingerprints(p, "script.md"),
                read_next=["research.md", "discussion.md", "decisions.md", "outline.md", "context.md"],
                task="找到本期独有的证据。选择合适的叙事手法并说明舍弃另一个开头的原因。")


def check_plan(p, plan, lines):
    require(plan, "point", "selected", "why")
    options = plan.get("angles")
    if not isinstance(options, list) or not options:
        raise ValueError("至少需要一个切入点")
    seen, notes = {}, []
    for angle in options:
        require(angle, "id", "opening", "question", "detail")
        if not clean(angle["opening"]):
            raise ValueError("开头应有可念的文字")
        if angle["id"] in seen:
            raise ValueError("切入点 ID 重复")
        for other in seen.values():
            for key, label in (("question", "问题"), ("opening", "开头"), ("detail", "例子")):
                if similarity(angle[key], other[key]) >= .74:
                    notes.append(f'{angle["id"]} 与 {other["id"]} 的{label}相近，考虑换一个观察角度')
            if angle.get("story") and angle["story"] == other.get("story"):
                notes.append("两个切入点的叙事标签完全相同，试试让观众做不同的事")
        craft.structure(lines, angle)
        seen[angle["id"]] = angle
    if plan["selected"] not in seen:
        raise ValueError("选中的切入点不存在")
    if len(options) == 1 and not plan.get("fixed"):
        notes.append("只给出一个切入点，除非方向已指定，建议再试另一种问题")
    chosen = seen[plan["selected"]]
    if not clean("".join(lines)).startswith(clean(chosen["opening"])):
        notes.append("本稿起句与选定开头不一致，请更新提案或说明改动")
    evidence = plan.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        raise ValueError("请标出本期的关键事实、个人素材或假设")
    for entry in evidence:
        require(entry, "kind", "quote", "basis")
        kind = entry["kind"]
        if kind not in ("fact", "personal", "hypothesis", "opinion"):
            raise ValueError("未知的依据类型")
        if not any(entry["quote"] in s for s in lines):
            raise ValueError("无法定位口播原句 " + entry["quote"])
        if kind in ("fact", "personal"):
            filename, prefix = ("research.md", "F") if kind == "fact" else ("discussion.md", "D")
            ref = entry.get("ref")
            if not isinstance(ref, str) or not re.fullmatch(prefix + r"\d+", ref) or not re.search(
                r"(?<![A-Za-z0-9])" + ref + r"(?![A-Za-z0-9])", read(p / filename)
            ):
                raise ValueError(f"请先在 {filename} 记录并核对 {prefix} 编号")
    return notes


def evaluate(root, p, script, plan, strict=False, quality_required=False, baseline_case=None):
    lines = script_lines(script)
    warnings = check_plan(p, plan, lines) + inspect(script)
    creative_uses = creative.plan_uses(root, script, plan)
    seen = {}
    for i, line in enumerate(lines, 1):
        key = clean(line)
        if 21 < len(line) <= 32:
            warnings.append(f"第 {i} 句建议按呼吸停顿拆开")
        if key in seen:
            warnings.append(f"第 {seen[key]}、{i} 句完全重复，请确认是否刻意呼应")
        seen[key] = i
    history = recent(root, p.name)
    warnings.extend(assess(lines, history, plan["evidence"]))
    chosen = next(a for a in plan["angles"] if a["id"] == plan["selected"])
    story = craft.diversity(craft.structure(lines, chosen), history)
    warnings.extend(story["warnings"])
    if (strict or quality_required) and set(chosen.get("story", {})) != set(craft.AXES):
        raise ValueError("请为选中切入点填写完整的 story 结构")
    # The v0.8 editorial contract supersedes the older seven review fields.
    # If a legacy review is supplied, do not ignore its unresolved findings.
    if quality_required and "reviews" not in plan and not strict:
        review = dict(status="superseded_by_quality", pending=[])
    else:
        review = craft.review(lines, plan, strict or quality_required)
    baseline = quality.get_case(root, baseline_case)["script"] if baseline_case else read(p / "script.md")
    quality_report = quality.evaluate(script, plan, baseline, quality_required, rejected=bool(baseline_case))
    desk_report = desk.evaluate(p, script, plan, quality_required, high_risk=bool(baseline_case or (plan.get("quality") or {}).get("mode") == "rewrite"))
    warnings.extend(f"第 {i} 句超过字幕 32 字限制" for i, line in enumerate(lines, 1) if len(line) > 32)
    stats = metrics(lines)
    count = stats["characters"]
    return dict(**stats, estimated_seconds=[round(count/5.5), round(count/4)],
                warnings=warnings, narrative=story, desk=review, point=plan["point"], selected=plan["selected"],
                creative_uses=creative_uses, quality=quality_report, editorial_desk=desk_report,
                why=plan["why"], note="已检查引用位置和编号，仍需逐条核实来源是否支持判断。")


def swap(path, content):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".writing-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(content)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def archive(p, prefix, raw, report, update=False):
    folder = directory(p, "versions", create=True)
    number = max([int(x.stem.split("-v")[-1]) for x in folder.glob(prefix+"-v*.md")
                  if re.fullmatch(prefix+r"-v\d+", x.stem)] or [0]) + 1
    stem = f"{prefix}-v{number:03}"
    path = folder / (stem + ".md")
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        dest = Path(tmp)
        new_file(dest / "report.json", encode(report))
        if update:
            for filename in ("script.md", "script-notes.md"):
                (dest / ("previous-" + filename)).write_bytes(ws.regular(p / filename).read_bytes())
        # Never replace an existing archive or a hand-written version.
        bundle = folder / stem
        if bundle.exists() or bundle.is_symlink():
            raise ValueError("版本目录已存在")
        new_file(path, raw)
        dest.rename(bundle)
    return stem


def save_draft(root, p, raw, plan, expected, strict=False, quality_required=False, baseline_case=None, candidate_only=False):
    if ws.fingerprints(p, "script.md") != expected:
        raise ValueError("底稿或资料已变化，重新读取 brief 再合并")
    report = evaluate(root, p, raw, plan, strict, quality_required, baseline_case)
    if candidate_only:
        stem = archive(p, "candidate", raw, dict(plan=plan, review=report))
        return dict(version=stem, candidate_only=True, review=report, approval=ws.approved(p, ws.check(p), "script.md"))
    notes = read(p / "script-notes.md")
    stem = archive(p, "ai", raw, dict(plan=plan, review=report), update=True)
    section = [f"## {stem} · {plan['point']}", plan["why"]]
    for entry in plan["evidence"]:
        label = entry.get("ref") or entry["kind"]
        section.append(f"- [{label}] 「{entry['quote']}」 {entry['basis']}")
    if ws.fingerprints(p, "script.md") != expected:
        raise ValueError(f"写作期间源文件变化，仅保留 {stem} 归档")
    new_notes = (notes.rstrip() + "\n\n" + "\n".join(section) + "\n").encode()
    swap(p / "script-notes.md", new_notes)
    try:
        swap(p / "script.md", raw.encode())
    except OSError:
        if (p / "script-notes.md").read_bytes() == new_notes:
            swap(p / "script-notes.md", (p/"versions"/stem/"previous-script-notes.md").read_bytes())
        raise
    result = dict(version=stem, review=report, approval=ws.approved(p, ws.check(p), "script.md"))
    if report["creative_uses"]:
        result["creative_trials"] = creative.apply_plan(root, p.name, stem, report["creative_uses"])
    return result


def learn(root, selectors):
    takes, excluded = [], []
    for selector in dict.fromkeys(selectors):
        match = re.fullmatch(r"([a-z0-9-]+)/(human-v[0-9]+)", selector)
        if not match:
            raise ValueError("试讲编号格式为 工程ID/human-v001")
        name, version = match.groups()
        folder = directory(ws.episode(root, name), "versions")
        report = json.loads(read(directory(folder, version) / "report.json"))
        if report.get("source") not in ("recorded", "author"):
            excluded.append(selector)
            continue
        takes.append((name, version, report["baseline_text"], read(folder / (version + ".md"))))
    return dict(excluded=excluded, candidates=craft.patterns(takes),
                note="只对比指定原话。请排除转写错误和事实更正，候选改法未经确认不会写入偏好。")


def rehearse(p, raw, baseline, source="unknown"):
    if source not in ("recorded", "author", "clone", "unknown"):
        raise ValueError("未知的试讲来源")
    if baseline and not re.fullmatch(r"ai-v\d+", baseline):
        raise ValueError("请选择已归档的 AI 稿号")
    path = directory(p, "versions") / (baseline+".md") if baseline else p / "script.md"
    original = read(path)
    report = dict(source=source, baseline=baseline or "script.md", baseline_text=original, **compare(original, raw))
    return dict(version=archive(p, "human", raw, report), **report)


def main():
    cli = argparse.ArgumentParser(description="本地写稿准备、审稿和试讲对照")
    sub = cli.add_subparsers(dest="cmd", required=True)
    info = sub.add_parser("brief")
    info.add_argument("--query", default="")
    info.add_argument("--problem", action="append", choices=creative.PROBLEMS, default=[])
    edit = sub.add_parser("edit")
    edit.add_argument("--plan", type=Path, required=True)
    edit.add_argument("--script", type=Path, required=True)
    edit.add_argument("--save-against", type=Path, help="使用写稿前保存的 brief JSON 更新当前稿")
    edit.add_argument("--require-review", action="store_true", help="检查完整叙事标签和七项审稿意见")
    edit.add_argument("--require-quality", action="store_true", help="检查 v0.8 质量复核；覆盖当前稿时默认开启")
    edit.add_argument("--draft-only", action="store_true", help="只归档候选稿，不覆盖当前稿、不创建方法应用")
    edit.add_argument("--baseline-case", help="已被否定的私有失败案例，强制重写")
    qi = sub.add_parser("quality-inspect", help="只读逐句定位、稿件哈希及质量提示")
    qi.add_argument("--script", type=Path, required=True)
    qi.add_argument("--plan", type=Path)
    qi.add_argument("--baseline", type=Path)
    qi.add_argument("--baseline-case")
    qc = sub.add_parser("quality-case", help="私有保存真实失败稿和实际反馈，不进入个人风格")
    qc.add_argument("id")
    qc.add_argument("--script", type=Path, required=True)
    qc.add_argument("--feedback", required=True)
    qc.add_argument("--source", choices=("ai", "author", "unknown"), required=True)
    qc.add_argument("--problem", action="append", choices=quality.PROBLEMS, required=True)
    sub.add_parser("quality-cases")
    qs = sub.add_parser("quality-show")
    qs.add_argument("id")
    dr = sub.add_parser("desk-open", help="创建只含候选稿和受众的独立冷读包")
    dr.add_argument("id")
    dr.add_argument("request")
    dr.add_argument("--script", type=Path, required=True)
    dr.add_argument("--role", choices=desk.ROLES, required=True)
    dr.add_argument("--audience", required=True)
    dr.add_argument("--prior-review")
    ds = sub.add_parser("desk-submit", help="归档实际编辑返回的意见与宿主回执")
    ds.add_argument("id")
    ds.add_argument("review")
    ds.add_argument("--file", type=Path, required=True)
    dl = sub.add_parser("desk-list")
    dl.add_argument("id")
    dv = sub.add_parser("desk-show")
    dv.add_argument("id")
    dv.add_argument("kind", choices=("requests", "reviews"))
    dv.add_argument("record")
    study = sub.add_parser("reference")
    study.add_argument("--file", type=Path, required=True)
    training = sub.add_parser("learn")
    training.add_argument("takes", nargs="+")
    talk = sub.add_parser("rehearse")
    talk.add_argument("--source", choices=("recorded", "author", "clone", "unknown"), default="unknown")
    talk.add_argument("--spoken", type=Path, required=True)
    talk.add_argument("--baseline")
    material = sub.add_parser("material")
    material.add_argument("--file", type=Path, required=True)
    material.add_argument("--confirmed", action="store_true")
    capture = sub.add_parser("style-capture", help="归档明确提供的原文或导入既有试讲")
    input_kind = capture.add_mutually_exclusive_group(required=True)
    input_kind.add_argument("--file", type=Path)
    input_kind.add_argument("--take", help="工程ID/human-v001，沿用既有来源")
    capture.add_argument("--source", choices=style.SOURCES)
    capture.add_argument("--origin", help="对话原话/文件或可核对来源位置")
    capture.add_argument("--episode")
    capture.add_argument("--baseline-file", type=Path)
    sub.add_parser("style-list", help="查看私有材料及候选状态")
    assess_style = sub.add_parser("style-inspect", help="只读原话、表达提示与改稿差异")
    assess_style.add_argument("id")
    proposal = sub.add_parser("style-propose", help="保存有原话依据的待确认候选")
    proposal.add_argument("id")
    proposal.add_argument("--file", type=Path, required=True)
    decision = sub.add_parser("style-decide", help="按本人明确决定接受、拒绝或停用")
    decision.add_argument("id")
    decision.add_argument("--decision", choices=("accept", "reject", "retire"), required=True)
    decision.add_argument("--note", required=True)
    decision.add_argument("--confirmed", action="store_true")
    for action in ("creative-study", "creative-method", "creative-apply", "creative-feedback"):
        cmd = sub.add_parser(action)
        cmd.add_argument("id")
        cmd.add_argument("--file", type=Path, required=True)
    discovery = sub.add_parser("creative-find", help="按表达问题和主题检索方法")
    discovery.add_argument("--query", default="")
    discovery.add_argument("--problem", choices=creative.PROBLEMS, action="append", default=[])
    sub.add_parser("creative-library", help="查看作品、方法和实际应用记录")
    show = sub.add_parser("creative-show")
    show.add_argument("kind", choices=creative.KINDS)
    show.add_argument("id")
    for command in (info, edit, talk, material, study):
        command.add_argument("id")
    args = cli.parse_args()
    if args.cmd.startswith("desk-"):
        p = ws.episode(ROOT, args.id)
        ws.check(p)
        if args.cmd == "desk-open":
            return desk.request(p, args.request, read(args.script), args.role, args.audience, args.prior_review)
        if args.cmd == "desk-submit":
            return desk.submit(p, args.review, json.loads(read(args.file)))
        if args.cmd == "desk-show":
            return desk.get(p, args.kind, args.record)
        return {k: desk.listing(p, k) for k in ("requests", "reviews")}
    if args.cmd == "quality-inspect":
        if args.baseline and args.baseline_case:
            cli.error("只能选择一种底稿来源")
        baseline = (quality.get_case(ROOT, args.baseline_case)["script"] if args.baseline_case
                    else read(args.baseline) if args.baseline else "")
        return quality.inspect_candidate(read(args.script), json.loads(read(args.plan)).get("evidence", []) if args.plan else [], baseline)
    if args.cmd == "quality-case":
        return quality.capture_case(ROOT, args.id, read(args.script), args.feedback, args.source, args.problem)
    if args.cmd == "quality-cases":
        return quality.cases(ROOT)
    if args.cmd == "quality-show":
        return quality.get_case(ROOT, args.id)
    if args.cmd in ("creative-study", "creative-method", "creative-apply", "creative-feedback"):
        fn = {"creative-study": creative.study, "creative-method": creative.method,
              "creative-apply": creative.apply, "creative-feedback": creative.feedback}[args.cmd]
        result = fn(ROOT, args.id, json.loads(read(args.file)))
        return dict(id=result["id"], fingerprint=result["fingerprint"], private=True,
                    **({"script_sha": result["data"]["script_sha"]} if "script_sha" in result["data"] else {}))
    if args.cmd == "creative-find":
        return creative.find(ROOT, args.query, args.problem, methods(ROOT))
    if args.cmd == "creative-library":
        return creative.library(ROOT)
    if args.cmd == "creative-show":
        return creative.payload(ROOT, args.kind, args.id)
    if args.cmd == "style-capture":
        if args.take:
            if any((args.source, args.origin, args.episode, args.baseline_file)):
                cli.error("--take 沿用原始记录，不能重新声明来源或基线")
            return style.capture_take(ROOT, args.take)
        if not args.source or not args.origin:
            cli.error("--file 需要 --source 和 --origin")
        return style.capture(ROOT, read(args.file), args.source, args.origin, args.episode,
                             read(args.baseline_file) if args.baseline_file else None)
    if args.cmd == "style-list":
        return style.listing(ROOT)
    if args.cmd == "style-inspect":
        return style.evaluate_sample(ROOT, args.id)
    if args.cmd == "style-propose":
        return style.propose(ROOT, args.id, json.loads(read(args.file)))
    if args.cmd == "style-decide":
        return style.decide(ROOT, args.id, args.decision, args.confirmed, args.note)
    if args.cmd == "reference":
        return add_reference(ROOT, args.id, json.loads(read(args.file)))
    if args.cmd == "learn":
        return learn(ROOT, args.takes)
    if args.cmd == "material":
        return remember(ROOT, args.id, json.loads(read(args.file)), args.confirmed)
    p = ws.episode(ROOT, args.id)
    ws.check(p)
    if args.cmd == "brief":
        return brief(ROOT, p, args.query, args.problem)
    if args.cmd == "rehearse":
        result = rehearse(p, read(args.spoken), args.baseline, args.source)
        if args.source in {"author", "recorded"}:
            # The rehearsal archive is already safe; a capture issue must not
            # lose it or falsely claim that style material was saved.
            try:
                result["style_sample"] = style.capture_take(ROOT, p.name + "/" + result["version"])
            except (ValueError, OSError, KeyError, TypeError) as exc:
                result["style_capture_error"] = str(exc)
        return result
    raw, plan = read(args.script), json.loads(read(args.plan))
    if args.draft_only and not args.save_against:
        cli.error("--draft-only 需要 --save-against 才能归档")
    if not args.save_against:
        return evaluate(ROOT, p, raw, plan, args.require_review, args.require_quality, args.baseline_case)
    snapshot = json.loads(read(args.save_against))
    if not isinstance(snapshot, dict) or snapshot.get("episode_id") != p.name:
        raise ValueError("请提供本期写作简报")
    return save_draft(ROOT, p, raw, plan, snapshot.get("version"), args.require_review,
                      args.require_quality or not args.draft_only, args.baseline_case, args.draft_only)


if __name__ == "__main__":
    try:
        print(encode(main()), end="")
    except (ValueError, OSError, KeyError) as exc:
        sys.exit("写作工具提示 " + str(exc))
