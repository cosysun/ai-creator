"""Validate three-source hybrid shot plans for 16:9 long-form and 3:4 shorts."""

from __future__ import annotations

import math

from .layout import canvas

SHOT_KINDS = ("stock-hud", "product-focus", "data-causal", "breath")
TRANSITIONS = ("cut", "light-sweep", "push-through", "cross-dissolve")
LIBRARY_STATUSES = ("候选", "试用", "弃用", "pending")
BREATH_MS = (2000, 4000)


def _box_inside(inner, outer):
    return (
        inner["x"] >= outer["x"]
        and inner["y"] >= outer["y"]
        and inner["x"] + inner["w"] <= outer["x"] + outer["w"]
        and inner["y"] + inner["h"] <= outer["y"] + outer["h"]
    )


def check_library(plan):
    issues = []
    library = plan.get("library") or {}
    if not str(library.get("visual_query") or "").strip():
        issues.append("分镜前须记录 visual.py 检索词")
    refs = library.get("motion_prompt_ids")
    if not isinstance(refs, list) or not refs:
        issues.append("分镜前须记录采用的 Motion Prompt 编号")
    methods = library.get("creative_methods")
    if not isinstance(methods, list) or not methods:
        issues.append("分镜前须记录 creative-research 方法编号")
    status = library.get("review_status")
    if status not in LIBRARY_STATUSES:
        issues.append("须记录镜头库复盘状态")
    return issues


def check_shot(shot, spec, index):
    issues = []
    kind = shot.get("kind")
    if kind not in SHOT_KINDS:
        issues.append(f"第 {index} 镜种类无效")
        return issues
    duration = int(shot.get("duration_ms") or 0)
    if duration <= 0:
        issues.append(f"第 {index} 镜缺少时长")
    if kind == "breath":
        if duration < BREATH_MS[0] or duration > BREATH_MS[1]:
            issues.append(f"第 {index} 镜呼吸镜须为 2–4 秒")
        if shot.get("overlay_text"):
            issues.append(f"第 {index} 镜呼吸镜不能加大字遮挡")
    if kind == "stock-hud":
        hud = shot.get("hud") or {}
        box = hud.get("box")
        if not isinstance(box, dict):
            issues.append(f"第 {index} 镜 HUD 缺少安全区盒子")
        elif not _box_inside(box, spec["stage"]):
            issues.append(f"第 {index} 镜 HUD 超出舞台安全区")
        if hud.get("opacity", 0.28) > 0.45:
            issues.append(f"第 {index} 镜毛玻璃过重，会盖住实拍")
    if kind == "product-focus":
        focus = shot.get("focus") or {}
        crop = focus.get("crop")
        if not (isinstance(crop, list) and len(crop) == 4):
            issues.append(f"第 {index} 镜产品焦点需要 [左,上,宽,高] 万分比")
        source = str(shot.get("source") or "")
        if source not in ("playwright", "vhs", "local-capture"):
            issues.append(f"第 {index} 镜产品录屏须标明 playwright / vhs / local-capture")
    if kind == "data-causal":
        evidence = shot.get("evidence") or {}
        valid = False
        if shot.get("component") == "scale-bar-chart":
            bars = evidence.get("bars")
            valid = bool(str(evidence.get("unit") or "").strip() and bars and all(
                str(b.get("label") or "").strip() and type(b.get("value")) in (float, int)
                and math.isfinite(b["value"]) and b["value"] >= 0 for b in bars))
        elif shot.get("component") == "node-topology":
            nodes, edges = evidence.get("nodes", []), evidence.get("edges", [])
            valid = (len(set(nodes)) == len(nodes) and all(n.strip() for n in nodes)
                     and edges and all(isinstance(pair, list) and len(pair) == 2
                     and pair[0] != pair[1] and all(n in nodes for n in pair) for pair in edges))
        if not valid or not str(evidence.get("source") or "").strip():
            issues.append(f"第 {index} 镜缺少有效数据、单位、连接或来源")
    transition = shot.get("transition") or "cut"
    if transition not in TRANSITIONS:
        issues.append(f"第 {index} 镜转场无效")
    return issues


def check_plan(plan):
    issues = []
    aspect = plan.get("aspect")
    if aspect not in ("16:9", "3:4", "9:16"):
        return ["画幅须为 16:9 / 3:4 / 9:16"]
    spec = canvas(aspect)
    issues.extend(check_library(plan))
    shots = plan.get("shots") or []
    if len(shots) < 4:
        issues.append("混剪计划至少包含四类镜头中的可组合序列")
    kinds = []
    previous = None
    for i, shot in enumerate(shots, 1):
        issues.extend(check_shot(shot, spec, i))
        kind = shot.get("kind")
        kinds.append(kind)
        if previous and kind == previous and kind != "breath":
            issues.append(f"第 {i} 镜与上一镜重复同一模板 {kind}")
        previous = kind
    missing = [kind for kind in SHOT_KINDS if kind not in kinds]
    if missing:
        issues.append("计划缺少镜头种类: " + ", ".join(missing))
    return issues
