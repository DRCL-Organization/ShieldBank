import json
from collections import defaultdict

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from banking.models import BankAccount
from risk.management.commands.benchmark_var import BENCHMARK_FILE
from risk.montecarlo import (
    DEFAULT_HORIZON_DAYS,
    DEFAULT_SIMULATIONS,
    MAX_SIMULATIONS,
    MIN_SIMULATIONS,
    run_simulation,
)


def load_saved_benchmark() -> dict | None:
    if not BENCHMARK_FILE.exists():
        return None
    return json.loads(BENCHMARK_FILE.read_text(encoding='utf-8'))


def build_user_portfolio(user) -> dict[str, float]:
    portfolio: dict[str, float] = defaultdict(float)
    for account in BankAccount.objects.filter(owner=user).only('kind', 'balance'):
        portfolio[account.kind] += float(account.balance)
    return dict(portfolio)


def _parse_int_param(raw: str | None, default: int, name: str) -> int:
    if raw is None or raw == '':
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f'Parametrul {name} trebuie sa fie un numar intreg.') from exc


class RiskVaRView(APIView):
    @extend_schema(
        parameters=[
            OpenApiParameter(
                name='simulations',
                type=int,
                required=False,
                description=f'Numar simulari ({MIN_SIMULATIONS}..{MAX_SIMULATIONS})',
            ),
            OpenApiParameter(
                name='horizon_days',
                type=int,
                required=False,
                description='Orizont in zile (1..365)',
            ),
        ],
        responses={200: dict},
    )
    def get(self, request):
        try:
            simulations = _parse_int_param(
                request.query_params.get('simulations'), DEFAULT_SIMULATIONS, 'simulations'
            )
            horizon_days = _parse_int_param(
                request.query_params.get('horizon_days'), DEFAULT_HORIZON_DAYS, 'horizon_days'
            )
            seed = _parse_int_param(request.query_params.get('seed'), 42, 'seed')
            portfolio = build_user_portfolio(request.user)
            result = run_simulation(
                portfolio,
                simulations=simulations,
                horizon_days=horizon_days,
                workers=1,
                seed=seed,
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        result['benchmark'] = load_saved_benchmark()
        return Response(result, status=status.HTTP_200_OK)
