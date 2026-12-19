"""Bank email parsers.

To add a bank, add one module here that defines `PARSER`, a BankParser. It is
found automatically.
"""

import pkgutil
from collections.abc import Iterable
from importlib import import_module

from moneywise.parsers.base import BankParser, ParseError

__all__ = ["BankParser", "ParseError", "find_parser", "load_parsers"]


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
