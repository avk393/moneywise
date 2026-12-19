import logging
import time

import requests

from moneywise.notifiers.base import NotifyError

# The bot token is part of the request URL, and urllib3 logs URLs at debug level.
logging.getLogger("urllib3").setLevel(logging.WARNING)

ATTEMPTS = 4
MAX_WAIT_SECONDS = 60


class TelegramNotifier:
    """Sends messages through the Telegram Bot API.

    Retries rate limits, server errors and network failures. If the connection
    drops after Telegram accepts a message, the retry can deliver it twice,
    which is better than missing a charge.
    """

    def __init__(self, bot_token: str, chat_id: str) -> None:
        self._url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        self._chat_id = chat_id

    def send(self, text: str) -> None:
        for attempt in range(1, ATTEMPTS + 1):
            problem, retry, wait = self._try_send(text, default_wait=2 ** (attempt - 1))
            if problem is None:
                return
            if not retry or attempt == ATTEMPTS:
                raise NotifyError(f"Telegram message not sent: {problem}")
            time.sleep(min(wait, MAX_WAIT_SECONDS))

    def _try_send(self, text: str, default_wait: int) -> tuple[str | None, bool, int]:
        """Return (problem or None, whether to retry, seconds to wait first)."""
        try:
            response = requests.post(
                self._url,
                json={"chat_id": self._chat_id, "text": text},
                timeout=15,
                allow_redirects=False,
            )
        except requests.RequestException as error:
            # The exception's text includes the URL, so report only its type.
            return type(error).__name__, True, default_wait

        try:
            body = response.json()
        except ValueError:
            body = None
        if not isinstance(body, dict):
            body = {}
        if response.status_code == 200 and body.get("ok"):
            return None, False, 0

        code = response.status_code
        problem = f"HTTP {code} {body.get('description', '')}".strip()
        wait = (body.get("parameters") or {}).get("retry_after", default_wait)
        return problem, code == 429 or code >= 500, wait
