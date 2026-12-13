import threading
from decimal import Decimal

import pytest
from django.core import mail
from django.db import connection
from django.db.models import Sum
from rest_framework.test import APIClient

from accounts.models import User

from . import services
from .exceptions import InsufficientFunds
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


def total_money():
    return BankAccount.objects.aggregate(total=Sum('balance'))['total']


def run_at_once(count, action):
    barrier = threading.Barrier(count)
    outcomes = []

    def worker(index):
        barrier.wait()
        try:
            action(index)
            outcomes.append('ok')
        except Exception as error:
            outcomes.append(error)
        finally:
            connection.close()

    threads = [threading.Thread(target=worker, args=(index,)) for index in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return outcomes


def wait_for_alerts():
    for thread in threading.enumerate():
        if thread.name == 'large-transfer-alert':
            thread.join()


def send(client, from_account, to_iban, amount):
    return client.post(
        '/api/transfers/',
        {'from_account': from_account.id, 'to_iban': to_iban, 'amount': amount},
        format='json',
    )


@pytest.mark.django_db
def test_transferul_muta_banii_si_suma_totala_ramane_aceeasi(client, ana_account, mihai_account):
    before = total_money()

    response = send(client, ana_account, 'ro49 shbk 0000 0000 0000 0002', '250.00')

    ana_account.refresh_from_db()
    mihai_account.refresh_from_db()
    assert response.status_code == 201
    assert response.json()['direction'] == 'out'
    assert response.json()['counterparty_iban'] == mihai_account.iban
    assert ana_account.balance == Decimal('750.00')
    assert mihai_account.balance == Decimal('750.00')
    assert total_money() == before


@pytest.mark.django_db
def test_fonduri_insuficiente_dau_400_si_soldurile_raman_neschimbate(
    client, ana_account, mihai_account
):
    response = send(client, ana_account, mihai_account.iban, '1000.01')

    ana_account.refresh_from_db()
    assert response.status_code == 400
    assert response.json() == {'detail': 'Fonduri insuficiente. Sold disponibil: 1000.00 RON.'}
    assert ana_account.balance == Decimal('1000.00')
    assert Transaction.objects.count() == 0


@pytest.mark.django_db
@pytest.mark.parametrize('amount', ['-50.00', '0'])
def test_suma_negativa_sau_zero_da_400(client, ana_account, mihai_account, amount):
    response = send(client, ana_account, mihai_account.iban, amount)

    assert response.status_code == 400
    assert response.json() == {'amount': ['Suma trebuie să fie mai mare decât 0.']}


@pytest.mark.django_db
def test_nu_poti_trimite_din_contul_altcuiva(client, ana_account, mihai_account):
    response = send(client, mihai_account, ana_account.iban, '100.00')

    mihai_account.refresh_from_db()
    assert response.status_code == 404
    assert mihai_account.balance == Decimal('500.00')


@pytest.mark.django_db
def test_iban_inexistent_da_404(client, ana_account):
    response = send(client, ana_account, 'RO00SHBK9999999999999999', '100.00')

    assert response.status_code == 404
    assert response.json() == {'detail': 'Contul nu există.'}


@pytest.mark.django_db
def test_nu_poti_trimite_in_acelasi_cont(client, ana_account):
    response = send(client, ana_account, ana_account.iban, '100.00')

    assert response.status_code == 400


@pytest.mark.django_db
def test_withdraw_scade_soldul_si_refuza_ce_depaseste(ana_account):
    services.withdraw(account_id=ana_account.id, amount=Decimal('400.00'))

    with pytest.raises(InsufficientFunds):
        services.withdraw(account_id=ana_account.id, amount=Decimal('600.01'))

    ana_account.refresh_from_db()
    assert ana_account.balance == Decimal('600.00')


@pytest.mark.django_db
def test_fara_login_da_401_si_banii_nu_se_misca(ana_account, mihai_account):
    response = send(APIClient(), ana_account, mihai_account.iban, '100.00')

    ana_account.refresh_from_db()
    assert response.status_code == 401
    assert ana_account.balance == Decimal('1000.00')


@pytest.mark.django_db
def test_suma_cu_mai_mult_de_doua_zecimale_da_400(client, ana_account, mihai_account):
    response = send(client, ana_account, mihai_account.iban, '10.005')

    assert response.status_code == 400
    assert 'amount' in response.json()


@pytest.mark.django_db
def test_poti_trimite_tot_soldul(client, ana_account, mihai_account):
    response = send(client, ana_account, mihai_account.iban, '1000.00')

    ana_account.refresh_from_db()
    assert response.status_code == 201
    assert ana_account.balance == Decimal('0.00')


@pytest.mark.django_db
def test_conturi_in_monede_diferite_dau_400(client, ana_account, mihai_account):
    euro_account = BankAccount.objects.create(
        owner=mihai_account.owner,
        iban='RO49SHBK0000000000000003',
        currency='EUR',
        balance=Decimal('100.00'),
    )

    response = send(client, ana_account, euro_account.iban, '100.00')

    ana_account.refresh_from_db()
    euro_account.refresh_from_db()
    assert response.status_code == 400
    assert ana_account.balance == Decimal('1000.00')
    assert euro_account.balance == Decimal('100.00')


@pytest.mark.django_db(transaction=True)
def test_transferuri_simultane_in_ambele_sensuri_nu_pierd_bani(ana, ana_account, mihai_account):
    before = total_money()

    def transfer(index):
        if index % 2 == 0:
            user, source, destination = ana, ana_account, mihai_account
        else:
            user, source, destination = mihai_account.owner, mihai_account, ana_account
        services.transfer(
            user=user,
            from_account_id=source.id,
            to_iban=destination.iban,
            amount=Decimal('10.00'),
        )

    outcomes = run_at_once(20, transfer)

    ana_account.refresh_from_db()
    mihai_account.refresh_from_db()
    assert outcomes == ['ok'] * 20
    assert Transaction.objects.count() == 20
    assert ana_account.balance == Decimal('1000.00')
    assert mihai_account.balance == Decimal('500.00')
    assert total_money() == before


@pytest.mark.django_db(transaction=True)
def test_transferuri_simultane_din_acelasi_cont_nu_trec_de_sold(ana, ana_account, mihai_account):
    before = total_money()

    def transfer(index):
        services.transfer(
            user=ana,
            from_account_id=ana_account.id,
            to_iban=mihai_account.iban,
            amount=Decimal('100.00'),
        )

    outcomes = run_at_once(15, transfer)

    ana_account.refresh_from_db()
    mihai_account.refresh_from_db()
    assert outcomes.count('ok') == 10
    assert sum(isinstance(outcome, InsufficientFunds) for outcome in outcomes) == 5
    assert ana_account.balance == Decimal('0.00')
    assert mihai_account.balance == Decimal('1500.00')
    assert total_money() == before


@pytest.mark.django_db(transaction=True)
def test_retrageri_simultane_nu_trec_de_sold(ana_account):
    def withdraw(index):
        services.withdraw(account_id=ana_account.id, amount=Decimal('100.00'))

    outcomes = run_at_once(15, withdraw)

    ana_account.refresh_from_db()
    assert outcomes.count('ok') == 10
    assert sum(isinstance(outcome, InsufficientFunds) for outcome in outcomes) == 5
    assert ana_account.balance == Decimal('0.00')
    assert Transaction.objects.count() == 10


@pytest.mark.django_db
def test_transferul_peste_prag_trimite_email_dupa_commit(
    client, ana_account, mihai_account, settings, django_capture_on_commit_callbacks
):
    settings.LARGE_TRANSFER_THRESHOLD = Decimal('5000')
    ana_account.balance = Decimal('10000.00')
    ana_account.save()

    with django_capture_on_commit_callbacks(execute=True):
        response = send(client, ana_account, mihai_account.iban, '6000.00')
    wait_for_alerts()

    assert response.status_code == 201
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ['ana@example.com']
    assert mail.outbox[0].subject == 'Transfer de 6000.00 RON din contul tău'
    assert mihai_account.iban in mail.outbox[0].body


@pytest.mark.django_db
def test_transferul_egal_cu_pragul_nu_trimite_email(
    client, ana_account, mihai_account, settings, django_capture_on_commit_callbacks
):
    settings.LARGE_TRANSFER_THRESHOLD = Decimal('500')

    with django_capture_on_commit_callbacks(execute=True):
        response = send(client, ana_account, mihai_account.iban, '500.00')
    wait_for_alerts()

    assert response.status_code == 201
    assert mail.outbox == []


@pytest.mark.django_db
def test_transferul_refuzat_nu_trimite_email(
    client, ana_account, mihai_account, settings, django_capture_on_commit_callbacks
):
    settings.LARGE_TRANSFER_THRESHOLD = Decimal('500')

    with django_capture_on_commit_callbacks(execute=True):
        response = send(client, ana_account, mihai_account.iban, '6000.00')
    wait_for_alerts()

    assert response.status_code == 400
    assert mail.outbox == []
