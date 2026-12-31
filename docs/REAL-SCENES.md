# v0.20 实景演示与口播对齐

用实际操作证明结果，用 Cinetic 解释原理。优先复用已授权且已审查的本地录屏。只需要静态证据时沿用 v0.19 capture。每段实景记录来源、采集日期、版本、授权范围、真实操作与剪辑区间，保存在私有工程。不要把演示样例说成某款产品的真实功能。

## 本地录制

在仓库根目录运行。每次输出指向一个新目录。示例只操作无账号的求和页面和 Python 终端，不访问外部产品。先准备 FFmpeg、ffprobe、Python 3.11+ 及原工程依赖。按需要选择工具，未经允许不安装全局软件。

- 网页优先按 [Microsoft 原生 Skill](../external/playwright-cli/SKILL.md) 操作。将 @playwright/cli 0.1.27 的 playwright-cli 放到 PATH，准备 Chromium 及 Playwright 录制用的 FFmpeg。支持通过 AI_CREATOR_CHROME 设置浏览器绝对路径。web 使用临时本机 HTTP 服务和独立命名会话。若运行环境不允许 CLI 守护进程，web-local 可用 motion 的 playwright 包直接打开同一个本地样例，用实际点击验证 5050。它不连接用户浏览器，不提供动画光标。
- 终端使用 [VHS v2.0.1](https://github.com/charmbracelet/vhs/releases/tag/v2.0.1) 的 vhs 可执行文件和 FFmpeg。使用前核对发布校验和。先审阅并运行 vhs validate examples/v020/terminal.tape。tape 会执行真实 shell 命令，通用入口只运行仓库自带样例。外部脚本必须逐行检查，在无密钥的独立工作区内执行。
- 两条采集途径都可独立使用。真实外部演示先确认录制范围、素材许可和可公开字段。需要网页交互时用独立测试账号，按原生 Skill 的 snapshot 获取当次元素，再用 video-start、click 和 video-stop 录制。仅在明确授权后操作真实网站。保留原始录制以供核验。不要上传跟踪日志、Cookie 或原始素材。

```bash
python3 scripts/engine.py record-demo web episodes/demo/web
python3 scripts/engine.py record-demo web-local episodes/demo/local --size 3:4
python3 scripts/engine.py record-demo terminal episodes/demo/terminal --size stage
```

三条路径都支持 `--size`。默认 16:9 为 1280×720。3:4 为 1080×1440，9:16 为 1080×1920。嵌入 v0.19 的 3:4 中段舞台时优先选 stage（960×760），避免将整张竖屏缩进中段。自定义尺寸如 1200x900，每边须为 320 到 4096 之间的偶数。

录制及片段导出先在同级临时目录中运行，成功后只保留目标文件。常规失败会清理临时目录，可用原路径重试。已有输出禁止覆盖。web 受本地套接字限制时可显式改用 web-local。

## 私有工程接入

将 [plan.json](../examples/v020/plan.json) 复制到私有工程。video 和 narration 相对计划文件解析，也可使用绝对路径。视频可来自上述工具或经授权的桌面录屏。以已校时的口播为主轨，start_ms 包含起点，end_ms 不含终点，source_ms 是录屏入点。按原速截取等长画面，只保留指定口播的第一条音轨。时长不足直接报错，重新选点或补录。当前为人工选点，不自动推断操作语义。

样例默认 pending，禁止直接导出。人工核验后，无敏感内容改为 clear。有固定敏感区域设为 masked，masks 填入若干 [左,上,宽,高] 整数，单位为原画面宽高的万分之一。例如 [[0,0,10000,1200]] 遮住顶部 12%。黑色遮罩覆盖整个区间，留足边缘。滚动或移动敏感内容须分段处理或重新录制，音轨单独审查。此声明不提供自动隐私识别。导出后逐帧检查，只有遮罩后的素材可进入成片。

```bash
python3 scripts/engine.py prepare-scene episodes/demo/plan.json episodes/demo/ready
cd motion
npx --no-install remotion render src/v020/preview.tsx RealScenePreview ../episodes/demo/preview.mp4 --props=../episodes/demo/ready/props.json --public-dir=../episodes/demo/ready
```

ready 只保留 scene.mp4 和 props.json。独立预览按片段长度从零播放并带声。正式工程把各段分别放入私有 public 目录的不同子目录，将 props 的 src 改为对应的相对路径，在主时间轴的舞台中放入 `<RealScene {...props} />`。使用原口播主轨，组件按实际 FPS 从毫秒换算帧并静音，完整显示原画面。不要再次叠加起点。多段须核查边界和遮挡。最终成片再跑 qa-video 并独立看听。短片的响度指标不能替代全片判断。


## 局部放大和预览

计划可选 `"crop": [2500, 0, 5000, 10000]`，表示取原画面中间一半宽度。坐标以自动转正后的完整画面为准，先遮罩，再裁切，最后调整为偶数尺寸。放大区域需要人工检查边缘和操作焦点。可指定整数 `fps`（1–120，默认 30），预览读取导出文件的实际宽高和计划帧率，旧版参数缺失时回退到 1280×720、30 fps。

`RealWebFrame` 默认保留截图模式。添加 video 属性后传入可播放的 src，默认静音。正式镜头使用 `<RealScene {...props} theme="editorial-minimal" />`，极简主题隐藏模拟地址栏。默认 contain 保留完整画面，按需用 `fit="cover"` 居中填满，注意可能切掉边缘。普通主题可选 framed 显示窗口栏。正式片段使用主合成帧率定位。

对短片段先核查时间、画面与遮罩。qa-video 使用全片响度门槛，单个停顿或短促语句可能误报。请对最终混音后的完整 MP4 运行 `python3 scripts/engine.py qa-video final.mp4`。

需要从全景引导到具体证据时，可在原计划中添加 [v0.21 焦点轨](FOCUS.md)。遮罩作用于原片，焦点坐标以裁剪后的可见画面为准。
