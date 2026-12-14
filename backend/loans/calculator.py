import calendar
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

CENT = Decimal('0.01')

MIN_ELIGIBLE_SCORE = 60
PRIME_SCORE_THRESHOLD = 80

PRIME_ANNUAL_RATE = Decimal('0.095')
STANDARD_ANNUAL_RATE = Decimal('0.135')

MIN_LOAN_AMOUNT = Decimal('1000.00')
MAX_LOAN_AMOUNT = Decimal('50000.00')
MIN_LOAN_MONTHS = 6
MAX_LOAN_MONTHS = 60

MAX_DTI_RATIO = Decimal('0.40')

PRIME_CREDIT_CARD_LIMIT = Decimal('10000.00')
STANDARD_CREDIT_CARD_LIMIT = Decimal('3000.00')


def quantize_money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def annual_rate_for_score(score: int) -> Decimal | None:
    if score >= PRIME_SCORE_THRESHOLD:
        return PRIME_ANNUAL_RATE
    if score >= MIN_ELIGIBLE_SCORE:
        return STANDARD_ANNUAL_RATE
    return None


def credit_card_limit_for_score(score: int) -> Decimal | None:
    if score >= PRIME_SCORE_THRESHOLD:
        return PRIME_CREDIT_CARD_LIMIT
    if score >= MIN_ELIGIBLE_SCORE:
        return STANDARD_CREDIT_CARD_LIMIT
    return None


def calculate_monthly_payment(principal: Decimal, annual_rate: Decimal, months: int) -> Decimal:
    if principal <= 0:
        raise ValueError('Suma împrumutată trebuie să fie pozitivă.')
    if annual_rate < 0:
        raise ValueError('Dobânda anuală nu poate fi negativă.')
    if months < 1:
        raise ValueError('Numărul de luni trebuie să fie cel puțin 1.')

    if annual_rate == 0:
        return quantize_money(principal / Decimal(months))

    monthly_rate = annual_rate / Decimal(12)
    factor = (Decimal(1) + monthly_rate) ** months
    payment = principal * (monthly_rate * factor) / (factor - Decimal(1))
    return quantize_money(payment)


def calculate_max_loan_amount(
    monthly_income: Decimal,
    annual_rate: Decimal,
    months: int,
) -> Decimal:
    if annual_rate < 0:
        raise ValueError('Dobânda anuală nu poate fi negativă.')
    if months < 1:
        raise ValueError('Numărul de luni trebuie să fie cel puțin 1.')
    if monthly_income <= 0:
        return Decimal('0.00')

    max_monthly_payment = monthly_income * MAX_DTI_RATIO
    if annual_rate == 0:
        raw_max = max_monthly_payment * Decimal(months)
    else:
        monthly_rate = annual_rate / Decimal(12)
        factor = (Decimal(1) + monthly_rate) ** months
        raw_max = max_monthly_payment * (factor - Decimal(1)) / (monthly_rate * factor)

    capped = min(raw_max, MAX_LOAN_AMOUNT)
    return capped.quantize(CENT, rounding=ROUND_DOWN)


@dataclass(frozen=True)
class InstallmentRow:
    number: int
    due_date: date
    principal_part: Decimal
    interest_part: Decimal
    total_payment: Decimal
    remaining_balance: Decimal


def add_months(start_date: date, months: int) -> date:
    total_months = start_date.month - 1 + months
    year = start_date.year + total_months // 12
    month = total_months % 12 + 1
    day = min(start_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def build_amortization_schedule(
    principal: Decimal,
    annual_rate: Decimal,
    months: int,
    start_date: date,
) -> list[InstallmentRow]:
    if principal <= 0:
        raise ValueError('Suma împrumutată trebuie să fie pozitivă.')
    if annual_rate < 0:
        raise ValueError('Dobânda anuală nu poate fi negativă.')
    if months < 1:
        raise ValueError('Numărul de luni trebuie să fie cel puțin 1.')

    remaining = quantize_money(principal)
    monthly_rate = annual_rate / Decimal(12)
    monthly_payment = calculate_monthly_payment(remaining, annual_rate, months)
    schedule: list[InstallmentRow] = []

    for number in range(1, months + 1):
        interest_part = quantize_money(remaining * monthly_rate)
        if number == months:
            principal_part = remaining
        else:
            principal_part = min(monthly_payment - interest_part, remaining)
        total_payment = principal_part + interest_part
        remaining = remaining - principal_part
        schedule.append(
            InstallmentRow(
                number=number,
                due_date=add_months(start_date, number),
                principal_part=principal_part,
                interest_part=interest_part,
                total_payment=total_payment,
                remaining_balance=remaining,
            )
        )

    return schedule
