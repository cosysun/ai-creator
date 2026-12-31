"""HTML scene renderer for storyboard, covers, and offline smoke previews."""

from __future__ import annotations

import html
import json
from pathlib import Path

from .brandkit import avatar_svg, header_state, headline_font_family, outro_for, theme_of
from .layout import ACCENT, INK, PAPER, dual_headline, highlight_caption, subtitle_style

ROOT = Path(__file__).resolve().parents[2]


def _esc(value):
    return html.escape(str(value or ""), quote=True)


def _box(box):
    return f"left:{box['x']}px;top:{box['y']}px;width:{box['w']}px;height:{box['h']}px;"


def paper_css(spec):
    badge = int(spec.get("badge_min") or 24)
    body = int(spec.get("body_min") or 28)
    theme = spec.get("theme") or {}
    paper = theme.get("paper") or spec.get("paper") or PAPER
    grid = theme.get("grid") or "#efeae2"
    card = theme.get("card") or "#fffdf8"
    line = theme.get("line") or "#e6e0d6"
    shadow = theme.get("shadow") or "0 10px 30px rgba(28,25,23,.08)"
    radius = int(theme.get("radius") or 20)
    border = theme.get("border") or f"1px solid {line}"
    headline_font = spec.get("headline_font_family") or "WenQuanYi Micro Hei, Noto Sans CJK SC, sans-serif"
    return f"""
    *{{box-sizing:border-box;}}
    html,body{{margin:0;padding:0;background:{paper};color:{INK};
      font-family:'WenQuanYi Micro Hei','Noto Sans CJK SC',sans-serif;font-size:{body}px;}}
    .canvas{{position:relative;width:{spec['width']}px;height:{spec['height']}px;overflow:hidden;
      background-color:{paper};
      background-image:linear-gradient({grid} 1px,transparent 1px),linear-gradient(90deg,{grid} 1px,transparent 1px);
      background-size:24px 24px;}}
    .abs, .card, .pill{{box-sizing:border-box;}}
    .abs{{position:absolute;}}
    .pill{{display:inline-flex;align-items:center;padding:0 16px;border-radius:999px;background:#fff;
      border:{border};font-weight:700;font-size:{badge}px;}}
    .card{{background:{card};border:{border};border-radius:{radius}px;
      box-shadow:{shadow};padding:20px;font-size:{body}px;}}
    .muted{{color:#6B6560;font-size:{body}px;}}
    .accent{{color:{ACCENT};}}
    h2,h3{{margin:0 0 12px;font-size:{max(body+4, 36)}px;}}
    [data-role="headline"]{{font-family:{headline_font};}}
    """


def subtitle_html(text, keyword, spec):
    style = subtitle_style()
    parts = highlight_caption(text, keyword)
    inner = _esc(parts["before"])
    if parts["keyword"]:
        inner += f'<span class="accent">{_esc(parts["keyword"])}</span>'
        inner += _esc(parts["after"])
    box = spec["subtitle"]
    size = int(spec.get("subtitle_size") or 36)
    weight = 800 if spec.get("editorial") else 750
    color = style["color"]
    shadow = style["shadow"]
    if spec.get("alert"):
        color = "#FAF8F4"
        shadow = "0 1px 10px rgba(0,0,0,.45)"
    return (
        f'<div class="abs" data-role="subtitle" data-badge="0" style="{_box(box)}display:flex;align-items:center;'
        f'justify-content:center;text-align:center;font-size:{size}px;font-weight:{weight};color:{color};'
        f'text-shadow:{shadow};">{inner}</div>'
    )


def headline_html(scene, spec):
    if not spec.get("editorial") or not spec.get("headline"):
        return ""
    painted = dual_headline(
        scene.get("headline") or scene.get("title") or scene.get("chapter") or "",
        scene.get("headline2") or "",
        scene.get("accent_words") or ([scene.get("keyword")] if scene.get("keyword") else []),
    )
    def line(part):
        return f'{_esc(part["before"])}<span class="accent">{_esc(part["keyword"])}</span>{_esc(part["after"])}'
    box = spec["headline"]
    size = int(spec.get("headline_size") or 57)
    return (
        f'<div class="abs" data-role="headline" style="{_box(box)}font-size:{size}px;font-weight:800;'
        f'line-height:1.15;overflow:hidden;">{line(painted["line1"])}'
        f'<div>{line(painted["line2"])}</div></div>'
    )


