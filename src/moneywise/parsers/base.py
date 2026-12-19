from email.message import EmailMessage
from typing import Protocol

from moneywise.models import Transaction


class ParseError(Exception):
    """The email looks like a transaction alert but could not be read."""


class BankParser(Protocol):
    bank: str

    def matches(self, sender: str, subject: str) -> bool:
        """Say whether this parser handles emails from this sender address."""
        ...

    def parse(self, message: EmailMessage) -> Transaction | None:
        """Return the transaction, or None if the email isn't a purchase or refund.

        Raises ParseError if a transaction alert can't be read.
        """
        ...
