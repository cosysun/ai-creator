# v0.6 · 个性化创作与持续成长

无需单独填写训练样本。正常讨论、交稿、改稿或试讲时，当前 Agent 处理材料和必要的本地命令。Python 不调用模型、不自动读取其他聊天、不学习音色；语义判断由当前对话 Agent 负责。只归档用户明确给本项目用于创作的文字、字幕或具体反馈，不扫描设备、账号或无关私有内容。用户要求不留存就不调用归档命令。

## 给 Agent 什么

- “这是我自己写的稿/亲自改过的稿，和上一版比较。” 来源 author，可选 AI 原稿作为对照。
- “这是我真人录完的字幕。” 来源 recorded；先按原音核对转写。rehearse 自动将已标注的本人改稿或真人试讲索引到私有材料，无需额外动作。
- “这两句我觉得太绕，我一般会直接说……” 来源 feedback，保留本人原话。单纯“好”“进步很大”可记录为本期认可，不推断具体长期偏好。
- “这是 AI 生成的失败稿/我喜欢的外部参考。” 分别标记 ai/reference，供编辑检查或外部方法研究，不能作为本人偏好或个人表达缺陷的依据。clone/unknown 只供检查；用户确认了 AI 稿不等于亲自写了它。
- 若不清楚是否本人撰写或口述，问一句，或者保留 unknown；绝不从音色、文件名、是否发布猜来源。录音先走既有真人录音与本地转写路径。不要在材料中保存密钥、账号等无关隐私。

## 双轨学习

| 轨道 | 分类 | 成果 |
| --- | --- | --- |
| personal | 特色、表达偏好 | 适用场景内保留或灵活运用的个人规则 |
| growth | 表达缺陷 | 需要练习、验证和改进的目标，不是要模仿的习惯 |

先核对参考来源及作者原话，根据 [通用编辑原则](../knowledge/editorial-principles.md) 解释原句是否有价值、为什么需要保留或修改、何时不适用。提供一个可验证的表达调整。重复出现不等于质量；事实修正、转写错误和原稿已有的模型句式不能当作风格证据。单次候选只标为候选，跨期重复也不会自动确认。明确反馈只支持它实际表达的含义。

每次优先向作者提出 1–2 条有实质价值的建议，允许“不做长期学习”。如果只是创作过程中的修改，不需要强迫用户决定。只在本人明确确认具体建议时才记录 accept；reject 不会进入写稿，retire 可停用已确认规则，保留历史。修改旧规则时先停用，再提出新候选。候选或原始证据发生变化，原有确认失效。命令的确认标志只是记录 Agent 声明，不能验证真人意愿。

## Agent 用的命令

以下是普通工作区内的本地命令示例。用户不必执行、也不必填 JSON。示例里的文件应由 Agent 从用户提供的材料在本期目录或 knowledge/private/ 创建；无本期工程可直接使用 private，不强制建一期。以下文本和标签仅为示意，并不表示作者真实偏好。

```bash
# 已知本人改稿（如有 AI 原稿，可加 --baseline-file）
python3 scripts/content.py style-capture --source author --origin "本期本人改稿原文" --file episodes/demo/versions/manual.md --episode demo
# 独立反馈；不需要 episode
python3 scripts/content.py style-capture --source feedback --origin "本次创作对话的本人原话" --file knowledge/private/feedback-01.md
# 既有试讲，不可重新标注来源
python3 scripts/content.py style-capture --take demo/human-v001
python3 scripts/content.py style-list
# 使用实际返回的 sample ID
python3 scripts/content.py style-inspect sample-0123456789abcdef01234567
```

归档保留原话和可选对照文本，来源由导入者如实声明；相同来源类别、正文、基线和工程的重复导入返回同一记录。只读检查输出原话、既有 lint/编辑提示及可选改稿差异。它不会给人打分、生成个人规则或验证外部事实。反馈文字不是待朗读稿，不做口播 lint。rehearse 原有版本照常保存；如果新增私有归档失败，输出 style_capture_error，并保留原版本，可在修复后用 style-capture --take 重试。

Agent 自己写候选文件（使用刚才返回的 sample ID 和该原始材料可定位的逐字引句），例如：

```json
{
  "track": "growth",
  "category": "表达缺陷",
  "observation": "开场在说明研究过程，迟迟没有说到观众的问题",
  "quality_reason": "理解成本高，开头没有让观众知道要解决什么",
  "recommendation": "演示类视频先展示任务，再补必要的背景",
  "scope": "面向新手的技术操作视频",
  "counterexample": "专题访谈可以保留与结论有关的研究过程",
  "tags": ["技术", "演示"],
  "evidence": [
    {"sample_id": "sample-0123456789abcdef01234567", "quote": "此前核查了多类资料"}
  ]
}
```

personal 使用类别“特色”或“偏好”。growth 只用“表达缺陷”，避免把不良习惯加入个人表达素材。证据不能仅来自 ai/reference/clone/unknown；候选应包含具体解释和反例，工具仅校验数据、来源类别及引句存在，不判断引句是否逻辑上支持规则。若是合成或参考内容，可先做通用复盘，不强行建立任何个人候选。

```bash
python3 scripts/content.py style-propose opening-01 --file knowledge/private/candidate-01.json
# 以下动作只在作者对这一条明确作出决定后执行（例示确认文字）
python3 scripts/content.py style-decide opening-01 --decision accept --confirmed --note "本人确认这条练习目标及适用范围"
# 如果日后明确停用
python3 scripts/content.py style-decide opening-01 --decision retire --confirmed --note "本人要求停止使用"
python3 scripts/content.py brief demo --query "技术 演示"
```

brief 的 style_profile.personal 与 style_profile.growth 只返回有效且标签匹配的已接受规则，各最多 6 条，包含适用范围及反例。pending/rejected/retired/stale 均不进入写稿，stale 列出需复核的 ID。旧版已明确确认的 material 保持兼容；新学习建议走候选流程，不用 material --confirmed 作为绕过确认的捷径。对于本期直接要求，优先执行本人最新指令，不能把成长目标凌驾于事实或本期明确内容决策之上。

## 本地数据和限制

所有新数据位于 Git 忽略的 knowledge/private/：

- style-samples/：原文和可选基线、来源、工程索引，原值不可被命令覆盖。
- style-candidates/：带证据原句、质量理由、场景、反例和指纹的候选。
- style-decisions/：明确接受/拒绝记录，绑定候选和原始材料指纹。
- style-retired/：停用记录，不会抹掉历史。

保留现有 episodes/<id>/versions/、review.md、learn 和 material 命令，无需迁移、无新增数据库。单写者；不上传私有数据到公共仓库，粗略质量提示不能当作自动审批或 AI 检测。既有归档和原始录音不需要改动。旧试讲记录只有明确 source 才能学习，可按需导入，不自动扫描。

本版本只实现材料归档、证据绑定候选、独立质量判断与确认/召回机制。优秀作品研究沿用现有参考库，发布数据反馈与实际跨宿主共创待后续验收，不声称已经有个人风格训练模型。
