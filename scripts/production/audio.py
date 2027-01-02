"""Broadcast vocal chain, pulsing BGM bed, ducked mix, and frame-synced SFX."""

from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np

from .sfx import RATE, synthesize as synth_sfx, write_wav
from .timestamps import event_time_ms

VOCAL_FILTER = (
    "highpass=f=85,"
    "equalizer=f=3200:t=q:w=1.1:g=2.0,"
    "treble=g=3.0:f=6300,"
    "acompressor=threshold=-18dB:ratio=2.6:attack=12:release=180:makeup=2"
)


def read_wav(path):
    with wave.open(str(path), "rb") as handle:
        rate = handle.getframerate()
        channels = handle.getnchannels()
        width = handle.getsampwidth()
        frames = handle.readframes(handle.getnframes())
    if width != 2:
        raise ValueError("仅支持 16-bit WAV")
    data = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32767.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data, rate


def write_wav_samples(path, samples, rate=RATE):
    return write_wav(path, samples, rate)


def ffmpeg(*args):
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    subprocess.run(cmd, check=True)


def measure_loudness(path):
    proc = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(Path(path).resolve(strict=True)),
            "-map", "0:a:0",
            "-af",
            "loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    # FFmpeg 7 may append muxer statistics after loudnorm's JSON.
    for start in reversed([i for i, char in enumerate(proc.stderr) if char == "{"]):
        try:
            data, _ = json.JSONDecoder().raw_decode(proc.stderr[start:])
            if "input_i" in data and "input_tp" in data:
                break
        except ValueError:
            continue
    else:
        raise ValueError("FFmpeg 未返回有效的 loudnorm 统计")
    return {
        "input_i": float(data["input_i"]),
        "input_tp": float(data["input_tp"]),
        "input_lra": float(data["input_lra"]),
        "input_thresh": float(data["input_thresh"]),
        "target_offset": float(data.get("target_offset", 0)),
    }


def vocal_chain(src, dest, target_lufs=-15):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    mid = dest.with_suffix(".pre.wav")
    ffmpeg("-i", str(src), "-af", VOCAL_FILTER, "-ac", "1", "-ar", str(RATE), str(mid))
    stats = measure_loudness(mid)
    filt = (
        "loudnorm=I={i}:TP=-1.5:LRA=11:measured_I={mi}:measured_TP={mtp}:"
        "measured_LRA={mlra}:measured_thresh={mth}:offset={off}:linear=true"
    ).format(
        i=target_lufs,
        mi=stats["input_i"],
        mtp=stats["input_tp"],
        mlra=stats["input_lra"],
        mth=stats["input_thresh"],
        off=stats["target_offset"],
    )
    ffmpeg("-i", str(mid), "-af", filt, "-ac", "1", "-ar", str(RATE), str(dest))
    mid.unlink(missing_ok=True)
    samples, _ = read_wav(dest)
    peak = float(np.max(np.abs(samples))) if len(samples) else 0
    if peak >= 0.999:
        raise ValueError("人声处理后出现削波")
    return dest


PHONE_LOW_HZ = 100
PHONE_HIGH_HZ = 10000
DEFAULT_ACTS = (
    {"id": "open", "weight": 0.18, "bpm": 126, "energy": 1.0, "mood": "suspense"},
    {"id": "explain", "weight": 0.64, "bpm": 86, "energy": 0.42, "mood": "calm"},
    {"id": "close", "weight": 0.18, "bpm": 114, "energy": 0.84, "mood": "lift"},
)


def make_bgm(duration_s, bpm=118, rate=RATE):
    n = max(1, int(duration_s * rate))
    t = np.arange(n) / rate
    beat = 60.0 / bpm
    pulse = 0.5 * (1 + np.sin(2 * math.pi * t / beat - math.pi / 2))
    bass = 0.18 * pulse * np.sin(2 * math.pi * 55 * t)
    fifth = 0.06 * pulse * np.sin(2 * math.pi * 82.5 * t)
    hat = 0.015 * (np.sin(2 * math.pi * 6200 * t) * ((t / (beat / 2)) % 1 < 0.08))
    bed = (bass + fifth + hat).astype(np.float32)
    # Keep the bed out of the vocal presence band.
    return bed


def limit_phone_band(samples, rate=RATE, low=PHONE_LOW_HZ, high=PHONE_HIGH_HZ):
    """Keep energy inside a phone-speaker friendly 100 Hz–10 kHz window."""
    data = np.asarray(samples, dtype=np.float32)
    if data.size == 0:
        return data
    spectrum = np.fft.rfft(data)
    freqs = np.fft.rfftfreq(data.size, 1.0 / rate)
    spectrum[(freqs < low) | (freqs > high)] = 0
    limited = np.fft.irfft(spectrum, n=data.size).astype(np.float32)
    peak = float(np.max(np.abs(limited))) if limited.size else 0
    if peak > 0.99:
        limited *= 0.99 / peak
    return limited


