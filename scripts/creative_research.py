"""Local evidence ledger for reusable creative methods, not a crawler or evaluator."""
from collections import Counter
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

import craft
import creator as ws
from narration import clean, script_lines

PROBLEMS = dict(hook="开场吸引力", structure="叙事结构", clarity="理解成本",
                pace="信息节奏", visual="视觉解释", ending="结尾记忆点",
                evidence="如何展示证据", sharing="分享价值")
ACCESS = ("full_video", "clip", "transcript", "article", "chapters", "description", "secondary")
LIMITED = {"chapters", "description", "secondary"}
SOURCES = ("author", "recorded", "audience", "publication", "editor")
OUTCOMES = ("supported", "mixed", "not_supported", "inconclusive")
KINDS = ("studies", "methods", "trials", "feedback")


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def valid_id(name):
    if not isinstance(name, str) or len(name) > 80 or not ws.ID.fullmatch(name):
        raise ValueError("无效的研究记录 ID")
    return name


def required(item, *keys):
    if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and item[k].strip() for k in keys):
        raise ValueError("缺少有效字段：" + "、".join(keys))


def text_list(item, name):
    value = item.get(name)
    if not isinstance(value, list) or not value or not all(isinstance(i, str) and clean(i) for i in value):
        raise ValueError("需要非空列表：" + name)
    return value


def directory(root, kind, create=False):
    if kind not in KINDS:
        raise ValueError("未知研究记录目录")
    path = root
    for part in ("knowledge", "private", "creative-research", kind):
        path /= part
        if path.is_symlink():
            raise ValueError("拒绝链接目录：" + part)
        if create:
            path.mkdir(exist_ok=True)
    return path


def path_for(root, kind, name):
    return directory(root, kind) / (valid_id(name) + ".json")


def seed_dir(root, kind):
    path = root
    for part in ("knowledge", "creative-research", kind):
        path /= part
        if path.is_symlink():
            raise ValueError("拒绝链接公开方法目录")
    return path


def payload(root, kind, name):
    path = path_for(root, kind, name)
    if kind in {"studies", "methods"}:
        public = seed_dir(root, kind) / (valid_id(name) + ".json")
        if (public.exists() or public.is_symlink()) and (path.exists() or path.is_symlink()):
            raise ValueError("私有记录不得遮蔽内置研究")
        if not path.exists() and not path.is_symlink():
            path = public
    raw = json.loads(ws.regular(path).read_text(encoding="utf-8"))
    if (not isinstance(raw, dict) or raw.get("id") != name or
            not isinstance(raw.get("data"), dict) or raw.get("fingerprint") != digest(raw["data"])):
        raise ValueError("研究记录已变化或损坏：" + name)
    return raw


