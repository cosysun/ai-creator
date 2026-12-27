# v0.13 连续视觉叙事（2026-12-26）

目标：动画演出知识如何发生，而非把文字和结论轮流装进模板；以真实口播为时基。无需让创作者增加机械审批。分镜和执行都在已有导演/质检职责中完成。

## 从设计到成片
1. 已确认稿和真实录音（或明确授权的配音）先听校；按实际 SRT 分句，不改人声迁就画面。静态视觉语言与动态语言分别验证；沿用已获认可的样本，新的高风险运动先取核心语义试演，不用简单标题动画代替。
2. 美术指导参考视觉手册。导演用 `motion-plan.json` 划分语义大段，每段有看点（会发生的事）、旁白之外的可见信息、主对象初态、因果动作、结果与接棒对象、观察尺度、阅读停顿、参考与借鉴边界。按口播句序连续覆盖；工具根据真实 cues 派生起止帧，不能手猜秒数或强制统一镜头长度。参考使用已访问作品的版本/区间和借鉴机制；未访问说明，不照抄构图及资产。
3. 在同一视觉世界内保留主对象身份。接触后才发生反应，任务转交要看见来源和接收方，状态改变要能追踪原因、过程、结果。画面可以静止以阅读或展示真实证据，不用漂浮、光标、轻缩放掩盖没有语义变化。相机跟随注意力，读字时停稳。不设统一场景数、色板、转场频率，不追求所有元素都动。
4. 先做高风险完整动作的带声预演；同类已有有效例子可沿用。分段按共享对象和前后接点协作；制作人负责统一组装。正式高清送审前生成一次同方案的完整带声低清预览（普通 `render` 输出）。先看真实运动再调曲线材质；独立视觉评审逐段观察，不另设用户审批表。
5. 独立终审必须正常速度连续看听实际高清文件。逐段回答可见因果是否成立，和画面增量是否兑现；静音复述关键知识。技术扫描仅定位，故意阅读停顿可合理保留。不能看听就 pending。返修保留旧版，用实际时间码记录问题并复测。期末把认可的动作、失败机制、修法及限制写入本期 review.md；未经用户确认不晋升为长期固定风格。

## 正式门禁与实际操作
旧项目从 `templates/episode/motion-plan.json` 复制模板；新建期自动包含。计划文件非空草稿不妨碍试渲染，但不允许未填完作为正式预审依据。以下例子以真实的已确认 take 为前提，替换工程名、素材及身份：

```bash
python3 scripts/studio.py render weekly-report take-one rough-v13 \
  --react-stage motion/src/weekly-report.tsx
python3 scripts/studio.py render weekly-report take-one cut-v13 \
  --react-stage motion/src/weekly-report.tsx --motion-preview rough-v13 \
  --final --maker producer --keyframes episodes/weekly-report/frames.png --prepare-review
# 独立评审完整带声预览，原样记录回执。通过后以相同参数去掉 --prepare-review。
python3 scripts/studio.py scan weekly-report cut-v13
# 独立终审通过后：
python3 scripts/studio.py release weekly-report cut-v13
```

SVG、React、board 三条正式路径统一要求此预览；旧候选不会自动通过新门禁。预览与当前方案、场景入口摘要／分镜、真实音轨摘要、校时句及帧数绑定，预览 MP4 和 SRT 的摘要写入回执。改方案、音频或可绑定的源码时重做预览，用新导出名。旧的 SVG 入口摘要只覆盖入口，不自动追踪外部 import；共享依赖一旦改变须重新准备预览。审查者仍需直接核实实际画面与声音，哈希只绑定文件，不证明审美质量或身份。

## 可复用程序
- 保留 RemotionUI；复杂技术可用 SVG/React 自由建模。
- 新增 `motion/src/vendor/table-video/`，两份经过源码阅读的 MIT 上游程序直接复用，原始 blob SHA 和许可见目录 README。用 `seg` 表达明确时窗；`drop` 和 `respond` 让反馈晚于接触；`cameraTiming` 控制画面观察；根据语义选取，不机械套用。数学函数以秒为单位，Remotion 用真实 frame/fps，不用系统时间；预设值只作起点。
- `scripts/motion_review.py` 中另写了低运动诊断：采样 4fps、主画面上方 75%、48×64 灰度比较，连续低运动约 2.5 秒时报告区间（也检测微小光标掩盖静态的情形）。它不是上游 stillness 的移植；可能漏掉切镜后的静态或小物体动作，彩色等亮度运动和字幕区变化也有局限；结果需原速审看，不强制拒绝全部静止。FFmpeg 现有冻结/黑帧/音频扫描保留。
- 不安装整个上游 Skill 或引入作者形象、素材、配乐。我们自己的流程与长期视觉方向继续独立。

参考：基于一只桌子的 [Table-VideoSOP](https://github.com/duoduoler-ops/Table-VideoSOP) 的制作经验改编，文档 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，有改动；MIT 代码原样保留许可证。查阅其 README、experience/视觉叙事与连续MG.md、docs/04_验收与返修.md（2026-12-26）；没有独立复现其整套外部制作工程。

## 本版验证与边界
- 131 项 Python 回归、TypeScript 类型检查与 3 项 Node 运动函数测试通过。回归覆盖缺计划、缺预览、计划变更、预览文件替换、阶段门禁及微小浮动不掩盖静止。
- 在受限运行环境使用已有独立 Chromium 与仅本次运行的 loopback 兼容设置，Remotion 实际渲染了 720×1280、24fps、约 14.29 秒的带声时间演示；抽样逐轮修正了标签碰撞与镜头裁切。旧完整片低运动诊断找到 36 个待观察区间，并非 36 项已确认错误。试演没有完成独立全速听看，未作为最终交付或创作者审美确认。
- 演示源码见 `motion/src/examples/continuous-time-demo.tsx`，其算账参数只是设定案例，不能替换其他题材的导演设计。当前全片质量仍需按新流程实作验证。

## 视觉表达补充
[视觉表达 SOP](VISUAL-EXPRESSION.md) 补充动态转场实际中间帧审查、SVG 组内碰撞、字幕意群、局部返工和连续音轨组装；用户对具体作品的审美认可不替代终审。