def _act_bed(n, rate, bpm, energy, mood):
    t = np.arange(n) / rate
    beat = 60.0 / max(bpm, 1)
    pulse = 0.5 * (1 + np.sin(2 * math.pi * t / beat - math.pi / 2))
    if mood == "calm":
        pad = 0.07 * energy * np.sin(2 * math.pi * 196 * t)
        fifth = 0.03 * energy * np.sin(2 * math.pi * 294 * t)
        shimmer = 0.008 * energy * np.sin(2 * math.pi * 784 * t)
        return (pad + fifth + shimmer).astype(np.float32)
    body = 0.11 * energy * pulse * np.sin(2 * math.pi * 110 * t)
    fifth = 0.05 * energy * pulse * np.sin(2 * math.pi * 165 * t)
    hat_hz = 4200 if mood == "suspense" else 3600
    hat = 0.012 * energy * (np.sin(2 * math.pi * hat_hz * t) * ((t / (beat / 2)) % 1 < 0.07))
    return (body + fifth + hat).astype(np.float32)


def make_segmented_bgm(duration_s, acts=None, rate=RATE, fade_s=0.45):
    """Multi-act energy curve: suspense open, calm explain, lifted close."""
    n = max(1, int(duration_s * rate))
    acts = list(acts or DEFAULT_ACTS)
    weights = [max(0.01, float(act.get("weight", 1))) for act in acts]
    total = sum(weights)
    out = np.zeros(n, dtype=np.float32)
    fade = max(1, int(fade_s * rate))
    cursor = 0
    spans = []
    for i, act in enumerate(acts):
        length = n - cursor if i == len(acts) - 1 else max(1, int(round(n * weights[i] / total)))
        end = min(n, cursor + length)
        bed = _act_bed(end - cursor, rate, act.get("bpm", 118), float(act.get("energy", 0.6)), act.get("mood", "calm"))
        out[cursor:end] += bed
        spans.append({"id": act.get("id", f"act-{i+1}"), "start": cursor, "end": end, "bpm": act.get("bpm", 118)})
        cursor = end
    for span in spans[1:]:
        start = span["start"]
        left = max(0, start - fade)
        right = min(n, start + fade)
        if right <= left:
            continue
        ramp = np.linspace(0, 1, right - left, dtype=np.float32)
        # Crossfade is already additive at the boundary; soften the join.
        out[left:right] *= 0.72 + 0.28 * np.abs(ramp - 0.5) * 2
    return limit_phone_band(out, rate), spans


def duck_bgm(bgm, speech, duck_db=-19):
    n = min(len(bgm), len(speech))
    bgm = bgm[:n]
    speech = speech[:n]
    win = max(1, int(RATE * 0.02))
    env = np.zeros(n, dtype=np.float32)
    for i in range(0, n, win):
        chunk = speech[i : i + win]
        env[i : i + win] = float(np.sqrt(np.mean(chunk * chunk))) if len(chunk) else 0
    peak = float(env.max()) or 1.0
    voiced = env > max(0.02, peak * 0.08)
    gain = np.where(voiced, 10 ** (duck_db / 20.0), 1.0).astype(np.float32)
    # Smooth the duck envelope.
    kernel = np.ones(win, dtype=np.float32) / win
    gain = np.convolve(gain, kernel, mode="same")
    return bgm * gain


def mix_sfx(base, events, rate=RATE, lead_s=-0.24):
    out = np.array(base, dtype=np.float32, copy=True)
    placed = []
    for event in events or []:
        name = event["sfx"]
        at = event_time_ms(event["start_ms"], event.get("lead_s", lead_s))
        sample = synth_sfx(name, rate)
        start = int(at * rate / 1000)
        end = min(len(out), start + len(sample))
        if start >= len(out):
            continue
        out[start:end] += sample[: end - start] * float(event.get("gain", 0.35))
        placed.append({"sfx": name, "at_ms": at, "keyword": event.get("keyword", "")})
    peak = float(np.max(np.abs(out))) if len(out) else 0
    if peak > 0.99:
        out *= 0.99 / peak
    return out, placed


def master(speech_wav, dest, events=None, bgm=True, lead_s=-0.24, target_lufs=-15, score="pulse"):
    dest = Path(dest)
    voiced = dest.with_name(dest.stem + "-vocal.wav")
    vocal_chain(speech_wav, voiced, target_lufs=target_lufs)
    speech, rate = read_wav(voiced)
    mix = np.array(speech, copy=True)
    spans = []
    if bgm:
        if score == "acts":
            bed, spans = make_segmented_bgm(len(speech) / rate, rate=rate)
        else:
            bed = make_bgm(len(speech) / rate, rate=rate)
        bed = duck_bgm(bed, speech)
        mix = mix + bed[: len(mix)]
    mix, placed = mix_sfx(mix, events or [], rate=rate, lead_s=lead_s)
    write_wav_samples(dest, mix, rate)
    loud = measure_loudness(dest)
    samples, _ = read_wav(dest)
    peak = float(np.max(np.abs(samples))) if len(samples) else 0
    return {
        "path": str(dest),
        "sfx": placed,
        "lufs": loud["input_i"],
        "true_peak": loud["input_tp"],
        "sample_peak": peak,
        "clipped": peak >= 0.999 or loud["input_tp"] > -0.1,
        "score": score if bgm else "none",
        "acts": spans,
    }


def tone_wav(path, seconds=1.2, freq=196, rate=RATE):
    n = int(seconds * rate)
    t = np.arange(n) / rate
    env = np.clip(np.minimum(t / 0.04, (seconds - t) / 0.05), 0, 1)
    samples = (0.2 * env * np.sin(2 * math.pi * freq * t)).astype(np.float32)
    write_wav_samples(path, samples, rate)
    return path
