#!/usr/bin/env python3
"""Heuristic Chinese oral-script feedback; not a pass/fail style classifier."""
import argparse
from collections import defaultdict
import re
from pathlib import Path


# These are review signals, never a list of forbidden phrases. A disclosure
# may be essential to an audience's understanding of the evidence.
AUDIT_PROCESS = re.compile(
    r"待(?:补)?核(?:查|实|对)?|还(?:没|未)核(?:到|实|对)|"
    r"逐字稿.{0,8}(?:没|未)核|触发条件.{0,8}待|"
    r"(?:核查|审稿|审核)(?:记录|意见|过程)"
)
LIMITATION = re.compile(
    r"不是(?:我|我们)?(?:亲测|实测|产品实测|理论|定律|可测|量出来|测出来)|"
    r"(?:未|没(?:有)?)(?:做过?|进行)?(?:独立)?复测|"
    r"厂商自报|中文转引|主观体感|教学模拟|"
    r"我(?:们)?不拿.{0,24}(?:证明|说明|说)"
)
CONTRAST = re.compile(
    r"(?:不是|并非)[^。！？；!?;]{1,45}[，,、]\s*(?:而|却)?是|"
    r"(?:是|属于)[^。！？；!?;]{1,45}[，,、]\s*(?:不是|并非)"
)
TRANSITION = re.compile(r"只(?:指出|说明|想说)一件事")


def spoken_sentences(text):
    """Yield (start line, sentence), ignoring Markdown headings and comments.

    Newlines alone do not end a spoken sentence; subtitle wrapping should
    not hide repeated patterns or audit language.
    """
    buffer = ""
    start = 1
    in_comment = False
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw
        visible = ""
        while line:
            if in_comment:
                _, sep, line = line.partition("-->")
                if not sep:
                    break
                in_comment = False
            else:
                prefix, sep, line = line.partition("<!--")
                visible += prefix
                if sep:
                    in_comment = True
        if visible.lstrip().startswith("#") or not visible.strip():
            if not raw.strip() and buffer.strip():
                yield start, buffer.strip()
                buffer = ""
            continue
        for part in re.split(r"([。？！；!?;])", visible.strip()):
            if not part:
                continue
            if not buffer:
                start = i
            buffer += part
            if part in "。？！；!?;":
                yield start, buffer.strip()
                buffer = ""
    if buffer.strip():
        yield start, buffer.strip()


def repeated_phrases(sentences):
    """Find repeated fragments in three sentences, or long distant echoes.

    Keep the longest fragment per occurrence group, avoid a flood of nested
    n-grams, and limit the number of suggestions. Not semantic deduplication.
    """
    occurrences = defaultdict(set)
    for index, (_, sentence) in enumerate(sentences):
        for run in re.findall(r"[\u3400-\u9fff]+", sentence):
            for size in range(8, min(20, len(run)) + 1):
                for offset in range(len(run) - size + 1):
                    occurrences[run[offset:offset + size]].add(index)
    candidates = sorted(
        ((phrase, hits) for phrase, hits in occurrences.items()
         if len(hits) >= 3 or (len(hits) == 2 and len(phrase) >= 9 and max(hits)-min(hits) >= 4)),
        key=lambda item: (-len(item[0]), -len(item[1]), item[0]),
    )
    selected = []
    for phrase, hits in candidates:
        if any(phrase in old or hits == old_hits for old, old_hits in selected):
            continue
        selected.append((phrase, hits))
        if len(selected) == 3:
            break
    return selected


def locations(sentences, indices):
    return "、".join(str(n) for n in sorted({sentences[i][0] for i in indices}))


def inspect(text, max_chars=55):
    lines = []
    for i, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#") or "<!--" in line:
            continue
        for sentence in re.split(r"[。？！；!?;]", line):
            length = len(re.sub(r"\s+", "", sentence))
            if length > max_chars:
                lines.append(f"第 {i} 行：句段 {length} 字符，考虑停顿或拆句：{sentence[:32]}…")
        for pattern in ("值得一提的是", "毋庸置疑", "在当今", "赋能", "不难发现"):
            if pattern in line:
                lines.append(f"第 {i} 行：检查是否为必要表达：{pattern}")

    sentences = list(spoken_sentences(text))
    caveats, contrasts, transitions = [], [], []
    for index, (line, sentence) in enumerate(sentences):
        process = AUDIT_PROCESS.search(sentence)
        if process:
            lines.append(f"第 {line} 行：疑似审稿过程泄漏「{process.group()}」，"
                         "核实、收窄或删除无依据内容；过程记录放备注，必要事实限定留在正文")
        if LIMITATION.search(sentence) or process:
            caveats.append(index)
        if CONTRAST.search(sentence):
            contrasts.append(index)
        if TRANSITION.search(sentence):
            transitions.append(index)

    if len(caveats) >= 3 and (
        len(caveats) >= 4 or len(caveats) / len(sentences) >= .15
    ):
        lines.append(f"第 {locations(sentences, caveats)} 行：限定语集中（{len(caveats)}/{len(sentences)} 句），"
                     "检查是否能删去非必要支线、合并重复说明；不可删掉会改变结论的限定")
    if len(contrasts) >= 3:
        lines.append(f"第 {locations(sentences, contrasts)} 行：反转句式重复，"
                     "检查是否可改为自然陈述或用新的证据推进")
    if len(transitions) >= 2:
        lines.append(f"第 {locations(sentences, transitions)} 行：过渡话术重复，"
                     "检查是否真正推动叙事")
    for phrase, hits in repeated_phrases(sentences):
        lines.append(f"第 {locations(sentences, hits)} 行：短语重复「{phrase}」"
                     "，检查是否有信息增量；必要术语或刻意呼应可以保留")
    return lines


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    p.add_argument("--max-chars", type=int, default=55)
    a = p.parse_args()
    if a.max_chars < 1:
        p.error("--max-chars 必须为正数")
    findings = inspect(a.path.read_text(encoding="utf-8"), a.max_chars)
    print("\n".join(findings) if findings else "未发现预设提示项；仍需要真人试讲。")
