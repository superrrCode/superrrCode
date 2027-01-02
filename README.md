# RelayProof
**Durable, approval-gated execution for AI-proposed operations.**

Agent demos are easy to build; side effects are hard to make safe. RelayProof is an original sandbox prototype of a control plane for AI-assisted support operations. It separates proposal generation from deterministic authorization, durable execution, and audit verification. The included simulated store-credit and ticket tools never touch real accounts or payment systems.

## Quick start (Linux)

Requirements: Python 3.12, Node 24+, a C compiler, a C++17 compiler and Make. This local demo binds only to loopback, and requires no model account or API key.
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
make test
make serve
# Open http://127.0.0.1:8000 (API docs: /docs)
```

In the browser choose a preset, submit a request, approve if required, and use **Process one job**. The console shows up to 100 cases, with the oldest pending approvals first so they are not displaced by newer completed or denied cases. The **Verify** button runs the C++ trace inspector. To exercise parallel background processing, open a second terminal and run `make worker`.

### Demonstration script
1. **Approval:** ask for store credit 300 cents. The worker cannot lease it until you approve; approving queues a simulated effect.
2. **Retry:** escalate an issue with a transient error. The first attempt fails; after one second, retry succeeds.
3. **Crash:** the effect commits, but acknowledgment is intentionally skipped. Wait ten seconds and process another job to reconcile the expired lease. The effect count does not increase twice.
4. **Policy denial:** try the transfer preset. It is denied without reaching the worker.
5. **Trace:** verify and export events. Compare the checks before and after editing an exported line with `build/trace-inspect trace.tsv`. CRC catches accidental modifications, not an adversary who recomputes it.

### Optional Go worker and containers
With an actual Go 1.22+ toolchain:
```bash
cd worker
go test -race ./...
go run . -workers 4
```
Alternatively the included `compose.yaml` and Dockerfiles describe running the API and Go worker as two services: `docker compose up --build`. The original local environment lacked these tools, but the [initial passing GitHub Actions run](https://github.com/superrrCode/superrrCode/actions/runs/53225019787) verified Go compilation, race tests, and the Compose worker smoke test. Check the latest run for the current revision. The Python worker is a functional fallback using the same HTTP endpoints. An automated end-to-end worker smoke test covers approval, denial, retry, crash recovery and duplicate-effect checks. The same test is configured for the compiled Go worker and Compose services in CI.

### Optional LLM adapter
Default planner is deterministic and reproducible, not an LLM. The API also supports `planner: "model"` for an operator-configured, trusted OpenAI-compatible **chat completions** endpoint (e.g. a local model). Set `RELAY_MODEL_URL`, `RELAY_MODEL`, and optionally `RELAY_MODEL_KEY` before starting the server. Do not send sensitive information to third-party endpoints. Example:
```bash
curl -X POST http://127.0.0.1:8000/api/cases -H 'Content-Type: application/json' \
  -d '{"description":"Escalate a delayed shipment","scenario":"normal","planner":"model"}'
```
The adapter sends policy passages ranked by lexical overlap and parses a JSON proposal. The server independently enforces allowed actions and amounts. The adapter has a mock HTTP integration test; no real model endpoint was exercised. It is not embedding-based RAG and has not been evaluated for model quality.

## System design

```mermaid
flowchart TD
    UI[TypeScript review console] --> API[Python / FastAPI]
    API --> P[Proposal planner + lexical policy retrieval]
    P --> G[Deterministic action policy]
    G -->|credit under cap| H[Human approval]
    G -->|escalation| Q[(SQLite durable queue)]
    G -->|unlisted or over cap| D[Denied]
    H -->|approved| Q
    H -->|rejected| D
    W[Go worker source / Python reference worker] -->|HTTP lease and execute| API
    Q --> L[Transactional effect ledger]
    L --> E[Event history]
    E --> C[C CRC-32 codec]
    C --> CPP[C++ streaming trace inspector]
    CPP --> UI
```

| Technology | Actual responsibility |
|---|---|
| Python / FastAPI / Pydantic | Proposal adapter, policy checks, HTTP API, persistence and reference worker |
| TypeScript / HTML / CSS | Review console, typed API contracts and trace controls |
| SQL / SQLite WAL | Lease transaction, unique per-case effect, workflow state and durable trace |
| C | Native IEEE CRC-32 library invoked with Python ctypes |
| C++17 | Streaming trace inspector: sequence checks, CRC and duplicate effect detection |
| Go | Concurrent HTTP worker implementation with race tests and HTTP smoke test in CI |
| Node.js | TypeScript syntax stripping, browser asset build and JS syntax check |
| Docker / Compose / GitHub Actions | Container configuration and end-to-end Compose verification in CI |

## Why these design choices
- **Proposal is not permission.** The model can propose anything, but independent policy bounds its simulated actions.
- **Leases instead of an in-memory queue.** Pending jobs survive a server restart. A token validates the current lease; expired leases are recovered. A new lease starts after the database write lock is acquired, not while a worker is waiting.
- **Idempotency via database constraint.** One effect per case ID. The effect and audit event commit in one transaction. A crash between effect and acknowledgment is reconciled without a second effect.
- **Bounded retries.** The worker retries only simulated failures with backoff and transitions exhausted work to dead.
- **Native trace checks.** C supplies deterministic checksum computation and C++ checks the stream without loading all event rows at once (effect IDs are retained to detect repeats).
- **Offline reproducibility.** No model key or real customer records are needed to reproduce the synthetic failure tests.

## Verification and evidence
```bash
make test
python3 -m scripts.benchmark
python3 -m scripts.http_smoke
python3 -m scripts.worker_smoke
# With Playwright-managed Chromium (or specify a valid CHROMIUM_PATH):
pip install playwright
python3 -m playwright install chromium
python3 -m scripts.browser_smoke
# Optional real TS static checker:
npm install --ignore-scripts
npm run typecheck
```
See `docs/benchmark.json`, `docs/worker-smoke.json`, and `docs/VERIFICATION.md`. The benchmark is synthetic and advances a simulated clock in discrete steps; it is a correctness stress exercise, not a production latency or throughput measurement.

## Limitations and next steps
- Single-host SQLite, not a distributed database and not a production HA system. Concurrent writes serialize. No guarantee of exactly-once effects against a real third-party provider; use provider idempotency keys and reconciliation.
- Per-case idempotency does not deduplicate two independently submitted cases.
- Local demonstration lacks login, RBAC, tenant isolation, TLS and CSRF defenses. Scripts and worker endpoints are trusted locally. Never expose this prototype publicly as-is.
- Trace CRC is not a cryptographic signature; truncation of the tail may be undetected. For real audit integrity use signed checkpoints and external append-only storage.
- No real customer, refund, transfer, support ticket, model quality benchmark or live cloud deployment. Policy retrieval is lexical, and the real model adapter remains untested.
- Go, Docker, actual Chromium UI testing, and static TypeScript typechecking require additional tooling locally; see the [branch-scoped CI runs](https://github.com/superrrCode/superrrCode/actions?query=branch%3Arelayproof) for verification. React, PostgreSQL, Kafka, Redis, Kubernetes and cloud hosting are not included; do not list them as implemented skills.
- Next: integrate a sandbox tool provider, test its idempotency contract, authenticate reviewers, migrate persistence if justified, and validate with a small real-user pilot.

## Provenance
Original AI-assisted portfolio prototype. The included verification record documents the tests actually executed and those still pending. No customer or employment data is bundled; scenario data is synthetic.
