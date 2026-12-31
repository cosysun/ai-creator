"""Declarative multi-aspect layout, safe zones, and Plan-1 subtitles."""

from __future__ import annotations

ASPECTS = ("16:9", "3:4", "9:16")
FORMATS = ("workflow", "concept", "tool", "news", "short")

PAPER = "#FAF8F4"
INK = "#1C1917"
ACCENT = "#D94E2A"
MUTED = "#6B6560"
LINE = "#E6E0D6"
SURFACE = "#FFFcf7"

# Platform-safe canvases. 9:16 keeps ~410px bottom clearance for mobile chrome.
PRESETS = {
    "16:9": {
        "width": 1920,
        "height": 1080,
        "columns": 12,
        "gutter": 24,
        "margin_x": 80,
        "header": {"x": 80, "y": 28, "w": 1760, "h": 56},
        "stage": {"x": 80, "y": 100, "w": 1760, "h": 720},
        "subtitle": {"x": 200, "y": 860, "w": 1520, "h": 80},
        "bottom_clearance": 140,
        "avatar": {"x": 1768, "y": 28, "w": 72, "h": 72},
        "chapter": {"x": 80, "y": 28, "w": 520, "h": 48},
        "subtitle_size": 36,
        "badge_min": 24,
        "body_min": 28,
        "editorial": False,
    },
    "3:4": {
        "width": 1080,
        "height": 1440,
        "columns": 6,
        "gutter": 20,
        "margin_x": 60,
        "header": {"x": 48, "y": 48, "w": 984, "h": 56},
        "headline": {"x": 60, "y": 120, "w": 960, "h": 220},
        "stage": {"x": 60, "y": 360, "w": 960, "h": 760},
        "subtitle": {"x": 60, "y": 1205, "w": 960, "h": 72},
        "subtitle_size": 44,
        "headline_size": 57,
        "badge_min": 24,
        "body_min": 32,
        "bottom_clearance": 140,
        "avatar": {"x": 960, "y": 48, "w": 56, "h": 56},
        "chapter": {"x": 48, "y": 48, "w": 420, "h": 48},
        "editorial": True,
    },
    "9:16": {
        "width": 1080,
        "height": 1920,
        "columns": 4,
        "gutter": 16,
        "margin_x": 48,
        "header": {"x": 48, "y": 48, "w": 984, "h": 64},
        "stage": {"x": 48, "y": 220, "w": 984, "h": 1160},
        "subtitle": {"x": 64, "y": 1430, "w": 952, "h": 80},
        "bottom_clearance": 410,
        "avatar": {"x": 960, "y": 48, "w": 72, "h": 72},
        "chapter": {"x": 48, "y": 48, "w": 460, "h": 52},
        "subtitle_size": 36,
        "badge_min": 24,
        "body_min": 32,
        "editorial": False,
    },
}

FORMAT_DEFAULT_ASPECT = {
    "workflow": "16:9",
    "tool": "16:9",
    "concept": "9:16",
    "news": "9:16",
    "short": "9:16",
}


def canvas(aspect):
    if aspect not in PRESETS:
        raise ValueError("aspect 仅支持 16:9、3:4、9:16")
    return dict(PRESETS[aspect])


def resolve(config):
    fmt = config.get("format") or "concept"
    if fmt not in FORMATS:
        raise ValueError("format 仅支持 workflow / concept / tool / news / short")
    aspect = config.get("aspect") or FORMAT_DEFAULT_ASPECT[fmt]
    spec = canvas(aspect)
    spec["aspect"] = aspect
    spec["format"] = fmt
    spec["paper"] = PAPER
    spec["ink"] = INK
    spec["accent"] = ACCENT
    spec["grid"] = grid_columns(spec)
    return spec


def grid_columns(spec):
    cols = spec["columns"]
    inner = spec["width"] - 2 * spec["margin_x"]
    gutter = spec["gutter"]
    width = (inner - gutter * (cols - 1)) / cols
    boxes = []
    x = spec["margin_x"]
    for i in range(cols):
        boxes.append({"i": i, "x": round(x, 2), "w": round(width, 2)})
        x += width + gutter
    return boxes


def strip_caption(text):
    value = (text or "").strip()
    while value and value[-1] in "，。,.、；;：:":
        value = value[:-1].rstrip()
    return value


def dual_headline(line1, line2="", accent_words=None):
    accent_words = [w for w in (accent_words or []) if w]
    def paint(text):
        raw = text or ""
        for word in accent_words:
            if word in raw:
                before, _, after = raw.partition(word)
                return before, word, after
        return raw, "", ""
    a1, k1, b1 = paint(line1)
    a2, k2, b2 = paint(line2)
    return {
        "line1": {"before": a1, "keyword": k1, "after": b1, "text": line1 or ""},
        "line2": {"before": a2, "keyword": k2, "after": b2, "text": line2 or ""},
        "size": 57,
        "weight": 800,
    }


def highlight_caption(text, keyword=None):
    clean = strip_caption(text)
    key = (keyword or "").strip()
    if not key or key not in clean:
        return {"text": clean, "keyword": "", "before": clean, "after": ""}
    before, _, after = clean.partition(key)
    return {"text": clean, "keyword": key, "before": before, "after": after}


def subtitle_style():
    return {
        "plan": 1,
        "color": INK,
        "background": "transparent",
        "pill": False,
        "shadow": "0 1px 8px rgba(28,25,23,0.18)",
        "highlight": ACCENT,
        "max_keywords": 1,
        "strip_trailing_punct": True,
    }


def contains(outer, inner, pad=0.5):
    return (
        inner["x"] >= outer["x"] - pad
        and inner["y"] >= outer["y"] - pad
        and inner["x"] + inner["w"] <= outer["x"] + outer["w"] + pad
        and inner["y"] + inner["h"] <= outer["y"] + outer["h"] + pad
    )


def subtitle_in_safe_zone(box, spec):
    zone = spec["subtitle"]
    canvas_h = spec["height"]
    if not contains(zone, box):
        return False
    bottom = box["y"] + box["h"]
    return canvas_h - bottom >= spec["bottom_clearance"] - 1


def stage_in_safe_zone(box, spec):
    return contains(spec["stage"], box)
