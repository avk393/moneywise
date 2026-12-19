"""Readable text from a formatted (HTML) email.

Citi puts the merchant only in the HTML version of its alerts.
"""

import json
from html.parser import HTMLParser

_SKIPPED = {"head", "script", "style"}
_INLINE = {"a", "b", "em", "font", "i", "span", "strong", "u"}


def show_email(path: str) -> str:
    """Return the subject and visible text of a saved Gmail get_message result.

    Raises ValueError if the file isn't one that includes the HTML version.
    """
    with open(path, encoding="utf-8") as file:
        message = json.load(file)
    if not isinstance(message, dict) or not message.get("htmlBody"):
        raise ValueError("the file has no htmlBody; use messageFormat FULL_CONTENT")
    return f"Subject: {message.get('subject', '')}\n{html_to_text(message['htmlBody'])}"


def html_to_text(html: str) -> str:
    """Return the visible text, with each table cell or block on its own line."""
    parser = _TextParser()
    parser.feed(html)
    parser.close()
    lines = (" ".join(line.split()) for line in "".join(parser.parts).split("\0"))
    return "\n".join(line for line in lines if line)


class _TextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skipping: str | None = None

    def handle_starttag(self, tag, attrs):
        if self._skipping is None and tag in _SKIPPED:
            self._skipping = tag
        self._break(tag)

    def handle_endtag(self, tag):
        if tag == self._skipping:
            self._skipping = None
        self._break(tag)

    def handle_data(self, data):
        if self._skipping is None:
            self.parts.append(data)

    def _break(self, tag):
        if tag not in _INLINE:
            self.parts.append("\0")  # not a newline: HTML wraps text with those
