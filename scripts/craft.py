"""Deterministic prompts for an editor. No network, LLM calls or quality scores."""
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import re
from urllib.parse import urlsplit, parse_qs

from narration import clean, script_lines
from editorial import delivery


# Independent choices, not a list of templates. Leave unobserved axes blank.
AXES = {
    "opening": "观众作答 现场演示 反常结果 个人经历 直接判断 场景对话 物件特写".split(),
    "arc": "纠错追因 对照实验 逐步构建 失败复盘 拆解原理 取舍决策 追踪流程".split(),
    "ending": "回扣开头 迁移练习 行动建议 保留未知 展示结果 作者判断".split(),
}
PROMPTS = {
    "吸引力": "读前五秒，观众具体在等哪个答案？",
    "信息增量": "删掉哪句影响最小？查机械复述、重复反转、模板过渡和审核过程话术；若保留，有何信息增量或呼应作用？",
    "理解成本": "第一个难词出现前，能用眼前的例子解释吗？",
    "个人辨识度": "哪句体现作者独有的取舍？有本人依据吗？",
    "技术准确性": "最值得反驳的是哪句？核对原始依据、反例和适用范围；区分必要事实限定与内部核查记录，未核实主张不能靠免责声明保留。",
    "记忆点": "关掉视频后能复述哪一句？是否兑现开场？",
    "分享价值": "谁会把它发给谁？收件人能做什么具体判断？",
}


