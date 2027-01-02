# ai-creator v0.25.0-preview

[v0.25 镜头配方与交付](docs/SHOTCRAFT.md) · 124 张配方卡、150 项预览索引、三画幅相机和剪映草稿导出。

[v0.24 美术选样](docs/ART-DIRECTION.md) · 以同一口播场景对照三张原创关键帧，选定后写入本期视觉手册。支持本地 Frame Atlas 索引。

[v0.23 三源混剪与 Stock B-roll](docs/LONG-FORM-HYBRID.md) · [B-roll 检索与标准化](docs/BROLL.md) · 16:9 长视频和 3:4 短视频先查镜头库，再组合实拍、录屏和数据动效。
[v0.22 视觉参考与镜头学习](docs/VISUAL-LIBRARY.md) · 先查原生动效和运镜，再结合频道规范试拍。
[工作原则](AGENTS.md) · [第三方能力与版本](external/README.md) · [现有能力审计](docs/OPEN-SOURCE-AUDIT.md) · [中文润色对照](examples/selection/README.md)

直接告诉 Agent 本次需要什么。新片沿用 Cinetic，非商业中文口播成稿与文本精修默认使用 [Lieflat](external/lieflat-less-ai-tone/SKILL.md)，先给建议，确认后改写并复测。口播创作、真人配音和终审分别处理。无需启动服务或配置工作流。

[Cinetic 动画制作与独立审片](docs/CINETIC.md) · 新片默认从已校时的口播开始，由 Cinetic Studio 3.1 设计画面。Python、Canvas 和 Cinetic 2 Remotion 套件均已接入。直接告诉 Agent「沿用本期已确认的音轨，用 Cinetic 做一版带声预览」。


[封面与四平台草稿工作流](docs/DISTRIBUTION.md) · 默认仅本地检查。

[连续视觉叙事和配音驱动门禁](docs/CONTINUOUS-MOTION.md) · [知识动画与 RemotionUI](docs/KNOWLEDGE-ANIMATION.md)
[视觉导演与成片质检](docs/FILM-QA.md) · 高清候选片须经独立终审才能交付。

**从一篇可以直接试讲的稿子开始** · [使用手册](docs/CONTENT.md) · [周报示范稿](examples/writing/report.md) · [切入点与证据](examples/writing/plan.json)

用 Codex、OpenCode 或 Claude Code 打开本项目，直接说下面这句话。

> 这期讲 Agent Skills，给经常用 AI 做周报的人听。先看看我已有的素材，挑两个真正不同的问题，选一个最值得讲的。写成一分钟的自然口播，自己审一遍再给我。示意数据说清楚，只交一版，不做视频。

写稿和研究由当前对话 Agent 负责。Python 工具在本地找素材、查重复、检查依据位置并保留试讲差异。无需额外模型密钥。已有工程可直接使用。

### 试试另一种讲法

> 给经常用 AI 的普通人讲 Token，控制在一分钟左右。先查我最近十期怎么讲的，选一个有实物可演示的角度，避开重复套路。核对来源，分三轮审稿，交一篇可直接念的稿，别编我的经历。

[九个字，六张牌](examples/tokenizer/report.md)用三张小票演示一次合并。[审稿记录](examples/tokenizer/plan.json)列出两种讲法、证据和七项修改判断。与周报稿对照，看看同样是解释技术，观众参与的方式有什么不同。

- 参考库支持按主题检索、追加作品和检查重复链接。只有对话 Agent 在具备访问条件时才会联网研究。
- 最近十期只统计本工作区内仍有效的已确认口播。相同叙事会收到提醒，特意做系列可以保留。
- 作者改稿和真人试读可跨期对照，克隆配音与来源不明的记录只参与本期校对。长期偏好仍由本人决定。
- 新稿由当前 Agent 从观众、技术核查、编辑三个角度依次复核。旧指令仍可用，详见[实操指南](docs/CONTENT.md)。

## 个性化创作与持续成长（v0.6）

直接把自己改过的稿、真人试讲字幕或具体意见交给 Agent，不必额外整理数据。本人改稿/试讲自动索引，表达检查只提示具体问题；个人特色/偏好与成长目标分别评估。只有明确确认某项候选后才会在相关后续写稿中召回。不从 AI 稿、克隆音色或外部作品推导本人偏好。所有记录留在本地私有知识库，可拒绝、停用并追踪证据。详见[使用指南](docs/STYLE-LEARNING.md)。

## Creative Research：创作方法研究（v0.7）

