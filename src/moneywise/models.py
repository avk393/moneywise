"""The transaction record shared by every source, parser and notifier."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


# Broadway's alerts don't name the merchant.
UNKNOWN_MERCHANT = "Unknown merchant"


class Kind(StrEnum):
    PURCHASE = "purchase"
    REFUND = "refund"


class Status(StrEnum):
    PENDING = "pending"
    POSTED = "posted"


@dataclass(frozen=True)
class Transaction:
    source: str  # "email" or "teller"
    source_id: str  # the email's Message-ID or Teller's transaction ID
    bank: str
    merchant: str
    amount_cents: int  # always positive; `kind` says which way the money went
    txn_datetime: datetime
    card_last4: str | None = None
    kind: Kind = Kind.PURCHASE
    currency: str = "USD"
    status: Status = Status.PENDING
    category: str | None = None
    raw_subject: str | None = None

    def __post_init__(self) -> None:
        if type(self.amount_cents) is not int:
            raise TypeError("amount_cents must be an int")
        if self.amount_cents <= 0:
            raise ValueError("amount_cents must be positive")
        if self.txn_datetime.utcoffset() is None:
            raise ValueError("txn_datetime must include a time zone")
