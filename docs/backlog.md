# Phased backlog and completion state

## Phase 1 — contracts and scaffold

- [x] Project architecture, requirements matrix, threat model, data contract and decisions
- [x] Python/npm manifests, lockfiles, README and CI baseline
- [x] Deterministic synthetic software fixture

## Phase 2 — data and temporal protocol

- [x] Validated daily CSV and provenance manifest
- [x] 60/20/20 date split and development-only endpoint
- [x] Persisted one-shot final holdout reservation
- [ ] Lawful real-market dataset and provenance review

## Phase 3 — factors and decisions

- [x] Five bounded interpretable factors and fixed baseline weights
- [x] BUY / SELL / STAY OUT state machine and reason ledger
- [x] Five leave-one-out ablations with renormalized weights

## Phase 4 — simulation and risk

- [x] Next-observed-open execution and final-bar unfilled order handling
- [x] Cash-constrained sizing, commission, slippage, gap stop and drawdown circuit breaker
- [x] Daily target tracking, trade win rate, drawdown and reconciliation tests

## Phase 5 — performance and sensitivity

- [x] Monthly P&L, target outcomes, costs, exposure, risk events and benchmarks
- [x] Development cost, lookback and weight sensitivity scenarios
- [ ] Genuine-market report, frozen settings and one final holdout evaluation

## Phase 6 — API and persistence

- [x] Versioned OpenAPI, CSV import/list/detail, run status/results/history and exports
- [x] SQLite persistence and bounded safe dataset IDs

## Phase 7 — UI and browser verification

- [x] Responsive React dashboard, actual API calculations, factors, results and reports
- [x] Light/dark theme, keyboard focus, reduced motion, loading/error states and run history
- [x] Vitest, production build and real-service Playwright tests
- [x] Synthetic workflow screenshot

## Phase 8 — hardening and documentation

- [x] Locked Python/npm dependencies, Ruff, strict mypy, coverage threshold, CI and Dockerfiles
- [x] Security and dependency audit commands configured
- [x] Docker Compose smoke, successful online audits and final screen review
- [x] README, design/limits/AI summary, demo script, interview questions and changelog
- [x] Pre-publication privacy review, ignore rules and Docker build-context exclusions
- [x] Evaluated free hosting options and recorded SQLite persistence constraints

## Phase 9 — release and publication

- [x] GitHub authentication and API account identity confirmed
- [x] GitHub ID-based noreply author address selected to avoid exposing a personal email
- [x] Create meaningful local commits and feature branches using the account-ID-based GitHub noreply identity
- [x] Review public contents, create/push standalone repository and preserve topic history through merged feature PRs
- [x] Validate Actions and verify remote commit attribution, history and publication links
- [ ] Tag v1.0.0 only after remaining acceptance gates pass
