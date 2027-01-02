# Cinetic 动画制作与审片

新片由 [Studio 3.1](../.agents/skills/cinetic-studio/SKILL.md) 负责导演方法，配合 [图形叙事](../.agents/skills/cinetic-studio/references/motion-design.md) 和 [工具手册](../.agents/skills/cinetic-studio/references/tools.md)。需要 React、界面操作或组件库时同时读 [Cinetic 2](../.agents/skills/cinetic/SKILL.md)。三条渲染路径共用真实音轨、独立视觉预审和终审。创作者可以直接说「按本期口播做一版动画」，下面的命令由 Agent 执行。

## 先确定画面要解释什么

1. 读取本期脚本、讨论、已校时口播和上次反馈。保留已确认的表达。上游的宣传片时长、横屏默认值、英文排版和品牌片尾不覆盖本期要求。用一个可见变化解释最难的因果，先检查静音能否理解。
2. 写 BEATS 前先查库：`python3 scripts/visual.py` 检索镜头笔记，核对 Motion Prompt 编号，并检索 creative-research 方法。在 BEATS.md 记录采用的编号、检索词和复盘状态。16:9 长片与 3:4 短片的三源混剪见 [LONG-FORM-HYBRID.md](LONG-FORM-HYBRID.md)。 新片未指定画风时，主 Agent 按 docs/ART-DIRECTION.md 读取最近三期选样和已确认偏好，生成同一场景的三张原创关键帧。展示实图，创作者选定后再写入本期视觉手册并扩展制作。 需要聚焦、转场或证据交接时，按 docs/SHOTCRAFT.md 检索具体镜头，沿用口播时基，将实际变体和验收动作写入视觉手册。
3. 在本期 studio 子目录保留 BRIEF.md、BEATS.md、素材来源、代码和修改记录。把同一设计映射到本期 visual-bible.json 和 motion-plan.json，按句号序号覆盖全片。两份文件的字段见 [视觉质检](FILM-QA.md) 和 [连续动画](CONTINUOUS-MOTION.md)。设计和采用角色时遵守 [视觉表达](VISUAL-EXPRESSION.md)。不要把每句强拆成一张卡。
4. 取难度最高的动作做小样，观察实际字形、过渡中间帧及手机遮挡。修改后重新渲染，保留可比较的版本。音轨变动重新对齐，画面变动重新送审。
5. 中文竖屏知识口播（约 2–3 分钟、1080×1920）使用项目预设 `vertical-explainer-zh`，见下文。上游 Studio 技能目录保持原样，不改快照文件。

## 预设 `vertical-explainer-zh`（中文竖屏知识口播）

适用于 1080×1920、约 2–3 分钟的中文竖屏知识或观点口播。横屏宣传片默认值不覆盖本预设。

- 主画面舞台放在 `y=240–1560` 的竖向中段，避免内容堆在手机上半屏。
- 字幕轨下移到 `y=1645–1745`。
- 字幕用无边框高对比深墨色，浅色或暖纸底上加轻微柔和阴影；不用厚重黑底胶囊。
- 字幕条去掉句末逗号、句号。每条最多用频道强调色标出 1 个关键词。

## 从已有音轨创建独立工程

在仓库根目录操作。例中 demo 是已有的本期 ID，live 是 [录音流程](STUDIOS.md) 生成的 take。用实际名称替换。若已人工校时，创建工程、审片和候选导出都传同一份 --srt。Python 3.10+、FFmpeg 6+、ffprobe、libx264。本期工程和渲染产物只保存在被忽略的 episodes 内。

```sh
python3 scripts/studio.py cinetic demo live cut
```

上述命令创建 episodes/demo/studio/cut，含 timing.json、captions.srt 和 BEATS.md。帧从 0 开始，结束帧不包含在内。按 timing.json 的 cues 使用 1080×1920、30 fps 和给定帧数。仅在本地执行已核对的可信源码。下列三种方式选其一。

| 路径 | Agent 在本期工程内编写的内容 | 环境 |
|---|---|---|
| Studio Python | scene.py 提供 scene(t, f)，按秒与帧返回 1920×1080×3 的 uint8 RGB 数组。直接使用上游 stage.render | NumPy。按需安装 scipy、skia-python、uharfbuzz、opencv-python-headless |
| Studio Canvas | film.html 暴露 window.cinetic，含 canvas、fps、frames、draw(frame,index)，可选 ready 和 cuts。使用本地素材 | NumPy、opencv-python-headless、Python Playwright 和它的 Chromium |
| Cinetic 2 | 在创建工程的命令后加 --kit。改写 src/films/main/Film.tsx，保留实际 duration，按动作填写 JOINS | Node 22+，在本期工程执行 npm ci 和 npm run check。可通过 CINETIC_BROWSER 指定本机 Chrome Headless Shell |

