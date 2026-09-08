from __future__ import annotations

import logging

import requests

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    @property
    def enabled(self) -> bool:
        return bool(self.settings.telegram_bot_token and self.settings.telegram_chat_id)

    def send(self, text: str) -> None:
        if not self.enabled:
            logger.info("telegram disabled; skip: %s", text)
            return
        url = f"https://api.telegram.org/bot{self.settings.telegram_bot_token}/sendMessage"
        try:
            response = requests.post(
                url,
                json={"chat_id": self.settings.telegram_chat_id, "text": text, "parse_mode": "HTML"},
                timeout=15,
            )
            response.raise_for_status()
        except requests.RequestException:
            logger.exception("telegram send failed")
