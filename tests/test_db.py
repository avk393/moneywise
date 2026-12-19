"""These run against the database in NEON_URL, so they are opt-in.

They work in a temporary schema that is deleted afterward. The real tables are
not touched.
"""

import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest

from moneywise import pipeline
from moneywise.config import load_settings
from moneywise.db import Database, DatabaseError
from moneywise.models import Kind
from moneywise.notifiers import NotifyError
from moneywise.sources import SourceItem

pytestmark = pytest.mark.skipif(
    os.environ.get("MONEYWISE_DB_TESTS") != "1", reason="set MONEYWISE_DB_TESTS=1 to run"
)

# 11:30pm on January 31 in Chicago, which is already February in UTC
NOW = datetime(2026, 2, 1, 5, 30, tzinfo=UTC)


@pytest.fixture(scope="module")
def schema_db():
    url, schema = load_settings().database_url, f"test_{uuid.uuid4().hex}"
    Database(url).execute(f"CREATE SCHEMA {schema}")
    try:
        database = Database(url, schema)
        database.init_schema()
        yield database
    finally:
        Database(url).execute(f"DROP SCHEMA {schema} CASCADE")


@pytest.fixture
def database(schema_db):
    schema_db.execute("TRUNCATE transactions, processed_emails")
    return schema_db


def item(make_txn, source_id, **changes):
    return SourceItem(source_id, make_txn(source_id=source_id, **changes))


def test_init_schema_can_run_twice(database):
    database.init_schema()


def test_round_trip(database, make_txn):
    assert database.save_email(item(make_txn, "a", kind=Kind.REFUND, merchant="Joe's; ünï"))
    [(_, txn)] = database.unnotified()
    assert txn == make_txn(source_id="a", kind=Kind.REFUND, merchant="Joe's; ünï")


def test_same_email_is_saved_once(database, make_txn):
    assert database.save_email(item(make_txn, "a"))
    assert not database.save_email(item(make_txn, "a", amount_cents=999))
    assert [txn.amount_cents for _, txn in database.unnotified()] == [4218]


def test_unprocessed(database, make_txn):
    database.save_email(item(make_txn, "a"))
    database.save_email(SourceItem("b"))
    assert database.unprocessed(["c", "a", "b", "d"]) == ["c", "d"]


def test_rejected_transaction_leaves_the_email_unprocessed(database, make_txn):
    with pytest.raises(DatabaseError, match="23514"):  # check constraint
        database.save_email(item(make_txn, "a", source="other"))
    assert database.unprocessed(["a"]) == ["a"]


class FakeSource:
    name = "email"

    def __init__(self, *items):
        self.items = items

    def fetch(self):
        return iter(self.items)


class FakeNotifier:
    def __init__(self, fail=False):
        self.fail, self.sent = fail, []

    def send(self, text):
        if self.fail:
            raise NotifyError("down")
        self.sent.append(text)


def test_pipeline(database, make_txn):
    chicago_today = NOW - timedelta(hours=2)
    source = FakeSource(
        item(make_txn, "a", merchant="Grocer", amount_cents=10000, txn_datetime=chicago_today),
        item(make_txn, "b", merchant="Grocer", amount_cents=2500, kind=Kind.REFUND,
             txn_datetime=chicago_today),
        item(make_txn, "c", merchant="Cafe", amount_cents=500,
             txn_datetime=NOW - timedelta(days=10)),
        item(make_txn, "d", merchant="Old", amount_cents=99900,
             txn_datetime=NOW - timedelta(days=40)),
        SourceItem("e"),
    )
    with pytest.raises(NotifyError):
        pipeline.run(database, source, FakeNotifier(fail=True), 350000, NOW)

    # The failed message is sent in full by the next run, and only once.
    notifier = FakeNotifier()
    assert pipeline.run(database, source, notifier, 350000, NOW) == 0
    assert pipeline.run(database, source, notifier, 350000, NOW) == 0
    first, second = notifier.sent
    assert first.startswith("New charges: 4")
    assert "Today: $75.00" in first
    assert "Month to date: $80.00 of $3,500.00 (2%)" in first
    assert "Top merchants: Grocer $100.00, Cafe $5.00" in first
    assert second.startswith("No new charges")


def test_recent_errors(database):
    database.save_email(SourceItem("a", error="no amount"))
    now = datetime.now(UTC)
    assert database.recent_errors(now - timedelta(hours=1)) == ["no amount"]
    assert database.recent_errors(now + timedelta(hours=1)) == []


def test_unknown_merchant_counts_but_is_not_a_top_merchant(database, make_txn):
    txns = {"a": ("Unknown merchant", 9000), "b": ("Cafe", 500)}
    for source_id, (merchant, cents) in txns.items():
        database.save_email(
            item(make_txn, source_id, merchant=merchant, amount_cents=cents, txn_datetime=NOW)
        )
    start, end = NOW - timedelta(days=1), NOW + timedelta(days=1)
    assert database.spent_cents(start, end) == 9500
    assert database.top_merchants(start, end) == [("Cafe", 500)]
