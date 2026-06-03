# API

所有 API 都返回 JSON。

如果设置了 `GPU_MONITOR_TOKEN`，API 需要携带：

```http
Authorization: Bearer <token>
```

也可以使用 query 参数：

```text
?token=<token>
```

## GET /api/health

健康检查。

```json
{
  "ok": true,
  "service": "gpu-monitor"
}
```

## GET /api/gpus

当前 GPU 快照。

```json
{
  "ok": true,
  "timestamp": 1780470000,
  "gpus": [
    {
      "index": 0,
      "uuid": "GPU-...",
      "name": "NVIDIA GeForce RTX 3090",
      "utilization_gpu_percent": 0,
      "memory_used_mb": 1,
      "memory_total_mb": 24576,
      "temperature_c": 43,
      "process_count": 0,
      "processes": [],
      "free_now": true,
      "free_since": 1780470000,
      "idle_for_seconds": 180,
      "is_idle": true
    }
  ],
  "thresholds": {
    "idle_gpu_util_percent": 5,
    "idle_memory_used_mb": 1024,
    "idle_for_seconds": 180,
    "poll_interval_seconds": 10
  }
}
```

字段说明：

| 字段 | 说明 |
| --- | --- |
| `free_now` | 当前是否满足利用率和显存阈值 |
| `is_idle` | 是否已经连续空闲达到通知阈值 |
| `idle_for_seconds` | 当前连续空闲秒数 |

## GET /api/subscriptions

列出订阅。

## POST /api/subscriptions

创建订阅。

```bash
curl -X POST http://127.0.0.1:8765/api/subscriptions \
  -H 'Content-Type: application/json' \
  -d '{"gpu_index":"0","channel":"wechat","target":"","cooldown_seconds":3600}'
```

参数：

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `gpu_index` | 是 | GPU index，例如 `"0"` |
| `channel` | 是 | `email`、`wechat` 或 `webhook` |
| `target` | 否 | 邮箱地址、WxPusher UID 或 webhook URL |
| `cooldown_seconds` | 否 | 同一订阅的通知冷却时间 |

## DELETE /api/subscriptions/:id

删除订阅。

## GET /api/events

最近通知事件。

## POST /api/test-notification

发送测试通知。

```bash
curl -X POST http://127.0.0.1:8765/api/test-notification \
  -H 'Content-Type: application/json' \
  -d '{"channel":"webhook","target":"https://example.com/hook"}'
```
