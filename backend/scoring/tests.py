from datetime import datetime, timedelta, timezone

from django.core.management import call_command

from scoring.features import (
    AccountSnapshot,
    TransactionRecord,
    compute_features_from_records,
)
from scoring.training import predict_credit_score, train_and_save_model


def test_compute_features_ignores_internal_transfers():
    now = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
    accounts = [
        AccountSnapshot(account_id=1, balance=4000.0, created_at=now - timedelta(days=365)),
        AccountSnapshot(account_id=2, balance=2000.0, created_at=now - timedelta(days=100)),
    ]
    transactions = [
        TransactionRecord(
            from_account_id=None,
            to_account_id=1,
            amount=9000.0,
            created_at=now - timedelta(days=20),
        ),
        TransactionRecord(
            from_account_id=1,
            to_account_id=2,
            amount=2000.0,
            created_at=now - timedelta(days=15),
        ),
        TransactionRecord(
            from_account_id=1,
            to_account_id=99,
            amount=3000.0,
            created_at=now - timedelta(days=10),
        ),
    ]

    features = compute_features_from_records(accounts, transactions, as_of=now)

    assert features['avg_monthly_income'] == 3000.0
    assert features['expense_ratio'] == round(3000.0 / 9000.0, 4)
    assert features['account_age_days'] == 365
    assert features['low_balance_days'] == 69


def test_compute_features_empty_accounts_returns_zeroes():
    now = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
    features = compute_features_from_records([], [], as_of=now)

    assert all(val == 0.0 for val in features.values())


def test_train_and_predict_distinguishes_good_vs_risky_client(tmp_path):
    model_path = tmp_path / 'credit_model.joblib'
    summary = train_and_save_model(n_samples=3000, seed=42, output_path=model_path)

    assert model_path.exists()
    assert summary['best_model'] in {'logistic_regression', 'gaussian_naive_bayes'}
    for metrics in summary['metrics'].values():
        assert metrics['accuracy'] > 0.70
        assert metrics['roc_auc'] > 0.72

    good_client = predict_credit_score(
        {
            'avg_monthly_income': 8500.0,
            'expense_ratio': 0.35,
            'balance_volatility': 0.12,
            'low_balance_days': 0,
            'account_age_days': 900,
        },
        model_path=model_path,
    )
    risky_client = predict_credit_score(
        {
            'avg_monthly_income': 1800.0,
            'expense_ratio': 1.20,
            'balance_volatility': 0.95,
            'low_balance_days': 40,
            'account_age_days': 45,
        },
        model_path=model_path,
    )

    assert 0 <= risky_client['score'] < good_client['score'] <= 100
    assert good_client['eligible'] is True
    assert risky_client['eligible'] is False
    assert len(good_client['reasons']) == 3
    assert all(r['effect'] in {'positive', 'negative'} for r in good_client['reasons'])


def test_train_scoring_command_saves_model(tmp_path):
    output_file = tmp_path / 'cli_model.joblib'
    call_command('train_scoring', '--samples', '800', '--output', str(output_file))

    assert output_file.exists()


def test_insufficient_history_returns_zero_and_ineligible(tmp_path):
    model_path = tmp_path / 'credit_model.joblib'
    train_and_save_model(n_samples=800, seed=42, output_path=model_path)

    result = predict_credit_score(
        {
            'avg_monthly_income': 0.0,
            'expense_ratio': 0.0,
            'balance_volatility': 0.0,
            'low_balance_days': 0,
            'account_age_days': 0,
        },
        model_path=model_path,
    )

    assert result['score'] == 0
    assert result['eligible'] is False
    assert result['model'] == 'insufficient_history'
    assert 'Istoric insuficient' in result['detail']
    assert result['reasons'][0]['label'] == 'Istoric insuficient'