def header_html(scene, brand, spec):
    state = header_state(scene, brand, spec)
    bits = [
        f'<div class="abs pill" data-role="chapter" style="{_box(state["chapter_box"])}">{_esc(state["chapter"])}</div>'
    ]
    mark = state.get("top_right_mark") or state.get("brand") or "BrandName"
    mark_box = dict(state["avatar_box"])
    mark_box["x"] = max(24, mark_box["x"] - 168)
    mark_box["w"] = 160
    bits.append(
        f'<div class="abs" data-role="brand-mark" style="{_box(mark_box)}display:flex;align-items:center;'
        f'justify-content:flex-end;font-weight:800;font-size:24px;">{_esc(mark)}</div>'
    )
    if state["show_host"] or state["show_mascot"]:
        avatar = avatar_svg(state["expression"])
        bits.append(
            f'<div class="abs" data-role="avatar" style="{_box(state["avatar_box"])}border-radius:50%;overflow:hidden;">{avatar}</div>'
        )
    return "".join(bits)


def evidence_html(kind, spec, payload):
    stage = spec["stage"]
    title = _esc(payload.get("title") or "Screen evidence")
    note = _esc(payload.get("note") or "关键状态")
    if kind == "screencast-rail":
        rail_w = 420 if spec["aspect"] == "16:9" else 0
        main_w = stage["w"] - (rail_w + 20 if rail_w else 0)
        rail = ""
        if rail_w:
            rail = (
                f'<div class="card" style="position:absolute;right:0;top:0;width:{rail_w}px;height:{stage["h"]}px;">'
                f'<div class="muted">Callout</div><h3>{note}</h3><p>右侧注释轨保持细字可读。</p></div>'
            )
        return (
            f'<div class="abs" data-role="evidence" style="{_box(stage)}overflow:hidden;">'
            f'<div style="position:absolute;left:0;top:0;width:{main_w}px;height:{stage["h"]}px;'
            f'background:#1f2933;border-radius:18px;color:#f8fafc;padding:24px;">{title}'
            f'<div style="margin-top:24px;height:70%;background:#111827;border-radius:12px;"></div></div>{rail}</div>'
        )
    if kind == "window-card":
        return (
            f'<div class="abs" data-role="evidence" style="{_box(stage)}display:flex;align-items:center;justify-content:center;overflow:hidden;">'
            f'<div class="card" style="width:86%;height:78%;position:relative;">'
            f'<div class="pill" style="position:absolute;top:16px;right:16px;background:{ACCENT};color:white;border:0;">Live Screen</div>'
            f'<h3>{title}</h3><div style="height:58%;background:#f3efe7;border-radius:12px;margin:12px 0;"></div>'
            f'<ul><li>打开面板</li><li>核对输出</li><li>保存结果</li></ul></div></div>'
        )
    return (
        f'<div class="abs" data-role="evidence" style="{_box(stage)}display:flex;gap:20px;overflow:hidden;">'
        f'<div class="card" style="flex:1.3;position:relative;">'
        f'<div class="muted">https://example.test/news</div><h3>{title}</h3>'
        f'<p>正文细字在移动端仍需可读。<span style="background:#fde68a;padding:0 4px;">{note}</span></p>'
        f'<div style="position:absolute;left:24px;right:24px;bottom:24px;height:8px;background:{ACCENT};opacity:.7;"></div></div>'
        f'<div class="card" style="flex:.8;"><div class="muted">Extract</div><h3>{note}</h3><p>侧栏抽出关键句，避免观众眯眼读原页。</p></div></div>'
    )


