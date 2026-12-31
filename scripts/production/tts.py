"""Multi-engine TTS facade. Default production path remains recorded voice."""

from __future__ import annotations

from . import doubao


def synthesize(provider, text, *, allow_cloud=False, own_voice=False, mock=False, **kwargs):
    name = (provider or "").strip().lower()
    if name not in ("doubao", "minimax"):
        raise ValueError("tts.provider 仅支持 doubao 或 minimax")
    if mock:
        return mock_result(text, provider=name)
    if name == "doubao":
        cfg = doubao.settings(
            speaker=kwargs.get("speaker"),
            speech_rate=kwargs.get("speech_rate"),
            context_texts=kwargs.get("context_texts"),
            resource_id=kwargs.get("resource_id"),
        )
        raw = doubao.synthesize(cfg, text, allow_cloud=allow_cloud, transport=kwargs.get("transport"))
        return doubao.calibrate(raw, samples=kwargs.get("samples"), whisper_words=kwargs.get("whisper_words"))
    if not (allow_cloud and own_voice):
        raise ValueError("MiniMax 需要本人授权与云端合成许可 --own-voice --allow-cloud")
    import minimax_voice as minimax

    cfg = minimax.settings()
    lines = [line for line in text.splitlines() if line.strip()] or [text]
    body = minimax.request_body(cfg, lines, float(kwargs.get("speed", 1.0)))
    audio = minimax.synthesize(cfg, body)
    return {"audio": audio, "words": [], "provider": "minimax", "model": cfg.model, "unit": "ms"}


def mock_result(text, provider="doubao"):
    spoken = "".join(ch for ch in (text or "") if not ch.isspace())
    words = []
    t = 80
    for ch in spoken:
        dur = 30 if ch.isascii() and ch.isalnum() else 140
        words.append({"text": ch, "start_ms": t, "end_ms": t + dur, "confidence": 0.92})
        t += dur
    if words:
        words[-1]["confidence"] = 0.0
        words[-1]["end_ms"] = words[-1]["start_ms"] + 20
    return {
        "audio": b"",
        "words": words,
        "provider": provider,
        "model": "mock",
        "unit": "ms",
        "mock": True,
    }
