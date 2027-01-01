# Testing strategy and observed evidence

Backend tests cover data validation and inadequate history, factor bounds and warmup, zero-path efficiency, state transitions, deterministic reruns, next-open timing, future perturbation, adverse gap-through stops, zero-trade behavior, hand-calculated trade costs, and the development/final holdout API protocol. The integration test covers import, metadata, development computation, split metrics, ablation/sensitivity output, run persistence, exports, one-shot final evaluation and rejection of a repeated final attempt. The deterministic 620-session synthetic fixture is software-test input only.

The Playwright suite starts the real local API and Vite server. It tests malformed upload recovery, actual synthetic CSV import, a computed backtest, factor explanation, report and history controls, mobile width, keyboard focus and theme switching. A screenshot from the synthetic workflow is stored with a synthetic-data label. No licensed real-market dataset is available for local full-data validation.

Observed local verification on 2027-01-01 includes 18 backend tests passing with 90.27% statement coverage, strict mypy, Ruff check/format, one Vitest test, TypeScript/Vite production build, and two Playwright tests. The browser tests exercised malformed and valid uploads, a real synthetic backtest, factor inspection, exports, run history, ledger signal filtering, mobile width, keyboard focus, and theme switching. The synthetic workflow screenshot is `docs/screenshots/synthetic-demo.png`.

`make security` completed with no known Python vulnerabilities, zero npm audit findings across production and development dependencies, and no matches for the configured secret patterns. `docker compose config` and `docker compose up --build -d` completed. Container smoke checks returned HTTP 200 for API health, OpenAPI, and the served frontend. A previous containerized synthetic import and development-run flow also completed and persisted a report. The test volume was removed after the smoke run.

Package-index DNS was unavailable in the restricted initial shell, so dependency resolution and online audits were completed with authorized network access. The public repository is [manikanta-tamminana/FactorForge](https://github.com/manikanta-tamminana/FactorForge). GitHub Actions run [53188465317](https://github.com/manikanta-tamminana/FactorForge/actions/runs/53188465317) completed successfully on `main` with backend, frontend, and Gitleaks jobs passing. Backend CI includes lint, formatting, strict typing, pytest coverage and `pip-audit`. Frontend CI includes Vitest, formatting, production build, Playwright and `npm audit`. The secret scan completed without findings. Earlier PRs #1 and #2 were merged before the workflow existed, so they had no CI checks.

```sh
make lint typecheck test frontend-test frontend-format frontend-build e2e
make security
```

The test coverage threshold is 65% for backend code. No real-market performance, external deployment, or independent penetration-test result is claimed.
