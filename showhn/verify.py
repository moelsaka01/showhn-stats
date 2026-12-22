"""Completeness check: re-fetch random windows day by day and compare IDs with the cache.

  python -m showhn.verify dev|test
"""
import json
import random
import sys

from .collect import RAW, query


def main(phase, k=4, seed=7):
    files = sorted((RAW / phase).glob("[0-9]*_*.json"))
    # half the sample from the busiest windows, where truncation would show up first
    busy = sorted(files, key=lambda f: -f.stat().st_size)[:12]
    rng = random.Random(seed)
    missing = extra = seen = 0
    for f in rng.sample(busy, k // 2) + rng.sample(files, k - k // 2):
        a, b = map(int, f.stem.split("_"))
        cached = {r["id"] for r in json.loads(f.read_text(encoding="utf-8"))}
        fresh, t = set(), a
        while t < b:
            fresh |= {r["id"] for r in query(t, min(t + 86400, b))}
            t += 86400
        missing += len(fresh - cached); extra += len(cached - fresh); seen += len(fresh)
    print(f"{phase}: {k} windows re-fetched daily, {seen} posts; missing from cache {missing}, no longer served {extra}")
    return missing


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
