"""Scene archetype diversity rules that prevent template fatigue."""

from __future__ import annotations

PROGRESS_COMPONENTS = {"subagent-bars", "progress-bars", "dark-progress"}
CHARACTER_BEATS = {"hook", "punchline", "outro", "cta"}


def archetype_of(scene):
    return str(scene.get("archetype") or scene.get("component") or "card")


def check_diversity(scenes):
    issues = []
    progress_hits = 0
    previous = None
    for i, scene in enumerate(scenes, 1):
        kind = archetype_of(scene)
        if previous and kind == previous:
            issues.append(f"第 {i} 场与上一场共用模板 {kind}")
        previous = kind
        if kind in PROGRESS_COMPONENTS or scene.get("dark_progress"):
            progress_hits += 1
    if progress_hits > 2:
        issues.append("全片底部深色进度条超过 2 次")
    return issues


def character_allowed(scene, aspect="3:4"):
    if scene.get("character") is True:
        return True
    if scene.get("character") is False:
        return False
    beat = str(scene.get("beat") or scene.get("role") or "")
    component = str(scene.get("component") or "")
    if component == "outro" or beat in CHARACTER_BEATS:
        return True
    if aspect == "3:4":
        return False
    return bool(scene.get("show_host"))
