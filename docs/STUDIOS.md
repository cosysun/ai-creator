# 从一句想法到竖屏审片

这是给创作者和协作 Agent 共用的操作手册。日常只需在项目里说出意图。写稿、讨论和改稿在你选择的 Agent 里进行。下面的命令负责版本检查、配音、校时和导出。Oil Studio 仍由创作者手动操作。

> 这期讲 AI 说“好了”以后到底做了什么。给我两个开头，用闹钟举例。先让我选，再按我说话的节奏写。先用通用音试听，等我交整条录音后，保留分镜，跟着我的停顿重新出片。

## 先试哪条路

| 已有材料 | 语音准备 | 下一步 |
| --- | --- | --- |
| 一个想法 | 无需安装媒体依赖 | 先讨论、核实来源、试讲改稿 |
| 口播稿 | `python3 scripts/prepare_voice.py tts`，约 334 MiB | 用通用音色试听 |
| 整段录音 | `python3 scripts/prepare_voice.py recorded`，约 1 GiB | 识别并对齐，核对改口 |
| 录音和逐句 SRT | 跳过模型，Python 只需 NumPy | 直接校验字幕时间及正文 |
| 本人授权的参考音频和逐字稿 | `python3 scripts/prepare_voice.py clone`，约 157 MiB | 用短段落检验音色和重音 |

### 首次本地准备

在项目根目录执行。纯文案工具仅用 Python 标准库。以下媒体流程在 Linux、Python 3.12 和 Node.js 24 上试跑。macOS 可使用同一组命令。先准备好 FFmpeg、curl、tar、npm 和中文字体。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r integrations/voice-requirements.txt
npm --prefix motion ci
python3 -m unittest discover -s tests
npm --prefix motion test
```

安装依赖、下载模型和首次渲染获取 Chromium 可能需要网络。语音推理在本机执行。只做配音可跳过 npm。若已有 SRT，可用 `python3 -m pip install 'numpy>=1.26,<3'` 替换上面的 Python 依赖安装步骤。无桌面的 Linux 要为 Chromium 安装所需系统库，并检查中文显示。

可选手写字效果来自 [霞鹜文楷](https://github.com/lxgw/LxgwWenKai)。将获许可的字体文件放在 `motion/fonts/ink.ttf`，拉丁字体放在 `motion/fonts/space.ttf`。未提供时使用系统字体，Linux 推荐 Noto Sans CJK SC。无中文字体会导致方块字。

### 从样例生成第一条片子

A 稿从睡过头切入，B 稿让两个助手回答同一句话，再对照时钟中的结果。都是虚构情景。下面选 B 稿。首次执行使用新工程名，已有同名工程时换名，保留旧稿。

```bash
python3 scripts/prepare_voice.py tts
python3 scripts/creator.py new alarm-demo --title "AI 说设好了，为什么闹钟没响"
cp examples/alarm/rewrite.md episodes/alarm-demo/script.md
python3 scripts/studio.py review alarm-demo --compare examples/alarm/script.md
python3 scripts/studio.py voice alarm-demo test01 --mode tts
python3 scripts/studio.py render alarm-demo test01 cut01 --board examples/alarm/rewrite.json
python3 scripts/creator.py status alarm-demo
```

打开 `episodes/alarm-demo/exports/cut01/film.mp4`。检查能否在前两句听出悬念，能否从画面看懂“答应”和“执行”的区别。A 稿用单独工程和 [script.md](../examples/alarm/script.md)、[board.json](../examples/alarm/board.json) 配对。选择不同音色可换音轨名，加 `--speaker 50 --speed 1.03` 调整 Kokoro 的音色和速度。

## 写稿与试讲

先把资料、个人判断和未证实信息分开。开头尽量展示一个具体后果。中段给出可以看见的动作。结尾让观众知道如何核对。试讲时记下哪里念不顺、哪里会自然地换词，保留原话和不同版本。

- `script.md` 只写会念出来的字。镜头提示放入 `script-notes.md`。标题、空行和 HTML 注释会跳过。换行、句号和问号等会拆句。每句对应一条字幕，建议一句一行，超过 32 个字符需要先拆开。
- 改稿前先存入 `versions/`，用 `review <工程> --compare <旧稿路径>` 比较。输出包含开头、结尾、逐句差异、按字数估计的时长和重复提示。事实是否成立、语气是否自然仍要逐项判断。
- 若试讲改变了表述，先对照并更新稿件。若只是停顿有变化，沿用原稿，按新录音重算时间即可。

## 用自己的声音替换试听音轨

录好一整条干净的人声，保留自然停顿。把文件放在本期的 recordings 目录，原件不会被修改。下例假设录的是上面的 B 稿。

```bash
python3 scripts/prepare_voice.py recorded
python3 scripts/studio.py voice alarm-demo live01 --audio episodes/alarm-demo/recordings/me.m4a
python3 scripts/studio.py render alarm-demo live01 cut02 --board examples/alarm/rewrite.json
```

每个音轨有自己的 `audio.wav`、`captions.srt`、`alignment.json` 和 `board.json`。自动识别额外输出 `recognized.txt` 和按字符比较的 `asr.diff`。SenseVoice 识别结果用来定位原稿，低匹配片段可能经过插值。听一遍并核对数字、英文缩写、否定词和重录段落。系统不会自动删去重复录音。

已有逐句字幕时，在 `voice` 后加 `--srt 路径` 会跳过识别。修订现有时间轴时，将字幕另存为新文件，在 `render` 后加 `--srt 路径`。时间码须递增且互不重叠，正文逐句匹配原稿，忽略大小写、标点和空格。画面字幕保留稿件写法。只修改原目录下的 SRT 并不会改变默认时间轴。

### 本人音色试听

仅在本人明确授权后使用。选择 2–30 秒无配乐、无其他说话人的清晰本人录音，配套 UTF-8 逐字稿。将两个文件放到本期 recordings 目录。标志用于声明授权，程序无法验证身份。声音相似度、情绪、数字和专名都要试听。

```bash
python3 scripts/prepare_voice.py clone
python3 scripts/studio.py voice alarm-demo own01 --mode clone --own-voice \
  --reference episodes/alarm-demo/recordings/ref.wav \
  --reference-text episodes/alarm-demo/recordings/ref.txt
