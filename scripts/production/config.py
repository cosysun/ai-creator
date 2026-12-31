"""Episode production config for v0.19. Generic placeholders only."""

from __future__ import annotations

import json
from pathlib import Path

from .layout import ASPECTS, FORMATS, resolve

TTS_PROVIDERS = ("doubao", "minimax")
EXPRESSIONS = (
    "smile",
    "curious",
    "surprised",
    "calm",
    "presenting",
    "thinking",
    "laptop",
)


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate(data)


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("工程配置必须是 JSON 对象")
    if data.get("schema_version", 1) != 1:
        raise ValueError("仅支持 schema_version 1")
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("缺少 title")
    fmt = data.get("format", "concept")
    if fmt not in FORMATS:
        raise ValueError("format 无效")
    aspect = data.get("aspect")
    if aspect is not None and aspect not in ASPECTS:
        raise ValueError("aspect 无效")
    tts = data.get("tts") or {}
    if tts and not isinstance(tts, dict):
        raise ValueError("tts 必须是对象")
    provider = tts.get("provider", "minimax")
    if provider not in TTS_PROVIDERS:
        raise ValueError("tts.provider 仅支持 doubao 或 minimax")
    brand = data.get("brand") or {}
    avatar = (brand.get("host_avatar") or {}) if isinstance(brand, dict) else {}
    expression = avatar.get("expression", "calm")
    if expression not in EXPRESSIONS:
        raise ValueError("host_avatar.expression 无效")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("至少需要一个 scene")
    for i, scene in enumerate(scenes, 1):
        if not isinstance(scene, dict) or not scene.get("id"):
            raise ValueError(f"第 {i} 个 scene 缺少 id")
        if not scene.get("chapter"):
            raise ValueError(f"第 {i} 个 scene 缺少 chapter")
    layout = resolve(data)
    checked = dict(data)
    checked["format"] = fmt
    checked["aspect"] = layout["aspect"]
    checked["tts"] = {
        "provider": provider,
        "speaker": tts.get("speaker") or "YOUR_SPEAKER_ID",
        "speech_rate": int(tts.get("speech_rate", 5 if provider == "doubao" else 0)),
        "context_texts": list(tts.get("context_texts") or []),
        "resource_id": tts.get("resource_id") or "seed-tts-2.0",
    }
    checked["brand"] = {
        "name": brand.get("name") or "BrandName",
        "tagline": brand.get("tagline") or "把复杂技术讲清楚",
        "show_host": bool(brand.get("show_host", fmt in ("tool", "workflow", "short"))),
        "show_mascot": bool(brand.get("show_mascot", True)),
        "host_avatar": {
            "src": avatar.get("src") or "assets/v019/host-avatar.svg",
            "expression": expression,
            "mascot": avatar.get("mascot") or "assets/v019/mascot.svg",
        },
        "cta": brand.get("cta") or "Follow / Save",
    }
    checked["layout"] = layout
    checked["audio"] = data.get("audio") or {
        "bgm": True,
        "sfx": True,
        "lead_s": -0.24,
        "lufs": -15,
    }
    return checked
