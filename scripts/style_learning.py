"""Private, evidence-bound style coaching. No models, network or implicit approvals."""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

import creator as ws
from editorial import assess, compare, delivery
from lint_script import inspect
from narration import clean

SOURCES = ("author", "recorded", "feedback", "ai", "clone", "unknown", "reference")
HUMAN = {"author", "recorded", "feedback"}
CATEGORIES = {"personal": {"特色", "偏好"}, "growth": {"表达缺陷"}}
FOLDERS = ("style-samples", "style-candidates", "style-decisions", "style-retired")


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def required(item, *keys):
    if not isinstance(item, dict) or not all(
        isinstance(item.get(key), str) and item[key].strip() for key in keys
    ):
        raise ValueError("需要非空文字字段：" + "、".join(keys))


def valid_id(name):
    if not isinstance(name, str) or len(name) > 80 or not ws.ID.fullmatch(name):
        raise ValueError("无效的风格记录 ID")
    return name


def folder(root, name, create=False):
    if name not in FOLDERS:
        raise ValueError("未知风格记录目录")
    path = root
    for part in ("knowledge", "private", name):
        path = path / part
        if path.is_symlink():
            raise ValueError("拒绝风格记录链接目录 " + part)
        if create:
            path.mkdir(exist_ok=True)
    return path


def path_for(root, kind, name):
    return folder(root, kind) / (valid_id(name) + ".json")


def read_json(path):
    return json.loads(ws.regular(path).read_text(encoding="utf-8"))


