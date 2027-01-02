# 按需使用第三方项目

先看用户要交付的结果。写新口播时沿用本期证据与编辑流程。非商业中文口播成稿及文本精修默认使用 Lieflat。只有评估或替换能力才读 Skill Creator。把这些目录作为按需参考，不扫描运行其中的脚本。项目入口见 [AGENTS.md](../AGENTS.md)。

## 当前来源

| 项目与固定提交 | 本地入口及状态 | 许可 |
|---|---|---|
| [Microsoft Playwright CLI](https://github.com/microsoft/playwright-cli/tree/030f1f2d2e9462631507ec8a4957d79d5f9ae5c5/skills/playwright-cli) | [原生 Skill 及引用文档](playwright-cli/SKILL.md)，按需读取，外部 CLI 单独安装，见[实景说明](../docs/REAL-SCENES.md) | [Apache-2.0](playwright-cli/LICENSE) |
| [VHS v2.0.1](https://github.com/charmbracelet/vhs/tree/7952ba1889d6a4349a1e70f4d5c2d00d731dad7a) | 外部 CLI，只引入自编[样例](../examples/v020/terminal.tape)，不内置二进制 | [MIT](https://github.com/charmbracelet/vhs/blob/7952ba1889d6a4349a1e70f4d5c2d00d731dad7a/LICENSE) |
| [Leonxlnx/cinetic](https://github.com/Leonxlnx/cinetic/tree/07e41b240ad41e3831732b2257e491882b6c4ef3/skills) | [Studio](../.agents/skills/cinetic-studio/SKILL.md) 与 [Kit](../.agents/skills/cinetic/SKILL.md) 属于同一上游，整套升级。继续作为新动画首选，保留既有工程路径 | [Studio MIT](../.agents/skills/cinetic-studio/LICENSE.txt) 与 [Kit MIT](../.agents/skills/cinetic/LICENSE.txt) |
| [Lieflat Less AI Tone](https://github.com/larashero3-dotcom/lieflat-less-ai-tone/tree/fe77df00a27cf94428632ad449a4aecdcb83db41) © 2026 shiujan | [原生技能](lieflat-less-ai-tone/SKILL.md)，非商业中文精修默认项。保留脚本、判据、研究与案例，仅将两份 README 的宣传图改为上游链接 | [CC BY-NC 4.0](lieflat-less-ai-tone/LICENSE) |
| [op7418/Humanizer-zh](https://github.com/op7418/Humanizer-zh/tree/f4518a8eab97b8bfebc66a89d34320a89bef6930) | [完整仓库](humanizer-zh/SKILL.md)，仅作选型对照。只做已有中文的局部编辑。不得自行换论点、推断真实经历或写回已批准稿件 | [MIT](humanizer-zh/LICENSE) |
| [anthropics/skills](https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070/skills/skill-creator) | [完整 skill-creator 子目录](skill-creator/SKILL.md)，供选型对照和技能验证。默认只用本地方法与离线校验 | [Apache-2.0](skill-creator/LICENSE.txt) |

Lieflat 的许可仅适用于其对应目录。Claude Code、Codex 与 OpenCode 可按上表直接读取，external 下各项目不注册为全局命令。不要与宿主同名能力混用。部分上游脚本会发起其他模型会话、调用 CLI 或启动服务，涉及外部处理、费用或私有数据时先核对实际授权。仅在明确需要时使用。旧的可选 Oil 工具仍按 [集成说明](../integrations/README.md) 单独链接。

## 如何选择和升级

- 首先确认具体痛点。核对 GitHub Stars，以 10,000 以上优先、5,000 为默认下限，用户点名可单独评估。标明统计日期、仓库、维护状况、许可和依赖。对额外下载、账号、收费、访问文件范围和上传逐项检查。
- 比较同类方案的职责边界。完整 Studio 可承接多项工作。第三方项目不必声明统一接口。优先读其原生说明。解决同一问题的多个方法仅在对照实验中并行。
- 用同一输入、事实、读者和交付要求比较现有方案及候选。优先公开例子或获准素材，主观指标尽量隐去工具名后独立核对。标记自审、独立评审和未验证项，保存样本、具体退步及采用理由。工具更受欢迎不能直接证明作品更好。
- 在独立 Git 分支引入经过审阅的固定提交，保留许可证与必要声明。升级时从干净的上游提交导出完整目录，不能只改入口文档。上游内容与项目指导分开提交。复跑[样例](../examples/selection/README.md)、相关真实任务与原有测试。保留旧版直至交接和验收完成。
- 在私有工程 decisions.md 记录本期实际使用的引擎提交、上游版本、调用方式和已验证范围。历史复现使用原引擎提交的独立工作树及当时的依赖和私有素材。Git 不能冻结外部模型和服务行为。回退时一起撤回接入规则与对应上游更新，不覆盖工程或用户修改。
- 没有合格替代时保留原方案，说明具体缺口。已有素材、个人知识及反馈不挪进上游目录。个人偏好按原有确认流程处理。

## 离线核查

在仓库根目录运行。第一条命令检查 Git 树对象，后续命令使用原生校验脚本，quick_validate 需要 PyYAML。结构通过只能证明文件符合检查项。

```sh
git rev-parse HEAD:external/humanizer-zh HEAD:external/skill-creator HEAD:external/lieflat-less-ai-tone
python3 external/skill-creator/scripts/quick_validate.py external/lieflat-less-ai-tone
python3 external/skill-creator/scripts/quick_validate.py external/humanizer-zh
python3 external/humanizer-zh/tests/check_structure.py external/humanizer-zh/tests/fixtures/structure.md examples/selection/structure-edited.md
python3 -m unittest discover -s tests -v
```

对应 Git 树依次为 `ded2b658950f2d854d82c7903fa51aee855cfb44`、`3cf9a8db32597ba3e24b584a3d696f4e11c7d7b6`、`b5b4e23d2e4db251e7342f4502e605c6047c1c7b`。Cinetic 的两个树对象见[原有维护说明](../docs/CINETIC.md)。更新来源后同步检查这些记录。

## v0.22 按需视觉参考

- [Motion Prompt](https://github.com/showheyohtaki/motion-prompt/tree/258f5f35016d1e2104aac9201f24df7a521cbe52) 使用同提交的 Git 子模块。创作者明确纳入该项目。原生入口 external/motion-prompt/skills/motion-prompt/SKILL.md。保留 MIT 署名、文件首行和第三方声明。升级需重新核查代码、图像许可、编号和演示。
- [Google DESIGN.md](https://github.com/google-labs-code/design.md/tree/326ec860e51fce0241ce4d750df0fe880a374759) 采用其格式与可选官方校验工具 @google/design.md 0.5.0（Apache-2.0）。不绑定运行时。使用说明见[镜头学习](../docs/VISUAL-LIBRARY.md)。

## v0.24 美术索引

[Frame Atlas · Hailey](https://github.com/lhlgithub/frame-atlas/tree/4371041c141096fe0b181c6bc5de18b161a1eb0f) 为自备的本地参考。测试时 atlas.js 的 SHA-256 为 `9b1f86a16e90bb8d55d834148edd122af9ef4bd740c7925587bc8a2d85ee05a7`。此提交未见明确的分发许可，不随引擎复制上游代码、图片或提示词。只通过[美术选样](../docs/ART-DIRECTION.md)查询元数据。

## v0.25 镜头配方

[Video Shotcraft](https://github.com/Vincentwei1021/video-shotcraft/tree/7c8f06b6720833a48809f2201d8085b78fa4a486) 依据 [Apache-2.0](video-shotcraft/LICENSE) 引入。保留[配方来源记录](video-shotcraft/ATTRIBUTION.md)。catalog.json 是 gallery/api/library.json 的精简转换，仅保留检索字段、原文路径和变体媒体路径。PageCam 与 DigitRoll 来自 assets/lib，改动在文件头说明。未分发上游音视频、工作台、模板或发布工具。详见[使用说明](../docs/SHOTCRAFT.md)。
