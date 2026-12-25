# v0.9 AI Native Editorial Desk

目标：独立批判性编辑先判断主张与论据是否成立，再讨论语言。不会因为稿件流畅、通过正则检查或者另一个模型给了高分，就当成优质作品。角色按需参与，没有固定 DAG、后台服务、数据库或额外模型 API。

## 宿主原生角色

主对话 Agent 是 writer / 总编，研究和审稿可以委派：

| 角色 | 职责 |
| --- | --- |
| researcher | 原始资料、真实反例、可展示细节；不捏造研究 |
| critical-editor | 先反驳主张、查论据相关性、具体推理与观众认知变化；能删不补桥 |
| fact-checker | 事实、数字、来源、因果、必要限定；事实不足就核对或收窄 |
| copy-editor | 冷读语言、节奏、信息密度；不擅自改事实或作者立场 |

项目提供 Claude Code `.claude/agents/creator-*.md`、OpenCode `.opencode/agents/creator-*.md` 和 Codex `.codex/agents/creator_*.toml`。没有锁定模型，没有更改全局配置。Claude/OpenCode 的配置限制编辑工具；Codex 继承主会话权限，角色指令要求只读，并不是独立安全沙箱。用户一句自然语言就足够；主 Agent 应主动检查当前宿主的实际工具、权限和角色发现状态，优先使用原生独立上下文。若不可发现而支持通用子 Agent，可携带同样的角色指令调用；如宿主不支持独立调用，可接受真正独立的新会话返回（manual）。不得仅模拟几个角色就称“多 Agent”。这些配置按公开文档编写，但本项目未实跑各宿主：
- [Claude Code subagents](https://code.claude.com/docs/en/sub-agents)
- [OpenCode agents](https://opencode.ai/docs/agents/)
- [Codex custom agents](https://learn.chatgpt.com/docs/agent-configuration/subagents)

`python3 scripts/install.py --agent claude-code` 仍安装 Skill 兼容链接；原生角色已经随仓库提供。必要时重开会话。主 Agent 必须如实说明不能调用的原因。

## 实际交接契约（由 Agent 操作）

```sh
python3 scripts/content.py desk-open <episode-id> cold-01 --script candidate.md --role critical-editor --audience '普通 AI 科普观众'
```

返回不可覆盖的冷读包（相应磁盘路径为 episodes/<episode-id>/editorial-desk/requests/cold-01.json）：正文、受众、角色、正文 SHA、请求指纹；不包含作者自评、写稿计划、其他私人材料。首次编辑先独立读正文，再按必要性查本期事实资料。主 Agent 把包而不是自己的结论传给实际宿主角色，让其返回原始审查意见。编辑和研究者不直接改工程；主 Agent 收集输出、去除无关信息并校验字段，不把建议重写成认可意见。

实际审稿 JSON：
- request_id、request_fingerprint、script_sha（精确取冷读包）。
- source: delegated（实际独立子 Agent）、manual（用户提供的实际独立会话/编辑）、self（当前 Agent 自审）。identity、host、run_ref 是真实来源、宿主、运行标识或可追溯的独立返回位置。不要制造虚假的标识；没有独立证据就声明 self。
- thesis：根据正文而非作者自评读出的主张。
- challenge + challenge_quote：最强反例、论证质疑及当前正文原句。
- keep + keep_quote：有具体价值的论据或表达以及原句。
- issues：数组，每个问题 id、kind（relevance/reasoning/depth/accuracy/delivery/payoff）、severity（critical/major/minor）、quote（当前稿精确引句）、finding（为何影响结论或观众）、action（remove/rebuild/narrow/verify/clarify）、test（如何识别真正修复）。没有问题无需硬凑，但仍须真实反驳并解释保留理由。重大问题不准通过补过渡句假装修复。
- prior_decisions：首次可省略或为空；复核时必须逐项覆盖上一轮问题。

```sh
python3 scripts/content.py desk-submit <episode-id> review-01 --file actual-editor-return.json
python3 scripts/content.py desk-list <episode-id>
python3 scripts/content.py desk-show <episode-id> reviews review-01
```

当重大问题存在，writer 重新研究、删除、重构或收窄，必要时争论并给出原始证据。实际改完后：
```sh
python3 scripts/content.py desk-open <episode-id> cold-02 --script revised.md --role critical-editor --audience '普通 AI 科普观众' --prior-review review-01
python3 scripts/content.py desk-submit <episode-id> review-02 --file actual-followup.json
```
复核包携带上一轮问题及指纹，编辑在 prior_decisions 中按原 ID 写 verdict（resolved/open/overruled）、reason、当前正文 quote；未解决问题必须继续保留原 ID 和严重性，已关闭问题不能同时挂起。原 action=remove 的引句仍存在，工具拒绝声明删除已完成。若原建议确有误，独立复核可用 overruled 并说明反证，不必机械服从；自审不能推翻编辑建议或关闭独立重大问题。若有多个角色提出重大问题，可平行修改并为各角色分别复核。

## 质量门禁与边界

plan.json 增加 `"editorial_desk":{"reviews":["review-02"]}`，ID 均须最终候选稿精确哈希匹配；和 v0.8 的 quality 独立存档。旧重大问题不能通过另开一张无问题的报告绕过，必须沿 prior_review 链复核。重大问题未解决不能覆盖当前稿。自审只能产生 self_only 状态；被否定稿/实质性重写在默认 CLI 推荐稿保存时，须有真实独立 critical-editor 回执，否则 --draft-only 仅归档候选（明确告知用户不具备独立复核）。普通新稿或小改可按风险选择角色。旧七项和 v0.8 六项验收继续兼容，编辑部不要求面向用户增加表单。若仍声明 quality.reviewer.mode=delegated，必须有相同 run_ref 的当前版实际回执。

所有文件保存在忽略的 episode 下；追加式独占写入，禁止符号链接目录，不上传真实用户稿件。验证器能验证版本、引句、回执字段和问题链完整性，不能认证真实 AI 身份、保证独立上下文、自动判定语义问题已解决或证明文章好。独立判断也可能出错；核心事实必须回研究层核对。最终评价仍需作者试讲、真人反馈或同题盲评。

## 回归验收

合成测试模拟上一轮独立编辑发现无关安全事件、写作者跳过重大问题、错误声明删除、旧正文回执、伪称委派、自审试图关闭重大问题，以及真正重构后复核闭环。它们验证文件协议与门禁，不是实际模型审稿测试。实际 Claude Code/Codex/OpenCode 的首次验证建议直接说“这篇不满意，重新创作”，检查 desk-list 和实际宿主独立调用结果。
