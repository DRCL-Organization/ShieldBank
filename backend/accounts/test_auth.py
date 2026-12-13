import pytest
from rest_framework.test import APIClient

from .models import User


@pytest.fixture
def client():
    User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')
    return APIClient()


def login(client):
    response = client.post(
        '/api/auth/login/', {'email': 'ana@example.com', 'password': 'parola123'}
    )
    return response.json()


@pytest.mark.django_db
def test_login_intoarce_tokenurile_si_numele(client):
    body = login(client)

    assert body['full_name'] == 'Ana Popescu'
    assert body['access']
    assert body['refresh']


@pytest.mark.django_db
def test_login_cu_parola_gresita_da_401(client):
    response = client.post('/api/auth/login/', {'email': 'ana@example.com', 'password': 'gresita'})

    assert response.status_code == 401
    assert response.json() == {'detail': 'Emailul sau parola nu sunt corecte.'}


@pytest.mark.django_db
def test_fara_token_api_ul_raspunde_401(client):
    assert client.get('/api/me/').status_code == 401


@pytest.mark.django_db
def test_refresh_vechi_nu_mai_merge_dupa_rotire(client):
    old_refresh = login(client)['refresh']

    first = client.post('/api/auth/refresh/', {'refresh': old_refresh})
    second = client.post('/api/auth/refresh/', {'refresh': old_refresh})

    assert first.status_code == 200
    assert second.status_code == 401


@pytest.mark.django_db
def test_dupa_logout_refresh_ul_nu_mai_merge(client):
    tokens = login(client)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {tokens["access"]}')

    logout = client.post('/api/auth/logout/', {'refresh': tokens['refresh']})
    refresh = client.post('/api/auth/refresh/', {'refresh': tokens['refresh']})

    assert logout.status_code == 205
    assert refresh.status_code == 401
