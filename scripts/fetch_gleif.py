"""Fetch Hasbro's LEI record and all of its ultimate children from GLEIF.

Rules:
- All or nothing: data/hasbro_gleif.json is replaced only when every call succeeds.
  A failed run leaves the last good copy untouched.
- data/run_log.json is written exactly once per run, success or failure.
- Temporary errors (429, 5xx, timeouts, dropped connections) are retried with
  backoff. Permanent errors (404, 400) stop the run at once.
"""
import json
import os
import socket
import sys
import time
import urllib.request
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError

LEI = "549300NUB6D2R1ITYR45"  # Hasbro, Inc.
BASE_URL = "https://api.gleif.org/api/v1/lei-records"
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
DATA_FILE = os.path.join(DATA_DIR, "hasbro_gleif.json")
LOG_FILE = os.path.join(DATA_DIR, "run_log.json")

MAX_TRIES = 3
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
TIMEOUT_SECONDS = 30


def now():
    return datetime.now(timezone.utc).isoformat()


def fetch(url, log):
    """GET one URL and return parsed JSON. Retries temporary errors only."""
    for attempt in range(1, MAX_TRIES + 1):
        log["api_calls"] += 1
        try:
            request = urllib.request.Request(
                url, headers={"Accept": "application/vnd.api+json"}
            )
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code not in RETRYABLE_STATUS:
                raise  # 404, 400 and similar: retrying will not help
            reason = f"HTTP {error.code}"
        except (URLError, socket.timeout, TimeoutError) as error:
            reason = f"network error: {error}"

        if attempt == MAX_TRIES:
            raise RuntimeError(f"gave up after {MAX_TRIES} tries on {url} ({reason})")
        log["retries"] += 1
        wait = 2 ** (attempt - 1)  # 1s, then 2s
        print(f"{reason}; retrying in {wait}s", file=sys.stderr)
        time.sleep(wait)


def fetch_all_pages(url, log):
    """Fetch a paged GLEIF list and return every record across all pages."""
    first = fetch(url, log)
    records = list(first["data"])
    last_page = first["meta"]["pagination"]["lastPage"]
    for page in range(2, last_page + 1):
        records.extend(fetch(f"{url}&page[number]={page}", log)["data"])

    expected = first["meta"]["pagination"]["total"]
    if len(records) != expected:
        raise RuntimeError(f"expected {expected} child records, got {len(records)}")
    return first["meta"], records


def write_json_atomic(path, obj):
    """Write to a temp file, then rename, so readers never see a half-written file."""
    tmp_path = path + ".tmp"
    with open(tmp_path, "w") as f:
        json.dump(obj, f, indent=2)
    os.replace(tmp_path, path)


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    started = time.monotonic()
    log = {
        "lei": LEI,
        "start_time": now(),
        "status": "failure",  # stays "failure" unless everything succeeds
        "api_calls": 0,
        "retries": 0,
    }
    try:
        parent = fetch(f"{BASE_URL}/{LEI}", log)
        children_meta, children = fetch_all_pages(
            f"{BASE_URL}/{LEI}/ultimate-children?page[size]=100", log
        )
        write_json_atomic(DATA_FILE, {
            "fetched_at": now(),
            "golden_copy_date": children_meta.get("goldenCopy", {}).get("publishDate"),
            "parent": parent["data"],
            "children": children,
        })
        log["status"] = "success"
        log["records_fetched"] = 1 + len(children)
    except Exception as error:
        log["error"] = f"{type(error).__name__}: {error}"
    finally:
        log["end_time"] = now()
        log["duration_seconds"] = round(time.monotonic() - started, 2)
        write_json_atomic(LOG_FILE, log)

    print(json.dumps(log, indent=2))
    return 0 if log["status"] == "success" else 1


if __name__ == "__main__":
    sys.exit(main())