---
name: savextube
description: Use when user sends a video or audio URL (YouTube, Bilibili, Douyin, Instagram, X/Twitter, Apple Music, magnet link, etc.) and wants it downloaded to NAS, or needs to retry/cancel downloads, transcribe media, summarize transcripts, generate mind maps, or manage jobs, history, subscriptions, access keys, settings, cookies, Telegram sessions, WeChat bots, logs, or monitoring. Triggers on "下载", "保存到NAS", "下载状态", "重试下载", "取消下载", "转文字", "转写", "总结", "脑图", "导入cookie", "订阅", or any media link.
---

# SaveXTube CLI (`sxt`)

`sxt` 通过 HTTP API 与 SaveXTube 服务交互。认证自动从 `~/.config/savextube/cli.json` 读取（可用环境变量 `SXT_SERVER` / `SXT_TOKEN` 临时覆盖）。

```bash
sxt login http://<IP>:8530 -u admin   # 首次登录（密码隐藏输入；启用 2FA 会提示输入验证码）
```

> 入口命令是 `sxt`，不是 `sx`。下文所有示例均以 `sxt` 开头。

## 提交下载 (`dl`)

`dl` 只负责提交一个 URL，返回 `job_id`。任务管理（查看/保存/删除）见下文 `job`。

```bash
sxt dl '<URL>'                         # 提交下载，立即返回 job_id
sxt dl '<URL>' --wait                  # 阻塞等待下载完成
sxt dl '<URL>' --transfer              # 下载完成后取回本机
sxt dl '<URL>' --transfer --delete-source   # 取回成功后删除 NAS 源文件
sxt dl '<URL>' --json                  # 输出 JSON
```

磁力链接同样用 `sxt dl 'magnet:?xt=urn:btih:...'`，由服务端 `magnet.preferred_handler` 决定走 115 还是 qBittorrent（见 `set magnet`）。

## 任务队列 (`job`)

```bash
sxt job list                           # 查看队列
sxt job list --status downloading      # 只看进行中
sxt job list --platform youtube        # 按平台
sxt job list --search 关键词            # 搜索
sxt job list --limit 10

sxt job show <job_id>                  # 任务详情
sxt job show <job_id> --files          # 只看文件列表
sxt job show <job_id> --file 0         # 看指定文件序号详情
sxt job show <job_id> --json
sxt job watch <job_id>                 # 持续显示实时下载进度，默认每 2 秒轮询
sxt job watch <job_id> --interval 5 --jsonl  # Agent/IM 使用的 JSON Lines 事件流
sxt job retry <job_id>                 # 重新提交失败任务的原始 URL
sxt job retry <job_id> --wait --json   # 等待新任务结束；再次失败时返回非零
sxt job cancel <job_id>                # 取消 pending/running/downloading 任务
sxt job cancel <job_id> --json

sxt job save <job_id>                  # 下载到本机
sxt job save <job_id> -o ~/Downloads/  # 指定路径
sxt job save <job_id> --file 0         # 下载指定文件

sxt job del <job_id>                   # 删除单个任务（需确认）
sxt job del <job_id> --yes             # 跳过确认
sxt job del --all --yes                # 清空队列
```

## 历史 (`his`)

