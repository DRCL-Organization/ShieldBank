from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from scoring.features import FEATURE_LABELS, FEATURE_NAMES

MODEL_FILE = Path(__file__).resolve().parent / 'credit_model.joblib'
ELIGIBILITY_THRESHOLD = 60
INT_FEATURES = {'low_balance_days', 'account_age_days'}


def generate_synthetic_dataset(
    n_samples: int = 3000,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.Series]:
    rng = np.random.default_rng(seed)

    avg_monthly_income = rng.lognormal(mean=8.45, sigma=0.45, size=n_samples).clip(1200.0, 25000.0)
    expense_ratio = rng.normal(loc=0.68, scale=0.22, size=n_samples).clip(0.15, 1.50)
    balance_volatility = rng.gamma(shape=2.0, scale=0.18, size=n_samples).clip(0.02, 1.50)
    low_balance_days = rng.poisson(lam=np.clip(expense_ratio * 10.0, 1.0, 25.0)).clip(0, 90)
    account_age_days = rng.integers(30, 1825, size=n_samples)

    logits = (
        0.75
        + 0.00045 * (avg_monthly_income - 4200.0)
        - 4.2 * (expense_ratio - 0.65)
        - 2.1 * (balance_volatility - 0.30)
        - 0.09 * low_balance_days
        + 0.0009 * (account_age_days - 365.0)
        + rng.normal(0.0, 0.85, size=n_samples)
    )
    probs = 1.0 / (1.0 + np.exp(-logits))
    repaid = (rng.random(n_samples) < probs).astype(int)

    features = pd.DataFrame(
        {
            'avg_monthly_income': np.round(avg_monthly_income, 2),
            'expense_ratio': np.round(expense_ratio, 4),
            'balance_volatility': np.round(balance_volatility, 4),
            'low_balance_days': low_balance_days.astype(int),
            'account_age_days': account_age_days.astype(int),
        },
        columns=list(FEATURE_NAMES),
    )
    return features, pd.Series(repaid, name='repaid')


def _build_candidates(seed: int) -> dict[str, Pipeline]:
    return {
        'logistic_regression': Pipeline(
            [
                ('scaler', StandardScaler()),
                ('clf', LogisticRegression(random_state=seed, max_iter=1000)),
            ]
        ),
        'gaussian_naive_bayes': Pipeline(
            [
                ('scaler', StandardScaler()),
                ('clf', GaussianNB()),
            ]
        ),
    }


def _evaluate_model(
    pipeline: Pipeline,
    x_test: pd.DataFrame,
    y_test: pd.Series,
) -> dict[str, float]:
    preds = pipeline.predict(x_test)
    probs = pipeline.predict_proba(x_test)[:, 1]
    return {
        'accuracy': round(float(accuracy_score(y_test, preds)), 4),
        'roc_auc': round(float(roc_auc_score(y_test, probs)), 4),
        'precision': round(float(precision_score(y_test, preds, zero_division=0)), 4),
        'recall': round(float(recall_score(y_test, preds, zero_division=0)), 4),
        'f1': round(float(f1_score(y_test, preds, zero_division=0)), 4),
    }


def train_and_save_model(
    *,
    n_samples: int = 3000,
    seed: int = 42,
    output_path: Path = MODEL_FILE,
) -> dict:
    x_df, y_series = generate_synthetic_dataset(n_samples=n_samples, seed=seed)
    x_train, x_test, y_train, y_test = train_test_split(
        x_df,
        y_series,
        test_size=0.2,
        random_state=seed,
        stratify=y_series,
    )

    comparison: dict[str, dict[str, float]] = {}
    trained: dict[str, Pipeline] = {}

    for name, pipeline in _build_candidates(seed).items():
        pipeline.fit(x_train, y_train)
        trained[name] = pipeline
        comparison[name] = _evaluate_model(pipeline, x_test, y_test)

    best_name = max(
        comparison,
        key=lambda name: (comparison[name]['roc_auc'], comparison[name]['accuracy']),
    )
    bundle = {
        'model_name': best_name,
        'pipeline': trained[best_name],
        'feature_names': list(FEATURE_NAMES),
        'metrics': comparison,
    }
    joblib.dump(bundle, output_path)
    return {
        'best_model': best_name,
        'metrics': comparison,
        'model_path': str(output_path),
    }


@lru_cache(maxsize=4)
def _load_cached_bundle(path_str: str, mtime_ns: int) -> dict:
    return joblib.load(path_str)


def load_model_bundle(model_path: Path = MODEL_FILE) -> dict:
    if not model_path.exists():
        raise FileNotFoundError(
            'Modelul de credit scoring nu este antrenat. Ruleaza: python manage.py train_scoring'
        )
    return _load_cached_bundle(str(model_path), model_path.stat().st_mtime_ns)


def _compute_contributions(pipeline: Pipeline, x_df: pd.DataFrame) -> np.ndarray:
    scaler = pipeline.named_steps['scaler']
    clf = pipeline.named_steps['clf']
    x_scaled = scaler.transform(x_df)[0]

    if hasattr(clf, 'coef_'):
        return clf.coef_[0] * x_scaled

    mean_0, mean_1 = clf.theta_[0], clf.theta_[1]
    var_0, var_1 = clf.var_[0], clf.var_[1]
    ll_0 = -0.5 * (np.log(2.0 * np.pi * var_0) + ((x_scaled - mean_0) ** 2) / var_0)
    ll_1 = -0.5 * (np.log(2.0 * np.pi * var_1) + ((x_scaled - mean_1) ** 2) / var_1)
    return ll_1 - ll_0


def has_sufficient_history(feature_values: dict[str, float]) -> bool:
    return (
        float(feature_values.get('avg_monthly_income', 0.0)) > 0.0
        or float(feature_values.get('expense_ratio', 0.0)) > 0.0
    )


def predict_credit_score(
    feature_values: dict[str, float],
    *,
    model_path: Path = MODEL_FILE,
) -> dict:
    if not has_sufficient_history(feature_values):
        return {
            'score': 0,
            'eligible': False,
            'model': 'insufficient_history',
            'detail': 'Istoric insuficient pentru calculul scorului de credit.',
            'reasons': [
                {
                    'feature': 'insufficient_history',
                    'label': 'Istoric insuficient',
                    'value': 0,
                    'effect': 'negative',
                }
            ],
        }

    bundle = load_model_bundle(model_path)
    pipeline: Pipeline = bundle['pipeline']
    feature_names: list[str] = bundle['feature_names']

    row = pd.DataFrame(
        [[float(feature_values.get(name, 0.0)) for name in feature_names]],
        columns=feature_names,
    )
    probability = float(pipeline.predict_proba(row)[0, 1])
    score = int(round(probability * 100))
    contributions = _compute_contributions(pipeline, row)

    ranked = sorted(
        zip(feature_names, contributions, strict=True),
        key=lambda item: abs(float(item[1])),
        reverse=True,
    )
    reasons = []
    for name, contrib in ranked[:3]:
        raw_val = feature_values.get(name, 0.0)
        formatted_val = int(round(raw_val)) if name in INT_FEATURES else round(float(raw_val), 2)
        reasons.append(
            {
                'feature': name,
                'label': FEATURE_LABELS[name],
                'value': formatted_val,
                'effect': 'positive' if float(contrib) >= 0 else 'negative',
            }
        )

    return {
        'score': score,
        'eligible': score >= ELIGIBILITY_THRESHOLD,
        'model': bundle['model_name'],
        'reasons': reasons,
    }
