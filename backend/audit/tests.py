from datetime import timedelta

import pytest
from django.http import HttpResponse
from django.test import RequestFactory
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User

from .middleware import RateLimitMiddleware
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


@pytest.mark.django_db
def test_fara_proxy_headerul_x_forwarded_for_e_ignorat(client, limits, clock):
    for index in range(3):
        client.get('/api/me/', HTTP_X_FORWARDED_FOR=f'6.6.6.{index}')

    spoofed = client.get('/api/me/', HTTP_X_FORWARDED_FOR='6.6.6.99')

    assert spoofed.status_code == 429
    assert set(AuditLog.objects.values_list('ip', flat=True)) == {'127.0.0.1'}


@pytest.mark.django_db
def test_in_spatele_proxy_ului_ip_ul_vine_de_la_proxy_nu_de_la_client(client, settings):
    settings.TRUSTED_PROXY_HOPS = 2

    client.get(
        '/api/me/',
        HTTP_X_FORWARDED_FOR='6.6.6.6, 81.196.20.14, 172.70.1.1',
        REMOTE_ADDR='10.0.0.5',
    )

    assert AuditLog.objects.get().ip == '81.196.20.14'


@pytest.mark.django_db
def test_header_prea_scurt_sau_invalid_foloseste_adresa_conexiunii(client, settings):
    settings.TRUSTED_PROXY_HOPS = 2

    client.get('/api/me/', HTTP_X_FORWARDED_FOR='81.196.20.14', REMOTE_ADDR='10.0.0.5')
    client.get('/api/me/', HTTP_X_FORWARDED_FOR='nu-e-ip, 1.1.1.1', REMOTE_ADDR='10.0.0.5')

    assert list(AuditLog.objects.values_list('ip', flat=True)) == ['10.0.0.5', '10.0.0.5']


@pytest.mark.django_db
def test_adresele_ipv6_din_acelasi_bloc_impart_limita(client, limits, clock):
    for index in range(3):
        client.get('/api/me/', REMOTE_ADDR=f'2001:db8::{index + 1}')

    same_block = client.get('/api/me/', REMOTE_ADDR='2001:db8::ffff')
    other_block = client.get('/api/me/', REMOTE_ADDR='2001:db8:0:1::1')

    assert same_block.status_code == 429
    assert other_block.status_code == 401


def test_limitatorul_uita_ip_urile_care_nu_mai_trimit_cereri(limits, clock):
    limiter = RateLimitMiddleware(get_response=None)
    for index in range(100):
        limiter.register_hit(('all', f'10.0.0.{index}'), limit=3)
    clock[0] += 61

    limiter.register_hit(('all', '10.0.1.1'), limit=3)

    assert list(limiter.hits) == [('all', '10.0.1.1')]


@pytest.mark.django_db
def test_simularea_de_risc_are_limita_ei_mai_mica(client, limits, clock):
    limits.EXPENSIVE_RATE_LIMIT_REQUESTS = 2

    attempts = [client.get('/api/risk/var/').status_code for _ in range(3)]
    other_route = client.get('/api/me/')

    assert attempts == [401, 401, 429]
    assert other_route.status_code == 401


def test_cand_toate_locurile_de_simulare_sunt_ocupate_raspunsul_e_503(settings):
    settings.EXPENSIVE_CONCURRENCY = 1
    request = RequestFactory().get('/api/risk/var/')
    while_running = []

    def simulation(request):
        while_running.append(limiter(RequestFactory().get('/api/risk/var/')))
        return HttpResponse(status=200)

    limiter = RateLimitMiddleware(get_response=simulation)
    first = limiter(request)
    after = limiter(RequestFactory().get('/api/risk/var/'))

    assert first.status_code == 200
    assert while_running[0].status_code == 503
    assert while_running[0]['Retry-After'] == '5'
    assert after.status_code == 200


@pytest.fixture
def staff():
    return User.objects.create_user('radu@example.com', 'Radu', 'Ilie', 'parola123', is_staff=True)


def log_entry(minutes_ago, status_code, user=None, method='GET'):
    return AuditLog.objects.create(
        created_at=timezone.now() - timedelta(minutes=minutes_ago),
        ip='10.0.0.1',
        user=user,
        method=method,
        path='/api/me/',
        status_code=status_code,
        latency_ms=12.5,
    )


@pytest.mark.django_db
def test_staff_vede_ultimele_cereri_cele_noi_primele(client, staff, ana):
    log_entry(10, 200, user=ana)
    log_entry(5, 429)
    log_entry(1, 200, method='OPTIONS')
    client.force_authenticate(staff)

    response = client.get('/api/audit/')

    assert response.status_code == 200
    assert [entry['status_code'] for entry in response.data] == [429, 200]
    assert response.data[0]['email'] is None
    assert response.data[0]['blocked'] is True
    assert response.data[1]['email'] == 'ana@example.com'
    assert response.data[1]['blocked'] is False


@pytest.mark.django_db
def test_auditul_respecta_limita_si_filtrul_de_cereri_blocate(client, staff):
    for minutes in range(5):
        log_entry(minutes, 200)
    log_entry(10, 429)
    client.force_authenticate(staff)

    limited = client.get('/api/audit/?limit=3')
    blocked = client.get('/api/audit/?blocked=true')

    assert len(limited.data) == 3
    assert [entry['status_code'] for entry in blocked.data] == [429]


@pytest.mark.django_db
def test_auditul_respinge_o_limita_peste_200(client, staff):
    client.force_authenticate(staff)

    response = client.get('/api/audit/?limit=201')

    assert response.status_code == 400
    assert 'limit' in response.data


@pytest.mark.django_db
def test_clientul_obisnuit_nu_vede_auditul(client, ana):
    log_entry(1, 200)
    client.force_authenticate(ana)

    assert client.get('/api/audit/').status_code == 403
    assert client.get('/api/me/').data['is_staff'] is False


@pytest.mark.django_db
def test_auditul_cere_autentificare(client):
    assert client.get('/api/audit/').status_code == 401
