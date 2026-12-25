"""Append-only editorial handoffs and review decisions. No model execution."""
import hashlib
import json
import os
import tempfile

import creator as ws
from narration import script_lines, clean
from writing_quality import sha, require, quote_in

ROLES = ("critical-editor", "copy-editor", "fact-checker")
SOURCES = ("delegated", "manual", "self")
ACTIONS = ("remove", "rebuild", "narrow", "verify", "clarify")
KINDS = ("relevance", "reasoning", "depth", "accuracy", "delivery", "payoff")
BLOCKING = {"critical", "major"}


def identifier(value):
    if not isinstance(value, str) or len(value) > 80 or not ws.ID.fullmatch(value):
        raise ValueError("无效的编辑部记录 ID")
    return value


def folder(p, kind, create=False):
    if kind not in ("requests", "reviews"):
        raise ValueError("未知编辑记录类型")
    for part in ("editorial-desk", kind):
        p = p / part
        if p.is_symlink():
            raise ValueError("拒绝链接目录：" + part)
        if create:
            p.mkdir(exist_ok=True)
    return p


def digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def put(p, kind, name, data):
    target = folder(p, kind, True) / (identifier(name) + ".json")
    record = dict(id=name, data=data, fingerprint=digest(data))
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".desk-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)
        os.link(tmp, target)
    finally:
        os.unlink(tmp)
    return record


def get(p, kind, name):
    path = folder(p, kind) / (identifier(name) + ".json")
    item = json.loads(ws.regular(path).read_text(encoding="utf-8"))
    if item["id"] != name or item["fingerprint"] != digest(item["data"]):
        raise ValueError("编辑记录已变化或损坏：" + name)
    return item


def request(p, name, raw, role, audience, prior=None):
    script_lines(raw)
    if role not in ROLES or not audience.strip():
        raise ValueError("需要编辑角色和目标受众")
    # No author plan, self-evaluation or personal profile in a cold packet.
    data = dict(episode_id=p.name, role=role, audience=audience, script=raw,
                script_sha=sha(raw), prior_review=prior, created_at=ws.now())
    if prior:
        old = get(p, "reviews", prior)
        prev = get(p, "requests", old["data"]["request_id"])
        if prev["data"]["role"] != role or prev["data"]["episode_id"] != p.name:
            raise ValueError("复核必须对应同一期同一角色")
        data["prior_issues"] = old["data"]["issues"]
        data["prior_fingerprint"] = old["fingerprint"]
    return put(p, "requests", name, data)


def validate_review(p, data):
    require(data, "request_id", "request_fingerprint", "script_sha", "source", "identity",
            "host", "run_ref", "thesis", "challenge", "challenge_quote", "keep", "keep_quote")
    req = get(p, "requests", data["request_id"])
    rd = req["data"]
    if data["request_fingerprint"] != req["fingerprint"] or data["script_sha"] != rd["script_sha"]:
        raise ValueError("审稿与冷读包/稿件版本不匹配")
    if data["source"] not in SOURCES:
        raise ValueError("审稿来源应为 delegated/manual/self")
    lines = script_lines(rd["script"])
    if not quote_in(data["challenge_quote"], lines) or not quote_in(data["keep_quote"], lines):
        raise ValueError("挑战和保留依据必须引用当前稿")
    issues = data.get("issues")
    if not isinstance(issues, list):
        raise ValueError("issues 必须为列表；没有问题时也要提供真实反例挑战")
    ids = set()
    for issue in issues:
        require(issue, "id", "kind", "severity", "quote", "finding", "action", "test")
        v = identifier(issue["id"])
        if v in ids or issue["kind"] not in KINDS or issue["severity"] not in ("minor", "major", "critical") or issue["action"] not in ACTIONS:
            raise ValueError("问题 ID 重复或类型、严重性、处理方式无效")
        if not quote_in(issue["quote"], lines):
            raise ValueError("问题引句不在当前稿：" + v)
        ids.add(v)
    decisions = data.get("prior_decisions", {})
    if not isinstance(decisions, dict):
        raise ValueError("prior_decisions 必须为对象")
    if rd["prior_review"]:
        prior = get(p, "reviews", rd["prior_review"])
        if prior["fingerprint"] != rd["prior_fingerprint"]:
            raise ValueError("上一轮审稿已变化")
        old_issues = {i["id"]: i for i in prior["data"]["issues"]}
        if set(decisions) != set(old_issues):
            raise ValueError("复核必须逐项回应上一轮问题")
        for k, decision in decisions.items():
            require(decision, "verdict", "reason", "quote")
            if decision["verdict"] not in ("resolved", "open", "overruled") or not quote_in(decision["quote"], lines):
                raise ValueError("复核需当前稿引句和判定：" + k)
            if decision["verdict"] == "open" and (k not in ids or
                    next(i for i in issues if i["id"] == k)["severity"] != old_issues[k]["severity"]):
                raise ValueError("未关闭问题须以同 ID、原严重性保留：" + k)
            if decision["verdict"] in ("resolved", "overruled") and k in ids:
                raise ValueError("已关闭问题不能同时列为当前问题：" + k)
            if decision["verdict"] == "resolved" and old_issues[k]["action"] == "remove" and quote_in(old_issues[k]["quote"], lines):
                raise ValueError("要求删除的原句仍存在：" + k)
            if decision["verdict"] in ("resolved", "overruled") and old_issues[k]["severity"] in BLOCKING and data["source"] == "self" and prior["data"]["source"] in ("delegated", "manual"):
                raise ValueError("自审不能关闭独立重大问题")
            if decision["verdict"] == "overruled" and data["source"] == "self":
                raise ValueError("推翻编辑建议需要独立复核依据")
    elif decisions:
        raise ValueError("首次审稿不能声明不存在的上一轮决定")
    return req


