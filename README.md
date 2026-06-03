# 🖥️ GPU Monitor

轻量、无第三方依赖的 NVIDIA GPU 监控看板。适合放在实验室、校园网、内网或个人服务器上，通过手机浏览器查看 GPU 占用，并在指定 GPU 空闲时通过微信、邮箱或 webhook 发送通知。

仓库地址：[github.com/HovChen/gpu-monitor](https://github.com/HovChen/gpu-monitor)

## ✨ 特性

- 📊 自动读取 `nvidia-smi`，支持不同数量、型号和显存的 NVIDIA GPU。
- 📱 手机友好的 Web 看板，展示利用率、显存、温度、进程数量和空闲时长。
- 🔔 支持订阅某张 GPU 的空闲状态。
- ⏱️ 空闲判断使用稳定窗口，避免瞬时 0% 误报。
- ✉️ 通知渠道支持邮箱 SMTP、Server 酱、WxPusher 和通用 JSON webhook。
- 🗃️ SQLite 保存订阅和通知记录。
- 🧩 只依赖 Python 标准库，不需要 `pip install`。
- ⚙️ 提供 user systemd 安装脚本，适合普通用户部署。

默认空闲规则：

```text
GPU 利用率 <= 5%
显存占用 <= 1024 MB
持续 180 秒
```

## 🎯 适用场景

- 实验室 GPU 工作站。
- 学校校园网内机器，手机通过 Tailscale / ZeroTier / 学校 VPN 访问。
- 只有出站公网访问、没有公网入站端口的服务器。
- 想订阅某张 GPU 何时释放出来的人。

## ✅ 系统要求

- Linux
- Python 3.10+
- `nvidia-smi`
- NVIDIA GPU

AMD、Apple 和 Intel GPU 暂不支持。

## 🚀 快速开始

```bash
git clone https://github.com/HovChen/gpu-monitor.git
cd gpu-monitor
cp .env.example .env
./run.sh
```

默认监听：

```text
http://127.0.0.1:8765
```

如果服务器已经接入 Tailscale，可以在手机上访问：

```text
http://<server-tailscale-ip>:8765
```

## 🧰 后台运行

推荐使用仓库里的 user systemd 安装脚本：

```bash
./scripts/install-user-service.sh
```

常用管理命令：

```bash
systemctl --user status gpu-monitor.service
systemctl --user restart gpu-monitor.service
systemctl --user stop gpu-monitor.service
```

卸载 user systemd 服务：

```bash
./scripts/uninstall-user-service.sh
```

## ⚙️ 配置

编辑 `.env` 后重启服务：

```bash
systemctl --user restart gpu-monitor.service
```

常用配置：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `GPU_MONITOR_HOST` | `0.0.0.0` | Web 服务监听地址 |
| `GPU_MONITOR_PORT` | `8765` | Web 服务端口 |
| `GPU_MONITOR_PUBLIC_URL` | `http://127.0.0.1:8765` | 通知消息里的看板链接 |
| `GPU_MONITOR_NODE_NAME` | 系统 hostname | 通知消息里的机器名 |
| `GPU_MONITOR_TOKEN` | 空 | 可选 API 访问令牌 |
| `GPU_IDLE_UTIL_PERCENT` | `5` | 空闲 GPU 利用率阈值 |
| `GPU_IDLE_MEMORY_MB` | `1024` | 空闲显存占用阈值 |
| `GPU_IDLE_FOR_SECONDS` | `180` | 连续空闲多久才触发通知 |
| `GPU_MONITOR_POLL_SECONDS` | `10` | 采集间隔 |
| `GPU_NOTIFY_COOLDOWN_SECONDS` | `3600` | 同一订阅通知冷却时间 |

完整配置见 [.env.example](.env.example)。

## 🔔 通知渠道

### ✉️ 邮箱

```env
SMTP_HOST=smtp.example.com
SMTP_PORT=465
SMTP_TLS=ssl
SMTP_USER=you@example.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=you@example.com
SMTP_TO=you@example.com
```

### 💬 微信：Server 酱

```env
SERVERCHAN_SENDKEY=SCTxxxxxxxx
```

### 💬 微信：WxPusher

```env
WXPUSHER_APP_TOKEN=AT_xxxxxxxx
WXPUSHER_UIDS=UID_xxxxxxxx
```

更多配置见 [docs/notifications.md](docs/notifications.md)。

## 🔐 安全建议

如果只在 Tailscale、ZeroTier 或学校 VPN 内访问，可以不设置 `GPU_MONITOR_TOKEN`。如果通过公网中转、反向代理或共享网络访问，建议设置访问令牌：

```bash
./scripts/generate-token.sh
```

然后写入 `.env`：

```env
GPU_MONITOR_TOKEN=生成的长随机字符串
```

页面会在浏览器本地保存 token，并在 API 请求中自动携带。

## 🔌 API

常用接口：

```text
GET    /api/health
GET    /api/gpus
GET    /api/subscriptions
POST   /api/subscriptions
DELETE /api/subscriptions/:id
GET    /api/events
POST   /api/test-notification
```

详情见 [docs/api.md](docs/api.md)。

## 🛠️ 开发

运行测试：

```bash
python3 -m unittest discover -s tests
```

本地无 NVIDIA GPU 时，可以用假数据启动：

```bash
GPU_MONITOR_FAKE_DATA=1 ./run.sh
```

诊断环境：

```bash
./scripts/doctor.sh
```

## 📁 项目结构

```text
gpu-monitor/
├─ gpu_watch/          # 后端服务、采集、订阅和通知逻辑
├─ static/             # 手机看板页面
├─ scripts/            # 安装、卸载、诊断脚本
├─ systemd/            # user systemd service 模板
├─ docs/               # 部署、通知、API 文档
└─ tests/              # 单元测试
```

## ⚠️ 限制

- 当前只支持 NVIDIA GPU。
- 订阅以 GPU index 绑定，例如 `GPU 0`。不同机器上的 index 可能对应不同物理卡。
- 服务不做用户系统审计或任务管理，只提供只读监控和通知。
- 微信个人号没有官方通用推送 API，因此微信通知通过 Server 酱或 WxPusher 实现。

## 📄 License

MIT. See [LICENSE](LICENSE).