def component_html(kind, spec, payload):
    stage = spec["stage"]
    title = _esc(payload.get("title") or kind)
    body = {
        "vector-map": _vector_map(payload),
        "entity-grid": _entity_grid(payload),
        "coin-gavel": _coin_gavel(payload),
        "countdown": _countdown(payload),
        "breaking-ekg": _breaking(payload),
        "toggle-group": _toggles(payload),
        "lab-gate": _lab_gate(payload),
        "compare-cards": _compare(payload),
        "node-topology": _topology(payload),
        "sandbox-flow": _sandbox(payload),
        "chat-sim": _chat(payload),
        "subagent-bars": _bars(payload),
        "resource-gauge": _gauge(payload),
        "outro": _outro(payload, spec),
        "split-compare": _split_compare(payload),
        "icon-grid-2x2": _icon_grid(payload),
        "dark-studio-timeline": _studio_timeline(payload),
        "scale-bar-chart": _scale_bars(payload),
        "full-bleed-alert": _full_bleed_alert(payload),
        "kinetic-poster": _kinetic_poster(payload),
        "financial-area-chart": _finance_chart(payload),
        "vertical-timeline-ladder": _timeline_ladder(payload),
        "real-web-frame": _real_web_frame(payload),
    }.get(kind, f'<div class="card" style="height:100%;"><h2>{title}</h2><p>{_esc(payload.get("body") or "")}</p></div>')
    return f'<div class="abs" data-role="component" data-kind="{_esc(kind)}" style="{_box(stage)}overflow:hidden;">{body}</div>'


def _vector_map(payload):
    pins = payload.get("pins") or [{"x": 28, "y": 40, "label": "Lab A"}, {"x": 62, "y": 58, "label": "Lab B"}]
    dots = "".join(
        f'<div style="position:absolute;left:{p["x"]}%;top:{p["y"]}%;transform:translate(-50%,-50%);">'
        f'<div style="width:16px;height:16px;border-radius:50%;background:{ACCENT};"></div>'
        f'<div class="pill" style="margin-top:6px;">{_esc(p["label"])}</div></div>'
        for p in pins
    )
    return f'<div class="card" data-role="stage-visual" style="height:100%;position:relative;"><h3>{_esc(payload.get("title") or "Vector Map")}</h3><div style="position:relative;height:78%;background:#e7d3b0;border-radius:16px;">{dots}</div></div>'


def _entity_grid(payload):
    cells = payload.get("entities") or [f"Node {i}" for i in range(1, 10)]
    items = "".join(
        f'<div style="background:#1C1917;color:#FAF8F4;border-radius:14px;display:flex;align-items:center;justify-content:center;font-weight:700;">{_esc(c)}</div>'
        for c in cells[:9]
    )
    return f'<div class="card" style="height:100%;"><h3>{_esc(payload.get("title") or "Entity Grid")}</h3><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;height:78%;">{items}</div></div>'


def _coin_gavel(payload):
    return (
        f'<div class="card" style="height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;">'
        f'<div style="width:140px;height:140px;border-radius:50%;border:8px solid {ACCENT};display:flex;align-items:center;justify-content:center;font-size:42px;position:relative;">'
        f'¥<div style="position:absolute;width:150px;height:8px;background:{ACCENT};transform:rotate(-28deg);"></div></div>'
        f'<div class="pill">Gavel Slam</div><div class="accent" style="font-size:28px;font-weight:800;">REJECTED</div></div>'
    )


def _countdown(payload):
    value = _esc(payload.get("value") or "07")
    return (
        f'<div class="card" style="height:100%;display:flex;align-items:center;justify-content:center;">'
        f'<div style="width:280px;height:280px;border-radius:50%;border:16px solid #e6e0d6;display:flex;align-items:center;justify-content:center;position:relative;">'
        f'<div style="position:absolute;inset:18px;border-radius:50%;border:10px solid {ACCENT};"></div>'
        f'<div style="font-size:84px;font-weight:800;">{value}</div></div></div>'
    )


