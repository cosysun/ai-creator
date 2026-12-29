"""Offline cover review and explicit draft handoff. Never publishes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
SLOTS = {"douyin": ("3x4", "4x3"), "wechat_channels": ("3x4", "4x3"),
         "xiaohongshu": ("3x4",), "youtube": ("16x9",)}
FIELDS = {"3x4": "vertical3x4Path", "4x3": "horizontal4x3Path", "16x9": "horizontal16x9Path"}
PREFIX = dict(zip(SLOTS, ("douyin", "wechat", "xhs", "youtube")))


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, data):
    with NamedTemporaryFile("w", encoding="utf8", dir=path.parent, delete=False) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    Path(f.name).replace(path)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def linked(name):
    info = read(ROOT / "integrations/upstreams.json")["skills"][name]
    lock = read(ROOT / "integrations/local-lock.json")[name]
    repo = Path(lock["local_checkout"]).resolve()

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()

    src = (ROOT / ".agents/skills" / name).resolve(strict=True)
    if (git("rev-parse", "HEAD") != lock["commit"] or git("status", "--porcelain")
            or git("remote", "get-url", "origin").removesuffix(".git").rstrip("/") != info["repo"]
            or src != repo / info["path"]):
        raise ValueError("上游目录或锁定版本变化，请重新审查")
    return src


def media(path):
    result = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                      "-of", "json", str(path)], text=True)
    return json.loads(result)


def check_text(platform, title, body, tags):
    if not title.strip() or not body.strip() or not isinstance(tags, list) or not tags:
        raise ValueError(platform + " 标题、正文或话题缺失")
    if any(not isinstance(t, str) or not t.strip() or "#" in t for t in tags):
        raise ValueError("话题应填名称")
    if platform == "xiaohongshu":
        if sum(1 if c.isascii() else 2 for c in title) > 40:
            raise ValueError("小红书标题加权超过 20")
        if any("." in t for t in tags) or len(body) + sum(len(t)+2 for t in tags) > 1000:
            raise ValueError("小红书话题或正文不合规")
    if platform in ("douyin", "xiaohongshu") and "#" in body:
        raise ValueError("正文与话题分开")
    if platform == "douyin" and (len(title) > 30 or len(tags) > 5):
        raise ValueError("抖音标题或话题超限")
    if platform == "youtube" and (len(title) > 100 or len(body) > 5000
                                  or len(",".join(tags)) > 500 or "://" in body):
        raise ValueError("YouTube 文案不符合适配器约定")


def prepare(folder, video):
    data = read(folder / "plan.json")
    selected = data["platforms"]
    if not selected or set(selected) - SLOTS.keys():
        raise ValueError("请指定已支持的平台")
    tracks = media(video)
    if (not {"audio", "video"}.issubset(s["codec_type"] for s in tracks["streams"])
            or float(tracks["format"]["duration"]) <= 0 or video.suffix.lower() != ".mp4"):
        raise ValueError("需要有声 MP4")
    paths = {}
    package = {"videoPath": str(video), "title": data["title"],
               "cover": {"uploadCustomCover": False, "platforms": paths}}
    hashes = {"video": digest(video)}
    for name, item in selected.items():
        title, body, tags = item["title"], item["description"], item["tags"]
        check_text(name, title, body, tags)
        prefix = PREFIX[name]
        package[prefix+"Title"] = title
        package[prefix+"Description"] = body
        package[prefix+("Topics" if name in ("douyin", "xiaohongshu") else "Tags")] = tags
        if name == "youtube":
            audience = item["audience"]
            if audience not in ("made_for_kids", "not_made_for_kids"):
                raise ValueError("YouTube 需要选择受众")
            package.update(youtubeAudience=audience, youtubeVisibility="private")
        paths[name] = {}
        for ratio in SLOTS[name]:
            src = (folder / item["covers"][ratio]).resolve(strict=True)
            if not src.is_relative_to(folder) or src.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
                raise ValueError("封面须为包内图片")
            stream = media(src)["streams"][0]
            a, b = map(int, ratio.split("x"))
            if stream["codec_name"] not in ("png", "mjpeg") or stream["width"]*b != stream["height"]*a:
                raise ValueError(f"{name} 封面比例必须为 {ratio}")
            paths[name][FIELDS[ratio]] = str(src)
            hashes[name+"-"+ratio] = digest(src)
    identity = json.dumps([data, hashes], sort_keys=True, ensure_ascii=False).encode()
    job = "ac-"+hashlib.sha256(identity).hexdigest()[:24]
    return package, hashes, job


def approved(video, sha):
    if video.name != "approved.mp4":
        return False
    meta = read(video.with_name("source.json"))
    return meta.get("final") is True and bool(meta.get("film_review")) and meta.get("film_sha256") == sha


def handoff(folder, package, job, inspect, targets):
    src = linked("video-publisher")
    cfg = json.loads(subprocess.check_output(["node", "scripts/config.mjs", "status"], cwd=src))
    if cfg.get("onboardingRequired") is not False:
        raise ValueError("请先完成发布配置和账号核对")
    package["cover"]["uploadCustomCover"] = True
    path = folder / (job+".json")
    save(path, package)
    args = ["node", "scripts/v2/publisher.mjs", "--package", str(path), "--job-id", job,
            "--platforms", ",".join(targets), "--no-cleanup-stale-spaces"]
    if inspect:
        args.append("--inspect-only")
    result = subprocess.run(args, cwd=src, stdout=subprocess.PIPE, text=True)
    try:
        receipt = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise ValueError("无有效回执，先核对原任务，勿重复上传") from None
    if receipt.get("jobId") != job or set(receipt["platforms"]) != set(targets):
        raise ValueError("任务或平台回执不匹配")
    save(folder / (job+"."+"-".join(sorted(targets))+".receipt.json"), receipt)
    print(json.dumps(receipt, ensure_ascii=False))
    return 0 if result.returncode == 0 and receipt.get("ready") is True and all(
        row.get("ready") is True for row in receipt["platforms"].values()) else 10


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["check", "draft", "inspect", "cover"])
    cli.add_argument("folder", type=Path)
    cli.add_argument("video", type=Path)
    cli.add_argument("--confirm-draft", help="本次已授权的任务 ID，含封面和账号核对")
    cli.add_argument("--confirm-cloud-cover", action="store_true")
    cli.add_argument("--platform", choices=SLOTS)
    args = cli.parse_args()
    folder, video = args.folder.resolve(strict=True), args.video.resolve(strict=True)
    if args.action == "cover":
        if not args.confirm_cloud_cover or not args.platform:
            raise ValueError("云端封面须明确授权并指定平台")
        src = linked("oil-cover")
        item = read(folder / "plan.json")["platforms"][args.platform]
        out = folder / ("candidate-"+args.platform)
        out.mkdir(exist_ok=False)
        return subprocess.call(["node", str(src/"scripts/credential-ui/src/profile.ts"), "run",
                                "default", "--", sys.executable, str(src/"scripts/generate_oil_cover.py"),
                                "--video", str(video), "--title", item["title"], "--topic",
                                item["description"], "--aspect", ",".join(SLOTS[args.platform])], cwd=out)
    package, hashes, job = prepare(folder, video)
    targets = list(package["cover"]["platforms"])
    if args.action == "check":
        save(folder/"preview.json", dict(jobId=job, hashes=hashes, package=package,
                                         filmApproved=approved(video, hashes["video"]), status="LOCAL_ONLY"))
        print("LOCAL_ONLY", job, *targets)
        return 0
    if args.confirm_draft != job or read(folder/"preview.json")["jobId"] != job:
        raise ValueError("请先检查当前版本并核实本次授权")
    if not approved(video, hashes["video"]):
        raise ValueError("成片尚未终审或文件已变更")
    if args.platform:
        if args.platform not in targets:
            raise ValueError("平台不属于本次任务")
        targets = [args.platform]
    return handoff(folder, package, job, args.action == "inspect", targets)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f"未完成：{exc}")
