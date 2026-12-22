"""Install the offline speech recognition model for caption timing only."""

import argparse
from pathlib import Path
import subprocess
import tempfile

from narration import MODELS
from studio import digest, ROOT

BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download"
PACKAGES = {
    MODELS["recorded"]: (
        "asr-models",
        "f6b2a72ebcb1ac7a764d4cfccd886e6bcb2a95c4657c2199d0ba95ed4b9ea71a",
    ),
}


def install(root, name, cache=None):
    group, expected = PACKAGES[name]
    root.mkdir(parents=True, exist_ok=True)
    dest = root / name
    if dest.is_symlink():
        raise ValueError(f"拒绝写入链接 {dest}")
    if dest.exists():
        print(f"保留已有文件或目录 {dest}")
        return
    filename = name + ".tar.bz2"
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        path = Path(tmp) / filename
        if cache:
            path = cache / filename
        else:
            subprocess.run(
                [
                    "curl",
                    "--proto",
                    "=https",
                    "-fL",
                    "--retry",
                    "2",
                    "-o",
                    str(path),
                    f"{BASE}/{group}/{filename}",
                ],
                check=True,
            )
        if digest(path) != expected:
            raise ValueError(f"{filename} 校验失败，未安装。请核对上游版本")
        files = ["tokens.txt", "model.int8.onnx", "LICENSE"]
        subprocess.run(
            ["tar", "-xjf", str(path.resolve()), "-C", tmp]
            + [f"{name}/{x}" for x in files],
            check=True,
        )
        (Path(tmp) / name).rename(dest)
        print(f"已安装 {dest}")


def main():
    parser = argparse.ArgumentParser(description="只准备本地字幕识别模型")
    parser.add_argument("mode", choices=MODELS)
    parser.add_argument("--models", type=Path, default=ROOT / "models")
    parser.add_argument("--cache", type=Path, help="离线安装，指定存放原名压缩包的目录")
    args = parser.parse_args()
    try:
        install(args.models, MODELS[args.mode], args.cache)
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        parser.exit(1, f"模型安装失败，详见 docs/STUDIOS.md。{e}\n")


if __name__ == "__main__":
    main()
