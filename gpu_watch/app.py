from __future__ import annotations

import json
import mimetypes
import re
import signal
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .config import REPO_DIR, AppConfig, get_config
from .db import Database
from .monitor import GpuMonitor
from .notifier import Notifier


STATIC_DIR = REPO_DIR / "static"


class GpuRequestHandler(BaseHTTPRequestHandler):
    config: AppConfig
    db: Database
    monitor: GpuMonitor
    notifier: Notifier

    server_version = "GpuMonitor/0.1"

    def log_message(self, format: str, *args: Any) -> None:
        print("%s - - [%s] %s" % (self.address_string(), self.log_date_time_string(), format % args))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self.send_static(STATIC_DIR / "index.html")
            return
        if path.startswith("/static/"):
            self.send_static(STATIC_DIR / path.removeprefix("/static/"))
            return
        if path == "/api/health":
            self.send_json({"ok": True, "service": "gpu-monitor"})
            return

        if path.startswith("/api/") and not self.authorized(parsed.query):
            self.send_json({"ok": False, "error": "unauthorized"}, HTTPStatus.UNAUTHORIZED)
            return

        if path == "/api/gpus":
            self.send_json(self.monitor.current_snapshot())
            return
        if path == "/api/subscriptions":
            self.send_json({"ok": True, "subscriptions": self.db.list_subscriptions()})
            return
        if path == "/api/events":
            self.send_json({"ok": True, "events": self.db.recent_events()})
            return
        if path == "/api/config":
            self.send_json(
                {
                    "ok": True,
                    "channels": self.notifier.configured_channels(),
                    "thresholds": self.monitor.thresholds(),
                    "token_required": bool(self.config.access_token),
                }
            )
            return

        self.send_json({"ok": False, "error": "not found"}, HTTPStatus.NOT_FOUND)

    def do_HEAD(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self.send_static(STATIC_DIR / "index.html", head_only=True)
            return
        if path.startswith("/static/"):
            self.send_static(STATIC_DIR / path.removeprefix("/static/"), head_only=True)
            return
        if path == "/api/health":
            self.send_json({"ok": True, "service": "gpu-monitor"}, head_only=True)
            return

        self.send_json({"ok": False, "error": "not found"}, HTTPStatus.NOT_FOUND, head_only=True)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/") and not self.authorized(parsed.query):
            self.send_json({"ok": False, "error": "unauthorized"}, HTTPStatus.UNAUTHORIZED)
            return

        if parsed.path == "/api/subscriptions":
            self.handle_create_subscription()
            return
        if parsed.path == "/api/test-notification":
            self.handle_test_notification()
            return

        self.send_json({"ok": False, "error": "not found"}, HTTPStatus.NOT_FOUND)

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/") and not self.authorized(parsed.query):
            self.send_json({"ok": False, "error": "unauthorized"}, HTTPStatus.UNAUTHORIZED)
            return

        match = re.fullmatch(r"/api/subscriptions/(\d+)", parsed.path)
        if match:
            deleted = self.db.delete_subscription(int(match.group(1)))
            self.send_json({"ok": deleted})
            return

        self.send_json({"ok": False, "error": "not found"}, HTTPStatus.NOT_FOUND)

    def handle_create_subscription(self) -> None:
        data = self.read_json()
        gpu_index = str(data.get("gpu_index", "")).strip()
        channel = str(data.get("channel", "")).strip()
        target = str(data.get("target", "")).strip()
        label = str(data.get("label", "")).strip()
        cooldown_seconds = int(data.get("cooldown_seconds") or self.config.default_cooldown_seconds)

        if not gpu_index:
            self.send_json({"ok": False, "error": "gpu_index is required"}, HTTPStatus.BAD_REQUEST)
            return
        if channel not in {"email", "wechat", "webhook"}:
            self.send_json({"ok": False, "error": "channel must be email, wechat or webhook"}, HTTPStatus.BAD_REQUEST)
            return
        if cooldown_seconds < 60:
            self.send_json({"ok": False, "error": "cooldown_seconds must be at least 60"}, HTTPStatus.BAD_REQUEST)
            return

        subscription = self.db.create_subscription(gpu_index, channel, target, label, cooldown_seconds)
        self.send_json({"ok": True, "subscription": subscription}, HTTPStatus.CREATED)

    def handle_test_notification(self) -> None:
        data = self.read_json()
        channel = str(data.get("channel", "")).strip()
        target = str(data.get("target", "")).strip()
        title = "GPU Monitor 测试通知"
        body = "这是一条测试消息。如果你收到它，说明通知渠道已经配置成功。"

        try:
            self.notifier.send(channel, target, title, body, {"test": True})
        except Exception as exc:
            self.send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
            return

        self.send_json({"ok": True})

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return {}
        return data if isinstance(data, dict) else {}

    def authorized(self, query: str) -> bool:
        if not self.config.access_token:
            return True
        header = self.headers.get("Authorization", "")
        if header == f"Bearer {self.config.access_token}":
            return True
        token = parse_qs(query).get("token", [""])[0]
        return token == self.config.access_token

    def send_static(self, path: Path, head_only: bool = False) -> None:
        try:
            resolved = path.resolve()
            static_root = STATIC_DIR.resolve()
            if static_root not in resolved.parents and resolved != static_root:
                raise FileNotFoundError
            body = resolved.read_bytes()
        except FileNotFoundError:
            self.send_json({"ok": False, "error": "not found"}, HTTPStatus.NOT_FOUND)
            return

        content_type, _ = mimetypes.guess_type(str(resolved))
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def send_json(
        self,
        payload: dict[str, Any],
        status: HTTPStatus = HTTPStatus.OK,
        head_only: bool = False,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not head_only:
            self.wfile.write(body)


def make_handler(config: AppConfig, db: Database, monitor: GpuMonitor, notifier: Notifier) -> type[GpuRequestHandler]:
    class Handler(GpuRequestHandler):
        pass

    Handler.config = config
    Handler.db = db
    Handler.monitor = monitor
    Handler.notifier = notifier
    return Handler


def run() -> None:
    config = get_config()
    db = Database(config.database_path)
    notifier = Notifier(config)
    monitor = GpuMonitor(config, db, notifier)
    monitor.start()

    handler = make_handler(config, db, monitor, notifier)
    httpd = ThreadingHTTPServer((config.host, config.port), handler)

    def shutdown(_signum: int, _frame: Any) -> None:
        monitor.stop()
        httpd.shutdown()

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    print(f"GPU monitor listening on http://{config.host}:{config.port}")
    try:
        httpd.serve_forever()
    finally:
        monitor.stop()
        httpd.server_close()


if __name__ == "__main__":
    run()
