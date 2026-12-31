# 从一句想法到竖屏审片

> v0.17 新动画从 [Cinetic 制作与审片](CINETIC.md) 开始。本文的原有渲染命令供旧工程复现。录音、知识核查、独立评审与授权要求继续适用。


**第一选择是本人整段口播，第二选择是 MiniMax 本人克隆音色。** 字幕、校时和动画都在本机处理。没有录音时可以先改稿、设计分镜。不会自动向云端发稿、上传录音或调用本地模型生成语音。Oil Studio 仍由创作者手动操作。

> 这期讲 AI 说“好了”以后到底做了什么。给我两个开头，用闹钟举例。等我选好再写。我会发整条口播，你按我的停顿对字幕和手绘动画。

## 首次本地准备

在项目根目录执行。纯文案工具仅用 Python 标准库。以下媒体流程在 Linux、Python 3.12 和 Node.js 24 上试跑。macOS 可使用同一组命令。先准备好 FFmpeg、curl、tar、npm 和中文字体。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r integrations/voice-requirements.txt
python3 scripts/prepare_voice.py recorded
npm --prefix motion ci
python3 -m unittest discover -s tests
npm --prefix motion test
```

`recorded` 只安装 SenseVoice 字幕识别模型，下载包约 1 GiB，解包前校验 SHA-256。支持 `--cache 目录` 离线读取 [原名压缩包](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17.tar.bz2)。如有整段录音和逐句 SRT，可跳过识别模型，Python 媒体依赖仅需 `python3 -m pip install 'numpy>=1.26,<3'`。只做音轨可跳过 npm。首次安装依赖及获取 Chromium 可能需要网络。

可选手写字效果来自 [霞鹜文楷](https://github.com/lxgw/LxgwWenKai)。将获许可的字体文件放在 `motion/fonts/ink.ttf`，拉丁字体放在 `motion/fonts/space.ttf`。未提供时使用系统字体，Linux 推荐 Noto Sans CJK SC。无中文字体会导致方块字。

## 从样例开始

A 稿从睡过头切入，B 稿让两个助手回答同一句话，再对照时钟中的结果。都是虚构情景。以下用 B 稿，工程名已存在时换名，保留旧稿。A 稿用单独工程和 [script.md](../examples/alarm/script.md)、[board.json](../examples/alarm/board.json) 配对。

```bash
python3 scripts/creator.py new alarm-demo --title "AI 说设好了，为什么闹钟没响"
cp examples/alarm/rewrite.md episodes/alarm-demo/script.md
python3 scripts/studio.py review alarm-demo --compare examples/alarm/script.md
```

## 写稿与试讲

从想法到第一版口播、私人素材检索、切入点与试读对照见 [文案工作指南](CONTENT.md)。下列旧命令仍可用于单独检查已有稿件。

先把资料、个人判断和未证实信息分开。开头尽量展示一个具体后果。中段给出可以看见的动作。结尾让观众知道如何核对。试讲时记下哪里念不顺、哪里会自然地换词，保留原话和不同版本。

- `script.md` 只写会念出来的字。镜头提示放入 `script-notes.md`。标题、空行和 HTML 注释会跳过。换行、句号和问号等会拆句。每句对应一条字幕，建议一句一行，超过 32 个字符需要先拆开。
- 改稿前先存入 `versions/`，用 `review <工程> --compare <旧稿路径>` 比较。输出包含开头、结尾、逐句差异、按字数估计的时长和重复提示。事实是否成立、语气是否自然仍要逐项判断。
- 若试讲改变了表述，先对照并更新稿件。若只是停顿有变化，沿用原稿，按新录音重算时间即可。

## 第一选择 · 自己录口播

照着 B 稿在手机上录一整条干净人声，保留自然停顿。将音频保存为本期的 `recordings/me.m4a`。原文件保留。默认口播模式不读取 MiniMax 配置。

```bash
python3 scripts/studio.py voice alarm-demo live01 --audio episodes/alarm-demo/recordings/me.m4a
python3 scripts/studio.py render alarm-demo live01 cut01 --board examples/alarm/rewrite.json
python3 scripts/creator.py status alarm-demo
```

打开 `episodes/alarm-demo/exports/cut01/film.mp4`。如有逐句字幕，请在 voice 命令后加 `--srt 字幕文件路径`。

## 第二选择 · MiniMax 本人克隆

仅在创作者选择克隆并允许提交本期口播稿及相应费用后使用。已经有本人克隆音色时，合成只发送口播正文、音色 ID 和合成参数，无需上传参考音频。只用真人口播可跳过本节。

### 复用 Pixelle-Video 配置

```bash
python3 -m pip install -r integrations/minimax-requirements.txt
export PIXELLE_CONFIG="$HOME/Pixelle-Video/config.yaml"
```

将示例路径换成本机实际配置位置。按 `tts_models.providers.minimax` 读取 api_key、base_url、default_model 和标记为 `voice_cloning` 的 default_voice_id。启用 use_proxy 时读取 `api_providers.common.local_proxy`。不复制配置，不写回 Pixelle。系统音色、生成音色和未标明来源的默认音色均不自动使用。

也可不设置 PIXELLE_CONFIG，直接在本机的安全环境变量中配置 `MINIMAX_API_KEY` 和 `MINIMAX_VOICE_ID`。不要把密钥发给 Agent 或提交到 Git。环境变量优先，`MINIMAX_BASE_URL` 默认使用国内接口 `https://api.minimaxi.com`，国际接口可选 `https://api.minimax.io`。中文观点或知识口播默认使用高清表现力档 `MINIMAX_MODEL=speech-2.8-hd`；未设置时适配器也默认 `speech-2.8-hd`，不用 `turbo` 快速档。请使用音色所在的同一区域与账户。

