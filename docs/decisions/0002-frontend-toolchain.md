# Decision 0002: React and Vite toolchain

Status: accepted for MVP.

The frontend uses React 19.3.1, TypeScript 5.9.3, Vite 8.4.6, Vitest 5.1.2, React Testing Library and Playwright. The version choice was checked against the official [React version page](https://react.dev/versions) and [Vite compatibility guide](https://vite.dev/guide/). Vite requires Node 20.19+ or 22.12+, so the project documents Node 22.12+ and CI uses Node 22. Versions are pinned in `frontend/package.json` and `frontend/package-lock.json`.

Vite provides a small local dev server and production build, Vitest shares the Vite transform pipeline for component tests, and Playwright exercises the real API/UI flow. The UI uses custom CSS rather than introducing a component framework dependency.