def structure(lines, angle=None):
    declared = (angle or {}).get("story", {})
    if not isinstance(declared, dict) or any(
        key not in AXES or value not in AXES[key] for key, value in declared.items()
    ):
        raise ValueError("story 仅接受 brief 的 story_choices 中列出的维度和值")
    tags = dict(declared)
    first = "".join(lines)[:95]
    last = "".join(lines[-max(3, len(lines) // 3):])[-130:]
    # A question mark on its own is not a quiz. Never guess the middle from punctuation.
    if re.search(r"做[一两]?道.{0,8}题|你(来)?(猜|选|会删|删哪|觉得对吗|觉得哪)|选[一哪]个|考考你|判断一下", first):
        tags.setdefault("opening", "观众作答")
    elif re.search(r"先看[看下这]|我把.{1,14}(拖进|粘贴|打开|传给)|点开这个", first):
        tags.setdefault("opening", "现场演示")
    if re.search(r"回到(最初|开头|刚才)|还记得开头", last):
        tags.setdefault("ending", "回扣开头")
    elif re.search(r"换你|这回[，,]?你|换(一个|一张|成).{1,24}[？?]", last):
        tags.setdefault("ending", "迁移练习")
    return dict(story=tags, inferred=sorted(set(tags) - set(declared)))


def diversity(current, history):
    notes, counts = [], {}
    tags = current["story"]
    for axis, choices in AXES.items():
        used = Counter(h["story"][axis] for h in history if axis in h["story"])
        counts[axis] = dict(used)
        value = tags.get(axis)
        matches = [h["id"] for h in history if value and h["story"].get(axis) == value]
        if value and (len(matches) >= 3 or (history and history[0]["id"] in matches)):
            less = sorted(choices, key=lambda v: used[v])
            alternative = next(v for v in less if v != value)
            notes.append(f"「{value}」也见于 {', '.join(matches)}。可试「{alternative}」，有充分理由时保留原方案")
    for h in history:
        overlap = [v for k, v in tags.items() if h["story"].get(k) == v]
        if len(overlap) >= 2:
            notes.append(f"与 {h['id']} 共用{'、'.join(overlap)}，换选题后仍像同一期吗？")
    return dict(**current, counts=counts, warnings=notes)


def review(lines, plan, strict=False):
    """Anchor the agent's judgments in actual utterances. Do not fabricate a review."""
    supplied = plan.get("reviews", {})
    if not isinstance(supplied, dict) or set(supplied) - set(PROMPTS):
        raise ValueError("reviews 必须按七项审稿维度填写")
    items, pending = {}, []
    for name, question in PROMPTS.items():
        item = supplied.get(name)
        if name not in supplied:
            items[name] = dict(question=question, status="待审")
            pending.append(name)
            continue
        if not isinstance(item, dict) or not all(
            isinstance(item.get(k), str) and item[k].strip() for k in ("quote", "finding", "action")
        ) or item.get("status") not in ("保留", "已改", "待改"):
            raise ValueError(name + " 需要 quote、finding、action 和 status")
        indices = [i for i, s in enumerate(lines, 1) if item["quote"] in s]
        if not indices or not clean(item["quote"]):
            raise ValueError(name + " 的引句不在当前稿，请重审")
        items[name] = dict(item, question=question, lines=indices)
        if item["status"] == "待改":
            pending.append(name)
    if strict and pending:
        raise ValueError("审稿尚未完成 " + "、".join(pending))
    return dict(first_five_seconds="".join(lines)[:23], dimensions=items, pending=pending)


def validate_reference(item):
    fields = ("creator", "work", "url", "method", "evidence", "use", "avoid", "locator")
    if not isinstance(item, dict) or not all(
            isinstance(item.get(k), str) and item[k].strip() for k in fields):
        raise ValueError("参考作品缺少字段 " + "、".join(fields))
    if not isinstance(item.get("tags"), list) or not item["tags"] or not all(
            isinstance(t, str) and clean(t) for t in item["tags"]):
        raise ValueError("参考作品需要 tags")
    return reference_key(item["url"])


def reference_key(raw):
    """Canonical work identity shared by legacy references and Creative Research."""
    if not isinstance(raw, str):
        raise ValueError("需要公开 HTTPS 作品链接")
    url = urlsplit(raw)
    if url.scheme != "https" or not url.hostname or url.username is not None or any(
            c.isspace() for c in raw):
        raise ValueError("需要公开 HTTPS 作品链接")
    if url.hostname in ("www.youtube.com", "youtube.com", "m.youtube.com", "youtu.be"):
        video = url.path.strip("/") if url.hostname == "youtu.be" else (
            url.path.split("/")[2] if re.fullmatch(r"/(?:shorts|live|embed)/[a-zA-Z0-9_-]{11}/?", url.path)
            else parse_qs(url.query).get("v", [""])[0]
        )
        if not re.fullmatch("[a-zA-Z0-9_-]{11}", video):
            raise ValueError("请提供 YouTube 单条视频链接")
        return "youtube:" + video
    return url.hostname + url.path.rstrip("/") + ("?" + url.query if url.query else "")


def rank_methods(methods, query):
    def score(item):
        return sum(clean(t) in clean(query) for t in set(item["tags"]))
    ranked = sorted(methods, key=score, reverse=True)
    hits = [item for item in ranked if score(item)]
    return dict(references=(hits or ranked)[:3], matched=bool(hits), total_references=len(methods))


def substitutions(original, spoken):
    # Compare characters across different SRT line breaks. Omit insertions, dates,
    # numbers, microscopic edits and wholesale rewrites from candidate rules.
    a = clean("".join(script_lines(original)))
    b = clean("".join(delivery(spoken)))
    for op, i, j, k, end in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "replace" or not (2 <= j-i <= 18 and 2 <= end-k <= 18):
            continue
        if any(c.isdigit() for c in a[i:j] + b[k:end]):
            continue
        yield (a[i:j], b[k:end]), dict(before=a[max(0,i-9):j+9], after=b[max(0,k-9):end+9])


def patterns(takes):
    grouped = defaultdict(dict)
    for episode, version, original, spoken in takes:
        for key, example in substitutions(original, spoken):
            grouped[key][episode] = dict(episode=episode, version=version, **example)
    return [dict(draft=key[0], spoken=key[1], examples=list(group.values()))
            for key, group in sorted(grouped.items(), key=lambda pair: -len(pair[1]))
            if len(group) >= 2]
