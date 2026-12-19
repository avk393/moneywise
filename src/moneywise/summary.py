"""The daily update message."""

import calendar
from dataclasses import dataclass
from datetime import date

from moneywise.models import Kind, Transaction

MAX_CHARGES = 30  # keeps the message under Telegram's 4096 characters
MAX_ERRORS = 5


@dataclass(frozen=True)
class Totals:
    today_cents: int
    month_cents: int
    budget_cents: int
    top_merchants: list[tuple[str, int]]


def build_summary(
    today: date, new: list[Transaction], totals: Totals, errors: list[str]
) -> str:
    lines = [f"New charges: {len(new)}" if new else "No new charges"]
    lines += [_describe(txn) for txn in new[:MAX_CHARGES]]
    if len(new) > MAX_CHARGES:
        lines.append(f"and {len(new) - MAX_CHARGES} more")

    days_in_month = calendar.monthrange(today.year, today.month)[1]
    pace = round(totals.month_cents * days_in_month / today.day)
    percent = round(totals.month_cents * 100 / totals.budget_cents)
    lines += [
        "",
        f"Today: {dollars(totals.today_cents)}",
        f"Month to date: {dollars(totals.month_cents)} of "
        f"{dollars(totals.budget_cents)} ({percent}%)",
        f"On pace for: {dollars(pace)} this month",
    ]
    if totals.top_merchants:
        top = ", ".join(f"{_short(m)} {dollars(c)}" for m, c in totals.top_merchants)
        lines.append(f"Top merchants: {top}")

    if errors:
        lines += ["", f"Emails I couldn't read: {len(errors)}"]
        lines += [f"- {_short(error, 120)}" for error in errors[:MAX_ERRORS]]
    return "\n".join(lines)


def dollars(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    return f"{sign}${abs(cents) // 100:,}.{abs(cents) % 100:02}"


def _describe(txn: Transaction) -> str:
    card = f" ••{txn.card_last4}" if txn.card_last4 else ""
    what = "refund from" if txn.kind is Kind.REFUND else "at"
    amount = dollars(txn.amount_cents)
    return f"{amount} {what} {_short(txn.merchant)} ({_short(txn.bank)}{card})"


def _short(text: str, length: int = 40) -> str:
    return text if len(text) <= length else text[: length - 1] + "…"