def submit(p, name, data):
    validate_review(p, data)
    return put(p, "reviews", name, data)


def listing(p, kind):
    return [get(p, kind, path.stem) for path in sorted(folder(p, kind).glob("*.json")) if not path.is_symlink()]


def evaluate(p, raw, plan, required=False, high_risk=False):
    """No score. All selected reports must be current; known blocking
    findings cannot be hidden by selecting a different review in the cycle."""
    desk = plan.get("editorial_desk", {})
    if not isinstance(desk, dict):
        raise ValueError("editorial_desk 必须为对象")
    selected = desk.get("reviews", [])
    if not isinstance(selected, list) or not all(isinstance(x, str) for x in selected) or len(set(selected)) != len(selected):
        raise ValueError("editorial_desk.reviews 必须为唯一审稿 ID 列表")
    records = {r["id"]: r for r in listing(p, "reviews")}
    current = sha(raw)
    independent = []
    pending = []
    covered = set()
    selected_reports = []
    for rid in selected:
        r = get(p, "reviews", rid)
        d = r["data"]
        req = validate_review(p, d)
        if d["script_sha"] != current:
            raise ValueError("审稿不对应最终正文：" + rid)
        role = req["data"]["role"]
        if d["source"] in ("delegated", "manual"):
            independent.append(role)
        pending.extend(f"{rid}/{i['id']}: {i['finding']}" for i in d["issues"] if i["severity"] in BLOCKING)
        selected_reports.append(dict(id=rid, role=role, source=d["source"], host=d["host"], run_ref=d["run_ref"], issues=d["issues"]))
        # Walk ancestry: final reviewer must address every prior open item.
        node = r
        while node["id"] not in covered:
            covered.add(node["id"])
            node_req = validate_review(p, node["data"])
            prior = node_req["data"]["prior_review"]
            if not prior:
                break
            node = get(p, "reviews", prior)
    # Unresolved blockers on the same episode may not be silently omitted.
    # A subsequent review must explicitly link to the earlier review.
    for rid, r in records.items():
        if rid not in covered and any(i["severity"] in BLOCKING for i in r["data"]["issues"]):
            # A linked descendant already included in the selected chain covers it;
            # otherwise this known objection still needs a disposition.
            pending.append(f"未纳入复核的重大问题：{rid}")
    if high_risk and "critical-editor" not in independent:
        pending.append("被否定稿/结构性重写须有独立批判性复核；无能力时只归档候选")
    reviewer = (plan.get("quality") or {}).get("reviewer", {})
    if reviewer.get("mode") == "delegated" and not any(
            r["source"] == "delegated" and r["run_ref"] == reviewer.get("run_ref") for r in selected_reports):
        pending.append("委派声明缺少对应的当前稿审稿回执")
    status = "needs_revision" if pending else "independent_review_recorded" if independent else "self_only"
    if required and pending:
        raise ValueError("编辑部验收未完成：" + "；".join(pending))
    return dict(status=status, pending=pending, independent_roles=sorted(set(independent)),
                reviews=selected_reports, high_risk=high_risk,
                note="宿主回执由调用者据实提供，无法认证模型身份或证明文案质量。")
