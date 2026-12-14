from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from accounts.models import User
from banking.exceptions import InsufficientFunds
from banking.models import BankAccount, Transaction
from banking.test_transfers import run_at_once

from .crypto import card_cvv, decrypt_card_number, encrypt_card_number
from .models import Card
from .numbers import generate_card_number, is_luhn_valid
from .services import issue_card, pay_with_card


@pytest.fixture
def ana():
    return User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')


@pytest.fixture
def ana_account(ana):
    return BankAccount.objects.create(
        owner=ana, iban='RO49SHBK0000000000000001', balance=Decimal('1000.00')
    )


@pytest.fixture
def ana_card(ana_account):
    return issue_card(ana_account, Card.VISA)


@pytest.fixture
def mihai_card():
    mihai = User.objects.create_user('mihai@example.com', 'Mihai', 'Ionescu', 'parola123')
    account = BankAccount.objects.create(
        owner=mihai, iban='RO49SHBK0000000000000002', balance=Decimal('500.00')
    )
    return issue_card(account, Card.MASTERCARD)


@pytest.fixture
def client(ana):
    client = APIClient()
    client.force_authenticate(ana)
    return client


def pay(client, card, amount, merchant='Librărie'):
    return client.post(
        f'/api/cards/{card.id}/payments/', {'merchant': merchant, 'amount': amount}, format='json'
    )


def test_luhn_recunoaste_un_numar_valid_si_unul_gresit():
    assert is_luhn_valid('79927398713')
    assert not is_luhn_valid('79927398710')


@pytest.mark.parametrize('network, prefixes', [('visa', ('4',)), ('mastercard', ('51', '55'))])
def test_numarul_generat_are_16_cifre_prefixul_retelei_si_trece_de_luhn(network, prefixes):
    for _ in range(50):
        number = generate_card_number(network)
        assert len(number) == 16 and number.isdigit()
        assert is_luhn_valid(number)
        if network == 'visa':
            assert number.startswith('4')
        else:
            assert '51' <= number[:2] <= '55'


def test_numarul_criptat_nu_contine_numarul_si_se_poate_citi_inapoi():
    token = encrypt_card_number('4000123412341234')

    assert '4000123412341234' not in token
    assert decrypt_card_number(token) == '4000123412341234'


def test_cvv_are_trei_cifre_si_se_schimba_cu_expirarea():
    first = card_cvv('4000123412341234', 12, 2030)

    assert len(first) == 3 and first.isdigit()
    assert card_cvv('4000123412341234', 12, 2030) == first
    assert {card_cvv('4000123412341234', month, 2030) for month in range(1, 13)} != {first}


@pytest.mark.django_db
def test_cardul_are_numele_titularului_fara_diacritice(ana_account):
    ana_account.owner.last_name = 'Ștefănescu'
    ana_account.owner.save()

    card = issue_card(ana_account, Card.VISA)

    assert card.holder_name == 'ANA STEFANESCU'


@pytest.mark.django_db
def test_lista_de_carduri_nu_contine_numarul_complet(client, ana_card):
    response = client.get('/api/cards/')
    number = decrypt_card_number(ana_card.pan_encrypted)

    assert response.status_code == 200
    assert response.json()[0]['last4'] == number[-4:]
    assert number not in response.content.decode()


@pytest.mark.django_db
def test_lista_arata_doar_cardurile_mele(client, ana_card, mihai_card):
    ids = [card['id'] for card in client.get('/api/cards/').json()]

    assert ids == [ana_card.id]


@pytest.mark.django_db
def test_emiterea_unui_card_si_al_doilea_pe_acelasi_cont_e_refuzat(client, ana_account):
    first = client.post('/api/cards/', {'account': ana_account.id, 'network': 'visa'})
    second = client.post('/api/cards/', {'account': ana_account.id, 'network': 'mastercard'})

    assert first.status_code == 201
    assert first.json()['status'] == 'active'
    assert second.status_code == 400
    assert Card.objects.count() == 1


@pytest.mark.django_db
def test_nu_poti_emite_card_pe_contul_altcuiva(client, mihai_card):
    response = client.post('/api/cards/', {'account': mihai_card.account_id, 'network': 'visa'})

    assert response.status_code == 404


