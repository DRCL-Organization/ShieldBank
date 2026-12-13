from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import numpy as np
from django.db.models import Q
from django.utils import timezone

from banking.models import BankAccount, Transaction

WINDOW_DAYS = 90
MONTHS_IN_WINDOW = 3.0
LOW_BALANCE_THRESHOLD = 100.0

FEATURE_NAMES: tuple[str, ...] = (
    'avg_monthly_income',
    'expense_ratio',
    'balance_volatility',
    'low_balance_days',
    'account_age_days',
)

FEATURE_LABELS: dict[str, str] = {
    'avg_monthly_income': 'Venit lunar mediu',
    'expense_ratio': 'Cheltuieli raportate la venit',
    'balance_volatility': 'Volatilitatea soldului',
    'low_balance_days': 'Zile cu sold sub 100 RON',
    'account_age_days': 'Vechimea contului',
}


@dataclass(frozen=True)
class AccountSnapshot:
    account_id: int
    balance: float
    created_at: datetime


@dataclass(frozen=True)
class TransactionRecord:
    from_account_id: int | None
    to_account_id: int | None
    amount: float
    created_at: datetime


def compute_features_from_records(
    accounts: list[AccountSnapshot],
    transactions: list[TransactionRecord],
    *,
    as_of: datetime,
) -> dict[str, float]:
    if not accounts:
        return {name: 0.0 for name in FEATURE_NAMES}

    account_ids = {acc.account_id for acc in accounts}
    end_day = as_of.date()
    start_day = end_day - timedelta(days=WINDOW_DAYS - 1)

    total_inflow = 0.0
    total_outflow = 0.0
    daily_net_change: dict[date, float] = defaultdict(float)

    for tx in transactions:
        tx_day = tx.created_at.date()
        if tx_day < start_day or tx_day > end_day:
            continue

        is_from_user = tx.from_account_id in account_ids
        is_to_user = tx.to_account_id in account_ids

        if is_to_user and not is_from_user:
            total_inflow += tx.amount
            daily_net_change[tx_day] += tx.amount
        elif is_from_user and not is_to_user:
            total_outflow += tx.amount
            daily_net_change[tx_day] -= tx.amount

    avg_monthly_income = total_inflow / MONTHS_IN_WINDOW
    if total_inflow > 0:
        expense_ratio = total_outflow / total_inflow
    else:
        expense_ratio = 1.0 if total_outflow > 0 else 0.0

    current_total_balance = sum(acc.balance for acc in accounts)
    daily_balances = np.empty(WINDOW_DAYS, dtype=np.float64)
    running_balance = current_total_balance

    for offset in range(WINDOW_DAYS):
        day = end_day - timedelta(days=offset)
        daily_balances[WINDOW_DAYS - 1 - offset] = running_balance
        running_balance = max(0.0, running_balance - daily_net_change.get(day, 0.0))

    mean_balance = float(np.mean(daily_balances))
    std_balance = float(np.std(daily_balances))
    balance_volatility = std_balance / mean_balance if mean_balance > 0 else 0.0
    low_balance_days = int(np.sum(daily_balances < LOW_BALANCE_THRESHOLD))

    oldest_created = min(acc.created_at for acc in accounts)
    account_age_days = max(0, (as_of.date() - oldest_created.date()).days)

    return {
        'avg_monthly_income': round(avg_monthly_income, 2),
        'expense_ratio': round(expense_ratio, 4),
        'balance_volatility': round(balance_volatility, 4),
        'low_balance_days': low_balance_days,
        'account_age_days': account_age_days,
    }


def extract_user_features(user, *, as_of: datetime | None = None) -> dict[str, float]:
    now = as_of or timezone.now()
    accounts_qs = BankAccount.objects.filter(owner=user).only('id', 'balance', 'created_at')
    snapshots = [
        AccountSnapshot(
            account_id=acc.id,
            balance=float(acc.balance),
            created_at=acc.created_at,
        )
        for acc in accounts_qs
    ]
    if not snapshots:
        return {name: 0.0 for name in FEATURE_NAMES}

    account_ids = [snap.account_id for snap in snapshots]
    since = now - timedelta(days=WINDOW_DAYS)
    tx_qs = Transaction.objects.filter(
        Q(from_account_id__in=account_ids) | Q(to_account_id__in=account_ids),
        created_at__gte=since,
    ).only('from_account_id', 'to_account_id', 'amount', 'created_at')
    records = [
        TransactionRecord(
            from_account_id=tx.from_account_id,
            to_account_id=tx.to_account_id,
            amount=float(tx.amount),
            created_at=tx.created_at,
        )
        for tx in tx_qs
    ]
    return compute_features_from_records(snapshots, records, as_of=now)
