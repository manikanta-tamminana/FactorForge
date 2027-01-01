"""Validated daily-bar input and chronological research splits."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ("symbol", "date", "open", "high", "low", "close", "volume")


class DataValidationError(ValueError):
    """Raised when a user-provided market dataset violates its contract."""


@dataclass(frozen=True)
class DatasetManifest:
    symbol: str
    rows: int
    first_date: str
    last_date: str
    sha256: str
    source: str
    adjustment_basis: str


def validate_bars(frame: pd.DataFrame, *, min_years: float = 0.0) -> pd.DataFrame:
    missing = sorted(set(REQUIRED_COLUMNS) - set(frame.columns))
    if missing:
        raise DataValidationError(f"Missing required columns: {', '.join(missing)}")
    bars = frame.loc[:, list(REQUIRED_COLUMNS)].copy()
    if bars.empty:
        raise DataValidationError("Dataset contains no rows")
    bars["symbol"] = bars["symbol"].astype("string").str.strip().str.upper()
    if bars["symbol"].isna().any() or (bars["symbol"] == "").any():
        raise DataValidationError("Symbol must be present on every row")
    if bars["symbol"].nunique() != 1:
        raise DataValidationError("A dataset must contain exactly one symbol")
    dates = pd.to_datetime(bars["date"], format="%Y-%m-%d", errors="coerce")
    if dates.isna().any():
        raise DataValidationError("Dates must use ISO YYYY-MM-DD format")
    bars["date"] = dates
    for col in ("open", "high", "low", "close", "volume"):
        bars[col] = pd.to_numeric(bars[col], errors="coerce")
    values = bars[["open", "high", "low", "close", "volume"]].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise DataValidationError("Prices and volume must be finite numbers")
    if (bars[["open", "high", "low", "close"]] <= 0).any().any():
        raise DataValidationError("OHLC prices must be positive")
    if (bars["volume"] < 0).any():
        raise DataValidationError("Volume must be nonnegative")
    if (bars["low"] > bars[["open", "close"]].min(axis=1)).any():
        raise DataValidationError("Low must not exceed open or close")
    if (bars["high"] < bars[["open", "close"]].max(axis=1)).any():
        raise DataValidationError("High must not be below open or close")
    if (bars["low"] > bars["high"]).any():
        raise DataValidationError("Low must not exceed high")
    if bars["date"].duplicated().any():
        raise DataValidationError("Duplicate session dates are not allowed")
    bars = bars.sort_values("date", kind="stable").reset_index(drop=True)
    years = (bars["date"].iloc[-1] - bars["date"].iloc[0]).days / 365.2425
    if years < min_years:
        raise DataValidationError(f"Need at least {min_years:g} years of coverage, got {years:.2f}")
    return bars


def parse_csv(content: bytes, *, min_years: float = 0.0) -> tuple[pd.DataFrame, str]:
    digest = sha256(content).hexdigest()
    try:
        frame = pd.read_csv(BytesIO(content))
    except (UnicodeDecodeError, pd.errors.ParserError) as exc:
        raise DataValidationError("CSV could not be parsed") from exc
    return validate_bars(frame, min_years=min_years), digest


def make_manifest(
    bars: pd.DataFrame, digest: str, source: str, adjustment_basis: str
) -> DatasetManifest:
    if not source.strip() or not adjustment_basis.strip():
        raise DataValidationError("Source and adjustment basis are required")
    return DatasetManifest(
        symbol=str(bars["symbol"].iloc[0]),
        rows=len(bars),
        first_date=bars["date"].iloc[0].date().isoformat(),
        last_date=bars["date"].iloc[-1].date().isoformat(),
        sha256=digest,
        source=source.strip(),
        adjustment_basis=adjustment_basis.strip(),
    )


def chronological_split(bars: pd.DataFrame) -> dict[str, tuple[int, int]]:
    n = len(bars)
    train_end, validation_end = int(n * 0.6), int(n * 0.8)
    if train_end < 2 or validation_end <= train_end or validation_end >= n:
        raise DataValidationError("At least five bars are needed for chronological splitting")
    return {
        "train": (0, train_end),
        "validation": (train_end, validation_end),
        "test": (validation_end, n),
    }
