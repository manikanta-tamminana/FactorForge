from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from factorforge.domain.backtest import Fill, _metrics, run_backtest
from factorforge.domain.data import DataValidationError, chronological_split, validate_bars
from factorforge.domain.factors import (
    FACTOR_NAMES,
    StrategyConfig,
    compute_factors,
    decide,
    score_factors,
)


def fixture_bars(n: int = 620) -> pd.DataFrame:
    dates = pd.bdate_range("2022-01-03", periods=n)
    close = 100 * np.cumprod(1 + 0.0005 + 0.012 * np.sin(np.arange(n) / 19))
    return pd.DataFrame(
        {
            "symbol": "DEMO",
            "date": dates,
            "open": close * 0.999,
            "high": close * 1.02,
            "low": close * 0.98,
            "close": close,
            "volume": 1000 + (np.arange(n) % 20) * 20,
        }
    )


def test_validates_sorts_and_splits_chronologically() -> None:
    bars = validate_bars(
        fixture_bars().sample(frac=1, random_state=5).reset_index(drop=True), min_years=2
    )
    assert bars.date.is_monotonic_increasing
    splits = chronological_split(bars)
    assert splits["train"][1] == splits["validation"][0]
    assert splits["validation"][1] == splits["test"][0]
    assert bars.iloc[splits["test"][0]].date > bars.iloc[splits["validation"][0]].date


@pytest.mark.parametrize("change", ["duplicate", "bad_ohlc", "negative_volume", "nan"])
def test_rejects_invalid_data(change: str) -> None:
    bars = fixture_bars()
    if change == "duplicate":
        bars.loc[1, "date"] = bars.loc[0, "date"]
    elif change == "bad_ohlc":
        bars.loc[0, "high"] = bars.loc[0, "low"] - 1
    elif change == "negative_volume":
        bars.loc[0, "volume"] = -1
    else:
        bars.loc[0, "close"] = np.nan
    with pytest.raises(DataValidationError):
        validate_bars(bars)


def test_requires_two_year_coverage() -> None:
    with pytest.raises(DataValidationError, match="years"):
        validate_bars(fixture_bars(100), min_years=2)


def test_five_factors_are_bounded_and_have_warmup() -> None:
    bars = validate_bars(fixture_bars())
    factors = compute_factors(bars, StrategyConfig())
    assert tuple(factors.columns) == FACTOR_NAMES
    assert factors.iloc[0].isna().any()
    valid = factors.dropna()
    assert ((valid >= -1) & (valid <= 1)).all().all()


def test_efficiency_zero_path_is_defined() -> None:
    bars = fixture_bars(100)
    bars["close"] = 100.0
    bars["open"] = bars["high"] = bars["low"] = 100.0
    factors = compute_factors(validate_bars(bars), StrategyConfig(short_window=3, long_window=5))
    assert factors["directional_efficiency"].eq(0).all()


def test_score_and_state_machine() -> None:
    row = pd.DataFrame([[0.5, 0.5, 0.5, 0.5, 0.5]], columns=FACTOR_NAMES)
    assert score_factors(row).iloc[0] == pytest.approx(0.5)
    assert score_factors(row, removed="trend").iloc[0] == pytest.approx(0.5)
    assert decide(0.3, False)[0].value == "BUY"
    assert decide(-0.2, True)[0].value == "SELL"
    assert decide(0.3, False, risk_blocked=True)[0].value == "STAY OUT"
    assert decide(0.3, True)[0].value == "STAY OUT"


def test_future_perturbation_does_not_change_prior_factor_values() -> None:
    bars = validate_bars(fixture_bars())
    changed = bars.copy()
    changed.loc[500:, ["open", "high", "low", "close"]] *= 2
    cfg = StrategyConfig()
    a, b = compute_factors(bars, cfg), compute_factors(changed, cfg)
    pd.testing.assert_frame_equal(a.iloc[:500], b.iloc[:500])


