---
name: film-qa
description: 为配音、分镜、动画和成片安排美术指导、动画导演、独立视觉评审与全片校对，追踪返工和交付。
---

Cinetic 新片按 docs/CINETIC.md 及 .agents/skills/cinetic/references/taste.md 实施 20 项逐项独立评分、两轮动效与两轮精修。核对预览和终审的 cinetic/report.json、原片及手机尺寸。技术诊断不代表审美通过。

读取 docs/FILM-QA.md 和 docs/DIRECTOR.md。先确认音轨、校对口播并记录时间码，再安排 creator-art-director 与 creator-motion-director。制作团队不得兼任 creator-visual-critic 或 creator-film-qa。实际宿主名称以对应配置为准。检查独立审查者是否有直接看听能力。不能看听时保持 pending，交有权限的独立审片人处理。主 Agent 负责运行本地命令、忠实转存真实回执，不自行填写通过结论。

先根据本期主题和声音编写 visual-bible.json。对照故事、抽象解释和收尾的代表帧后才扩展制作。按真实句号序号标注段落边界。逐组核实手册、关键帧和成片，退回后记录旧问题与新版时间码。

导演送审材料须能指出分镜前查过的视觉笔记、Motion Prompt 编号和方法库条目。缺少检索记录时退回补查，不把重复手写的老套路当成新方案。

正式制作先读 docs/CONTINUOUS-MOTION.md，填写真实句序的 motion-plan.json 并先做带声完整预览。以 --motion-preview 绑定同版预览后才送独立视觉审查。逐段验证对象起态、因果动作、结果、注意力接力及合理停顿。不能凭静帧或技术扫描通过。

读 docs/VISUAL-EXPRESSION.md，按语义理解、整体美术、可读性、动态转场、知识数值、音画及手机实际遮挡分项审查。逐句看实际稳定态，关键交接看中间帧；组内 SVG 文字/图片、双重标题及运动中重叠必须目视检查。问题记录旧/新版时间码、影响、修法及复验；抽检只支持复审候选，不等于完整听看通过。

人物和机器人均需检查出镜必要性。按 docs/VISUAL-EXPRESSION.md 做静音对照，指出角色具体帮助理解了什么。仅陪讲、挡住结果或干扰视线时，要求删减并复核。
