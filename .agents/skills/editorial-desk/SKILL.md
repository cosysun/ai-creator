---
name: editorial-desk
description: 为科技科普提供原生多 Agent 创作编辑部，独立冷读、反驳核心主张、查证事实、审阅论据相关性、复核实际重写，保留真实回执与重大问题处置。
---
# AI Editorial Desk

主对话 Agent 是 writer 和总编，按用户目标选择 researcher、critical-editor、fact-checker、copy-editor；不要求每篇全员，不建立固定 DAG。没有独立 Agent 能力不是独立审稿。读 docs/EDITORIAL-DESK.md，不让用户填表。

- 接到被否定的稿件或实质性重写任务，主动检查宿主当前可用的原生 delegation 工具及角色发现结果。不要仅因 Skill 尚未加载就断言不可用。Claude Code 使用项目 `creator-critical-editor` 等角色；Codex 使用同名下划线角色；OpenCode 使用相应项目 subagent。若定制角色不可用但宿主支持通用独立子会话，可传相同角色指令。始终服从宿主权限和用户限制，不绕过禁用的调用。
- 先建立候选正文，再用 `content.py desk-open` 生成只含正文、受众、角色、版本和必要前轮问题的冷读包。将包内容或明确文件路径交给独立角色；不提供作者自评、不要求给高分。独立角色只读并返回实际意见；主 Agent 保存原始回复及实际 host/run_ref，通过 desk-submit 归档。无法验证独立上下文则标自审；手动全新会话的真实返回用 manual。不编造回执。
- Critical editor 先挑战主张和边界，再逐条判断论据是否直接支持结论；先试删除无关材料，不能靠桥接句掩盖逻辑跳步。案例须可推演，观众应能指出具体错在哪里，不只是听作者宣称有错。保留必要事实限定，不因传播感删掉限定。不编造亲历、虚假数据、评分或播放预测。
- 有重大问题时，编辑必须指出原句、具体问题、对观众/论证的损失、处理方式（remove/rebuild/narrow/verify/clarify）和如何判断修复。主 Agent 实际改稿或补研究；独立编辑用 `desk-open --prior-review` 对新版本逐项复核，返回 prior_decisions 和新的问题。旧意见不能被覆盖、略过或用自审关掉独立重大问题。编辑建议不等于事实，也可以基于证据否决建议，须由复核编辑实际确认。
- 普通低风险稿可自审或选任意有用角色，状态 self_only，不宣称独立通过。被否定稿/结构性重写需要独立 critical-editor 复核最终稿；宿主不支持时保存 --draft-only 候选并告知限制，可由用户提供独立会话返回的人工交接，不自动启动外部服务。选用其他角色也必须处理已记录的重大问题。
- 在 plan.editorial_desk.reviews 中加入实际最终版审稿 ID（可多个并行角色），质量记录依旧按 writing-quality 绑定稿件哈希。CLI 的编辑部门禁阻止旧版、缺失回执或未处理重大问题覆盖正文。保留用户本人批准的独立权限。独立审稿并不证明质量，最终看真实试讲反馈。
