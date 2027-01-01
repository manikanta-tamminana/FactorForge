# Pre-publication security and privacy review

Review date: 2027-01-01. The initial review covered the local FactorForge workspace before repository creation. Post-publication checks are recorded below. This is a source and packaging review, not a penetration test or production security certification.

## Findings

| Area | Status | Evidence and action |
|---|---|---|
| Credentials and personal information | No matches found in project source and documentation for the configured cloud-key, GitHub-token, private-key, credential-bearing URL, home-directory path, or email patterns. | `.env` remains local and ignored. It was inspected and matched `.env.example`, which contains only local paths, loopback CORS and upload limits. No personal address, phone number, private development notes, challenge prompt, or source PDF is in the publishable file list. |
| Environment and local data exclusion | Corrected and rechecked. | `.gitignore` excludes `.env` and variants while retaining `.env.example`, app-owned imports, SQLite files and sidecars, caches, build output, test artifacts and generated TypeScript/Vite files. Existing development SQLite and imported CSV artifacts were removed. |
| Docker build context | Hardened. | Root and frontend `.dockerignore` files exclude environment files, databases, imports, development caches and build/test output. The API image now copies only `backend/factorforge`, which excludes fixtures and tests. |
| Dependency vulnerabilities | No known vulnerabilities reported by the configured tools. | `pip-audit` reported no known vulnerabilities and `npm audit` reported zero findings on 2027-01-01. This reflects the databases and lockfiles at scan time. |
| Application exposure | Local-only default. Public hosting is blocked pending security work. | `make demo` binds to loopback and Compose publishes only on `127.0.0.1`. The API has no authentication or user isolation. CORS is not an access-control mechanism. Do not expose this API to an untrusted network. |
| Input and resource controls | Basic bounded CSV intake is present. | Upload bytes are limited, bars are capped, CSV fields and OHLC values are validated, dataset IDs are SHA-256 based, and run-history limits are bounded. There is no distributed rate limiter or authenticated quota system. |
| Git history | Genuine component history reviewed. | Commits were created for implemented components and pushed through feature PRs. The public author is attributed to the intended GitHub account, and local scans found no listed sensitive patterns. |
| Hosted CI secret scan | Passed on main. | GitHub Actions Gitleaks job passed in run 53188465317. |

## Secret and privacy scan procedure

The local source scan covered the workspace while excluding `.git`, `.venv`, dependency directories, tool caches, build outputs, Playwright artifacts and the known synthetic fixture where numeric CSV rows can resemble phone-number patterns. It checked for AWS access-key IDs, GitHub token prefixes, PEM private-key headers, credential-bearing URLs, absolute macOS user paths and email addresses. The configured secret-pattern scan in `make security` also completed with no matches. These pattern scans cannot prove that every possible secret format is absent.

`git check-ignore -v` confirmed the local `.env`, SQLite paths and sidecars, import directory, mypy cache, generated Vite file and TypeScript build metadata are ignored. Only `.env.example` is intentionally retained. The local app database and the generated imported CSV were removed after review.

## Post-publication validation

The public repository is [manikanta-tamminana/FactorForge](https://github.com/manikanta-tamminana/FactorForge). Genuine component commits and merged feature pull requests preserve the development history. GitHub attributes the published commit author to `manikanta-tamminana`; the committed address uses the account-ID-based GitHub noreply format. GitHub's email-list API was unavailable because the token lacks the `user` scope, so the supplied personal address was not used in public commit metadata.

GitHub Actions run [53188465317](https://github.com/manikanta-tamminana/FactorForge/actions/runs/53188465317) passed backend, frontend and Gitleaks jobs. The complete-history local secret scan and the hosted Gitleaks scan reported no findings. Environment files, local databases, imported data, private prompts and source challenge files are excluded from tracked content. This verifies the reviewed repository state and scanner results, but cannot prove that every possible sensitive pattern is absent. The first two feature PRs predated CI and therefore have no Actions checks.

## Required before a public deployment

1. Add authentication and authorization before making the API reachable outside localhost.
2. Decide how private datasets are isolated, encrypted, retained and deleted.
3. Add deployment-specific request quotas and resource limits, CORS origins, TLS and secret management.
4. Choose a persistent storage design and test backups and restore. Current SQLite is designed for one local instance.
5. Rerun dependency and secret scans against the exact deployment commit and keep GitHub Actions enabled.
6. Recheck the public file list and commit history before future releases.

## Residual uncertainty

No automated scanner can certify absence of all sensitive information. The app has not had an external penetration test. Public deployment is not approved by this review. The local-first development setup remains the supported operating mode.
