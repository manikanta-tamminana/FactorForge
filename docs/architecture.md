# Architecture and research protocol

## Design

A Python modular monolith hosts CSV validation, factor computation, decision logic, event-driven simulation, report generation, persistence and a versioned FastAPI transport. The strict TypeScript React client calls the same API used by integration and browser tests. SQLite is the tested, persistent local store. Shared PostgreSQL, background job workers and cloud deployment are not implemented.

Backtest requests are synchronous and bounded. Upload bytes are limited to 10 MB by default and accepted bars to 50,000. The API only accepts a SHA-256 dataset identifier, never a filesystem path. Data files and manifests are stored beneath the configured application-owned data directory.

## Data contract

Each row is one observed daily session and contains `symbol`, ISO `date`, `open`, `high`, `low`, `close`, and `volume`. A dataset has one symbol, unique dates, finite positive OHLC values, nonnegative volume and `low <= min(open, close) <= max(open, close) <= high`. Rows are sorted by session date. Gaps remain absent rather than being filled with invented sessions. Imports require a source description and adjustment basis, then record source, checksum, first and last dates, and row count. Rejected files return an actionable reason. Prices must use one consistent adjustment convention. The system cannot infer missing splits or dividends.

## Five factors and score

All factor values are clipped to `[-1, 1]`, have equal default weight `0.2`, and contribute to a weighted arithmetic score. Missing warmup factor values make the score unavailable. A valid zero-path efficiency window maps to zero.

| Factor | Default calculation and scale |
|---|---|
| Trend | `(20-session SMA - 50-session SMA) / close`, divided by `0.05`, then clipped |
| Momentum | `close / close.shift(20) - 1`, divided by `0.10`, then clipped |
| Volatility | Negative trailing 20-return population standard deviation divided by `0.05`, lower-bounded at `-1` |
| Volume confirmation | `sign(latest return) * clip((volume / 20-session mean volume - 1) / 2, -1, 1)` |
| Directional efficiency | `(close - close.shift(20)) / rolling 20-session sum(abs(close change))`, clipped. A valid zero denominator maps to zero. |

These are research hypotheses. Trend and momentum overlap. The development report removes each factor once and renormalizes the remaining equal weights. It also includes predeclared cost, lookback and weight sensitivity scenarios. Sensitivity is descriptive, performed on development data, and must not be used to select a result after inspecting the final holdout.

## Time split and final test

Dataset rows are divided by date order into 60% training, 20% validation and 20% final test. Development simulation covers only training and validation. It reports training and validation metrics separately with cash reset at each slice. Factor inputs for a validation or final date can include earlier bars for warmup, but never later bars. The final endpoint evaluates the last 20% exactly once per dataset hash and permanently records the attempt, even if the attempt fails. Settings and code must be frozen first. Post-result changes require genuinely unseen data.

## Signal and execution state machine

A score at or above `0.12` may produce `BUY` while flat. A score at or below `-0.08` may produce `SELL` while invested. `STAY OUT` means no new entry while flat and hold while invested. Risk checks override entries and may force an exit. Signals use data through the current close and execute at the next observed open. A last-session order remains unfilled. The single-instrument state machine holds zero or one long position, never shorts and never borrows.

Position quantity is the minimum of cash affordability after commission and a 1% NAV risk budget divided by entry price times the 5% stop distance. Entry and exit charges are configurable proportional commission and slippage. A stop filled after an adverse opening gap uses that open. Otherwise a session low crossing the stop fills at the stop with adverse slippage. A stop takes precedence over that session's close signal. Daily bars cannot establish the exact intraday path. A 1% daily close-to-close NAV target blocks new entries at the next open if already reached. The 20% peak-to-trough NAV circuit breaker blocks entries and liquidates at the next available open. These are simulation controls and cannot guarantee actual loss bounds.

## Metrics and benchmarks

Reports include monthly net profit, closed-trade win rate with `null` when no trades close, final NAV, total profit, peak-to-trough drawdown including starting cash, largest closed-trade loss, fees, estimated slippage, turnover, gross exposure, target success/miss sessions, risk events, and the five ablations. The flat benchmark is zero return. Buy-and-hold starts and ends at the evaluation slice's close prices, assumes full initial-cash exposure and excludes costs, so it is labeled pre-cost. No annualized risk-adjusted metric is claimed.

## Persistence and API

SQLite stores run status, JSON reports and one-shot final-evaluation reservations. Queries are parameterized. OpenAPI is exposed at `/api/v1/openapi.json`. The API supports dataset import/list/detail, strategy metadata, development backtests, one-shot final evaluation, run list/detail and JSON, equity CSV, trade CSV and Markdown exports. There is no order-execution API.

## Threat model

Inputs are untrusted CSV and API JSON. Validate schema, date ordering, numeric values, OHLC relations, body size and bar count. Never accept arbitrary filesystem paths. Avoid returning local paths or exception traces. CORS is limited to the configured local UI origin and standard browser security headers are set. Secrets stay in environment/local secret storage and are excluded from repository files. The application contains no broker credentials or trading capabilities. The local app has no user authentication and should not be exposed to an untrusted network.

## Decisions

See `docs/decisions/`. SQLite is chosen for the local demo and tested persistence. A queue, multi-user authorization, PostgreSQL, ML and broker support are outside this MVP.
