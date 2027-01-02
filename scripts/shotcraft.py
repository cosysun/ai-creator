"""Local catalogue and shot decisions. No downloads, uploads or implicit approvals."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "external/video-shotcraft/catalog.json"
UPSTREAM = "https://github.com/Vincentwei1021/video-shotcraft/blob/"
GALLERY = "https://vincentwei1021.github.io/video-shotcraft/"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def index():
    data = read(CATALOG)
    cards = {}
    variants = set()
    for item in data["cards"]:
        card = item["name"]
        if card in cards or not item["variants"] or variants.intersection(item["variants"]):
            raise ValueError("镜头编号重复或缺失")
        variants.update(item["variants"])
        cards[card] = item
    return data["revision"], cards


def search(query, category=None):
    revision, cards = index()
    for name, item in cards.items():
        if category and category not in (item["category"], item["zh"]):
            continue
        terms = " ".join([name, item["zh"], item["category"], item["summary"],
                          item["use"], *item["variants"]]).casefold()
        if all(token in terms for token in query.casefold().split()):
            yield dict(item, recipe=UPSTREAM + revision + "/" + item["source"],
                       previews={k: GALLERY + v for k, v in item["variants"].items()})


def validate(decisions, count):
    revision, cards = index()
    if not isinstance(decisions, dict) or decisions.get("revision") != revision:
        raise ValueError("镜头库版本不匹配")
    shots = decisions.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ValueError("缺少选镜记录")
    last = 0
    for shot in shots:
        if not isinstance(shot, dict) or not all(
            isinstance(shot.get(k), str) and shot[k].strip()
            for k in ("card", "variant", "purpose", "change", "check")
        ):
            raise ValueError("需要卡名、变体、目的、改动和验收动作")
        card = cards.get(shot["card"])
        if not card or shot["variant"] not in card["variants"]:
            raise ValueError("配方与变体不匹配")
        cue = shot.get("cue")
        if type(cue) is not int or not 1 <= cue <= count or cue < last:
            raise ValueError("引用句超出范围或乱序")
        last = cue


def checks(decisions):
    return [f'第{s["cue"]}句 / {s["variant"]}：{s["check"]}' for s in decisions["shots"]] + [
        "关键动作完成后有足够阅读时间，字幕不挡证据",
        "交接点前后主体、数字和单位连续，光效没有引入错误暗示",
        "逐项比对选定变体与实际画面，记录偏差与时间码",
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--category")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    results = list(search(args.query, args.category))
    if not results:
        parser.error("无匹配配方")
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for row in results:
            print(row["zh"], row["name"], row["use"], row["recipe"], sep=" · ")
            for variant, url in row["previews"].items():
                print("  ", variant, url)


if __name__ == "__main__":
    main()
