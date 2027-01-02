"""A private shot notebook on top of the pinned Motion Prompt catalog. No network."""
import argparse
import base64
import json
from html import escape
from pathlib import Path

UPSTREAM = Path(__file__).resolve().parents[1] / "external/motion-prompt"
API = UPSTREAM / "api/v1"
GROUPS = {
    "motion": "动作", "motion2": "动作", "camera": "镜头", "camera2": "镜头",
    "photo": "摄影与光影", "artstyle": "美术",
}


def read(path):
    return path.read_text(encoding="utf-8")


def catalog():
    if not (API / "catalog.json").is_file():
        raise ValueError("请先运行 git submodule update --init -- external/motion-prompt")
    return {item["id"]: item for item in json.loads(read(API / "catalog.json"))["elements"]}


def cards(path, index):
    rows = json.loads(read(path))
    if not isinstance(rows, list) or not rows:
        raise ValueError("需要非空案例数组")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or any(not isinstance(row.get(key), str) or not row[key].strip()
                for key in ("id", "source", "cue", "intent", "action", "check", "status")):
            raise ValueError("案例缺少标识、来源、时间、用途、动作、复核或状态")
        if row["id"] in seen or row["status"] not in ("候选", "试用", "弃用"):
            raise ValueError("编号重复或状态无效")
        seen.add(row["id"])
        ids = row.get("refs")
        if not isinstance(ids, list) or not ids or any(
                not isinstance(i, str) or i not in index or index[i]["pack"] not in GROUPS for i in ids):
            raise ValueError(f'{row["id"]} 需要有效的动作、镜头、光影或美术编号')
    return rows


def brief(row, index):
    refs = " / ".join(f'#{i} {index[i]["name"]["zh-Hans"]}' for i in row["refs"])
    return (f'{row["id"]} · {row["intent"]}\n参考 {refs}\n动作 {row["action"]}\n'
            f'复核 {row["check"]}\n沿用本期 DESIGN.md，按实际口播校时。')


def sample(item):
    pack, number = item["pack"], item["id"]
    if pack == "artstyle":
        # The upstream art kit requests the whole image collection. Embed just the chosen asset.
        data = (UPSTREAM / "packs/artstyle/img" / f'style-{item["no"]}.webp').read_bytes()
        return '<img alt="上游风格样张" src="data:image/webp;base64,' + base64.b64encode(data).decode() + '">'
    # Only upstream code runs inside a sandbox. Never interpret notebook text as code.
    kit = read(API / "kit" / (pack + ".js"))
    elem = read(API / "en/e" / (number + ".txt"))
    w, h, cycle = item["width"], item["height"], item["cycle"]
    inner = f"""<style>body{{margin:0;background:#0f1a3d}}canvas{{width:100%;display:block}}</style>
<canvas width="{w}" height="{h}"></canvas><script>
{kit}
{elem}
const canvas=document.querySelector('canvas'), ctx=canvas.getContext('2d');
function draw(t) {{
  ctx.clearRect(0,0,{w},{h}); ctx.save();
  CELLS.find(Boolean)(ctx,{w},{h},(t/1000)%{cycle}); ctx.restore();
  requestAnimationFrame(draw);
}}
requestAnimationFrame(draw);
</script>"""
    return f'<iframe title="Motion Prompt {number}" sandbox="allow-scripts" srcdoc="{escape(inner)}"></iframe>'


def page(rows, index, design):
    parts = [read(Path(__file__).with_name("visual.html")), '<details><summary>频道包装 · DESIGN.md</summary><pre>',
             escape(design), '</pre></details><main>']
    for row in rows:
        parts.append('<article><small>' + escape(" · ".join(row[k] for k in ("id", "status", "cue"))) +
                     '</small><h2>' + escape(row["intent"]) + '</h2><p>' + escape(row["action"]) +
                     '</p><div class="strip">')
        for number in row["refs"]:
            item = index[number]
            parts.append('<section>' + sample(item) + '<b>' + GROUPS[item["pack"]] + ' · #' + number +
                         ' ' + escape(item["name"]["zh-Hans"]) + '</b><details><summary>' +
                         escape(item["name"]["en"]) + ' · 原提示</summary>' +
                         escape(item["ask"]["zh-Hans"]) + '</details></section>')
        parts.append('</div><p>复核 · ' + escape(row["check"]) + '</p><small>' + escape(row["source"]) +
                     '</small><details><summary>取用分镜指令</summary><textarea readonly onclick="this.select()">' +
                     escape(brief(row, index)) + '</textarea></details></article>')
    parts += ['</main><details><summary>Motion Prompt · Shohei Ohtaki · MIT</summary><pre>',
              escape(read(UPSTREAM / "LICENSE") + "\n" + read(UPSTREAM / "THIRD-PARTY-NOTICES.md")),
              '</pre></details>']
    return "".join(parts)


def matches(rows, index, query):
    return [r for r in rows if r["status"] != "弃用" and query.casefold() in
                    (brief(r, index) + " " + " ".join(index[i]["name"]["en"] for i in r["refs"])).casefold()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("--query", help="按用途、编号或中英文名称筛选")
    parser.add_argument("--html", type=Path, help="将筛选结果写进新的本地文件，含同目录 DESIGN.md")
    args = parser.parse_args()
    try:
        index = catalog()
        rows = cards(args.study, index)
        if args.query:
            rows = matches(rows, index, args.query)
        if not rows:
            parser.error("没有匹配的可用案例")
        if args.html:
            html = page(rows, index, read(args.study.with_name("DESIGN.md")))
            with args.html.open("x", encoding="utf-8") as out:
                out.write(html)
        else:
            for row in rows:
                print(row["status"], row["source"], row["cue"], brief(row, index), sep="\n")
    except (ValueError, OSError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
