# 可复算的课堂演示

F01 [Hugging Face 课程的 BPE 训练示例](https://huggingface.co/learn/llm-course/en/chapter6/5)从字符开始统计词内相邻单元频次，反复合并最高频的一对。本例只演算第一轮。实际产品还涉及预分词、初始字表和训练好的合并规则，不对任何线上模型的切分结果、账单或压缩率作承诺。

F02 三个模拟词各出现一次。奶茶出现三次，茶店、茶杯、茶粉各一次。首轮合并后每个词保留两个单元，合计六个。

R01 [Karpathy 分词课](https://www.youtube.com/watch?v=zduSFxRajkE)的公开章节在 23 分 50 秒进入算法演示。这里将操作缩到一次合并，再倒着拆开，不引用其口播。
