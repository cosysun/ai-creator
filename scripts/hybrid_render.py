"""Validate references and media before rendering a private hybrid plan."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from production.hybrid import check_plan
import visual
from broll import media_digest

ROOT = Path(__file__).resolve().parents[1]


def verify_library(plan, study, methods):
    index = visual.catalog()
    rows = visual.cards(study, index)
    record = plan["library"]
    matches = {}
    for query in record["visual_query"].split():
        for row in visual.matches(rows, index, query):
            matches[row["id"]] = row["refs"]
    used = set()
    for shot in plan["shots"]:
        ref = shot.get("motion_id")
        if ref not in matches.get(shot.get("study_id"), []):
            raise ValueError(f'{shot["id"]} 未命中案例或动作编号')
        used.add(ref)
    if used != set(record["motion_prompt_ids"]):
        raise ValueError("逐镜采用的编号与查库记录不符")
    available = {json.loads(p.read_text())["id"] for p in methods.glob("*.json")}
    available.update(p.stem for p in methods.glob("*.md") if p.stem != "README")
    if set(record["creative_methods"]) - available or record["review_status"] == "弃用":
        raise ValueError("创作方法不存在或已弃用")


def verify_media(plan, public):
    for shot in plan["shots"]:
        if shot["kind"] == "data-causal":
            if shot["evidence"].get("demo"):
                raise ValueError("正式渲染禁止示例数据")
            continue
        path = (public / shot.get("src", "")).resolve()
        if not path.is_relative_to(public.resolve()) or not path.is_file():
            raise ValueError(f'缺少本地素材 {shot["id"]}')
        sidecar = Path(str(path) + ".json")
        if sidecar.exists() or shot["kind"] in ("stock-hud", "breath"):
            meta = json.loads(sidecar.read_text())
            link = meta.get("hit", {}).get("link", "")
            if meta.get("mock") is not False or not link.startswith("https://"):
                raise ValueError("缺少正式素材记录或混入模拟素材")
            if media_digest(path) != meta.get("sha256"):
                raise ValueError("实拍素材与归属记录不匹配")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--study", required=True, type=Path)
    parser.add_argument("--methods", type=Path, default=ROOT / "knowledge/creative-research/methods")
    parser.add_argument("--public", required=True, type=Path)
    parser.add_argument("--out", type=Path, help="省略时只校验")
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    try:
        errors = check_plan(plan)
        if errors:
            raise ValueError(" / ".join(errors))
        verify_library(plan, args.study, args.methods)
        verify_media(plan, args.public)
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.error(str(exc))
    if args.out:
        with tempfile.TemporaryDirectory() as tmp:
            props = Path(tmp) / "props.json"
            props.write_text(json.dumps({"plan": plan}))
            subprocess.run(["node_modules/.bin/remotion", "render", "src/v023/preview.tsx",
                            "HybridFilm", str(args.out.resolve()), "--props", str(props),
                            "--public-dir", str(args.public.resolve())], cwd=ROOT / "motion", check=True)


if __name__ == "__main__":
    main()
