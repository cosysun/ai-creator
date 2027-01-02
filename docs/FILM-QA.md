> v0.13 起正式送审须先执行[连续视觉叙事](CONTINUOUS-MOTION.md)的带声预览，并给以下正式命令补充 `--motion-preview <本期预览导出名>`。旧示例仅说明既有审查机制。

> v0.17 新动画从 [Cinetic 制作与审片](CINETIC.md) 开始。本文的原有渲染命令供旧工程复现。录音、知识核查、独立评审与授权要求继续适用。


# 从声音到交付

制作人先确认稿件和实际录音或授权配音。逐句听校，记下错读、重音、停顿和修改时间码，声音变化后重做校时。导演按内容决定哪些地方要动、哪些地方给观众留阅读时间。无需固定版式、镜头数或切换频率。用户只要成片时，在制作端完成审查。分镜前须留下查库记录：视觉笔记检索词、Motion Prompt 编号、方法库条目和复盘状态。

| 分工 | 输入和交付 |
|---|---|
| 美术指导 creator-art-director | 从最难讲清的概念和真实手机画幅出发，交构图与材质方案、关键帧和小屏可读性说明。用实际平台界面核实遮挡。 |
| 动画导演 creator-motion-director | 将重音与可见动作对齐，交带时间码的动作说明与动态试片。每个动作要有解释目的。 |
| 独立视觉评审 creator-visual-critic | 先看样片再读制作意图，对照声音、关键帧和连续镜头，指出时间码、问题、观众损失、修改方案和复测方法。 |
| 独立成片校对 creator-film-qa | 观看完整候选片，逐句试听并复算图表，检查手机安全区、连续节奏及扫描疑点。按各自音轨独立验收。 |

例如讲回本，若观众看不到第六条如何跨过十小时，换颜色无法解决问题。让累计时间跨线，数字停留到观众能读完。相反，观众正读计算过程时，静止可以保留。

## 本地操作

制作人使用真实身份标识。先按导演指南生成预览，准备与当前场景对应的关键帧拼图、试听记录和动作说明。示例在项目根目录运行，替换本期 ID、素材和身份。有校时问题时两次命令都附同一份已复核的 --srt。也可以把 --stage 换为 --board。仅执行可信场景代码。

```bash
render_review_cut() {
  python3 scripts/studio.py render weekly-report take-one cut-v2 \
    --stage episodes/weekly-report/scenes/opening.mjs \
    --maker producer-one --keyframes episodes/weekly-report/frames.png --final "$@"
}
render_review_cut --prepare-review
# 独立视觉评审完成后
render_review_cut
python3 scripts/studio.py scan weekly-report cut-v2
# 终审通过后
python3 scripts/studio.py release weekly-report cut-v2
```

命令由制作端执行。首步生成 exports/cut-v2-visual.json。视觉通过后才能生成高清候选片 film.mp4，此时 final 为 false。scan 对实际文件解码，生成同目录 scan.json 和 film-review.json。release 校验当前稿、媒体、字幕和回执后原样复制为 approved.mp4，不重新编码，不发布。旧片仅可执行 python3 scripts/film_qa.py 路径.mp4 诊断，不能据此认定通过。

## 回执及返工

保留 subject 和 fingerprint。独立审查者返回 reviewer（真实身份）、run_ref（独立任务或人工签审记录引用）、verdict（pending、revise 或 pass）、issues（未结项数组）和 evidence（按原键逐项填写具体观察与时间码）。扫描标出的每个起点都要有处置理由。首次审查的返工复核项写明初审范围。没有影音访问能力、未完整看听或证据不足时保留 pending。制作端只原样记录回执，身份真实性由宿主核对，本地 JSON 无防伪能力。

发现问题时记录稳定编号、时间段、影响、责任人、动作和复测标准。保留旧目录与退回回执，声音错误回到配音，表达或构图问题回到导演，合成问题回到制作。换新输出名重新送审，在返工复核中逐条引用旧编号和验证结果。未解决的问题保留在 issues。不得删旧记录或复用另一版签审。审查者不得参与制作，两次评审使用不同身份及任务记录。

## 开源组件选择

直接使用项目已有的 FFmpeg 和 ffprobe。扫描采用 [blackdetect](https://github.com/FFmpeg/FFmpeg/blob/master/libavfilter/vf_blackdetect.c)（0.4 秒）、[freezedetect](https://github.com/FFmpeg/FFmpeg/blob/master/libavfilter/vf_freezedetect.c)（3 秒、−50 dB）和 [silencedetect](https://github.com/FFmpeg/FFmpeg/blob/master/libavfilter/af_silencedetect.c)（1.5 秒、−45 dB）。这些是发现疑点的阈值。刻意停顿可以保留，细小运动也可能掩盖重复画面。保留现有 [Remotion](https://github.com/remotion-dev/remotion) 渲染。[PySceneDetect](https://github.com/Breakthrough/PySceneDetect) 可用于无分镜素材的切镜分析，[Subtitle Edit](https://github.com/SubtitleEdit/subtitleedit) 可辅助人工修订，两者均未引入依赖。

## v0.11 每期视觉风格手册

1. 校音后、制作前，由美术指导填写本期 visual-bible.json。新建工程自带空模板。旧工程从 templates/episode/visual-bible.json 复制到本期根目录，保留已有文件。参考画面填可查看的本地素材路径或样张编号，审查者需实际打开。不要把某一集的配色、镜头数或版式设为全局规则。
2. 先做跨度最大的代表帧并排冷看。比如从夜间剪辑台切到工时计算，保留纸张颗粒、侧光与印刷线条，让真实刻度出现在工作台上的时间尺。刻度与数值由代码精确绘制。允许改变景别、运动和构图。若只能靠相同底色和标题认出同一集，退回调整再扩展。叙事需要的刻意反差须在手册中写明动机与回归方式。
3. 段落按实际表现形式填写，连续覆盖口播。每项包含场景、截至句、如何延续风格。截至句为校时字幕从 1 开始的序号，含该句。下一项从其后一句开始。例如前两句剪辑台、第三至五句时间尺，分别填 2 和 5。独立评审须将段落与完整分镜对读，不能把不同视觉方式合并成一段规避复核。制作阶段先逐项核对关键帧，手册随视觉回执绑定。
4. scan 从编码后的视频生成 style-000.png（首尾句中点）、style-001.png 起的相邻段落对照图（上一段末句及下一段首句中点）。scan.json 记录秒数。终审逐组记录时间码、保持或改变的具体元素、影响及结论。中点可能漏掉句内切换，须回看连续视频。相同套话、漏项、替换对照图或修改手册均无法原样放行。
5. 发现断裂应退回美术指导或动画导演。复核引用旧问题编号、旧版和新版的时间码及改动证据，保留旧目录。修改手册后换输出名重新送审。v0.10 候选不自动升级。工具验证结构与版本，审美判断和证据真实性由独立评审负责。

## v0.14.1 动态视觉复核
参见 [AI 科普视觉表达 SOP](VISUAL-EXPRESSION.md)。独立视觉评审看逐句稳定态和高风险转场中间帧，特别检查淡化中的双标题、组内 SVG、移动或缩放造成的遮挡。静音复述和数字复算须结合实际帧，而非制作说明。返工逐项对照旧/新时间码；未解决阻断项不得进入终审。抽检和技术扫描不能代替正常速度完整看听及真实平台遮挡核验，能力缺失时保持 pending。
