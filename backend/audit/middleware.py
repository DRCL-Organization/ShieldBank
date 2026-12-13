from collections import defaultdict, deque
from math import ceil
from threading import Lock
from time import monotonic, perf_counter

from django.conf import settings
from django.http import JsonResponse

from .models import AuditLog

LOGIN_PATHS = {'/api/auth/login/', '/admin/login/'}


def client_ip(request):
    return request.META['REMOTE_ADDR']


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

    def __call__(self, request):
        ip = client_ip(request)
        if request.method == 'POST' and request.path in LOGIN_PATHS:
            retry_after = self.register_hit(('login', ip), settings.LOGIN_RATE_LIMIT_REQUESTS)
        else:
            retry_after = self.register_hit(('all', ip), settings.RATE_LIMIT_REQUESTS)

        if retry_after is not None:
            return JsonResponse(
                {'detail': f'Prea multe cereri. Încearcă din nou peste {retry_after} secunde.'},
                status=429,
                headers={'Retry-After': str(retry_after)},
            )
        return self.get_response(request)

    def register_hit(self, key, limit):
        window = settings.RATE_LIMIT_WINDOW_SECONDS
        now = monotonic()
        with self.lock:
            hits = self.hits[key]
            while hits and hits[0] <= now - window:
                hits.popleft()
            if len(hits) >= limit:
                return max(1, ceil(hits[0] + window - now))
            hits.append(now)
            return None
