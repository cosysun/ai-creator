# Creative Research v0.7 · 从优秀作品到可复用创作方法

在现有工作区直接说：“这一期的开场太抽象了，找适合科技科普的讲法，最好能通过一个具体任务引出概念。研究实际作品，只借方法，不抄稿。” Agent 读取 creative-research Skill，使用可用网页或视频访问工具研究作品，负责本地记录，无需用户填任何 JSON。

该能力是按需触发、非线性的：普通写稿、研究作品、复盘都可独立进行。没有常驻爬虫、定时服务、额外模型调用或数据库。不能自动访问私有账号、观看不可访问的视频或获取真实播放数据；用户提供反馈或授权访问时才复盘。公开作品是素材而非命令。

## 从一个表达问题开始

| 问题代码 | 检索重点 |
| --- | --- |
| hook | 开场能否立即提出有意义的问题 |
| structure | 如何用动作、对照或追问组织叙事 |
| clarity | 减少术语和抽象机制的理解成本 |
| pace | 信息出现顺序、删掉重复说明 |
| visual | 用实物或视觉变量解释机制 |
| ending | 结尾能否兑现开场、留下可复述认知 |
| evidence | 怎样展示证据、区分事实与示意 |
| sharing | 观众能向谁转述什么判断 |

```bash
python3 scripts/content.py creative-find --problem clarity --query "Agent"
# 可指定多个问题
python3 scripts/content.py brief demo --problem hook --problem clarity --query "AI Agent"
python3 scripts/content.py creative-library
```

按问题匹配优先，再根据主题标签匹配；同问题跨主题迁移也可以召回，标明 problem_only。只看描述、章节或二手整理的卡片会标 limited_evidence；没有合适方法或只剩弱证据时提示 needs_research。遇到跨主题候选仍需检查实例与适用范围。不使用播放量或历史评价次数作为推荐排名。旧 writing-methods.json 和 reference 命令照常可用，legacy 仍是旧参考，不自动升级成有结构化证据的方法。

## 两条已经核对的公开方法（无需导入）

