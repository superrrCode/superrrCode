# Verification record — 2027-01-02

## Observed locally

- `make test`: native C and C++ compiled with warnings as errors; Node stripped TypeScript syntax and checked the emitted JavaScript. All 14 unit/integration tests passed, covering approval, denial, rejection, retries, retry budget, durable restart recovery, stale tokens, concurrent leases, repeated execution, native corruption/duplicate detection, prompt injection fixture, mock model HTTP adapter, and API/assets.
- `python3 -m scripts.benchmark`: 200 synthetic cases across eight Python worker threads; 280 execution attempts, 120 done, 40 denied, 40 dead, 1,120 trace events, zero duplicate effects or corrupt events. See benchmark JSON. Simulated time is advanced; elapsed time is not a production SLA.
- `python3 -m scripts.http_smoke`: actual loopback HTTP requests checked assets, approval, leases, execution and native trace verification. This is not a browser UI test.
- `python3 -m scripts.worker_smoke`: launched an actual Python worker process against a separate local HTTP API and temporary database. Six synthetic cases: four done, two denied, four effects, zero duplicate effects or corrupt events; bounded retry and crash recovery observed. See worker-smoke.json.

## Regression follow-up

- Confirmed two missing regression cases: database lock delay could consume a lease before it was granted, and a pending approval could be hidden by 100 newer cases.
- After fixes, `make test` passed 16/16 tests, including both new regressions; `python3 -m scripts.benchmark` again returned 200 cases, 120 effects, zero corrupt records and zero duplicate effects.
- `python3 -m scripts.http_smoke` and `python3 -m scripts.worker_smoke` passed locally (six cases, four effects, zero corrupt or duplicate effects).
- The [initial passing GitHub Actions run](https://github.com/superrrCode/superrrCode/actions/runs/53225019787) for commit `ee2ac9d` passed all three jobs, including TypeScript, Chromium, Go race tests and the Compose worker smoke. That run predates these two regression fixes; see [current branch runs](https://github.com/superrrCode/superrrCode/actions?query=branch%3Arelayproof) for the updated revision.

## Local tooling limitations

- Go source, unit tests and CI configuration exist, but the local environment has no genuine Go compiler. The executable named go is unrelated. CI is configured to compile, run race tests, and execute the same HTTP worker smoke against the Go binary.
- TypeScript emitted JavaScript and syntax checks passed; the local environment lacks the TypeScript compiler. CI is configured to install a pinned TypeScript dependency and run static checking.
- Playwright is available but the local Chromium installation is incomplete. The smoke test now prefers Playwright-managed Chromium or an explicit valid CHROMIUM_PATH. CI is configured to install Chromium and exercise the browser. Browser interactions passed in the initial CI run, but the follow-up local attempt could not launch Chromium.
- Docker/Compose are unavailable locally; service health checks and a Compose end-to-end CI check are included. The initial CI run successfully exercised Compose; verify each newer revision separately.
- Real model providers and real external tools were not exercised. All effects are synthetic; there are no real-user, production, or hosted deployment claims.

## Reproduce

From the repository root: `make test && python3 -m scripts.benchmark && python3 -m scripts.http_smoke && python3 -m scripts.worker_smoke`. See the README and workflow for extra browser, TypeScript, Go and Compose checks.
