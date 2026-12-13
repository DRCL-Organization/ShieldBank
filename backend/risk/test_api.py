from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from accounts.models import User
from banking.models import BankAccount


@pytest.fixture
def ana():
    return User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')


@pytest.fixture
def ana_portfolio(ana):
    BankAccount.objects.create(
        owner=ana,
        iban='RO49SHBK0000000000000011',
        kind=BankAccount.CURRENT,
        balance=Decimal('10000.00'),
    )
    BankAccount.objects.create(
        owner=ana,
        iban='RO49SHBK0000000000000012',
        kind=BankAccount.INVESTMENT,
        balance=Decimal('20000.00'),
    )


@pytest.fixture
def mihai_portfolio():
    mihai = User.objects.create_user('mihai@example.com', 'Mihai', 'Ionescu', 'parola123')
    BankAccount.objects.create(
        owner=mihai,
        iban='RO49SHBK0000000000000021',
        kind=BankAccount.INVESTMENT,
        balance=Decimal('99000.00'),
    )


@pytest.fixture
def auth_client(ana):
    client = APIClient()
    client.force_authenticate(ana)
    return client


@pytest.mark.django_db
def test_risk_var_requires_authentication():
    response = APIClient().get('/api/risk/var/')

    assert response.status_code == 401


@pytest.mark.django_db
def test_risk_var_uses_only_logged_in_user_accounts(auth_client, ana_portfolio, mihai_portfolio):
    response = auth_client.get('/api/risk/var/?simulations=5000&horizon_days=30')

    assert response.status_code == 200
    body = response.json()
    assert body['portfolio_value'] == 30000.0
    assert body['simulations'] == 5000
    assert body['horizon_days'] == 30
    assert body['var_99'] >= body['var_95']
    assert body['cvar_99'] >= body['var_99']
    assert sum(body['loss_histogram']['counts']) == 5000
    assert body['benchmark'] is not None


@pytest.mark.django_db
def test_risk_var_rejects_invalid_query_params(auth_client, ana_portfolio):
    too_few = auth_client.get('/api/risk/var/?simulations=100')
    not_a_number = auth_client.get('/api/risk/var/?simulations=abc')

    assert too_few.status_code == 400
    assert not_a_number.status_code == 400
