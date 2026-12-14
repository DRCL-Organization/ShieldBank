from contextlib import contextmanager
from decimal import Decimal

import pytest
from django.db import connection
from rest_framework.test import APIClient

from accounts.models import User
from banking.models import BankAccount


@contextmanager
def sent_queries():
    queries = []

    def capture(execute, sql, params, many, context):
        queries.append((sql, params))
        return execute(sql, params, many, context)

    with connection.execute_wrapper(capture):
        yield queries


def assert_only_as_parameter(queries, value):
    as_parameter = [sql for sql, params in queries if params and value in params]
    in_sql_text = [sql for sql, params in queries if value in sql]
    assert as_parameter, f'{value!r} nu a ajuns la baza de date'
    assert in_sql_text == []


@pytest.fixture
def ana():
    return User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola-lunga-123')


@pytest.mark.django_db
def test_emailul_de_la_login_ajunge_la_baza_doar_ca_parametru(ana):
    email = 'nimeni.altcineva@example.com'

    with sent_queries() as queries:
        response = APIClient().post(
            '/api/auth/login/', {'email': email, 'password': 'orice'}, format='json'
        )

    assert response.status_code == 401
    assert_only_as_parameter(queries, email)


@pytest.mark.django_db
def test_iban_ul_si_descrierea_de_la_transfer_ajung_la_baza_doar_ca_parametri(ana):
    source = BankAccount.objects.create(
        owner=ana, iban='RO49SHBK0000000000000001', balance=Decimal('100.00')
    )
    mihai = User.objects.create_user('mihai@example.com', 'Mihai', 'Ionescu', 'parola-lunga-123')
    destination = BankAccount.objects.create(owner=mihai, iban='RO49SHBK0000000000000002')
    description = 'chirie decembrie, apartamentul 4'
    client = APIClient()
    client.force_authenticate(ana)

    with sent_queries() as queries:
        response = client.post(
            '/api/transfers/',
            {
                'from_account': source.id,
                'to_iban': destination.iban,
                'amount': '10.00',
                'description': description,
            },
            format='json',
        )

    assert response.status_code == 201
    assert_only_as_parameter(queries, destination.iban)
    assert_only_as_parameter(queries, description)