@pytest.mark.django_db
def test_contul_de_credit_nu_primeste_card_de_debit(client, ana):
    credit = BankAccount.objects.create(
        owner=ana,
        iban='RO49SHBK0000000000000009',
        kind=BankAccount.CREDIT,
        credit_limit=Decimal('3000.00'),
        balance=Decimal('3000.00'),
    )

    response = client.post('/api/cards/', {'account': credit.id, 'network': 'visa'})

    assert response.status_code == 400
    assert not Card.objects.exists()


@pytest.mark.django_db
def test_parola_gresita_nu_arata_datele_cardului(client, ana_card):
    response = client.post(f'/api/cards/{ana_card.id}/reveal/', {'password': 'gresita'})

    assert response.status_code == 403
    assert decrypt_card_number(ana_card.pan_encrypted) not in response.content.decode()


@pytest.mark.django_db
def test_parola_corecta_arata_numarul_expirarea_si_cvv(client, ana_card):
    response = client.post(f'/api/cards/{ana_card.id}/reveal/', {'password': 'parola123'})
    details = response.json()

    assert response.status_code == 200
    assert response['Cache-Control'] == 'no-store'
    assert details['number'].endswith(ana_card.pan_last4)
    assert is_luhn_valid(details['number'])
    assert details['cvv'] == card_cvv(
        details['number'], ana_card.expiry_month, ana_card.expiry_year
    )


@pytest.mark.django_db
def test_cardul_altui_client_da_404_peste_tot(client, mihai_card):
    reveal = client.post(f'/api/cards/{mihai_card.id}/reveal/', {'password': 'parola123'})
    freeze = client.patch(f'/api/cards/{mihai_card.id}/', {'status': 'frozen'})
    payment = pay(client, mihai_card, '10.00')

    assert [reveal.status_code, freeze.status_code, payment.status_code] == [404, 404, 404]
    mihai_card.refresh_from_db()
    assert mihai_card.status == Card.ACTIVE


@pytest.mark.django_db
def test_plata_cu_cardul_scade_soldul_si_scrie_tranzactia(client, ana_card, ana_account):
    response = pay(client, ana_card, '120.50', merchant='Farmacie')

    ana_account.refresh_from_db()
    payment = Transaction.objects.get()
    assert response.status_code == 201
    assert ana_account.balance == Decimal('879.50')
    assert payment.kind == Transaction.CARD_PAYMENT
    assert payment.description == f'Card •• {ana_card.pan_last4} · Farmacie'


@pytest.mark.django_db
def test_cardul_blocat_refuza_plata_iar_deblocat_merge(client, ana_card):
    client.patch(f'/api/cards/{ana_card.id}/', {'status': 'frozen'})
    refused = pay(client, ana_card, '10.00')
    client.patch(f'/api/cards/{ana_card.id}/', {'status': 'active'})
    accepted = pay(client, ana_card, '10.00')

    assert refused.status_code == 400
    assert 'blocat' in refused.json()['detail']
    assert accepted.status_code == 201


@pytest.mark.django_db
def test_cardul_expirat_refuza_plata(client, ana_card):
    Card.objects.filter(pk=ana_card.pk).update(expiry_year=2020)

    response = pay(client, ana_card, '10.00')

    assert response.status_code == 400
    assert 'expirat' in response.json()['detail']


@pytest.mark.django_db
def test_plata_peste_sold_e_refuzata(client, ana_card):
    response = pay(client, ana_card, '1000.01')

    assert response.status_code == 400
    assert 'Fonduri insuficiente' in response.json()['detail']


@pytest.mark.django_db(transaction=True)
def test_plati_simultane_cu_acelasi_card_nu_trec_de_sold(ana, ana_account):
    card = issue_card(ana_account, Card.VISA)

    def pay_once(index):
        pay_with_card(user=ana, card_id=card.id, merchant='Magazin', amount=Decimal('100.00'))

    outcomes = run_at_once(15, pay_once)

    ana_account.refresh_from_db()
    assert outcomes.count('ok') == 10
    assert sum(isinstance(outcome, InsufficientFunds) for outcome in outcomes) == 5
    assert ana_account.balance == Decimal('0.00')


@pytest.mark.django_db
def test_afisarea_datelor_cardului_are_limita_loginului(client, ana_card, settings):
    settings.LOGIN_RATE_LIMIT_REQUESTS = 2
    url = f'/api/cards/{ana_card.id}/reveal/'

    codes = [client.post(url, {'password': 'gresita'}).status_code for _ in range(3)]

    assert codes == [403, 403, 429]
