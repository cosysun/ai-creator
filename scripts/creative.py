"""Review the agent's pitches, without a network service or a second LLM."""
import argparse
import json
import sys
from pathlib import Path
from difflib import SequenceMatcher
from itertools import combinations

import creator as ws
from narration import clean

FIELDS = ("opening", "device", "turn", "ending")


def validate(item):
    if not isinstance(item, dict) or any(
        not isinstance(item.get(k), str) or not clean(item[k]) for k in ("id", *FIELDS)
    ):
        raise ValueError("创意需要 id、opening、device、turn、ending")
    shots = item.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ValueError("每个方案都需要 shots")
    for shot in shots:
        if not isinstance(shot, dict) or not all(
            isinstance(shot.get(k), str) and clean(shot[k])
            for k in ("layout", "action", "line")
        ):
            raise ValueError("镜头需要 layout、action 和 line")
    return item


def history(base, skip=None):
    if base.is_symlink():
        raise ValueError("不读取链接工程目录")
    files = [p / "direction.json" for p in base.iterdir()
             if p.name != skip and not p.is_symlink() and p.is_dir()
             and (p / "direction.json").is_file() and not (p / "direction.json").is_symlink()]
    result = []
    for path in sorted(files, key=lambda f: f.stat().st_mtime_ns, reverse=True)[:10]:
        result.append((path.parent.name, validate(json.loads(ws.regular(path).read_text("utf-8")))))
    return result


def audit(options, previous):
    if not isinstance(options, list) or len(options) != 3:
        raise ValueError("提供三个创意方向")
    if len({validate(o)["id"] for o in options}) != 3:
        raise ValueError("每个创意需要不同的 id")
    notes = []
    for option in options:
        name = option["id"]
        layouts = []
        for n, shot in enumerate(option["shots"], 1):
            layouts.append(clean(shot["layout"]))
            if len(layouts) >= 3 and len(set(layouts[-3:])) == 1:
                notes.append(f"{name} 镜头 {n} 已连续三次使用同一布局")
            if clean(shot["line"]) in clean(shot["action"]):
                notes.append(f"{name} 镜头 {n} 画面描述复述了口播")
    pairs = [(left, right["id"], right) for left, right in combinations(options, 2)]
    pairs += [(opt, ep, item) for opt in options for ep, item in previous]
    for left, label, right in pairs:
        overlap = [key for key in FIELDS if SequenceMatcher(
            None, clean(left[key]), clean(right[key])).ratio() >= .80]
        if overlap:
            notes.append(f'{left["id"]} 与 {label} 相近的字段有 ' + "、".join(overlap))
    return {"compared": [ep for ep, _ in previous], "warnings": notes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pitches", type=Path)
    parser.add_argument("--skip", help="跳过当前工程 ID")
    args = parser.parse_args()
    try:
        data = json.loads(ws.regular(args.pitches).read_text("utf-8"))
        base = ws.ROOT / "episodes"
        result = audit(data, history(base, args.skip) if base.exists() else [])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
