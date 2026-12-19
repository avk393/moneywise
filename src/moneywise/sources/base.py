from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol

from moneywise.models import Transaction


@dataclass(frozen=True)
class SourceItem:
    """One thing a source looked at.

    With a transaction, it is a charge or refund. With an error, it could not be
    read. With neither, it was understood and isn't spending, such as a
    statement notice.
    """

    source_id: str
    transaction: Transaction | None = None
    error: str | None = None


class TransactionSource(Protocol):
    name: str  # stored in transactions.source

    def fetch(self) -> Iterator[SourceItem]:
        """Yield new items. One bad item must not stop the rest."""
        ...