```sh
# 默认 Python。Canvas 或 Remotion 分别追加 --renderer canvas 或 --renderer kit
python3 scripts/studio.py paint demo cut picture
```

旧版本、输出和工程均不覆盖。画面母版位于 episodes/demo/studio/cut/picture.mp4。也可将上游工具独立导出的同规格 H.264 母版直接传给 --cinetic。当前适配器只取第一条视频流，配音始终从本期 audio.wav 编码，忽略母版自带音频。仅产生独立 SRT，如需内嵌字幕，在场景里按 timing.json 绘制。未经明确授权不得联网上传素材、下载配乐或调用语音服务。保留来源记录和克隆标识。

## 生成带声预览并独立审查

```sh
pic=episodes/demo/studio/cut/picture.mp4
python3 scripts/studio.py render demo live rough --cinetic "$pic"
```

在 exports/rough 下查看 film.mp4、captions.srt、timeline.json、cinetic/index.html、overview.png（位于 cinetic 目录）及 report.json。上游 review.py 会检测帧数、节奏、分辨率、音轨和异常，输出连续帧与 HTML 审片页。诊断只辅助定位。对缺陷和静止区间逐一复核，不能从技术报告推断美观或正确。

按 [原生量表和精修办法](../.agents/skills/cinetic/references/taste.md) 制作全片 36 帧总览、逐段关键帧、按原尺寸查看文字和裁切、用连续帧复核每个交接。套件工程在本期目录运行以下原生命令，按实际节拍增加 sheet --frames 和 still --frame N --full。其他路径用 Studio 工具及 FFmpeg 在相同时间码生成对应证据。

```sh
node scripts/frames.mjs sheet --safe
node scripts/frames.mjs joins --file picture.mp4
node scripts/frames.mjs motion picture.mp4
node scripts/frames.mjs check picture.mp4 --silent
```

由 creator-visual-critic 独立观察。20 项逐项填 0 或 1，逐条给出时间码和画面依据。不适用的品牌项说明实际观察对象，不能批量默认得分。12 分及以下重构，13 到 16 分返工，17 分起进入精修。未关闭缺陷最高 14 分。按原生规范至少两轮动效复查及两轮精修，保留版本差异、问题、修法和复验时间码。复核中文字体、静音因果、口播同步、数值和竖屏遮挡。回执保留真实评审身份和运行引用，制作人不能签字。

## 候选与终审

先有稿件批准和正式导出授权。以下示例使用本期制作身份、已填好的视觉手册、连续动画计划及最终带声预览。--keyframes 传实际审片样张，逐段和连续帧资料一并交独立评审。

```sh
python3 scripts/studio.py render demo live master --cinetic "$pic" --final \
  --maker director --motion-preview rough --keyframes episodes/demo/exports/rough/cinetic/overview.png --prepare-review
```

exports/master-visual.json 初始为 pending。主 Agent 忠实转存独立评审的 evidence、cinetic.scores、cinetic.passes、issues、reviewer、run_ref 和 verdict。评分键直接取自上游量表。每轮动效、精修证据须独立填写。评审无法看听全片时保持待审。退回修改时保留旧回执，切换新母版、预览和候选名称，不复用旧签字。

```sh
# 仅在本版本独立视觉通过后
python3 scripts/studio.py render demo live master --cinetic "$pic" --final \
  --maker director --motion-preview rough --keyframes episodes/demo/exports/rough/cinetic/overview.png
python3 scripts/studio.py scan demo master
# creator-film-qa 独立完成全片原速看听及 film-review.json 后
python3 scripts/studio.py release demo master
```

release 仅生成本地 approved.mp4。制作、视觉审查、终审身份须分离。更换口播、母版、字幕、手册或预览后重新送审。现有 --stage、--board、--react-stage 仍可复现旧工程，不用来绕过新片审查。

## 维护与来源

两套完整技能原样取自 [Leonxlnx/cinetic 固定提交](https://github.com/Leonxlnx/cinetic/tree/07e41b240ad41e3831732b2257e491882b6c4ef3/skills)，共 409 个文件。MIT 声明见 [Studio](../.agents/skills/cinetic-studio/LICENSE.txt) 和 [Kit](../.agents/skills/cinetic/LICENSE.txt)。第三方标志、字体、素材及 Remotion 依各自条件使用。两套技能目录作为上游快照保留，项目差异放在 scripts/cinetic.py。升级时核对两棵目录树、更新 REVISION、重跑测试并检查新版模板、量表和报告格式。既有锁文件只用于本期 Kit，不改旧 motion 依赖。

```sh
git rev-parse HEAD:.agents/skills/cinetic HEAD:.agents/skills/cinetic-studio
python3 -m unittest discover -s tests -v
```

本版对应 Git 树依次为 8aedfe92db7846fae6346a0ac106dd686d57ab8a 和 2600b0ed5d2eb015916dc396b3112e2ff0ac32cd。
