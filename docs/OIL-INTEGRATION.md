# Oil 生态集成手册（2026-12-19 文档核验）

## 真实项目与取舍
核验的是公开文档与仓库页面，不是 Mac/Windows 实机。版本会更新；运行前以本地 Skill 与应用的帮助输出为准。

| 项目 | 已核验用途 | 许可 / 依赖 | 本项目策略 |
|---|---|---|---|
| oil-write | 采访、保存原话、提炼叙事 | MIT；作者说明只需文件读写 | 可选辅助，v0.1 自带自由讨论 Skill |
| oil-studio-skill | 连接本地 Studio 录剪、字幕、建议、导出 | MIT；依赖商业 Oil Studio 客户端与本地 CLI | 主生产工具，由 App 安装配套版本 |
| Oil Studio App | 录制屏幕、摄像头与声音、编辑录制工程 | 商业买断授权，非 MIT；macOS 15+ Apple Silicon / Windows 11 x64 Beta | 先免费试录剪再按需要购买导出授权 |
| oil-slide | 视觉设计稿、可编辑 HTML / PPTX | MIT；实际生图/渲染工具依所选模式 | V0.2 按需辅助讲解 |
| oil-cover | 真实画面生成多画幅封面 | MIT；Logo 等第三方商标不属于 MIT；脚本模式需 Python/FFmpeg/ZenMux 等；Agent 原生模式可用宿主自带出图 | 按需集成；无付费脚本密钥时默认走宿主出图 |
| video-publisher-skill | 多平台草稿准备、状态恢复 | MIT；Ego Lite、ego-browser、Node 18+、已登录账号 | V0.3；必须分别授权草稿上传和公开发布 |
| dsh-oil-creator | 将一期作品组织为本地文件夹的工作台 | MIT；依赖 DSH Desktop 特定服务 | 只借鉴文件理念，不引入插件及 UI |
| oil-media-skills | 汇总创作能力 | 聚合入口，不推断所有子项目同一许可 | 仅作为发现入口 |
| oil-video-script / oil-content-plan | 作者文章描述个人写稿和选题方法 | 未核验独立源码发布及许可 | 独立实现，不宣称直接复用 |
| video-editor / oil-subtitle | 作者说明可处理独立媒体文件及字幕 | 本次未深入核验仓库许可/API | 后续单独评估，不默认安装 |

oil-write 仓库根目录及 SKILL 页面本次检索未成功打开；作者官方页确认了安装方法、子目录、兼容性；GitHub LICENSE 页面确认 MIT。没有下载其源码或测试实际安装。Studio 官方 Skill 公开页显示版本 0.17.1，最低 App 0.3.74（Win 最低 0.3.74-beta.1）；中文官方指南在 2026-12-18 标明 0.3.80。二者可能存在更新速度差，不能写死版本能力。

## 1. 安装
Mac（本人确认后在本地终端）：
```bash
brew install --cask oil-oil/tap/oil-studio
```
启动 Oil Studio，设置 → AI Agent → 安装；CLI 由应用提供，单独安装 Skill 不会安装可执行程序。Mac App Store 发行版需要官网专用接入脚本（https://studio.oiloil.org/agent/）；先审查页面和脚本，不由本包自动执行。Windows 11 Beta 使用官网下载和 App 内安装，检查 PATH。Linux 不安装 Studio，只负责创作文本。
```bash
oilstudio status
# 以本地 Skill frontmatter 中的版本为准；以下是调研时版本例子
OILSTUDIO_SKILL_VERSION=0.17.1 oilstudio status
```
检查 app.version、运行状态、skill.compatible；不兼容或权限缺失先停下。选择正确发行渠道、语音设置。Windows 用 PowerShell 的 $env:OILSTUDIO_SKILL_VERSION 设置版本再查。不要把 API Key 输出给 Agent。

## 2. 官方 CLI 能力一览（命令族，不是完整可执行参数）
| 已公开命令 | 用途 | 限制 |
|---|---|---|
| oilstudio status | 连接、版本、兼容性 | 只读 |
| oilstudio projects / import | 工程枚举及导入转换 | 核对目标与实际支持格式；不要误当成任意视频编辑 |
| oilstudio record sources / prepare / start / click / stop | 原生窗口录制，设置窗口、点击信息、停止 | 权限/用户同意、选择目标窗口；需要配合 Computer Use 等实际操作能力 |
| oilstudio idle --submit | 去等待空段 | 审核改变的时轴 |
| oilstudio context | 获取转录及工程上下文 | 使用实际工程路径/标识 |
| oilstudio plan validate / plan submit | 校验并提交剪辑、运镜等建议 | 当前指纹/时间边界，在 App 审核 |
| oilstudio subtitles generate / apply | 字幕生成、校订 | 校订可能即时应用；先获授权；按 --plan 能力与剪切时轴对齐 |
| oilstudio narration generate / export | 合成配音/导出（export 为独立命令） | 检查实际语音引擎、费用、授权及版本 |
命令族中的斜线表示备选子命令，不是 shell 字面量。不要猜测 project/path/JSON 参数。使用官方 Skill 中与任务匹配的章节，核对实际 CLI 的帮助。不要直接读取、改写工程包的内部实现文件。