def put(root, kind, name, data):
    valid_id(name)
    if kind in {"studies", "methods"}:
        built_in = seed_dir(root, kind) / (name + ".json")
        if built_in.exists() or built_in.is_symlink():
            raise FileExistsError("不能覆盖内置研究 ID：" + name)
    target = directory(root, kind, create=True) / (name + ".json")
    record = dict(id=name, data=data, fingerprint=digest(data), recorded_at=ws.now())
    fd, temporary = tempfile.mkstemp(dir=target.parent, prefix=".creative-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(record, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.link(temporary, target)  # publish immutable record, do not replace existing files
    finally:
        Path(temporary).unlink(missing_ok=True)
    return record


def records(root, kind):
    result, stale = [], []
    private_names = {path.stem for path in directory(root, kind).glob("*.json")}
    public_names = {path.stem for path in seed_dir(root, kind).glob("*.json")} if kind in {"studies", "methods"} else set()
    for name in sorted(private_names | public_names):
        try:
            if name in private_names and name in public_names:
                raise ValueError("私有记录不得遮蔽内置研究")
            result.append(payload(root, kind, name))
        except (OSError, ValueError, KeyError, TypeError):
            stale.append(kind + "/" + name)
    return result, stale


def study(root, name, item):
    required(item, "creator", "work", "url", "checked_on")
    key = craft.reference_key(item["url"])
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", item["checked_on"]):
        raise ValueError("检索日期使用 YYYY-MM-DD")
    date.fromisoformat(item["checked_on"])
    observations = item.get("observations")
    if not isinstance(observations, list) or not observations:
        raise ValueError("必须记录至少一个实际可定位的作品观察")
    seen, out = set(), []
    for obs in observations:
        required(obs, "id", "access", "source_url", "locator", "observed", "limitation")
        valid_id(obs["id"])
        if obs["id"] in seen or obs["access"] not in ACCESS:
            raise ValueError("观察 ID 重复或访问类型无效")
        seen.add(obs["id"])
        craft.reference_key(obs["source_url"])
        out.append({k: obs[k] for k in ("id", "access", "source_url", "locator", "observed", "limitation")})
    previous, _ = records(root, "studies")
    same = [r for r in previous if r["data"]["work_key"] == key]
    extends = item.get("extends")
    if extends is not None:
        parent = payload(root, "studies", extends)
        if parent["data"]["work_key"] != key:
            raise ValueError("补充研究必须对应同一作品")
    elif same:
        raise ValueError("作品已研究；新增证据用 extends 指向原研究 ID")
    # Prevent counting an identical observation as new research.
    def identity(o):
        return (o["access"], craft.reference_key(o["source_url"]), o["locator"], clean(o["observed"]))
    old = {identity(o) for r in same for o in r["data"]["observations"]}
    if same and not any(identity(o) not in old for o in out):
        raise ValueError("没有新的观察证据，无需重复归档")
    data = dict(**{k: item[k] for k in ("creator", "work", "url", "checked_on")},
                work_key=key, extends=extends, observations=out)
    return put(root, "studies", name, data)


def evidence_refs(root, refs):
    if not isinstance(refs, list) or not refs:
        raise ValueError("方法需要至少一条作品观察依据")
    out, seen = [], set()
    for ref in refs:
        required(ref, "study_id", "observation_id")
        key = (ref["study_id"], ref["observation_id"])
        if key in seen:
            continue
        item = payload(root, "studies", key[0])
        obs = next((o for o in item["data"]["observations"] if o["id"] == key[1]), None)
        if obs is None:
            raise ValueError("观察不存在：" + key[1])
        seen.add(key)
        out.append(dict(study_id=key[0], observation_id=key[1], fingerprint=item["fingerprint"],
                        creator=item["data"]["creator"], work=item["data"]["work"],
                        work_url=item["data"]["url"], checked_on=item["data"]["checked_on"], **obs))
    return out


def problem_list(values):
    if not isinstance(values, (list, tuple)) or any(not isinstance(x, str) or x not in PROBLEMS for x in values):
        raise ValueError("未知表达问题，请使用 problem_choices")
    return list(dict.fromkeys(values))


def method(root, name, item):
    required(item, "name", "rationale", "use", "avoid", "original_example", "evaluation")
    problems = problem_list(text_list(item, "problems"))
    tags = text_list(item, "tags")
    steps = text_list(item, "steps")
    if len(steps) > 8:
        raise ValueError("提炼为最多八个可执行步骤")
    refs = evidence_refs(root, item.get("evidence"))
    data = dict(**{k: item[k] for k in ("name", "rationale", "use", "avoid", "original_example", "evaluation")},
                problems=problems, tags=tags, steps=steps, evidence=refs)
    if item.get("supersedes") is not None:
        required(item, "supersedes", "revision_reason")
        prior = payload(root, "methods", item["supersedes"])
        feedback_ids = item.get("revision_feedback", [])
        if not isinstance(feedback_ids, list) or not all(isinstance(fid, str) for fid in feedback_ids):
            raise ValueError("revision_feedback 须为反馈 ID 列表")
        feedback_refs = []
        for fid in dict.fromkeys(feedback_ids):
            event = payload(root, "feedback", fid)
            tr = payload(root, "trials", event["data"]["trial_id"])
            if (tr["data"]["method_id"] != prior["id"] or
                    tr["data"]["method_fingerprint"] != prior["fingerprint"] or
                    tr["fingerprint"] != event["data"]["trial_fingerprint"]):
                raise ValueError("修订反馈不属于被修订方法")
            feedback_refs.append(dict(id=fid, fingerprint=event["fingerprint"]))
        # A revision must be grounded in an actual feedback event or newly
        # observed public material, not just an unsupported rewording.
        earlier = {(e["study_id"], e["observation_id"], e["fingerprint"]) for e in prior["data"]["evidence"]}
        fresh = {(e["study_id"], e["observation_id"], e["fingerprint"]) for e in refs}
        if not feedback_refs and not (fresh - earlier):
            raise ValueError("修订需要新的观察或已归档反馈")
        data.update(supersedes=prior["id"], prior_fingerprint=prior["fingerprint"],
                    revision_reason=item["revision_reason"], revision_feedback=feedback_refs)
    elif item.get("revision_feedback"):
        raise ValueError("修订反馈需要 supersedes")
    return put(root, "methods", name, data)


def get_method(root, name):
    item = payload(root, "methods", name)
    if evidence_refs(root, item["data"]["evidence"]) != item["data"]["evidence"]:
        raise ValueError("方法的作品证据已变化，重新研究")
    for ref in item["data"].get("revision_feedback", []):
        event = payload(root, "feedback", ref["id"])
        if event["fingerprint"] != ref["fingerprint"]:
            raise ValueError("方法修订依据已变化")
        trial = payload(root, "trials", event["data"]["trial_id"])
        if trial["fingerprint"] != event["data"]["trial_fingerprint"]:
            raise ValueError("方法修订所依据的试验已变化")
    return item


def validate_use(root, raw, use):
    required(use, "method_id", "quote", "reason", "adaptation", "expected_signal", "limitation")
    if not clean(use["quote"]) or not any(use["quote"] in line for line in script_lines(raw)):
        raise ValueError("方法应用引句不在当前口播稿中")
    card = get_method(root, use["method_id"])
    return dict(**{k: use[k] for k in ("method_id", "quote", "reason", "adaptation",
                                       "expected_signal", "limitation")},
                method_fingerprint=card["fingerprint"])


def plan_uses(root, raw, plan):
    uses = plan.get("creative_uses", [])
    if not isinstance(uses, list):
        raise ValueError("creative_uses 需要列表")
    result = [validate_use(root, raw, item) for item in uses]
    if len({item["method_id"] for item in result}) != len(result):
        raise ValueError("同一稿件每种方法只需记录一次应用")
    return result


def script_text(root, episode, version):
    p = ws.episode(root, episode)
    if version == "script.md":
        path = p / version
    elif re.fullmatch(r"ai-v[0-9]+", version):
        versions = p / "versions"
        if versions.is_symlink():
            raise ValueError("拒绝链接版本目录")
        path = versions / (version + ".md")
    else:
        raise ValueError("请选择 script.md 或已归档 ai-vNNN")
    return ws.regular(path).read_text(encoding="utf-8-sig")


def apply(root, name, item):
    required(item, "episode", "version")
    raw = script_text(root, item["episode"], item["version"])
    use = validate_use(root, raw, item)
    if "method_fingerprint" in item and item["method_fingerprint"] != use["method_fingerprint"]:
        raise ValueError("方法在写作期间已变化，请重新核对")
    data = dict(**use, episode=item["episode"], version=item["version"],
                script_sha=hashlib.sha256(raw.encode("utf-8")).hexdigest())
    # Persist the exact draft snapshot privately so retrospective feedback still
    # refers to the version actually used, even if current script.md is revised.
    data["script_snapshot"] = raw
    existing, _ = records(root, "trials")
    for record in existing:
        previous = record["data"]
        if (previous["episode"], previous["script_sha"], previous["method_fingerprint"]) == (
            data["episode"], data["script_sha"], data["method_fingerprint"]
        ):
            if all(previous[k] == data[k] for k in use):
                return record
            raise ValueError("本稿已记录此方法应用：" + record["id"])
    return put(root, "trials", name, data)


def apply_plan(root, episode, version, uses):
    saved, errors = [], []
    for use in uses:
        name = "trial-" + digest([episode, version, use["method_id"]])[:24]
        try:
            saved.append(apply(root, name, dict(use, episode=episode, version=version))["id"])
        except (ValueError, OSError, KeyError, TypeError) as exc:
            errors.append(dict(method_id=use["method_id"], error=str(exc)))
    return dict(saved=saved, errors=errors)


def feedback(root, name, item):
    required(item, "trial_id", "script_sha", "source", "source_ref", "observed",
             "interpretation", "limitations", "outcome")
    trial = payload(root, "trials", item["trial_id"])
    if trial["data"]["script_sha"] != item["script_sha"]:
        raise ValueError("反馈必须指向实际试验稿件的哈希")
    if item["source"] not in SOURCES or item["outcome"] not in OUTCOMES:
        raise ValueError("反馈来源或结果无效")
    if item["source"] in {"editor", "publication"} and item["outcome"] != "inconclusive":
        raise ValueError("编辑预判或单独发布指标不能证明方法有效，只能标为 inconclusive")
    if item["source"] == "publication":
        required(item, "window", "metric_context")
    data = dict(**{k: item[k] for k in ("trial_id", "script_sha", "source", "source_ref", "observed",
                                        "interpretation", "limitations", "outcome")},
                trial_fingerprint=trial["fingerprint"])
    if item["source"] == "publication":
        data.update(window=item["window"], metric_context=item["metric_context"])
    prior, _ = records(root, "feedback")
    if any(r["data"] == data for r in prior):
        raise ValueError("同一反馈已记录")
    return put(root, "feedback", name, data)


def library(root):
    studies, bad = records(root, "studies")
    methods, stale = records(root, "methods")
    trials, bad_trials = records(root, "trials")
    feedbacks, bad_feedback = records(root, "feedback")
    return dict(studies=[dict(id=r["id"], creator=r["data"]["creator"], work=r["data"]["work"],
                              url=r["data"]["url"], work_key=r["data"]["work_key"],
                              access=sorted({o["access"] for o in r["data"]["observations"]}))
                         for r in studies],
                methods=[dict(id=r["id"], name=r["data"]["name"], problems=r["data"]["problems"]) for r in methods],
                trials=[dict(id=r["id"], **{k: r["data"][k] for k in
                              ("episode", "version", "method_id", "script_sha")}) for r in trials],
                feedback=[dict(id=r["id"], **{k: r["data"][k] for k in
                                ("trial_id", "source", "outcome")}) for r in feedbacks],
                stale=bad + stale + bad_trials + bad_feedback)


def find(root, query="", problems=(), legacy=()):
    selected = problem_list(problems)
    cards, stale = records(root, "methods")
    trials, bad_trials = records(root, "trials")
    outcomes, bad_feedback = records(root, "feedback")
    stale += bad_trials + bad_feedback
    valid_trials = {r["id"]: r for r in trials}
    feedback_by_trial = {}
    for event in outcomes:
        data = event["data"]
        tr = valid_trials.get(data["trial_id"])
        if tr and tr["fingerprint"] == data["trial_fingerprint"] and tr["data"]["script_sha"] == data["script_sha"]:
            feedback_by_trial.setdefault(tr["id"], []).append(data)
        else:
            stale.append("feedback/" + event["id"])
    verified = []
    for card in cards:
        try:
            verified.append(get_method(root, card["id"]))
        except (ValueError, OSError, KeyError, TypeError):
            stale.append("methods/" + card["id"])
    superseded = {card["data"]["supersedes"] for card in verified if card["data"].get("supersedes")}
    ranked = []
    normalized = clean(query)
    for card in verified:
        try:
            if card["id"] in superseded:
                continue
            data = card["data"]
            problem_hits = len(set(selected) & set(data["problems"]))
            if selected and not problem_hits:
                continue
            topic_hits = sum(tag in normalized for tag in {clean(t) for t in data["tags"]})
            if not selected and not topic_hits:
                continue
            applied = [t for t in trials if t["data"]["method_id"] == card["id"] and
                       t["data"]["method_fingerprint"] == card["fingerprint"]]
            events = [e for t in applied for e in feedback_by_trial.get(t["id"], [])]
            related = {t["id"]: t for t in applied}
            event_rows = [dict(episode=related[e["trial_id"]]["data"]["episode"],
                               version=related[e["trial_id"]]["data"]["version"],
                               source=e["source"], source_ref=e["source_ref"], observed=e["observed"],
                               interpretation=e["interpretation"], limitations=e["limitations"],
                               outcome=e["outcome"], recorded_at=r["recorded_at"],
                               **({k: e[k] for k in ("window", "metric_context")} if e["source"] == "publication" else {}))
                          for r in outcomes for e in [r["data"]] if e in events]
            limited = all(e["access"] in LIMITED for e in data["evidence"])
            summary = dict(applications=len(applied), episodes=len({t["data"]["episode"] for t in applied}),
                           feedback_sources=dict(Counter(e["source"] for e in events)),
                           observed_outcomes=dict(Counter(e["outcome"] for e in events)),
                           recent_feedback=sorted(event_rows, key=lambda e: e["recorded_at"], reverse=True)[:5],
                           review_needed=any(e["outcome"] in {"mixed", "not_supported"} for e in events),
                           note="仅为有出处的观察次数，不是效果分数或因果结论")
            ranked.append((problem_hits, topic_hits, not limited, card["id"],
                           dict(id=card["id"], **data, limited_evidence=limited,
                                match="topic_and_problem" if problem_hits and topic_hits else
                                "problem_only" if problem_hits else "topic_only", history=summary)))
        except (ValueError, OSError, KeyError, TypeError):
            stale.append("methods/" + card["id"])
    chosen = [x[-1] for x in sorted(ranked, reverse=True)[:6]]
    old = craft.rank_methods(list(legacy), query) if legacy else dict(references=[], matched=False, total_references=0)
    return dict(problem_choices=PROBLEMS, requested_problems=selected, methods=chosen,
                needs_research=not chosen or all(m["limited_evidence"] for m in chosen),
                legacy=old, stale=sorted(set(stale)), superseded=sorted(superseded),
                note="按表达问题和主题匹配，不以播放量推断方法优劣。legacy 仅为旧参考，未自动转成已验证方法。")
