#!/usr/bin/env python3
"""Heuristic Chinese oral-script feedback; not a pass/fail style classifier."""
import argparse
import re
from pathlib import Path

def inspect(text, max_chars=55):
    lines = []
    for i, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#") or "<!--" in line:
            continue
        for sentence in re.split(r"[。？！；!?;]", line):
            length = len(re.sub(r"\s+", "", sentence))
            if length > max_chars:
                lines.append(f"第 {i} 行：句段 {length} 字符，考虑停顿或拆句：{sentence[:32]}…")
        for pattern in ("值得一提的是", "毋庸置疑", "在当今", "赋能", "不难发现"):
            if pattern in line:
                lines.append(f"第 {i} 行：检查是否为必要表达：{pattern}")
    return lines

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    p.add_argument("--max-chars", type=int, default=55)
    a = p.parse_args()
    if a.max_chars < 1:
        p.error("--max-chars 必须为正数")
    findings = inspect(a.path.read_text(encoding="utf-8"), a.max_chars)
    print("\n".join(findings) if findings else "未发现预设提示项；仍需要真人试讲。")
