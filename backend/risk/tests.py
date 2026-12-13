import json

import pytest
from django.core.management import call_command

from risk.management.commands.benchmark_var import build_worker_counts
from risk.montecarlo import run_simulation

SAMPLE_PORTFOLIO = {
    'current': 12450.0,
    'savings': 15800.0,
    'investment': 20000.0,
}


def test_same_seed_gives_identical_var_across_worker_counts():
    single = run_simulation(SAMPLE_PORTFOLIO, simulations=10_000, workers=1, seed=42)
    parallel = run_simulation(SAMPLE_PORTFOLIO, simulations=10_000, workers=2, seed=42)

    assert single['var_95'] == parallel['var_95']
    assert single['var_99'] == parallel['var_99']
    assert single['cvar_99'] == parallel['cvar_99']
    assert single['loss_histogram'] == parallel['loss_histogram']


def test_var_ordering_and_histogram_integrity():
    result = run_simulation(SAMPLE_PORTFOLIO, simulations=10_000, workers=2, seed=7)

    assert result['portfolio_value'] == 48250.0
    assert result['var_99'] >= result['var_95']
    assert result['cvar_99'] >= result['var_99']

    hist = result['loss_histogram']
    assert sum(hist['counts']) == 10_000
    assert len(hist['bin_edges']) == len(hist['counts']) + 1


def test_current_account_only_has_zero_risk():
    result = run_simulation({'current': 10000.0}, simulations=2_000, workers=1, seed=42)

    assert result['portfolio_value'] == 10000.0
    assert result['var_95'] == 0.0
    assert result['var_99'] == 0.0
    assert result['cvar_99'] == 0.0


def test_empty_portfolio_returns_zeroes():
    result = run_simulation({'current': 0.0, 'savings': 0.0}, simulations=2_000, workers=1)

    assert result['portfolio_value'] == 0.0
    assert result['var_99'] == 0.0
    assert result['loss_histogram'] == {'bin_edges': [], 'counts': []}


def test_invalid_inputs_raise_value_error():
    with pytest.raises(ValueError):
        run_simulation(SAMPLE_PORTFOLIO, simulations=500)
    with pytest.raises(ValueError):
        run_simulation(SAMPLE_PORTFOLIO, simulations=300_000)
    with pytest.raises(ValueError):
        run_simulation({'crypto': 100.0}, simulations=2_000)
    with pytest.raises(ValueError):
        run_simulation({'savings': -50.0}, simulations=2_000)


def test_benchmark_var_command_writes_valid_json(tmp_path):
    assert build_worker_counts(4) == [1, 2, 4]
    assert build_worker_counts(8) == [1, 2, 4, 8]

    output_file = tmp_path / 'benchmark.json'
    call_command('benchmark_var', '--simulations', '2000', '--output', str(output_file))

    data = json.loads(output_file.read_text(encoding='utf-8'))
    assert data['simulations'] == 2000
    assert len(data['runs']) >= 1
    assert data['runs'][0]['workers'] == 1
    assert data['runs'][0]['speedup'] == 1.0
    assert data['runs'][0]['efficiency'] == 1.0
    assert all(run['seconds'] > 0 for run in data['runs'])
