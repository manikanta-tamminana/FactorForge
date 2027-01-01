from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from factorforge.domain.factors import StrategyConfig


class StrategyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    short_window: int = Field(default=20, ge=2, le=120)
    long_window: int = Field(default=50, ge=3, le=300)
    momentum_window: int = Field(default=20, ge=2, le=120)
    volatility_window: int = Field(default=20, ge=2, le=120)
    volume_window: int = Field(default=20, ge=2, le=120)
    efficiency_window: int = Field(default=20, ge=2, le=120)
    entry_threshold: float = Field(default=0.12, ge=-1, le=1)
    exit_threshold: float = Field(default=-0.08, ge=-1, le=1)
    risk_fraction: float = Field(default=0.01, gt=0, lt=0.25)
    stop_fraction: float = Field(default=0.05, gt=0, lt=0.5)
    daily_target_fraction: float = Field(default=0.01, gt=0, lt=0.25)
    max_drawdown_fraction: float = Field(default=0.20, gt=0, lt=0.8)
    commission_rate: float = Field(default=0.001, ge=0, lt=0.1)
    slippage_rate: float = Field(default=0.001, ge=0, lt=0.1)

    def to_config(self) -> StrategyConfig:
        return StrategyConfig(**self.model_dump())


class BacktestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dataset_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    initial_cash: float = Field(default=100_000, gt=0, le=100_000_000)
    strategy: StrategyRequest = Field(default_factory=StrategyRequest)
