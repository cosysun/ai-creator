"""Stage-03 HTML/CSS cover templates driven by JSON. Generic sample content only."""

from __future__ import annotations

import html
import json
from pathlib import Path

from .html_render import paper_css
from .layout import ACCENT, INK, PAPER

SIZES = {"3:4": (1080, 1440), "4:3": (1440, 1080)}


def load_cover(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate_cover(data)


def validate_cover(data):
    aspect = data.get("aspect") or "3:4"
    if aspect not in SIZES:
        raise ValueError("封面仅支持 3:4 或 4:3")
    headline = (data.get("headline") or "").strip()
    if not headline:
        raise ValueError("封面缺少 headline")
    width, height = SIZES[aspect]
    return {
        "aspect": aspect,
        "width": width,
        "height": height,
        "headline": headline,
        "tag": data.get("tag") or "Concept",
        "brand": data.get("brand") or "BrandName",
        "host": data.get("host") or "assets/v019/host-avatar.svg",
        "kicker": data.get("kicker") or "AI Explainer",
    }


def cover_html(data):
    spec = validate_cover(data) if "width" not in data else data
    layout = {
        "width": spec["width"],
        "height": spec["height"],
    }
    host = spec["host"]
    host_tag = f'<img src="{html.escape(host)}" alt="HostAvatar" style="width:280px;height:280px;object-fit:contain;"/>'
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
{paper_css(layout)}
.wrap{{display:flex;height:100%;padding:64px;box-sizing:border-box;gap:32px;}}
.left{{flex:1.2;display:flex;flex-direction:column;justify-content:center;gap:20px;}}
.right{{flex:.8;display:flex;align-items:center;justify-content:center;}}
h1{{font-size:{72 if spec["aspect"]=="3:4" else 64}px;line-height:1.15;margin:0;}}
.tag{{display:inline-flex;align-self:flex-start;width:fit-content;background:{ACCENT};color:white;border-radius:999px;padding:8px 16px;font-weight:700;}}
</style></head><body><div class="canvas"><div class="wrap">
<div class="left"><div class="muted">{html.escape(spec["kicker"])} · {html.escape(spec["brand"])}</div>
<div class="tag">{html.escape(spec["tag"])}</div>
<h1>{html.escape(spec["headline"])}</h1></div>
<div class="right">{host_tag}</div>
</div></div></body></html>"""


def write_cover(config, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(cover_html(config), encoding="utf-8")
    return dest
