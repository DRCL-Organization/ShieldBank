import json
import os
from pathlib import Path

from django.core.management.base import BaseCommand
from django.utils import timezone

from risk.montecarlo import DEFAULT_HORIZON_DAYS, DEFAULT_SIMULATIONS, run_simulation

BENCHMARK_FILE = Path(__file__).resolve().parents[2] / 'benchmark_results.json'

DEFAULT_BENCHMARK_PORTFOLIO = {
    'current': 12450.0,
    'savings': 15800.0,
    'investment': 20000.0,
}


def build_worker_counts(cpu_count: int) -> list[int]:
    return sorted({w for w in (1, 2, 4, cpu_count) if 1 <= w <= cpu_count})


def run_benchmark(
    *,
    simulations: int = DEFAULT_SIMULATIONS,
    horizon_days: int = DEFAULT_HORIZON_DAYS,
    seed: int = 42,
    machine_label: str | None = None,
) -> dict:
    cpu_count = os.cpu_count() or 1
    worker_counts = build_worker_counts(cpu_count)
    runs: list[dict] = []
    base_seconds: float | None = None

    for workers in worker_counts:
        result = run_simulation(
            DEFAULT_BENCHMARK_PORTFOLIO,
            simulations=simulations,
            horizon_days=horizon_days,
            workers=workers,
            seed=seed,
        )
        seconds = result['seconds']
        if base_seconds is None:
            base_seconds = seconds
        speedup = base_seconds / seconds if seconds > 0 else 1.0
        efficiency = speedup / workers
        runs.append(
            {
                'workers': workers,
                'seconds': round(seconds, 4),
                'speedup': round(speedup, 2),
                'efficiency': round(efficiency, 2),
            }
        )

    return {
        'machine': machine_label or f'laptop Dragos, {cpu_count} nuclee',
        'measured_at': timezone.localtime(timezone.now()).isoformat(timespec='seconds'),
        'simulations': simulations,
        'horizon_days': horizon_days,
        'runs': runs,
    }


class Command(BaseCommand):
    help = 'Masoara timpul, speedup-ul si eficienta Monte Carlo pe 1..N procese.'

    def add_arguments(self, parser) -> None:
        parser.add_argument('--simulations', type=int, default=DEFAULT_SIMULATIONS)
        parser.add_argument('--horizon-days', type=int, default=DEFAULT_HORIZON_DAYS)
        parser.add_argument('--seed', type=int, default=42)
        parser.add_argument('--output', type=Path, default=BENCHMARK_FILE)

    def handle(self, *args, **options) -> None:
        data = run_benchmark(
            simulations=options['simulations'],
            horizon_days=options['horizon_days'],
            seed=options['seed'],
        )
        output_path: Path = options['output']
        output_path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')

        self.stdout.write(f'Masina: {data["machine"]} | Simulari: {data["simulations"]}')
        for run in data['runs']:
            self.stdout.write(
                f'  workers={run["workers"]} | '
                f'timp={run["seconds"]:.4f}s | '
                f'speedup={run["speedup"]:.2f}x | '
                f'eficienta={run["efficiency"]:.2f}'
            )
        self.stdout.write(self.style.SUCCESS(f'Salvat in {output_path}'))
