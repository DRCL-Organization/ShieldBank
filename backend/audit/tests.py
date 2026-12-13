import pytest
from rest_framework.test import APIClient

from accounts.models import User

from .models import AuditLog


@pytest.fixture
def ana():
    return User.objects.create_user('ana@example.com', 'Ana', 'Popescu', 'parola123')


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def limits(settings):
    settings.RATE_LIMIT_REQUESTS = 3
    settings.LOGIN_RATE_LIMIT_REQUESTS = 2
    settings.RATE_LIMIT_WINDOW_SECONDS = 60
    return settings


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr('audit.middleware.monotonic', lambda: now[0])
    return now


def wrong_login(client):
    return client.post(
        '/api/auth/login/',
        {'email': 'ana@example.com', 'password': 'gresita'},
        format='json',
    )


@pytest.mark.django_db
def test_cererea_apare_in_audit_log_cu_userul_si_latenta(client, ana):
    client.force_authenticate(ana)

    response = client.get('/api/me/')

    log = AuditLog.objects.get()
    assert response.status_code == 200
    assert response['X-Response-Time'].endswith('ms')
    assert log.user == ana
    assert log.ip == '127.0.0.1'
    assert log.method == 'GET'
    assert log.path == '/api/me/'
    assert log.status_code == 200
    assert log.latency_ms >= 0


@pytest.mark.django_db
def test_cererea_fara_login_apare_fara_user(client):
    response = client.get('/api/me/')

    log = AuditLog.objects.get()
    assert response.status_code == 401
    assert log.user is None
    assert log.status_code == 401


@pytest.mark.django_db
def test_peste_limita_primesti_429_cu_retry_after(client, limits, clock):
    statuses = [client.get('/api/me/').status_code for _ in range(3)]
    clock[0] += 20

    blocked = client.get('/api/me/')

    assert statuses == [401, 401, 401]
    assert blocked.status_code == 429
    assert blocked['Retry-After'] == '40'
    assert AuditLog.objects.filter(status_code=429).count() == 1


@pytest.mark.django_db
def test_fereastra_aluneca_si_cererile_trec_din_nou(client, limits, clock):
    for _ in range(3):
        client.get('/api/me/')
    clock[0] += 59.9
    still_blocked = client.get('/api/me/')

    clock[0] += 0.1
    allowed = client.get('/api/me/')

    assert still_blocked.status_code == 429
    assert allowed.status_code == 401


@pytest.mark.django_db
def test_limita_se_numara_separat_pentru_fiecare_ip(client, limits, clock):
    for _ in range(4):
        client.get('/api/me/')

    other_ip = client.get('/api/me/', REMOTE_ADDR='10.0.0.2')

    assert other_ip.status_code == 401


@pytest.mark.django_db
def test_loginul_are_limita_lui_mai_mica(client, ana, limits, clock):
    attempts = [wrong_login(client).status_code for _ in range(3)]

    other_route = client.get('/api/me/')

    assert attempts == [401, 401, 429]
    assert other_route.status_code == 401
