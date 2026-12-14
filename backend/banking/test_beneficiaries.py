from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from accounts.models import User

from . import services
from .models import BankAccount, Beneficiary


@pytest.fixture
def ana():
    return User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')


@pytest.fixture
def ana_account(ana):
    return BankAccount.objects.create(
        owner=ana, iban='RO49SHBK0000000000000001', balance=Decimal('1000.00')
    )


@pytest.fixture
def mihai():
    return User.objects.create_user('mihai@example.com', 'Mihai', 'Ionescu', 'parola123')


@pytest.fixture
def mihai_account(mihai):
    return BankAccount.objects.create(
        owner=mihai, iban='RO49SHBK0000000000000002', balance=Decimal('500.00')
    )


@pytest.fixture
def client(ana):
    client = APIClient()
    client.force_authenticate(ana)
    return client


def save(client, name, iban):
    return client.post('/api/beneficiaries/', {'name': name, 'iban': iban}, format='json')


@pytest.mark.django_db
def test_beneficiarul_se_salveaza_cu_iban_ul_curatat(client, mihai_account):
    response = save(client, 'Mihai', 'ro49 shbk 0000 0000 0000 0002')

    assert response.status_code == 201
    assert response.json()['iban'] == mihai_account.iban
    assert client.get('/api/beneficiaries/').json()[0]['name'] == 'Mihai'


@pytest.mark.django_db
def test_acelasi_iban_nu_se_salveaza_de_doua_ori(client, mihai_account):
    save(client, 'Mihai', mihai_account.iban)
    second = save(client, 'Mihai Ionescu', mihai_account.iban)

    assert second.status_code == 400
    assert 'iban' in second.json()
    assert Beneficiary.objects.count() == 1


@pytest.mark.django_db
def test_iban_ul_trebuie_sa_existe_si_sa_nu_fie_al_meu(client, ana_account):
    unknown = save(client, 'Cineva', 'RO00SHBK0000000000000099')
    mine = save(client, 'Eu', ana_account.iban)

    assert unknown.status_code == 400
    assert mine.status_code == 400
    assert not Beneficiary.objects.exists()


@pytest.mark.django_db
def test_al_51_lea_beneficiar_e_refuzat(client, ana, mihai_account):
    Beneficiary.objects.bulk_create(
        Beneficiary(owner=ana, name=f'B{index}', iban=f'RO00SHBK{index:016d}')
        for index in range(50)
    )

    response = save(client, 'Mihai', mihai_account.iban)

    assert response.status_code == 400
    assert Beneficiary.objects.filter(owner=ana).count() == 50


@pytest.mark.django_db
def test_beneficiarul_altui_client_da_404(client, mihai, ana_account):
    other = Beneficiary.objects.create(owner=mihai, name='Ana', iban=ana_account.iban)

    rename = client.patch(f'/api/beneficiaries/{other.id}/', {'name': 'X'}, format='json')
    delete = client.delete(f'/api/beneficiaries/{other.id}/')
    payments = client.get(f'/api/beneficiaries/{other.id}/payments/')

    assert [rename.status_code, delete.status_code, payments.status_code] == [404, 404, 404]
    assert Beneficiary.objects.filter(pk=other.pk, name='Ana').exists()


@pytest.mark.django_db
def test_redenumirea_si_stergerea(client, ana, mihai_account):
    beneficiary = Beneficiary.objects.create(owner=ana, name='Mihai', iban=mihai_account.iban)

    renamed = client.patch(
        f'/api/beneficiaries/{beneficiary.id}/', {'name': 'Mihai chirie'}, format='json'
    )
    deleted = client.delete(f'/api/beneficiaries/{beneficiary.id}/')

    assert renamed.json()['name'] == 'Mihai chirie'
    assert deleted.status_code == 204
    assert not Beneficiary.objects.exists()


@pytest.mark.django_db
def test_platile_recente_arata_doar_transferurile_mele_trimise(
    client, ana, mihai, ana_account, mihai_account
):
    services.transfer(
        user=ana,
        from_account_id=ana_account.id,
        to_iban=mihai_account.iban,
        amount=Decimal('25.00'),
        description='Pizza',
    )
    services.transfer(
        user=mihai,
        from_account_id=mihai_account.id,
        to_iban=ana_account.iban,
        amount=Decimal('10.00'),
    )

    recent = client.get('/api/transfers/recent/').json()

    assert len(recent) == 1
    assert recent[0]['to_iban'] == mihai_account.iban
    assert recent[0]['from_account'] == ana_account.id
    assert recent[0]['amount'] == '25.00'
    assert recent[0]['description'] == 'Pizza'


@pytest.mark.django_db
def test_platile_catre_un_beneficiar(client, ana, ana_account, mihai_account):
    beneficiary = Beneficiary.objects.create(owner=ana, name='Mihai', iban=mihai_account.iban)
    for amount in ('5.00', '7.00'):
        services.transfer(
            user=ana,
            from_account_id=ana_account.id,
            to_iban=mihai_account.iban,
            amount=Decimal(amount),
        )

    payments = client.get(f'/api/beneficiaries/{beneficiary.id}/payments/').json()

    assert [payment['amount'] for payment in payments] == ['7.00', '5.00']