## 3. 实际制作交接
1. 在 Agent 中确认 script.md，生成 recording-plan.md（段落 ID、演示目标、画面、权限、素材）。
2. 在 Mac 打开 Oil Studio，用提词器读已确认口播稿；可同时录人像、屏幕与鼠标，或先录人像/声音。先用 20–30 秒测试工程。
3. 在 App 使用“复制工程信息”并交给 Agent，写 studio-handoff.md。核对真实工程标识，不猜最近打开的是哪期。
4. 默认保留 App 的人工审核模式。由配套 Skill 使用 context 了解转录、停顿和实际时间戳；AI 识别重复、明显口误、错术语。保留必要换气和停顿，不单纯按静音批剪。
5. 按官方契约校验剪辑方案并提交，用户预览每个候选，确认后应用；字幕/章节可能直接改变工程，只有明确授权才使用。保留源素材，记录更改版本，必要时在 App 撤销。
6. 依据实际音频时间轴安排演示。先在无敏感内容窗口验证屏幕录制，用户授权后录制/补 B-roll；画面仅涉及选定演示环境。导出预览后看完整视频，检查音画对应、术语、节奏、隐私，再决定最终导出。
7. 保留 exports 下真实文件、SRT、工程路径与验证记录。没有产物即标明待执行。

## 4. 边界与故障
- 结构化 .oilstudio 工程是 CLI 的正常操作对象；官方 Skill 描述支持 MP4/MOV/M4V 片段导入，但未验证可将普通视频当工程独立智能剪辑。任意外部素材、多轨、时间轴复杂合成及人像+B-roll 同步需实测。
- AI 录屏是 Agent 操作窗口 + Studio 捕获，不代表 CLI 本身拥有通用桌面操作能力。不能自动越过 OS 权限。敏感信息、登录、账号、关键操作需要人工处理。
- 未在 Linux 容器运行 Oil Studio，也未测试真机、导出授权、平台实际发布、第三方 CLI 语法及 API Key。缺工具时生成制作交接说明，不伪造输出。
- 无权限/版本不匹配：停止录制，用户安装或授权后再查；未获确认不应用剪辑。
- 画面合成失败：保留口播/素材，使用人工编辑或后续可选 FFmpeg，不能假设已集成。

## 5. 其余 Skill 可选安装（不要盲目执行）
检查仓库的 LICENSE、NOTICE、脚本和完整依赖，选择明确 commit，记录在 integrations/local-lock.json。通过官方安装器交互选择项目级目录（先核对 npx skills --help）：
```bash
npx skills add oil-oil/oil-write
npx skills add oil-oil/oil-slide
npx skills add oil-oil/oil-cover
```
上面三个命令在作者文档中存在；不是锁定版本安装，也不保证宿主选项，禁止用于无需用户同意的后台动作。更可复现的方式：自行 clone、checkout 审阅过的 commit，再运行本包的 link-upstream.py 指向准确的 Skill 子目录；链接不会复制代码或执行上游脚本。Studio 首选 App 自带 Skill 版本，额外 Git 版可能冲突。发布项目 README 给出从 video-publisher-skill 仓库的 video-publisher/ 复制到宿主技能目录的方法，需用户先安装 Ego Lite 和登录账号。发布测试只停草稿，独立授权后才正式发布。

## 来源
以下为直接可访问来源或本次访问结果，详细来源索引见 SOURCES.md。

锁定链接示例（SHA 用自己审阅的真实 commit，不使用示例占位符）：
```bash
mkdir -p integrations/vendor
git clone https://github.com/oil-oil/oil-write.git integrations/vendor/oil-write
# 审查源码、LICENSE，确认 git rev-parse HEAD 后，将其作为 --commit 参数
python3 scripts/link-upstream.py oil-write integrations/vendor/oil-write --commit "$(git -C integrations/vendor/oil-write rev-parse HEAD)" --reviewed
```
仅在确实完成审查后执行最后一行；链接仍指向可修改 checkout，不提供代码完整性运行时保证。不要自动更新；恢复时核对已锁 SHA、工作树和实际 Skill 内容。用户同意前不执行上游脚本，不新增付费依赖。
