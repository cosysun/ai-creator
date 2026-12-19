---
name: video-script
description: 根据已讨论观点与可靠资料整理视频大纲、中文自然口播稿、试讲修改与真实表达风格校准；用户要求写稿、精简、试讲或复盘语气时使用。
---
# 先解决口播，再做画面
- 读 research.md、discussion.md、decisions.md 与 knowledge/writing-style.md。先问最缺的决策（比如时长、受众、主张）或提出可撤销默认值。
- 主线一句话：观众听完懂什么？按问题—机制—证据/实操—限制—收束组织；不同主题可用不同叙事，不固定套路。需要时先讨论大纲；用户直接要求初稿则写 draft。
- 保留真实观点，不引入未经证实的第一人称经验；AI 补充事实用 F 编号归档到 script-notes.md，不把引用、导演口令、时间戳混进口播稿。
- 首版 AI 成稿保存为 versions/ai-v001.md（不覆盖已有版本），当前稿保存 script.md。每次实质性变更先保留上一版本，与 decisions.md 对齐；必要时更新 research.md。
- 用朗读节奏估计时长，明确只是估计；实际以创作者录音为准。运行 `python3 scripts/lint_script.py episodes/<id>/script.md`，提示长句、套话与重复。结果是启发式建议，不是硬性风格规则。
- 请求用户朗读或用语音输入自己的版本；真实稿存 versions/human-vNNN.md，按原话保留；实际字幕另存 transcripts/。比较句长、开场、句式、技术例子、删减和自然节奏；不要凭空模仿个人风格。
- 在 review.md 提出明确的“证据 → 可能规则 → 适用范围”，仅经用户确认才写知识库。保留反例。
- 用户明确确认当前正文后，使用 creator.py approve 记录文件哈希；修改稿件、事实或内容决策后需重新确认。脚本通过后另写 recording-plan.md（镜头编号、对应口播段落、演示验证、素材来源、预计时长）；实际录制时校准，不虚构时间轴。
