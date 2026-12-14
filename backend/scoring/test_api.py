from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from banking.models import BankAccount, Transaction


@pytest.fixture
def ana():
    return User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')


@pytest.fixture
def ana_history(ana):
    now = timezone.now()
    account = BankAccount.objects.create(
        owner=ana,
        iban='RO49SHBK0000000000000031',
        kind=BankAccount.CURRENT,
        balance=Decimal('12000.00'),
        created_at=now - timedelta(days=400),
    )
    for days_ago in (75, 45, 15):
        Transaction.objects.create(
            to_account=account,
            amount=Decimal('6000.00'),
            kind=Transaction.DEPOSIT,
            description='Salariu',
            created_at=now - timedelta(days=days_ago),
        )
        Transaction.objects.create(
            from_account=account,
            amount=Decimal('2200.00'),
            kind=Transaction.WITHDRAWAL,
            description='Cheltuieli lunare',
            created_at=now - timedelta(days=days_ago - 3),
        )
    return account


@pytest.fixture
def auth_client(ana):
    client = APIClient()
    client.force_authenticate(ana)
    return client


@pytest.mark.django_db
def test_credit_score_requires_authentication():
    response = APIClient().get('/api/credit-score/')

    assert response.status_code == 401


@pytest.mark.django_db
def test_credit_score_returns_score_and_top_three_reasons(auth_client, ana_history):
    response = auth_client.get('/api/credit-score/')

    assert response.status_code == 200
    body = response.json()
    assert 0 <= body['score'] <= 100
    assert isinstance(body['eligible'], bool)
    assert body['model'] in {'logistic_regression', 'gaussian_naive_bayes'}
    assert len(body['reasons']) == 3
    for reason in body['reasons']:
        assert set(reason.keys()) == {'feature', 'label', 'value', 'effect'}
        assert reason['effect'] in {'positive', 'negative'}


@pytest.mark.django_db
def test_credit_score_without_accounts_is_ineligible(auth_client):
    response = auth_client.get('/api/credit-score/')

    assert response.status_code == 200
    body = response.json()
    assert body['score'] == 0
    assert body['eligible'] is False
    assert 'Istoric insuficient' in body['detail']
