# 封面与四平台草稿工作流

预览版。Python 3.10+ 和 ffprobe 即可本地检查。外部命令按 oil-oil/oil-cover 和 oil-oil/video-publisher-skill 的接口适配，未附带第三方运行时。安装时按 integrations/README.md 用 scripts/link-upstream.py 链接审阅过的提交。需要兼容的 Node、Ego Lite、上游配置和登录账号。不得以本地检查替代账号实测。

## 封面默认路径

未配置付费外部封面脚本时，默认一次生成完整封面：使用宿主自带的图像生成能力，不把云端脚本密钥当作必选项。出图后把中文标题放大裁切，逐字核对笔画、结构和标点。缺笔、粘连、错字或标题被裁切时重做该画幅。

不要用本地脚本（PIL 等）在空白底上事后贴扁平文字充当封面。参考图只供学习版式，不复刻原图。

封面系统可选用下列预设，按本期系列选择其一，再按平台分别构图：

| 预设 | 模式 | 风格要点 |
|---|---|---|
| `oil-cover` | 脚本模式：明确选用并授权云端处理后，才运行 `python3 scripts/distribute.py cover ... --confirm-cloud-cover` | 真实画面、干净科技杂志风、多画幅 |
| `oil-cover` | Agent 原生模式：宿主自带出图，无需付费脚本密钥。参考 https://github.com/oil-oil/oil-cover | 同上，由当前 Agent 端到端完成选帧、构图与出图 |
| `knowledge-media-cover` | 可选风格参考：https://github.com/aa1143/knowledge-media-cover 。仓库无 LICENSE，未下载、不默认安装 | 暖纸底、深色分类标签、左栏粗标题、右侧超写实概念图 |

`integrations/upstreams.json` 只记录文档核查。`knowledge-media-cover` 星数低于本仓库默认门槛，仅因任务点名列为可选参考。

## 平台封面槽位

按平台单独构图，不拉伸、不把一张母版裁成所有比例。

| 平台 | 常用交付 | 上传前注意 |
|---|---|---|
| 微信视频号 | 当前主页与分享卡片共用一个 **3:4** 竖版封面槽 | 直接上传 6:7 裁切会切掉标题。先用与背景一致的上下边距把画面垫到 3:4 安全区，再上传 |
| 小红书 | **3:4**，`1080×1440` PNG | 标题与主体放在竖版安全区内，缩小后仍可读 |
| 抖音 | 同时接受 **3:4** 竖版 `1080×1440` 与 **4:3** 横版 `1440×1080` | 两套分别构图 |
| YouTube | **16:9** | 按横版单独构图 |

本地 `distribute.py check` 仍按适配器槽位核对比例：视频号与抖音检查 3:4 和 4:3，小红书检查 3:4。平台后台实际展示以账号实测为准。视频号若只需 3:4，仍先准备适配器要求的文件，同时保证 3:4 成图已经垫好安全边距。

## 分平台文案

在私有工作目录准备 plan.json。平台可选子集，图片路径相对包目录。每个平台单独写标题和正文，按该平台的阅读场景提炼，不把视频号简介原样套到小红书或抖音。示例只展示字段，内容由 Agent 填写。

```json
{
  "title":"本期总题",
  "platforms":{
    "douyin":{"title":"抖音短标题","description":"抖音正文，口语、先给结论","tags":["科普"],"covers":{"3x4":"d.jpg","4x3":"dh.jpg"}},
    "wechat_channels":{"title":"视频号标题","description":"视频号简介\n\n#科普","tags":["科普"],"covers":{"3x4":"w.jpg","4x3":"wh.jpg"}},
    "xiaohongshu":{"title":"小红书标题","description":"小红书正文，分段说明","tags":["科普"],"covers":{"3x4":"x.jpg"}},
    "youtube":{"title":"YouTube title","description":"YouTube description","tags":["科普"],"audience":"not_made_for_kids","covers":{"16x9":"y.jpg"}}
  }
}
```

小红书标题不超过 20 个字。抖音、小红书正文与话题分开填写。

## 发布前核对

上传草稿前逐项确认，缺一项就停：

- 小红书：标题 ≤ 20 字；检查泛标签（如 `#ai`）是否自动带上无关活动或挑战标签，有则删掉。
- 抖音：核对本账号的跨平台同步开关（例如是否同步到今日头条），再发布。
- 微信视频号：核对原创声明，并确认 3:4 封面标题落在安全区内。
- 各平台：用创作者自己的禁用标签与套话清单扫一遍标题和正文，再上传。

## 检查、草稿与回执

1. 原创封面可直接放入上述路径。明确选用油封面脚本并授权外传及费用时，可运行 `python3 scripts/distribute.py cover DIR VIDEO --platform douyin --confirm-cloud-cover`。按上游实际输出挑选，逐图核对证据、排版和标题，再填路径。不会自动选用生成物。
2. `python3 scripts/distribute.py check DIR VIDEO` 检查媒体、比例及部分文案限制。preview.json 保存本机路径、摘要和任务 ID，仅本地。YouTube 预设私密，须确认受众和 AI 标识。发布端将再检查账号、权利、媒体及表单。
3. 仅在明确授权后，对终审目录的 approved.mp4 重做 check。核对本机 video-publisher 的 config status、账号、封面和原创声明。需要特殊声明时先按上游配置核实，不能自动宣称原创。运行 `python3 scripts/distribute.py draft DIR VIDEO --confirm-draft JOB`。这一步才允许上传自定义封面。无最终发布操作。
4. 按对应平台组查看 *.receipt.json，保留上游状态目录。运行 `python3 scripts/distribute.py inspect DIR VIDEO --confirm-draft JOB` 核验，部分恢复追加 `--platform douyin`，沿用原包原 Job。只有未完成平台可恢复，禁止将换包当作恢复。退出 10 或缺回执均不可报成功。用户接管立即停，通道异常待恢复。已就绪草稿换封面须走上游原任务 replace-cover，不能用新任务代替。
5. 标题、图片或视频变更将改变本地任务 ID，重新审阅。不能提交带本地路径的包或回执到公共仓库。平台真实预览、裁切和账号验收仍需联网操作。