def _breaking(payload):
    return (
        f'<div style="height:100%;display:flex;flex-direction:column;gap:16px;">'
        f'<div class="card" style="display:flex;justify-content:space-between;"><b>Breaking</b><span class="muted">now</span></div>'
        f'<div class="card" style="flex:1;"><h3>{_esc(payload.get("title") or "Live monitor")}</h3>'
        f'<svg viewBox="0 0 600 160" width="100%" height="160"><polyline fill="none" stroke="{ACCENT}" stroke-width="4" points="0,80 40,80 60,20 80,140 110,80 200,80 230,40 250,120 280,80 600,80"/></svg></div></div>'
    )


def _toggles(payload):
    items = payload.get("items") or [{"name": "Model A", "on": True}, {"name": "Model B", "on": False}]
    rows = []
    for item in items:
        on = bool(item.get("on"))
        color = "#16a34a" if on else "#dc2626"
        rows.append(
            f'<div class="card" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">'
            f'<b>{_esc(item.get("name"))}</b><div style="width:64px;height:34px;border-radius:999px;background:{color};"></div></div>'
        )
    warn = f'<div class="pill" style="background:#fee2e2;color:#991b1b;border:0;">Warning</div>'
    return f'<div style="height:100%;">{"".join(rows)}{warn}</div>'


def _lab_gate(payload):
    return (
        f'<div class="card" style="height:100%;display:grid;grid-template-columns:1.2fr .8fr;gap:16px;">'
        f'<div><h3>Frontier Lab</h3><p class="muted">Training panel</p><div style="height:60%;background:#111827;border-radius:12px;"></div></div>'
        f'<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;">'
        f'<div style="width:90px;height:70px;border:8px solid {INK};border-radius:12px 12px 8px 8px;position:relative;">'
        f'<div style="position:absolute;left:22px;top:-28px;width:30px;height:30px;border:8px solid {INK};border-bottom:0;border-radius:20px 20px 0 0;"></div></div>'
        f'<div class="accent" style="font-weight:800;">FREEZE</div></div></div>'
    )


def _compare(payload):
    left = _esc(payload.get("left") or "Plan A")
    right = _esc(payload.get("right") or "Plan B")
    return (
        f'<div class="card" data-role="stage-visual" style="height:100%;display:grid;grid-template-columns:1fr auto 1fr;gap:16px;align-items:center;">'
        f'<div class="card" style="height:70%;"><h3>{left}</h3></div><div class="pill">VS</div>'
        f'<div class="card" style="height:70%;position:relative;opacity:.7;"><h3>{right}</h3>'
        f'<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:96px;color:{ACCENT};">×</div></div></div>'
    )


def _topology(payload):
    return (
        f'<div class="card" style="height:100%;"><h3>Node Topology</h3>'
        f'<svg viewBox="0 0 640 360" width="100%" height="80%">'
        f'<circle cx="120" cy="180" r="36" fill="#fff" stroke="{INK}" stroke-width="3"/>'
        f'<circle cx="320" cy="80" r="36" fill="#fff" stroke="{INK}" stroke-width="3"/>'
        f'<circle cx="320" cy="280" r="36" fill="#fff" stroke="{INK}" stroke-width="3"/>'
        f'<circle cx="520" cy="180" r="36" fill="#fff" stroke="{ACCENT}" stroke-width="3"/>'
        f'<path d="M156 180H284M156 168L284 92M156 192L284 268M356 80H484M356 280H484" stroke="{INK}" stroke-dasharray="8 8" fill="none"/>'
        f"</svg></div>"
    )


def _sandbox(payload):
    return (
        f'<div class="card" data-role="stage-visual" style="height:100%;"><h3>Simulation Sandbox</h3>'
        f'<div style="display:flex;gap:12px;margin-top:24px;">'
        f'<div class="pill">Path A</div><div class="pill" style="opacity:.4;text-decoration:line-through;">Path B</div>'
        f'<div class="pill" style="background:{ACCENT};color:white;border:0;">Locked C</div></div></div>'
    )


