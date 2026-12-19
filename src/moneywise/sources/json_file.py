"""Charges that Claude read from Gmail and wrote to a JSON file.

The file is a list with one object per email:

    {"gmail_id": "18c...", "subject": "...", "result": "transaction",
     "bank": "Citi", "merchant": "Trader Joe's", "amount": "42.18",
     "card_last4": "1234", "datetime": "2026-12-18T14:05:00-06:00",
     "kind": "purchase"}
    {"gmail_id": "18d...", "result": "ignored"}
    {"gmail_id": "18e...", "result": "unreadable", "error": "Citi alert without an amount"}
"""

import json
from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal, InvalidOperation

from moneywise.models import Kind, Transaction
from moneywise.sources.base import SourceItem


class InputError(Exception):
    """The file is not in the expected format."""


class JsonFileSource:
    name = "email"

    def __init__(self, path: str) -> None:
        self._path = path

    def fetch(self) -> Iterator[SourceItem]:
        """Check the whole file first, so a mistake means nothing is saved."""
        try:
            with open(self._path, encoding="utf-8") as file:
                entries = json.load(file)
        except (OSError, ValueError) as error:
            raise InputError(f"Can't read the JSON file: {error}") from None
        if not isinstance(entries, list):
            raise InputError("The file must contain a JSON list")

        items = []
        for number, entry in enumerate(entries, start=1):
            try:
                items.append(_to_item(entry))
            except KeyError as error:
                raise InputError(f"Entry {number}: missing {error}") from None
            except (TypeError, ValueError, InvalidOperation) as error:
                raise InputError(f"Entry {number}: {error}") from None
        return iter(items)


def _to_item(entry: dict) -> SourceItem:
    source_id = _text(entry, "gmail_id")
    result = entry["result"]
    if result == "ignored":
        return SourceItem(source_id)
    if result == "unreadable":
        return SourceItem(source_id, error=_text(entry, "error"))
    if result != "transaction":
        raise ValueError("result must be transaction, ignored or unreadable")

    card_last4 = entry.get("card_last4")
    if card_last4 is not None and not (
        isinstance(card_last4, str)
        and len(card_last4) == 4
        and card_last4.isascii()
        and card_last4.isdigit()
    ):
        raise ValueError('card_last4 must be 4 digits in quotes, such as "0123", or null')

    return SourceItem(
        source_id,
        Transaction(
            source=JsonFileSource.name,
            source_id=source_id,
            bank=_text(entry, "bank"),
            merchant=_text(entry, "merchant"),
            amount_cents=_to_cents(entry["amount"]),
            txn_datetime=datetime.fromisoformat(entry["datetime"]),
            card_last4=card_last4,
            kind=Kind(entry["kind"]),
            raw_subject=entry.get("subject"),
        ),
    )


def _text(entry: dict, key: str) -> str:
    value = entry[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be text")
    return value.strip()


def _to_cents(amount: object) -> int:
    if not isinstance(amount, str):
        raise ValueError('amount must be in quotes, such as "42.18"')
    cents = Decimal(amount) * 100
    if not cents.is_finite() or cents != cents.to_integral_value():
        raise ValueError("amount must be dollars and cents, such as 42.18")
    return int(cents)
