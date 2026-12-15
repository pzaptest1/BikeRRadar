# Phase 1B verification — 15 December 2026

Verified in the current macOS workspace:
- `make test`: C++17 build with warnings as errors, 24 engine assertions, and 24 Python unittest tests passed (Python 3.14.7).
- `docker compose build`: image built successfully using `python:3.12-slim-trixie`; its embedded C++ and Python test suites passed.
- `docker compose run --rm lab make test`: 24 engine assertions and 24 Python tests passed in the Docker lab (Python 3.12).
- `make benchmark`: 201-frame `multiple` scenario, 25 repeats; p50/p90/p95 host CLI replay wall time was 13.423/24.086/25.686 ms. Full details and caveats are in `performance-baseline.md`.
- The Docker Compose port remains loopback-bound as configured in `compose.yaml`.

Expected HTTP error response objects are explicitly closed in tests; the focused native HTTP suite passes without `ResourceWarning`s.

Not verified in this baseline:
- JavaScript syntax: `node --check web/app.js` could not run because Node.js is not installed in this environment.
- The GitHub Actions matrix (configured for Python 3.12 and 3.14) has not been dispatched from this workspace; CMake and full browser-rendered UI interaction/layout also remain unverified.
- Any real radar characteristics, physical system, RF/lighting regulatory compliance, weather resistance, battery endurance, or Wahoo compatibility.
