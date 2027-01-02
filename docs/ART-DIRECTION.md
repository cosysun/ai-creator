# v0.24 美术选样

先让观众看清同一件事，再比较画风。新片没有指定画风时，主 Agent 从口播里挑一句最难讲清的因果，写出同一主体、动作、景别与留白，按下列步骤出三张样图。已有定稿或明确指定画风时沿用已有手册流程。导演角色只读，负责比较和提建议。

## 检索与推荐

[Frame Atlas](https://github.com/lhlgithub/frame-atlas) 提供参考索引。已验证的版本见 [external](../external/README.md)。由创作者在仓库外提供独立的 atlas.js。只解析常量后的 JSON，不执行上游 JavaScript，不保存上游图片、场景或提示词。可在本机设置环境变量 `FRAME_ATLAS_JS` 指向该文件，命令行 --atlas 优先。两者均未设置时使用六个原创频道方向。指定的路径无效会报错。

```bash
python3 scripts/art_direction.py search 纸 --atlas ../frame-atlas/atlas.js
python3 scripts/art_direction.py plan episodes/demo --atlas ../frame-atlas/atlas.js \
  --aspect 3:4 --scene "左侧档案柜打开，右侧机器人从一排卡片里抽出红色卡片"
```

目录须已有 script.md。检索支持编号、中英文名称、类别和标签，用空格表示同时满足。推荐按去掉标题和注释的口播匹配关键词。六种常用方向有专门的科技主题词，其余条目按本地标签命中或偏好进入候选。每个命中加 3，偏好加 1，最近三期出现过扣 2，排除项不参选。命中为空要说明是备选，勿把排序解释为质量评分。

- 用 --previous 上一期的 visual-bible.json 路径，可重复三次，最近在前。主 Agent 先查可用历史，核对相邻选样。跨期比较只比较编号。
- 用 --preferences knowledge/private/art-preferences.json 载入经本人明确确认的偏好。示例为 `{"prefer":["111"],"avoid":["104"],"colors":["#F8F4EA","#182D46","#DD492A"]}`。采用频道配色，参考色板单独存放。复盘写入当期 review.md，单次选择不自动升级为长期偏好。
- 默认轮次 art-01。重做时 plan 和 select 均加 --round art-02 等新编号。保留已有手册及审批记录。

## 出样与选择

1. 主 Agent 读取 art-01/choices.json 的三条 prompt，核对频道 DESIGN.md。用已获授权的生图工具分别生成真实 PNG，统一景别、主体特征、动作、色板和画幅。脚本不联网，不自动调用付费接口。没有生图权限时保留提案，明确说明缺少实图。
2. 保存至 art-01 下，文件名为各自的数字编号加 .png。向创作者展示三张实图和编号，说明动作是否能静音读懂、人物变化及裁切风险。收到选择后才运行 select。下例仅示范选中了 111 的情况。

```bash
python3 scripts/art_direction.py select episodes/demo --id 111 --reason "纸张层次最能讲清检索与筛选"
```

3. select 验证三张图可解码、比例误差在 2% 内、32×32 RGB 缩略像素不完全相同，并验证稿件未变。新建 visual-bible.json，记录选样路径、理由、口播和关键帧摘要。只生成一个覆盖全文的起始段落，导演按真实句界补齐故事、解释和收尾，沿用原有分镜查库流程。已有手册不会被覆盖，修订时在新版本工程操作。
4. 视觉预审和终审均检查引用图与口播。保留选定 PNG 和相对目录。终审 scan.json 的 art_samples 在每段末句中点对比选样。color_distance 为 64 桶 RGB 直方图总变差距离（0–1），detail_delta 为缩至 64×64 后的水平相邻亮度差均值之差。构图变化也会改变数值。先看变化大的时码，再逐段复核主光、材质、角色和道具。数值不作自动通过依据。
