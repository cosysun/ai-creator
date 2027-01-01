"""Export one reviewed native Motion Prompt cell for a local Remotion study."""
import argparse
import json
from pathlib import Path
from visual import API, UPSTREAM, GROUPS, catalog, read


def module(item):
    pack = item["pack"]
    if pack not in GROUPS or pack == "artstyle":
        raise ValueError("仅支持同步 Canvas 动作、运镜及摄影。美术包请用原生图鉴查看")
    kit = read(API / "kit" / (pack + ".js"))
    cell = read(API / "en/e" / (item["id"] + ".txt"))
    size = json.dumps({k: item[k] for k in ("width", "height", "cycle")})
    notices = read(UPSTREAM / "LICENSE") + "\n" + read(UPSTREAM / "THIRD-PARTY-NOTICES.md")
    return (kit + "\n" + cell + "\nexport default {..." + size + ", draw: CELLS.find(Boolean)};\n"
            + "\n".join("// " + line for line in notices.splitlines()) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.output.suffix != ".mjs":
            parser.error("输出须为新 .mjs 文件")
        result = module(catalog()[args.id])
        with args.output.open("x", encoding="utf-8") as out:
            out.write(result)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
