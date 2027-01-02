# v0.22 · 从参考片到可复用分镜

保持 [Cinetic](CINETIC.md) 导演和现有音轨、审核流程。原生 Motion Prompt 提供基础动作与专业术语。场景白模记录主体、动作与状态变化，换美术时用相同时间轴复验。上游样片只供验证动作，不能当作本期事实证据或直接代替成片。

## 从根目录按需启用

先核查 .gitmodules 地址和 gitlink 提交。只初始化这个公共库。Node 18+、Python 3.11+。首次获取代码需网络。后续默认离线使用。

```bash
git submodule update --init -- external/motion-prompt
mp=external/motion-prompt
export MOTION_PROMPT_BASE="$PWD/$mp/api/v1"
cli="$mp/skills/motion-prompt/scripts/motion-prompt.mjs"
node "$cli" info
node "$cli" search "match cut"
node "$cli" get 042 098
node "$cli" kit camera
python3 scripts/visual.py examples/v022/study.json --query 143
python3 scripts/visual.py examples/v022/study.json --html /tmp/device-study.html
```

按需读原生 skills/motion-prompt/SKILL.md 和 references/porting.md。全库交互挑选使用 node "$cli" pick --local（仅本机临时服务）。公共目录包含 11 组 264 项，API 取具体代码以英文编号为准。motion、motion2 用于动作，camera、camera2 用于镜头与剪辑，photo 用于摄影光影，artstyle 用于画面材质。其他分组用原生工具。Atlas 可选作人工风格研究，记录源链接和拟保留的特征，未核实许可不复制图库。

## 用一次学习积累一条可检索记录

- 遵循 [研究规范](CREATIVE-RESEARCH.md)。先比对已有研究，有公开原作按原流程保存来源。私人录屏没有公开网址时仅存私有笔记，不造链接。按需复制示例目录到私有库 knowledge/visual。内容按来源和时间去重，保留原始观察，不粘贴第三方原画或逐字稿。
- study.json 中 id 稳定唯一。source、cue 给出实际来源和片段。intent 写观众的问题，action 写可迁移的动作关系，refs 是本次推荐的上游三位编号，check 写静音复核标准。状态为候选、试用或弃用。试用后追加本期版本、时间和实际结果到私有复盘，区分本人反馈与推测。弃用保留历史，查询不再返回。不根据候选自动改写长期偏好。
- 先运行 visual.py 私有路径/study.json --query 关键词。可按用途、中文、英文或编号筛选。--html 新文件 会把相邻 DESIGN.md、案例与选中素材打包进独立 HTML，须留在私人位置。打开后点击原提示和分镜指令。动态参考在沙箱内用上游原代码循环播放，美术卡展示单张风格图。离线页不访问外站。图鉴按案例组合参考，不生成最终场景。
- 用频道已有角色、字幕安全区、配色和封面规范写 DESIGN.md。Google 格式只做传递，具体视频约束保留在正文。安装官方工具后可在本地执行 designmd lint 路径/DESIGN.md。导演在本期 BEATS.md 记所选编号、改动与理由，不自动给所有镜头套统一效果。
- 新片分镜前必须先查本库、Motion Prompt 编号和 creative-research 方法库，并记录复盘状态。公开练习见 `examples/v023/study.json`。三源混剪镜头见 [LONG-FORM-HYBRID.md](LONG-FORM-HYBRID.md)。

## 按口播试拍

在有 Remotion 依赖的 motion 目录下创建临时试验目录。示例在仓库根目录执行。

```bash
mkdir -p motion/src/v022/local
python3 scripts/motion-study.py 143 motion/src/v022/local/layers.mjs
```

在该临时目录的 JSX 合成中引用，按需把 MotionStudy 放进 Sequence 内。宽高按素材比例设置。hold 为可选的停留秒数，省略时循环。正式作品把示意对象换成原创内容，使用真实口播锚点，复验尺寸、节奏与移动遮挡。不要提交私有试验目录。

```jsx
import layers from './layers.mjs';
import {MotionStudy} from '../MotionStudy';
export const Layers = () => <MotionStudy study={layers} hold={2}/>;
```

导出器拼接原生 kit、cell、署名与许可，不执行笔记文本。只支持上述同步 Canvas 包，美术图像单独查看。必须使用已审查的固定子模块，不对来源不明的本地 JS 运行生成或渲染。复用需保留上游首行和许可。未启用子模块时已有工程仍可继续使用。
