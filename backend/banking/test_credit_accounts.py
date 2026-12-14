from decimal import Decimal

import pytest
from django.db import IntegrityError
from rest_framework.test import APIClient

from accounts.models import User

from . import services
from .exceptions import CreditAccountError, InsufficientFunds
from .models import BankAccount, Transaction


@pytest.fixture
def ana():
    return User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')


@pytest.fixture
def ana_current(ana):
    return BankAccount.objects.create(
        owner=ana, iban='RO49SHBK0000000000000001', balance=Decimal('1000.00')
    )


@pytest.fixture
def ana_credit(ana):
    return BankAccount.objects.create(
        owner=ana,
        iban='RO49SHBK0000000000000009',
        kind=BankAccount.CREDIT,
        credit_limit=Decimal('3000.00'),
        balance=Decimal('2500.00'),
    )


@pytest.fixture
def client(ana):
    client = APIClient()
    client.force_authenticate(ana)
    return client


def send(client, from_account, to_iban, amount):
    return client.post(
        '/api/transfers/',
        {'from_account': from_account.id, 'to_iban': to_iban, 'amount': amount},
        format='json',
    )


@pytest.mark.django_db
def test_din_contul_de_credit_nu_pleaca_transferuri(client, ana_current, ana_credit):
    response = send(client, ana_credit, ana_current.iban, '100.00')

    ana_credit.refresh_from_db()
    assert response.status_code == 400
    assert 'doar cu cardul' in response.json()['detail']
    assert ana_credit.balance == Decimal('2500.00')


@pytest.mark.django_db
def test_in_contul_de_credit_platesti_cel_mult_datoria(client, ana_current, ana_credit):
    too_much = send(client, ana_current, ana_credit.iban, '500.01')
    exact_debt = send(client, ana_current, ana_credit.iban, '500.00')

    ana_credit.refresh_from_db()
    assert too_much.status_code == 400
    assert '500.00' in too_much.json()['detail']
    assert exact_debt.status_code == 201
    assert ana_credit.balance == ana_credit.credit_limit


@pytest.mark.django_db
def test_datoria_cardului_o_plateste_doar_titularul(ana_credit):
    mihai = User.objects.create_user('mihai@example.com', 'Mihai', 'Ionescu', 'parola123')
    mihai_current = BankAccount.objects.create(
        owner=mihai, iban='RO49SHBK0000000000000002', balance=Decimal('500.00')
    )
    client = APIClient()
    client.force_authenticate(mihai)

    response = send(client, mihai_current, ana_credit.iban, '100.00')

    assert response.status_code == 400
    assert 'titularul' in response.json()['detail']


@pytest.mark.django_db
def test_baza_nu_lasa_contul_de_credit_peste_limita(ana_credit):
    ana_credit.balance = Decimal('3000.01')

    with pytest.raises(IntegrityError):
        ana_credit.save()


@pytest.mark.django_db
def test_banii_intrati_si_iesiti_scriu_tipul_cerut(ana_current):
    received = services.credit_account(
        account_id=ana_current.id,
        amount=Decimal('200.00'),
        kind=Transaction.LOAN_DISBURSEMENT,
        description='Credit',
    )
    paid = services.debit_account(
        account_id=ana_current.id, amount=Decimal('50.00'), kind=Transaction.LOAN_PAYMENT
    )

    ana_current.refresh_from_db()
    assert received.to_account == ana_current and received.from_account is None
    assert paid.from_account == ana_current and paid.to_account is None
    assert ana_current.balance == Decimal('1150.00')


@pytest.mark.django_db
def test_banii_iesiti_nu_trec_de_sold(ana_current):
    with pytest.raises(InsufficientFunds):
        services.debit_account(
            account_id=ana_current.id, amount=Decimal('1000.01'), kind=Transaction.CARD_PAYMENT
        )


@pytest.mark.django_db
def test_in_contul_de_credit_intra_cel_mult_datoria(ana_credit):
    with pytest.raises(CreditAccountError):
        services.credit_account(
            account_id=ana_credit.id, amount=Decimal('600.00'), kind=Transaction.DEPOSIT
        )


@pytest.mark.django_db
def test_me_arata_limita_contului_de_credit(client, ana_credit):
    account = client.get('/api/me/').json()['accounts'][0]

    assert account['kind'] == 'credit'
    assert account['credit_limit'] == '3000.00'
