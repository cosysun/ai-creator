# v0.14 场景生产体系（预览）

> v0.17 新动画从 [Cinetic 制作与审片](CINETIC.md) 开始。本文的原有渲染命令供旧工程复现。录音、知识核查、独立评审与授权要求继续适用。

目标是使动画的构图和执行可分别修改、局部复核；连续视觉叙事、真实口播先行、独立终审仍按 v0.13。不是固定三层画面、固定色板或逐句卡片。

## 制作约定
1. 已确认口播与已校对音轨为准。按语义节拍记录真实句序，写可见知识、对象初态、因果、结果、注意力交接及静音问题。保留本期原稿及原声。
2. 设计本期 visual-bible，颜色按功能、字体、笔触、对齐、留白和平台安全区。布局由内容决定；标题仅在必要时显示，字幕不再被全局页脚模板强制覆盖。先选最不相似的两个场景验证视觉系统及动作。
3. 资产独立管理：每个场景列明角色、任务、实物、技术结构、图表、文字等必要素材及来源/许可；代码几何或原创素材均可，数据与标签留作程序可编辑。无关素材不进入。
4. 独立场景在 Remotion 中实现：使用 src/production/scene.tsx 的 LayeredScene 和 boxSchema 等。每个语义元素有稳定 id、用途、位置、大小、scale/rotation；可以将图文的有意组合放在同一组。颜色/字体使用 design props（默认值只是可编辑的候选示例）。在 Composition 设置 schema 和 defaultProps 后，可在 Studio Props 调节属性，把验证后的参数保存到 scenes.json，而不是把默认值当最终配置。
5. 预览工具 preview-scenes.cjs 将每个场景按 sourceStart/sourceEnd 原音轨帧裁切，保留当前输入参数和逐帧日志。每个场景独立渲染；发现问题只改该场景后新目录重跑。图表和数字须按实际 cue 揭示。全片组装可用 src/production/sequence.tsx 的 SceneSequence 校验连续帧窗；正式 Knowledge 入口仍需通过 studio.py --react-stage 和 --motion-preview 的已有门禁。本版没有迁移正式渲染/终审流程，不得用场景报告放行成片。
6. 自动诊断：auditLayout 检查可见对象的旋转/缩放后包围盒、指定安全区及互相重叠；显式有意重叠必须注明两端 ID 和原因。实际浏览器检查 DOM 容器 scrollWidth/Height；缺帧或警告均不得视为通过。分组内部的 SVG、遮罩、细线及透明区域不能被包围盒诊断准确覆盖，实际手机安全区需另核验。不能自动证明审美、语义或声音正确。抽帧与人工观看仍要复测，完整带声原速审查未完成保持候选。

## 可复用接口
- src/production/layout.cjs: 独立几何/时间验证，Node 单元测试可离线运行。
- src/production/scene.tsx: 参数 schema、共享画布、按需分层、caption 组件、实际溢出提示。场景内部自由构造 React/SVG/适合的 RemotionUI 组件。
- src/production/sequence.tsx: 校验全片帧段连续、局部场景 frame 隔离。
- src/examples/scene-production.tsx: 通用调参示例，与真实作品无关。

在 motion 目录启动示例（首次环境需 npm ci）：
```bash
npx remotion studio src/examples/scene-production.tsx
npx tsc --noEmit -p tsconfig.production.json
node --test tests/*.test.cjs
```

每期 scenes.json 是数组，每项包含 id（对应 Composition）、first/last（可选句序审计）、sourceStart、sourceEnd（30fps 原声的帧边界，后者不含）、props（frames、cues：局部帧 at/end, text；design、layout、debug 等由场景 schema 定义）。目前预演 CLI 固定 30fps，其他帧率仍用原工具或扩展 CLI；不要猜时长。参数文件、音轨和入口有摘要，调整后用新目录生成。入口摘要不包括传递依赖；不得将它当作正式工程完整指纹。
```bash
node motion/preview-scenes.cjs motion/src/episodes/<entry>.tsx episodes/<id>/scenes.json episodes/<id>/recordings/<take>/audio.wav episodes/<id>/exports/scene-preview
```

此工具只生成审片候选、留存输入参数与布局报告，绝不生成 approved.mp4。两个场景不连续时分别播放，不伪造成完整口播。

方法参考：[MoSidd: I Made Vox-Style Motion Graphics Using Only Claude Code & Remotion](https://www.youtube.com/watch?v=7wuYBfE131U)（1:30–2:25 分镜素材表、3:20–7:03 分层场景、8:00–9:52 可调参数、11:01 后声音校时）。依据 2026-12-27 实际核对的公开转录及章节，未完整观看或复刻。保留本项目先录音再制作正式画面的顺序；不采用对方专属风格、角色或素材。

## 实作后的视觉质量要求（v0.14.1）
按 [视觉表达 SOP](VISUAL-EXPRESSION.md) 执行实际帧审查。外层包围盒与 DOM 溢出无法证明 SVG 组内的标题、图表、图片、过渡中透明层无碰撞；需独立看稳定态及交接中间帧，出现碰撞则局部返工、保留旧版并核查新时间码。按实际音轨帧覆盖组装，最终成片使用连续同一原声而非拼接各场景带声文件。保持内容决定构图，正式门禁不变。
