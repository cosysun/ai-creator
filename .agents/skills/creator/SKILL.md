---
name: creator
description: 管理个人 AI 视频创作工程、恢复上下文、按自然语言协调研究讨论写稿与 Oil Studio 制作；在用户说新建一期、继续昨天、开始录制或复盘时使用。
---

新视频由 docs/CINETIC.md 路由到 cinetic-studio，沿用本人录音或授权克隆、motion-studio 的时间轴和 film-qa 的独立评审。

# 创作协作入口

遇到“看看这个项目”“有没有更好的工具”“换一种写法”时先判断用户要评估、试用还是正式替换。选型按 external/README.md 直接使用成熟工具，不为每个环节自建新技能。复盘先查本期 review.md 和已确认的个人偏好，避免把一次试验写成固定流程。
1. 阅读项目 AGENTS.md，识别用户本轮想讨论、创作、执行还是复盘，不必显式切换模式。
2. 如果只是问概念，直接聊；涉及工程则运行 `python3 scripts/creator.py status`，选择唯一匹配的 episode。明确新建时运行 new（见 README）；不覆盖已有工程。
3. 恢复时读取 context.md、decisions.md、state.json，按需读取讨论、稿件及研究。先用一两句话确认已知进展、未决点，避免重复询问。
4. 根据当前任务调用 topic-research、creative-research、content-discussion 或 video-script 的 SKILL.md。允许跨阶段，用户没要完整脚本时不要提前写。
5. 每次重要推进保存文件；参照 docs/CONTEXT-PROTOCOL.md。遇到文件冲突停止覆盖。更新 context.md 的下一步，但不要强迫用户完成它。
6. 本地动画项目读取 voice-studio、motion-studio 与 docs/STUDIOS.md，使用独立的本地引擎。可从任意已存在的音轨或分镜继续。
7. 油系制作交接：检查 `status <id>` 中 script.md 的批准是否有效；未确认时仅策划。以 recording-plan.md 交接给创作者手动操作 Oil Studio，提供字幕、节奏与演示建议；等待实际反馈并记录 studio-handoff.md。不调用 Studio CLI、Computer Use 或其他工具执行录剪和导出，除非创作者后来明确改变当前分工；届时先阅读 docs/OIL-INTEGRATION.md 和配套 Skill，核验版本与权限。不得伪造产物。
8. 复盘：将真实反馈和实际字幕、最终稿与 AI 初稿对照，写 review.md；建议知识库变更，等待用户确认。创作材料归档、个人风格和成长目标按 docs/STYLE-LEARNING.md 处理，只有具体候选经本人明确确认才写入可召回档案。外部创作方法学习与本人偏好分离；用 Creative Research 按实际稿件归档方法试验、真实反馈和方法修订。
结束以简短行动摘要为主，不堆状态表。没有文件访问权限则提供可复制内容，并说明未落盘。

完整推荐稿和被否定稿件的重写均按 writing-quality 处理；未通过质量记录校验时只保存候选，不覆盖现稿。
