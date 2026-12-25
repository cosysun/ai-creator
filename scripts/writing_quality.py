"""Evidence-anchored editorial contract, not an AI quality classifier.

Agents supply semantic judgments; this module checks completeness, provenance
claims, exact versions and actionable unresolved issues. No model/network calls.
"""
import hashlib
import json
import os
import re
import tempfile
from difflib import SequenceMatcher

from narration import clean, script_lines
from lint_script import inspect
from editorial import assess, PERSONAL_EXPERIENCE
import creator as ws

DIMENSIONS = {
    "thesis": "主张是否具体、值得讲且有必要边界？",
    "reasoning": "论据直接支持哪一步推理？删掉不相干的材料。",
    "depth": "观众能否解释为什么，而不只是复述结论？",
    "delivery": "读出最不自然的一句；检查研究日志、表演口语和重复。",
    "accuracy": "挑战最危险的事实、第一人称经历与因果；保留必要限定。",
    "payoff": "开头的问题得到回答了吗？观众能否迁移判断？",
}
ROLES = {"question", "context", "evidence", "mechanism", "example", "counterexample", "inference", "payoff"}
MODES = {"new", "polish", "rewrite"}
SEVERITIES = {"critical", "major", "minor"}
PROBLEMS = ("focus", "reasoning", "depth", "delivery", "accuracy", "payoff")


def sha(raw):
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def require(item, *fields):
    if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and item[k].strip() for k in fields):
        raise ValueError("质量记录缺少字段：" + "、".join(fields))


def quote_in(quote, lines):
    if not isinstance(quote, str) or not clean(quote):
        return False
    return quote in "\n".join(lines) or quote in "".join(lines)


def baseline_lines(raw):
    if not raw:
        return []
    try:
        return script_lines(raw)
    except ValueError:
        return []


def signals(raw, evidence=()):
    lines = script_lines(raw)
    result = []
    # Only actionable existing warnings, not subtitle length or taste scores.
    for note in inspect(raw) + assess(lines, evidence=evidence):
        if "句段 " in note or "第一人称经历" in note:
            continue
        key = sha(note)[:16]
        if not any(x["id"] == key for x in result):
            result.append(dict(id=key, message=note, blocking=False))
    for i, line in enumerate(lines, 1):
        for match in PERSONAL_EXPERIENCE.finditer(line):
            # A partial quote elsewhere in the line cannot authorize the claim.
            supported = any(e.get("kind") == "personal" and isinstance(e.get("quote"), str)
                            and e["quote"] in line and match.group() in e["quote"]
                            for e in evidence)
            if not supported:
                result.append(dict(id=sha(f"personal:{i}:{match.group()}")[:16],
                                   message=f"第 {i} 句第一人称经历未绑定本人依据：{match.group()}",
                                   blocking=True))
    return result


def compare(before, after):
    old, new = baseline_lines(before), script_lines(after)
    a, b = clean("".join(old)), clean("".join(new))
    return dict(baseline_sha=sha(before) if old else None,
                candidate_sha=sha(after), same_spoken_text=bool(old) and a == b,
                surface_similarity=round(SequenceMatcher(None, a, b, autojunk=False).ratio(), 3) if old else None,
                note="字面相似度只用于定位润色/重构线索，不衡量思想或质量。")


def inspect_candidate(raw, evidence=(), baseline=""):
    lines = script_lines(raw)
    return dict(script_sha=sha(raw), lines=[dict(n=i, text=s) for i,s in enumerate(lines, 1)],
                signals=signals(raw, evidence), delta=compare(baseline, raw),
                dimensions=DIMENSIONS, roles=sorted(ROLES))