```bash
sxt his list
sxt his list --status done --platform bilibili --limit 20
sxt his list --search 关键词
sxt his list --type music              # 按类型: video/image/music/album/track(=single)/playlist

sxt his show <id>                      # id 是数字
sxt his show <id> --files
sxt his show <id> --file 0
sxt his show <id> --json

sxt his video save <id>                # 下载历史原媒体到本机
sxt his video save <id> -o ~/Downloads/

# 语音转写 (ASR)
sxt his asr <id>                       # 发起转写
sxt his text <id>                      # asr 的易懂别名
sxt his asr <id> --wait                # 发起并等待完成（默认超时 3600s）
sxt his asr <id> --wait --timeout 7200
sxt his asr <id> --status              # 仅查询转写状态
sxt his asr <id> --force               # 覆盖已有转写结果
sxt his asr save <id>                  # 下载转写文本（markdown）
sxt his asr save <id> -o out.md
sxt his text save <id> -o out.md       # 与 asr save 等价

# 转写后的 AI 处理（先在 Web 设置中配置当前用户的 LLM）
sxt his summary <id> -o summary.md     # 生成并下载 Markdown 文字总结
sxt his summary <id> -o summary.md --json
sxt his mindmap <id> -o mindmap.xmind # 生成并下载 XMind 思维导图
sxt his mindmap <id> -o mindmap.xmind --json

sxt his del <id>                       # 删除单条（需确认）
sxt his del <id> --yes
sxt his del --all --yes                # 清空历史
```

## 订阅 (`sub`)

```bash
sxt sub list
sxt sub list --sub                     # 只看订阅下载
sxt sub list --fav                     # 只看收藏下载
sxt sub list --platform bilibili --media video

sxt sub add '<URL>' -p bilibili -i 60              # 订阅（-p 平台 -i 间隔分钟 -m 类型 -t 方式）
sxt sub add '<URL>' -p douyin -m image -i 120
sxt sub fav '<URL>' -p bilibili                    # 添加收藏夹下载（等价 -t fav）

sxt sub run <id>                       # 立即执行一次
sxt sub toggle <id>                    # 启停切换
sxt sub del <id>                       # 需确认
sxt sub del <id> --yes
```

平台名支持别名：`b/bili`→Bilibili、`yt/youtube`→YouTube、`x/tw/twitter`→X、`dy/douyin`→Douyin、`tk/tiktok`→TikTok。

## 访问密钥 (`key`)

用于外部脚本以 API token 方式调用服务。

```bash
sxt key list
sxt key add "我的脚本"                  # 创建密钥（仅显示一次，立即保存！）
sxt key toggle <id>                    # 启停切换
sxt key del <id>                       # 需确认
sxt key del <id> --yes
```

## 设置 (`set`)

### 通用

```bash
sxt set list                           # 列出所有设置
sxt set get <section.key>              # 查看单个（敏感值隐藏）
sxt set <section.key> <value>          # 修改（敏感项不回显，不带 value 时隐藏输入）
sxt set list --json
sxt set get <section.key> --json
sxt set import <file.toml>             # 从 TOML 导入
sxt set export <file.toml>             # 导出到 TOML（文件权限自动 600）
```

### 代理 / qBittorrent / 磁力

```bash
sxt set proxy <url>                    # 设置代理
sxt set proxy get                      # 查看代理

sxt set qb get host|port|username|password   # 查看 qB 配置
sxt set qb host <host>
sxt set qb port <port>
sxt set qb username <user>
sxt set qb password                    # 不带值时隐藏输入

sxt set magnet get                     # 查看磁力处理器
sxt set magnet auto                    # 自动（115 优先，qb 回退）
sxt set magnet 115                     # 强制 115 网盘
sxt set magnet qb                      # 强制 qBittorrent
```

### Telegram

```bash
sxt set tg get                         # 查看全部配置
sxt set tg get token|api-id|api-hash|allow|auto-dl   # 查看单项
sxt set tg token [token]               # 不带值时隐藏输入
sxt set tg api-id <id>
sxt set tg api-hash [hash]             # 不带值时隐藏输入
sxt set tg allow <user_ids>            # 逗号分隔
sxt set tg auto-dl on|off
sxt set tg session [phone]             # 交互式生成并保存 Telethon session（发码→验证→可选二步密码）
```

`telegram` 是 `tg` 的兼容别名。

### Cookie 管理

统一入口 `sxt set cookie`，也支持各平台快捷形式 `sxt set <platform> cookie`。

