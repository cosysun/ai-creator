# 从 v0.18 迁移到 v0.19

v0.19 是加法升级。旧命令、旧工程和 Cinetic 审片门禁保持可用。

## 不必改的部分

- `python3 scripts/creator.py`、文案审批、归档和 hygiene 预检
- 本人录音 `studio.py voice ... --audio`
- MiniMax 克隆 `studio.py voice ... --mode clone --own-voice --allow-cloud`
- Cinetic `studio.py cinetic|paint|render --cinetic`
- 封面默认仍按 [DISTRIBUTION.md](DISTRIBUTION.md)

## 若要使用新引擎

1. 复制 `examples/v019/` 中对应画幅的 JSON，改成通用示例内容后再换成你的私有稿。
2. 用 `python3 scripts/engine.py layout` 确认舞台和字幕锚点。
3. 先 `--mock` 跑通词级时间轴，再在明确授权后选择 `doubao` 或继续 MiniMax。
4. 用 `engine.py qa` 看 `overview.png`、响度、字幕安全区、1 秒空白帧和手机字号。
6. 3:4 改用编辑台坐标：顶栏、双色标题、`y=360–1120` 舞台、`y=1205` 字幕。相邻场景换 archetype，深色进度条全片不超过 2 次。
7. 网页证据先 `engine.py capture` 或 `scripts/capture-webpage.mjs`，再放进 `RealWebFrame`。
5. 需要 React 组件时阅读 `motion/src/v019/`，不要改 vendored Cinetic 快照。

## 配置字段

| 字段 | 含义 |
| --- | --- |
| `aspect` | `16:9` / `3:4` / `9:16` |
| `format` | `workflow` / `concept` / `tool` / `news` / `short` |
| `tts.provider` | `doubao` / `minimax` |
| `brand.host_avatar.src` | 私有或占位头像路径 |
| `audio.lead_s` | 音效提前量，默认 `-0.24` |

不要把 API Key、真实 speaker、个人照片或本机绝对路径写进公开配置。
