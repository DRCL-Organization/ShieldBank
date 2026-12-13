import pytest
from rest_framework.test import APIClient

from accounts.models import User

FRONTEND = 'http://localhost:5500'


@pytest.fixture
def client(settings):
    settings.CORS_ALLOWED_ORIGINS = [FRONTEND]
    return APIClient()


def preflight(client, origin):
    return client.options(
        '/api/transfers/',
        HTTP_ORIGIN=origin,
        HTTP_ACCESS_CONTROL_REQUEST_METHOD='POST',
        HTTP_ACCESS_CONTROL_REQUEST_HEADERS='authorization, content-type',
    )


@pytest.mark.django_db
def test_frontendul_nostru_primeste_voie_cors(client):
    response = preflight(client, FRONTEND)

    assert response['Access-Control-Allow-Origin'] == FRONTEND
    assert 'authorization' in response['Access-Control-Allow-Headers']


@pytest.mark.django_db
def test_alt_site_nu_primeste_voie_cors(client):
    response = preflight(client, 'https://site-strain.example')

    assert 'Access-Control-Allow-Origin' not in response


@pytest.mark.django_db
def test_frontendul_poate_citi_retry_after_la_429(client, settings):
    settings.RATE_LIMIT_REQUESTS = 1
    client.get('/api/me/', HTTP_ORIGIN=FRONTEND)

    blocked = client.get('/api/me/', HTTP_ORIGIN=FRONTEND)

    assert blocked.status_code == 429
    assert blocked['Access-Control-Allow-Origin'] == FRONTEND
    assert 'Retry-After' in blocked['Access-Control-Expose-Headers']


@pytest.mark.django_db
def test_documentatia_api_e_doar_pentru_admini(client):
    anonymous = client.get('/api/schema/')
    client.force_authenticate(User.objects.create_user('ana@example.com', 'Ana', 'P', 'x'))
    customer = client.get('/api/schema/')
    client.force_authenticate(
        User.objects.create_superuser('admin@example.com', 'Admin', 'S', 'parola-lunga-123')
    )
    staff = client.get('/api/schema/')

    assert anonymous.status_code == 403
    assert customer.status_code == 403
    assert staff.status_code == 200