def _chat(payload):
    return (
        f'<div class="card" data-role="stage-visual" style="height:100%;display:flex;flex-direction:column;justify-content:center;gap:20px;">'
        f'<div class="card" style="align-self:flex-start;max-width:78%;">用户：这一步为什么失败？</div>'
        f'<div class="card" style="align-self:flex-end;max-width:78%;background:#fff7ed;">助手：先核对输入，再重试。<span class="pill" style="margin-left:8px;">420ms</span></div></div>'
    )


def _bars(payload):
    rows = payload.get("tasks") or [("Retrieve", 80), ("Reason", 55), ("Write", 30)]
    bits = []
    for name, pct in rows:
        bits.append(
            f'<div style="margin-bottom:14px;"><div style="display:flex;justify-content:space-between;"><b>{_esc(name)}</b><span>{int(pct)}%</span></div>'
            f'<div style="height:14px;background:#efeae2;border-radius:99px;"><div style="width:{int(pct)}%;height:100%;background:{ACCENT};border-radius:99px;"></div></div></div>'
        )
    return f'<div class="card" style="height:100%;"><h3>Subagent Tasks</h3>{"".join(bits)}</div>'


def _gauge(payload):
    value = int(payload.get("value") or 72)
    return (
        f'<div class="card" style="height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;">'
        f'<h3>Device Resource</h3><div style="width:240px;height:240px;border-radius:50%;background:conic-gradient({ACCENT} {value}%, #efeae2 0);display:flex;align-items:center;justify-content:center;">'
        f'<div style="width:160px;height:160px;border-radius:50%;background:{PAPER};display:flex;align-items:center;justify-content:center;font-size:42px;font-weight:800;">{value}%</div></div></div>'
    )


def _outro(payload, spec):
    outro = payload.get("outro") or {}
    if outro.get("kind") == "cta":
        return (
            f'<div class="card" style="height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;">'
            f'<div style="width:120px;height:120px;">{avatar_svg("smile")}</div>'
            f'<h2>{_esc(outro.get("tagline"))}</h2>'
            f'<div class="pill" style="background:{ACCENT};color:white;border:0;font-size:28px;">{_esc(outro.get("cta"))}</div></div>'
        )
    cards = "".join(
        f'<div class="card" style="flex:1;text-align:center;"><b>{_esc(c["id"])}</b><p>{_esc(c["label"])}</p></div>'
        for c in outro.get("choices") or []
    )
    return (
        f'<div style="height:100%;display:flex;flex-direction:column;gap:16px;">'
        f'<div class="card"><div class="muted">One-sentence takeaway</div><h2>{_esc(outro.get("takeaway"))}</h2></div>'
        f'<div style="display:flex;gap:12px;flex:1;">{cards}</div>'
        f'<div class="pill" style="align-self:center;background:{ACCENT};color:white;border:0;">{_esc(outro.get("cta"))}</div></div>'
    )


def _split_compare(payload):
    left = _esc(payload.get("left") or "Keep the source")
    right = _esc(payload.get("right") or "Skip the guess")
    return (
        f'<div data-role="stage-visual" style="height:100%;display:grid;grid-template-columns:1fr 1fr;gap:0;border-radius:20px;overflow:hidden;">'
        f'<div class="card" style="border-radius:0;background:#fff;"><div class="muted">Left</div><h2>{left}</h2></div>'
        f'<div class="card" style="border-radius:0;background:#1C1917;color:#FAF8F4;"><div class="muted" style="color:#d6d3d1;">Right</div><h2>{right}</h2></div></div>'
    )


def _icon_grid(payload):
    items = payload.get("items") or [("Search", 1), ("Rank", 1), ("Cite", 0), ("Answer", 0)]
    cells = []
    for name, done in items[:4]:
        ring = ACCENT if done else "#e6e0d6"
        cells.append(
            f'<div class="card" style="display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;">'
            f'<div style="width:84px;height:84px;border-radius:50%;border:8px solid {ring};"></div><b>{_esc(name)}</b></div>'
        )
    return f'<div data-role="stage-visual" style="height:100%;display:grid;grid-template-columns:1fr 1fr;gap:16px;">{"".join(cells)}</div>'


