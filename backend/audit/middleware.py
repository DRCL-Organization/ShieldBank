from collections import defaultdict, deque
from ipaddress import ip_address, ip_network
from math import ceil
from threading import BoundedSemaphore, Lock
from time import monotonic, perf_counter

from django.conf import settings
from django.http import JsonResponse

from .models import AuditLog

EXPENSIVE_PATHS = {'/api/risk/var/'}


def client_ip(request):
    hops = settings.TRUSTED_PROXY_HOPS
    forwarded = [ip.strip() for ip in request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')]
    if hops and len(forwarded) >= hops:
        candidate = forwarded[-hops]
        try:
            return str(ip_address(candidate))
        except ValueError:
            pass
    return request.META['REMOTE_ADDR']


def checks_password(request):
    if request.method != 'POST':
        return False
    login_paths = {'/api/auth/login/', f'/{settings.ADMIN_URL}login/'}
    card_reveal = request.path.startswith('/api/cards/') and request.path.endswith('/reveal/')
    return request.path in login_paths or card_reveal


def rate_limit_key(ip):
    address = ip_address(ip)
    if address.version == 6:
        return str(ip_network(f'{address}/64', strict=False))
    return ip


class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = perf_counter()
        response = self.get_response(request)
        latency_ms = (perf_counter() - started) * 1000

        user = getattr(request, 'user', None)
        AuditLog.objects.create(
            ip=client_ip(request),
            user=user if user is not None and user.is_authenticated else None,
            method=request.method,
            path=request.path[:255],
            status_code=response.status_code,
            latency_ms=latency_ms,
        )
        response['X-Response-Time'] = f'{latency_ms:.1f}ms'
        return response


class RateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.hits = defaultdict(deque)
        self.lock = Lock()
        self.last_cleanup = monotonic()
        self.expensive_slots = BoundedSemaphore(settings.EXPENSIVE_CONCURRENCY)

    def __call__(self, request):
        key = rate_limit_key(client_ip(request))
        expensive = request.path in EXPENSIVE_PATHS
        if checks_password(request):
            retry_after = self.register_hit(('login', key), settings.LOGIN_RATE_LIMIT_REQUESTS)
        elif expensive:
            retry_after = self.register_hit(
                ('expensive', key), settings.EXPENSIVE_RATE_LIMIT_REQUESTS
            )
        else:
            retry_after = self.register_hit(('all', key), settings.RATE_LIMIT_REQUESTS)

        if retry_after is not None:
            return JsonResponse(
                {'detail': f'Prea multe cereri. Încearcă din nou peste {retry_after} secunde.'},
                status=429,
                headers={'Retry-After': str(retry_after)},
            )
        if not expensive:
            return self.get_response(request)

        if not self.expensive_slots.acquire(blocking=False):
            return JsonResponse(
                {'detail': 'Rulează deja alte simulări. Încearcă din nou peste 5 secunde.'},
                status=503,
                headers={'Retry-After': '5'},
            )
        try:
            return self.get_response(request)
        finally:
            self.expensive_slots.release()

    def register_hit(self, key, limit):
        window = settings.RATE_LIMIT_WINDOW_SECONDS
        now = monotonic()
        with self.lock:
            if now - self.last_cleanup > window:
                self.forget_idle(now - window)
                self.last_cleanup = now
            hits = self.hits[key]
            while hits and hits[0] <= now - window:
                hits.popleft()
            if len(hits) >= limit:
                return max(1, ceil(hits[0] + window - now))
            hits.append(now)
            return None

    def forget_idle(self, cutoff):
        idle = [key for key, hits in self.hits.items() if not hits or hits[-1] <= cutoff]
        for key in idle:
            del self.hits[key]
