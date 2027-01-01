# Requirement-to-test matrix

| Requirement | Implementation | Verification and current evidence |
|---|---|---|
| One product and market, two years daily data | One-symbol Indian listed-equity CSV contract with two-year validation. No real data is bundled. | CSV coverage tests pass. Real-market evaluation is pending a lawful, consistently adjusted dataset. |
| Chronological unseen final period | 60/20/20 date split. Development excludes the final 20%. Final endpoint is one-shot per dataset hash. | API test confirms development evaluated 496 of 620 bars, final evaluated 124 and a repeat returns 409. |
| Exactly five factors, explain and test usefulness | Trend, momentum, volatility penalty, relative volume, directional efficiency. Equal weights, bounded scales, warmup and overlap documented. | Formula tests and five renormalized leave-one-out reports. |
| BUY / SELL / STAY OUT and reasons | Explicit long-only state machine and per-session factor/score/reason ledger | Unit and API ledger tests pass. |
| Entry/exit/sizing, costs, daily target, per-trade and overall loss controls | Next-open fills, cash budget, stop, commissions, slippage, target entry pause and drawdown circuit breaker | Hand-calculated fee/P&L, next-open and adverse gap-stop tests pass. |
| Period performance, win rate, drawdown, target outcomes and benchmark | Monthly P&L, closed-trade win rate, drawdown, target success/miss, cash and pre-cost buy-and-hold | Unit/API report assertions pass. Synthetic figures only. |
| Cost/lookback/weight sensitivity and ablations | Development-only cost multipliers, scaled lookback scenarios, two predeclared weight tilts and five leave-one-out runs | API test confirms scenario counts; no final-test sensitivity sweep. |
| CSV import, persistence, exports and API contract | Bounded validated import, manifest, SQLite run registry and versioned OpenAPI | FastAPI TestClient import-to-report/export integration passes. |
| Responsive and accessible functional UI | React client, real API, light/dark themes, keyboard focus, reduced motion, loading/error states, run history | Vitest and Playwright actual-service tests pass, including mobile overflow. |
| Reproducibility, Docker, CI, security | Python and npm lockfiles, Compose, CI and scanners configured | Local checks and Compose smoke passed. The public main-branch workflow passed backend, frontend and Gitleaks jobs in [run 53188465317](https://github.com/manikanta-tamminana/FactorForge/actions/runs/53188465317). Dependency audits reported zero findings. |
| Docs, demo and AI-use log | README, backlog, architecture/threat model, one-page summary, demo script, interview questions and actual AI log | Documentation reflects observed local checks. Real-market evaluation remains pending lawful data. |
| Public GitHub project and Actions | Standalone [FactorForge repository](https://github.com/manikanta-tamminana/FactorForge) under the verified account | Public repository and main branch verified. Latest Actions run passed all three jobs. README, architecture, setup and synthetic screenshot paths are present on main. |
