"""Ten users send one GET request every ten seconds for one minute."""

import json
import statistics
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path


URL = "https://study-catalog-lab9.onrender.com/"
USERS = 10
INTERVAL_SECONDS = 10
DURATION_SECONDS = 60
REQUEST_TIMEOUT_SECONDS = 10
OUTPUT = Path(__file__).with_name("paced_result.json")


def one_request(round_number, user_number):
    started = time.perf_counter()
    request = urllib.request.Request(URL, headers={"User-Agent": "StudyCatalog-Lab9-PacedTest"})
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            response.read()
            status = response.status
        error = None
    except urllib.error.HTTPError as exc:
        status = exc.code
        error = f"HTTP {exc.code}"
    except Exception as exc:
        status = None
        error = type(exc).__name__
    return {
        "round": round_number,
        "user": user_number,
        "status": status,
        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
        "error": error,
    }


def main():
    started_at = datetime.now(timezone.utc).isoformat()
    start = time.perf_counter()
    results = []
    with ThreadPoolExecutor(max_workers=USERS) as pool:
        for round_number in range(DURATION_SECONDS // INTERVAL_SECONDS):
            delay = start + round_number * INTERVAL_SECONDS - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            futures = [pool.submit(one_request, round_number + 1, user + 1) for user in range(USERS)]
            results.extend(future.result() for future in futures)
            successful = sum(row["status"] == 200 for row in results)
            print(f"Раунд {round_number + 1}/6: запросов {len(results)}, HTTP 200: {successful}", flush=True)
    remaining = start + DURATION_SECONDS - time.perf_counter()
    if remaining > 0:
        time.sleep(remaining)

    latencies = [row["latency_ms"] for row in results]
    successful = sum(row["status"] == 200 for row in results)
    summary = {
        "url": URL,
        "started_at_utc": started_at,
        "users": USERS,
        "request_interval_seconds": INTERVAL_SECONDS,
        "duration_seconds": DURATION_SECONDS,
        "requests": len(results),
        "success_http_200": successful,
        "failures": len(results) - successful,
        "average_latency_ms": round(statistics.mean(latencies), 1),
        "min_latency_ms": min(latencies),
        "max_latency_ms": max(latencies),
        "records": results,
    }
    OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Итог: {successful}/{len(results)} HTTP 200, среднее {summary['average_latency_ms']} мс")
    print(f"Результат: {OUTPUT}")


if __name__ == "__main__":
    main()
