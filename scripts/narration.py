"""Decode audio and align the original spoken script. No speech generation."""

from difflib import SequenceMatcher
from pathlib import Path
import re, subprocess, unicodedata, wave

FPS = 30
RATE = 24000
MODELS = {
    "recorded": "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17",
}


def script_lines(text):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    lines = []
    for raw in text.splitlines():
        if raw.strip() and not raw.lstrip().startswith("#"):
            for s in re.split(r"(?<=[。！？；!?])", raw.strip()):
                s = s.strip()
                if not clean(s):
                    if lines:
                        lines[-1] += s
                    continue
                lines.append(s)
    if not lines:
        raise ValueError("请先写入纯口播 script.md")
    return lines


def clean(s):
    return "".join(
        c for c in unicodedata.normalize("NFKC", s).casefold() if c.isalnum()
    )


def stamp(frame):
    sec, ms = divmod(round(frame * 1000 / FPS), 1000)
    return f"{sec//3600:02}:{sec//60%60:02}:{sec%60:02},{ms:03}"


def srt(cues):
    return "\n".join(
        f"{i}\n{stamp(c['at'])} --> {stamp(c['end'])}\n{c['text']}\n"
        for i, c in enumerate(cues, 1)
    )


def parse_srt(text, lines, frames):
    def frame(s):
        h, m, t, ms = map(int, re.split("[:,.]", s))
        if max(m, t) > 59:
            raise ValueError("字幕时分秒格式错误")
        return round(((h * 60 + m) * 60 + t + ms / 1000) * FPS)

    items = re.split(r"\n[ \t]*\n", text.replace("\r", "").strip().lstrip("\ufeff"))
    if len(items) != len(lines):
        raise ValueError("校时字幕须与口播逐句对应")
    result = []
    time = r"(\d{2,}:\d\d:\d\d[,.]\d{3})"
    for i, (block, line) in enumerate(zip(items, lines), 1):
        parts = block.splitlines()
        match = (
            re.fullmatch(time + r"\s*-->\s*" + time, parts[1].strip())
            if len(parts) >= 3
            else None
        )
        if not match or clean("".join(parts[2:])) != clean(line):
            raise ValueError(f"第 {i} 条字幕格式或正文不匹配")
        start, end = map(frame, match.groups())
        if not (0 <= start < end <= frames) or (result and start < result[-1]["end"]):
            raise ValueError(f"第 {i} 条字幕越界或重叠")
        result.append(dict(at=start, end=end, text=line))
    return result


def align(lines, words, frames):
    """Match monotone character anchors. Interpolate only inside flagged gaps."""
    units = [clean(t) for t in lines]
    source = "".join(units)
    heard = "".join(c for c, _ in words)
    if not heard or frames < len(lines):
        raise ValueError("没有可用语音或时长不足")
    matcher = SequenceMatcher(None, source, heard, autojunk=False)
    matched = {
        i + k: j + k for i, j, n in matcher.get_matching_blocks() for k in range(n)
    }
    issues = []
    if len(matched) / max(len(heard), len(source)) < 0.5:
        raise ValueError("整段录音与口播差异过大，请核对稿件，或提供校对后的 SRT")
    for kind, i, j, a, b in matcher.get_opcodes():
        if kind != "equal" and max(j - i, b - a) >= 4:
            issues.append(f"核对改口或漏读「{source[i:j]}」 / 「{heard[a:b]}」")
    anchors = {k: round(words[v][1] * FPS) for k, v in matched.items()}
    anchors[len(source)] = frames
    anchors.setdefault(0, 0)
    import bisect

    keys = sorted(anchors)

    def estimate(k):
        if k in anchors:
            return anchors[k]
        r = bisect.bisect(keys, k)
        a, b = keys[r - 1 : r + 1]
        return round(anchors[a] + (anchors[b] - anchors[a]) * (k - a) / (b - a))

    cues = []
    offset = 0
    for n, (line, unit) in enumerate(zip(lines, units), 1):
        coverage = sum(k in matched for k in range(offset, offset + len(unit))) / len(
            unit
        )
        start = estimate(offset)
        lower = cues[-1]["at"] + 1 if cues else 0
        at = min(max(start, lower), frames - len(lines) + n - 1)
        if (
            at != start
            or coverage < 0.65
            or (offset not in matched and offset + 1 not in matched)
        ):
            issues.append(f"第 {n} 句需要校时，匹配 {coverage:.0%}")
        offset += len(unit)
        cues.append(
            dict(
                at=at,
                end=max(at + 1, estimate(offset - 1) + 6),
                text=line,
                matched=round(coverage, 3),
            )
        )
    for i, cue in enumerate(cues):
        cue["end"] = min(cue["end"], cues[i + 1]["at"] if i + 1 < len(cues) else frames)
    return cues, issues


def require_files(d, *names):
    for name in names:
        if not (d / name).is_file():
            raise ValueError(f"缺少模型文件 {d.name}/{name}，见 docs/STUDIOS.md")


def audio(path, rate=RATE):
    import numpy as np

    # One local audio stream only. Do not fetch remote media.
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-ar",
            str(rate),
            "-ac",
            "1",
            "-f",
            "f32le",
            "-",
        ]
    )
    x = np.frombuffer(data, dtype="<f4")
    if not x.size or not np.isfinite(x).all() or abs(x).max() < 0.0001:
        raise ValueError("未检测到有效声音")
    return x


def write_audio(path, samples):
    import numpy as np

    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


def recognize(x, d):
    import sherpa_onnx as so

    require_files(d, "model.int8.onnx", "tokens.txt")
    r = so.OfflineRecognizer.from_sense_voice(
        str(d / "model.int8.onnx"), str(d / "tokens.txt"), num_threads=3
    )
    words = []
    for pos in range(0, len(x), 24 * 16000):
        start = max(0, pos - 2 * 16000)
        stream = r.create_stream()
        stream.accept_waveform(16000, x[start : pos + 26 * 16000])
        r.decode_stream(stream)
        result = stream.result
        for token, t in zip(result.tokens, result.timestamps):
            when = start / 16000 + t
            if pos / 16000 <= when < pos / 16000 + 24:
                words.extend((ch, round(when, 3)) for ch in clean(token))
    return words
