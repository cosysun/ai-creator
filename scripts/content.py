"""Content Studio: local support for a writing agent. Never calls a model or approves a draft."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

import creator as ws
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
            lines = script_lines(read(other / "script.md"))
            result.append(dict(id=other.name, approved_at=stamp,
                               opening="".join(lines[:3])[:48], closing=lines[-1]))
        except (ValueError, OSError, KeyError, TypeError):
            continue
    return sorted(result, key=lambda x: x["approved_at"], reverse=True)[:3]


def brief(root, p, query):
    title = ws.check(p)["title"]
    methods = json.loads(read(directory(root, "knowledge") / "writing-methods.json"))
    return dict(episode_id=p.name, title=title, recent=recent(root, p.name), materials=matches(root, title + " " + query),
                references=methods, version=ws.fingerprints(p, "script.md"),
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


def evaluate(root, p, script, plan):
    lines = script_lines(script)
    warnings = check_plan(p, plan, lines) + inspect(script)
    seen = {}
    for i, line in enumerate(lines, 1):
        key = clean(line)
        if 21 < len(line) <= 32:
            warnings.append(f"第 {i} 句建议按呼吸停顿拆开")
        if key in seen:
            warnings.append(f"第 {seen[key]}、{i} 句完全重复，请确认是否刻意呼应")
        seen[key] = i
    warnings.extend(assess(lines, recent(root, p.name), plan["evidence"]))
    warnings.extend(f"第 {i} 句超过字幕 32 字限制" for i, line in enumerate(lines, 1) if len(line) > 32)
    stats = metrics(lines)
    count = stats["characters"]
    return dict(**stats, estimated_seconds=[round(count/5.5), round(count/4)],
                warnings=warnings, point=plan["point"], selected=plan["selected"],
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


def save_draft(root, p, raw, plan, expected):
    if ws.fingerprints(p, "script.md") != expected:
        raise ValueError("底稿或资料已变化，重新读取 brief 再合并")
    report = evaluate(root, p, raw, plan)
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
    return dict(version=stem, review=report, approval=ws.approved(p, ws.check(p), "script.md"))


def rehearse(p, raw, baseline):
    if baseline and not re.fullmatch(r"ai-v\d+", baseline):
        raise ValueError("请选择已归档的 AI 稿号")
    path = directory(p, "versions") / (baseline+".md") if baseline else p / "script.md"
    original = read(path)
    report = dict(baseline=baseline or "script.md", baseline_text=original, **compare(original, raw))
    return dict(version=archive(p, "human", raw, report), **report)


def main():
    cli = argparse.ArgumentParser(description="本地写稿准备、审稿和试讲对照")
    sub = cli.add_subparsers(dest="cmd", required=True)
    info = sub.add_parser("brief")
    info.add_argument("--query", default="")
    edit = sub.add_parser("edit")
    edit.add_argument("--plan", type=Path, required=True)
    edit.add_argument("--script", type=Path, required=True)
    edit.add_argument("--save-against", type=Path, help="使用写稿前保存的 brief JSON 更新当前稿")
    talk = sub.add_parser("rehearse")
    talk.add_argument("--spoken", type=Path, required=True)
    talk.add_argument("--baseline")
    material = sub.add_parser("material")
    material.add_argument("--file", type=Path, required=True)
    material.add_argument("--confirmed", action="store_true")
    for command in (info, edit, talk, material):
        command.add_argument("id")
    args = cli.parse_args()
    if args.cmd == "material":
        return remember(ROOT, args.id, json.loads(read(args.file)), args.confirmed)
    p = ws.episode(ROOT, args.id)
    ws.check(p)
    if args.cmd == "brief":
        return brief(ROOT, p, args.query)
    if args.cmd == "rehearse":
        return rehearse(p, read(args.spoken), args.baseline)
    raw, plan = read(args.script), json.loads(read(args.plan))
    if not args.save_against:
        return evaluate(ROOT, p, raw, plan)
    snapshot = json.loads(read(args.save_against))
    if not isinstance(snapshot, dict) or snapshot.get("episode_id") != p.name:
        raise ValueError("请提供本期写作简报")
    return save_draft(ROOT, p, raw, plan, snapshot.get("version"))


if __name__ == "__main__":
    try:
        print(encode(main()), end="")
    except (ValueError, OSError, KeyError) as exc:
        sys.exit("写作工具提示 " + str(exc))