def _studio_timeline(payload):
    return (
        f'<div data-role="stage-visual" style="height:100%;background:#111827;color:#F8FAFC;border-radius:20px;padding:20px;display:flex;flex-direction:column;gap:16px;">'
        f'<div style="flex:1;background:#0b1220;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:32px;">NLE Monitor</div>'
        f'<svg viewBox="0 0 600 80" width="100%" height="80"><polyline fill="none" stroke="{ACCENT}" stroke-width="3" points="0,40 30,20 60,55 90,30 120,48 180,40 240,18 300,60 360,36 420,44 480,22 540,50 600,40"/></svg>'
        f'<div style="display:flex;flex-direction:column;gap:8px;"><div style="height:18px;background:#334155;border-radius:6px;"></div>'
        f'<div style="height:18px;width:72%;background:{ACCENT};border-radius:6px;"></div></div></div>'
    )


def _scale_bars(payload):
    rows = payload.get("rows") or [("Baseline", 42), ("Demo Studio", 78), ("TechBrief", 63)]
    bits = []
    for name, value in rows:
        bits.append(
            f'<div style="margin-bottom:18px;"><div style="display:flex;justify-content:space-between;font-size:32px;"><b>{_esc(name)}</b><span>{int(value)}</span></div>'
            f'<div style="height:22px;background:#efeae2;border-radius:8px;"><div style="width:{int(value)}%;height:100%;background:{ACCENT};border-radius:8px;"></div></div></div>'
        )
    ticks = "".join(f'<span>{n}</span>' for n in (0, 25, 50, 75, 100))
    return f'<div class="card" data-role="stage-visual" style="height:100%;"><h3>Scale comparison</h3>{"".join(bits)}<div class="muted" style="display:flex;justify-content:space-between;">{ticks}</div></div>'


def _full_bleed_alert(payload):
    title = _esc(payload.get("title") or "Stop and verify")
    return (
        f'<div data-role="stage-visual" data-alert="1" style="height:100%;background:#7f1d1d;color:#FAF8F4;border-radius:0;display:flex;align-items:center;justify-content:center;text-align:center;padding:40px;">'
        f'<div><div class="pill" style="background:#fecaca;color:#7f1d1d;border:0;">Alert</div><h2 style="font-size:64px;margin-top:20px;">{title}</h2></div></div>'
    )


def _kinetic_poster(payload):
    title = _esc(payload.get("title") or "READ THE GATE")
    return (
        f'<div class="card" data-role="stage-visual" style="height:100%;display:flex;align-items:center;justify-content:center;text-align:center;">'
        f'<div style="font-size:96px;font-weight:800;line-height:0.95;">{title}</div></div>'
    )


def _finance_chart(payload):
    ticker = _esc(payload.get("ticker") or "128.4")
    return (
        f'<div class="card" data-role="stage-visual" style="height:100%;">'
        f'<div class="muted">TechBrief Index</div><div style="font-size:72px;font-weight:800;">{ticker}</div>'
        f'<svg viewBox="0 0 640 280" width="100%" height="62%"><path d="M0 220 L80 200 L160 210 L240 160 L320 170 L400 110 L480 120 L560 70 L640 50 L640 280 L0 280 Z" fill="rgba(217,78,42,.18)"/>'
        f'<polyline fill="none" stroke="{ACCENT}" stroke-width="5" points="0,220 80,200 160,210 240,160 320,170 400,110 480,120 560,70 640,50"/></svg></div>'
    )


