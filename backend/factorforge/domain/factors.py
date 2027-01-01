"""Five fixed interpretable factors and deterministic decision scoring."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import numpy as np
import pandas as pd

FACTOR_NAMES = ("trend", "momentum", "volatility", "volume_confirmation", "directional_efficiency")
DEFAULT_WEIGHTS = {name: 0.2 for name in FACTOR_NAMES}


class Signal(StrEnum):
    BUY = "BUY"
    SELL = "SELL"
    STAY_OUT = "STAY OUT"


@dataclass(frozen=True)
class StrategyConfig:
    short_window: int = 20
    long_window: int = 50
    momentum_window: int = 20
    volatility_window: int = 20
    volume_window: int = 20
    efficiency_window: int = 20
    entry_threshold: float = 0.12
    exit_threshold: float = -0.08
    risk_fraction: float = 0.01
    stop_fraction: float = 0.05
    daily_target_fraction: float = 0.01
    max_drawdown_fraction: float = 0.20
    commission_rate: float = 0.001
    slippage_rate: float = 0.001

    def __post_init__(self) -> None:
        for name in (
            "short_window",
            "long_window",
            "momentum_window",
            "volatility_window",
            "volume_window",
            "efficiency_window",
        ):
            if getattr(self, name) < 2:
                raise ValueError(f"{name} must be at least 2")
        if self.short_window >= self.long_window:
            raise ValueError("short_window must be lower than long_window")
        for name in (
            "risk_fraction",
            "stop_fraction",
            "daily_target_fraction",
            "max_drawdown_fraction",
        ):
            if not 0 < getattr(self, name) < 1:
                raise ValueError(f"{name} must be between 0 and 1")
        for name in ("commission_rate", "slippage_rate"):
            if not 0 <= getattr(self, name) < 1:
                raise ValueError(f"{name} must be between 0 inclusive and 1")
        if not -1 <= self.entry_threshold <= 1 or not -1 <= self.exit_threshold <= 1:
            raise ValueError("Signal thresholds must be in [-1, 1]")


def compute_factors(bars: pd.DataFrame, cfg: StrategyConfig) -> pd.DataFrame:
    close = bars["close"].astype(float)
    ret = close.pct_change()
    trend = (close.rolling(cfg.short_window).mean() - close.rolling(cfg.long_window).mean()) / close
    momentum = close.pct_change(cfg.momentum_window)
    vol = ret.rolling(cfg.volatility_window).std(ddof=0)
    vol_penalty = (vol / 0.05).clip(upper=1.0)
    volume_mean = bars["volume"].rolling(cfg.volume_window).mean()
    rel_volume = (bars["volume"] / volume_mean - 1).replace([np.inf, -np.inf], np.nan)
    signed_volume = np.sign(ret) * (rel_volume / 2).clip(-1, 1)
    delta = close.diff()
    net = close - close.shift(cfg.efficiency_window)
    path = delta.abs().rolling(cfg.efficiency_window).sum()
    efficiency = net / path.replace(0, np.nan)
    valid_efficiency = net.notna() & path.notna()
    efficiency = efficiency.where(valid_efficiency, np.nan).fillna(0.0).clip(-1, 1)
    result = pd.DataFrame(
        {
            "trend": (trend / 0.05).clip(-1, 1),
            "momentum": (momentum / 0.10).clip(-1, 1),
            "volatility": -vol_penalty,
            "volume_confirmation": signed_volume,
            "directional_efficiency": efficiency,
        },
        index=bars.index,
    )
    result = result.replace([np.inf, -np.inf], np.nan)
    return result


def score_factors(
    factors: pd.DataFrame,
    *,
    removed: str | None = None,
    weights: dict[str, float] | None = None,
) -> pd.Series:
    if removed is not None and removed not in FACTOR_NAMES:
        raise ValueError(f"Unknown factor {removed}")
    names = [name for name in FACTOR_NAMES if name != removed]
    if not names:
        raise ValueError("At least one factor must remain")
    selected_weights = weights or DEFAULT_WEIGHTS
    if set(selected_weights) != set(FACTOR_NAMES) or any(
        not np.isfinite(weight) or weight < 0 for weight in selected_weights.values()
    ):
        raise ValueError("Weights must provide five finite nonnegative factor values")
    total = sum(selected_weights[name] for name in names)
    if total <= 0:
        raise ValueError("Remaining factor weights must have a positive sum")
    normalized = {name: selected_weights[name] / total for name in names}
    return factors[names].mul(pd.Series(normalized)).sum(axis=1, skipna=False)


def decide(
    score: float,
    invested: bool,
    *,
    risk_blocked: bool = False,
    target_reached: bool = False,
    halted: bool = False,
    entry_threshold: float = 0.12,
    exit_threshold: float = -0.08,
) -> tuple[Signal, str]:
    if halted:
        return (
            (Signal.SELL, "Portfolio drawdown circuit breaker")
            if invested
            else (Signal.STAY_OUT, "Portfolio drawdown circuit breaker")
        )
    if risk_blocked:
        return Signal.STAY_OUT, "Risk check blocked new entry"
    if target_reached and not invested:
        return Signal.STAY_OUT, "Daily profit target reached"
    if invested and score <= exit_threshold:
        return Signal.SELL, f"Score {score:.4f} crossed exit threshold {exit_threshold:.4f}"
    if not invested and not target_reached and score >= entry_threshold:
        return Signal.BUY, f"Score {score:.4f} crossed entry threshold {entry_threshold:.4f}"
    return Signal.STAY_OUT, "No qualifying transition; hold if invested"
