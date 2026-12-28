"""Explicit, private Git checkpoints. Never calls a model or changes approvals."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import creator as ws

CONFIG = ".creator.local.json"
SLUG = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
TEXT = {".md", ".txt", ".json", ".srt", ".vtt", ".csv", ".ts", ".tsx", ".js", ".mjs", ".svg", ".png", ".jpg", ".jpeg", ".webp"}
MEDIA = {".mp4", ".mov", ".webm", ".wav", ".mp3", ".m4a", ".flac", ".aac", ".ogg"}
SECRET = re.compile(rb"(?:sk-api-[a-zA-Z0-9_-]{16,}|gh[pousr]_[a-zA-Z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:api[_-]?key|access[_-]?token|password|secret)[\"']?\s*[:=]\s*[\"']?[a-zA-Z0-9_+/=-]{20,})", re.I)
DENY = {"recordings", ".git", "node_modules", "__pycache__", "secrets", "credentials", "voice-samples", "voice-cloning"}
LIMIT = 20 * 1024 * 1024


def run(root, *args):
    result = subprocess.run(args, cwd=root, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return result.stdout.strip()


def git(root, *args):
    return run(root, "git", *args)


def validate_target(engine, path, repo):
    if not SLUG.fullmatch(repo) or repo.lower() == "cosysun/ai-creator":
        raise ValueError("需要独立内容仓库 owner/name")
    path = Path(path).expanduser().absolute()
    if path.is_symlink() or not path.is_dir():
        raise ValueError("内容仓库必须是已克隆的普通目录")
    path = path.resolve()
    engine = engine.resolve()
    if path == engine or engine in path.parents or path in engine.parents:
        raise ValueError("内容仓库与引擎必须为独立目录")
    if Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path:
        raise ValueError("内容路径必须是 Git 仓库根目录")
    expected = {"https://github.com/" + repo, "git@github.com:" + repo, "ssh://git@github.com/" + repo}
    remote = git(path, "remote", "get-url", "--all", "origin").splitlines()
    push = git(path, "remote", "get-url", "--push", "--all", "origin").splitlines()
    if len(remote) != 1 or len(push) != 1 or any(url.removesuffix(".git") not in expected for url in remote + push):
        raise ValueError("origin 拉取或推送地址与配置的内容仓库不一致")
    return path


def verify_private(path, repo):
    data = json.loads(run(path, "gh", "repo", "view", repo, "--json", "nameWithOwner,visibility"))
    if data.get("visibility") != "PRIVATE" or data.get("nameWithOwner", "").lower() != repo.lower():
        raise ValueError("无法确认目标仓库为指定的 PRIVATE 仓库，停止")


def link(engine, path, repo):
    path = validate_target(engine, path, repo)
    verify_private(path, repo)
    config = engine / CONFIG
    if config.exists() or config.is_symlink():
        raise ValueError("已有本地关联；请先备份并人工核对，不自动覆盖")
    with config.open("x", encoding="utf-8") as f:
        json.dump({"content_root": str(path), "repository": repo}, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return path


def target(engine):
    data = json.loads(ws.regular(engine / CONFIG).read_text("utf-8"))
    return validate_target(engine, data["content_root"], data["repository"]), data["repository"]


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def safe_rel(path):
    return not any(part.startswith(".") or part.lower() in DENY or
                   re.search(r"(?:api[-_]?key|password|secret|credential|voice[-_]?sample)", part, re.I)
                   for part in path.parts)


def collect(source):
    selected, media, skipped = [], [], []
    for p in sorted(source.rglob("*")):
        rel = p.relative_to(source)
        if p.is_symlink():
            raise ValueError("工程有符号链接，拒绝归档：" + str(rel))
        if p.is_dir():
            continue
        if not p.is_file() or not safe_rel(rel):
            skipped.append(str(rel))
            continue
        if p.suffix.lower() in MEDIA:
            # Media never enters Git. Only approved delivery assets are catalogued.
            if p.name == "approved.mp4" and "exports" in rel.parts:
                media.append({"path": rel.as_posix(), "bytes": p.stat().st_size, "sha256": digest(p),
                              "upload_status": "not_uploaded"})
            else:
                skipped.append(str(rel))
            continue
        if p.suffix.lower() not in TEXT or p.stat().st_size > LIMIT:
            skipped.append(str(rel))
            continue
        if SECRET.search(p.read_bytes()):
            raise ValueError("疑似密钥，停止整个归档：" + str(rel))
        selected.append((p, rel))
    return selected, media, skipped


def checked_directory(root, *parts):
    for part in parts:
        root = root / part
        if root.is_symlink():
            raise ValueError("拒绝归档目录链接：" + part)
        root.mkdir(exist_ok=True)
    return root


def checkpoint(engine, episode_id, label, push=False):
    source = ws.episode(engine, episode_id)
    ws.check(source)
    if not ws.ID.fullmatch(label) or len(label) > 80:
        raise ValueError("无效归档版本 ID")
    path, repo = target(engine)
    verify_private(path, repo)
    if git(path, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("内容仓库有未提交修改，停止避免混入其他内容")
    if git(engine, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("引擎有未提交的受跟踪修改，先提交以便版本可追溯")
    commit = git(engine, "rev-parse", "HEAD")
    branch = git(path, "symbolic-ref", "--short", "HEAD")
    selected, media, skipped = collect(source)
    if not selected:
        raise ValueError("没有可归档文件")
    parent = checked_directory(path, "episodes", episode_id, "checkpoints")
    dest = parent / label
    if dest.exists() or dest.is_symlink():
        raise ValueError("归档版本已经存在，不覆盖")
    temp = Path(tempfile.mkdtemp(prefix=".checkpoint-", dir=parent))
    try:
        files = []
        for src, rel in selected:
            out = temp / "files" / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, out)
            if SECRET.search(out.read_bytes()) or digest(src) != digest(out):
                raise ValueError("源文件已变化或含疑似密钥：" + str(rel))
            files.append({"path": rel.as_posix(), "bytes": out.stat().st_size, "sha256": digest(out)})
        manifest = {"schema_version": 1, "episode_id": episode_id, "checkpoint": label,
                    "created_at": ws.now(), "engine_commit": commit,
                    "engine_version": ws.regular(engine / "VERSION").read_text("utf-8").strip(),
                    "approval_status": ws.status(source)["approvals"],
                    "files": files, "media": media, "skipped": skipped}
        (temp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", "utf-8")
        temp.rename(dest)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    rel = dest.relative_to(path).as_posix()
    git(path, "add", "--", rel)
    staged = set(git(path, "diff", "--cached", "--name-only", "-z").split("\0")) - {""}
    expected = {rel + "/manifest.json"} | {rel + "/files/" + f["path"] for f in files}
    if staged != expected:
        raise ValueError("暂存区范围不符，停止提交；请人工检查")
    git(path, "commit", "-m", f"Archive {episode_id}: {label}", "--", rel)
    result = {"content_commit": git(path, "rev-parse", "HEAD"), "engine_commit": commit,
              "checkpoint": rel, "files": len(files), "media_pending": len(media), "pushed": False}
    if push:
        verify_private(path, repo)
        validate_target(engine, path, repo)
        git(path, "push", "origin", "HEAD:refs/heads/" + branch)
        result["pushed"] = True
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("link"); p.add_argument("path"); p.add_argument("repository")
    sub.add_parser("status")
    p = sub.add_parser("checkpoint"); p.add_argument("episode"); p.add_argument("label"); p.add_argument("--push", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "link":
            print(link(ws.ROOT, args.path, args.repository))
        elif args.cmd == "status":
            path, repo = target(ws.ROOT)
            verify_private(path, repo)
            print(json.dumps({"repository": repo, "content_root": str(path), "visibility": "PRIVATE",
                              "git_status": git(path, "status", "--short")}, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(checkpoint(ws.ROOT, args.episode, args.label, args.push), ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        # Do not print subprocess output (may contain credentials).
        print("归档停止：" + ("Git/gh 命令失败，请核对权限及仓库状态" if isinstance(exc, subprocess.CalledProcessError) else str(exc)), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