def evaluate(raw, plan, baseline="", required=False, rejected=False):
    data = inspect_candidate(raw, plan.get("evidence", []), baseline)
    q = plan.get("quality")
    if q is None:
        if required:
            raise ValueError("质量门禁：缺少 plan.quality；先用 quality-inspect 检查当前稿")
        return dict(status="not_reviewed", **data)
    if not isinstance(q, dict) or q.get("script_sha") != data["script_sha"]:
        raise ValueError("质量记录与当前正文版本不符，请重新审阅")
    require(q, "mode", "claim", "audience_question", "mechanism", "boundary", "takeaway")
    mode = q["mode"]
    if mode not in MODES:
        raise ValueError("quality.mode 只接受 new/polish/rewrite")
    before = baseline_lines(baseline)
    lines = script_lines(raw)
    if before and mode == "new":
        raise ValueError("已有底稿，必须声明 polish 或 rewrite")
    if not before and mode != "new":
        raise ValueError("修改模式需要可核对的实际底稿")
    if before and q.get("baseline_sha") != data["delta"]["baseline_sha"]:
        raise ValueError("质量记录底稿版本不符")
    if not before and q.get("baseline_sha") is not None:
        raise ValueError("新稿不能声明不存在的底稿")
    if mode == "rewrite":
        changes = q.get("changes")
        if not isinstance(changes, list) or not changes:
            raise ValueError("重写须提供实际结构性改动")
        for change in changes:
            require(change, "before", "after", "reason", "kind")
            if change["kind"] not in ("replace_argument", "replace_example", "change_question", "rebuild_reasoning", "remove_detour"):
                raise ValueError("重写不能只记换词或语气")
            if not quote_in(change["before"], before) or not quote_in(change["after"], lines):
                raise ValueError("结构性改动引句无法定位")
            if quote_in(change["before"], lines) or quote_in(change["after"], before):
                raise ValueError("结构性改动需提供实际移除及新增的不同口播")
        if data["delta"]["same_spoken_text"]:
            raise ValueError("重写不能只改变标点和分行")
    if (rejected or q.get("rejected_baseline") is True) and mode != "rewrite":
        raise ValueError("已被否定的底稿必须实质重写，不得仅润色")
    beats = q.get("beats")
    if not isinstance(beats, list) or not beats:
        raise ValueError("逐段记录信息增量和主张关系")
    offset = 1
    contributions = set()
    for beat in beats:
        require(beat, "role", "quote", "contribution", "relation")
        start, end = beat.get("start"), beat.get("end")
        if type(start) is not int or type(end) is not int or start != offset or not start <= end <= len(lines):
            raise ValueError("beats 必须按实际句号范围连续覆盖整篇稿件")
        if beat["role"] not in ROLES or not quote_in(beat["quote"], lines[start-1:end]):
            raise ValueError("段落角色或引句无法定位")
        if clean(beat["contribution"]) in contributions:
            raise ValueError("重复的信息增量：检查是否在复述结论")
        contributions.add(clean(beat["contribution"]))
        offset = end + 1
    if offset != len(lines) + 1:
        raise ValueError("beats 未覆盖所有正文")
    reviewer = q.get("reviewer")
    require(reviewer, "mode", "identity", "scope")
    if reviewer["mode"] not in ("self", "delegated"):
        raise ValueError("reviewer.mode 只接受 self/delegated")
    if reviewer["mode"] == "delegated":
        require(reviewer, "run_ref")
    checks = q.get("checks")
    if not isinstance(checks, dict) or set(checks) != set(DIMENSIONS):
        raise ValueError("质量复核须覆盖六项维度")
    pending = []
    for key, item in checks.items():
        require(item, "quote", "finding", "action", "severity", "verdict")
        if item["severity"] not in SEVERITIES or item["verdict"] not in ("retain", "revise"):
            raise ValueError("质量复核判定无效")
        if not quote_in(item["quote"], lines):
            raise ValueError(key + " 复核引句不在当前稿")
        if item["verdict"] == "revise":
            pending.append(key)
    responses = q.get("signal_responses", {})
    if not isinstance(responses, dict) or set(responses) - {s["id"] for s in data["signals"]}:
        raise ValueError("signal_responses 与当前提示不匹配")
    for signal in data["signals"]:
        if signal["blocking"]:
            pending.append(signal["message"])
            continue
        response = responses.get(signal["id"])
        if not isinstance(response, dict) or response.get("verdict") != "retain":
            pending.append(signal["message"])
        else:
            require(response, "reason")
    status = "needs_revision" if pending else "review_record_complete"
    if required and pending:
        raise ValueError("质量门禁未通过：" + "；".join(pending))
    return dict(status=status, pending=pending, reviewer=reviewer, **data,
                caveat="记录完整不代表作品优秀；语义判断由实际 Agent 作出，独立身份未经工具认证。")


def case_dir(root, create=False):
    path = root
    for part in ("knowledge", "private", "writing-quality"):
        path /= part
        if path.is_symlink():
            raise ValueError("拒绝链接目录：" + part)
        if create:
            path.mkdir(exist_ok=True)
    return path


def capture_case(root, name, raw, feedback, source, problems):
    if not ws.ID.fullmatch(name) or len(name) > 80:
        raise ValueError("无效案例 ID")
    script_lines(raw)
    if source not in ("ai", "author", "unknown") or not feedback.strip() or not problems or set(problems) - set(PROBLEMS):
        raise ValueError("需要真实反馈来源及具体表达问题")
    folder = case_dir(root, True)
    target = folder / (name + ".json")
    item = dict(id=name, script=raw, script_sha=sha(raw), feedback=feedback, source=source,
                problems=list(dict.fromkeys(problems)), recorded_at=ws.now())
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".quality-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(item, f, ensure_ascii=False, indent=2)
        os.link(tmp, target)
    finally:
        os.unlink(tmp)
    return dict(id=name, private=True, script_sha=item["script_sha"])


def get_case(root, name):
    if not ws.ID.fullmatch(name) or len(name) > 80:
        raise ValueError("无效案例 ID")
    item = json.loads(ws.regular(case_dir(root) / (name + ".json")).read_text(encoding="utf-8"))
    if item["id"] != name or item["script_sha"] != sha(item["script"]):
        raise ValueError("案例已变化")
    return item


def cases(root):
    result = []
    for path in sorted(case_dir(root).glob("*.json")):
        if not path.is_symlink():
            item = get_case(root, path.stem)
            result.append({k: item[k] for k in ("id", "source", "problems", "feedback", "recorded_at")})
    return result
