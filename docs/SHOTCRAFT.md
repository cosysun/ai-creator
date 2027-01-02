# v0.25 镜头配方与交付

Cinetic 负责叙事，Frame Atlas 提供视觉参考，Motion Prompt 提供运动语言。需要具体实现时才查 Shotcraft。优先让观众看清证据如何变成结论。已有声轨按原停顿、重音和时长处理，不因配方重排口播。

## 从意图到镜头

```bash
python3 scripts/shotcraft.py 扫描 --category effects
python3 scripts/shotcraft.py whip-pan --json
```

本地索引覆盖 10 类 124 张卡与 150 个变体。空查询列全库。关键词按空格取交集，类别可用中英文。检索本身不联网。选中后打开 recipe 链接读完整卡片，核对其参考实现和 previews 动效。配方原文链接锁定提交，在线预览由上游维护，可能更新。用自有素材，禁止自动下载或混入上游音轨。

采用配方时，在原 visual-bible.json 顶层增加以下字段，cue 从 1 开始，按口播顺序填写。没有采用时省略。

```json
{
  "shotcraft": {
    "revision": "7c8f06b6720833a48809f2201d8085b78fa4a486",
    "shots": [
      {"cue": 2, "card": "scanline-annotate-focus", "variant": "scanline-annotate-focus",
       "purpose": "让观众找到命中行", "change": "只扫一次，聚焦目标行",
       "check": "扫过目标下沿后才出现角标，阅读完成前不切镜"}
    ]
  }
}
```

预审和终审都核对编号、变体和句序，将逐镜要求写入独立审片任务。审查人直接看成片，在停顿和转场前中后核对构图、手机可读性、证据准确性、声画时基和偏差。自动校验不能判断画面是否实际实现了声明。上游 [审美规则](https://github.com/Vincentwei1021/video-shotcraft/blob/7c8f06b6720833a48809f2201d8085b78fa4a486/references/aesthetic-rules.md) 与 [终审](https://github.com/Vincentwei1021/video-shotcraft/blob/7c8f06b6720833a48809f2201d8085b78fa4a486/references/final-review.md) 中的品牌冲击、闪切和节拍建议按需取用。

## Remotion 与可选编辑

- motion/src/v025/PageCam.tsx 取合成实际尺寸计算中心。pageW 和 pageH 为源页面的布局像素，默认宽为合成宽。cx、cy 和叠加元素使用同一源坐标系。16:9、3:4、9:16 要分别选安全构图。ScanFocus 的 box 为局部像素 [左,上,宽,高]，用 Sequence 指定起点。DigitRoll 仅用于允许过渡值的装饰数字。
- Motion Workbench 由本机另备。在独立影片工程 src/workbench.ts 导出 WORKBENCH = makeWorkbench(...)，传入与实际影片共用的 shots、fps、width、height、total、original、background、name 和可选 captions、transitions、sfx。素材相对 public/，注册入口和镜头模块分开。按上游 references/workbench.md 在工作台目录运行 node scripts/open.mjs <影片工程路径>。此操作会链接工程并启动本地服务，不在默认流程执行。
- 剪映导出使用可选依赖 pyJianYingDraft==0.3.1 和 ffprobe。独立渲染无声无字幕底片。执行 `python3 scripts/shotcraft_draft.py edit.json plate.mp4 new-draft --audio foley.wav`。示例 edit.json 为 `{"fps":24,"cuts":[0,48,96],"captions":[[0,48,"第一句"]],"caption_y":{"0":0.86}}`。帧区间左闭右开，高度从顶部计。镜内动效烘焙，画面可拆段，字幕可编辑，音效为一条独立轨。输出到新目录，移动后需在剪映重连 media/，或在目标机重新导出。不会写剪映草稿库。
