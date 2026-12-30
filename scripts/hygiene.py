"""Private checkpoint hygiene preflight. Offline; never prints secret values."""
import argparse
import json
from pathlib import Path
import re
import sys

TEXT = {".md", ".json"}
SECRET = re.compile(
    r"(?:sk-api-[A-Za-z0-9_-]{16,}|sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9_]{20,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|(?:api[_-]?key|access[_-]?token|token|password|secret)[\"']?\s*[:=]\s*[\"']?\S+"
    r"|(?:minimax[_-]?voice[_-]?id|voice[_-]?id)[\"']?\s*[:=]\s*[\"']?[A-Za-z][A-Za-z0-9_-]{7,})",
    re.I,
)
LOCAL_PATH = re.compile(r"(?:/workspace/|/Users/|/home/|[A-Za-z]:\\)")


def load_banned(path):
    if path is None:
        return []
    text = Path(path).read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]


def scan_text(rel, text, banned):
    findings = []
    if SECRET.search(text):
        findings.append(f"{rel}: 疑似密钥或音色标识")
    if LOCAL_PATH.search(text):
        findings.append(f"{rel}: 含本机绝对路径")
    for phrase in banned:
        if phrase in text:
            findings.append(f"{rel}: 含禁用短语")
            break
    return findings


def check(checkpoint, banned_words=None, require_receipt=False):
    root = Path(checkpoint)
    errors, warnings = [], []
    if root.is_symlink() or not root.is_dir():
        return ["检查点必须是普通目录"], warnings
    manifest = root / "manifest.json"
    if not manifest.is_file() or manifest.is_symlink():
        errors.append("缺少 manifest.json")
    receipt = root / "files" / "publish-receipt.md"
    if require_receipt:
        if not receipt.is_file() or receipt.is_symlink():
            errors.append("缺少 files/publish-receipt.md")
    elif not receipt.is_file():
        warnings.append("未找到 files/publish-receipt.md")
    banned = load_banned(banned_words)
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            errors.append("拒绝符号链接：" + path.relative_to(root).as_posix())
            continue
        if not path.is_file() or path.suffix.lower() not in TEXT:
            continue
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(rel + ": 无法按 UTF-8 读取")
            continue
        errors.extend(scan_text(rel, text, banned))
        if path.name == "manifest.json":
            try:
                json.loads(text)
            except json.JSONDecodeError:
                errors.append("manifest.json 不是有效 JSON")
    return errors, warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--banned-words", type=Path)
    parser.add_argument("--require-receipt", action="store_true")
    args = parser.parse_args(argv)
    try:
        errors, warnings = check(args.checkpoint, args.banned_words, args.require_receipt)
    except OSError as exc:
        print("卫生预检停止：" + str(exc), file=sys.stderr)
        return 1
    for item in warnings:
        print("警告：" + item, file=sys.stderr)
    if errors:
        for item in errors:
            print("失败：" + item, file=sys.stderr)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
