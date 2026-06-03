from __future__ import annotations

import os
import socket
from dataclasses import dataclass
from pathlib import Path


PACKAGE_DIR = Path(__file__).resolve().parent
REPO_DIR = PACKAGE_DIR.parent
APP_HOME = Path(os.getenv("GPU_MONITOR_HOME", str(REPO_DIR))).resolve()


def load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def env_str(name: str, default: str) -> str:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


load_env_file(APP_HOME / ".env")


@dataclass(frozen=True)
class AppConfig:
    host: str = env_str("GPU_MONITOR_HOST", "0.0.0.0")
    port: int = env_int("GPU_MONITOR_PORT", 8765)
    node_name: str = env_str("GPU_MONITOR_NODE_NAME", socket.gethostname())
    database_path: Path = Path(os.getenv("GPU_MONITOR_DB", str(APP_HOME / "data" / "gpu_monitor.sqlite3")))
    access_token: str = env_str("GPU_MONITOR_TOKEN", "")
    poll_interval_seconds: int = env_int("GPU_MONITOR_POLL_SECONDS", 10)
    idle_gpu_util_percent: int = env_int("GPU_IDLE_UTIL_PERCENT", 5)
    idle_memory_used_mb: int = env_int("GPU_IDLE_MEMORY_MB", 1024)
    idle_for_seconds: int = env_int("GPU_IDLE_FOR_SECONDS", 180)
    default_cooldown_seconds: int = env_int("GPU_NOTIFY_COOLDOWN_SECONDS", 3600)
    fake_gpu_data: bool = env_bool("GPU_MONITOR_FAKE_DATA", False)

    smtp_host: str = os.getenv("SMTP_HOST", "")
    smtp_port: int = env_int("SMTP_PORT", 465)
    smtp_user: str = os.getenv("SMTP_USER", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")
    smtp_from: str = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", "gpu-monitor@localhost"))
    smtp_to: str = os.getenv("SMTP_TO", "")
    smtp_tls: str = os.getenv("SMTP_TLS", "ssl").lower()

    serverchan_sendkey: str = os.getenv("SERVERCHAN_SENDKEY", "")
    wxpusher_app_token: str = os.getenv("WXPUSHER_APP_TOKEN", "")
    wxpusher_uids: str = os.getenv("WXPUSHER_UIDS", "")

    webhook_url: str = os.getenv("GPU_MONITOR_WEBHOOK_URL", "")

    @property
    def public_base_url(self) -> str:
        return env_str("GPU_MONITOR_PUBLIC_URL", f"http://127.0.0.1:{self.port}")


def get_config() -> AppConfig:
    return AppConfig()