需要查找音色时，可在本机运行 `python3 scripts/minimax_voice.py list`。此命令会访问云端，仅列出克隆音色。若没有设置默认克隆音色，将本人的克隆 ID 设为 MINIMAX_VOICE_ID。新音色可能需要合成一次才会出现在列表中，优先使用已知 ID。

```bash
python3 scripts/studio.py voice alarm-demo clone01 --mode clone --own-voice --allow-cloud
python3 scripts/studio.py render alarm-demo clone01 cut02 --board examples/alarm/rewrite.json
```

一次请求发送整段口播，最多 10000 个字符，默认语速 1.0，可选 `--speed 0.95`。合成 2–3 分钟全稿前，先用同一音色和模型合成 10–15 秒代表段落并试听情绪与节奏；未通过不提交全稿。合成后按实际声音在本地识别、校时。用 `status` 查看音轨来源。旧版的本地通用音和本地克隆音轨仍可渲染，不能再新建。

**校时失败时先复用音频。** 返回的 MP3 保存在本期 `recordings/.minimax-clone01/speech.mp3`。若已取回音频却未完成音轨，再次执行相同命令会复用缓存，可追加人工校对的 `--srt`。提交结果未知时不会自动重试。请先核对平台记录，决定是否用新音轨名重新请求。换稿、换音色或换参数要用新音轨名。切换到真人录音时按上一节新建真人音轨，复用分镜即可。

### 仅在没有本人克隆音色时新建

这一步会单独上传指定参考音频。先取得本人明确授权，使用无配乐、无其他说话人的 MP3、M4A 或 WAV，10 秒至 5 分钟，最多 20 MB。选一个未占用的 8–256 位音色 ID，以字母开头，可含数字、下划线与中划线，以字母或数字结尾。下面是示例 ID。

```bash
python3 scripts/minimax_voice.py create --reference episodes/alarm-demo/recordings/ref.wav --voice-id MyVoiceDemo01 --own-voice --allow-upload
export MINIMAX_VOICE_ID=MyVoiceDemo01
```

新建后按上面的合成步骤试听。参考 [MiniMax 复刻接口](https://platform.minimax.io/docs/api-reference/voice-cloning-clone)、[音色管理](https://platform.minimax.io/docs/guides/speech-voice-management) 和 [语音合成](https://platform.minimax.io/docs/api-reference/speech-t2a-http)。两项授权标志由调用者声明，无法自动核验身份或预算。

## 校时与修订

每个音轨有自己的 `audio.wav`、`captions.srt`、`alignment.json` 和 `board.json`。自动识别额外输出 `recognized.txt` 和按字符比较的 `asr.diff`。SenseVoice 识别结果用来定位原稿，低匹配片段可能经过插值。听一遍并核对数字、英文缩写、否定词和重录段落。系统不会自动删去重复录音。

已有逐句字幕时，在 `voice` 后加 `--srt 路径` 会跳过识别。修订现有时间轴时，将字幕另存为新文件，在 `render` 后加 `--srt 路径`。时间码须递增且互不重叠，正文逐句匹配原稿，忽略大小写、标点和空格。画面字幕保留稿件写法。只修改原目录下的 SRT 并不会改变默认时间轴。

## 按口播改分镜

默认每三句生成一幕信息卡，仅供校时。整片都是未改写的文字卡时无法正式导出。新题先看 [独立场景指南](DIRECTOR.md)，用 `--stage` 提供本期动画。手工分镜按下面的方式使用。可复制 `board.json` 后另存修改，渲染时用 `--board` 指定。每幕有短标题 `title`、角标 `label`、组件 `view` 和连续句数 `count`。各幕按顺序覆盖所有句子。切换时间取下一幕首句的实际起点，首幕从第 0 帧开始，最后一幕持续到音轨结束。换声音时可复用同一稿件的分镜。

| 组件 | 句数 | 内容 |
| --- | --- | --- |
| cards / checklist | 1–4 | 可用 checks 提供对应数量的短标签，每项最多 12 字。清单原句超过 10 字时必填 |
| chat | 3 | user、reply、tag，依次呈现对话 |
| clock / empty / tool / check | 见 [案例](../examples/alarm/board.json) | 闹钟情景专用，钟面仅画了 09:00 和 07:00 |

新题材可在 `motion/src/scenes.tsx` 里扩展组件，同时更新类型、`scripts/studio.py` 的字段检查和测试。分镜内容需要人工或 Agent 编排，通用卡片不会自行推断演示动作。

## 审片与正式导出

默认 720×1280、30 fps、H.264。导出目录还含独立字幕、逐帧时间信息 `timeline.json` 和音轨来源 `source.json`。每次使用新音轨名和导出名。稿件或关联资料变更会使原录音的版本标记过期，此时用原始音频重新对齐。旧成片保留。

只有创作者明确确认当前稿件后才按 [确认协议](CONTEXT-PROTOCOL.md) 记录批准。确认有效并要求正式成片时，按 [视觉与终审](FILM-QA.md) 送审并生成高清候选片。存在待校对项时，还须提供人工核过的 `--srt`。单独传参无法证明已完成复核。所有导出均为本地文件，不会自动上传或发布。

个人稿件、参考逐字稿、音频及成片放在被 Git 忽略的 episodes 下。Git 忽略规则不等于备份或加密，换设备前自行做私有备份。
