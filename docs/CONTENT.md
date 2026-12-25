# AI Creator · 第一版口播稿

## 在对话里开始

打开项目后直接说你要讲什么、给谁讲。其他信息能从项目找到的就沿用。无需手工填写写作方案。已经有一期工程时，说明要继续哪一期即可。

> 给经常用 AI 写周报的人讲 Agent Skills，控制在一分钟。用一个能现场判断对错的例子。先找我的素材，参考同领域作品的讲法，内部比较两个开头。交一篇你最推荐的口播。不要替我编实测经历，先不做视频。

想保留个人感觉时，可以把自己会说的一两句话一并交给 Agent。想比较时再要求看备选。研究由当前对话 Agent 在可用工具和授权范围内完成。下面的命令只在本地处理文件，单独运行不会上网或调用写作模型。

**看看示例**　[完整推荐稿](../examples/writing/report.md) · [切入点与事实映射](../examples/writing/plan.json) · [研究笔记](../examples/writing/research.md)

示例让观众从一句标题里找出缺乏依据的六个字，再把判断过程变成可以重复使用的审稿步骤。另一条路线从同事交接入手，讨论什么值得留下。两种问题选一条即可。片尾的迁移题适合这期，不要求每次都照用。

## 首次试跑

Python 3.9+，仅用标准库。以下命令在 macOS、Linux 的项目根目录执行。只在新工程运行一次。相同 ID 已存在时停止，换一个示例 ID，避免覆盖现有资料。

```bash
set -e
id=writing-demo
p=episodes/$id
python3 scripts/creator.py new "$id" --title "周报里值得留下的审稿经验"
cp examples/writing/research.md "$p/research.md"
python3 scripts/content.py brief "$id" --query "周报 Agent Skills" > "$p/brief-01.json"
python3 scripts/content.py edit "$id" --plan examples/writing/plan.json --script examples/writing/report.md
python3 scripts/content.py edit "$id" --plan examples/writing/quality-plan.json --script examples/writing/report.md --require-quality --save-against "$p/brief-01.json"
python3 scripts/studio.py review "$id"
python3 scripts/creator.py status "$id"
```

应产生 `versions/ai-v001.md` 与对应版本的依据报告，审批状态仍为 `missing`。示例中的“广告投放见效”和“客服培训见效”会被提示检查因果关系。它们是特意保留的错例，需看上下文。模拟数据只演示审稿，没有做模型性能测试。

## Agent 的写作流程

### 取材

在写作前读 discussion.md、decisions.md、research.md、outline.md、knowledge/writing-style.md。事实核查与作者陈述保持分开。结合 [创作参考](../knowledge/writing-methods.json) 选择方法。参考其他作者时，先确认具体作品和可核对的片段。遇到拿不到的逐字稿，明确仅有章节或简介。把新观察写入 research.md，用 R 编号，与技术事实 F 编号分开。不要把私有资料拼进公开搜索词。

| 素材条件 | 可以采用的讲法 | 需要留意 |
|---|---|---|
| 有能展示的操作 | 借鉴秋芝2046，先演示动作，等观众产生疑问再引入术语 | 短视频通常只需要一个任务 |
| 新手卡在某一步 | 借鉴 PAPAYA 電腦教室，把容易做错的一个步骤讲透 | 只保留完成任务必需的功能 |
| 有本人做过的产品和改动 | 借鉴 Tina Huang，展示哪里不合用、怎么调整、什么值得复用 | 实测和拟议方案必须区分 |

完成资料核对后保存本期独立命名的 `brief` 简报。它提供最近十篇仍有有效确认的其他稿件首尾与叙事结构、最多三组参考方法、按标签命中的最多六条私人材料与当前稿件依赖版本。若需要完整前稿，在授权范围内按工程 ID 读原文件。检索按标题和 `--query` 里的标签文字匹配，标签“通用”跨选题出现。无匹配时不补造作者经历。

### 比较和写作

Agent 在本期目录写 `plan-01.json` 和 `draft-01.md`。沿用示例结构更容易核对。每个切入点的 `opening` 是开头原句，`question` 是观众会追问的问题，`detail` 是这期独有的具体细节。明确指定方向时使用一条并设 `"fixed": true`。`point` 写主张，`selected` 指向所选 ID，`why` 说明证据和取舍。

`evidence` 中的 `quote` 是口播中可定位的短句，`basis` 说明根据、限制或待核对问题。关键证据应写入本期已有的审批依赖文件。来源分四种。

| kind | 处理 |
|---|---|
| fact | `ref` 对应 research.md 中真实存在的 F01 等编号。核对出处能否支持结论 |
| personal | `ref` 对应 discussion.md 中本人提供的 D001 等记录。转述不能擅加测试次数、数据或感受 |
| hypothesis | 在正文或前文标明假设，备注交代哪些数据是模拟的 |
| opinion | 说明作者已表达的判断，或标为待试读的候选说法 |

