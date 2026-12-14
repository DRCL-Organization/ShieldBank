from datetime import date
from decimal import Decimal

import pytest

from loans.calculator import (
    MAX_DTI_RATIO,
    MAX_LOAN_AMOUNT,
    PRIME_ANNUAL_RATE,
    PRIME_CREDIT_CARD_LIMIT,
    STANDARD_ANNUAL_RATE,
    STANDARD_CREDIT_CARD_LIMIT,
    add_months,
    annual_rate_for_score,
    build_amortization_schedule,
    calculate_max_loan_amount,
    calculate_monthly_payment,
    credit_card_limit_for_score,
)


def test_score_tiers_rates_and_card_limits():
    assert annual_rate_for_score(59) is None
    assert credit_card_limit_for_score(59) is None

    assert annual_rate_for_score(60) == STANDARD_ANNUAL_RATE
    assert annual_rate_for_score(79) == STANDARD_ANNUAL_RATE
    assert credit_card_limit_for_score(60) == STANDARD_CREDIT_CARD_LIMIT
    assert credit_card_limit_for_score(79) == STANDARD_CREDIT_CARD_LIMIT

    assert annual_rate_for_score(80) == PRIME_ANNUAL_RATE
    assert annual_rate_for_score(100) == PRIME_ANNUAL_RATE
    assert credit_card_limit_for_score(80) == PRIME_CREDIT_CARD_LIMIT
    assert credit_card_limit_for_score(100) == PRIME_CREDIT_CARD_LIMIT


def test_monthly_payment_matches_hand_calculation():
    assert calculate_monthly_payment(Decimal('10000.00'), Decimal('0.12'), 12) == Decimal('888.49')
    assert calculate_monthly_payment(Decimal('10000.00'), PRIME_ANNUAL_RATE, 12) == Decimal(
        '876.84'
    )
    assert calculate_monthly_payment(Decimal('10000.00'), STANDARD_ANNUAL_RATE, 12) == Decimal(
        '895.52'
    )
    assert calculate_monthly_payment(Decimal('10000.00'), Decimal('0.00'), 12) == Decimal('833.33')


@pytest.mark.parametrize(
    ('principal', 'annual_rate', 'months'),
    [
        (Decimal('10000.00'), PRIME_ANNUAL_RATE, 12),
        (Decimal('25000.00'), STANDARD_ANNUAL_RATE, 36),
        (Decimal('1000.00'), Decimal('0.135'), 7),
        (Decimal('50000.00'), PRIME_ANNUAL_RATE, 60),
        (Decimal('1000.00'), Decimal('0.00'), 3),
    ],
)
def test_schedule_principal_sum_and_last_installment_rounding(principal, annual_rate, months):
    start = date(2026, 12, 14)
    schedule = build_amortization_schedule(principal, annual_rate, months, start)

    assert len(schedule) == months
    assert sum(row.principal_part for row in schedule) == principal
    assert schedule[-1].remaining_balance == Decimal('0.00')
    assert [row.number for row in schedule] == list(range(1, months + 1))

    for row in schedule:
        assert row.total_payment == row.principal_part + row.interest_part
        assert row.principal_part > 0
        assert row.interest_part >= 0
        assert row.remaining_balance >= 0


def test_last_installment_absorbs_rounding_difference():
    schedule = build_amortization_schedule(
        Decimal('1000.00'),
        Decimal('0.00'),
        3,
        date(2026, 1, 15),
    )
    assert [row.principal_part for row in schedule] == [
        Decimal('333.33'),
        Decimal('333.33'),
        Decimal('333.34'),
    ]


def test_add_months_handles_month_end_and_leap_year():
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_months(date(2028, 1, 31), 1) == date(2028, 2, 29)
    assert add_months(date(2026, 10, 31), 4) == date(2027, 2, 28)


def test_max_loan_amount_respects_dti_and_cap():
    income = Decimal('5000.00')
    max_amount = calculate_max_loan_amount(income, PRIME_ANNUAL_RATE, 24)
    monthly_payment = calculate_monthly_payment(max_amount, PRIME_ANNUAL_RATE, 24)

    assert Decimal('0.00') < max_amount <= MAX_LOAN_AMOUNT
    assert monthly_payment <= income * MAX_DTI_RATIO

    assert calculate_max_loan_amount(Decimal('50000.00'), PRIME_ANNUAL_RATE, 60) == MAX_LOAN_AMOUNT
    assert calculate_max_loan_amount(Decimal('0.00'), PRIME_ANNUAL_RATE, 24) == Decimal('0.00')


def test_invalid_inputs_raise_value_error():
    with pytest.raises(ValueError):
        calculate_monthly_payment(Decimal('0.00'), PRIME_ANNUAL_RATE, 12)
    with pytest.raises(ValueError):
        calculate_monthly_payment(Decimal('1000.00'), Decimal('-0.05'), 12)
    with pytest.raises(ValueError):
        calculate_monthly_payment(Decimal('1000.00'), PRIME_ANNUAL_RATE, 0)
    with pytest.raises(ValueError):
        build_amortization_schedule(Decimal('-100.00'), PRIME_ANNUAL_RATE, 12, date(2026, 1, 1))
