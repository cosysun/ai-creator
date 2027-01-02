# v0.23 引擎原生 Stock B-roll

用语义关键词取无水印实拍，标准化后交给 Remotion `<OffthreadVideo>`。素材只作氛围、环境和呼吸，不代替产品实操或数据证据。公开仓库不保存下载成片，不写入 API Key。

Pexels 是本版主选：官方 Videos API、可按方向检索、许可允许在作品中使用。星数规则针对 GitHub 项目；本管线直接对接官方 HTTP 接口，不另引入低星下载器。署名写入每条元数据，成片说明保留 `Video by … on Pexels`。

## 检索与缓存

密钥只放本地环境变量 `PEXELS_API_KEY`，请求头使用原始 key，不写日志、不进 Git。无密钥时用 `--mock`，测试与示例都走这条离线路径。

```bash
python3 scripts/broll.py search --query "server room" --orientation landscape --min-width 1920 --min-height 1080 --min-duration 4 --max-duration 12 --mock
python3 scripts/broll.py fetch --query "server room" --aspect 16:9 --mock --cache .cache/broll
python3 scripts/broll.py prepare --query "server room" --aspect 16:9 --grade cinematic --mock inbox/private/broll/server.mp4
```

- 接口：`GET https://api.pexels.com/v1/videos/search`，支持 `query`、`orientation`（landscape / portrait / square）、`size`。
- 本地再过滤最低分辨率、时长。16:9 默认至少 1920×1080；3:4 取竖屏且至少 1080×1440，过高的 9:16 源在标准化时居中裁切。
- 同一检索指纹命中本地 `search-*.json`；同一 Pexels ID 只保留一份 `pexels-<id>.mp4` 和归属 JSON。
- 缓存目录默认 `.cache/broll`，可用 `--cache` 或 `BROLL_CACHE` 改到私有位置。`*.mp4` 已被忽略。

未授权不访问 Pexels。商业交付前自行核对该条素材的当前许可与画面内容。

## 标准化

`normalize` 用 ffmpeg 统一画幅、30 fps、`yuv420p`、H.264，并 `-an` 去掉原声，避免和口播抢轨。输出可直接被 `<OffthreadVideo>` 按帧读取。

调色预设：

| 预设 | 用途 |
| --- | --- |
| `none` | 只做几何与帧率标准化 |
| `dark` | 轻微压暗、降饱和 |
| `vignette` | 暗调加暗角 |
| `cinematic` | 默认电影感暗调与暗角 |

不要把随机库存画面当墙纸铺在大段字幕后面。HUD 只留一块克制浮层，呼吸镜不加标题。混剪规则见 [LONG-FORM-HYBRID.md](LONG-FORM-HYBRID.md)。
