#!/usr/bin/env python3
"""Re-materialise the raw BMRS responses as one newline-delimited JSON file per series on local disk."""
import glob, gzip, json, os, sys

RAW = "/workspace/gb/raw"
OUT = "/tmp/gb"
SERIES = ["sysprice", "mid", "dgws", "agws"]
done_path = lambda s: f"{OUT}/{s}.done"
bad_path = lambda s: f"{OUT}/{s}.missing"


def load_done(s):
    if os.path.exists(done_path(s)):
        return set(open(done_path(s)).read().split())
    return set()


def main(limit_seconds=85):
    import time
    t0 = time.time()
    for s in SERIES:
        done = load_done(s)
        files = sorted(glob.glob(f"{RAW}/{s}/*.json.gz"))
        todo = [f for f in files if f not in done]
        if not todo:
            print(f"{s}: complete ({len(done)} files)")
            continue
        with open(f"{OUT}/{s}.ndjson", "a") as out, open(done_path(s), "a") as dn, open(bad_path(s), "a") as bd:
            for f in todo:
                if time.time() - t0 > limit_seconds:
                    print(f"{s}: {len(done)}/{len(files)} done, stopping on time")
                    return
                try:
                    with gzip.open(f, "rb") as fh:
                        data = json.loads(fh.read()).get("data", [])
                    if data:
                        out.write("\n".join(json.dumps(r, separators=(",", ":")) for r in data) + "\n")
                        out.flush()
                    dn.write(f + "\n")
                    dn.flush()
                    done.add(f)
                except Exception:
                    bd.write(f + "\n")
                    bd.flush()
        print(f"{s}: complete ({len(done)}/{len(files)})")
    print("all series complete")


if __name__ == "__main__":
    main()
