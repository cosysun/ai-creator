"""Procedural UI SFX library and action-to-sound mapping."""

from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

RATE = 24000
LIBRARY = ("whoosh", "pop", "switch", "ekg", "slam", "tick", "ding", "kaching", "buzzer")
ACTION_MAP = {
    "enter": "pop",
    "highlight": "ding",
    "transition": "whoosh",
    "money": "kaching",
    "error": "buzzer",
    "reject": "buzzer",
    "toggle": "switch",
    "slam": "slam",
}


def resolve_sfx(action, override=None):
    if override:
        if override not in LIBRARY:
            raise ValueError("未知音效 " + override)
        return override
    if action not in ACTION_MAP:
        raise ValueError("未知动作 " + str(action))
    return ACTION_MAP[action]


def _tone(freq, duration, rate=RATE, decay=8.0, volume=0.4):
    n = int(rate * duration)
    t = np.arange(n) / rate
    env = np.exp(-decay * t)
    return (volume * env * np.sin(2 * math.pi * freq * t)).astype(np.float32)


def synthesize(name, rate=RATE):
    if name not in LIBRARY:
        raise ValueError("未知音效 " + name)
    if name == "whoosh":
        n = int(rate * 0.28)
        t = np.arange(n) / rate
        noise = np.random.default_rng(7).normal(0, 1, n).astype(np.float32)
        sweep = np.sin(2 * math.pi * (400 + 1800 * t / t[-1]) * t)
        env = np.hanning(n).astype(np.float32)
        wave_f = 0.22 * env * (0.55 * noise + 0.45 * sweep)
    elif name == "pop":
        wave_f = _tone(720, 0.09, rate, decay=28, volume=0.45)
    elif name == "switch":
        wave_f = np.concatenate([_tone(420, 0.04, rate, 30, 0.3), _tone(260, 0.06, rate, 24, 0.28)])
    elif name == "ekg":
        wave_f = np.concatenate(
            [_tone(880, 0.04, rate, 20, 0.2), np.zeros(int(rate * 0.05), np.float32), _tone(880, 0.04, rate, 20, 0.2)]
        )
    elif name == "slam":
        n = int(rate * 0.22)
        t = np.arange(n) / rate
        wave_f = (0.55 * np.exp(-14 * t) * np.sin(2 * math.pi * 90 * t)).astype(np.float32)
    elif name == "tick":
        wave_f = _tone(1400, 0.03, rate, decay=50, volume=0.25)
    elif name == "ding":
        wave_f = _tone(1320, 0.22, rate, decay=10, volume=0.32) + _tone(1980, 0.22, rate, decay=12, volume=0.12)
    elif name == "kaching":
        wave_f = np.concatenate([_tone(980, 0.08, rate, 16, 0.3), _tone(1480, 0.16, rate, 10, 0.28)])
    else:
        n = int(rate * 0.28)
        t = np.arange(n) / rate
        wave_f = (0.28 * np.sign(np.sin(2 * math.pi * 180 * t)) * np.exp(-6 * t)).astype(np.float32)
    peak = float(np.max(np.abs(wave_f))) or 1.0
    return np.clip(wave_f / peak * 0.7, -0.95, 0.95).astype(np.float32)


def write_wav(path, samples, rate=RATE):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as handle:
        handle.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        handle.writeframes(pcm.tobytes())
    return path


def write_library(folder, rate=RATE):
    folder = Path(folder)
    paths = {}
    for name in LIBRARY:
        paths[name] = write_wav(folder / f"{name}.wav", synthesize(name, rate), rate)
    return paths