def test_backtest_is_deterministic_and_reports_ablation() -> None:
    bars = validate_bars(fixture_bars(), min_years=2)
    cfg = StrategyConfig(
        short_window=5,
        long_window=15,
        momentum_window=5,
        volatility_window=5,
        volume_window=5,
        efficiency_window=5,
        entry_threshold=-0.2,
        exit_threshold=-0.4,
    )
    one = run_backtest(bars, cfg)
    two = run_backtest(bars, cfg)
    assert one == two
    assert set(one["ablation"]) == set(FACTOR_NAMES)
    assert len(one["equity"]) == len(bars)
    assert "largest_drawdown_fraction" in one["metrics"]
    assert all(t["quantity"] > 0 for t in one["trades"])


def test_signal_executes_at_next_open_not_same_close() -> None:
    bars = validate_bars(fixture_bars(), min_years=2)
    cfg = StrategyConfig(
        short_window=3,
        long_window=5,
        momentum_window=3,
        volatility_window=3,
        volume_window=3,
        efficiency_window=3,
        entry_threshold=-0.99,
        exit_threshold=-1,
    )
    result = run_backtest(bars, cfg, initial_cash=100_000, removed_factor="volatility")
    buy_decisions = [d for d in result["decisions"] if d["signal"] == "BUY"]
    buy_fills = [t for t in result["trades"] if t["side"] == "BUY"]
    assert buy_decisions and buy_fills
    assert pd.Timestamp(buy_fills[0]["date"]) > pd.Timestamp(buy_decisions[0]["date"])
    decision_index = bars.index[bars.date.dt.date.astype(str) == buy_decisions[0]["date"]][0]
    assert result["equity"][decision_index]["nav"] == 100_000


def test_gap_through_stop_fills_at_adverse_open() -> None:
    bars = fixture_bars()
    bars.loc[6:, ["open", "high", "low", "close"]] *= 0.90
    bars.loc[6, "low"] = bars.loc[6, "open"] * 0.98
    cfg = StrategyConfig(
        short_window=3,
        long_window=5,
        momentum_window=3,
        volatility_window=3,
        volume_window=3,
        efficiency_window=3,
        entry_threshold=-0.99,
        exit_threshold=-1,
        max_drawdown_fraction=0.9,
    )
    result = run_backtest(bars, cfg, removed_factor="volatility")
    buy = next(fill for fill in result["trades"] if fill["side"] == "BUY")
    stop_sale = next(fill for fill in result["trades"] if fill["reason"].startswith("Stop loss"))
    assert stop_sale["date"] > buy["date"]
    assert stop_sale["price"] < buy["price"] * (1 - cfg.stop_fraction)


def test_zero_trade_metrics_have_explicit_null_win_rate() -> None:
    bars = validate_bars(fixture_bars())
    cfg = StrategyConfig(
        short_window=3,
        long_window=5,
        momentum_window=3,
        volatility_window=3,
        volume_window=3,
        efficiency_window=3,
        entry_threshold=1,
    )
    result = run_backtest(bars, cfg, removed_factor="volatility")
    assert result["metrics"]["closed_trades"] == 0
    assert result["metrics"]["win_rate"] is None


def test_hand_calculated_trade_fees_and_net_profit() -> None:
    dates = pd.to_datetime(["2024-01-02", "2024-01-03"])
    equity = pd.Series([2_000.0, 2_098.0], index=dates)
    fills = [
        Fill("2024-01-02", "BUY", 10, 100.0, 1.0, 2.5, "test entry"),
        Fill("2024-01-03", "SELL", 10, 110.0, 1.0, 2.5, "test exit"),
    ]
    result = _metrics(equity, fills, 2_000.0, 0.01)
    assert result["net_profit"] == 98.0
    assert result["gross_profit_before_costs"] == 105.0
    assert result["total_fees"] == 2.0
    assert result["total_slippage"] == 5.0
    assert result["closed_trades"] == 1
    assert result["win_rate"] == 1.0
