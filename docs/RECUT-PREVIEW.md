# 基于原声的候选片精剪

在引擎根目录用 Python 3、FFmpeg（含 libx264）和 ffprobe 运行。仅用于起始时间为零、音画对齐的恒定 30 fps MP4，源片音频为 24 kHz，插入片与原片分辨率一致。先核对录音停顿，再定切点。插入画面要自带对应字幕，音频仍沿用源片。

示例 plan.json 为 {"ranges":[[0,90],[120,210]],"insert":[60,100]}。帧号从零开始，含起点、不含终点。ranges 使用源片时间线，insert 使用剪完的时间线，从插入片第零帧开始替换。每帧对应 800 个音频采样。切点两侧短淡入淡出，保留原始语速。

    python3 scripts/recut_preview.py master.mp4 insert.mp4 plan.json candidate.mp4
    python3 -m unittest discover -s tests -p test_recut_preview.py

只生成候选片。另按 FILM-QA.md 复核字幕、切点听感、原速播放与画面安全区，工具不写审批状态。
