import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from risk.portfolio import TRADING_DAYS_PER_YEAR, get_asset_params, normalize_portfolio

MIN_SIMULATIONS = 1_000
MAX_SIMULATIONS = 200_000
DEFAULT_SIMULATIONS = 100_000
DEFAULT_HORIZON_DAYS = 30
DEFAULT_HISTOGRAM_BINS = 24
DEFAULT_CHUNKS = 8


def simulate_chunk(
    n: int,
    seed: np.random.SeedSequence | int,
    portfolio: dict[str, float],
    horizon_days: int = DEFAULT_HORIZON_DAYS,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    initial_total = sum(portfolio.values())
    final_values = np.zeros(n, dtype=np.float64)
    dt = 1.0 / TRADING_DAYS_PER_YEAR

    for kind, balance in portfolio.items():
        params = get_asset_params(kind)
        if params.annual_return == 0.0 and params.annual_volatility == 0.0:
            final_values += balance
            continue

        drift = (params.annual_return - 0.5 * params.annual_volatility**2) * dt
        vol = params.annual_volatility * np.sqrt(dt)
        daily_shocks = rng.standard_normal((n, horizon_days))
        log_returns = np.sum(drift + vol * daily_shocks, axis=1)
        final_values += balance * np.exp(log_returns)

    return initial_total - final_values


def _run_chunk(args: tuple[int, np.random.SeedSequence, dict[str, float], int]) -> np.ndarray:
    n, seed, portfolio, horizon_days = args
    return simulate_chunk(n, seed, portfolio, horizon_days)


def _split_counts(total: int, chunks: int) -> list[int]:
    base, remainder = divmod(total, chunks)
    return [base + (1 if i < remainder else 0) for i in range(chunks)]


def run_simulation(
    portfolio: dict[str, float],
    *,
    simulations: int = DEFAULT_SIMULATIONS,
    horizon_days: int = DEFAULT_HORIZON_DAYS,
    workers: int | None = None,
    seed: int = 42,
    histogram_bins: int = DEFAULT_HISTOGRAM_BINS,
    num_chunks: int = DEFAULT_CHUNKS,
) -> dict:
    if not MIN_SIMULATIONS <= simulations <= MAX_SIMULATIONS:
        raise ValueError(
            f'Numarul de simulari trebuie sa fie intre {MIN_SIMULATIONS} si {MAX_SIMULATIONS}.'
        )
    if not 1 <= horizon_days <= 365:
        raise ValueError('Orizontul de timp trebuie sa fie intre 1 si 365 de zile.')

    clean_portfolio = normalize_portfolio(portfolio)
    portfolio_value = sum(clean_portfolio.values())
    worker_count = workers if workers is not None else (os.cpu_count() or 1)
    if worker_count < 1:
        raise ValueError('Numarul de procese trebuie sa fie cel putin 1.')

    if portfolio_value == 0.0:
        return {
            'portfolio_value': 0.0,
            'horizon_days': horizon_days,
            'simulations': simulations,
            'var_95': 0.0,
            'var_99': 0.0,
            'cvar_99': 0.0,
            'seconds': 0.0,
            'workers': worker_count,
            'loss_histogram': {'bin_edges': [], 'counts': []},
        }

    t0 = time.perf_counter()
    chunk_sizes = _split_counts(simulations, num_chunks)
    child_seeds = np.random.SeedSequence(seed).spawn(len(chunk_sizes))
    tasks = [
        (n, child_seed, clean_portfolio, horizon_days)
        for n, child_seed in zip(chunk_sizes, child_seeds, strict=True)
    ]

    if worker_count == 1:
        chunks = [_run_chunk(task) for task in tasks]
    else:
        with ProcessPoolExecutor(max_workers=worker_count) as executor:
            chunks = list(executor.map(_run_chunk, tasks))

    losses = np.concatenate(chunks)
    var_95 = float(np.percentile(losses, 95))
    var_99 = float(np.percentile(losses, 99))
    tail = losses[losses >= var_99]
    cvar_99 = float(np.mean(tail)) if tail.size > 0 else var_99
    counts, bin_edges = np.histogram(losses, bins=histogram_bins)
    seconds = time.perf_counter() - t0

    return {
        'portfolio_value': round(portfolio_value, 2),
        'horizon_days': horizon_days,
        'simulations': simulations,
        'var_95': round(var_95, 2),
        'var_99': round(var_99, 2),
        'cvar_99': round(cvar_99, 2),
        'seconds': round(seconds, 4),
        'workers': worker_count,
        'loss_histogram': {
            'bin_edges': [round(float(x), 2) for x in bin_edges],
            'counts': [int(c) for c in counts],
        },
    }
