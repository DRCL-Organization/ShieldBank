from decimal import Decimal

import pytest

from stress.management.commands.race_db import run_db_race


@pytest.mark.django_db(transaction=True)
def test_db_race_preserves_exact_balance():
    result = run_db_race(
        num_threads=20,
        initial_balance=Decimal('2000.00'),
        withdraw_amount=Decimal('100.00'),
    )

    assert result.expected_balance == Decimal('0.00')
    assert result.actual_balance == Decimal('0.00')
    assert result.lost_withdrawals == 0
    assert result.succeeded == 20
    assert result.rejected == 0


@pytest.mark.django_db(transaction=True)
def test_db_race_prevents_overdraft():
    result = run_db_race(
        num_threads=15,
        initial_balance=Decimal('500.00'),
        withdraw_amount=Decimal('100.00'),
    )

    assert result.expected_balance == Decimal('0.00')
    assert result.actual_balance == Decimal('0.00')
    assert result.lost_withdrawals == 0
    assert result.succeeded == 5
    assert result.rejected == 10