```

## 按口播改分镜

默认每三句生成一幕信息卡。可复制 `board.json` 后另存修改，渲染时用 `--board` 指定。每幕有短标题 `title`、角标 `label`、组件 `view` 和连续句数 `count`。各幕按顺序覆盖所有句子。切换时间取下一幕首句的实际起点，首幕从第 0 帧开始，最后一幕持续到音轨结束。换声音时可复用同一稿件的分镜。

| 组件 | 句数 | 内容 |
| --- | --- | --- |
| cards / checklist | 1–4 | 可用 checks 提供对应数量的短标签，每项最多 12 字。清单原句超过 10 字时必填 |
| chat | 3 | user、reply、tag，依次呈现对话 |
| clock / empty / tool / check | 见 [案例](../examples/alarm/board.json) | 闹钟情景专用，钟面仅画了 09:00 和 07:00 |

新题材可在 `motion/src/scenes.tsx` 里扩展组件，同时更新类型、`scripts/studio.py` 的字段检查和测试。分镜内容需要人工或 Agent 编排，通用卡片不会自行推断演示动作。

## 审片与正式导出

默认 720×1280、30 fps、H.264。导出目录还含独立字幕、逐帧时间信息 `timeline.json` 和音轨来源 `source.json`。每次使用新音轨名和导出名。稿件或关联资料变更会使原录音的版本标记过期，此时用原始音频重新对齐。旧成片保留。

只有创作者明确确认当前稿件后才按 [确认协议](CONTEXT-PROTOCOL.md) 记录批准。确认有效并要求正式成片时，在渲染命令加 `--final`，更换输出名，导出 1080×1920。存在待校对项时，还须提供人工核过的 `--srt`。单独传参无法证明已完成复核。所有导出均为本地文件，不会自动上传或发布。

## 模型和素材管理

安装器从 [sherpa-onnx releases](https://github.com/k2-fsa/sherpa-onnx/releases) 下载并在解包前校验 SHA-256。已有目录会跳过。可用 `--cache 目录` 从本地读取下表原名包，或在安装和 voice 命令同时指定 `--models 目录`。手动安装时将压缩包的顶层目录解到 models 下。克隆模式另需直接放入 models 的 vocos 文件。模型升级后若校验失败，先确认来源与版本。使用前查看所选模型、字体与渲染引擎各自的许可证。

- recorded 用 `sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17.tar.bz2`。
- tts 用 `kokoro-multi-lang-v1_0.tar.bz2`。
- [ZipVoice](https://k2-fsa.github.io/sherpa/onnx/tts/zipvoice.html) 用 `sherpa-onnx-zipvoice-distill-int8-zh-en-emilia.tar.bz2` 和 `vocos_24khz.onnx`。

个人稿件、参考逐字稿、音频及成片放在被 Git 忽略的 episodes 下。Git 忽略规则不等于备份或加密，换设备前自行做私有备份。
