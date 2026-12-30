#!/usr/bin/env python3
"""Retrieve Great Britain settlement-period data from the Elexon BMRS Insights Solution API.

Series:
  system prices   /balancing/settlement/system-prices/{settlementDate}   (DISEBSP, one request per settlement date)
  market index    /datasets/MID   from/to, 7-day chunks, both data providers
  wind forecast   /datasets/DGWS  publishDateTimeFrom/To, 7-day chunks (day-ahead wind generation)
  wind actual     /datasets/AGWS  publishDateTimeFrom/To, 7-day chunks (actual wind generation)

Every request is logged with its status and row count; every non-200 response and every retry is
recorded in retrieval.log.  Raw responses are gzipped into raw/<series>/ and the run is resumable:
a chunk whose file already exists is skipped.

Data: BMRS open data, © Elexon Limited.  Contains BMRS data © Elexon Limited copyright and database
right 2026.  Licensed under the Elexon BMRS open data licence.
"""
import concurrent.futures as cf
import datetime as dt
import gzip
import json
import os
import sys
import threading
import time
import urllib.request

BASE = "https://data.elexon.co.uk/bmrs/api/v1"
ROOT = "/workspace/gb/raw"
LOG = "/workspace/gb/retrieval.log"
START = dt.date(2016, 9, 15)
END = dt.date(2026, 12, 29)
WORKERS = 8
PACE = 0.05
RETRIES = 4

lock = threading.Lock()


def log(msg):
    with lock:
        with open(LOG, "a") as fh:
            fh.write(msg + "\n")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "gb-second-market-research/1.0 (academic)"})
    for attempt in range(1, RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                code = r.status
            if code == 200:
                return body, None
            log(f"{dt.datetime.utcnow().isoformat()}Z status={code} attempt={attempt} {url}")
        except Exception as exc:  # noqa: BLE001
            log(f"{dt.datetime.utcnow().isoformat()}Z error={type(exc).__name__}:{exc} attempt={attempt} {url}")
        time.sleep(1.5 * attempt)
    return None, "failed"


def rows_of(body):
    try:
        d = json.loads(body)
    except Exception:
        return None
    if isinstance(d, dict):
        return len(d.get("data", []))
    return len(d) if isinstance(d, list) else None


def save(path, body):
    tmp = path + ".tmp"
    with gzip.open(tmp, "wb") as fh:
        fh.write(body)
    os.replace(tmp, path)


def days():
    d = START
    while d <= END:
        yield d
        d += dt.timedelta(days=1)


def chunks(days_per=7):
    d = START
    while d <= END:
        end = min(d + dt.timedelta(days=days_per), END + dt.timedelta(days=1))
        yield d, end
        d = end


def job_sysprice(d):
    path = f"{ROOT}/sysprice/{d.isoformat()}.json.gz"
    if os.path.exists(path):
        return 0
    url = f"{BASE}/balancing/settlement/system-prices/{d.isoformat()}"
    body, err = fetch(url)
    if err:
        log(f"FAILED sysprice {d} {url}")
        return 1
    save(path, body)
    log(f"{dt.datetime.utcnow().isoformat()}Z ok sysprice {d} rows={rows_of(body)}")
    time.sleep(PACE)
    return 0


def job_chunk(series, d0, d1):
    path = f"{ROOT}/{series}/{d0.isoformat()}.json.gz"
    if os.path.exists(path):
        return 0
    if series == "mid":
        url = (f"{BASE}/datasets/MID?from={d0.isoformat()}T00:00Z&to={d1.isoformat()}T00:00Z"
               f"&format=json")
    else:
        url = (f"{BASE}/datasets/{series.upper()}?publishDateTimeFrom={d0.isoformat()}T00:00Z"
               f"&publishDateTimeTo={d1.isoformat()}T00:00Z&format=json")
    body, err = fetch(url)
    if err:
        log(f"FAILED {series} {d0} {url}")
        return 1
    save(path, body)
    log(f"{dt.datetime.utcnow().isoformat()}Z ok {series} {d0} rows={rows_of(body)}")
    time.sleep(PACE)
    return 0


def main():
    log(f"{dt.datetime.utcnow().isoformat()}Z START retrieval {START}..{END} workers={WORKERS}")
    failures = 0
    with cf.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(job_sysprice, d) for d in days()]
        for s in ("mid", "dgws", "agws"):
            futures += [pool.submit(job_chunk, s, a, b) for a, b in chunks()]
        for f in cf.as_completed(futures):
            failures += f.result()
    log(f"{dt.datetime.utcnow().isoformat()}Z DONE failures={failures}")
    print("failures", failures)


if __name__ == "__main__":
    main()