直接提出一个表达难点，例如“怎么把 Attention 讲得更直观”。Agent 按开场、结构、理解成本、视觉解释等问题检索既有方法；有必要且具备公开来源访问时主动研究新作品。观察与方法分开，注明来源及访问类型，使用自己的案例。真实应用绑定稿件版本，复盘时只记录有出处的反馈与限制，必要时更新方法，避免把播放量当作因果证明。

内置两条核对过的公开文章方法，现有参考及个人风格库兼容。详情见 [Creative Research 指南](docs/CREATIVE-RESEARCH.md)。Claude Code 已有工作区可重新运行 install.py 发现新 Skill。

## 需要视频时

[三条样片和自定义场景指南](docs/DIRECTOR.md) · [示例分镜](examples/skills/pitches.json)

打开项目试试这句话。

> 用 AI 做周报举例，做三条不同叙事的 15 秒试片。先读导演指南，分别设计人物冲突、视觉对照和原理拆解。不要直接用默认卡片，不调用配音服务。

AI Native Personal Creator Workspace —— 面向个人中文 AI 科普视频创作者的可携带工作空间。不是网站、聊天应用或视频生成 SaaS。

完整讨论方案、分工及实施计划见 [CREATOR-PLAN.md](docs/CREATOR-PLAN.md)。当前由创作者手动操作 Oil Studio，Agent 负责内容与制作交接，无需安装 Studio CLI 才能开始创作。

## 从讨论到一条竖屏视频

打开工程后可以直接告诉 Agent “先帮我想两种开头，讨论完再写。等我发一段录音，你再对齐字幕，做一版手绘动画给我看。”

| 能力 | 交付物 |
| --- | --- |
| Content Studio | 选题依据、开场选择、个人观点、试讲改稿与版本对比 |
| Voice Studio | 首选本人录音，备选 MiniMax 本人克隆音色，字幕在本地校时 |
| Motion Studio | 分镜 JSON、720p 预览、1080p 正式导出、可复用手绘组件 |

通过 [制作指南](docs/STUDIOS.md) 试跑 [两版闹钟案例](examples/alarm/)。媒体依赖按需安装。已有 v0.1 工程无需迁移。默认口播在本地处理。可通过 PIXELLE_CONFIG 复用已配置的 MiniMax 克隆音色。只有明确选择云端配音才提交稿件，上传参考录音需单独操作。使用 Claude Code 时重新运行下方安装命令以发现新能力。

## 立即开始（macOS / Linux）
解压 ZIP，进入 ai-creator 目录。要求 Python 3.9+、Git（可选但推荐）；核心不需要数据库、Node、API Key 或第三方 Python 包。使用自己的通用 Agent。

```bash
cd ai-creator
python3 scripts/install.py --agent codex
python3 -m unittest discover -s tests -v
git init
git add .
git status --short
# 检查没有个人隐私或密钥后，自行提交、配置私有远程
```

用 Codex 或 OpenCode 打开目录即可；Claude Code 使用 `python3 scripts/install.py --agent claude-code` 建立项目内兼容链接。不会安装全局技能、下载软件或自动上传。没有宿主自动发现能力时说“读取 AGENTS.md 并按需读取 .agents/skills 下的 Skill”。

首次对话：
> 阅读 AGENTS.md 和 knowledge 中的创作设定。我们做一期关于 Agent Skills 的视频，先研究和讨论，不急着写稿；不要编造我的经验。

之后只需自然语言：
- “先给我几个值得讨论的选题，标出官方来源。”
- “我想从经验复用的角度入手，你反驳一下这个观点。”
- “把我们刚才确认的内容整理成大纲。”
- “出一版 3 分钟口播稿，演示提示单独放。”
- “我想自己念一遍，把真实口述再发给你改。”
- “这版脚本确认了，帮我准备 Oil Studio 录制计划。”
- “我录好了，这是口播字幕。帮我分析节奏和术语，给出文字剪辑建议，我来操作。”
- “继续昨天那一期，不要从头采访。”

## 文件工具（Agent 可代为执行）
```bash
python3 scripts/creator.py new agent-skills --title "为什么 AI Agent 需要 Skills"
python3 scripts/creator.py status
python3 scripts/creator.py status agent-skills
python3 scripts/creator.py check agent-skills
# 用户确实确认当前 script.md 后才执行：
python3 scripts/creator.py approve agent-skills script.md --note "用户确认了当前口播稿"
```
批准与文件 SHA-256 绑定；修改后显示 stale。命令只是记录声明，不能代替人的真实确认。详细见 docs/CONTEXT-PROTOCOL.md。

