from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from accounts.models import User

from .models import BankAccount, Transaction


@pytest.fixture
def ana():
    return User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')


@pytest.fixture
def ana_account(ana):
    return BankAccount.objects.create(
        owner=ana, iban='RO49SHBK0000000000000001', balance=Decimal('1000.00')
    )


@pytest.fixture
def mihai_account():
    mihai = User.objects.create_user('mihai@example.com', 'Mihai', 'Ionescu', 'parola123')
    return BankAccount.objects.create(
        owner=mihai, iban='RO49SHBK0000000000000002', balance=Decimal('500.00')
    )


@pytest.fixture
def client(ana):
    client = APIClient()
    client.force_authenticate(ana)
    return client


@pytest.mark.django_db
def test_me_arata_doar_conturile_mele(client, ana_account, mihai_account):
    body = client.get('/api/me/').json()

    assert body['email'] == 'ana@example.com'
    assert [account['iban'] for account in body['accounts']] == [ana_account.iban]
    assert body['accounts'][0]['balance'] == '1000.00'


@pytest.mark.django_db
def test_tranzactia_are_directia_si_iban_ul_celuilalt(client, ana_account, mihai_account):
    Transaction.objects.create(
        from_account=ana_account,
        to_account=mihai_account,
        amount=Decimal('250.00'),
        kind=Transaction.TRANSFER,
        description='Chirie',
    )
    Transaction.objects.create(
        to_account=ana_account, amount=Decimal('4800.00'), kind=Transaction.DEPOSIT
    )

    recent = client.get('/api/me/').json()['accounts'][0]['recent_transactions']
    by_kind = {transaction['kind']: transaction for transaction in recent}

    assert by_kind['transfer']['direction'] == 'out'
    assert by_kind['transfer']['counterparty_iban'] == mihai_account.iban
    assert by_kind['transfer']['amount'] == '250.00'
    assert by_kind['deposit']['direction'] == 'in'
    assert by_kind['deposit']['counterparty_iban'] is None


@pytest.mark.django_db
def test_tranzactiile_sunt_paginate_cate_20(client, ana_account):
    for _ in range(25):
        Transaction.objects.create(
            to_account=ana_account, amount=Decimal('10.00'), kind=Transaction.DEPOSIT
        )

    first_page = client.get(f'/api/accounts/{ana_account.id}/transactions/').json()
    second_page = client.get(f'/api/accounts/{ana_account.id}/transactions/?page=2').json()

    assert first_page['count'] == 25
    assert len(first_page['results']) == 20
    assert len(second_page['results']) == 5


@pytest.mark.django_db
def test_tranzactiile_contului_altcuiva_dau_404(client, mihai_account):
    response = client.get(f'/api/accounts/{mihai_account.id}/transactions/')

    assert response.status_code == 404
