# v0.23 三源混剪：16:9 深度长视频与 3:4 知识短视频

v0.19 的暖纸卡片、v0.20 的实操录屏、v0.22 的镜头笔记继续可用。本版补上第三源 Stock B-roll，并要求导演在写分镜前先查库，避免通篇「暗底实拍 + 居中卡片」。

## 先查库，再写分镜

新片在写 BEATS / motion-plan 之前必须检索：

```bash
python3 scripts/visual.py examples/v023/study.json --query 推近
python3 scripts/content.py creative-find --problem visual --query "对照"
# 子模块已初始化时：
node external/motion-prompt/skills/motion-prompt/scripts/motion-prompt.mjs search "dolly in"
```

分镜计划记录 `library.visual_query`、实际采用的 Motion Prompt 编号、creative-research 方法编号和复盘状态（候选 / 试用 / 弃用 / pending）。查过但决定不用，也要写下检索词和弃用理由。私有笔记放在本地 `knowledge/visual`，不提交公开仓库。

当前公开库容量（便于判断要不要先补记录，而不是空手重写老套路）：

| 库 | 公开内容 |
| --- | --- |
| 视觉分镜笔记 | `examples/v022/study.json` 1 条；`examples/v023/study.json` 4 条候选练习 |
| Motion Prompt | 固定子模块 11 组共 264 项，含推镜头 `#027`、交叉溶解 `#044`、固定镜头 `#175`、穿越 `#176` |
| Creative Research 方法 | 内置 2 条：`controlled-context-contrast`、`start-from-diagnostic-gap` |
| 写作方法 | `knowledge/writing-methods.json` 7 条 |

这些编号来自已固定的 Motion Prompt 目录，练习卡是原创分镜关系，不是对外部成片的逐镜复述。方法库仍然偏少，缺的是可核查的新作品观察，不能靠虚构条目充数。

## 四类可组合镜头

实现位于 `motion/src/v023/`，校验见 `scripts/production/hybrid.py`。样例：`examples/v023/hybrid-16x9.json`、`hybrid-3x4.json`。

| 种类 | 画面 | 约束 |
| --- | --- | --- |
| `stock-hud` | B-roll 氛围底 + 克制毛玻璃 HUD | HUD 落在 v0.19 舞台安全区内，不透明度 ≤ 0.45 |
| `product-focus` | v0.20 Playwright / VHS / 本地录屏 + 局部推近高亮 | `source` 必填，焦点用万分比 crop |
| `data-causal` | 全屏高对比数据或架构因果 | 指定 v0.19 组件，如 `scale-bar-chart`、`node-topology`；也可接入 v0.22 `MotionStudy` |
| `breath` | 无大字纯实拍 | 2–4 秒，给情绪和阅读留白 |

相邻两镜不要重复同一模板。3:4 继续使用编辑台舞台 `y=360–1120`；16:9 舞台 `y=100–820`。字幕仍走 Plan-1，不把关键词做成大标题盖住证据。

## 转场与配乐

长视频转场预设：`light-sweep` 光效扫掠、`push-through` 推近穿越、`cross-dissolve` 交叉叠化。短促信息交接仍可用硬切。

程序化配乐保留原来的 118 BPM 脉冲，供短样和旧工程使用。长片改用分段能量曲线：

```python
from production.audio import make_segmented_bgm, master
bed, spans = make_segmented_bgm(duration_s)
master(speech, dest, events=word_events, score="acts")
```

默认三幕：开场悬念 / 较强节奏 → 中段冷静拆解 → 结尾上扬收束。基频放在约 110 Hz 以上，并限制在手机外放较清楚的 100 Hz–10 kHz。词级 SFX 仍按原 `lead_s` 卡点，默认提前 0.24 秒。

## 预览

```bash
python3 scripts/broll.py prepare --query "server room" --aspect 16:9 --mock /tmp/server.mp4
cd motion
npx --no-install remotion render src/v023/preview.tsx HybridPreview16x9 /tmp/hybrid-preview.mp4
```

无实拍文件时预览用色底占位，只检查构图和转场，不代表成片。正式制作把标准化后的 B-roll 与 v0.20 录屏放进私有 public 目录，按真实口播校时。独立看听和终审门禁不变。

## 正式混剪画面校验与渲染

```bash
python3 scripts/hybrid_render.py plan.json --study ../content/knowledge/visual/study.json \
  --methods ../content/knowledge/creative-research --public ../content/public --out /tmp/picture.mp4
```

省略 `--out` 只校验。成片画面统一走此入口，直接运行 Remotion 预览会跳过文件检查。此步骤只输出画面，音轨单独合成。两个示例计划只供预览，含演示数据，不能直接交付。

- 按空格分开多个检索词，逐词重跑 visual.py 同款检索，取并集。每镜记录命中的 study_id 和该条目中的 motion_id，编号集合须与 library.motion_prompt_ids 一致。方法用引擎方法 JSON 的 id 或指定目录下 Markdown 的文件名去掉扩展名。自动校验只验证可追溯性，适用性、画面落实和重复感由审片人确认。
- 数据镜 evidence 必须包含 source。柱图需 unit 和 bars（label、非负 value），关系图需 nodes 和 edges（起点、终点名称对）。正式计划须用经核实的数据替换示例，不能直接去掉 demo 标记。
- 素材路径相对 public。实拍及呼吸镜保留新版 broll.py prepare 输出的同名 .mp4.json，旧缓存请重新生成。焦点坐标基于裁切后的画幅。交叉叠化在下一镜前 400 ms 淡出上一镜末帧，不重复播放或缩短时间轴。
