# v0.19 高密度互动组件与制作引擎（预览）

本版在既有 v0.18 工作流之上增加一套可选制作引擎，不替换默认路径：本人整段口播仍是第一选择，MiniMax 本人克隆仍是备选。新动画仍可走 Cinetic。v0.19 引擎用于多画幅知识口播的版式、配音适配、广播级混音、BrandKit、证据容器、互动组件和预渲染质检。

公开仓库只使用通用占位：`BrandName`、`HostAvatar`、`YOUR_SPEAKER_ID`、`VOLCENGINE_SPEECH_API_KEY`。角色图若只存在于私有工程，通过配置里的外部路径接入，不提交真人照片、账号或音色 ID。

## 命令

```bash
python3 scripts/engine.py layout examples/v019/episode-9x16.json
python3 scripts/engine.py tts --provider doubao --text "先看机制。" --mock
python3 scripts/engine.py sfx /tmp/v019-sfx
python3 scripts/engine.py cover examples/v019/cover-3x4.json /tmp/cover.html
python3 scripts/engine.py qa examples/v019/episode-9x16.json /tmp/v019-qa --audio narration.mp3 --cover examples/v019/cover-3x4.json
python3 scripts/engine.py qa-video final.mp4 --report final-qa.json
python3 scripts/engine.py smoke --output /tmp/ai-creator-v019-smoke
```

`smoke` 与 `--mock` 不访问付费接口。真实 Doubao 合成必须同时具备本地 `VOLCENGINE_SPEECH_API_KEY`、明确 speaker，以及 `--allow-cloud`。MiniMax 可沿用原 `studio.py` 克隆流程。通过 `engine.py tts` 使用 MiniMax 时须同时明确 `--own-voice --allow-cloud`，仅限已授权的本人克隆音色。

### v0.19.1 迁移

- 实际合成必须指定 `--output speech.mp3`。默认同时写入 `speech.json`，可用 `--timestamps words.json` 改名。两个目标都必须是新文件。返回的 `words` 使用毫秒。若 `timing=needs_alignment`，需要本地校时才能用于分镜。mock 只产生模拟时间戳。
- `qa` 必须传入 `--audio`，直接检查输入的首条音轨，不做混音或归一化。只有 `smoke` 可以生成测试音。样例命令中的 narration.mp3 和 final.mp4 需替换为本地实际文件。
- `qa-video` 依赖 FFmpeg 和 ffprobe，独立运行，不依赖 Chrome。检查首条音轨的综合响度（−18 至 −12 LUFS）、真峰值（不高于 −0.1 dBTP），两轨有时长时检查差值是否超过 150 ms。每个解码帧缩至 160×90，灰度标准差不超过 2 时记录为疑似纯色画面，报告首尾帧时间（秒）。淡场也可能触发。时长差不代表口型或语义同步。报告文件必须为新文件，检查失败返回非零退出码。
- 离线回归命令为 `python3 -m unittest discover -s tests -p 'test_v019*.py'`。截图需要本地 Chrome 或 Chromium。

## 画幅与安全区

配置声明 `aspect`（`16:9` 1920×1080、`3:4` 1080×1440、`9:16` 1080×1920）和 `format`（`workflow` / `concept` / `tool` / `news` / `short`）。引擎据此给出网格列数、边距、舞台和字幕锚点。

| 画幅 | 主舞台 | 字幕 | 底部留白 |
| --- | --- | --- | --- |
| 9:16 | y=220–1380 | y=1430–1510 | 410px |
| 3:4 | y=360–1120，宽 960 | y=1205，44px | 编辑台字幕下仍留底边 |
| 16:9 | y=100–820 | y=860–940 | 140px |

字幕使用 Plan-1：深墨 `#1C1917`、轻阴影、无黑底胶囊、去掉句末逗号句号、每条最多一个朱红 `#D94E2A` 关键词。纸面为暖色微网格 `#FAF8F4`。

既有 Cinetic 预设 `vertical-explainer-zh`（舞台 `y=240–1560`，字幕 `y=1645–1745`）继续服务旧工程。v0.19 竖屏安全区按平台底栏另行收紧，两套坐标不要混用。

### 3:4 编辑台

`1080×1440` 使用独立编辑台：顶栏 `y=48–104` 只放章节胶囊和品牌标；上方两行观点标题 56–58px Extra-Bold，墨色加强调色，避免中性说明书标题；中段单焦点舞台 `y=360–1120`、宽 960；底部无边框字幕 `y=1205`、44px 粗体。信息密度高的中间场默认不出角色，角色或吉祥物只在 hook、punchline、outro/CTA 出现。公开示例品牌使用 `Demo Studio` / `TechBrief`。

`theme` 可选 `editorial`（暖纸 `#FAF8F4`）或 `editorial-minimal`（浅灰纸 `#F7F8FA`、纯白卡片、1px 细边和柔和阴影）。`brand.top_right_mark` 固定右上品牌标，`brand.headline_font_family` 指定标题字体。`RealWebFrame` 可用 `hideChips` 隐藏窗口圆点，或 `fullBleed` 做干净满幅。样例见 `examples/v019/episode-3x4-minimal.json`。

## TTS

