# 双仓库内容归档（v0.15 预览）

## 职责

- 公开引擎：流程、Skills、工具、通用示例与测试；不放个人作品。
- 私有内容库：每期归档的口播、研究、分镜、字幕、封面、审核和版本索引。
- 现有引擎的 episodes/ 是本地制作区，保持原有脚本的路径兼容。内容库是独立的可恢复版本仓库，不是子模块，也不是实时双向同步。

## 首次关联

先在 GitHub 创建 **Private** 空仓库（建议初始化 README），克隆到引擎的相邻目录。需要 Git 和已经登录的 GitHub CLI（gh）。在引擎根目录运行：

```bash
python3 scripts/archive.py link ../ai-creator-content YOUR_OWNER/ai-creator-content
python3 scripts/archive.py status
```

本地关联文件 .creator.local.json 被公开引擎忽略，不记录 token。link/status/checkpoint 每次查询真实仓库可见性，拉取地址和推送地址都必须与指定仓库一致。无法确认私有状态时停止。

## 每期归档

先用原有工作流程建期、写作、审校、制作。已审查的阶段产物可以在私有库留下版本（不代表已审批）。

```bash
python3 scripts/archive.py checkpoint ep01-big-sleep-theory script-v001
# 明确授权同步 GitHub 后：
python3 scripts/archive.py checkpoint ep01-big-sleep-theory review-v002 --push
```

默认创建私有库本地 commit；--push 才将当前分支正常推送，不强推。推送失败保留本地提交，人工核对后正常 git push；不要重复同名归档。已有未提交改动时停止，不混入其他工作。引擎受跟踪代码必须干净，归档版本不可覆盖。旧版持续可查。

内容库结构：

```
episodes/<episode-id>/checkpoints/<stage-version>/
  manifest.json
  files/
    script.md
    research.md
    versions/
    ...
```

manifest 记录引擎 commit、VERSION、审批状态、文件路径、大小和 SHA-256；保留未归档列表。允许常见文本、字幕、动画源码及图片（单文件上限 20 MiB），拒绝链接、疑似密钥，排除录音目录及其他敏感命名。检测是保守启发式，仍须人工审查授权素材、图片内敏感数据和文本中未识别的凭据。跨期 style-learning 等知识库暂保留本地，不随本期归档。引擎外的临时动画源码须先审查并复制到本期 assets/ 后才会入档。

归档提交前，对私有检查点目录做一次本地卫生预检（不联网、不改文件）：

```bash
python3 scripts/hygiene.py episodes-archive/episodes/example/checkpoints/script-v001
python3 scripts/hygiene.py CHECKPOINT --banned-words path/to/banned.txt --require-receipt
```

脚本要求存在 `manifest.json`。未加 `--require-receipt` 时，缺少 `files/publish-receipt.md` 只警告；加上后则失败。它扫描已提交的 Markdown / JSON，拦截常见密钥前缀、`API_KEY=` / `TOKEN=`、音色 ID 赋值、本机绝对路径（`/workspace/`、`/Users/`、`/home/`、`C:\`），以及 `--banned-words` 列出的创作者禁用短语。禁用词表留在私有目录，不提交公开引擎。预检通过不等于可以公开这些文件。

## 音视频与恢复

音频、视频、克隆训练素材不直接进入普通 Git。exports 下名为 approved.mp4 的交付资产记录大小及 SHA-256，状态始终为 not_uploaded，直到另行实际上传并核查。较大的已授权成片可上传同一私有仓库的 GitHub Release，绑定对应内容 commit；在后续独立归档记录真实 Release 地址及校验值。此预览不自动上传 Release，不声称备份完成。原始录音、音色样本默认不上传。

恢复时先克隆私有仓库，按 manifest 选择快照，将 files/ 复制到尚不存在的本地 episodes/<episode-id>/，核对哈希和审批状态。不得直接覆盖现有工作区。二进制交付物需从实际存储位置另行下载并比对哈希。归档不会改变原有审稿、影视终审、授权或平台发布状态。

## 边界

不是后台定时器、双向同步、自动发布或云端语音工具。不会迁移旧工程或擅自上传个人资料。私人仓库创建、权限、历史产物与媒体上传须另行验证。
