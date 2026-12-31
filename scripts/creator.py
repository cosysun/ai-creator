#!/usr/bin/env python3
"""Local workspace commands; never call models or external apps."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("context.md", "decisions.md", "discussion.md", "research.md",
            "outline.md", "script.md", "script-notes.md", "recording-plan.md",
            "studio-handoff.md", "review.md")
SCRIPT_DEPS = ("script.md", "research.md", "outline.md", "decisions.md", "script-notes.md")
GATES = {"script.md": SCRIPT_DEPS,
         "recording-plan.md": SCRIPT_DEPS + ("recording-plan.md",)}
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def episode(root, name, exists=True):
    if not isinstance(name, str) or len(name) > 80 or not ID.fullmatch(name):
        raise ValueError("ID 仅允许小写字母、数字、单连字符，最多 80 字符")
    base = root / "episodes"
    if base.is_symlink():
        raise ValueError("不允许 episodes 为符号链接")
    p = base / name
    if p.is_symlink() or (exists and not p.is_dir()):
        raise ValueError(f"无有效工程：{name}")
    return p


def regular(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"缺少普通文件或拒绝链接：{path.name}")
    return path


def save_json(path, data):
    if path.is_symlink():
        raise ValueError("拒绝写入状态链接")
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".state-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def new(root, name, title):
    p = episode(root, name, False)
    if not title.strip():
        raise ValueError("标题不能为空")
    if p.exists():
        raise ValueError("工程已存在，不覆盖")
    p.parent.mkdir(exist_ok=True)
    # Reserve destination; only clean up our newly created folder.
    p.mkdir()
    try:
        shutil.copytree(root / "templates" / "episode", p, dirs_exist_ok=True)
        stamp = now()
        save_json(p / "state.json", dict(schema_version=1, episode_id=name,
            title=title.strip(), created_at=stamp, updated_at=stamp, approvals=[]))
    except Exception:
        shutil.rmtree(p)
        raise
    return p


def read_state(p):
    data = json.loads(regular(p / "state.json").read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1 or data.get("episode_id") != p.name:
        raise ValueError("状态 schema_version 或工程 ID 不一致")
    for key in ("title", "created_at", "updated_at"):
        if not isinstance(data.get(key), str) or not data[key]:
            raise ValueError(f"无效字段：{key}")
    if not isinstance(data.get("approvals"), list):
        raise ValueError("approvals 必须为列表")
    for entry in data["approvals"]:
        if (not isinstance(entry, dict) or entry.get("artifact") not in GATES
            or not isinstance(entry.get("note"), str)
            or not isinstance(entry.get("at"), str)
            or not isinstance(entry.get("hashes"), dict)
            or set(entry["hashes"]) != set(GATES[entry["artifact"]])
            or any(not isinstance(h, str) or not re.fullmatch("[a-f0-9]{64}", h)
                   for h in entry["hashes"].values())):
            raise ValueError("批准记录格式不合法")
    return data


def fingerprints(p, artifact):
    return {name: hashlib.sha256(regular(p / name).read_bytes()).hexdigest()
            for name in GATES[artifact]}


def approved(p, data, artifact):
    records = [a for a in data["approvals"] if a["artifact"] == artifact]
    if not records:
        return "missing"
    try:
        current = fingerprints(p, artifact)
    except ValueError:
        return "stale"
    return "valid" if records[-1]["hashes"] == current else "stale"


def substantive(root, p, artifact):
    raw = regular(p / artifact).read_text(encoding="utf-8").strip()
    template = (root / "templates" / "episode" / artifact).read_text(encoding="utf-8").strip()
    content = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    content = "\n".join(line for line in content.splitlines() if not line.lstrip().startswith("#")).strip()
    return bool(content) and raw != template


def approve(root, name, artifact, note):
    p = episode(root, name)
    data = read_state(p)
    if artifact not in GATES or not note.strip():
        raise ValueError("必须提供受支持产物和真实用户确认说明")
    if not substantive(root, p, artifact):
        raise ValueError("不能批准空白模板")
    if artifact == "recording-plan.md" and approved(p, data, "script.md") != "valid":
        raise ValueError("正式录制计划必须基于有效批准的脚本")
    stamp = now()
    data["approvals"].append(dict(artifact=artifact, at=stamp, note=note.strip(),
                                  hashes=fingerprints(p, artifact)))
    data["updated_at"] = stamp
    save_json(p / "state.json", data)


def check(p):
    data = read_state(p)
    for name in REQUIRED:
        regular(p / name).read_text(encoding="utf-8")
    return data


def status(p):
    data = check(p)
    production = {}
    for folder, marker in [("recordings", "alignment.json"), ("exports", "source.json")]:
        directory = p / folder
        if directory.is_dir() and not directory.is_symlink():
            results = {}
            for item in sorted(directory.iterdir()):
                if item.is_symlink() or not item.is_dir() or not (item / marker).is_file():
                    continue
                try:
                    meta = json.loads(regular(item / marker).read_text(encoding="utf-8"))
                    results[item.name] = dict(
                        script="current" if meta["hashes"] == fingerprints(p, "script.md") else "stale",
                        mode=meta["mode"], review_items=len(meta["issues"]),
                        **{k: meta[k] for k in ("provider", "model") if k in meta},
                        **({"final": meta["final"]} if folder == "exports" else {}))
                except (ValueError, KeyError, TypeError, OSError):
                    results[item.name] = {"error": "制作记录损坏"}
            if results:
                production[folder] = results
    return dict(episode_id=p.name, title=data["title"], updated_at=data["updated_at"],
                production=production,
                approvals={a: approved(p, data, a) for a in GATES})


def main(argv=None):
    parser = argparse.ArgumentParser(description="ai-creator 文件工作空间")
    sub = parser.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new"); n.add_argument("id"); n.add_argument("--title", required=True)
    s = sub.add_parser("status"); s.add_argument("id", nargs="?")
    c = sub.add_parser("check"); c.add_argument("id")
    a = sub.add_parser("approve"); a.add_argument("id"); a.add_argument("artifact", choices=GATES); a.add_argument("--note", required=True)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "new":
            print(new(ROOT, args.id, args.title).relative_to(ROOT))
        elif args.cmd == "approve":
            approve(ROOT, args.id, args.artifact, args.note)
            print("已记录用户确认声明（不代表真实授权已自动核验）")
        elif args.cmd == "check":
            check(episode(ROOT, args.id)); print("文件与状态格式检查通过")
        elif args.id:
            print(json.dumps(status(episode(ROOT, args.id)), ensure_ascii=False, indent=2))
        else:
            base = ROOT / "episodes"
            if base.is_symlink():
                raise ValueError("拒绝 episodes 链接")
            results = []
            for p in sorted(base.iterdir()):
                if p.is_dir() and not p.is_symlink() and (p / "state.json").exists():
                    try:
                        results.append(status(episode(ROOT, p.name)))
                    except (ValueError, OSError) as e:
                        results.append({"episode_id": p.name, "error": str(e)})
            print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
