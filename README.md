# FactorForge

FactorForge is a local-first research tool for testing an interpretable five-factor, long-only Indian-equity strategy on historical daily bars. It creates a paper simulation and a reasoned decision ledger. It never connects to a broker or submits orders. Historical results are not investment advice and do not predict future performance.

> Status: portfolio MVP. No verified historical-market result is included. The checked-in deterministic fixture is synthetic software-test input and must not be interpreted as market performance.

## Architecture

```mermaid
flowchart LR
  CSV[User-provided daily CSV] --> Validate[Schema and OHLCV validation]
  Validate --> Engine[Five-factor decision engine]
  Engine --> Sim[Next-open event-driven simulator]
  Sim --> Store[(SQLite local run store)]
  Store --> API[FastAPI versioned API]
  API --> UI[React + TypeScript research studio]
  API --> Export[JSON / CSV / Markdown reports]
```

This is a modular monolith. Domain calculations are separate from HTTP transport, and SQLite provides persistent local run history without requiring a database service. PostgreSQL is not implemented in this MVP.

## Quickstart

Requirements are Python 3.12 or 3.13, Node.js 22.12+ and npm. Docker Compose is optional.

```sh
make setup
make demo
```

Open <http://127.0.0.1:5173>. The backend runs at <http://127.0.0.1:8000>. In the data workspace, select `backend/tests/fixtures/demo_synthetic.csv`, set source to `Deterministic synthetic software fixture`, and adjustment basis to `Synthetic, unadjusted`. Validate, then run a development simulation. The fixture spans more than two calendar years to exercise the full import contract. All results from it are synthetic software demonstrations.

`make setup` creates a local `.env` from `.env.example` if one is absent. The example contains only local paths, loopback CORS and upload limits. `FACTORFORGE_DATABASE_PATH` selects the SQLite file, `FACTORFORGE_DATA_DIR` the application-owned import directory, `FACTORFORGE_CORS_ORIGINS` the UI origin, `FACTORFORGE_MAX_BARS` the row limit, and `FACTORFORGE_MAX_UPLOAD_BYTES` the upload limit. The API reads `.env` locally. Docker Compose sets its own container paths and limits.

To start the clean containerized app, run `docker compose up --build`. Data persists in the local `factorforge_data` volume. Stop with Ctrl+C or `docker compose down`.

## Data and research protocol

Import one symbol as CSV with `symbol,date,open,high,low,close,volume`. Dates use ISO `YYYY-MM-DD` and rows represent observed market sessions. FactorForge rejects duplicates, non-finite or nonpositive OHLC values, negative volume, invalid OHLC bounds and insufficient coverage. It does not adjust prices or infer corporate actions. Provide lawful, consistently adjusted bars and record their source and adjustment basis. Raw imports stay in an ignored local directory.

A dataset must cover at least two years. Sessions are partitioned chronologically into 60% training, 20% validation and a final 20% holdout. Development runs simulate only the first 80%, and report training and validation metrics separately. The final endpoint uses the untouched final 20% and permanently records its first attempt for that dataset. Freeze code and strategy settings before the final evaluation. If you alter code or tune based on final results, the result is compromised and requires genuinely unseen data.

The simulator computes a signal through the current close and executes no earlier than the next observed open. Final-session orders stay unfilled. Stop gaps fill at the adverse open. Daily-bar intraday ordering remains unknowable. The strategy is long-only, cash-constrained and unlevered. Commission, slippage, a per-trade stop, a daily entry pause and an overall drawdown circuit breaker are simulated controls, not guarantees of real-world loss limits.

The five equal-weight factor hypotheses are trend, momentum, volatility penalty, relative-volume confirmation and directional efficiency. Development reports include five leave-one-factor-out comparisons, cost sweeps and predeclared lookback and weight sensitivity scenarios. These are descriptive experiments, not proof of predictive value. Trend and momentum overlap is a known limitation.

## API and reports

OpenAPI is at <http://127.0.0.1:8000/api/v1/openapi.json>, with interactive docs at <http://127.0.0.1:8000/docs>. Versioned endpoints validate and list imports, show strategy details, start development runs or one-shot final evaluation, retrieve reports, list persisted run history, and export equity CSV, trade CSV, JSON, and Markdown. There is no trading execution endpoint.

## Interface

The Research Studio includes dataset validation, factor descriptions, strategy controls, development/final split labels, equity and risk summaries, a searchable and signal-filterable decision ledger with factor explanations, paged history, ablation and sensitivity panels, downloadable reports, local run history, light/dark themes, keyboard focus, reduced-motion behavior, and responsive layouts.

![FactorForge synthetic software-demo screenshot](docs/screenshots/synthetic-demo.png)

The screenshot is from the deterministic synthetic fixture. It is not a historical-market result.

## Development and verification

```sh
make setup
make lint
make typecheck
make test
make frontend-test
make frontend-build
make e2e
make security
```

The browser suite starts the real API and frontend. Its synthetic workflow checks a failed import, recovery, actual simulation, factor explanation, exports, mobile overflow and keyboard behavior. See [testing notes](docs/testing.md) and the [requirements matrix](docs/requirements-matrix.md).

## Limitations and responsible use

- No licensed real-market dataset is bundled, and no genuine-market backtest result is claimed.
- Corporate-action adjustment, survivorship bias, universe selection and data rights remain researcher responsibilities.
- The MVP covers one instrument per import and daily OHLCV only. It excludes options, futures, forex, shorting, leverage, intraday feeds, ML and brokerage integration.
- A daily stop can gap through its level. Simulation limits cannot guarantee real-world maximum losses.
- This is research software, not a recommendation service or regulated product.

## Project guidance

Read [architecture and threat model](docs/architecture.md), [deployment notes](docs/deployment.md), [pre-publication security review](docs/pre-publication-security-audit.md), [design and AI-use summary](docs/design-limitations-ai-use.md), [three-minute demo](docs/demo-script.md), [interview prep](docs/interview-prep.md), [contributing](CONTRIBUTING.md) and [security policy](SECURITY.md).

## License and attribution

Code is licensed under MIT. No market dataset or challenge PDF is included. No challenge submission, award, or event-time completion is claimed.
