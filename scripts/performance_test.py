"""Run a small, repeatable performance test against a local Task Tracker."""

import argparse
import concurrent.futures
import http.client
import json
import math
from pathlib import Path
import statistics
import time


CLIENTS = 5
REQUESTS_PER_CLIENT = 40
P95_LIMIT_MS = 750


def request(port):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    started = time.perf_counter()
    try:
        connection.request("GET", "/")
        response = connection.getresponse()
        body = response.read()
        elapsed = (time.perf_counter() - started) * 1000
        if response.status != 200 or b"Task Tracker" not in body:
            raise RuntimeError(f"Unexpected response: HTTP {response.status}")
        return elapsed
    finally:
        connection.close()


def wait_until_ready(port):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        try:
            request(port)
            return
        except (OSError, http.client.HTTPException, RuntimeError):
            time.sleep(1)
    raise RuntimeError("Task Tracker did not become ready within 60 seconds")


def client(port):
    timings = []
    failures = []
    for _ in range(REQUESTS_PER_CLIENT):
        try:
            timings.append(request(port))
        except (OSError, http.client.HTTPException, RuntimeError) as exc:
            failures.append(str(exc))
    return timings, failures


def run(port):
    wait_until_ready(port)
    for _ in range(10):
        request(port)

    start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=CLIENTS) as pool:
        results = list(pool.map(client, [port] * CLIENTS))
    duration = time.perf_counter() - start
    timings = sorted(t for samples, _ in results for t in samples)
    failures = [error for _, errors in results for error in errors]
    p95 = timings[math.ceil(0.95 * len(timings)) - 1] if timings else None
    return {
        "concurrent_clients": CLIENTS,
        "total_requests": CLIENTS * REQUESTS_PER_CLIENT,
        "successful_requests": len(timings),
        "failed_requests": len(failures),
        "elapsed_seconds": round(duration, 2),
        "requests_per_second": round(len(timings) / duration, 2),
        "mean_ms": round(statistics.mean(timings), 2) if timings else None,
        "p95_ms": round(p95, 2) if p95 is not None else None,
        "p95_limit_ms": P95_LIMIT_MS,
        "errors": failures,
        "passed": not failures and p95 is not None and p95 <= P95_LIMIT_MS,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18082)
    parser.add_argument("--report", type=Path, default=Path("tmp/performance.json"))
    args = parser.parse_args()
    try:
        report = run(args.port)
    except (OSError, http.client.HTTPException, RuntimeError) as exc:
        report = {"passed": False, "error": str(exc)}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