```bash
sxt set cookie list                                     # 列出支持的平台
sxt set cookie export <platform> [file]                 # 导出；不带 file 输出到终端
sxt set cookie show <platform>                          # export 的别名
sxt set cookie update <platform> <file>                 # 导入 cookie 文件

# 平台快捷形式（查看 / 导入）
sxt set <platform> cookie               # 查看当前 cookie（含敏感信息）
sxt set <platform> cookie <file>        # 导入
```

平台缩写：`ncm`(网易云) `am`(Apple Music) `qm`(QQ 音乐) `b`(B 站) `yt`(YouTube) `x`(X/Twitter) `dy`(抖音) `ig`(Instagram) `ks`(快手) `wcc`(微信视频号) `ph`(Pornhub) `115`(115 网盘)。

### 微信机器人 (`wcbot`)

多登录 profile 管理，`wechat` 是兼容别名。

```bash
sxt set wcbot list                                # 列出 profiles
sxt set wcbot status [profile_id]                 # 查看状态，默认 default
sxt set wcbot add [name]                          # 新增 profile
sxt set wcbot scan [profile_id]                   # 启动并保存扫码二维码，默认 default
sxt set wcbot relogin [profile_id]                # 重新登录
sxt set wcbot stop [profile_id]                   # 停止
sxt set wcbot del <profile_id>                    # 删除（default 不可删）
sxt set wcbot reply on|off                        # 下载完成后发文件到微信
sxt set wcbot delete-source on|off                # 发送成功后删 NAS 源文件
```

### 平台设置

```bash
# 网易云（别名: ncm, netease）
sxt set ncm get [quality|lyrics|artist-info|cover|dir|album-fmt|song-fmt|lyrics-merge]
sxt set ncm quality 无损|320k|192k|128k
sxt set ncm lyrics on|off
sxt set ncm alias list
sxt set ncm alias add <歌手> <别名>
sxt set ncm alias rm <歌手>

# Apple Music（别名: am, applemusic）
sxt set am get [amdp|decrypt|fetch|region]
sxt set am amdp on|off
sxt set am decrypt <host>            # 如 192.168.1.1:10020
sxt set am fetch <host>              # 如 192.168.1.1:20020
sxt set am region cn|us|jp|gb

# QQ 音乐（别名: qm, qqmusic）
sxt set qm get [quality|lyrics|dir|album-fmt|song-fmt]
sxt set qm quality 无损|320k|192k|128k

# B 站（别名: b, bili）
sxt set b get [quality|poll|cover|ugc|multi-p|danmaku|subtitles]
sxt set b quality 2160P|1080P|720P|480P
sxt set b poll 600                   # 订阅轮询间隔（秒）

# YouTube（别名: yt, youtube）
sxt set yt get [quality|mp4|cover|subtitles|ts-naming|auto-tags|audio-only|mix-playlist]
sxt set yt quality 2160P|1080P|720P|480P
sxt set yt mp4 on|off

# X/Twitter（别名: x）
sxt set x get [quality]
sxt set x quality 1080P|720P|480P
```

quality 也可用快捷参数：`sxt set b -p 1080P`、`sxt set yt -p 4K`（仅大写枚举值）。

## 监控 & 日志

```bash
sxt mon list                          # 所有用户统计
sxt mon list --user admin             # 指定用户
sxt mon list --watch --interval 10    # 轮询刷新（秒）
sxt mon list --json

sxt log                               # 最近 200 行
sxt log -n 500
sxt log follow                        # 实时跟踪（SSE 流）
sxt log -f                            # 等价于 follow
sxt log --json                        # follow 不支持 --json
```

## 连通性诊断 (`doctor`)

一键测试代理与各平台 cookie 有效性。

```bash
sxt doctor                            # 表格输出：代理 / Cookies / 汇总
sxt doctor --json
```

## 其他

```bash
sxt whoami
sxt whoami --json
sxt -v
sxt logout
sxt completion bash|zsh|fish          # 生成 shell 补全脚本
```

## Workflows

### 用户发链接

```bash
sxt dl '<URL>'
```

