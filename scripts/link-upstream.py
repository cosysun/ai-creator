#!/usr/bin/env python3
"""Link a reviewed local pinned checkout; no network or execution of dependency scripts."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def git(checkout, *args):
    return subprocess.check_output(["git", "-C", str(checkout), *args], text=True).strip()

def main():
    info = json.loads((ROOT / "integrations/upstreams.json").read_text())["skills"]
    p = argparse.ArgumentParser()
    p.add_argument("name", choices=sorted(info))
    p.add_argument("checkout", type=Path)
    p.add_argument("--commit", required=True, help="已审阅的完整提交 SHA")
    p.add_argument("--reviewed", action="store_true", help="本人已审阅代码及许可")
    a = p.parse_args()
    try:
        if not a.reviewed:
            raise ValueError("必须先人工审查，明确使用 --reviewed")
        repo = a.checkout.resolve()
        if Path(git(repo, "rev-parse", "--show-toplevel")).resolve() != repo:
            raise ValueError("checkout 必须为仓库根目录")
        sha = git(repo, "rev-parse", "HEAD")
        if a.commit != sha or git(repo, "status", "--porcelain"):
            raise ValueError("仅链接干净且与指定 SHA 完全匹配的本地 checkout")
        origin = git(repo, "remote", "get-url", "origin")
        if origin.removesuffix(".git").rstrip("/") != info[a.name]["repo"]:
            raise ValueError("来源与清单不符（要求 HTTPS 官方 origin）")
        source = (repo / info[a.name]["path"]).resolve()
        if not source.is_relative_to(repo) or not (source / "SKILL.md").is_file() or not (repo / "LICENSE").is_file():
            raise ValueError("未找到安全的 Skill 路径或 LICENSE")
        target = ROOT / ".agents" / "skills" / a.name
        if target.exists() or target.is_symlink():
            raise ValueError("已存在，不覆盖")
        lock = ROOT / "integrations" / "local-lock.json"
        if lock.is_symlink():
            raise ValueError("拒绝写入链接形式的 lock")
        data = json.loads(lock.read_text(encoding="utf-8")) if lock.exists() else {}
        if a.name in data:
            raise ValueError("已有锁定记录，请先手工核对旧安装")
        target.symlink_to(os.path.relpath(source, target.parent), target_is_directory=True)
        try:
            data[a.name] = {"commit": sha, "repo": origin, "local_checkout": str(repo)}
            lock.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except Exception:
            target.unlink()
            raise
        print("已建立本地链接；不要在原 checkout 自动 pull，更新要重新审阅和锁定。")
        print("Claude Code 请直接读取该 SKILL.md，或自行建立同名兼容链接。")
        return 0
    except (ValueError, OSError, subprocess.CalledProcessError) as e:
        print(f"安装未完成：{e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
