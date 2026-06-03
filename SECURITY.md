# Security Policy

## 支持版本

当前项目仍在早期阶段，安全修复会优先进入 `main` 分支。

## 安全建议

- 不要把 `.env` 提交到 GitHub。
- 如果服务暴露到公网或共享网络，务必设置 `GPU_MONITOR_TOKEN`。
- 优先通过 Tailscale、ZeroTier、WireGuard 或学校 VPN 访问。
- 使用公网反向代理时启用 HTTPS。
- 邮箱密码建议使用应用专用密码。
- Webhook URL、Server 酱 key、WxPusher token 都应视为密钥。

## 报告安全问题

请不要公开提交包含密钥、token、服务器地址或私有网络拓扑的信息。可以通过 GitHub Security Advisory 或私下联系维护者报告。
