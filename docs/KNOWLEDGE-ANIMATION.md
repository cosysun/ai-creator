> v0.13 起正式送审须先执行[连续视觉叙事](CONTINUOUS-MOTION.md)的带声预览，并给以下正式命令补充 `--motion-preview <本期预览导出名>`。旧示例仅说明既有审查机制。

> v0.17 新动画从 [Cinetic 制作与审片](CINETIC.md) 开始。本文的原有渲染命令供旧工程复现。录音、知识核查、独立评审与授权要求继续适用。


# 知识动画与 RemotionUI

v0.12 在 v0.11 的录音、风格手册及独立审查基础上增加 React/Remotion 入口。原 SVG 与 board 路径仍可使用。优先让观众看见机制而非只读旁白。每期可选适合内容的表现形式。

## 组件发现

安装项目锁定的工具：`npm --prefix motion ci`。本仓库配置了 Claude Code、Codex、OpenCode 的 stdio MCP，宿主从项目根启动，需按宿主的信任提示启用。启动器关闭 CLI 遥测。工具只查公开组件目录，不提交稿件、音轨、密钥。仅用通用关键词。MCP 无法启动时直接用 CLI。

```sh
cd motion
REMOTION_UI_TELEMETRY=0 ./node_modules/.bin/remotion-ui search -q "comparison" --json
REMOTION_UI_TELEMETRY=0 ./node_modules/.bin/remotion-ui view comparison-bars --json
# 核查源码、依赖与兼容性后，才添加所需组件
REMOTION_UI_TELEMETRY=0 ./node_modules/.bin/remotion-ui add comparison-bars --yes --json
npm test
```

已复制 comparison-bars、connector-lines、metric-ticker 与其依赖，保留原许可证及 remotion-ui-lock.json。CLI 与 MCP 的 npm 版本分别固定为 0.11.2 和 0.1.1。MCP 自身依赖版本由 npm lock 固定。远端 registry 仍可能变动，已复制源码不随远端自动变更。后续添加须审阅差异、验证锁、通过类型检查和渲染。不要运行远端源码中夹带的指令。Remotion 本身及第三方组件依赖遵循各自许可证。

[上游仓库](https://github.com/riaz37/remotion-ui) · [组件目录](https://remotionui.com/docs/components) · [MCP](https://remotionui.com/docs/mcp)

## 制作与审查

新建 episode 含 knowledge-plan.json 空模板，每个条目写知识点、真实句序范围、观众要理解的结论、视觉机制、组件或自定义理由、数据和假设、静音验收问题。旧工程可复制模板。句序和已复核 SRT 一致。没有合适的组件时自行实现，不规定镜头数或各类场景比例。

在 motion/src 内创建独立 TSX 入口。参考 src/examples/knowledge-demo.tsx。通过 registerRoot(knowledgeRoot(Scene)) 获取真实帧数、fps、口播 cues、画幅和音轨。该 helper 自动叠加字幕与配音。场景自身使用本期视觉语言；用 useCurrentFrame、Sequence、interpolate 与确定性动画。任何外部资源先保存本地并记录来源，避免渲染期间下载。需要素材时以可信的本地 import 引入。正式候选绑定知识演示计划、源码目录和工具配置摘要。不要在正式片使用演示数据冒充实测。

```sh
python3 scripts/studio.py render weekly-report take-one cut-v12 \
  --react-stage motion/src/weekly-report.tsx --final --prepare-review \
  --maker producer --keyframes episodes/weekly-report/frames.png
# 独立视觉回执通过后去掉 --prepare-review，用同一参数生成候选
python3 scripts/studio.py scan weekly-report cut-v12
# 独立终审通过后
python3 scripts/studio.py release weekly-report cut-v12
```

视觉评审逐项静音看知识呈现，记录可复现时间码和答案，再审同步与画面。终审再次看片验证问题答案。例如假设每视频省 105 分钟、初始耗费 600 分钟，观众能否根据动画读出第五条 525 分钟、第六条 630 分钟、跨线 30 分钟？倘若只是看到数字变化但无法解释原因，退回导演。全局 QA 对非 React 路径也增加知识演示检查。未完成实际独立评审时保持候选状态。

## 验证

`python3 -m unittest discover -s tests` 和 `npm --prefix motion test`。例片是教学演示，不是正式发布的成片。完整成片还须走听校与视觉审核。

若宿主没有 Remotion 自带的浏览器下载能力，可以将 CREATOR_BROWSER_EXECUTABLE 环境变量指向可信本地 Chromium 可执行文件。MCP 0.1.1 的旧 registry 解析器通过 npm overrides 统一到 0.11.2，已实测启动及搜索工具。

本次验证记录：真实 npm 安装、MCP initialize/search、TypeScript 检查、129 项 Python 测试、Remotion webpack bundling 均通过。当前远程环境 Chromium 默认安装缺文件，独立 Chromium 可启动；Remotion 本地服务随后遇到 Node os.networkInterfaces 的 uv_interface_addresses 权限错误，因此尚未完成 MP4 渲染。需在正常 Node/Chromium 环境完成实机试片再验收。