拿到 `job_id` 后运行 `sxt job watch <job_id> --interval 5 --jsonl`，直到 `status` 为 `done`/`failed`。不要使用 `sxt log` 推断下载进度。

向 IM 推送时遵循以下规则：

1. 提交成功后立即发送一次 `pending`。
2. 读取 JSONL 事件中的 `progress`、`downloaded_bytes`、`total_bytes`、`speed_mbps`、`eta_seconds`、`file_path`。
3. 下载过程中复用并更新同一条进度消息；最多每 10 秒推送一次，避免每轮产生新消息。
4. `done` 时发送最终大小和文件路径；`failed` 时发送错误原因并停止。

若 `sxt job watch` 不存在，先检查 `sxt -v`；该命令要求 `savextube-cli>=0.1.5`，不要静默回退成只报告开始和结束。

当事件终态为 `failed` 时，先把错误原因告诉用户；用户要求重试时执行 `sxt job retry <job_id>`，
它会创建新的任务 ID。用户要求停止进行中任务时执行 `sxt job cancel <job_id>`，不要用 `job del`
代替取消。`retry` 和 `cancel` 要求 `savextube-cli>=0.1.7`。

### 视频转文字、总结和脑图

```bash
sxt his list --status done --type video --json
sxt his text <id> --wait --timeout 3600 --json
sxt his summary <id> -o ./summary.md --json
sxt his mindmap <id> -o ./mindmap.xmind --json
```

先完成转写，再生成总结或脑图。转写使用当前用户在 Web 设置中的 ASR 配置；总结和脑图使用当前
用户的 LLM 配置。不要把 API Key 放在命令行。`text`、`summary` 和 `mindmap` 要求
`savextube-cli>=0.1.7`；带 `--json` 时，从 `path` 字段读取本机保存路径。

### 下载到本机

```bash
sxt job save <job_id> -o ~/Downloads/        # 从队列任务
sxt his video save <id> -o ~/Downloads/      # 从历史记录
```

### 导入 cookie

1. 确认平台缩写和文件路径
2. `sxt set <platform> cookie <file>` 或 `sxt set cookie update <platform> <file>`

```bash
sxt set b cookie ~/Downloads/bilibili.txt
sxt set yt cookie ~/Downloads/youtube.txt
sxt set 115 cookie ~/Downloads/115.txt
```

导入后可用 `sxt doctor` 校验 cookie 是否生效。

### 修改平台设置

```bash
sxt set yt mp4 on
sxt set yt quality 2160P
sxt set ncm quality 无损
sxt set b quality 1080P
sxt set b poll 600
```

### 配置 Telegram

```bash
sxt set tg token 12345:abcde
sxt set tg api-id 123456
sxt set tg api-hash abcd1234
sxt set tg allow 111111111,222222222
sxt set tg session +8613812345678     # 交互式生成 session
```

### 微信机器人扫码登录

```bash
sxt set wcbot add 我的微信
sxt set wcbot scan 我的微信           # 终端打印二维码，或用系统查看器打开
sxt set wcbot reply on                # 下载完成后回传微信
```

## Error Handling

| 错误 | 解决 |
|------|------|
| `未配置服务地址` | `sxt login http://IP:8530` |
| `未登录` / `401` | `sxt login` 重新登录 |
| `连接失败` | 服务未运行或 IP 不通 |
| `job not found` | `sxt job list` 确认 ID |
| `只有失败任务可以重试` | 用 `sxt job show <id>` 确认状态；仅 `failed` 可执行 `job retry` |
| `job not found or not cancellable` | 任务已结束或不存在；仅进行中任务可取消 |
| `请先生成转写文本` | 先执行 `sxt his text <id> --wait` |
| `LLM API Key 未配置` | 在 Web 设置中配置当前用户的 LLM 后重试总结或脑图 |
| `设置不存在` | `sxt set list` 查可用 key |
| `历史 ID 必须是整数` | `sxt his list` 取数字 ID |
| 删除/清空提示确认 | 加 `--yes` 跳过 |

