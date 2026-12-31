"""Volcengine Doubao Speech 2.0 adapter. Live calls need explicit cloud authorization."""

from __future__ import annotations

import base64
import json
import os
import uuid
from dataclasses import dataclass, field

from .timestamps import canonical_words, repair_words

ENDPOINT = "https://openspeech.bytedance.com/api/v3/tts/unidirectional"
RESOURCE_ID = "seed-tts-2.0"
DEFAULT_SPEECH_RATE = 5


@dataclass(frozen=True)
class Settings:
    key: str = field(repr=False)
    speaker: str = field(repr=False)
    resource_id: str = RESOURCE_ID
    speech_rate: int = DEFAULT_SPEECH_RATE
    context_texts: tuple = ()


def settings(speaker=None, speech_rate=None, context_texts=None, resource_id=None):
    key = (os.getenv("VOLCENGINE_SPEECH_API_KEY") or "").strip()
    if not key or key.startswith("${") or not key.isascii() or any(c.isspace() for c in key):
        raise ValueError("请在本地环境变量配置 VOLCENGINE_SPEECH_API_KEY")
    voice = (speaker or os.getenv("VOLCENGINE_SPEECH_SPEAKER") or "").strip()
    if not voice or voice == "YOUR_SPEAKER_ID":
        raise ValueError("请配置 speaker 或 VOLCENGINE_SPEECH_SPEAKER")
    rate = DEFAULT_SPEECH_RATE if speech_rate is None else int(speech_rate)
    if not -50 <= rate <= 100:
        raise ValueError("speech_rate 范围为 -50 到 100")
    texts = tuple(context_texts or ())
    return Settings(key, voice, resource_id or RESOURCE_ID, rate, texts)


def request_headers(cfg, request_id=None):
    return {
        "X-Api-Key": cfg.key,
        "X-Api-Resource-Id": cfg.resource_id,
        "X-Api-Request-Id": request_id or str(uuid.uuid4()),
        "Content-Type": "application/json",
        "Connection": "keep-alive",
    }


def request_body(cfg, text):
    spoken = (text or "").strip()
    if not spoken:
        raise ValueError("合成文本不能为空")
    additions = {}
    if cfg.context_texts:
        additions["context_texts"] = list(cfg.context_texts)[:1]
    body = {
        "req_params": {
            "text": spoken,
            "speaker": cfg.speaker,
            "audio_params": {
                "format": "mp3",
                "sample_rate": 24000,
                "speech_rate": cfg.speech_rate,
                "enable_subtitle": True,
            },
        }
    }
    if additions:
        body["req_params"]["additions"] = json.dumps(additions, ensure_ascii=False)
    return body


def parse_stream(payload):
    if isinstance(payload, bytes):
        payload = payload.decode("utf-8")
    decoder = json.JSONDecoder()
    idx = 0
    chunks = []
    words = []
    usage = None
    text = payload.strip()
    while idx < len(text):
        while idx < len(text) and text[idx].isspace():
            idx += 1
        if idx >= len(text):
            break
        obj, end = decoder.raw_decode(text, idx)
        idx = end
        code = int(obj.get("code", 0) or 0)
        if code not in (0, 20000000):
            raise RuntimeError(f"Doubao 错误码 {code}")
        data = obj.get("data")
        if data:
            chunks.append(base64.b64decode(data))
        sentence = obj.get("sentence") or {}
        if sentence.get("words"):
            words.extend(sentence["words"])
        if obj.get("usage"):
            usage = obj["usage"]
    audio = b"".join(chunks)
    if not audio:
        raise RuntimeError("Doubao 未返回有效音频")
    return {"audio": audio, "words": canonical_words(words), "usage": usage}


def synthesize(cfg, text, allow_cloud=False, transport=None):
    if not allow_cloud:
        raise ValueError("Doubao 合成需要明确云端许可 --allow-cloud")
    body = request_body(cfg, text)
    headers = request_headers(cfg)
    if transport is None:
        transport = _http_post
    raw = transport(ENDPOINT, headers, body)
    return parse_stream(raw)


def calibrate(result, samples=None, rate=24000, whisper_words=None):
    words = repair_words(result.get("words") or [], samples=samples, rate=rate, whisper_words=whisper_words)
    out = dict(result)
    out["words"] = words
    out["unit"] = "ms"
    return out


def _http_post(url, headers, body):
    if url != ENDPOINT:
        raise ValueError("请使用 Doubao 官方接口地址")
    try:
        import httpx
    except ImportError as exc:
        raise RuntimeError("Doubao 合成需要 httpx") from exc
    try:
        with httpx.Client(timeout=120, follow_redirects=False) as client:
            response = client.post(url, headers=headers, json=body)
            response.raise_for_status()
            return response.text
    except Exception:
        raise RuntimeError("Doubao 请求或响应异常，未重试，请先核对调用记录") from None
