# v0.18 选型与存量审计

2026-12-30。基线为 [v0.17 的 f9265f8](https://github.com/cosysun/ai-creator/tree/f9265f88d5d2607c0eb80df8144c8548a432e434)。审计范围为 14 个本地可发现的 Skill、26 个 scripts 下的 Python 文件、三类宿主中对应的八种角色及其交接。motion 旧工程作为整体保留，未逐个复评其中的图形组件。

## 结论

由通用 Agent 结合本期目标、事实和已确认反馈决定使用哪些能力。保留 Cinetic 的完整工作方式。非商业中文成稿默认用 Lieflat 去 AI 味，Humanizer-zh 仅作对照，选型评估直接参考 Skill Creator。三个新增项目都按需读取，来源、许可和回退办法见[外部能力说明](../external/README.md)。本轮没有证据支持删除既有生产能力。没有增加插件运行时、固定执行顺序、服务或数据库。

这次发现三个需要先解决的问题。

1. 旧指令把表达生硬与否定整稿混在一起。现在明确保留内容时，可以只调整一句。发现推理错误或要更新正式稿时仍走原有审查。
2. 原先 Claude Code 安装清单漏了封面发布和旧 RemotionUI 两项。补齐原有 14 项，避免不同宿主看到不同能力。新增试用目录由项目说明显式引用，不抢占宿主已有的同名技能。
3. 升级完整 Studio 涉及脚本、量表与素材。保留上游的两棵目录树，版本一起验证。手册和调用方式集中在项目侧，避免为新目录搬迁破坏旧工程。

## 逐项处置

脚本名相对于 scripts/，省略 .py。项目的个人知识、审批证据和版本历史应独立于第三方工具。

| 现有 Skill 或支撑工作 | 相关脚本 | 此次决定与替换条件 |
|---|---|---|
| creator | creator、archive | 保留工程恢复、批准状态和私有归档。替代方案须能复现历史版本且不暴露个人素材 |
| topic-research | 由宿主检索 | 保留来源核查。先分开评估趋势发现与原始证据搜集，不能把热度当来源 |
| creative-research | creative_research | 保留案例、证据及反馈的关联。通用研究项目先比对出处和可追溯性 |
| content-discussion | 由宿主对话 | 直接支持已有观点和短讨论，不为讨论引入整套软件研发流程 |
| video-script | content、craft、style_learning | 保留口播创作及个人风格证据。中文表达可独立精修，候选不覆盖作者原稿 |
| writing-quality | writing_quality、lint_script | 保留实质重写校验、原句定位和已知失败案例。检查结果不决定作者身份 |
| editorial-desk | editorial、editorial_desk | 保留四类编辑角色及与最终版本绑定的回执，通用角色提示需证明能发现同类逻辑错误 |
| voice-studio | narration、prepare_voice、minimax_voice | 保留真人优先、授权克隆、本地校时。可对比离线识别工具，不随写作工具切换音色 |
| motion-studio | studio、director、creative、recut_preview | 继续由真实音轨驱动画面，保留旧片重现及按帧精剪 |
| cinetic-studio、cinetic | cinetic | 同一上游、同一版本。保留导演、渲染、精修和原生报告 |
| remotionui-animation | knowledge_motion、remotionui_mcp | 仅在旧工程或明确需要组件时使用。已有入口进入兼容清单 |
| film-qa | film_qa、motion_review、visual_style | 保留独立看听、连续帧核查和当前文件绑定。更换美术工具不能绕过终审 |
| cover-publisher | distribute | 保留四平台规格与草稿权限检查。封面设计工具可单独比较，发布权限不随之转移 |
| 安装与外部项目 | install、link-upstream | 沿用项目级安装和已有的受审链接方式。试用项目直接读固定版本，避免增加调度代码 |

编辑角色为 researcher、critical-editor、fact-checker、copy-editor。制作与验收角色为 art-director、motion-director、visual-critic、film-qa。同一职责在 Codex、Claude Code、OpenCode 上的配置视为同一种角色。保持制作与验收身份隔离。

## 高星候选对照

以下是核查时 GitHub 展示的近似仓库星数。子目录和单个 Skill 没有独立星数。先看 10,000 以上，再看 5,000 以上。未达门槛不默认接入。下表区分实际试用与文档初筛。没有因 Stars 高而自动替换现有方案。

| 问题 | 候选及约数 | 核查与决定 |
|---|---|---|
| 中文精修 | [Humanizer-zh](https://github.com/op7418/Humanizer-zh) 25.9k、[Humanizer](https://github.com/blader/humanizer) 85.7k、[Lieflat](https://github.com/larashero3-dotcom/lieflat-less-ai-tone) 11.6k | 阅读三者说明与技能。英文版明确以英文为对象。中文版 MIT，保留作者声音和限定，做了[三段试验](../examples/selection/README.md)。Lieflat 擅长检测及改前改后对照。[公开许可](https://github.com/larashero3-dotcom/lieflat-less-ai-tone/blob/fe77df00a27cf94428632ad449a4aecdcb83db41/LICENSE)为 CC BY-NC 4.0，[作者区分商业内容和产品集成](https://lieflat.work/skills/less-ai-tone/)。创作者已明确非商业用途，指定 Lieflat 为默认精修工具。三者均未证明能独立接管中文科普创作 |
| 评估与安装 | [Anthropic Skills](https://github.com/anthropics/skills) 213k、[OpenAI Skills](https://github.com/openai/skills) 30.9k、[Vercel Skills](https://github.com/vercel-labs/skills) 45.7k | 本次需要可读的评估用例与离线校验。采用 Anthropic 的独立目录，实际运行 quick_validate。保留宿主原生能力，不另装全局工具 |
| 选题与研究 | [NewsNow](https://github.com/ourongxing/newsnow) 22.8k、[GPT Researcher](https://github.com/assafelovic/gpt-researcher) 31.4k、[DeerFlow](https://github.com/bytedance/deer-flow) 87.4k | 初筛。趋势发现和研究报告解决不同问题。后两者先用同一新闻比首发时间、原始链接、引用真实性和成本。不为此引入第二个常驻 Agent 环境 |
| 讨论与编辑 | [Superpowers](https://github.com/obra/superpowers) 345k、[Agency Agents](https://github.com/msitarzewski/agency-agents) 179k | 初筛。前者面向开发，后者提供多种角色。先在公开周报样本上验证能否识别把数量变化写成广告效果的错误，避免给日常讨论增加机械提问 |
| 经验与记忆 | [ECC](https://github.com/affaan-m/ECC) 332k、[Mem0](https://github.com/mem0ai/mem0) 71.1k | 初筛。先验证可撤回、私有隔离与真实作者归因。不能把一次泛泛认可写成长期偏好，未启用会话抓取 |
| 录音校时 | [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) 17k、[Whisper](https://github.com/openai/whisper) 117k | 前者为存量依赖。新候选须用同一授权录音比较中文专名、数字、否定词、起止误差及本机耗时，未上传或处理私人录音 |
| 视觉与封面 | [Cinetic](https://github.com/Leonxlnx/cinetic) 15.7k、[Remotion](https://github.com/remotion-dev/remotion) 82.3k、[Baoyu Skills](https://github.com/JimLiu/baoyu-skills) 28.8k | Cinetic 的 Kit 使用 Remotion，两者可共同工作。封面工具只做文档初筛，需验证中文可读性、裁切与费用。现有发布确认独立保留 |

## 验收边界

- 现有回归覆盖渲染、回执、版本变化、写作和归档。测试用的批准记录不对应任何真实作品。
- 新增目录沿用原生验证，未为评估新写运行时。对照结果只适用于公开短句和保护结构。未完成独立盲评或平台发布测试。
- 下一次评估从当前实际失败样本出发。若旧方法更好，直接保留旧方法，不为减少自研文件数而删除已验证的能力。
