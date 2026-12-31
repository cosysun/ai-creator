"""Headless Chrome screenshots for HTML covers and storyboard frames."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path


def chrome_bin():
    for name in ("google-chrome", "chromium", "chromium-browser", "google-chrome-stable"):
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError("未找到 Chrome/Chromium，无法渲染 HTML 画面")


def dump_dom(html_path, width, height, timeout=20):
    html_path = Path(html_path).resolve()
    with tempfile.TemporaryDirectory(prefix="v019-chrome-") as profile:
        cmd = [
            chrome_bin(),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-first-run",
            "--disable-dev-shm-usage",
            f"--user-data-dir={profile}",
            f"--window-size={int(width)},{int(height)}",
            "--dump-dom",
            html_path.as_uri(),
        ]
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        try:
            out, _ = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            out, _ = proc.communicate(timeout=3)
    return (out or b"").decode("utf-8", "replace")


def screenshot(html_path, png_path, width, height, timeout=20):
    html_path = Path(html_path).resolve()
    png_path = Path(png_path).resolve()
    png_path.parent.mkdir(parents=True, exist_ok=True)
    if png_path.exists():
        png_path.unlink()
    with tempfile.TemporaryDirectory(prefix="v019-chrome-") as profile:
        cmd = [
            chrome_bin(),
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-sandbox",
            "--no-first-run",
            "--disable-dev-shm-usage",
            "--disable-background-networking",
            f"--user-data-dir={profile}",
            f"--window-size={int(width)},{int(height)}",
            f"--screenshot={png_path}",
            html_path.as_uri(),
        ]
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        deadline = time.time() + timeout
        last_size = -1
        stable = 0
        try:
            while time.time() < deadline:
                if png_path.is_file():
                    size = png_path.stat().st_size
                    if size > 0 and size == last_size:
                        stable += 1
                        if stable >= 2:
                            break
                    else:
                        stable = 0
                    last_size = size
                if proc.poll() is not None and png_path.is_file():
                    break
                time.sleep(0.15)
        finally:
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    proc.wait(timeout=3)
    if not png_path.is_file() or png_path.stat().st_size <= 0:
        raise RuntimeError("截图失败：" + str(png_path))
    return png_path
