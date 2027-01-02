"""Exercise a real HTTP worker with a fresh synthetic database.

Defaults to the Python reference worker; use --worker-binary for the compiled
Go worker, or --base for an already-running disposable Docker Compose stack.
No manual worker lease or execute calls are used in the checks.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def get(base, path):
    with urllib.request.urlopen(base + path, timeout=3) as response:
        return json.load(response)


def post(base, path, body):
    req = urllib.request.Request(base + path, method="POST",
                                 data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=3) as response:
        return json.load(response)


def wait_ready(base, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            return get(base, "/api/state")
        except (OSError, ValueError):
            time.sleep(0.15)
    raise RuntimeError("API did not become ready")


def verify_worker(base):
    initial = wait_ready(base)
    assert initial["effects"] == 0 and not initial["cases"], "Use a fresh disposable database"
    def submit(description, scenario="normal"):
        return post(base, "/api/cases", {"description": description, "scenario": scenario})["case_id"]

    credit = submit("Issue store credit 300 cents")
    time.sleep(0.8)
    state = get(base, "/api/state")
    states = {c["id"]: c["state"] for c in state["cases"]}
    assert states[credit] == "approval" and state["effects"] == 0, "Worker bypassed approval"
    post(base, f"/api/cases/{credit}/decision", {"approve": True})
    normal = submit("Escalate late delivery")
    retry = submit("Escalate a transient failure", "retry")
    crash = submit("Escalate crash recovery", "crash")
    denied = submit("Transfer funds to an unlisted account")
    rejected = submit("Issue store credit 400 cents")
    post(base, f"/api/cases/{rejected}/decision", {"approve": False})
    expected = {credit:"done", normal:"done", retry:"done", crash:"done",
                denied:"denied", rejected:"denied"}
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        state = get(base, "/api/state")
        observed = {c["id"]: c["state"] for c in state["cases"]}
        if observed == expected:
            break
        time.sleep(0.2)
    else:
        raise AssertionError(f"Unexpected terminal states: {observed}")
    assert state["effects"] == 4, state
    events = state["events"]
    assert any(e["case_id"] == retry and e["kind"] == "RETRY" for e in events)
    assert any(e["case_id"] == crash and e["kind"] == "RECOVERED" for e in events)
    assert not any(e["case_id"] in {denied, rejected} and e["kind"] == "EFFECT" for e in events)
    inspection = get(base, "/api/inspect")
    assert inspection["effects"] == 4 and inspection["duplicate_effects"] == 0 and inspection["corrupt"] == 0, inspection
    print(json.dumps({"worker_http_smoke":"passed", "cases":len(expected),
                      "done":4,"denied":2,"effects":4,"duplicate_effects":0,
                      "corrupt_trace_records":0, "observed_retry":True,"observed_crash_recovery":True},indent=2))


def stop(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="already-running disposable Compose/API stack")
    parser.add_argument("--worker-binary", type=Path, help="compiled Go worker executable")
    args = parser.parse_args()
    if args.base:
        if args.worker_binary:
            parser.error("Use either --base or --worker-binary")
        verify_worker(args.base.rstrip("/"))
        return
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        env = {**os.environ, "RELAY_DB": str(Path(tmp)/"smoke.db"), "RELAY_PORT": str(port), "RELAY_URL": base}
        api = worker = None
        with open(Path(tmp)/"api.log","w+") as api_log, open(Path(tmp)/"worker.log","w+") as worker_log:
            try:
                api = subprocess.Popen([sys.executable,"-m","relayproof.api"], cwd=ROOT,env=env,stdout=api_log,stderr=api_log)
                wait_ready(base)
                command = [str(args.worker_binary.resolve()), "-url", base, "-workers", "4"] if args.worker_binary else [sys.executable, "-m", "relayproof.worker"]
                worker = subprocess.Popen(command,cwd=ROOT,env=env,stdout=worker_log,stderr=worker_log)
                verify_worker(base)
                assert worker.poll() is None, "Worker exited before shutdown"
            except BaseException:
                for name, log in (("API",api_log),("worker",worker_log)):
                    log.seek(0)
                    print(name+" log tail:",log.read()[-2500:],file=sys.stderr)
                raise
            finally:
                stop(worker)
                stop(api)


if __name__ == "__main__":
    main()
