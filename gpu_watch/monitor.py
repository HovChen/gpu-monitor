from __future__ import annotations

import subprocess
import threading
import time
from typing import Any

from .collector import collect_snapshot
from .config import AppConfig
from .db import Database
from .notifier import NotificationError, Notifier


class GpuMonitor:
    def __init__(self, config: AppConfig, db: Database, notifier: Notifier):
        self.config = config
        self.db = db
        self.notifier = notifier
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._free_since_by_index: dict[str, int] = {}
        self._snapshot: dict[str, Any] = {
            "ok": False,
            "timestamp": int(time.time()),
            "gpus": [],
            "error": "monitor has not collected data yet",
        }

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self.refresh_once()
        self._thread = threading.Thread(target=self._run, name="gpu-monitor", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)

    def _run(self) -> None:
        while not self._stop.wait(self.config.poll_interval_seconds):
            self.refresh_once()

    def refresh_once(self) -> dict[str, Any]:
        try:
            snapshot = collect_snapshot(fake=self.config.fake_gpu_data)
            snapshot["thresholds"] = self.thresholds()
            self._decorate_snapshot(snapshot)
        except (FileNotFoundError, subprocess.SubprocessError, ValueError) as exc:
            snapshot = {
                "ok": False,
                "timestamp": int(time.time()),
                "gpus": [],
                "error": str(exc),
                "thresholds": self.thresholds(),
            }

        with self._lock:
            self._snapshot = snapshot

        if snapshot.get("ok"):
            self._check_subscriptions(snapshot)
        return snapshot

    def current_snapshot(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._snapshot)

    def thresholds(self) -> dict[str, int]:
        return {
            "idle_gpu_util_percent": self.config.idle_gpu_util_percent,
            "idle_memory_used_mb": self.config.idle_memory_used_mb,
            "idle_for_seconds": self.config.idle_for_seconds,
            "poll_interval_seconds": self.config.poll_interval_seconds,
        }

    def _decorate_snapshot(self, snapshot: dict[str, Any]) -> None:
        now = int(snapshot["timestamp"])
        seen_indexes: set[str] = set()

        for gpu in snapshot["gpus"]:
            index = str(gpu["index"])
            seen_indexes.add(index)
            util = gpu.get("utilization_gpu_percent")
            memory_used = gpu.get("memory_used_mb")
            free_now = (
                util is not None
                and memory_used is not None
                and util <= self.config.idle_gpu_util_percent
                and memory_used <= self.config.idle_memory_used_mb
            )
            if free_now:
                self._free_since_by_index.setdefault(index, now)
            else:
                self._free_since_by_index.pop(index, None)

            free_since = self._free_since_by_index.get(index)
            idle_for = now - free_since if free_since else 0
            gpu["free_now"] = free_now
            gpu["free_since"] = free_since
            gpu["idle_for_seconds"] = idle_for
            gpu["is_idle"] = free_now and idle_for >= self.config.idle_for_seconds

        for stale_index in list(self._free_since_by_index):
            if stale_index not in seen_indexes:
                self._free_since_by_index.pop(stale_index, None)

    def _check_subscriptions(self, snapshot: dict[str, Any]) -> None:
        now = int(snapshot["timestamp"])
        subscriptions = [sub for sub in self.db.list_subscriptions() if sub["active"]]
        gpus_by_index = {str(gpu["index"]): gpu for gpu in snapshot["gpus"]}

        for subscription in subscriptions:
            gpu = gpus_by_index.get(str(subscription["gpu_index"]))
            if not gpu or not gpu.get("is_idle"):
                continue

            last_notified_at = subscription.get("last_notified_at")
            cooldown = int(subscription.get("cooldown_seconds") or self.config.default_cooldown_seconds)
            if last_notified_at and now - int(last_notified_at) < cooldown:
                continue

            title, body = self._notification_text(gpu)
            payload = {"gpu": gpu, "subscription": subscription, "timestamp": now}
            try:
                self.notifier.send(subscription["channel"], subscription["target"], title, body, payload)
            except NotificationError as exc:
                error = str(exc)
                self.db.mark_error(subscription["id"], error)
                self.db.add_event(subscription["id"], str(gpu["index"]), subscription["channel"], title, body, False, error)
                continue

            self.db.mark_notification(subscription["id"], now)
            self.db.add_event(subscription["id"], str(gpu["index"]), subscription["channel"], title, body, True)

    def _notification_text(self, gpu: dict[str, Any]) -> tuple[str, str]:
        title = f"GPU {gpu['index']} 空闲了"
        body = "\n".join(
            [
                f"机器: {self.config.node_name}",
                f"GPU: {gpu['index']} - {gpu.get('name', '')}",
                f"利用率: {gpu.get('utilization_gpu_percent')}%",
                f"显存: {gpu.get('memory_used_mb')} / {gpu.get('memory_total_mb')} MB",
                f"温度: {gpu.get('temperature_c')} C",
                f"已连续空闲: {gpu.get('idle_for_seconds')} 秒",
                f"看板: {self.config.public_base_url}",
            ]
        )
        return title, body
