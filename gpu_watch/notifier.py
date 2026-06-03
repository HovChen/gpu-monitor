from __future__ import annotations

import json
import smtplib
import urllib.parse
import urllib.request
from email.message import EmailMessage
from typing import Any

from .config import AppConfig


class NotificationError(RuntimeError):
    pass


class Notifier:
    def __init__(self, config: AppConfig):
        self.config = config

    def configured_channels(self) -> dict[str, bool]:
        return {
            "email": bool(self.config.smtp_host and (self.config.smtp_to or self.config.smtp_user)),
            "wechat": bool(self.config.serverchan_sendkey or self.config.wxpusher_app_token),
            "webhook": bool(self.config.webhook_url),
        }

    def send(self, channel: str, target: str, title: str, body: str, payload: dict[str, Any]) -> None:
        if channel == "email":
            self.send_email(target, title, body)
            return
        if channel == "wechat":
            self.send_wechat(target, title, body)
            return
        if channel == "webhook":
            self.send_webhook(target or self.config.webhook_url, title, body, payload)
            return
        raise NotificationError(f"Unsupported notification channel: {channel}")

    def send_email(self, target: str, title: str, body: str) -> None:
        if not self.config.smtp_host:
            raise NotificationError("SMTP_HOST is not configured")

        recipient = target or self.config.smtp_to
        if not recipient:
            raise NotificationError("Email recipient is empty")

        message = EmailMessage()
        message["Subject"] = title
        message["From"] = self.config.smtp_from
        message["To"] = recipient
        message.set_content(body)

        if self.config.smtp_tls == "starttls":
            with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port, timeout=15) as smtp:
                smtp.starttls()
                self._smtp_login(smtp)
                smtp.send_message(message)
        elif self.config.smtp_tls == "plain":
            with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port, timeout=15) as smtp:
                self._smtp_login(smtp)
                smtp.send_message(message)
        else:
            with smtplib.SMTP_SSL(self.config.smtp_host, self.config.smtp_port, timeout=15) as smtp:
                self._smtp_login(smtp)
                smtp.send_message(message)

    def _smtp_login(self, smtp: smtplib.SMTP) -> None:
        if self.config.smtp_user:
            smtp.login(self.config.smtp_user, self.config.smtp_password)

    def send_wechat(self, target: str, title: str, body: str) -> None:
        if self.config.serverchan_sendkey:
            self.send_serverchan(title, body)
            return
        if self.config.wxpusher_app_token:
            self.send_wxpusher(target, title, body)
            return
        raise NotificationError("SERVERCHAN_SENDKEY or WXPUSHER_APP_TOKEN is not configured")

    def send_serverchan(self, title: str, body: str) -> None:
        url = f"https://sctapi.ftqq.com/{self.config.serverchan_sendkey}.send"
        form = urllib.parse.urlencode({"title": title, "desp": body}).encode("utf-8")
        self._post(url, form, "application/x-www-form-urlencoded")

    def send_wxpusher(self, target: str, title: str, body: str) -> None:
        uids = [item.strip() for item in (target or self.config.wxpusher_uids).split(",") if item.strip()]
        if not uids:
            raise NotificationError("WxPusher UID is empty")

        payload = {
            "appToken": self.config.wxpusher_app_token,
            "content": f"### {title}\n\n{body}",
            "summary": title[:96],
            "contentType": 3,
            "uids": uids,
        }
        self._post_json("https://wxpusher.zjiecode.com/api/send/message", payload)

    def send_webhook(self, url: str, title: str, body: str, payload: dict[str, Any]) -> None:
        if not url:
            raise NotificationError("Webhook URL is empty")
        merged = {"title": title, "body": body, **payload}
        self._post_json(url, merged)

    def _post_json(self, url: str, payload: dict[str, Any]) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._post(url, data, "application/json")

    def _post(self, url: str, data: bytes, content_type: str) -> None:
        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": content_type, "User-Agent": "gpu-monitor/0.1"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                if response.status >= 400:
                    raise NotificationError(f"HTTP {response.status} from notification endpoint")
        except OSError as exc:
            raise NotificationError(str(exc)) from exc
