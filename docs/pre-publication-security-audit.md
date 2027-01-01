# Pre-publication security and privacy review

Review date: 2027-01-01. Scope was the current local FactorForge workspace before any GitHub repository exists. This is a source and packaging review, not a penetration test or production security certification.

## Findings

| Area | Status | Evidence and action |
|---|---|---|
| Credentials and personal information | No matches found in project source and documentation for the configured cloud-key, GitHub-token, private-key, credential-bearing URL, home-directory path, or email patterns. | `.env` remains local and ignored. It was inspected and matched `.env.example`, which contains only local paths, loopback CORS and upload limits. No personal address, phone number, private development notes, challenge prompt, or source PDF is in the publishable file list. |
| Environment and local data exclusion | Corrected and rechecked. | `.gitignore` excludes `.env` and variants while retaining `.env.example`, app-owned imports, SQLite files and sidecars, caches, build output, test artifacts and generated TypeScript/Vite files. Existing development SQLite and imported CSV artifacts were removed. |
| Docker build context | Hardened. | Root and frontend `.dockerignore` files exclude environment files, databases, imports, development caches and build/test output. The API image now copies only `backend/factorforge`, which excludes fixtures and tests. |
| Dependency vulnerabilities | No known vulnerabilities reported by the configured tools. | `pip-audit` reported no known vulnerabilities and `npm audit` reported zero findings on 2027-01-01. This reflects the databases and lockfiles at scan time. |
| Application exposure | Local-only default. Public hosting is blocked pending security work. | `make demo` binds to loopback and Compose publishes only on `127.0.0.1`. The API has no authentication or user isolation. CORS is not an access-control mechanism. Do not expose this API to an untrusted network. |
| Input and resource controls | Basic bounded CSV intake is present. | Upload bytes are limited, bars are capped, CSV fields and OHLC values are validated, dataset IDs are SHA-256 based, and run-history limits are bounded. There is no distributed rate limiter or authenticated quota system. |
| Git history | No historical content to scan. | The repository has no commits yet. No history was fabricated. A full history scan is required after genuine commits are created and before pushing. |
| Hosted CI secret scan | Configured but not run. | GitHub Actions includes Gitleaks. Authentication and remote publication are blocked, so no Actions result is claimed. |

## Secret and privacy scan procedure

The local source scan covered the workspace while excluding `.git`, `.venv`, dependency directories, tool caches, build outputs, Playwright artifacts and the known synthetic fixture where numeric CSV rows can resemble phone-number patterns. It checked for AWS access-key IDs, GitHub token prefixes, PEM private-key headers, credential-bearing URLs, absolute macOS user paths and email addresses. The configured secret-pattern scan in `make security` also completed with no matches. These pattern scans cannot prove that every possible secret format is absent.

`git check-ignore -v` confirmed the local `.env`, SQLite paths and sidecars, import directory, mypy cache, generated Vite file and TypeScript build metadata are ignored. Only `.env.example` is intentionally retained. The local app database and the generated imported CSV were removed after review.

## Required before a public deployment

1. Add authentication and authorization before making the API reachable outside localhost.
2. Decide how private datasets are isolated, encrypted, retained and deleted.
3. Add deployment-specific request quotas and resource limits, CORS origins, TLS and secret management.
4. Choose a persistent storage design and test backups and restore. Current SQLite is designed for one local instance.
5. Rerun dependency and secret scans against the exact staged commit and complete GitHub Actions.
6. Recheck the public file list and commit history before the first push.

## Residual uncertainty

No automated scanner can certify absence of all sensitive information. Gitleaks has not run in GitHub Actions, and the app has not had an external penetration test. Public deployment is not approved by this review. The local-first development setup remains the supported operating mode.
