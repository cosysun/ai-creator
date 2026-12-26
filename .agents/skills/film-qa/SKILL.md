---
name: film-qa
description: 为配音、分镜、动画和成片安排美术指导、动画导演、独立视觉评审与全片校对，追踪返工和交付。
---
读取 docs/FILM-QA.md 和 docs/DIRECTOR.md。先确认音轨、校对口播并记录时间码，再安排 creator-art-director 与 creator-motion-director。制作团队不得兼任 creator-visual-critic 或 creator-film-qa。实际宿主名称以对应配置为准。检查独立审查者是否有直接看听能力。不能看听时保持 pending，交有权限的独立审片人处理。主 Agent 负责运行本地命令、忠实转存真实回执，不自行填写通过结论。

先根据本期主题和声音编写 visual-bible.json。对照故事、抽象解释和收尾的代表帧后才扩展制作。按真实句号序号标注段落边界。逐组核实手册、关键帧和成片，退回后记录旧问题与新版时间码。

正式制作先读 docs/CONTINUOUS-MOTION.md，填写真实句序的 motion-plan.json 并先做带声完整预览。以 --motion-preview 绑定同版预览后才送独立视觉审查。逐段验证对象起态、因果动作、结果、注意力接力及合理停顿。不能凭静帧或技术扫描通过。
