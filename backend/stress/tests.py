from decimal import Decimal

from stress.race_memory import InMemoryAccount, run_once, run_stress_test


def test_concurrent_withdrawals_preserve_balance():
    results = run_stress_test(runs=10)
    assert all(r.actual_balance == r.expected_balance == Decimal('0.00') for r in results)
    assert all(r.lost_withdrawals == 0 for r in results)


def test_insufficient_funds_rejected():
    account = InMemoryAccount(Decimal('50.00'))
    assert account.withdraw(Decimal('100.00'), delay=0) is False
    assert account.balance == Decimal('50.00')


def test_overdraft_prevented_under_concurrency():
    result = run_once(
        num_threads=20,
        initial_balance=Decimal('500.00'),
        withdraw_amount=Decimal('100.00'),
        delay=0.0005,
    )
    assert result.expected_balance == Decimal('0.00')
    assert result.actual_balance == Decimal('0.00')
    assert result.lost_withdrawals == 0
