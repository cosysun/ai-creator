"""Install one verified sherpa-onnx model set on explicit request."""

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
    MODELS["tts"]: (
        "tts-models",
        "60703707bc05ccd48d60e1eb723f38b07d6e474795a0b6a588d7220400e0f7a4",
    ),
    MODELS["clone"]: (
        "tts-models",
        "77219c8b40f4ee8d73a7f902305ff6c1128ef9b54461c41b4ca6ed890b6c2803",
    ),
    "vocos_24khz.onnx": (
        "vocoder-models",
        "bcb3b970e384161c4d634f0bb9e999ff1c471b34c9bc0b1049a5014065ed3cc0",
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
    archive = not name.endswith(".onnx")
    filename = name + ".tar.bz2" if archive else name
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
        if archive:
            # Only unpack pinned release artifacts, never run included scripts.
            files = (
                ["tokens.txt", "model.int8.onnx", "LICENSE"]
                if group == "asr-models"
                else []
            )
            subprocess.run(
                ["tar", "-xjf", str(path.resolve()), "-C", tmp]
                + [f"{name}/{x}" for x in files],
                check=True,
            )
        elif cache:
            import shutil

            shutil.copyfile(path, Path(tmp) / name)
        (Path(tmp) / name).rename(dest)
        print(f"已安装 {dest}")


def main():
    parser = argparse.ArgumentParser(description="只下载所选语音模式所需模型")
    parser.add_argument("mode", choices=MODELS)
    parser.add_argument("--models", type=Path, default=ROOT / "models")
    parser.add_argument("--cache", type=Path, help="离线安装，指定存放原名压缩包的目录")
    args = parser.parse_args()
    try:
        install(args.models, MODELS[args.mode], args.cache)
        if args.mode == "clone":
            install(args.models, "vocos_24khz.onnx", args.cache)
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        parser.exit(1, f"模型安装失败，详见 docs/STUDIOS.md。{e}\n")


if __name__ == "__main__":
    main()
