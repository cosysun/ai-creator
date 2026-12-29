# 封面与四平台草稿工作流

预览版。Python 3.10+ 和 ffprobe 即可本地检查。外部命令按 oil-oil/oil-cover 和 oil-oil/video-publisher-skill 的接口适配，未附带第三方运行时。安装时按 integrations/README.md 用 scripts/link-upstream.py 链接审阅过的提交。需要兼容的 Node、Ego Lite、上游配置和登录账号。不得以本地检查替代账号实测。

在私有工作目录准备 plan.json。平台可选子集，图片路径相对包目录。按平台从原片提炼信息，单独构图，不拉伸。示例只展示字段，内容由 Agent 填写。

```json
{
  "title":"本期标题",
  "platforms":{
    "douyin":{"title":"问题","description":"说明","tags":["科普"],"covers":{"3x4":"d.jpg","4x3":"dh.jpg"}},
    "wechat_channels":{"title":"问题","description":"说明\n\n#科普","tags":["科普"],"covers":{"3x4":"w.jpg","4x3":"wh.jpg"}},
    "xiaohongshu":{"title":"问题","description":"说明","tags":["科普"],"covers":{"3x4":"x.jpg"}},
    "youtube":{"title":"问题","description":"说明","tags":["科普"],"audience":"not_made_for_kids","covers":{"16x9":"y.jpg"}}
  }
}
```

1. 原创封面可直接放入上述路径。明确选用油封面脚本并授权外传及费用时，可运行 `python3 scripts/distribute.py cover DIR VIDEO --platform douyin --confirm-cloud-cover`。按上游实际输出挑选，逐图核对证据、排版和标题，再填路径。不会自动选用生成物。
2. `python3 scripts/distribute.py check DIR VIDEO` 检查媒体、比例及部分文案限制。preview.json 保存本机路径、摘要和任务 ID，仅本地。YouTube 预设私密，须确认受众和 AI 标识。发布端将再检查账号、权利、媒体及表单。
3. 仅在明确授权后，对终审目录的 approved.mp4 重做 check。核对本机 video-publisher 的 config status、账号、封面和原创声明。需要特殊声明时先按上游配置核实，不能自动宣称原创。运行 `python3 scripts/distribute.py draft DIR VIDEO --confirm-draft JOB`。这一步才允许上传自定义封面。无最终发布操作。
4. 按对应平台组查看 *.receipt.json，保留上游状态目录。运行 `python3 scripts/distribute.py inspect DIR VIDEO --confirm-draft JOB` 核验，部分恢复追加 `--platform douyin`，沿用原包原 Job。只有未完成平台可恢复，禁止将换包当作恢复。退出 10 或缺回执均不可报成功。用户接管立即停，通道异常待恢复。已就绪草稿换封面须走上游原任务 replace-cover，不能用新任务代替。
5. 标题、图片或视频变更将改变本地任务 ID，重新审阅。不能提交带本地路径的包或回执到公共仓库。平台真实预览、裁切和账号验收仍需联网操作。
