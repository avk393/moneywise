from typing import Protocol


class NotifyError(Exception):
    """A message could not be sent."""


class Notifier(Protocol):
    def send(self, text: str) -> None:
        """Send a plain-text message. Raises NotifyError if it can't be sent."""
        ...
