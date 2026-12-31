"""Declarative action-bound SFX events."""

from .sfx import ACTION_MAP, resolve_sfx
from .timestamps import event_time_ms


def events_from_actions(actions, lead_s=-0.24):
    planned = []
    for item in actions or []:
        action = item.get("action")
        name = resolve_sfx(action, item.get("sfx"))
        start = int(item.get("start_ms", 0))
        planned.append(
            {
                "action": action,
                "sfx": name,
                "keyword": item.get("keyword", ""),
                "start_ms": start,
                "at_ms": event_time_ms(start, item.get("lead_s", lead_s)),
                "lead_s": item.get("lead_s", lead_s),
            }
        )
    return planned


def default_map():
    return dict(ACTION_MAP)
