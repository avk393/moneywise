import json

import pytest

from moneywise.models import Kind
from moneywise.sources.json_file import InputError, JsonFileSource

ENTRY = {
    "gmail_id": "18c1",
    "subject": "Transaction alert",
    "result": "transaction",
    "bank": "Example Bank",
    "merchant": "Corner Shop",
    "amount": "1042.18",
    "card_last4": "0123",
    "datetime": "2026-12-18T14:05:00-06:00",
    "kind": "purchase",
}


@pytest.fixture
def fetch(tmp_path):
    def run(content):
        path = tmp_path / "charges.json"
        path.write_text(content if isinstance(content, str) else json.dumps(content))
        return list(JsonFileSource(str(path)).fetch())

    return run


def test_reads_every_result(fetch):
    charge, ignored, unreadable = fetch(
        [
            ENTRY,
            {"gmail_id": "2", "result": "ignored"},
            {"gmail_id": "3", "result": "unreadable", "error": "no amount"},
        ]
    )
    assert charge.transaction.amount_cents == 104218
    assert charge.transaction.card_last4 == "0123"
    assert charge.transaction.kind is Kind.PURCHASE
    assert ignored.transaction is None and ignored.error is None
    assert unreadable.error == "no amount"


def test_card_is_optional(fetch):
    [item] = fetch([ENTRY | {"card_last4": None}])
    assert item.transaction.card_last4 is None


@pytest.mark.parametrize(
    "change",
    [
        {"amount": 42.18},
        {"amount": "42.185"},
        {"amount": "-5.00"},
        {"amount": "0"},
        {"amount": "NaN"},
        {"amount": "lots"},
        {"card_last4": 123},
        {"card_last4": "12"},
        {"datetime": "2026-12-18T14:05:00"},
        {"datetime": "yesterday"},
        {"kind": "payment"},
        {"result": "other"},
        {"merchant": " "},
        {"gmail_id": ""},
    ],
)
def test_bad_values_name_the_entry(fetch, change):
    with pytest.raises(InputError, match="Entry 2"):
        fetch([ENTRY, ENTRY | change])


@pytest.mark.parametrize("content", ["not json", {}, [1], [{"gmail_id": "1"}]])
def test_bad_files(fetch, content):
    with pytest.raises(InputError):
        fetch(content)
