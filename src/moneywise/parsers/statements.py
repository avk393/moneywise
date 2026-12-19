"""Credit card statement emails, which must never count as spending.

A statement's total repeats charges that were already saved one by one, so
counting it would double them. Every source checks this before saving.
"""

import re

# Only the subject is checked: real purchase alerts often mention statements in
# their small print. A statement credit is money back, not a bill.
_STATEMENT_SUBJECT = re.compile(
    r"\b(e-?)?statements?\b(?! credit)"
    r"|\b(bill|payment)\b.*\b(due|ready|available)\b"
    r"|\bminimum payment\b",
    re.IGNORECASE,
)


def is_statement(subject: str) -> bool:
    return bool(_STATEMENT_SUBJECT.search(" ".join(subject.split())))
