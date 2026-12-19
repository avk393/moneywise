from email.message import EmailMessage

import pytest

from moneywise.parsers import is_statement, parse_email


@pytest.mark.parametrize(
    "subject",
    [
        "Your Citi statement is ready",
        "Your Broadway Bank credit card e-Statement is available",
        "eStatement notification",
        "YOUR STATEMENTS ARE READY",
        "Statement\r\n balance for your card",
        "Your bill is ready to view",
        "Your payment is due soon",
        "Reminder: minimum payment information",
    ],
)
def test_statements(subject):
    assert is_statement(subject)


@pytest.mark.parametrize(
    "subject",
    [
        "A $42.18 transaction was made on your account",
        "Your refund from Corner Shop",
        "Purchase alert: Bill's Diner",
        "A statement credit was posted to your account",
        "",
    ],
)
def test_not_statements(subject):
    assert not is_statement(subject)


def test_parse_email_skips_statements_for_every_bank(make_txn):
    class FakeParser:
        bank = "Example Bank"

        def matches(self, sender, subject):
            return True

        def parse(self, message):
            return make_txn()

    def parse(subject):
        return parse_email([FakeParser()], "alerts@bank.example", subject, EmailMessage())

    assert parse("Your statement is ready") is None
    assert parse("Transaction alert") == make_txn()
    assert parse_email([], "someone@example.com", "Transaction alert", EmailMessage()) is None