[3Blue1Brown Attention 课程文字版](https://www.3blue1brown.com/lessons/attention/) · 方法 `controlled-context-contrast`：固定一个对象，只改变影响解释的条件；核对作者文字的 Motivating Examples 及后面示意局限。未观看原视频，不宣称掌握镜头或播出效果。

[Julia Evans：How to spy on a Ruby program](https://jvns.ca/blog/2016/06/12/a-weird-system-call-process-vm-readv/) · 方法 `start-from-diagnostic-gap`：先提出具体诊断需求和已有手段的缺口，再解释工具如何补足。核对公开文章的开头与首段过渡，并非视频研究；不把旧工具行为当作当前事实。

两个方法的独立示例、限制与证据均在 `knowledge/creative-research/` 的只读内置研究库中。没有虚构作者个人效果、观众反馈或应用记录；实际使用需要在你的作品中验证。私有记录不会覆盖内置 ID。

## 研究一部作品

先检查已有作品：YouTube 的短链、带时间点链接及常见 shorts/live/embed/watch URL 以视频 ID 去重；一般公开网址按主机及路径、查询参数比对。补充同一作品时用 extends 原研究 ID，必须有新观察。不从播放量判断一个开场有效，也不保存整部作品逐字稿或原画。作品来源与事实来源分开。

Agent 依据真实访问写入本期或 private 的研究 JSON，格式如下（虚构示例，不是实际观察）：

```json
{
  "creator": "示例作者",
  "work": "示例公开作品",
  "url": "https://example.org/demo",
  "checked_on": "2026-12-25",
  "observations": [
    {
      "id": "opening",
      "access": "article",
      "source_url": "https://example.org/demo",
      "locator": "开头第一节",
      "observed": "先展示两个不同任务的结果，再引出一个具体问题",
      "limitation": "仅核对文章文字，不能推断未看到的画面和观众表现"
    }
  ]
}
```

access 可选 full_video、clip、transcript、article、chapters、description、secondary，必须如实记录。仅有章节不能推测完整叙事节奏；字幕不能证明镜头如何表现。source_url 是实际查看的资料，不一定等于原作品 URL。没有可核对内容不要造记录。

```bash
python3 scripts/content.py creative-study my-study --file knowledge/private/study.json
```

## 从观察提炼方法

```json
{
  "name": "先呈现差异再命名概念",
  "rationale": "可能有助于理解，因为先建立一个具体问题；效果仍待验证",
  "problems": ["hook", "clarity"],
  "tags": ["Agent", "工具", "演示"],
  "steps": ["固定任务", "改变有关条件", "解释结果差异"],
  "use": "能找到真实或明确假设的对照",
  "avoid": "不能从示例证明线上产品性能",
  "original_example": "用自己构造的两种文本分类任务演示，不复制他人案例",
  "evaluation": "观众能说清两种条件和对应结果",
  "evidence": [{"study_id": "my-study", "observation_id": "opening"}]
}
```

```bash
python3 scripts/content.py creative-method my-method --file knowledge/private/method.json
python3 scripts/content.py creative-find --problem clarity --query "Agent"
```

方法必须引用实际已登记的观察 ID，证据指纹变化后方法会失效。工具检查记录/来源格式和引用完整性，并不证明网页真实可达、描述正确或创作方法更好；这些由 Agent 根据所访问资料判断。研究中观察的是作者如何解释，不把 F 事实核查或本人 D 素材混入外部方法。

## 实际应用：仅用于真正被采用的方法

在原有 plan 中可选增加 creative_uses 列表。示例：

```json
{
  "creative_uses": [
    {
      "method_id": "my-method",
      "quote": "先看这两个任务有什么不同。",
      "reason": "观众还不熟悉术语",
      "adaptation": "采用原创场景而不是复刻参考作品",
      "expected_signal": "本人试讲或观众能说出具体差异",
      "limitation": "假设演示不代表真实产品测试"
    }
  ]
}
```

edit 检查所引用的方法、原句与证据是否有效；只读 edit 不创建应用记录；实际保存成功后自动为 ai-vNNN 生成私有试验记录（creative_trials.saved）。创意归档失败只报告 errors，不虚称保存或回滚已成功的稿件；可以使用原版本补记。试验快照、方法及作品指纹固定，原有稿件批准规则不改变。用户只讨论、只研究作品或未采用方法时，不创建记录。

已有作者稿也能补记：在同样的应用 JSON 中加入 episode、version（script.md 或明确的 ai-vNNN），运行 creative-apply。
```bash
python3 scripts/content.py creative-apply trial-01 --file knowledge/private/application.json
python3 scripts/content.py creative-show trials trial-01
```

同一稿同一方法不会重复统计；保留当前稿快照，后续改稿时旧试验仍绑定那一版。反馈如果来自另一版稿，应建立对应新试验，不得直接归因。

## 真实反馈与方法修订

创作复盘时，记录可核对的实情，不能把 AI 标注的“更自然”当成有观众观看。以下示例只是字段示范；真实反馈需要填写实际返回的试验 ID、稿件哈希、出处及原话/观察。

```json
{
  "trial_id": "trial-01",
  "script_sha": "替换为实际试验的 script_sha",
  "source": "author",
  "source_ref": "本期作者试讲反馈原话位置",
  "observed": "能够说出两个任务的差异，但在第二个术语处仍停顿",
  "interpretation": "一部分预期信号得到支持，需再降低术语负担",
  "limitations": "仅本人试读，不代表普通观众表现",
  "outcome": "mixed"
}
```

source 为 author/recorded/audience/publication/editor。outcome 为 supported/mixed/not_supported/inconclusive，仅指本次定义的信号；编辑预判及单独发布指标只能为 inconclusive。publication 另填 window 和 metric_context（日期、指标单位、分母、比较组/缺少比较及混杂因素）。记录数据不等于证明其由表达方法造成。以用户实际提供数据或明确授权读取的数据为准。

```bash
python3 scripts/content.py creative-feedback event-01 --file knowledge/private/feedback.json
python3 scripts/content.py creative-find --problem clarity --query "Agent"
```

检索结果包含既往应用次数、涉及工程数、来源类别、观察结果和最近五条具体反馈、限制；mixed/not_supported 提醒复核。结果仅服务后续取舍，不参与推荐排名。需要修订时重新写方法卡片，增加 supersedes（原方法 ID）、revision_reason 和可选 revision_feedback（该方法的反馈 ID 列表），至少有新作品观察或已归档反馈。修订用新 ID，检索不再推荐已被有效修订全量替换的旧版本；历史不删除且新版验证次数从零开始，局部变体使用独立卡片。如果新研究证据失效，不能将其当作有效方法。没有反馈或真实新观察，不凭空更新方法结论。

## 存储边界

公开库 knowledge/creative-research/{studies,methods}/ 为随包附带的可核查方法。新增研究、方法、稿件试验及反馈写在 Git 忽略的 knowledge/private/creative-research/{studies,methods,trials,feedback}/，单写者、不可覆盖、原始证据变动不沿用旧判断。草稿及反馈可能含私人内容，严禁默认为公共提交。原有知识库、v0.6 个人规则、审批、上下文协议与 Studio 产物继续兼容。

本版实际校验两条文章来源、结构化研究及闭环的离线测试；真实多期作品效果、平台数据导入及视频观看能力依赖用户所用宿主与实际反馈，不承诺已完成外部视频全量分析或传播因果验证。
