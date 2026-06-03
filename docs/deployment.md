# Deployment

本文档介绍几种常见部署方式。

## 1. 普通前台运行

适合快速测试：

```bash
cp .env.example .env
./run.sh
```

默认地址：

```text
http://127.0.0.1:8765
```

## 2. User systemd

适合没有 root 权限的普通用户。

```bash
./scripts/install-user-service.sh
```

脚本会：

- 检查 Python 版本。
- 如果缺少 `.env`，从 `.env.example` 复制一份。
- 根据当前项目路径生成 `~/.config/systemd/user/gpu-monitor.service`。
- 启动并 enable `gpu-monitor.service`。

查看状态：

```bash
systemctl --user status gpu-monitor.service
```

重启：

```bash
systemctl --user restart gpu-monitor.service
```

卸载：

```bash
./scripts/uninstall-user-service.sh
```

如果希望用户退出 SSH 后服务仍继续运行，部分系统需要管理员执行：

```bash
sudo loginctl enable-linger "$USER"
```

## 3. 校园网 / 内网访问

如果服务器只能在校园网内访问，但服务器能访问公网，推荐以下方案。

### Tailscale / ZeroTier

服务器和手机加入同一个私有网络后，手机访问：

```text
http://<server-tailscale-ip>:8765
```

`.env` 里建议设置：

```env
GPU_MONITOR_PUBLIC_URL=http://<server-tailscale-ip>:8765
```

### 学校 VPN

手机或电脑连接学校 VPN 后，访问服务器的校园网 IP：

```text
http://<campus-ip>:8765
```

### 公网中转

如果需要给多人访问，可以用 VPS、frp、Cloudflare Tunnel 或反向 SSH 隧道做中转。此时务必设置：

```env
GPU_MONITOR_TOKEN=一段长随机字符串
```

并在外层反向代理上启用 HTTPS。

## 4. 端口和防火墙

服务默认监听 `0.0.0.0:8765`。如果只想允许本机访问：

```env
GPU_MONITOR_HOST=127.0.0.1
```

如果用 Tailscale 访问，通常不需要开放公网防火墙端口。