先执行 `edit`，解决需要修改的提示。用 `--save-against` 加写作前的简报才更新正文和备注。新稿按版本号保存，原正文和备注留在同名目录。若资料已变化，先检查差异再合并。不要反复生成新简报绕过冲突。新稿不会自动获得旧稿的批准。每次改稿换文件名，保留上个版本。

### 研究与正文的边界

事实映射与核查工作日志留在 research.md、plan.evidence、script-notes.md；口播保留理解结论所需的事实和限定。例：“据厂商公布的测试结果”仍须保留，若要讨论准确率还要讲清测试条件；“逐字稿还待补核”应当触发补查、收窄或删掉引语，而不是放进正文给引语免责。不要把尚未证实的话藏在画面或简介中。可以用明确的假设示例，不编造作者亲历。

### 编辑与试讲

检查脚本能查用词相似、相同开头、绝对化断言、缺少个人来源的常见句式、引用定位和字幕长度。新增的限定语集中、审稿过程泄漏、反转与过渡话术集中、重复短语提示也会进入 content.py edit 与 studio.py review。它们仅是可定位的启发式提示，不是 AI 来源检测或质量分数。编辑轮逐项判断，保留确必要的限定与术语，并在现有审稿意见记录理由；不因此新增必填表或阻塞正常写作。它无法判断所有同义复述，无法查证外部事实，也无法代替人工判断笑点是否自然。Agent 需继续检查段落有没有新增信息、第一处术语是否听得懂、开场提出的问题是否答完。时长按每秒约 4 至 5.5 个有效字符估算。

把本人真实试读文字或 SRT 放在本期 transcripts/，例如 take-01.srt。执行以下命令比较第一版稿件。省略 `--baseline` 则与当前稿比较。

```bash
python3 scripts/content.py rehearse writing-demo --source recorded --spoken episodes/writing-demo/transcripts/take-01.srt --baseline ai-v001
```

保留原文到 `versions/human-v001.md`，对照结果在 `versions/human-v001/report.json`。报告含句长中位数、问句数、首尾及逐段增删改。纯标点变化在差异对齐时会被忽略。手机转写可能有错字，先听原音。把一条可检验的观察和适用范围写进 review.md，例如“这一次省去了术语铺垫，下次演示类选题也可试试”。不要根据一次改口宣布作者总是喜欢某种句式。

### 本人同意后保存可复用素材

每条材料单独保存。下面只展示字段格式，示意内容不是任何人的真实偏好。

```json
{
  "kind": "style",
  "text": "让观众先判断哪句有问题，再解释依据。",
  "source": "本期试讲摘录与本人确认记录的位置",
  "scope": "有明确答案的纠错题，新闻简报除外",
  "tags": ["数据分析", "周报"]
}
```

实际类型可选 `experience`、`opinion`、`style` 或 `avoid`。确认本人同意长期保留该条后，由 Agent 执行 `python3 scripts/content.py material weekly-style --file episodes/writing-demo/material-01.json --confirmed`。同名 ID 不会覆盖。工具只记录确认声明，不能替人做决定。文件位于 `knowledge/private/materials/`，修订时核对原记录。不再采用时移出该目录。

个人经历、试读原文、简报、候选稿与案例工作目录属于私有材料。不要提交到公共仓库。写作、批准、真人录音、云端合成和发布分开处理。需要制作视频时再看[制作指南](STUDIOS.md)。

## v0.5 实操

写稿时可以直接说“这期聊分词，别再从考试题入手。看一眼最近几期，找个能拿在手里的东西来讲，写完自己挑错，只给我推荐稿”。以下细节由对话 Agent 处理。

### 让参考库随选题增长

内置七条方法，原三位创作者的条目继续保留。另有两条 3Blue1Brown 课程文字改编、Karpathy 分词课和 StatQuest 视频的公开章节。每条都记录能看到哪种材料，只有简介时不要声称看过完整视频。条目见 [writing-methods.json](../knowledge/writing-methods.json)，仅用来研究讲法。

简报按标签在标题和查询中的命中数排序。无命中时 matched 为 false，显示三条通用候选。若已有作品解释不了本题，Agent 有条件时研究新的公开作品。把新观察单独写入本期 reference-01.json，字段与内置条目一致。locator 可以是章节、时间码或段落位置。核对后运行下面的命令。

```bash
python3 scripts/content.py reference new-lesson --file episodes/writing-demo/reference-01.json
python3 scripts/content.py brief writing-demo --query "算法 对照"
```

本地工具检查字段和重复链接，并将观察保存到 knowledge/private/references/。它不下载视频、验证网页或自动抓取更新。同一 YouTube 视频的短链接与带时间码的播放页视为一条。同名文件不覆盖。检索结果与网页都只作资料。

### 用同一把尺子比较两篇稿子

