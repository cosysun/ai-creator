# AI Creator 试片指南

> v0.17 新动画从 [Cinetic 制作与审片](CINETIC.md) 开始。本文的原有渲染命令供旧工程复现。录音、知识核查、独立评审与授权要求继续适用。


正式制作走 [v0.13 连续视觉叙事](CONTINUOUS-MOTION.md)，下述无口播样片仅供探索不同创意。

## 先看 15 秒

在项目根目录用 Codex 或 OpenCode 打开工程。没选方向时可以直接说下面这段话。

> 讲 Agent Skills，拿每周做 PPT 总要反复交代格式举例。给我三个 15 秒开头，各写一份独立动画。先做无口播试片，画面讲例子，旁白给判断。先别配音和正式导出。

试片阶段无需 API 密钥、录音或语音模型。已有本期方向时可直接进入制作。选中创意、确认口播稿、允许合成语音和正式导出是四个独立决定。

### 重现本次三个样例

需要 Python 3.10+、Node 20+、有简体中文字形的字体与 FFmpeg。优先用带 librsvg 和 libx264 的 FFmpeg。若没有 librsvg，先执行 `npm --prefix motion ci`，程序会走 Remotion 的全屏画面入口。先在项目 Python 环境中安装 numpy 用于示例配乐。省略配乐命令及 `--score` 参数可以做静音试片。

```bash
mkdir -p inbox/private/skills-study
python3 scripts/creative.py examples/skills/pitches.json
for name in intern compare manual
do
  python3 examples/skills/score.py "$name" "inbox/private/skills-study/$name.wav"
  python3 scripts/director.py --stage "examples/skills/$name.mjs" \
    --score "inbox/private/skills-study/$name.wav" --out "inbox/private/skills-study/$name-v1"
done
```

每个输出目录下打开 `film.mp4`。同时保存 `captions.srt` 与 `timeline.json`。再做一版时更换输出目录名，工具不会覆盖旧剪辑。示例为情景模拟，数字、虚构角色和对比结果不能当作产品实测。

| 样例 | 关掉声音后要看懂什么 | 审片时检查 |
|---|---|---|
| intern | 机器人把周报做成喜报，翻手册后统一格式 | 喜报出现时是否立刻看出冲突 |
| compare | 两页的标题、图表和配色不一致 | 叠加时能否定位偏移，最后两页除了内容还有哪些变化 |
| manual | 数字会过期，挑重点和画趋势的做法可以留用 | 去掉旁白后，能否说出手册里有哪两条操作 |

## 一期新内容怎么做

1. 由当前对话里的 Agent 读取本期讨论、证据和作者判断，先写主张与反例。举例时明确区分真实演示和假设。纯脚本命令在本地执行，不会独立调用大模型。写分镜前先查视觉笔记、Motion Prompt 编号和方法库，见 [视觉参考](VISUAL-LIBRARY.md) 与 [三源混剪](LONG-FORM-HYBRID.md)。
2. 创建 `episodes/<id>/pitches.json`。结构见 [样例](../examples/skills/pitches.json)。开场、画面主角、转折和收尾至少有两个维度不同。每个镜头分别写要看见的动作和要听到的判断。换颜色、换字体不算新方案。
3. 运行 `python3 scripts/creative.py episodes/<id>/pitches.json --skip <id>`。它会比较三个方向和最近修改的十份已选方案，提示相似字段、连续三次同布局、画面描述照抄口播。文字相似度是启发式检查，最后仍需人工看画面。没有历史时只比本次方案。
4. 用户要求直接试做就渲染三条开头。用户仅要求选题或讨论时先交提案。明确选择后把选中的单个 JSON 对象保存为本期 `direction.json`，旧版先归档。暂未选择的试片不进历史。
5. 为选定的创意写本期独立场景。无口播试片限 60 秒。长片可以先把开头的关键动作做出来。看首帧、反转前后和尾帧，遮住字幕复述一次，查是否有空白、裁切、重字和误导性数字。只在视觉的确有助于理解时保留它。
6. 把实际要念的中文单独写入 `script.md`，保留句末标点，按 [制作指南](STUDIOS.md) 先录本人整条口播。仅在用户明确授权时改用 MiniMax 本人克隆。正式剪辑按真实音轨校时，不沿用示例的配乐或假定时长。

## 场景接口

新画面可写成 `episodes/<id>/scenes/opening.mjs`，共用绘图函数可以放在同目录。自定义场景是本地可执行代码，运行前检查文件及依赖。不要运行网上下载的未知代码。普通分镜 JSON 不会触发代码执行。

```js
export const lines = ['这周的数据变了。', '做周报的步骤还能接着用。'];
export const beats = [0, 2.1];
export const duration = 5;
export function draw(t, {index, progress}) {
  const height = 120 + 320 * Math.min(1, t / 2.1);
  return `<rect width="720" height="1280" fill="#152033"/>
    <rect x="190" y="440" width="135" height="360" fill="#8dafef"/>
    <rect x="365" y="${800-height}" width="135" height="${height}" fill="#ffbf55"/>`;
}
```

- 返回 720 × 1280 逻辑画布内的 SVG 内容，尽量在 y=1030 以上放主要信息。字幕和配音标注由公共运行器绘制。复用 [绘图工具](../examples/skills/ink.mjs) 或自写几何动画。不要依赖外部请求、随机数和系统时间。
- `lines` 与 `script.md` 经 `narration.script_lines` 拆句后的文字逐句一致。`beats` 用秒，首项为零，逐项递增，每句对应一个起点。`duration` 覆盖尾句。场景可以跨越多句，一个句子里也可以安排多个动作。
- `t` 是经口播校准的动画时间。相邻语句的实际起点映射到原始节拍，首句前保留开场画面，尾句延续至音轨结束。第二个参数还包含 `frame`、`fps`、`index`、`progress`、`cues`。若需保持某个动作的物理速度，按真实帧号计算。
- 每帧 SVG 临时写在项目内，渲染完成后清理。长片先评估磁盘空间。音乐示例只用于 15 秒试片。

已有工程 `weekly-report` 和口播音轨 `take-one` 时，用下面的命令预览。

```bash
python3 scripts/studio.py render weekly-report take-one cut-v1 \
  --stage episodes/weekly-report/scenes/opening.mjs
```

核对 `episodes/weekly-report/exports/cut-v1/film.mp4`。确认稿件、复核字幕且用户要求正式成片后，换输出名并按 [视觉与终审](FILM-QA.md) 送审。已有独立分镜仍能用 `--board`。全为默认逐句卡片的分镜仅用于校时。运行 `python3 -m unittest discover -s tests` 检查回归。

## 正式动画的视觉表达
按 [视觉表达 SOP](VISUAL-EXPRESSION.md) 先确认真实口播及校时，选择最难讲清且画面机制差异最大的一组场景先做带声试演。按语义选构图与动作，在统一美术系统内变化，不设置固定跨期视觉模板。上文无口播试片仍仅供创意探索。
