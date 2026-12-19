"""Save what a source found, then tell the user."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from moneywise.db import Database
from moneywise.notifiers import Notifier
from moneywise.sources import TransactionSource
from moneywise.summary import Totals, build_summary

TIME_ZONE = ZoneInfo("America/Chicago")


def run(
    database: Database,
    source: TransactionSource,
    notifier: Notifier,
    budget_cents: int,
    now: datetime,
) -> int:
    """Returns how many emails were new."""
    saved = sum(database.save_email(item) for item in source.fetch())

    now = now.astimezone(TIME_ZONE)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = today + timedelta(days=1)
    month = today.replace(day=1)

    # Charges are marked as sent only after Telegram accepts the message, so a
    # failed send is repeated on the next run.
    new = database.unnotified()
    totals = Totals(
        today_cents=database.spent_cents(today, tomorrow),
        month_cents=database.spent_cents(month, tomorrow),
        budget_cents=budget_cents,
        top_merchants=database.top_merchants(month, tomorrow),
    )
    errors = database.recent_errors(now - timedelta(days=1))
    notifier.send(
        build_summary(today.date(), [txn for _, txn in new], totals, errors)
    )
    if new:
        database.mark_notified([row_id for row_id, _ in new])
    return saved