`tts.provider` 可选 `doubao` 或 `minimax`。Doubao 调用 `POST https://openspeech.bytedance.com/api/v3/tts/unidirectional`，请求头使用 `X-Api-Key`、`X-Api-Resource-Id: seed-tts-2.0`、`X-Api-Request-Id`。默认可配置 `speaker`、`speech_rate`（默认 5）、`additions.context_texts`，并打开 `audio_params.enable_subtitle`。

返回的 `sentence.words[]` 以秒为单位，引擎会规范成毫秒词级时间轴，并自动修补两类已知问题：英文 token 被压到约 0.03s，以及句末零置信度词。修补优先对照音频能量端点；如有 Whisper 词级结果可作可选回退。密钥、speaker 和原始响应不得写入 Git 或日志。

## 音频

人声链：`highpass=85`、3.2 kHz / +2 dB 临场、6.3 kHz / +3 dB 空气感、轻压缩、两遍 `loudnorm` 到 -15 LUFS，并检查削波。BGM 为 118 BPM 程序化脉冲，避开人声主频，口播下方闪避 -19 dB。UI 音效库含 `whoosh` `pop` `switch` `ekg` `slam` `tick` `ding` `kaching` `buzzer`，按词级时间戳提前 0.20–0.28 秒触发，默认 -0.24 秒。

## BrandKit 与片尾

左上章节胶囊 `01 / Chapter Title` 随场景更新，右上保留品牌或吉祥物水印。`HostAvatar` 支持 `smile` `curious` `surprised` `calm` `presenting` `thinking` `laptop`，默认使用 `assets/v019/host-avatar.svg`。`tool` / `workflow` 片尾是头像、口号和 Follow / Save；`concept` / `news` 片尾是一句结论、A/B/C 选择卡和评论引导。

## 证据容器与互动组件

三种证据容器：16:9 全屏录屏加右侧注释轨；暖纸上的悬浮软件窗口（可选 Live Screen 与清单）；浏览器/新闻窗加高亮与侧栏摘录。

互动组件包括向量地图与 3×3 实体格、划掉报价与法槌、双环倒计时、突发通知与 EKG、多产品开关、实验室闸门、对照卡、虚线拓扑、沙盘路径、聊天气泡、子任务进度和资源仪表。HTML 预览由 `scripts/production/html_render.py` 生成；Remotion 实现位于 `motion/src/v019/`。

为避免模板疲劳，相邻两场不得共用同一 archetype。全片底部深色进度条最多出现 2 次。新增可组合原型：

1. `SplitCompareCard` 左右竖切对照
2. `IconGrid2x2` 带完成环的 2×2 能力格
3. `DarkStudioTimeline` 深色监视器、多轨时间线和波形
4. `ScaleBarChart` 带滚动数字和刻度的对比条
5. `FullBleedAlertScene` 与 `BorderlessKineticPoster` 全幅警报和巨型无框标题
6. `FinancialAreaChart` 面积/折线走势和滚动主数字
7. `VerticalTimelineLadder` 四档步骤和竖向进度脊

运动工具在 `scripts/production/motion.py` 与 `motion/src/v019/physics.ts`：解析阻尼弹簧 `spring(t, t0, stiffness, damping)`、跨 beat 水平空间平移、镜头微漂移、冲击微震，以及单元素居中、第二元素进入后再弹簧让位的 Center-First → Spring-Reflow。

真实网页证据用 `node scripts/capture-webpage.mjs --url https://example.test --out capture.png`，也可 `--file` 指向本地样例页。可用 `PLAYWRIGHT_PATH` 或 `--playwright-path` 指定 Playwright，并会继续查找 `NODE_PATH` 与常见全局 npm/pnpm 路径；找不到时回退系统 Chrome。Chrome 回退使用 `--virtual-time-budget`，超时由 `--timeout-ms` 控制（默认 8000），退出时删除临时配置目录。截图放入 `RealWebFrame`，支持聚光放大、高亮扫过、红色标注框，以及用户自备截图的模糊遮罩配置。

动作默认音效：`enter→pop`、`highlight→ding`、`transition→whoosh`、`money→kaching`、`error/reject→buzzer`、`toggle→switch`、`slam→slam`，可在事件上覆盖。章节切换使用干笔圆形擦除，卡片进出使用弹簧。

## 封面

Stage-03 封面是 JSON 驱动的 HTML/CSS 模板，支持 3:4 `1080×1440` 与 4:3 `1440×1080`。这是可选代码模板，不取代 `docs/DISTRIBUTION.md` 里“未配置付费脚本时默认宿主出图”的路径。

## 质检

`engine.py qa` 会生成 8–12 帧故事板 `overview.png`，检查响度与 true-peak、字幕安全区，并运行 Python 编译检查；若已安装 motion 依赖，同时跑 TypeScript。自动质检不能代替独立看听和终审。

预渲染还包含两道门：

- **静态故事板**：按镜头序号抽样，报告保留原始索引与镜头 ID，非转场帧的中段舞台非背景覆盖率须 `>= 20%`，主视觉须在 `t_beat + 0.15s` 内进入。像素差阈值默认 `delta > 4`，可用 `qa.blank_delta` 调整；浅色极简主题会按该默认值识别纯白卡片，避免把 `#FFFFFF` 卡片误判为空白。
- **手机可读性**：3:4 徽章 `>= 24px`、卡片正文 `>= 32px`，16:9 正文 `>= 28px`；标题不得换行溢出，舞台不得裁切，页面控制台错误须为 0。
