#!/usr/bin/env python3
"""Search, cache and normalize Pexels stock B-roll for Remotion OffthreadVideo.

Live search reads PEXELS_API_KEY from the environment and never logs the key.
Offline --mock needs no key and no network. Downloaded clips stay in a local
cache; they are not committed to the public repository.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SEARCH_URL = "https://api.pexels.com/v1/videos/search"
USER_AGENT = "ai-creator-broll/0.23"
ORIENTATIONS = ("landscape", "portrait", "square")
ASPECTS = {
    "16:9": (1920, 1080, "landscape"),
    "3:4": (1080, 1440, "portrait"),
    "9:16": (1080, 1920, "portrait"),
}
GRADES = {
    "none": None,
    "dark": "eq=brightness=-0.06:contrast=1.08:saturation=0.86",
    "vignette": "eq=brightness=-0.04:contrast=1.06:saturation=0.9,vignette=PI/5",
    "cinematic": "eq=brightness=-0.07:contrast=1.12:saturation=0.82,vignette=PI/4.5",
}
SECRET_ENV = "PEXELS_API_KEY"


def _cache_root(path=None):
    root = Path(path or os.environ.get("BROLL_CACHE") or (Path.cwd() / ".cache" / "broll"))
    root.mkdir(parents=True, exist_ok=True)
    return root


def media_digest(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _media_cache(cache_dir, mock):
    directory = _cache_root(cache_dir) / ("mock" if mock else "live")
    directory.mkdir(exist_ok=True)
    return directory


def _key_fingerprint(query, orientation, min_width, min_height, min_duration, max_duration):
    payload = json.dumps(
        {
            "query": query,
            "orientation": orientation,
            "min_width": min_width,
            "min_height": min_height,
            "min_duration": min_duration,
            "max_duration": max_duration,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def mock_catalog():
    """Deterministic stand-in videos. IDs are fixtures, not live Pexels records."""
    return [
        {
            "id": 900001,
            "width": 1920,
            "height": 1080,
            "url": "https://www.pexels.com/video/fixture-900001/",
            "image": "https://images.pexels.com/videos/900001/fixture.jpg",
            "duration": 8,
            "user": {"id": 1, "name": "Fixture Wide", "url": "https://www.pexels.com/@fixture-wide"},
            "video_files": [
                {
                    "id": 1,
                    "quality": "hd",
                    "file_type": "video/mp4",
                    "width": 1920,
                    "height": 1080,
                    "fps": 30,
                    "link": "mock://900001/1920x1080",
                },
                {
                    "id": 2,
                    "quality": "sd",
                    "file_type": "video/mp4",
                    "width": 1280,
                    "height": 720,
                    "fps": 30,
                    "link": "mock://900001/1280x720",
                },
            ],
        },
        {
            "id": 900002,
            "width": 1280,
            "height": 720,
            "url": "https://www.pexels.com/video/fixture-900002/",
            "image": "https://images.pexels.com/videos/900002/fixture.jpg",
            "duration": 12,
            "user": {"id": 2, "name": "Fixture Small", "url": "https://www.pexels.com/@fixture-small"},
            "video_files": [
                {
                    "id": 3,
                    "quality": "hd",
                    "file_type": "video/mp4",
                    "width": 1280,
                    "height": 720,
                    "fps": 24,
                    "link": "mock://900002/1280x720",
                }
            ],
        },
        {
            "id": 900003,
            "width": 1080,
            "height": 1920,
            "url": "https://www.pexels.com/video/fixture-900003/",
            "image": "https://images.pexels.com/videos/900003/fixture.jpg",
            "duration": 6,
            "user": {"id": 3, "name": "Fixture Tall", "url": "https://www.pexels.com/@fixture-tall"},
            "video_files": [
                {
                    "id": 4,
                    "quality": "hd",
                    "file_type": "video/mp4",
                    "width": 1080,
                    "height": 1920,
                    "fps": 30,
                    "link": "mock://900003/1080x1920",
                }
            ],
        },
        {
            "id": 900004,
            "width": 1920,
            "height": 1080,
            "url": "https://www.pexels.com/video/fixture-900004/",
            "image": "https://images.pexels.com/videos/900004/fixture.jpg",
            "duration": 3,
            "user": {"id": 4, "name": "Fixture Short", "url": "https://www.pexels.com/@fixture-short"},
            "video_files": [
                {
                    "id": 5,
                    "quality": "hd",
                    "file_type": "video/mp4",
                    "width": 1920,
                    "height": 1080,
                    "fps": 25,
                    "link": "mock://900004/1920x1080",
                }
            ],
        },
    ]


def orientation_of(width, height):
    if width == height:
        return "square"
    return "landscape" if width > height else "portrait"


def pick_file(video, min_width, min_height):
    files = []
    for item in video.get("video_files") or []:
        width = int(item.get("width") or 0)
        height = int(item.get("height") or 0)
        if width >= min_width and height >= min_height and item.get("link"):
            files.append(item)
    if not files:
        return None
    files.sort(key=lambda item: (int(item["width"]) * int(item["height"]), float(item.get("fps") or 0)))
    return files[0]


def attribution(video, chosen=None):
    user = video.get("user") or {}
    return {
        "pexels_id": int(video["id"]),
        "page_url": video.get("url") or "",
        "photographer": user.get("name") or "",
        "photographer_url": user.get("url") or "",
        "source": "Pexels",
        "license": "Pexels License",
        "duration_s": int(video.get("duration") or 0),
        "width": int((chosen or video).get("width") or video.get("width") or 0),
        "height": int((chosen or video).get("height") or video.get("height") or 0),
        "credit": f"Video by {user.get('name') or 'Pexels'} on Pexels",
    }


def filter_videos(videos, orientation=None, min_width=1920, min_height=1080, min_duration=None, max_duration=None):
    kept = []
    for video in videos:
        width = int(video.get("width") or 0)
        height = int(video.get("height") or 0)
        duration = int(video.get("duration") or 0)
        if orientation and orientation_of(width, height) != orientation:
            continue
        if min_duration is not None and duration < min_duration:
            continue
        if max_duration is not None and duration > max_duration:
            continue
        chosen = pick_file(video, min_width, min_height)
        if not chosen:
            continue
        kept.append({"video": video, "file": chosen, "meta": attribution(video, chosen)})
    return kept


def _read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def live_search(query, orientation=None, size="medium", per_page=15, page=1, opener=None):
    key = os.environ.get(SECRET_ENV, "").strip()
    if not key:
        raise ValueError("缺少环境变量 PEXELS_API_KEY；离线请加 --mock")
    params = {"query": query, "per_page": max(1, min(int(per_page), 80)), "page": max(1, int(page))}
    if orientation:
        if orientation not in ORIENTATIONS:
            raise ValueError("orientation 仅支持 landscape / portrait / square")
        params["orientation"] = orientation
    if size:
        params["size"] = size
    url = SEARCH_URL + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(
        url,
        headers={"Authorization": key, "User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    try:
        handle = (opener or urllib.request.urlopen)(request, timeout=30)
        with handle as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise ValueError(f"Pexels 检索失败，HTTP {exc.code}") from None
    except urllib.error.URLError as exc:
        raise ValueError("Pexels 检索失败，请检查网络") from exc
    return payload.get("videos") or []


def search(
    query,
    orientation=None,
    min_width=1920,
    min_height=1080,
    min_duration=None,
    max_duration=None,
    mock=False,
    cache_dir=None,
    per_page=15,
    opener=None,
):
    if not str(query or "").strip():
        raise ValueError("需要语义关键词")
    cache = _media_cache(cache_dir, mock)
    stamp = _key_fingerprint(query, orientation, min_width, min_height, min_duration, max_duration)
    index_path = cache / f"search-{stamp}-{per_page}.json"
    if index_path.is_file():
        cached = _read_json(index_path)
        cached["cache_hit"] = True
        return cached
    videos = mock_catalog() if mock else live_search(query, orientation=orientation, per_page=per_page, opener=opener)
    hits = filter_videos(
        videos,
        orientation=orientation,
        min_width=min_width,
        min_height=min_height,
        min_duration=min_duration,
        max_duration=max_duration,
    )
    result = {
        "query": query,
        "mock": bool(mock),
        "orientation": orientation,
        "min_width": min_width,
        "min_height": min_height,
        "min_duration": min_duration,
        "max_duration": max_duration,
        "cache_hit": False,
        "hits": [
            {
                "pexels_id": item["meta"]["pexels_id"],
                "duration_s": item["meta"]["duration_s"],
                "width": int(item["file"]["width"]),
                "height": int(item["file"]["height"]),
                "fps": item["file"].get("fps"),
                "link": item["file"]["link"],
                "attribution": item["meta"],
            }
            for item in hits
        ],
    }
    _write_json(index_path, result)
    return result


def _ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


def write_mock_clip(path, width, height, seconds=2, color="0x334155"):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    _ffmpeg(
        "-f",
        "lavfi",
        "-i",
        f"color=c={color}:s={width}x{height}:d={seconds}:r=30",
        "-pix_fmt",
        "yuv420p",
        str(path),
    )
    return path


def download(hit, cache_dir=None, mock=False):
    cache = _media_cache(cache_dir, mock)
    pexels_id = int(hit["pexels_id"] if "pexels_id" in hit else hit["attribution"]["pexels_id"])
    raw = cache / f"pexels-{pexels_id}.mp4"
    meta_path = cache / f"pexels-{pexels_id}.json"
    if mock != str(hit.get("link", "")).startswith("mock://"):
        raise ValueError("素材模式与请求不符")
    if raw.is_file() and meta_path.is_file():
        meta = _read_json(meta_path)
        meta["cache_hit"] = True
        meta["path"] = str(raw)
        return meta
    if mock:
        write_mock_clip(raw, int(hit["width"]), int(hit["height"]), seconds=min(2, int(hit.get("duration_s") or 2)))
    else:
        request = urllib.request.Request(hit["link"], headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=60) as response, raw.open("wb") as out:
            out.write(response.read())
    meta = dict(hit.get("attribution") or {})
    meta.update(
        {
            "pexels_id": pexels_id,
            "path": str(raw), "mock": bool(mock),
            "cache_hit": False,
            "source": "Pexels",
        }
    )
    _write_json(meta_path, meta)
    return meta


def normalize(src, dest, aspect="16:9", fps=30, grade="none"):
    if aspect not in ASPECTS:
        raise ValueError("aspect 仅支持 16:9 / 3:4 / 9:16")
    if grade not in GRADES:
        raise ValueError("未知调色预设")
    width, height, _ = ASPECTS[aspect]
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    filters = [
        f"scale={width}:{height}:force_original_aspect_ratio=increase",
        f"crop={width}:{height}",
        f"fps={int(fps)}",
        "format=yuv420p",
    ]
    if GRADES[grade]:
        filters.append(GRADES[grade])
        filters.append("format=yuv420p")
    _ffmpeg(
        "-i",
        str(Path(src).resolve(strict=True)),
        "-an",
        "-vf",
        ",".join(filters),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(dest),
    )
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,avg_frame_rate,pix_fmt,codec_name",
            "-of",
            "json",
            str(dest),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    stream = json.loads(probe.stdout)["streams"][0]
    audio = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(dest)],
        check=True,
        capture_output=True,
        text=True,
    )
    return {
        "path": str(dest),
        "width": int(stream["width"]),
        "height": int(stream["height"]),
        "pix_fmt": stream.get("pix_fmt"),
        "codec": stream.get("codec_name"),
        "fps": stream.get("avg_frame_rate"),
        "has_audio": bool(audio.stdout.strip()),
        "grade": grade,
        "aspect": aspect,
    }


def fetch_and_normalize(
    query,
    dest,
    aspect="16:9",
    mock=False,
    cache_dir=None,
    grade="none",
    min_duration=None,
    max_duration=None,
    pick=0,
):
    if aspect == "16:9":
        orientation, min_width, min_height = "landscape", 1920, 1080
    elif aspect == "3:4":
        orientation, min_width, min_height = "portrait", 1080, 1440
    else:
        orientation, min_width, min_height = "portrait", 1080, 1920
    result = search(
        query,
        orientation=orientation,
        min_width=min_width,
        min_height=min_height,
        min_duration=min_duration,
        max_duration=max_duration,
        mock=mock,
        cache_dir=cache_dir,
    )
    if not result["hits"]:
        raise ValueError("没有符合方向、分辨率和时长的素材")
    hit = result["hits"][min(int(pick), len(result["hits"]) - 1)]
    raw = download(hit, cache_dir=cache_dir, mock=mock)
    report = normalize(raw["path"], dest, aspect=aspect, grade=grade)
    sidecar = Path(str(dest) + ".json")
    payload = {"mock": bool(mock), "query": query, "hit": hit, "normalize": report, "attribution": hit["attribution"]}
    payload["sha256"] = media_digest(dest)
    _write_json(sidecar, payload)
    return payload


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    find = sub.add_parser("search", help="按关键词检索并过滤")
    find.add_argument("--query", required=True)
    find.add_argument("--orientation", choices=ORIENTATIONS)
    find.add_argument("--min-width", type=int, default=1920)
    find.add_argument("--min-height", type=int, default=1080)
    find.add_argument("--min-duration", type=int)
    find.add_argument("--max-duration", type=int)
    find.add_argument("--mock", action="store_true")
    find.add_argument("--cache", type=Path)

    pull = sub.add_parser("fetch", help="下载检索结果中的一条并写归属元数据")
    pull.add_argument("--query", required=True)
    pull.add_argument("--pick", type=int, default=0)
    pull.add_argument("--mock", action="store_true")
    pull.add_argument("--cache", type=Path)
    pull.add_argument("--aspect", choices=tuple(ASPECTS), default="16:9")

    prep = sub.add_parser("normalize", help="ffmpeg 标准化为 Remotion 可读的 30fps yuv420p")
    prep.add_argument("src")
    prep.add_argument("dest")
    prep.add_argument("--aspect", choices=tuple(ASPECTS), default="16:9")
    prep.add_argument("--grade", choices=tuple(GRADES), default="none")

    ready = sub.add_parser("prepare", help="检索、下载并标准化一条可直接铺进成片的 B-roll")
    ready.add_argument("--query", required=True)
    ready.add_argument("dest")
    ready.add_argument("--aspect", choices=tuple(ASPECTS), default="16:9")
    ready.add_argument("--grade", choices=tuple(GRADES), default="cinematic")
    ready.add_argument("--mock", action="store_true")
    ready.add_argument("--cache", type=Path)
    ready.add_argument("--min-duration", type=int)
    ready.add_argument("--max-duration", type=int)

    args = parser.parse_args(argv)
    try:
        if args.cmd == "search":
            print(json.dumps(search(
                args.query,
                orientation=args.orientation,
                min_width=args.min_width,
                min_height=args.min_height,
                min_duration=args.min_duration,
                max_duration=args.max_duration,
                mock=args.mock,
                cache_dir=args.cache,
            ), ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "fetch":
            width, height, orientation = ASPECTS[args.aspect]
            result = search(
                args.query,
                orientation=orientation,
                min_width=1920 if args.aspect == "16:9" else 1080,
                min_height=1080 if args.aspect == "16:9" else (1440 if args.aspect == "3:4" else 1920),
                mock=args.mock,
                cache_dir=args.cache,
            )
            if not result["hits"]:
                raise ValueError("没有符合条件的素材")
            hit = result["hits"][min(args.pick, len(result["hits"]) - 1)]
            print(json.dumps(download(hit, cache_dir=args.cache, mock=args.mock), ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "normalize":
            print(json.dumps(normalize(args.src, args.dest, aspect=args.aspect, grade=args.grade), ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "prepare":
            print(json.dumps(fetch_and_normalize(
                args.query,
                args.dest,
                aspect=args.aspect,
                mock=args.mock,
                cache_dir=args.cache,
                grade=args.grade,
                min_duration=args.min_duration,
                max_duration=args.max_duration,
            ), ensure_ascii=False, indent=2))
            return 0
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    return 1


if __name__ == "__main__":
    sys.exit(main())
