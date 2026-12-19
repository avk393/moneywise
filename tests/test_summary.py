from datetime import date

from moneywise.models import Kind
from moneywise.summary import MAX_CHARGES, Totals, build_summary, dollars

TOTALS = Totals(4218, 128450, 350000, [("Corner Shop", 90000)])


def test_summary(make_txn):
    new = [make_txn(), make_txn(kind=Kind.REFUND, amount_cents=1000, card_last4=None)]
    assert build_summary(date(2026, 4, 10), new, TOTALS, ["Citi: no amount"]) == (
        "New charges: 2\n"
        "$42.18 at Corner Shop (Example Bank ••1234)\n"
        "$10.00 refund from Corner Shop (Example Bank)\n"
        "\n"
        "Today: $42.18\n"
        "Month to date: $1,284.50 of $3,500.00 (37%)\n"
        "On pace for: $3,853.50 this month\n"
        "Top merchants: Corner Shop $900.00\n"
        "\n"
        "Emails I couldn't read: 1\n"
        "- 1 × Citi: no amount"
    )


def test_long_summary_fits_in_one_telegram_message(make_txn):
    new = [make_txn(merchant="M" * 200, bank="B" * 200)] * (MAX_CHARGES + 5)
    text = build_summary(date(2026, 4, 10), new, TOTALS, [f"{n}" + "E" * 500 for n in range(20)])
    assert "and 15 more reasons" in text
    assert "and 5 more" in text
    assert len(text) <= 4096


def test_errors_are_grouped_so_one_bank_cannot_hide_another(make_txn):
    errors = ["Broadway: no amount"] * 8 + ["Citi: no amount"]
    text = build_summary(date(2026, 4, 10), [], TOTALS, errors)
    assert text.endswith(
        "Emails I couldn't read: 9\n- 8 × Broadway: no amount\n- 1 × Citi: no amount"
    )


def test_dollars():
    assert [dollars(c) for c in (5, 123456789, -1050)] == ["$0.05", "$1,234,567.89", "-$10.50"]
