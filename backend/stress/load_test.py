import argparse
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass
class LoadTestSummary:
    total_requests: int
    status_counts: dict[int, int]
    errors: int
    avg_latency_ms: float
    total_seconds: float


def login_jwt(base_url: str, email: str, password: str, timeout: float = 10.0) -> str:
    url = f'{base_url.rstrip("/")}/api/auth/login/'
    payload = json.dumps({'email': email, 'password': password}).encode('utf-8')
    req = Request(url, data=payload, headers={'Content-Type': 'application/json'}, method='POST')
    with urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    return data['access']


def send_get_request(url: str, headers: dict[str, str], timeout: float = 10.0) -> tuple[int, float]:
    req = Request(url, headers=headers, method='GET')
    started = time.perf_counter()
    try:
        with urlopen(req, timeout=timeout) as resp:
            resp.read()
            status_code = resp.status
    except HTTPError as exc:
        exc.read()
        status_code = exc.code
    except URLError:
        status_code = 0
    latency_ms = (time.perf_counter() - started) * 1000.0
    return status_code, latency_ms


def run_load_test(
    base_url: str,
    *,
    path: str = '/api/me/',
    total_requests: int = 120,
    workers: int = 20,
    token: str | None = None,
    timeout: float = 10.0,
) -> LoadTestSummary:
    url = f'{base_url.rstrip("/")}/{path.lstrip("/")}'
    headers = {'Accept': 'application/json'}
    if token:
        headers['Authorization'] = f'Bearer {token}'

    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [
            executor.submit(send_get_request, url, headers, timeout) for _ in range(total_requests)
        ]
        results = [future.result() for future in futures]
    total_seconds = time.perf_counter() - started

    counts: Counter[int] = Counter()
    latencies: list[float] = []
    errors = 0
    for status_code, latency_ms in results:
        if status_code == 0:
            errors += 1
        else:
            counts[status_code] += 1
        latencies.append(latency_ms)

    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
    return LoadTestSummary(
        total_requests=total_requests,
        status_counts=dict(sorted(counts.items())),
        errors=errors,
        avg_latency_ms=round(avg_latency, 2),
        total_seconds=round(total_seconds, 3),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description='Load test concurent pentru ShieldBank API.')
    parser.add_argument('--base-url', default='http://127.0.0.1:8000')
    parser.add_argument('--path', default='/api/me/')
    parser.add_argument('--requests', type=int, default=120)
    parser.add_argument('--workers', type=int, default=20)
    parser.add_argument('--email', default='')
    parser.add_argument('--password', default='')
    args = parser.parse_args()

    token = None
    if args.email and args.password:
        token = login_jwt(args.base_url, args.email, args.password)

    summary = run_load_test(
        args.base_url,
        path=args.path,
        total_requests=args.requests,
        workers=args.workers,
        token=token,
    )
    print(f'Target: {args.base_url}{args.path}')
    print(f'Total cereri: {summary.total_requests} in {summary.total_seconds}s')
    print(f'Statusuri HTTP: {summary.status_counts}')
    print(f'Erori retea: {summary.errors} | Latenta medie: {summary.avg_latency_ms} ms')


if __name__ == '__main__':
    main()
