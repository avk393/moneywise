from datetime import datetime

import pytest


@pytest.mark.parametrize("amount", [42.18, True])
def test_amount_must_be_int(make_txn, amount):
    with pytest.raises(TypeError):
        make_txn(amount_cents=amount)


@pytest.mark.parametrize("amount", [0, -100])
def test_amount_must_be_positive(make_txn, amount):
    with pytest.raises(ValueError):
        make_txn(amount_cents=amount)


def test_datetime_needs_time_zone(make_txn):
    with pytest.raises(ValueError):
        make_txn(txn_datetime=datetime(2026, 1, 1))
