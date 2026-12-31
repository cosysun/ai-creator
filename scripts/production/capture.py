"""Webpage capture helper. Prefers the Playwright CLI, falls back to Chrome."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def capture(target, dest, width=1280, height=720, scroll=False):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "node",
        str(ROOT / "scripts" / "capture-webpage.mjs"),
        "--out",
        str(dest),
        "--width",
        str(width),
        "--height",
        str(height),
    ]
    path = Path(str(target))
    if path.exists():
        cmd.extend(["--file", str(path)])
    else:
        cmd.extend(["--url", str(target)])
    if scroll:
        cmd.append("--scroll")
    proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return json.loads(proc.stdout.strip().splitlines()[-1])
