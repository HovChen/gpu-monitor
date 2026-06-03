# Notifications

GPU Monitor 支持邮箱、Server 酱、WxPusher 和通用 webhook。

编辑 `.env` 后重启服务：

```bash
systemctl --user restart gpu-monitor.service
```

## 邮箱 SMTP

```env
SMTP_HOST=smtp.example.com
SMTP_PORT=465
SMTP_TLS=ssl
SMTP_USER=you@example.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=you@example.com
SMTP_TO=you@example.com
```

`SMTP_TLS` 可选：

```text
ssl
starttls
plain
```

很多邮箱要求使用“应用专用密码”，不要直接使用网页登录密码。

## Server 酱

```env
SERVERCHAN_SENDKEY=SCTxxxxxxxx
```

页面里选择 `微信` 渠道即可。Server 酱的 key 会作为默认目标，订阅表单里的接收目标可以留空。

## WxPusher

```env
WXPUSHER_APP_TOKEN=AT_xxxxxxxx
WXPUSHER_UIDS=UID_xxxxxxxx
```

多个 UID 用英文逗号分隔：

```env
WXPUSHER_UIDS=UID_xxx,UID_yyy
```

页面里选择 `微信` 渠道即可。如果某个订阅要发给不同 UID，可以在订阅表单的接收目标里填写 UID。

## Webhook

```env
GPU_MONITOR_WEBHOOK_URL=https://example.com/gpu-monitor-hook
```

Webhook 会收到 JSON：

```json
{
  "title": "GPU 8 空闲了",
  "body": "机器: node-1\nGPU: 8 - NVIDIA ...",
  "gpu": {
    "index": 8,
    "utilization_gpu_percent": 0,
    "memory_used_mb": 1
  },
  "subscription": {
    "id": 1,
    "gpu_index": "8",
    "channel": "webhook"
  },
  "timestamp": 1780470000
}
```

## 测试通知

可以用 API 测试：

```bash
curl -X POST http://127.0.0.1:8765/api/test-notification \
  -H 'Content-Type: application/json' \
  -d '{"channel":"email","target":"you@example.com"}'
```

如果设置了 `GPU_MONITOR_TOKEN`：

```bash
curl -X POST http://127.0.0.1:8765/api/test-notification \
  -H 'Authorization: Bearer <token>' \
  -H 'Content-Type: application/json' \
  -d '{"channel":"wechat"}'
```

通知失败会记录在页面的“通知记录”和订阅的 `last_error` 中。
