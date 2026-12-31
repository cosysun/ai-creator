---
name: remotionui-animation
description: 根据科普知识点查找可复用 RemotionUI 组件，设计原创动画并绑定真实配音，检验知识是否讲清。
---
先读 docs/KNOWLEDGE-ANIMATION.md、docs/FILM-QA.md。确认稿与实际录音，逐句核对。为关键知识点填 knowledge-plan.json，先确定观众应看到的变化与因果。先询问本地 RemotionUI MCP 的搜索和详情工具；若没有 MCP，运行固定版本的本地 CLI。评估组件的源码、依赖、准确性、中文、小屏和本期视觉手册。复用局部组件，不照搬完整模板；无合适组件时自己设计。安装前审阅详情，安装后检查变更和锁文件，保留许可证。使用 Remotion 帧号和 cue 时间轴驱动，避免浏览器计时器与 CSS 动画。独立评审先静音看演示并回答知识问题，再听看全片。真实证据未齐时只交候选。

正式制作先读 docs/CONTINUOUS-MOTION.md，填写真实句序的 motion-plan.json 并先做带声完整预览。以 --motion-preview 绑定同版预览后才送独立视觉审查。逐段验证对象起态、因果动作、结果、注意力接力及合理停顿。不能凭静帧或技术扫描通过。

读 docs/VISUAL-EXPRESSION.md：先从知识点选择解释动作，不从组件目录倒推版式。确保状态变化、比例数据、必要标签及假设可读；真实关键转场取中间帧检查叠压，静音复述知识并复算数字。可不用 RemotionUI，不照搬素材模板。
