---
name: motion-studio
description: 以整段录音时间轴为准，编排手绘动画分镜，渲染 Remotion 竖屏审片、字幕及用户确认的正式片。与 Oil Studio 的手工操作分开。
---
# 分镜与审片

1. 读 docs/STUDIOS.md、当前脚本、脚本备注和录音目录下的 alignment.json、board.json。选择用户指定的音轨，先检查批准状态与时间轴的新旧程度。
2. 每幕确定一个观众能看懂的变化。按连续句数编排分镜，避免所有字幕都原样抄到主画面。写独立版本的分镜 JSON。优先复用 cards、chat、checklist，特定场景参考 examples/alarm。自定义组件同步更新 src 类型、views、Python 字段校验和测试。
3. 用 studio.py render 生成预览。检查字幕换行、开头可读性、动画落点、长停顿和结尾。给出具体调整建议，必要时换分镜或修订 SRT，保留旧预览。
4. 用户认可稿件且明确要求导出正式片时才加 --final。待复核的识别问题先逐条核对。没有确认不得填写虚假批准。交付 film.mp4、captions.srt 和 timeline.json，并标明是真实演示还是情景模拟。不要自动发布或代操作 Oil Studio。
