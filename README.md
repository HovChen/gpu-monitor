# GPU Monitor

一个轻量 GPU 监控看板，适合放在校园网服务器上，通过 Tailscale 在手机访问。

## 功能

- 读取 `nvidia-smi`，展示每张 GPU 的利用率、显存、温度和进程数量。
- 手机浏览器访问看板。
- 订阅某张 GPU 的空闲状态。
- 当 GPU 连续空闲达到阈值后，通过邮箱、Server 酱、WxPusher 或 webhook 通知。
- 只依赖 Python 标准库，不需要 pip install。

默认空闲规则：

```text
GPU 利用率 <= 5%
显存占用 <= 1024 MB
持续 180 秒
```

## 启动

```bash
cd /data/chenhuangwei/tools/gpu-monitor
cp .env.example .env
./run.sh
```

Tailscale 内访问：

```text
http://100.66.213.50:8765
```

## 后台运行

```bash
cd /data/chenhuangwei/tools/gpu-monitor
mkdir -p ~/.config/systemd/user
cp systemd/gpu-monitor.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now gpu-monitor.service
systemctl --user status gpu-monitor.service
```

## 配置通知

编辑 `.env` 后重启服务：

```bash
systemctl --user restart gpu-monitor.service
```

### 邮箱

```env
SMTP_HOST=smtp.example.com
SMTP_PORT=465
SMTP_TLS=ssl
SMTP_USER=you@example.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=you@example.com
SMTP_TO=you@example.com
```

### 微信：Server 酱

```env
SERVERCHAN_SENDKEY=SCTxxxxxxxx
```

### 微信：WxPusher

```env
WXPUSHER_APP_TOKEN=AT_xxxxxxxx
WXPUSHER_UIDS=UID_xxxxxxxx
```

## 安全建议

如果只在 Tailscale 内访问，可以不设置 `GPU_MONITOR_TOKEN`。如果以后要通过公网中转访问，务必设置：

```env
GPU_MONITOR_TOKEN=换成一段长随机字符串
```
