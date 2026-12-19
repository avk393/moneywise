"""Bank email parsers.

To add a bank, add one module here that defines `PARSER`, a BankParser. It is
found automatically.
"""

import pkgutil
from collections.abc import Iterable
from email.message import EmailMessage
from importlib import import_module

from moneywise.models import Transaction
from moneywise.parsers.base import BankParser, ParseError
from moneywise.parsers.statements import is_statement

__all__ = [
    "BankParser",
    "ParseError",
    "find_parser",
    "is_statement",
    "load_parsers",
    "parse_email",
]


def load_parsers() -> list[BankParser]:
    modules = (
        import_module(f"{__name__}.{info.name}")
        for info in pkgutil.iter_modules(__path__)
    )
    return [module.PARSER for module in modules if hasattr(module, "PARSER")]


def find_parser(
    parsers: Iterable[BankParser], sender: str, subject: str
) -> BankParser | None:
    return next((p for p in parsers if p.matches(sender, subject)), None)


def parse_email(
    parsers: Iterable[BankParser], sender: str, subject: str, message: EmailMessage
) -> Transaction | None:
    """Return the email's transaction, or None if it has none.

    Email sources should call this, not a parser directly, so that statement
    totals are ignored for every bank. Raises ParseError like BankParser.parse.
    """
    if is_statement(subject):
        return None
    parser = find_parser(parsers, sender, subject)
    return parser.parse(message) if parser else None
