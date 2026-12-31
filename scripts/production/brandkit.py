"""Persistent header, HostAvatar slot, and format-specific outros."""

from .diversity import character_allowed
from .layout import ACCENT, INK, PAPER

THEMES = {
    "editorial": {
        "name": "editorial",
        "paper": PAPER,
        "grid": "#efeae2",
        "card": "#fffdf8",
        "line": "#e6e0d6",
        "shadow": "0 10px 30px rgba(28,25,23,.08)",
        "radius": 20,
        "border": "1px solid #e6e0d6",
    },
    "editorial-minimal": {
        "name": "editorial-minimal",
        "paper": "#F7F8FA",
        "grid": "#E8EAEE",
        "card": "#FFFFFF",
        "line": "#E5E7EB",
        "shadow": "0 8px 24px rgba(15,23,42,.06)",
        "radius": 16,
        "border": "1px solid #E5E7EB",
    },
}


def theme_of(brand=None, config=None):
    name = None
    if isinstance(config, dict):
        name = config.get("theme")
    if not name and isinstance(brand, dict):
        name = brand.get("theme")
    return dict(THEMES.get(name or "editorial", THEMES["editorial"]))


def hex_rgb(value):
    raw = (value or "#FAF8F4").lstrip("#")
    return tuple(int(raw[i : i + 2], 16) for i in (0, 2, 4))


def top_right_mark(brand):
    return (brand or {}).get("top_right_mark") or (brand or {}).get("name") or "BrandName"


def headline_font_family(brand):
    return (brand or {}).get("headline_font_family") or "WenQuanYi Micro Hei, Noto Sans CJK SC, sans-serif"

EXPRESSIONS = {
    "smile": "M54 64c4 6 16 6 20 0",
    "curious": "M56 66c6 2 12 0 16-3",
    "surprised": "M60 66a4 5 0 1 0 8 0a4 5 0 1 0 -8 0",
    "calm": "M54 64c4 5 16 5 20 0",
    "presenting": "M52 63c6 7 18 7 24 0",
    "thinking": "M56 66h16",
    "laptop": "M54 65c5 4 15 4 20 0",
}


def chapter_label(index, title):
    return f"{int(index):02d} / {title}"


def header_state(scene, brand, spec):
    allow = character_allowed(scene, spec.get("aspect") or "3:4")
    show_host = bool(brand.get("show_host")) and allow
    show_mascot = bool(brand.get("show_mascot", True)) and allow
    if spec.get("aspect") != "3:4":
        show_host = bool(brand.get("show_host"))
        show_mascot = bool(brand.get("show_mascot", True))
        if scene.get("character") is False:
            show_host = False
            show_mascot = False
    return {
        "chapter": chapter_label(scene.get("index", 1), scene.get("chapter", "")),
        "brand": brand.get("name") or "BrandName",
        "show_host": show_host,
        "show_mascot": show_mascot,
        "expression": (brand.get("host_avatar") or {}).get("expression", "calm"),
        "avatar_src": (brand.get("host_avatar") or {}).get("src") or "assets/v019/host-avatar.svg",
        "mascot_src": (brand.get("host_avatar") or {}).get("mascot") or "assets/v019/mascot.svg",
        "chapter_box": spec["chapter"],
        "avatar_box": spec["avatar"],
        "top_right_mark": top_right_mark(brand),
        "headline_font_family": headline_font_family(brand),
    }


def outro_for(fmt, brand):
    if fmt in ("tool", "workflow"):
        return {
            "kind": "cta",
            "avatar": True,
            "tagline": brand.get("tagline") or "把复杂技术讲清楚",
            "cta": brand.get("cta") or "Follow / Save",
        }
    return {
        "kind": "choice",
        "takeaway": brand.get("takeaway") or "先看机制，再下结论。",
        "choices": brand.get("choices")
        or [
            {"id": "A", "label": "先看演示"},
            {"id": "B", "label": "先看原理"},
            {"id": "C", "label": "先看边界"},
        ],
        "cta": "Comment A / B / C",
    }


def avatar_svg(expression="calm"):
    mouth = EXPRESSIONS.get(expression, EXPRESSIONS["calm"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">'
        f'<circle cx="64" cy="64" r="62" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>'
        f'<circle cx="64" cy="54" r="22" fill="#F3D2B3"/>'
        f'<path d="M30 112c6-24 22-34 34-34s28 10 34 34" fill="#2F5D50"/>'
        f'<circle cx="56" cy="52" r="3" fill="{INK}"/>'
        f'<circle cx="72" cy="52" r="3" fill="{INK}"/>'
        f'<path d="{mouth}" fill="none" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>'
        f"</svg>"
    )
