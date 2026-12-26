# 跨 Agent 文件协议 v1

一个视频对应 episodes/<id>/，id 是 1–80 位小写字母、数字及单连字符。标题可任意中文。
| 文件 | 职责 |
| --- | --- |
| context.md | 交接摘要：目标、核心主张、当前活动、待决问题、建议下一步 |
| decisions.md | 仅明确确认的内容决策，日期/原话证据；有冲突追加撤销记录 |
| discussion.md | 逐轮追加纪要/原话及角色，Dnnn |
| research.md | 带 Fnn 来源和核验状态的事实 |
| outline.md | 候选叙事结构 |
| script.md / script-notes.md | 当前纯口播 / 事实映射及备注 |
| versions/ | AI 初稿、真实口述、稿件版本，禁止覆盖 |
| recording-plan.md | 对应段落、画面类型、演示步骤、所需权限、素材、预计时间 |
| studio-handoff.md | 工程标识、运行版本、脱敏检查、审核状态、产物路径 |
| review.md | 实际反馈、风格建议、复盘 |
| state.json | schema_version、episode_id、title、created_at、updated_at、approvals |

脚本审批依赖 script.md、research.md、decisions.md、outline.md、script-notes.md 字节哈希；批准其他受支持文件只绑定自身及相应上游。空模板不能批准。mtime 不代表授权；批准历史追加保存。状态由当前内容计算 valid/stale/missing；内容回退到完全相同的字节时哈希可能再次匹配；Agent 仍须确认是否继续沿用旧授权。脚本工具不能验证人的真实意图，Agent 需遵守 AGENTS.md。当前脚本不负责外部工具权限或强制阶段流转。

每次接力：
1. 运行 status，选唯一工程，读 context、decisions、当前任务产物和必要的最近对话。
2. 矛盾时优先最新明确用户决定与证据；不能判断就问，不覆盖历史。
3. 完成后追加讨论/决策、更新 context；批准由用户明确同意后记录。当前上下文摘要的文字修改本身不使稿件批准失效；内容决策必须写 decisions.md。
4. 若更改研究/大纲/稿件，重新检查批准；列出下游录制计划、素材和剪辑版本受影响处。
5. 同一时间只由一个 Agent 写同一工程；跨机器先同步完毕再接力，不同时自动同步/写入。默认 .gitignore 排除整期工程和 private 文件。可自行建立私有文本同步规则，禁止上传隐私与密钥。绝对路径是设备特定信息；跨机器交换相对路径和版本。媒体单独同步，未发现素材不得假装存在。

格式：UTF-8 Markdown/JSON，时间为 ISO 8601（工具写 UTC）。无需数据库。状态更新用原子替换；用户内容不会被命令覆盖。工具不解决多写者合并。

## v0.2 制作产物
在每期下使用 recordings/<take>/ 和 exports/<build>/。旧工程的 state.json 结构沿用 v1。status 增加 production 字段，current 表示稿件及资料仍匹配，音频完整性另在渲染时检查。alignment.json 绑定脚本依赖、音频字节和原始识别结果，board.json 是可编辑草案。导出目录保存实际采用的 timeline.json、source.json、film.mp4 和 captions.srt。修改画面可沿用同一条录音，改语音用新 take，改字幕时间另存 SRT。用新的 build 名保存每次试片。自动识别、试听、预览或导出都不构成创作者确认或对外发布授权。

自 v0.2.1 起默认 recorded 表示本人录音。新 clone 音轨在 alignment.json 与导出来源中记录 provider=minimax 和 model。旧音轨不补填来源。仅在本机保存合成缓存 recordings/.minimax-<take>/。禁止把 API Key、参考音频、音色 ID 和配置内容记入讨论、日志或 Git。

## v0.4 文案留档

- brief 输出含私人材料，仅放在本期目录内。候选稿和写作方案使用独立文件，避免覆盖当前正文。详见 [文案指南](CONTENT.md)。
- edit 默认只读。显式指定写作前的 brief 后，按原有 script.md 审批依赖检查版本，管理 versions/ai-vNNN.md、同名目录里的旧稿、旧备注与 report.json，再更新正文和 script-notes.md。手工旧版本继续保留。新版依然使用 schema_version 1。批准只沿用原有明确确认机制。
- rehearse 保留版本化原始文字或字幕及对照报告。导入试讲不会修改当前正文、批准或长期偏好。私人材料存 knowledge/private/materials/，由 Git 忽略。不要将已发布稿、模型提案或试讲里的单次改口直接当成个人长期偏好。

## v0.6 双轨学习

个人素材与候选均位于 Git 忽略的 knowledge/private/；完整协议见 [STYLE-LEARNING.md](STYLE-LEARNING.md)。明确提供的材料可归档为私有样本；归档、检查、候选、接受/拒绝及停用分离。候选绑定原句和材料指纹，决定绑定候选指纹；证据变化不会沿用旧确认。brief 仅按标签召回有效已接受的个人规则与成长目标。这些学习操作不修改本期正文、研究或审批状态；旧版已确认素材继续可用。实际写稿改动仍走原有脚本审批失效规则。同一时刻仅一位 Agent 写私有记录。

## v0.7 Creative Research

公开初始研究位于 knowledge/creative-research/；后续研究、方法、试验、反馈位于知识库私有目录 creative-research/，不进入公共 Git。作品观察 ID 与指纹支撑方法；方法应用绑定实际稿件版本、正文原句与哈希；反馈绑定试验及稿件哈希。修订方法附新增观察或真实反馈依据，历史保留；新版不继承旧版效果次数。选填 plan.creative_uses，保存成功后归档试验，错误单独报告；不改变原审批。唯一规范见 [Creative Research](CREATIVE-RESEARCH.md)。

## v0.13 动态视觉交接
本期 motion-plan.json、低清 exports/<rough>/source.json 与 MP4/SRT 构成预审证据；正式候选卡绑定对应计划和文件摘要，改动需要新预览。不要覆盖历史，未认可的样片不写进长期风格。详见 [CONTINUOUS-MOTION.md](CONTINUOUS-MOTION.md)。
