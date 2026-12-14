from decimal import Decimal

import pytest
from django.core.management import CommandError, call_command
from django.db import IntegrityError
from django.db.models import Sum

from accounts.models import User

from .models import BankAccount, Transaction


@pytest.fixture
def account():
    user = User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')
    return BankAccount.objects.create(owner=user, iban='RO49SHBK0000000000000001')


@pytest.mark.django_db
def test_soldul_nu_poate_fi_negativ(account):
    account.balance = Decimal('-1.00')

    with pytest.raises(IntegrityError):
        account.save()


@pytest.mark.django_db
def test_suma_unei_tranzactii_trebuie_sa_fie_pozitiva(account):
    with pytest.raises(IntegrityError):
        Transaction.objects.create(to_account=account, amount=0, kind=Transaction.DEPOSIT)


@pytest.mark.django_db
def test_depunerea_nu_are_cont_sursa(account):
    with pytest.raises(IntegrityError):
        Transaction.objects.create(
            from_account=account, to_account=account, amount=100, kind=Transaction.DEPOSIT
        )


@pytest.mark.django_db
def test_seed_creeaza_solduri_egale_cu_istoricul(monkeypatch):
    monkeypatch.setenv('SEED_PASSWORD', 'parola-de-test')
    call_command('seed', stdout=None)

    assert User.objects.filter(is_superuser=False).count() == 5

    for account in BankAccount.objects.all():
        money_in = account.received_transactions.aggregate(total=Sum('amount'))['total'] or 0
        money_out = account.sent_transactions.aggregate(total=Sum('amount'))['total'] or 0
        assert account.balance == money_in - money_out
        assert account.balance >= 0


@pytest.mark.django_db
def test_seed_refuza_o_parola_slaba(monkeypatch):
    monkeypatch.setenv('SEED_PASSWORD', '12345678')

    with pytest.raises(CommandError, match='prea slabă'):
        call_command('seed', stdout=None)

    assert not User.objects.exists()
