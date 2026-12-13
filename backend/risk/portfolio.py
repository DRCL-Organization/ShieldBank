from dataclasses import dataclass

TRADING_DAYS_PER_YEAR = 252


@dataclass(frozen=True)
class AssetParams:
    annual_return: float
    annual_volatility: float


ACCOUNT_RISK_PARAMS: dict[str, AssetParams] = {
    'current': AssetParams(annual_return=0.0, annual_volatility=0.0),
    'savings': AssetParams(annual_return=0.03, annual_volatility=0.01),
    'investment': AssetParams(annual_return=0.07, annual_volatility=0.18),
}


def get_asset_params(kind: str) -> AssetParams:
    if kind not in ACCOUNT_RISK_PARAMS:
        raise ValueError(f'Tip de cont necunoscut: {kind}')
    return ACCOUNT_RISK_PARAMS[kind]


def normalize_portfolio(portfolio: dict[str, float]) -> dict[str, float]:
    normalized: dict[str, float] = {}
    for kind, amount in portfolio.items():
        get_asset_params(kind)
        value = float(amount)
        if value < 0:
            raise ValueError(f'Soldul nu poate fi negativ pentru contul {kind}')
        if value > 0:
            normalized[kind] = normalized.get(kind, 0.0) + value
    return normalized
