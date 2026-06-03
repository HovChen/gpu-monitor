# Contributing

欢迎贡献 bug fix、文档、通知渠道和部署方式。

## 本地开发

```bash
git clone https://github.com/your-name/gpu-monitor.git
cd gpu-monitor
python3 -m unittest discover -s tests
GPU_MONITOR_FAKE_DATA=1 ./run.sh
```

## 提交前检查

```bash
./scripts/doctor.sh
python3 -m py_compile gpu_watch/*.py
```

## 代码风格

- 优先保持零第三方依赖。
- 面向普通 Linux 用户部署，避免要求 root。
- 新通知渠道应使用标准库实现，或把依赖设计为可选。
- 不要提交 `.env`、SQLite 数据库或机器特定配置。

## Pull Request 建议

请说明：

- 解决了什么问题。
- 如何测试。
- 是否影响现有 `.env` 配置或 API。
