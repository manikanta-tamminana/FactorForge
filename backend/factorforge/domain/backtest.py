"""Next-open event-driven long-only paper simulation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from math import floor
from typing import Any

import numpy as np
import pandas as pd

from factorforge.domain.factors import (
    FACTOR_NAMES,
    Signal,
    StrategyConfig,
    compute_factors,
    decide,
    score_factors,
)


@dataclass(frozen=True)
class Fill:
    date: str
    side: str
    quantity: int
    price: float
    fee: float
    slippage_cost: float
    reason: str


@dataclass(frozen=True)
class Decision:
    date: str
    signal: str
    score: float | None
    factors: dict[str, float | None]
    reason: str
    risk_override: bool


def _metrics(
    equity: pd.Series, fills: list[Fill], initial_cash: float, target: float
) -> dict[str, Any]:
    net = float(equity.iloc[-1] - initial_cash) if len(equity) else 0.0
    peaks = equity.cummax().clip(lower=initial_cash)
    drawdown = (equity / peaks - 1.0).replace([np.inf, -np.inf], 0.0)
    closed: list[float] = []
    open_entry: tuple[float, int] | None = None
    for fill in fills:
        if fill.side == "BUY":
            open_entry = (fill.price + fill.fee / fill.quantity, fill.quantity)
        elif open_entry:
            entry_cost, quantity = open_entry
            if quantity == fill.quantity:
                closed.append((fill.price - fill.fee / fill.quantity - entry_cost) * quantity)
                open_entry = None
    wins = sum(x > 0 for x in closed)
    monthly_profit: dict[str, float] = {}
    previous_nav = initial_cash
    month_index = pd.DatetimeIndex(equity.index).to_period("M")
    for key, group in equity.groupby(month_index):
        monthly_profit[str(key)] = round(float(group.iloc[-1] - previous_nav), 2)
        previous_nav = float(group.iloc[-1])
    total_fees = sum(f.fee for f in fills)
    total_slippage = sum(f.slippage_cost for f in fills)
    return {
        "initial_cash": initial_cash,
        "final_nav": round(float(equity.iloc[-1]), 2) if len(equity) else initial_cash,
        "net_profit": round(net, 2),
        "net_return_fraction": round(net / initial_cash, 6),
        "gross_profit_before_costs": round(net + total_fees + total_slippage, 2),
        "largest_drawdown_fraction": round(float(-drawdown.min()), 6),
        "closed_trades": len(closed),
        "win_rate": round(wins / len(closed), 6) if closed else None,
        "largest_closed_trade_loss": round(min(closed, default=0.0), 2),
        "total_fees": round(total_fees, 2),
        "total_slippage": round(total_slippage, 2),
        "turnover": round(sum(f.price * f.quantity for f in fills), 2),
        "monthly_profit": monthly_profit,
        "daily_target_fraction": target,
        "target_met_months": sum(v >= initial_cash * target for v in monthly_profit.values()),
        "risk_adjusted_note": "No annualized risk-adjusted metric is reported in this MVP.",
        "benchmark_flat_profit": 0.0,
    }


def run_backtest(
    bars: pd.DataFrame,
    cfg: StrategyConfig | None = None,
    *,
    initial_cash: float = 100_000.0,
    removed_factor: str | None = None,
    start_index: int = 0,
    end_index: int | None = None,
    weights: dict[str, float] | None = None,
    include_ablation: bool = True,
    include_sensitivity: bool = False,
) -> dict[str, Any]:
    cfg = cfg or StrategyConfig()
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")
    end_index = len(bars) if end_index is None else end_index
    if start_index < 0 or end_index > len(bars) or start_index >= end_index:
        raise ValueError("Evaluation range is invalid")
    factors = compute_factors(bars, cfg)
    scores = score_factors(factors, removed=removed_factor, weights=weights)
    cash, qty, stop_price = float(initial_cash), 0, 0.0
    peak_nav, halted = initial_cash, False
    day_start_nav, day = initial_cash, None
    fills: list[Fill] = []
    ledger: list[Decision] = []
    equity_values: list[float] = []
    exposure_values: list[float] = []
    risk_events: list[dict[str, str | float]] = []
    pending: tuple[str, str] | None = None
    for i in range(start_index, end_index):
        row = bars.iloc[i]
        today = row["date"]
        date_str = today.date().isoformat()
        open_price = float(row["open"])
        if day != today.date():
            day_start_nav = equity_values[-1] if equity_values else initial_cash
            day = today.date()
        nav_at_open = cash + qty * open_price
        peak_nav = max(peak_nav, nav_at_open)
        if not halted and nav_at_open <= peak_nav * (1 - cfg.max_drawdown_fraction):
            halted = True
            risk_events.append(
                {
                    "date": date_str,
                    "type": "maximum_drawdown",
                    "drawdown_fraction": round(1 - nav_at_open / peak_nav, 6),
                }
            )
        target_reached = nav_at_open >= day_start_nav * (1 + cfg.daily_target_fraction)

        # Execute only orders created from the prior session close.
        order_reason = ""
        if pending is not None:
            side, order_reason = pending
            if side == "BUY" and not halted and not target_reached and qty == 0:
                px = open_price * (1 + cfg.slippage_rate)
                quantity = min(
                    floor(cash / (px * (1 + cfg.commission_rate))),
                    floor(nav_at_open * cfg.risk_fraction / (px * cfg.stop_fraction)),
                )
                if quantity > 0:
                    fee = px * quantity * cfg.commission_rate
                    cash -= px * quantity + fee
                    qty, stop_price = quantity, px * (1 - cfg.stop_fraction)
                    fills.append(Fill(date_str, "BUY", qty, px, fee, px - open_price, order_reason))
            elif side == "SELL" and qty > 0:
                px = open_price * (1 - cfg.slippage_rate)
                fee = px * qty * cfg.commission_rate
                cash += px * qty - fee
                fills.append(Fill(date_str, "SELL", qty, px, fee, open_price - px, order_reason))
                qty, stop_price = 0, 0.0
            pending = None

        stop_triggered = False
        if halted and qty > 0:
            px = open_price * (1 - cfg.slippage_rate)
            fee = px * qty * cfg.commission_rate
            cash += px * qty - fee
            fills.append(
                Fill(
                    date_str,
                    "SELL",
                    qty,
                    px,
                    fee,
                    open_price - px,
                    "Portfolio drawdown circuit breaker; liquidated at open",
                )
            )
            qty, stop_price, stop_triggered = 0, 0.0, True
        # Gap-through stops fill at the worse open. Otherwise use the stop threshold.
        if qty and (open_price <= stop_price or float(row["low"]) <= stop_price):
            raw = min(open_price, stop_price)
            px = raw * (1 - cfg.slippage_rate)
            fee = px * qty * cfg.commission_rate
            cash += px * qty - fee
            fills.append(
                Fill(
                    date_str,
                    "SELL",
                    qty,
                    px,
                    fee,
                    raw - px,
                    "Stop loss, gap-through filled at open when worse",
                )
            )
            qty, stop_price, stop_triggered = 0, 0.0, True
            risk_events.append(
                {
                    "date": date_str,
                    "type": "stop_loss",
                    "drawdown_fraction": round(max(0.0, 1 - (cash / peak_nav)), 6),
                }
            )

        fvals = {
            name: (float(factors.iloc[i][name]) if pd.notna(factors.iloc[i][name]) else None)
            for name in FACTOR_NAMES
        }
        score = float(scores.iloc[i]) if pd.notna(scores.iloc[i]) else None
        reason = "Factor warm-up; no decision"
        signal = Signal.STAY_OUT
        override = halted
        if stop_triggered:
            signal, reason, override = (
                Signal.SELL,
                "Protective stop triggered; stop takes precedence",
                True,
            )
        elif score is not None:
            signal, reason = decide(
                score,
                qty > 0,
                target_reached=target_reached and qty == 0,
                halted=halted,
                entry_threshold=cfg.entry_threshold,
                exit_threshold=cfg.exit_threshold,
            )
            if i == len(bars) - 1 and signal in (Signal.BUY, Signal.SELL):
                reason += "; final-bar order remains unfilled"
            elif i < len(bars) - 1 and signal == Signal.BUY:
                pending = ("BUY", reason)
            elif i < len(bars) - 1 and signal == Signal.SELL and qty > 0:
                pending = ("SELL", reason)
        ledger.append(Decision(date_str, signal.value, score, fvals, reason, override))
        closing_nav = cash + qty * float(row["close"])
        peak_nav = max(peak_nav, closing_nav)
        closing_drawdown = 1 - closing_nav / peak_nav
        if not halted and closing_drawdown >= cfg.max_drawdown_fraction:
            halted = True
            risk_events.append(
                {
                    "date": date_str,
                    "type": "maximum_drawdown",
                    "drawdown_fraction": round(closing_drawdown, 6),
                }
            )
            if qty > 0 and i < end_index - 1:
                pending = ("SELL", "Portfolio drawdown circuit breaker; exit at next observed open")
        exposure_values.append(qty * float(row["close"]) / closing_nav if closing_nav else 0.0)
        equity_values.append(closing_nav)

    index = pd.DatetimeIndex(bars.iloc[start_index:end_index]["date"])
    equity = pd.Series(equity_values, index=index, dtype=float)
    metrics = _metrics(equity, fills, initial_cash, cfg.daily_target_fraction)
    metrics["daily_target_success_sessions"] = int(
        sum(
            (equity.iloc[i] - (initial_cash if i == 0 else equity.iloc[i - 1]))
            / (initial_cash if i == 0 else equity.iloc[i - 1])
            >= cfg.daily_target_fraction
            for i in range(len(equity))
        )
    )
    metrics["daily_target_missed_sessions"] = len(equity) - metrics["daily_target_success_sessions"]
    metrics["maximum_gross_exposure_fraction"] = round(max(exposure_values, default=0.0), 6)
    metrics["buy_and_hold_profit_pre_cost"] = round(
        float(
            (bars["close"].iloc[end_index - 1] / bars["close"].iloc[start_index] - 1) * initial_cash
        ),
        2,
    )
    ablations: dict[str, dict[str, float]] = {}
    if removed_factor is None and include_ablation:
        for name in FACTOR_NAMES:
            abr = run_backtest(
                bars,
                cfg,
                initial_cash=initial_cash,
                removed_factor=name,
                start_index=start_index,
                end_index=end_index,
                weights=weights,
                include_ablation=False,
            )
            ablations[name] = {
                "net_profit": float(abr["metrics"]["net_profit"]),
                "largest_drawdown_fraction": float(abr["metrics"]["largest_drawdown_fraction"]),
            }
    sensitivity: list[dict[str, float | str]] = []
    if include_sensitivity:
        for multiplier in (0.0, 0.5, 1.0, 2.0):
            scenario = replace(
                cfg,
                commission_rate=min(cfg.commission_rate * multiplier, 0.099),
                slippage_rate=min(cfg.slippage_rate * multiplier, 0.099),
            )
            result = run_backtest(
                bars,
                scenario,
                initial_cash=initial_cash,
                removed_factor=removed_factor,
                start_index=start_index,
                end_index=end_index,
                weights=weights,
                include_ablation=False,
            )
            sensitivity.append(
                {
                    "cost_multiplier": multiplier,
                    "net_profit": float(result["metrics"]["net_profit"]),
                    "largest_drawdown_fraction": float(
                        result["metrics"]["largest_drawdown_fraction"]
                    ),
                }
            )
    lookback_sensitivity: list[dict[str, float]] = []
    weight_sensitivity: list[dict[str, Any]] = []
    if include_sensitivity:
        for multiplier in (0.5, 1.0, 2.0):
            short_window = max(2, int(round(cfg.short_window * multiplier)))
            scenario = replace(
                cfg,
                short_window=short_window,
                long_window=max(short_window + 1, int(round(cfg.long_window * multiplier))),
                momentum_window=max(2, int(round(cfg.momentum_window * multiplier))),
                volatility_window=max(2, int(round(cfg.volatility_window * multiplier))),
                volume_window=max(2, int(round(cfg.volume_window * multiplier))),
                efficiency_window=max(2, int(round(cfg.efficiency_window * multiplier))),
            )
            result = run_backtest(
                bars,
                scenario,
                initial_cash=initial_cash,
                removed_factor=removed_factor,
                start_index=start_index,
                end_index=end_index,
                weights=weights,
                include_ablation=False,
            )
            lookback_sensitivity.append(
                {
                    "lookback_multiplier": multiplier,
                    "net_profit": float(result["metrics"]["net_profit"]),
                    "largest_drawdown_fraction": float(
                        result["metrics"]["largest_drawdown_fraction"]
                    ),
                }
            )
        weight_scenarios = {
            "trend_momentum_tilt": {
                "trend": 0.3,
                "momentum": 0.3,
                "volatility": 0.1333333333,
                "volume_confirmation": 0.1333333333,
                "directional_efficiency": 0.1333333334,
            },
            "participation_efficiency_tilt": {
                "trend": 0.1333333333,
                "momentum": 0.1333333333,
                "volatility": 0.1333333334,
                "volume_confirmation": 0.3,
                "directional_efficiency": 0.3,
            },
        }
        for name, scenario_weights in weight_scenarios.items():
            result = run_backtest(
                bars,
                cfg,
                initial_cash=initial_cash,
                removed_factor=removed_factor,
                start_index=start_index,
                end_index=end_index,
                weights=scenario_weights,
                include_ablation=False,
            )
            weight_sensitivity.append(
                {
                    "scenario": name,
                    "weights": scenario_weights,
                    "net_profit": float(result["metrics"]["net_profit"]),
                    "largest_drawdown_fraction": float(
                        result["metrics"]["largest_drawdown_fraction"]
                    ),
                }
            )
    manifest = {
        "strategy": asdict(cfg),
        "weights": weights or {name: 0.2 for name in FACTOR_NAMES},
        "initial_cash": initial_cash,
        "removed_factor": removed_factor,
        "source_bars": len(bars),
        "evaluated_bars": end_index - start_index,
        "first_date": index[0].date().isoformat(),
        "last_date": index[-1].date().isoformat(),
        "execution": "signal at close, order at next observed open; last-bar order unfilled",
    }
    return {
        "metrics": metrics,
        "risk_events": risk_events,
        "equity": [
            {"date": d.date().isoformat(), "nav": round(float(v), 2)}
            for d, v in zip(index, equity.to_numpy(), strict=True)
        ],
        "decisions": [asdict(d) for d in ledger],
        "trades": [asdict(f) for f in fills],
        "ablation": ablations,
        "cost_sensitivity": sensitivity,
        "lookback_sensitivity": lookback_sensitivity,
        "weight_sensitivity": weight_sensitivity,
        "manifest": manifest,
    }
