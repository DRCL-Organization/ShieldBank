import threading
from dataclasses import dataclass
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import connection

from accounts.models import User
from banking.exceptions import InsufficientFunds
from banking.models import BankAccount, Transaction
from banking.services import withdraw

STRESS_USER_EMAIL = 'stress@shieldbank.local'
STRESS_ACCOUNT_IBAN = 'RO99SHBK0000000000009999'


@dataclass
class DbRaceResult:
    expected_balance: Decimal
    actual_balance: Decimal
    lost_withdrawals: int
    succeeded: int
    rejected: int


def get_or_reset_stress_account(initial_balance: Decimal) -> BankAccount:
    user, _ = User.objects.get_or_create(
        email=STRESS_USER_EMAIL,
        defaults={'first_name': 'Stress', 'last_name': 'Test'},
    )
    account, _ = BankAccount.objects.get_or_create(
        iban=STRESS_ACCOUNT_IBAN,
        defaults={
            'owner': user,
            'kind': BankAccount.CURRENT,
            'currency': 'RON',
            'balance': initial_balance,
        },
    )
    Transaction.objects.filter(from_account=account).delete()
    Transaction.objects.filter(to_account=account).delete()
    account.balance = initial_balance
    account.save(update_fields=['balance'])
    return account


def run_db_race(
    *,
    num_threads: int = 50,
    initial_balance: Decimal = Decimal('5000.00'),
    withdraw_amount: Decimal = Decimal('100.00'),
) -> DbRaceResult:
    account = get_or_reset_stress_account(initial_balance)
    account_id = account.id
    barrier = threading.Barrier(num_threads)
    stats_lock = threading.Lock()
    succeeded = 0
    rejected = 0

    def worker() -> None:
        nonlocal succeeded, rejected
        try:
            barrier.wait()
            withdraw(account_id=account_id, amount=withdraw_amount)
            with stats_lock:
                succeeded += 1
        except InsufficientFunds:
            with stats_lock:
                rejected += 1
        finally:
            connection.close()

    threads = [threading.Thread(target=worker) for _ in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    account.refresh_from_db()
    expected = max(Decimal('0.00'), initial_balance - withdraw_amount * num_threads)
    lost = int((account.balance - expected) // withdraw_amount)
    return DbRaceResult(
        expected_balance=expected,
        actual_balance=account.balance,
        lost_withdrawals=lost,
        succeeded=succeeded,
        rejected=rejected,
    )


class Command(BaseCommand):
    help = 'Testeaza retrageri concurente pe PostgreSQL cu select_for_update.'

    def add_arguments(self, parser) -> None:
        parser.add_argument('--threads', type=int, default=50)
        parser.add_argument('--initial-balance', type=Decimal, default=Decimal('5000.00'))
        parser.add_argument('--amount', type=Decimal, default=Decimal('100.00'))

    def handle(self, *args, **options) -> None:
        result = run_db_race(
            num_threads=options['threads'],
            initial_balance=options['initial_balance'],
            withdraw_amount=options['amount'],
        )
        self.stdout.write(
            f'Sold asteptat: {result.expected_balance} RON | '
            f'Sold obtinut: {result.actual_balance} RON | '
            f'Retrageri pierdute: {result.lost_withdrawals} | '
            f'Reusite: {result.succeeded} | Respinse: {result.rejected}'
        )
