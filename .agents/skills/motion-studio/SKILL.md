---
name: motion-studio
description: 为每期设计独立的视觉叙事，以校时录音驱动 Cinetic Studio 导演、动画渲染和竖屏审片、字幕及用户确认的正式片。与 Oil Studio 的手工操作分开。
---

新片默认执行 docs/CINETIC.md 与 .agents/skills/cinetic-studio/SKILL.md，先取真实音轨，按需选 Python、Canvas 或 cinetic 的 Remotion 套件。用 studio.py cinetic、paint 及 render --cinetic 交接。后面的 director.py、--board、--stage 等路径仅供旧工程或明确指定的任务。中文竖屏知识口播按 docs/CINETIC.md 的 `vertical-explainer-zh`：主画面 `y=240–1560`，字幕 `y=1645–1745`，无边框字幕，每条最多强调 1 个关键词。

# 分镜与审片

1. 读 docs/DIRECTOR.md、docs/STUDIOS.md 和本期讨论。先写观众能看到的动作和对应旁白。新题未定方向时，提出叙事和画面机制不同的三个方案，用 creative.py 检查重复。用户已指定方向可跳过提案。
1a. 写分镜前先查库：`python3 scripts/visual.py <本期或 examples 的 study.json> --query <关键词>`，检索 Motion Prompt 编号，并运行 `python3 scripts/content.py creative-find --problem visual`。在 BEATS 或 hybrid 计划里记录采用的编号、检索词和复盘状态。16:9 / 3:4 混剪读 docs/LONG-FORM-HYBRID.md，Stock 素材读 docs/BROLL.md。 新片未指定画风时，主 Agent 按 docs/ART-DIRECTION.md 读取最近三期选样和已确认偏好，生成同一场景的三张原创关键帧。展示实图，创作者选定后再写入本期视觉手册并扩展制作。 需要聚焦、转场或证据交接时，按 docs/SHOTCRAFT.md 检索具体镜头，沿用口播时基，将实际变体和验收动作写入视觉手册。
2. 把每期场景写在本期 scenes/。不要只改案例配色和文字。需要无口播试片时用 director.py，试听用的音乐与口播分开。检查首帧、转折和尾帧。默认 board.json 只供校时。
3. 选定方向后再读取录音目录下的 alignment.json，核对批准状态、分句、停顿和字幕，studio.py render --stage 将动画跟随口播。现有手工分镜可继续指定 --board。保留旧试片。
4. 用户认可稿件且明确要求导出正式片时才加 --final。待复核的识别问题先逐条核对。没有确认不得填写虚假批准。交付 film.mp4、captions.srt 和 timeline.json，并标明是真实演示还是情景模拟。不要自动发布或代操作 Oil Studio。

正式制作先读 docs/CONTINUOUS-MOTION.md，填写真实句序的 motion-plan.json 并先做带声完整预览。以 --motion-preview 绑定同版预览后才送独立视觉审查。逐段验证对象起态、因果动作、结果、注意力接力及合理停顿。不能凭静帧或技术扫描通过。

v0.14 新场景生产优先读 docs/SCENE-PRODUCTION.md：按真实 cue 写语义分镜，建立独立可调场景、资产与带声预演；先局部验证并用布局诊断定位，随后走已有正式门禁。

v0.19 多画幅互动组件、BrandKit 与预渲染质检见 docs/COMPONENTS-V019.md。竖屏若走 v0.19 引擎，使用 y=220–1380 舞台和 y=1430–1510 字幕；继续 Cinetic 旧预设时仍用 docs/CINETIC.md 的 `vertical-explainer-zh`。

按 docs/VISUAL-EXPRESSION.md 实施视觉表达 SOP。先确认真实音轨，再按理解任务设计画面；以本期差异最大的带声场景验证材质、主体和动作。避免无意义常驻栏、重复字幕或无关素材。局部场景原音轨预演、逐帧外层几何诊断、实际转场中间帧和新版复验结合。组装沿用连续原声，最终门禁不变。

分镜阶段逐段执行 docs/VISUAL-EXPRESSION.md 的角色出镜判断，在现有构图说明中记下取舍。若采用角色，明确其动作提供的信息和退场时机。
