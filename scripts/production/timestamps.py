"""Canonical millisecond word timings and Doubao edge-case repair."""

from __future__ import annotations

import math
import re

COMPRESSED_EN_S = 0.045
TRAILING_CONFIDENCE = 0.05


def seconds_to_ms(value):
    return int(round(float(value) * 1000))


def canonical_words(words):
    result = []
    for item in words or []:
        text = str(item.get("word") or item.get("text") or "")
        if "start_ms" in item:
            start = int(item["start_ms"])
            end = int(item["end_ms"])
        else:
            start = seconds_to_ms(item.get("startTime", item.get("start", 0)))
            end = seconds_to_ms(item.get("endTime", item.get("end", 0)))
        if end < start:
            end = start
        result.append(
            {
                "text": text,
                "start_ms": start,
                "end_ms": end,
                "confidence": float(item.get("confidence", 1.0) or 0.0),
            }
        )
    return result


def is_english_token(text):
    return bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9+.#-]*", text or ""))


def energy_endpoints(samples, rate, floor=0.02):
    if samples is None or len(samples) == 0:
        return 0, 0
    window = max(1, int(rate * 0.01))
    energy = []
    for i in range(0, len(samples), window):
        chunk = samples[i : i + window]
        energy.append(float((chunk * chunk).mean() ** 0.5) if len(chunk) else 0.0)
    peak = max(energy) if energy else 0.0
    thresh = max(floor, peak * 0.08)
    voiced = [i for i, v in enumerate(energy) if v >= thresh]
    if not voiced:
        duration = int(round(len(samples) * 1000 / rate))
        return 0, duration
    start = int(round(voiced[0] * window * 1000 / rate))
    end = int(round(min(len(samples), (voiced[-1] + 1) * window) * 1000 / rate))
    return start, end


def repair_words(words, samples=None, rate=24000, whisper_words=None):
    items = canonical_words(words)
    if whisper_words:
        items = _merge_whisper(items, canonical_words(whisper_words))
    if not items:
        return items
    speech_start, speech_end = energy_endpoints(samples, rate) if samples is not None else (None, None)
    repaired = []
    for i, word in enumerate(items):
        start, end = word["start_ms"], word["end_ms"]
        duration = end - start
        compressed = is_english_token(word["text"]) and duration <= int(COMPRESSED_EN_S * 1000)
        trailing_zero = i == len(items) - 1 and word["confidence"] <= TRAILING_CONFIDENCE
        if compressed:
            neighbor_end = items[i + 1]["start_ms"] if i + 1 < len(items) else (speech_end or end + 80)
            end = max(end, min(neighbor_end, start + 90))
            word = dict(word, end_ms=end, repaired="compressed-english")
        if trailing_zero:
            if speech_end:
                start = min(start, max(speech_start or 0, speech_end - 180))
                end = max(end, speech_end)
            else:
                end = max(end, start + 120)
            word = dict(word, start_ms=start, end_ms=end, repaired="trailing-zero-confidence")
        if speech_start is not None and i == 0 and start < speech_start - 40:
            word = dict(word, start_ms=speech_start, repaired=word.get("repaired") or "lead-silence")
        repaired.append(word)
    for i in range(1, len(repaired)):
        if repaired[i]["start_ms"] < repaired[i - 1]["end_ms"]:
            mid = (repaired[i]["start_ms"] + repaired[i - 1]["end_ms"]) // 2
            repaired[i - 1] = dict(repaired[i - 1], end_ms=mid)
            repaired[i] = dict(repaired[i], start_ms=mid)
        if repaired[i]["end_ms"] < repaired[i]["start_ms"]:
            repaired[i] = dict(repaired[i], end_ms=repaired[i]["start_ms"] + 20)
    return repaired


def _merge_whisper(primary, whisper):
    if not whisper:
        return primary
    if not primary:
        return whisper
    if len(primary) == len(whisper):
        merged = []
        for a, b in zip(primary, whisper):
            if a["end_ms"] - a["start_ms"] <= 30 or a["confidence"] <= TRAILING_CONFIDENCE:
                merged.append(dict(b, text=a["text"] or b["text"], repaired="whisper-fallback"))
            else:
                merged.append(a)
        return merged
    return primary


def words_to_cues(words, max_chars=18):
    cues = []
    buf = []
    start = None
    for word in words:
        if start is None:
            start = word["start_ms"]
        buf.append(word["text"])
        text = "".join(buf)
        if len(text) >= max_chars or word["text"][-1:] in "。！？!?":
            cues.append({"text": text, "start_ms": start, "end_ms": word["end_ms"]})
            buf, start = [], None
    if buf:
        cues.append({"text": "".join(buf), "start_ms": start, "end_ms": words[-1]["end_ms"]})
    return cues


def lead_offset_ms(lead_s=-0.24):
    if not -0.28 <= float(lead_s) <= -0.20:
        raise ValueError("SFX lead time 须在 -0.28s 到 -0.20s 之间")
    return int(round(float(lead_s) * 1000))


def event_time_ms(word_start_ms, lead_s=-0.24):
    return max(0, int(word_start_ms) + lead_offset_ms(lead_s))
