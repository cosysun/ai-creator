"""Local art direction. Never execute atlas.js, generate remotely or approve a film."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from creator import regular
from narration import script_lines

LINK = "https://lhlgithub.github.io/frame-atlas/#style-"
# Original channel briefs, independent of any installed catalogue.
BRIEFS = {
    "106": ("几何图解", "原理 算法 注意力 参数 transformer attention 图表 rag",
            "用平面剪影区分对象，轮廓对齐，唯一高亮色跟随正在变化的量。", "沿轴移动，对照时固定尺度。"),
    "111": ("分层纸雕", "检索 数据库 知识库 文档 rag 上下文 分层 缓存",
            "纸片边缘保留纤维，阴影方向一致，每层只承载一个信息来源。", "逐层揭开，保留上一层作为位置参照。"),
    "211": ("微缩模型", "协作 智能体 agent 机器人 流程 工具 rag",
            "用有重量的微缩模型和可触摸的道具表达交接，保留接触阴影。", "镜头跟随道具交接，结果出现后停稳。"),
    "104": ("空间与尺度", "芯片 算力 数据中心 机房 gpu 能源",
            "用自然侧光和同画面尺度参照，演示性场景标注示意。", "缓慢拉远揭示规模，保持透视连续。"),
    "206": ("概念拼贴", "幻觉 错误 记忆 偏差 睡眠",
            "并置真实物件与抽象切片，用一道错位边缘表现矛盾。", "让错位边缘合拢，停在差异处。"),
    "210": ("手绘推演", "学习 数学 概率 训练 梯度",
            "保留干刷纹理，推演区域保持素净，不给细线加噪点。", "每一步只改变一个变量，保留原始参照。"),
}
DEFAULT_COLORS = ["#F8F4EA", "#182D46", "#DD492A"]


def digest(path):
    return hashlib.sha256(regular(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(regular(path).read_text(encoding="utf8"))


def write_new(path, value):
    with path.open("x", encoding="utf8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")


def catalog(path):
    if not path:
        return {k: {"name": b[0], "keys": [], "colors": DEFAULT_COLORS}
                for k, b in BRIEFS.items()}
    raw = regular(path).read_text(encoding="utf-8-sig")
    match = re.fullmatch(r"\s*const\s+ATLAS\s*=\s*(\[.*\])\s*;?\s*", raw, re.S)
    if not match:
        raise ValueError("仅支持 const ATLAS = JSON 数组")
    out = {}
    for row in json.loads(match[1]):
        key = row["id"]
        if not isinstance(row["name"], str) or not row["name"].strip():
            raise ValueError("缺少画风名称")
        if not re.fullmatch(r"[0-9]+", key) or key in out:
            raise ValueError("画风编号无效或重复")
        if not isinstance(row["colors"], list) or not row["colors"] or not all(
                re.fullmatch("#[0-9A-Fa-f]{6}", c) for c in row["colors"]):
            raise ValueError("色板格式错误")
        if not isinstance(row["keys"], list) or not all(isinstance(t, str) for t in row["keys"]):
            raise ValueError("检索标签格式错误")
        out[key] = {field: row[field] for field in ("name", "keys", "colors")}
        out[key]["en"] = row.get("en", "")
        out[key]["category"] = row.get("category", "")
    if not out:
        raise ValueError("空画风库")
    return out


def search(rows, query):
    terms = query.casefold().split()
    for key, row in rows.items():
        text = " ".join([key, row["name"], row.get("en", ""), row.get("category", ""),
                         *row["keys"]]).casefold()
        if all(t in text for t in terms):
            yield key, row["name"], LINK + key


def brief(key, row):
    if key in BRIEFS:
        return BRIEFS[key]
    # Uncurated entries are discoverable by explicit local tags, not by their scenes.
    return (row["name"], " ".join(row["keys"]), "统一媒介与明暗关系，以轮廓分隔主体和背景。",
            "沿主体动作方向切换画面，保留空间参照。")


def recommend(rows, script, history, preferences):
    ranked = []
    for key in dict.fromkeys([*BRIEFS, *sorted(rows)]):
        if key not in rows:
            continue
        _, terms, _, _ = brief(key, rows[key])
        if key in preferences.get("avoid", []):
            continue
        hits = [t for t in terms.split() if t in script.casefold()]
        if key not in BRIEFS and not hits and key not in preferences.get("prefer", []):
            continue
        repeated = key in history[:3]
        score = 3 * len(hits) + (key in preferences.get("prefer", [])) - 2 * repeated
        ranked.append((score, key, hits, repeated))
    ranked.sort(key=lambda r: -r[0])
    if len(ranked) < 3:
        raise ValueError("可用的频道方向不足三种")
    return ranked[:3]


def plan(episode, folder, atlas, scene, aspect, previous, preferences):
    script = episode / "script.md"
    text = regular(script).read_text(encoding="utf8")
    lines = script_lines(text)
    rows = catalog(atlas)
    history = [read(p).get("art_direction", {}).get("id") for p in previous[:3]]
    if not isinstance(preferences, dict):
        raise ValueError("频道偏好必须是 JSON 对象")
    for field in ("avoid", "prefer"):
        values = preferences.get(field, [])
        if not isinstance(values, list) or not all(isinstance(v, str) and v.isdigit() for v in values):
            raise ValueError("频道偏好须为字符串编号列表")
    ranked = recommend(rows, " ".join(lines), history, preferences)
    colors = preferences.get("colors", DEFAULT_COLORS)
    if not isinstance(colors, list) or len(colors) < 3 or not all(
            re.fullmatch("#[0-9A-Fa-f]{6}", c) for c in colors):
        raise ValueError("频道色板至少提供三个十六进制颜色")
    if not scene.strip():
        raise ValueError("需要具体可见的动作")
    choices = []
    for score, key, hits, repeated in ranked:
        name, _, material, motion = brief(key, rows[key])
        palette = " ".join(colors)
        prompt = (f"{aspect}，{name}，{scene}。{material} 色板 {palette}。左上柔光，主体位于画面中部，"
                  "底部留出字幕空间。无文字、无商标，原创人物。")
        book = {"美术方向": name, "参考画面": LINK + key,
                "色彩与光影": palette + "，左上柔光，高亮只给当前因果对象。",
                "字体与层级": "遵循频道 DESIGN.md，注释低于主体，字幕独立排版。",
                "笔触与材质": material, "人物与场景": scene,
                "数据可视化": "量纲与数据来源同屏，示意图不虚构测量值。",
                "动作与转场": motion, "禁止项": "禁止换角色造型、改变主光方向或遮挡字幕。",
                "段落": [{"场景": scene, "截至句": len(lines), "如何延续风格": motion}]}
        choices.append({"id": key, "score": score, "matches": hits, "recent": repeated,
                        "reference_palette": rows[key]["colors"] if atlas else [],
                        "prompt": prompt, "draft": book})
    folder.mkdir(exist_ok=False)
    write_new(folder / "choices.json", {"script_sha256": digest(script), "aspect": aspect,
              "catalog_sha256": digest(atlas) if atlas else None, "choices": choices})
    return choices


def frame_info(path, aspect):
    regular(path)
    with path.open("rb") as f:
        if f.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError("关键帧须为 PNG")
    width, height = map(int, aspect.split(":"))
    size = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path.resolve())])
    w, h = map(int, size.split(b","))
    if abs(w * height / (h * width) - 1) > 0.02:
        raise ValueError("画幅不符 " + path.name)
    pixels = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror",
              "-i", str(path.resolve()), "-frames:v", "1", "-vf", "scale=32:32",
              "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
    if len(pixels) != 3072:
        raise ValueError("无法解码关键帧")
    return hashlib.sha256(pixels).hexdigest()


def select(episode, folder, key, reason):
    packet = read(folder / "choices.json")
    if packet["script_sha256"] != digest(episode / "script.md"):
        raise ValueError("口播已变化，请重做选样")
    choices = {c["id"]: c for c in packet["choices"]}
    if len(choices) != 3 or not all(re.fullmatch("[0-9]+", k) for k in choices) or key not in choices or not reason.strip():
        raise ValueError("须有三种方向、明确选择和理由")
    hashes = {k: frame_info(folder / (k + ".png"), packet["aspect"]) for k in choices}
    if len(set(hashes.values())) != 3:
        raise ValueError("候选关键帧重复")
    frame = folder / (key + ".png")
    book = choices[key]["draft"]
    if not packet["catalog_sha256"]:
        book["参考画面"] = str(frame.relative_to(episode))
    book["art_direction"] = {"id": key, "reason": reason, "frame": str(frame.relative_to(episode)),
                             "sha256": digest(frame), "script_sha256": packet["script_sha256"],
                             "catalog_sha256": packet["catalog_sha256"], "aspect": packet["aspect"]}
    write_new(episode / "visual-bible.json", book)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    find = sub.add_parser("search")
    find.add_argument("query")
    propose = sub.add_parser("plan")
    local = os.getenv("FRAME_ATLAS_JS")
    for command in (find, propose):
        command.add_argument("--atlas", type=Path, default=local or None)
    propose.add_argument("--scene", required=True)
    propose.add_argument("--aspect", choices=("3:4", "16:9", "9:16"), default="3:4")
    propose.add_argument("--previous", action="append", default=[], type=Path)
    propose.add_argument("--preferences", type=Path)
    pick = sub.add_parser("select")
    pick.add_argument("--id", required=True)
    pick.add_argument("--reason", required=True)
    for command in (propose, pick):
        command.add_argument("episode", type=Path)
        command.add_argument("--round", default="art-01")
    args = parser.parse_args()
    try:
        if args.cmd == "search":
            for row in search(catalog(args.atlas), args.query):
                print(*row)
            return
        if not re.fullmatch("art-[0-9]+", args.round):
            raise ValueError("轮次应为 art-01 等")
        folder = args.episode / args.round
        if folder.is_symlink():
            raise ValueError("拒绝选样目录链接")
        if args.cmd == "plan":
            choices = plan(args.episode, folder, args.atlas, args.scene, args.aspect,
                           args.previous, read(args.preferences) if args.preferences else {})
            for c in choices:
                print(c["id"], c["draft"]["美术方向"], c["matches"], "近期重复" if c["recent"] else "")
        else:
            select(args.episode, folder, args.id, args.reason)
    except (ValueError, OSError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
