"""Offline checks for spoken drafts. All findings are prompts for editorial review."""
import re
from difflib import SequenceMatcher
from statistics import median

from narration import clean, script_lines


PERSONAL_EXPERIENCE = re.compile(r"我(自己|亲自|上周|之前|刚刚|昨天|最近|曾经)?(熬夜学|熬夜研究|现在用.{1,10}有一个习惯|平时会|习惯|实测|测试了|试了|做了|发现|用过|用了|亲身|踩过)")


def similarity(a, b):
    a, b = clean(a), clean(b)
    if not a or not b:
        return 0
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def assess(lines, recent=(), evidence=()):
    warnings = []
    first = "".join(lines[:3])[:48]
    if re.search(r"^(大家好[，！!。 ]*)?(你有没有|大家有没有|今天[我咱们]*[来想要]*聊|在当今|随着.{0,10}发展)", first):
        warnings.append("开场可能套用到其他选题，试着从具体动作、数字或原话开始")
    if re.search(r"适合你|看到最后|这期视频|建议收藏|干货满满|带你[一彻]|点赞关注", "".join(lines[:5])):
        warnings.append("开头有预告或引导语，试着直接给出例子")
    for item in recent:
        if similarity(first, item["opening"]) >= .70:
            warnings.append(f"开头与 {item['id']} 接近，检查是否重复同一个切入点")
        if len(clean(lines[-1])) >= 6 and similarity(lines[-1], item["closing"]) >= .76:
            warnings.append(f"收尾与 {item['id']} 接近，考虑改用具体行动或留下判断")
    for i, line in enumerate(lines):
        current = clean(line)
        if PERSONAL_EXPERIENCE.search(line):
            if not any(x["kind"] == "personal" and x["quote"] in line for x in evidence):
                warnings.append(f"第 {i+1} 句有第一人称经历，请核对本人原话或改成假设")
        if re.search(r"一定能|绝对不会|百分之百|100%|彻底解决|永远不会", line):
            warnings.append(f"第 {i+1} 句有绝对化判断，请补适用范围或反例")
        if re.search(r"导致|归功于|多亏|见效|所以证明", line):
            warnings.append(f"第 {i+1} 句出现因果判断，请区分证据、假设和反例")
        if re.search(r"https?://|【(镜头|画面|旁白)|\bF\d{2,}\b|^\d\d:\d\d", line):
            warnings.append(f"第 {i+1} 句疑似含资料或导演指令，移到备注")
        for j in range(max(0, i-3), i):
            prev = clean(lines[j])
            if min(len(prev), len(current)) < 5 or prev == current:
                continue
            short, long = sorted((prev, current), key=len)
            if similarity(prev, current) >= .72 or short in long or (
                short[:2] == long[:2] and short[-3:] == long[-3:] and len(short) >= 6
            ):
                warnings.append(f"第 {j+1}、{i+1} 句措辞相近，复听是否有新信息或刻意呼应")
                break
    return warnings


def metrics(lines):
    lengths = [len(clean(s)) for s in lines]
    return dict(lines=len(lines), characters=sum(lengths), median_length=median(lengths),
                questions=sum(s.endswith(("?", "？")) for s in lines),
                opening=lines[0], closing=lines[-1])


def delivery(text):
    # Strip SRT indices and timings, keeping the original file intact on disk.
    if "-->" in text:
        blocks = re.split(r"\n\s*\n", text.replace("\r", "").strip())
        text = "\n".join(b.split("-->", 1)[1].partition("\n")[2] for b in blocks if "-->" in b)
    return script_lines(text)


def compare(draft, spoken):
    before, after = script_lines(draft), delivery(spoken)
    edits = []
    matcher = SequenceMatcher(None, list(map(clean, before)), list(map(clean, after)), autojunk=False)
    for tag, i, j, k, end in matcher.get_opcodes():
        if tag != "equal":
            edits.append(dict(change=tag, draft=before[i:j], spoken=after[k:end]))
    return dict(draft=metrics(before), spoken=metrics(after), edits=edits,
                note="对照原话区分事实更正、临场改写和转写错误。未自动更新长期风格。")
