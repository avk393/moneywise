from datetime import UTC, datetime

import pytest

from moneywise.models import Transaction


@pytest.fixture
def make_txn():
    def make(**changes):
        values = {
            "source": "email",
            "source_id": "<1@example.com>",
            "bank": "Example Bank",
            "merchant": "Corner Shop",
            "amount_cents": 4218,
            "txn_datetime": datetime(2026, 1, 31, 23, 30, tzinfo=UTC),
            "card_last4": "1234",
        }
        return Transaction(**values | changes)

    return make
