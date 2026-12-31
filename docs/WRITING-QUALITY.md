# v0.8 写作质量：从失败稿重构，而不是润色

系统不负责给文章打“人味分”。Agent 负责选择论据、推理、写作和审稿；本地工具保存可复查的判断并在未完成时阻止覆盖稿件。没有数据库、固定 DAG、模型 API 或必须使用的第二模型。只有宿主实际提供且允许独立 Agent 时才使用；否则诚实自审。审稿完整与真人批准、传播效果是不同状态。

## 局部润色

非商业中文成稿精修默认用 [Lieflat](../external/lieflat-less-ai-tone/SKILL.md)，按 video-script 的说明先报告再确认。明确否定整稿、要求重写或发现推理缺口时，仍需执行下列流程。更新已确认稿件要重新审查。

## 被否定的稿件
收到用户真实否定反馈，自动私有保存（尊重不留存要求）：

```sh
python3 scripts/content.py quality-case old-draft --script /path/old.md --source ai --feedback '用户真实原话' --problem reasoning --problem delivery
python3 scripts/content.py quality-cases
python3 scripts/content.py quality-show old-draft
```

案例在被 Git 忽略的 knowledge/private/writing-quality/ 中；原文不可覆盖。问题标签是编辑诊断，不是用户逐项确认的偏好。不能把 AI 失败稿当成个人风格。公开测试使用脱敏/原创模拟材料。

## 编辑契约

先运行 brief（含质量维度提示），准备候选正文和 plan（论据、叙事；v0.8 的六项质量复核替代旧七项 reviews，不需要重复填表。如果仍提供旧 reviews，也不能留下待改项）。用实际内容生成候选哈希、底稿哈希、句号索引和提示：
```sh
python3 scripts/content.py quality-inspect --script candidate.md --plan plan.json --baseline-case old-draft
# 普通修改用 --baseline episodes/<id>/script.md，新稿不指定底稿
```
对具体反馈重新构思主张的论证方式：删离题材料、确定因果链、提供关键机制和反例。不是先找流行句式。可让独立编辑冷读候选，再提供事实资料，修改后复核最终版。独立调用来源由宿主记录，工具不认证 Agent 身份、不调用模型。

在 plan.json 新增 quality：
- script_sha：quality-inspect 返回的当前正文 SHA256；baseline_sha：有底稿时填写实际哈希。
- mode：new / polish / rewrite。已有草稿不能声明 new。被否定案例必须 rewrite；changes 每项包含 kind（replace_argument / replace_example / change_question / rebuild_reasoning / remove_detour）、before（底稿中真实且最终稿移除的口播）、after（新稿中真实且底稿没有的口播）、reason（为何有实质意义）。不是自动语义差异鉴定，编辑须诚实判断。
- claim、audience_question、mechanism、boundary、takeaway：本题具体主张、观众问题、推理机制、成立边界和可迁移判断。
- beats：按 quality-inspect 的句索引连续覆盖全文，start/end 整数、role（question/context/evidence/mechanism/example/counterexample/inference/payoff）、quote（该范围实际原句）、contribution（新信息）、relation（怎样推进主张）。范围任意，不要求固定段数。相同贡献不能重复。
- reviewer：mode=self 或 delegated、identity（实际编辑身份）、scope（实际审稿范围）；delegated 另须真实 run_ref。不要伪造调用。自审和独立复核都不能替代真实用户评价。
- checks：thesis/reasoning/depth/delivery/accuracy/payoff 六项，每项 quote（当前稿原句）、finding（具体问题或经反驳后的保留理由）、action（实际处理）、severity（critical/major/minor）、verdict（retain/revise）。任何 revise 都不许把稿当作完成推荐稿。
- signal_responses：quality-inspect 中非阻断提示的 ID 对应 {verdict: "retain", reason: "为什么确有必要"}；若提示无必要应改正文再检查。缺本人证据的第一人称经历不可只写理由绕过。模式识别并不覆盖所有虚构体验，Agent 仍须逐条核查 D 编号。事实限定不能为了消除提示而删除。

完整可执行的新稿示例见 examples/writing/quality-plan.json 和 examples/tokenizer/quality-plan.json（自审，非真人质量验证）。

```sh
python3 scripts/content.py edit <id> --script candidate.md --plan plan.json --require-quality --baseline-case old-draft --save-against brief.json
```

没有失败案例时省略 --baseline-case。保存当前正文的 CLI 默认开启质量门禁。旧 --require-review 仍可单独用于只读旧方案检查。需要保留中间稿时用 --draft-only --save-against brief.json，仅在 versions/candidate-vNNN.md 及报告归档，不覆盖 script.md、备注或创建创作方法应用。普通 edit 不写文件。底稿/资料变化时重新读取，不能盲目覆盖。质量记录完整仍不自动批准、录制或发布。

## 验证边界

质量门禁验证字段、引句、句段覆盖、失败底稿版本、未处理提示和真实声明的完整性。表面相似度是诊断，不是写作评分。工具无法自动验证语义深度、论据充分性、编辑身份或真实观众效果。应以同题盲评（不看模型来源）、不同选题、用户真实改稿和试讲做迭代；测试通过不能代替这一验收。

## v0.9 独立编辑部
参见 [EDITORIAL-DESK.md](EDITORIAL-DESK.md)。被否定稿/结构性重写须有独立批判性回执；无能力时只归档候选。普通稿自审保持兼容。实际委派必须通过 desk-submit 保存回执，不能只填 reviewer.mode。
