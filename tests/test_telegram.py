import logging
from types import SimpleNamespace

import pytest
import requests

from moneywise.notifiers import NotifyError, TelegramNotifier, telegram

TOKEN = "123:secret-token"


class Response:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self._body = body

    def json(self):
        if self._body is None:
            raise ValueError("not JSON")
        return self._body


OK = Response(200, {"ok": True})


@pytest.fixture
def api(monkeypatch):
    """Queue replies in api.replies; see requests in api.calls and waits in api.waits."""

    api = SimpleNamespace(replies=[], calls=[], waits=[])

    def post(url, **kwargs):
        api.calls.append((url, kwargs["json"]))
        reply = api.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(telegram.requests, "post", post)
    monkeypatch.setattr(telegram.time, "sleep", api.waits.append)
    return api


def send():
    TelegramNotifier(TOKEN, "42").send("hello")


def test_sends_message(api):
    api.replies = [OK]
    send()
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    assert api.calls == [(url, {"chat_id": "42", "text": "hello"})]


def test_retries_temporary_failures(api):
    api.replies = [requests.ConnectionError("x"), Response(502, None), OK]
    send()
    assert api.waits == [1, 2]


def test_waits_as_long_as_telegram_asks(api):
    api.replies = [Response(429, {"ok": False, "parameters": {"retry_after": 7}}), OK]
    send()
    assert api.waits == [7]


def test_does_not_retry_a_rejected_message(api):
    api.replies = [Response(400, {"ok": False, "description": "chat not found"})]
    with pytest.raises(NotifyError, match="HTTP 400 chat not found"):
        send()
    assert len(api.calls) == 1


def test_gives_up_without_leaking_the_token(api):
    api.replies = [requests.ConnectionError(f"/bot{TOKEN}/")] * telegram.ATTEMPTS
    with pytest.raises(NotifyError) as caught:
        send()
    assert TOKEN not in str(caught.value)
    assert caught.value.__context__ is None  # nothing for a traceback to print


def test_url_debug_logging_is_off():
    logger = logging.getLogger("urllib3.connectionpool")
    assert not logger.isEnabledFor(logging.DEBUG)
