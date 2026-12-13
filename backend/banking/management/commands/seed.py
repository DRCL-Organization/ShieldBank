import random
from datetime import timedelta
from decimal import Decimal

import environ
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from banking.models import BankAccount, Transaction

DAYS_OF_HISTORY = 90

CLIENTS = [
    {
        'first_name': 'Ana',
        'last_name': 'Popescu',
        'opened_days_ago': 1200,
        'starting_money': 4000,
        'salary': (6500, 6500),
        'rent': 1800,
        'daily_spending': 90,
        'monthly_savings': 800,
        'extra_accounts': {'savings': 12000, 'investment': 8000},
    },
    {
        'first_name': 'Mihai',
        'last_name': 'Ionescu',
        'opened_days_ago': 2500,
        'starting_money': 15000,
        'salary': (9200, 9200),
        'rent': 0,
        'daily_spending': 120,
        'monthly_savings': 2000,
        'extra_accounts': {'investment': 30000},
    },
    {
        'first_name': 'Elena',
        'last_name': 'Dumitrescu',
        'opened_days_ago': 400,
        'starting_money': 1600,
        'salary': (4300, 4300),
        'rent': 1500,
        'rent_to': 'mihai.ionescu@example.com',
        'daily_spending': 140,
        'monthly_savings': 0,
        'extra_accounts': {},
    },
    {
        'first_name': 'Andrei',
        'last_name': 'Stan',
        'opened_days_ago': 150,
        'starting_money': 500,
        'salary': (2000, 6500),
        'rent': 1400,
        'daily_spending': 130,
        'monthly_savings': 0,
        'extra_accounts': {},
    },
    {
        'first_name': 'Ioana',
        'last_name': 'Marin',
        'opened_days_ago': 800,
        'starting_money': 2500,
        'salary': (5400, 5400),
        'rent': 1200,
        'daily_spending': 70,
        'monthly_savings': 500,
        'extra_accounts': {'savings': 6000},
    },
]

SHOPS = [
    'Lidl',
    'Kaufland',
    'Mega Image',
    'Profi',
    'Bolt',
    'Uber',
    'Farmacia Tei',
    'eMAG',
    'Decathlon',
    'Starbucks',
    'Benzinaria OMV',
]

SALARY_DAY = 10


def make_iban(number):
    bban = f'SHBK{number:016d}'
    digits = ''.join(str(int(char, 36)) for char in bban + 'RO00')
    check = 98 - int(digits) % 97
    return f'RO{check:02d}{bban}'


def money(value):
    return Decimal(str(round(value, 2)))


class Command(BaseCommand):
    help = 'Sterge clientii si tranzactiile si creeaza 5 clienti cu 90 de zile de istoric'

    def handle(self, *args, **options):
        password = environ.Env()('SEED_PASSWORD')
        try:
            validate_password(password)
        except ValidationError as error:
            raise CommandError(f'SEED_PASSWORD e prea slabă: {" ".join(error.messages)}') from error
        random.seed(42)

        self.accounts = {}
        self.transactions = []
        self.next_account_number = 1

        with transaction.atomic():
            self.delete_old_data()
            for client in CLIENTS:
                self.create_client(client, password)
            self.create_history()
            self.save_everything()

        self.stdout.write(
            self.style.SUCCESS(
                f'Gata: {len(CLIENTS)} clienti, '
                f'{BankAccount.objects.count()} conturi, '
                f'{len(self.transactions)} tranzactii. '
                f'Parola tuturor clientilor e SEED_PASSWORD din .env.'
            )
        )

    def delete_old_data(self):
        Transaction.objects.all().delete()
        BankAccount.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()

    def create_client(self, client, password):
        email = f'{client["first_name"]}.{client["last_name"]}@example.com'.lower()
        user = User.objects.create_user(email, client['first_name'], client['last_name'], password)

        opened_at = timezone.now() - timedelta(days=client['opened_days_ago'])
        history_start = timezone.now() - timedelta(days=DAYS_OF_HISTORY)

        kinds = {BankAccount.CURRENT: client['starting_money'], **client['extra_accounts']}
        self.accounts[email] = {}
        for kind, starting_money in kinds.items():
            account = BankAccount.objects.create(
                owner=user,
                iban=make_iban(self.next_account_number),
                kind=kind,
                created_at=opened_at,
            )
            self.next_account_number += 1
            self.accounts[email][kind] = account
            self.deposit(account, money(starting_money), history_start, 'Sold initial')

    def create_history(self):
        today = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
        for days_ago in range(DAYS_OF_HISTORY - 1, 0, -1):
            day = today - timedelta(days=days_ago)
            for client in CLIENTS:
                self.simulate_day(client, day)

    def simulate_day(self, client, day):
        email = f'{client["first_name"]}.{client["last_name"]}@example.com'.lower()
        current = self.accounts[email]['current']

        if day.day == SALARY_DAY:
            salary = random.randint(*client['salary'])
            self.deposit(current, money(salary), day.replace(hour=9), 'Salariu')

            if client['rent']:
                rent = money(client['rent'])
                when = day.replace(hour=10)
                description = f'Chirie {day.strftime("%m.%Y")}'
                if 'rent_to' in client:
                    landlord = self.accounts[client['rent_to']]['current']
                    self.transfer(current, landlord, rent, when, description)
                else:
                    self.withdraw(current, rent, when, description)

            savings = self.accounts[email].get('savings') or self.accounts[email].get('investment')
            if savings and client['monthly_savings']:
                savings_amount = money(client['monthly_savings'])
                when = day.replace(hour=11)
                self.transfer(current, savings, savings_amount, when, 'Economii lunare')

        for _ in range(random.randint(0, 2)):
            amount = random.uniform(0.2, 1.3) * client['daily_spending']
            when = day.replace(hour=random.randint(12, 21), minute=random.randint(0, 59))
            self.withdraw(current, money(amount), when, f'Plata card {random.choice(SHOPS)}')

    def deposit(self, account, amount, when, description):
        account.balance += amount
        self.transactions.append(
            Transaction(
                to_account=account,
                amount=amount,
                kind=Transaction.DEPOSIT,
                description=description,
                created_at=when,
            )
        )

    def withdraw(self, account, amount, when, description):
        if account.balance < amount:
            return
        account.balance -= amount
        self.transactions.append(
            Transaction(
                from_account=account,
                amount=amount,
                kind=Transaction.WITHDRAWAL,
                description=description,
                created_at=when,
            )
        )

    def transfer(self, source, destination, amount, when, description):
        if source.balance < amount:
            return
        source.balance -= amount
        destination.balance += amount
        self.transactions.append(
            Transaction(
                from_account=source,
                to_account=destination,
                amount=amount,
                kind=Transaction.TRANSFER,
                description=description,
                created_at=when,
            )
        )

    def save_everything(self):
        Transaction.objects.bulk_create(self.transactions)
        for client_accounts in self.accounts.values():
            for account in client_accounts.values():
                account.save(update_fields=['balance'])
