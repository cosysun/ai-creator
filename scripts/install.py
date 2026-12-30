#!/usr/bin/env python3
"""Install project-local adapter only. No network/global changes."""
import argparse
from pathlib import Path
import os
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
CORE = ("creator", "topic-research", "creative-research", "writing-quality", "editorial-desk", "content-discussion", "video-script", "voice-studio", "motion-studio", "film-qa", "cover-publisher", "remotionui-animation", "cinetic-studio", "cinetic")


def validate_skills(root):
    for name in CORE:
        p = root / ".agents" / "skills" / name / "SKILL.md"
        text = p.read_text(encoding="utf-8")
        m = re.match(r"---\nname: ([a-z0-9-]+)\ndescription: ([^\n]+)\n(?:[a-z-]+: [^\n]+\n)*---\n", text)
        if not m or m[1] != name or not 0 < len(m[2]) <= 1024 or not text[m.end():].strip():
            raise ValueError(f"Skill 格式无效：{name}")


def install(root, agent):
    validate_skills(root)
    if agent in ("codex", "opencode"):
        return "已使用 .agents/skills/；请检查宿主发现结果。"
    target = root / ".claude" / "skills"
    if target.parent.is_symlink() or target.is_symlink():
        raise ValueError("拒绝向符号链接目录写入适配文件")
    target.mkdir(parents=True, exist_ok=True)
    for name in CORE:
        source = root / ".agents" / "skills" / name
        dest = target / name
        if dest.is_symlink() and dest.resolve() == source.resolve():
            continue
        if dest.exists() or dest.is_symlink():
            raise ValueError(f"存在不同的兼容项，不覆盖：{dest}")
        # Relative link survives moving the entire repository.
        dest.symlink_to(os.path.relpath(source, dest.parent), target_is_directory=True)
    return "已建立项目内 Claude Code 兼容链接；必要时重开 Agent 会话。"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=("codex", "claude-code", "opencode"), default="codex")
    args = parser.parse_args()
    try:
        print(install(ROOT, args.agent))
        for name in ("git", "oilstudio", "ffmpeg", "node"):
            print(f"{name}: {'可在 PATH 发现' if shutil.which(name) else '未发现（可选）'}")
        return 0
    except (OSError, ValueError) as e:
        print(f"错误：{e}。可手动读取 .agents/skills 中的 Skill。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
