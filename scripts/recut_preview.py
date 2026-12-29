"""Recut a 30 fps, 24 kHz master with a silent visual insert. Candidate only."""
import argparse
import json
import subprocess
from pathlib import Path


def filters(parts, start, stop):
    """Frame ranges are zero-based and end-exclusive on both timelines."""
    last = total = 0
    selections, audio = [], []
    for index, (a, b) in enumerate(parts):
        if type(a) is not int or type(b) is not int or not last <= a < b:
            raise ValueError("Expected ordered, non-overlapping frame ranges")
        selections.append(f"between(n,{a},{b-1})")
        audio.append(
            f"[0:a]atrim=start_sample={a*800}:end_sample={b*800},"
            f"asetpts=PTS-STARTPTS,afade=t=in:d=0.008,"
            f"afade=t=out:st={(b-a)/30-.01}:d=0.009[a{index}];"
        )
        total += b - a
        last = b
    if type(start) is not int or type(stop) is not int or not 0 <= start < stop <= total:
        raise ValueError("Insert must fit inside the edited timeline")
    video = (
        f"[0:v]select='{'+'.join(selections)}',setpts=N/(30*TB)[base];"
        f"[1:v]setpts=PTS+{start}/30/TB[patch];"
        f"[base][patch]overlay=eof_action=pass:enable='between(n,{start},{stop-1})'[out];"
    )
    labels = ''.join(f"[a{i}]" for i in range(len(parts)))
    return video + ''.join(audio) + labels + f"concat=n={len(parts)}:v=0:a=1[a]"


def probe(path, selector):
    info = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", selector,
        "-show_streams", "-of", "json", path,
    ])
    return json.loads(info)["streams"][0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("master", "insert", "plan", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.output.name == "approved.mp4" or args.output.exists():
        parser.error("Provide a new candidate output path")
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    parts = plan["ranges"]
    start, stop = plan["insert"]
    graph = filters(parts, start, stop)
    source, patch = [probe(path, "v:0") for path in (args.master, args.insert)]
    for stream, required in ((source, parts[-1][1]), (patch, stop-start)):
        if (stream["r_frame_rate"] != "30/1" or stream["avg_frame_rate"] != "30/1"
                or int(stream.get("nb_frames", 0)) < required):
            parser.error("Both inputs need enough frames at constant 30 fps")
    if any(source[key] != patch[key] for key in ("width", "height")):
        parser.error("Insert dimensions must match the master")
    sound = probe(args.master, "a:0")
    if sound["sample_rate"] != "24000" or float(sound["duration"]) < parts[-1][1]/30:
        parser.error("Master needs complete 24 kHz audio")
    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-n", "-i", args.master, "-i", args.insert,
        "-filter_complex", graph, "-map", "[out]", "-map", "[a]",
        "-c:v", "libx264", "-threads", "7", "-crf", "16", "-preset", "veryfast",
        "-c:a", "aac", "-b:a", "112k", "-movflags", "+faststart", args.output,
    ], check=True)


if __name__ == "__main__":
    main()
