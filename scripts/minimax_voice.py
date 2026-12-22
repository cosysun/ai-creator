"""MiniMax clone-only adapter compatible with Pixelle-Video's TTS provider."""

import argparse
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import subprocess

from creator import regular
from narration import audio, RATE

DEFAULT_URL = "https://api.minimaxi.com"
DEFAULT_MODEL = "speech-2.8-turbo"


@dataclass(frozen=True)
class Settings:
    key: str = field(repr=False)
    voice: str = field(repr=False)
    url: str
    model: str
    proxy: str = field(default="", repr=False)


def settings():
    """Only load the specified local config. Do not log or copy it."""
    path = os.getenv("PIXELLE_CONFIG")
    provider = {}
    proxy = ""
    if path:
        import yaml

        try:
            config = yaml.safe_load(regular(Path(path).expanduser()).read_text("utf-8"))
            provider = config["tts_models"]["providers"]["minimax"]
            if not isinstance(provider, dict):
                raise TypeError()
            if provider.get("use_proxy") is True:
                proxy = config["api_providers"]["common"]["local_proxy"]
                if not isinstance(proxy, str):
                    raise ValueError()
        except (KeyError, TypeError, OSError, ValueError, yaml.YAMLError):
            raise ValueError("无法读取 PIXELLE_CONFIG 的 MiniMax 配置") from None

    def get(key, name, default=""):
        value = os.getenv(key) or provider.get(name) or default
        if not isinstance(value, str):
            raise ValueError(f"请检查 {key} 的格式")
        return value.strip()

    url = get("MINIMAX_BASE_URL", "base_url", DEFAULT_URL).rstrip("/")
    if url not in {DEFAULT_URL, "https://api.minimax.io"}:
        raise ValueError("请使用 MiniMax 官方接口地址")
    key = get("MINIMAX_API_KEY", "api_key")
    if (
        not key
        or key.startswith("${")
        or not key.isascii()
        or any(c.isspace() for c in key)
    ):
        raise ValueError("请在本地配置 MINIMAX_API_KEY")
    voice = get("MINIMAX_VOICE_ID", "default_voice_id")
    if (
        not os.getenv("MINIMAX_VOICE_ID")
        and provider.get("default_voice_type") != "voice_cloning"
    ):
        voice = ""
    return Settings(
        key,
        voice,
        url,
        get("MINIMAX_MODEL", "default_model", DEFAULT_MODEL),
        proxy or "",
    )


def post(cfg, endpoint, **kwargs):
    import httpx

    try:
        with httpx.Client(
            timeout=120, proxy=cfg.proxy or None, follow_redirects=False
        ) as client:
            response = client.post(
                cfg.url + "/v1/" + endpoint,
                headers={"Authorization": f"Bearer {cfg.key}"},
                **kwargs,
            )
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"MiniMax HTTP {exc.response.status_code}，请核对服务区域和账户"
        ) from None
    except (httpx.HTTPError, ValueError, TypeError):
        raise RuntimeError("MiniMax 请求或响应异常，未重试，请先核对调用记录") from None
    try:
        code = int(data["base_resp"]["status_code"])
    except (ValueError, KeyError, TypeError):
        raise RuntimeError("MiniMax 响应缺少有效状态码") from None
    if code:
        raise RuntimeError(f"MiniMax {endpoint} 错误码 {code}，请核对账户、参数或音色")
    return data


def voices(cfg):
    result = post(cfg, "get_voice", json={"voice_type": "voice_cloning"})
    return [
        item["voice_id"]
        for item in result.get("voice_cloning") or []
        if isinstance(item, dict) and item.get("voice_id")
    ]


def create_voice(cfg, reference, voice_id):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{6,254}[A-Za-z0-9]", voice_id):
        raise ValueError(
            "音色 ID 应有 8–256 位，以字母开头，可含数字及中划线、下划线，末尾须是字母或数字"
        )
    path = regular(reference)
    ext = path.suffix.lower()
    if ext not in (".mp3", ".m4a", ".wav") or path.stat().st_size > 20 * 1024 * 1024:
        raise ValueError("参考录音需为不超过 20 MB 的 MP3、M4A 或 WAV")
    if not 10 * RATE <= len(audio(path)) <= 300 * RATE:
        raise ValueError("本人参考录音长度需为 10 秒至 5 分钟")
    with path.open("rb") as f:
        result = post(
            cfg,
            "files/upload",
            data={"purpose": "voice_clone"},
            files={"file": ("reference" + ext, f)},
        )
    try:
        file_id = int(result["file"]["file_id"])
        if file_id <= 0:
            raise ValueError()
    except (ValueError, KeyError, TypeError):
        raise RuntimeError("MiniMax 上传未返回有效的文件编号") from None
    post(cfg, "voice_clone", json={"file_id": file_id, "voice_id": voice_id})
    return voice_id


def request_body(cfg, lines, speed):
    if not cfg.voice:
        raise ValueError(
            "请指定本人克隆音色 MINIMAX_VOICE_ID 或在 Pixelle 中选定复刻音色"
        )
    if not 0.5 <= speed <= 2:
        raise ValueError("MiniMax 语速范围 0.5–2")
    text = "\n".join(lines)
    if not 0 < len(text) <= 10000:
        raise ValueError("单次口播应在 1–10000 字符内，请拆分长稿")
    return {
        "model": cfg.model,
        "text": text,
        "stream": False,
        "voice_setting": {"voice_id": cfg.voice, "speed": speed},
        "audio_setting": {
            "sample_rate": 32000,
            "bitrate": 128000,
            "format": "mp3",
            "channel": 1,
        },
    }


def synthesize(cfg, body):
    result = post(cfg, "t2a_v2", json=body)
    try:
        raw = bytes.fromhex(result["data"]["audio"])
        if not raw:
            raise ValueError()
        return raw
    except (TypeError, ValueError, KeyError):
        raise RuntimeError("MiniMax 未返回有效的音频数据，请核对调用记录") from None


def main():
    parser = argparse.ArgumentParser(description="管理 MiniMax 本人克隆音色")
    subs = parser.add_subparsers(dest="cmd", required=True)
    subs.add_parser("list")
    new = subs.add_parser("create")
    new.add_argument("--reference", type=Path, required=True)
    new.add_argument("--voice-id", required=True)
    new.add_argument("--own-voice", action="store_true", required=True)
    new.add_argument("--allow-upload", action="store_true", required=True)
    args = parser.parse_args()
    try:
        cfg = settings()
        if args.cmd == "list":
            print(json.dumps({"voice_cloning": voices(cfg)}, ensure_ascii=False))
        else:
            print(
                json.dumps(
                    {"voice_id": create_voice(cfg, args.reference, args.voice_id)}
                )
            )
    except (
        ImportError,
        ValueError,
        RuntimeError,
        OSError,
        subprocess.CalledProcessError,
    ) as e:
        parser.exit(1, f"音色操作失败：{e}\n")


if __name__ == "__main__":
    main()
