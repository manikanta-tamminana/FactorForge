# Design, limitations, and AI-use summary

## Design

FactorForge is a local-first modular monolith for testing a deterministic, five-factor long-only equity hypothesis on daily historical bars. The backend validates a user-owned CSV, computes factors only from data available by the signal close, explains decisions, and executes at the next observed open with cash-constrained sizing, proportional costs, a per-trade stop and a portfolio drawdown circuit breaker. Development simulation is isolated from the last 20% of the time-ordered data. The final endpoint permits one recorded attempt per dataset. A React client displays actual API output and exports reproducibility manifests and reports.

## Limits and omissions

No licensed real-market dataset is included, so no genuine-market result is claimed. The synthetic fixture exercises software only. Corporate-action quality, survivorship bias, symbol selection and source rights remain researcher responsibilities. Trend and momentum overlap. Daily OHLC cannot settle intraday order sequencing and stops may gap through. The buy-and-hold comparator is pre-cost. There is no broker, live signal, leverage, shorting, intraday feed, derivatives, ML, PostgreSQL, shared authentication or hosted deployment. Simulation limits are not real-world guarantees. Any settings or code change after viewing final holdout results compromises that test and requires genuinely unseen data.

## AI-use log

- The user supplied the authoritative master prompt and trading challenge statement. AI helped scaffold and implement the architecture, domain calculations, API, UI, tests and documentation.
- An early simulator draft queued a next-open order but valued it on the signal-day close. Review identified the temporal error. The simulator was corrected and a regression test now proves that fills occur after signal dates and signal-day NAV is unchanged.
- Browser testing exposed a CORS origin mismatch and an incorrect accessibility selector. Both were fixed, then the full import-to-results and mobile flows passed in Playwright.
- Type checking found missing Pandas stubs and index typing issues. Pinned stubs and typed index conversion resolved them.
- No real-market prices or performance results were generated. Dependency resolution later succeeded using the authorized network path, and both Python and npm lockfiles are now present.
- Remaining uncertainty is real-market data provenance and performance. The public repository and GitHub Actions are verified. The latest main workflow passed backend, frontend and Gitleaks jobs. Docker Compose and local vulnerability audits have also passed. External deployment remains intentionally unperformed because the API has no authentication or user isolation.
