# ai-creator v0.1

AI Native Personal Creator Workspace —— 面向个人中文 AI 科普视频创作者的可携带工作空间。不是网站、聊天应用或视频生成 SaaS。

完整讨论方案、分工及实施计划见 [CREATOR-PLAN.md](docs/CREATOR-PLAN.md)。当前由创作者手动操作 Oil Studio，Agent 负责内容与制作交接，无需安装 Studio CLI 才能开始创作。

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
- .agents/skills/：4 个自研 Skill，单一规范源。
- knowledge/：长期设定与经确认经验；inbox/：灵感。
- templates/episode/：工程模板；episodes/：个人创作工程（默认 Git 忽略）。
- scripts/：标准库工具；tests/：离线验收；docs/：使用、设计细节、来源及实机清单。
- integrations/：可选依赖清单。第三方只在用户选择后安装。

## 当前范围
V0.1 可用的是文件化创作框架、自然语言 Skill、版本绑定批准、上下文交接和 Studio 接入指引；不包含自研剪辑引擎、自动发布、跨设备实时同步或模型服务。宿主实际行为需要真实对话验收。媒体留本地；若使用私有 Git 同步文本，先决定哪些个人数据允许纳入，并处理冲突。

本包为 Git-ready 初始源码，不包含 .git 目录或远程仓库。第三方许可独立；用户自行决定本项目公开许可，默认不发布。
