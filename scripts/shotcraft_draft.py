"""Stage a Jianying draft from a silent plate, captions and optional foley."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess


def clock(plan):
    fps, cuts = plan["fps"], plan["cuts"]
    if type(fps) is not int or fps <= 0 or len(cuts) < 2 or cuts[0] != 0 or any(
        type(x) is not int for x in cuts
    ) or any(b <= a for a, b in zip(cuts, cuts[1:])):
        raise ValueError("需要正整数帧率和从第零帧开始递增的切点")
    end = 0
    for a, b, text in plan["captions"]:
        if type(a) is not int or type(b) is not int or not end <= a < b <= cuts[-1] or not text.strip():
            raise ValueError("字幕重叠、为空或越界")
        end = b
    return lambda frame: round(frame * 1_000_000 / fps)


def export(plan, plate, dest, audio=None):
    import pyJianYingDraft as draft

    us = clock(plan)
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                                              "-of", "json", str(plate.resolve())]))["streams"]
    if len(info) != 1 or info[0]["codec_type"] != "video":
        raise ValueError("必须提供无声视频底片")
    video = info[0]
    cuts = plan["cuts"]
    if int(video["nb_frames"]) != cuts[-1] or abs(float(video["duration"])*1e6-us(cuts[-1])) > 1000:
        raise ValueError("底片与时间线长度不一致")
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    folder = draft.DraftFolder(str(dest.parent.resolve()))
    project = folder.create_draft(dest.name, video["width"], video["height"], fps=plan["fps"])
    media = dest.resolve() / "media"
    media.mkdir()
    src = draft.VideoMaterial(str(shutil.copyfile(plate, media / ("plate"+plate.suffix))))
    project.append_track(draft.TrackSpec(draft.TrackType.video, name="画面"))
    project.append_track(draft.TrackSpec(draft.TrackType.text, name="字幕"))
    for a, b in zip(cuts, cuts[1:]):
        span = draft.Timerange(us(a), us(b)-us(a))
        project.add_segment(draft.VideoSegment(src, span, source_timerange=span), "画面")
    for a, b, text in plan["captions"]:
        pos = plan.get("caption_y", {}).get(str(a), .87)
        if not 0 < pos < 1:
            raise ValueError("字幕高度须为 0–1 的相对位置")
        project.add_segment(draft.TextSegment(text, draft.Timerange(us(a), us(b)-us(a)),
            style=draft.TextStyle(size=3.1, bold=True, align=1),
            clip_settings=draft.ClipSettings(transform_y=1-2*pos),
            background=draft.TextBackground(color="#122A42", round_radius=0.35)), "字幕")
    if audio:
        sound = draft.AudioMaterial(str(shutil.copyfile(audio, media / ("foley"+audio.suffix))))
        project.append_track(draft.TrackSpec(draft.TrackType.audio, name="音效"))
        project.add_segment(draft.AudioSegment(sound, draft.Timerange(0, min(sound.duration, us(cuts[-1])))), "音效")
    project.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("plan", "plate", "dest"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--audio", type=Path)
    args = parser.parse_args()
    export(json.loads(args.plan.read_text(encoding="utf8")), args.plate, args.dest, args.audio)