def put(root, kind, name, value):
    """Publish a complete immutable record without overwriting a previous one."""
    target = folder(root, kind, create=True) / (valid_id(name) + ".json")
    fd, temporary = tempfile.mkstemp(dir=target.parent, prefix=".style-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.link(temporary, target)  # exclusive destination, including symlinks
    finally:
        Path(temporary).unlink(missing_ok=True)


def capture(root, raw, source, origin, episode=None, baseline=None):
    if source not in SOURCES:
        raise ValueError("需要真实材料来源")
    required(dict(raw=raw, origin=origin), "raw", "origin")
    if episode is not None:
        ws.episode(root, episode)
    if baseline is not None and (not isinstance(baseline, str) or not baseline.strip()):
        raise ValueError("对照原稿不能为空")
    if baseline is not None and source not in {"author", "recorded", "clone", "unknown"}:
        raise ValueError("只有改稿或试讲需要对照原稿")
    identity = dict(source=source, episode=episode, text=raw, baseline=baseline)
    key = digest(identity)
    name = "sample-" + key[:24]
    record = dict(**identity, id=name, origin=origin, fingerprint=key, recorded_at=ws.now())
    try:
        put(root, "style-samples", name, record)
        reused = False
    except FileExistsError:
        old = sample(root, name)
        if old["fingerprint"] != key:
            raise ValueError("材料 ID 冲突")
        reused = True
    return dict(id=name, source=source, eligible=source in HUMAN, reused=reused, private=True)


def sample(root, name):
    item = read_json(path_for(root, "style-samples", name))
    required(item, "id", "source", "origin", "text", "fingerprint")
    identity = {key: item[key] for key in ("source", "episode", "text", "baseline")}
    if item["id"] != name or item["fingerprint"] != digest(identity) or name != "sample-" + item["fingerprint"][:24]:
        raise ValueError("材料已变化，需重新归档")
    if item["source"] not in SOURCES:
        raise ValueError("未知材料来源")
    return item


def capture_take(root, selector):
    match = re.fullmatch(r"([a-z0-9-]+)/(human-v[0-9]+)", selector)
    if not match:
        raise ValueError("试讲编号格式为 工程ID/human-v001")
    episode, version = match.groups()
    p = ws.episode(root, episode)
    versions = p / "versions"
    bundle = versions / version
    if versions.is_symlink() or bundle.is_symlink():
        raise ValueError("拒绝试讲链接目录")
    report = read_json(bundle / "report.json")
    raw = ws.regular(versions / (version + ".md")).read_text(encoding="utf-8-sig")
    # Pre-v0.5 takes without an attributable source stay unknown.
    source = report.get("source", "unknown")
    if source not in {"author", "recorded", "clone", "unknown"}:
        raise ValueError("试讲来源无效")
    return capture(root, raw, source, selector, episode, report.get("baseline_text"))


def evaluate_sample(root, name):
    item = sample(root, name)
    warnings, diff = [], None
    if item["source"] != "feedback":
        lines = delivery(item["text"])
        warnings = inspect("\n".join(lines)) + assess(lines)
        if item["baseline"] is not None:
            diff = compare(item["baseline"], item["text"])
    return dict(sample=item, eligible=item["source"] in HUMAN, warnings=warnings, comparison=diff,
                note="提示不是质量分数或个人偏好。来源由导入者声明；确认原话、事实更正、转写错误及具体语境后再提出候选。")


def verify_evidence(root, evidence):
    if not isinstance(evidence, list) or not evidence:
        raise ValueError("候选至少需要一条本人材料的可定位原话")
    result, seen = [], set()
    for entry in evidence:
        required(entry, "sample_id", "quote")
        item = sample(root, entry["sample_id"])
        if item["source"] not in HUMAN:
            raise ValueError("AI、克隆、外部参考或未知来源不能成为个人学习证据")
        quote = entry["quote"]
        if not clean(quote) or quote not in item["text"]:
            raise ValueError("证据原句不在原始材料中")
        key = (item["id"], quote)
        if key not in seen:
            seen.add(key)
            result.append(dict(sample_id=item["id"], quote=quote, fingerprint=item["fingerprint"],
                               source=item["source"], episode=item["episode"], origin=item["origin"]))
    return result


def validate_candidate(root, item):
    required(item, "track", "category", "observation", "quality_reason",
             "recommendation", "scope", "counterexample")
    if item["track"] not in CATEGORIES or item["category"] not in CATEGORIES[item["track"]]:
        raise ValueError("特色/偏好属于 personal，表达缺陷属于 growth")
    tags = item.get("tags")
    if not isinstance(tags, list) or not tags or not all(isinstance(t, str) and clean(t) for t in tags):
        raise ValueError("需要有效标签")
    evidence = verify_evidence(root, item.get("evidence"))
    return dict(**{k: item[k] for k in ("track", "category", "observation", "quality_reason",
                                       "recommendation", "scope", "counterexample", "tags")},
                evidence=evidence)


def propose(root, name, item):
    valid_id(name)
    data = validate_candidate(root, item)
    record = dict(**data, id=name, fingerprint=digest(data), recorded_at=ws.now())
    put(root, "style-candidates", name, record)
    return dict(id=name, status="pending", track=data["track"], private=True,
                evidence_count=len({e["sample_id"] for e in data["evidence"]}),
                note="候选不会自动应用；频次不等于质量，等待本人确认。")


def candidate(root, name):
    item = read_json(path_for(root, "style-candidates", name))
    data = validate_candidate(root, item)
    if item.get("id") != name or item.get("fingerprint") != digest(data):
        raise ValueError("候选或证据已变化，重新提出并确认")
    return item


def record_if_exists(path):
    if path.is_symlink():
        raise ValueError("拒绝风格记录链接")
    return read_json(path) if path.exists() else None


def status(root, name):
    path = path_for(root, "style-candidates", name)
    try:
        read_json(path)
        decision = record_if_exists(path_for(root, "style-decisions", name))
        retired = record_if_exists(path_for(root, "style-retired", name))
        if retired:
            return "retired"
        if decision and decision.get("decision") == "reject":
            return "rejected"
        item = candidate(root, name)
        if decision and (decision.get("decision") != "accept" or
                         decision.get("candidate_fingerprint") != item["fingerprint"]):
            return "stale"
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        return "stale"
    return "accepted" if decision else "pending"


def decide(root, name, action, confirmed, note):
    if not confirmed:
        raise ValueError("须本人明确确认此条决定后才能保存")
    required(dict(note=note), "note")
    if action not in {"accept", "reject", "retire"}:
        raise ValueError("未知候选决定")
    current = status(root, name)
    if action == "retire":
        if current not in {"accepted", "stale"}:
            raise ValueError("仅可停用已接受或失效的规则")
        decision = record_if_exists(path_for(root, "style-decisions", name))
        if not decision or decision.get("decision") != "accept":
            raise ValueError("未接受的候选不能停用")
        put(root, "style-retired", name, dict(decision="retire", note=note, at=ws.now(),
                                               candidate_fingerprint=decision["candidate_fingerprint"]))
        return dict(id=name, status="retired")
    if current != "pending":
        raise ValueError("只可决定待确认候选；修改规则请新建候选")
    item = candidate(root, name)
    put(root, "style-decisions", name, dict(decision=action, note=note, at=ws.now(),
                                           candidate_fingerprint=item["fingerprint"]))
    return dict(id=name, status="accepted" if action == "accept" else "rejected", track=item["track"])


def listing(root):
    samples, candidates = [], []
    for file in sorted(folder(root, "style-samples").glob("*.json")):
        item = sample(root, file.stem)
        samples.append({k: item[k] for k in ("id", "source", "origin", "episode", "recorded_at")})
    for file in sorted(folder(root, "style-candidates").glob("*.json")):
        state = status(root, file.stem)
        try:
            item = read_json(file)
            candidates.append(dict(id=file.stem, track=item["track"], category=item["category"],
                                   observation=item["observation"], status=state))
        except (ValueError, OSError, KeyError, TypeError):
            candidates.append(dict(id=file.stem, status="stale"))
    return dict(samples=samples, candidates=candidates, private=True)


def profile(root, query):
    """Only accepted, still-valid rules, separately ranked by coaching track."""
    ranked = {"personal": [], "growth": []}
    stale = []
    for file in sorted(folder(root, "style-candidates").glob("*.json")):
        state = status(root, file.stem)
        if state == "stale":
            stale.append(file.stem)
        if state != "accepted":
            continue
        item = candidate(root, file.stem)
        tags = {clean(t) for t in item["tags"]}
        hits = sum(tag in clean(query) for tag in tags)
        if not hits and "通用" not in tags:
            continue
        stamp = read_json(path_for(root, "style-decisions", file.stem))["at"]
        ranked[item["track"]].append((hits, stamp, file.stem, item))
    return dict(personal=[item for _, _, _, item in sorted(ranked["personal"], reverse=True)[:6]],
                growth=[item for _, _, _, item in sorted(ranked["growth"], reverse=True)[:6]],
                stale=stale, note="已确认偏好与成长目标分开；按标签召回后仍需检查适用范围和事实边界。")