def _timeline_ladder(payload):
    steps = payload.get("steps") or ["Ask", "Retrieve", "Check", "Answer"]
    rows = []
    for i, step in enumerate(steps[:4], 1):
        color = ACCENT if i <= int(payload.get("active") or 2) else "#e6e0d6"
        rows.append(
            f'<div style="display:flex;gap:16px;align-items:center;min-height:90px;">'
            f'<div style="width:18px;height:18px;border-radius:50%;background:{color};"></div>'
            f'<div class="card" style="flex:1;"><b>0{i}</b> {_esc(step)}</div></div>'
        )
    return f'<div class="card" data-role="stage-visual" style="height:100%;display:flex;gap:18px;"><div style="width:6px;background:#e6e0d6;border-radius:99px;margin:20px 0;"></div><div style="flex:1;">{"".join(rows)}</div></div>'


def _real_web_frame(payload):
    src = payload.get("src") or ""
    hide_chips = bool(payload.get("hideChips") or payload.get("hide_chips"))
    full_bleed = bool(payload.get("fullBleed") or payload.get("full_bleed") or payload.get("clean"))
    chrome = payload.get("chrome") or payload.get("web_chrome") or "macos"
    img = f'<img src="{_esc(src)}" alt="Captured page" style="width:100%;height:100%;object-fit:cover;object-position:top;"/>' if src else '<div style="height:100%;background:#e5e7eb;"></div>'
    blur = ""
    for box in payload.get("blur") or []:
        blur += f'<div style="position:absolute;left:{box["x"]}%;top:{box["y"]}%;width:{box["w"]}%;height:{box["h"]}%;backdrop-filter:blur(12px);background:rgba(255,255,255,.35);"></div>'
    chips = ""
    if not hide_chips and not full_bleed and chrome == "macos":
        chips = (
            '<span style="width:12px;height:12px;border-radius:50%;background:#f87171;"></span>'
            '<span style="width:12px;height:12px;border-radius:50%;background:#fbbf24;"></span>'
            '<span style="width:12px;height:12px;border-radius:50%;background:#34d399;"></span>'
        )
    bar = ""
    body_h = "100%"
    if not full_bleed:
        bar = (
            f'<div style="height:44px;background:#f8fafc;display:flex;align-items:center;gap:8px;padding:0 14px;border-bottom:1px solid #E5E7EB;">'
            f'{chips}<span class="muted" style="margin-left:8px;">https://example.test/docs</span></div>'
        )
        body_h = "calc(100% - 44px)"
    spotlight = ""
    if not full_bleed:
        spotlight = f'<div style="position:absolute;left:12%;top:28%;width:46%;height:22%;border:4px solid {ACCENT};box-shadow:0 0 0 999px rgba(28,25,23,.28);"></div>'
    return (
        f'<div class="card" data-role="stage-visual" style="height:100%;padding:0;overflow:hidden;">'
        f'{bar}<div style="position:relative;height:{body_h};">{img}{blur}{spotlight}</div></div>'
    )


def scene_html(config, scene, index):
    spec = dict(config["layout"])
    brand = config["brand"]
    spec["theme"] = spec.get("theme") or theme_of(brand, config)
    spec["headline_font_family"] = brand.get("headline_font_family") or headline_font_family(brand)
    scene = dict(scene, index=index)
    kind = scene.get("component") or "card"
    payload = dict(scene.get("props") or {})
    payload.setdefault("title", scene.get("title") or scene.get("chapter"))
    if kind in ("full-bleed-alert",):
        spec["alert"] = True
    if kind.startswith("evidence:"):
        stage = evidence_html(kind.split(":", 1)[1], spec, payload)
    elif kind == "outro":
        payload["outro"] = outro_for(config["format"], brand)
        stage = component_html("outro", spec, payload)
    else:
        stage = component_html(kind, spec, payload)
    caption = scene.get("caption") or scene.get("title") or ""
    keyword = scene.get("keyword") or ""
    canvas_bg = "background:#7f1d1d;" if spec.get("alert") else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{paper_css(spec)}</style></head>
<body><div class="canvas" style="{canvas_bg}">{header_html(scene, brand, spec)}{headline_html(scene, spec)}{stage}{subtitle_html(caption, keyword, spec)}</div></body></html>"""


def write_scene(config, scene, index, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(scene_html(config, scene, index), encoding="utf-8")
    return dest