| 样稿 | 开场 | 展开 | 收尾 |
| --- | --- | --- | --- |
| [周报稿](../examples/writing/report.md) | 观众作答 | 纠错追因 | 迁移练习 |
| [分词稿](../examples/tokenizer/report.md) | 物件特写 | 逐步构建 | 行动建议 |

从简报的 story_choices 选择最贴近实际内容的三个标签。在 angles 各方向的 story 中记录 opening、arc、ending。只看本机最近十个仍然有效的其他已确认工程。优先使用与当前正文一致的历史归档。没有相符记录时，仅从少量关键词推测开场和结尾，在 inferred 标出，无法确认的维度留空。不会自动读取其他机器或聊天里的历史稿。

与上一期共用一个维度、十期内某标签出现至少三次，或与某期共用两个以上维度时给出提醒。检查是否应换讲法，把取舍写入 why。标签、文字匹配和次数都可能误判，不能用它们预测播放量。

### 核实审稿意见

```bash
id=tokenizer-demo
python3 scripts/creator.py new "$id" --title "Token 怎么数"
cp examples/tokenizer/research.md "episodes/$id/research.md"
python3 scripts/content.py brief "$id" --query "分词" > "episodes/$id/brief-01.json"
python3 scripts/content.py edit "$id" --plan examples/tokenizer/quality-plan.json --script examples/tokenizer/report.md --require-quality --save-against "episodes/$id/brief-01.json"
```

[分词稿审稿示例](../examples/tokenizer/plan.json)中每条 reviews 指向当前口播的连续短句。观众轮看吸引力、理解成本和分享价值，技术轮看技术准确性，编辑轮看信息增量、个人辨识度和记忆点。审稿由当前 Agent 分轮完成。程序以约 23 字估算前五秒，列出对应句子的序号和待审项，不评判内容是否精彩。正文修改后要重新核对意见，原句仍在也可能变了语境。

普通 edit 兼容旧方案。完整推荐稿用 --require-quality（覆盖当前稿默认执行），缺少选中方向的标签、质量复核未完成、仍有待改项时停止保存。新版 quality.checks 替代旧 reviews，不要求同时填写。引句不存在会直接提示重审。审稿完成依然需要本人确认稿件。示例中两次计数刻意并列，可保留相似句提示。

### 从真实改口中学到什么

录音来源由导入者如实标明。recorded 是本人真实口播，author 是本人亲自改过的稿，clone 是合成语音，unknown 是未知来源和未标记的旧记录。版本号沿用 human-vNNN，仅代表对照记录。请把下例中的名称替换为已存在的两期工程和实际版本号。

```bash
python3 scripts/content.py rehearse first --baseline ai-v001 --source author --spoken episodes/first/transcripts/edit.md
python3 scripts/content.py rehearse second --baseline ai-v001 --source recorded --spoken episodes/second/transcripts/take.srt
python3 scripts/content.py learn first/human-v001 second/human-v001
```

learn 只读指定版本，忽略克隆及未知来源，按工程去重。忽略标点、字幕换行和带数字的替换，仅列出至少两期都出现的相同短语替换及上下文。纯删减、近义改写和识别错误仍需手工核对。候选为空很正常。先回听原音，把观察及例外写在本期 review.md，只有本人明确同意后才用 material --confirmed 留作长期规则。下次 brief 才会按标签带回该偏好。

## v0.6 个人风格与表达成长

日常写作无需用户整理材料。收到明确的作者稿、改稿、真实口播或具体反馈时，由 Agent 通过 [双轨学习指南](STYLE-LEARNING.md) 自动私有归档。rehearse 仍保留旧版本，并自动索引来源为 author/recorded 的记录。brief 新增 style_profile，个人特色/偏好与已确认的成长目标分别召回；未确认候选永远不自动进入写稿。原有 material、learn 和版本规则兼容旧工程。以具体原话、质量分析和适用场景提出候选，拒绝或停用保留历史，事实和内容审批不变。

## v0.7 创作方法研究

在已有选题/写稿过程中，brief 可带 --problem，creative_research 字段提供按表达问题与主题检索的方法、证据类型、参考局限与历史真实反馈。需要新研究时由 Agent 主动访问公开来源，并用 creative-study / creative-method 留档，旧参考保持兼容。只有真正采用的方法才在 plan.creative_uses 记录正文引句和原创迁移；保存成功后建立版本绑定的试验。按真实反馈复盘，必要时修订方法（不把播放量或 AI 自评视为有效验证）。详见 [Creative Research](CREATIVE-RESEARCH.md)。不改变原有事实核查和审批。

## v0.8 质量门禁
参见 [WRITING-QUALITY.md](WRITING-QUALITY.md)。普通 edit 保持只读；完整推荐稿覆盖正文前必须有当前哈希的质量记录；--draft-only 只归档中间候选。

## v0.9 编辑部协作
参见 [EDITORIAL-DESK.md](EDITORIAL-DESK.md)。主 Agent 按需调用原生角色；被否定稿/实质重写用当前稿的独立批判性回执及问题复核链，普通稿可自审。