## Oil Studio（创作者手动操作；自动化接口仅供未来参考）
Mac Apple Silicon + macOS 15+：`brew install --cask oil-oil/tap/oil-studio`。启动后到设置的 AI Agent 安装 CLI 与配套 Skill，执行 `oilstudio status` 检查连接。Windows 11 x64 Beta 见官方文档；Linux 用于研究、脚本、素材准备，不假设能运行 Studio。
请先看 [集成指南](docs/OIL-INTEGRATION.md)，再选择是否安装外部 Skill。核心 ZIP 不捆绑第三方代码、商业二进制或未经审计的安装脚本。

## 项目布局
- AGENTS.md：跨 Agent 规则；CLAUDE.md：薄兼容入口。
- .agents/skills/：项目自研 Skill，单一规范源。
- knowledge/：长期设定与经确认经验；inbox/：灵感。
- templates/episode/：工程模板；episodes/：个人创作工程（默认 Git 忽略）。
- scripts/：工作空间命令及可选语音、渲染入口；tests/：离线验收；docs/：使用、设计细节、来源及实机清单。
- integrations/：可选依赖清单。第三方只在用户选择后安装。

## 当前范围
本版本支持本人录音、可选 MiniMax 云端克隆、审片与章节动画。已移除本地语音生成，旧音轨仍可渲染。文案协作由使用中的 Agent 执行。自动发布和多人实时同步均未开启。若使用私有 Git 同步文本，先决定哪些个人数据允许纳入，并处理冲突。

第三方许可独立；用户自行决定本项目公开许可，默认不发布。

### v0.8 写作质量（Preview）
新增 [Writing Quality](docs/WRITING-QUALITY.md)：否定稿实质重写、逐段论证复核、独立编辑协议与自审回退、绑定正文版本的质量门禁及私有失败案例。测试验证流程与完整性，不证明文案质量。

### v0.9 AI Native 创作编辑部（Preview）
[Editorial Desk](docs/EDITORIAL-DESK.md) 提供 Claude Code、OpenCode、Codex 原生编辑角色和版本绑定的冷读、问题清单、独立复核回执。按风险选择角色，不固定流程；旧重大问题不能被跳过，失败稿缺独立批判性复核只能保存候选。

### v0.14 场景生产体系（预览）
参见 [场景生产体系](docs/SCENE-PRODUCTION.md)：按真实口播独立分场、参数化构图与素材、Remotion Studio 调参、逐帧布局诊断及带声场景预演。正式成片仍遵守连续视觉叙事及独立终审。

### v0.14.1 视觉表达质量标准（预览）
[AI 科普视觉表达 SOP](docs/VISUAL-EXPRESSION.md) 将先声音、再语义分镜、同一期视觉统一而构图多样、高风险样片、独立动态复核和局部返工纳入共同流程。三宿主的美术指导、动画导演、视觉评审与终审职责同步；保留正式审批门禁。

## v0.19 高密度互动制作引擎（预览）

多画幅版式、Doubao / MiniMax TTS 适配、广播级混音、BrandKit、证据容器、互动组件和预渲染质检见 [COMPONENTS-V019.md](docs/COMPONENTS-V019.md)。从 v0.18 升级见 [MIGRATION-V019.md](docs/MIGRATION-V019.md)。默认仍是本人录音优先；云端合成须明确授权。样例配置在 `examples/v019/`，不含真实账号或密钥。

## v0.15 内容归档（预览）

创作引擎与私人作品库独立管理，通过本地关联和不可覆盖的版本快照追踪口播稿、分镜、字幕、封面和审校记录。见 [双仓库归档指南](docs/CONTENT-ARCHIVE.md)。不要求 Git submodule，也不改变现有制作、审批或发布流程。

## v0.20 实景演示（预览）

[网页、终端与已有录屏接入](docs/REAL-SCENES.md) · 支持本地样例、按口播毫秒区间截取、静态遮罩、Remotion 画中画与独立预览。录制需要单独授权，默认不打开个人浏览器。

## v0.23 三源混剪与 Stock B-roll（预览）

[LONG-FORM-HYBRID.md](docs/LONG-FORM-HYBRID.md) 提供 16:9 长视频和 3:4 短视频的四类镜头：氛围 B-roll 加克制 HUD、产品实操推近、全屏数据因果、无大字呼吸镜。Stock 检索、缓存、归属和 ffmpeg 标准化见 [BROLL.md](docs/BROLL.md)。长片配乐按开场、拆解、收束分段，并保留词级音效卡点。分镜前先查视觉笔记、Motion Prompt 编号和方法库。
