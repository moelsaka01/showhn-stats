"""Collect Show HN posts from the free HN Algolia API.

  python -m showhn.collect dev    # posts up to 23 April 2026 (UTC)
  python -m showhn.collect test   # later posts; refuses to run before PREREG.md is tagged

Counts reported by the API are unreliable for long ranges, so completeness never
depends on them: a window is accepted only if it returned fewer than SPLIT_AT rows,
otherwise it is halved and fetched again. Usernames and post text are never requested.
"""
import datetime as dt
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
API = "https://hn.algolia.com/api/v1/search_by_date"
UTC = dt.timezone.utc
START = int(dt.datetime(2012, 1, 1, tzinfo=UTC).timestamp())
BOUNDARY = int(dt.datetime(2026, 4, 24, tzinfo=UTC).timestamp())  # dev: t < BOUNDARY
MIN_AGE_DAYS = 14
WINDOW = 14 * 86400
SPLIT_AT = 900          # API hard cap is 1,000 rows per query
MIN_INTERVAL = 0.6      # seconds between requests (limit is 10,000/hour = 0.36 s)
PREREG_TAG = "prereg-v1"

_last = 0.0


def http_get(url):
    global _last
    for attempt in range(6):
        time.sleep(max(0.0, _last + MIN_INTERVAL - time.monotonic()))
        _last = time.monotonic()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "showhn-stats/0.1 (research)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            if attempt == 5:
                raise
            time.sleep(2 ** (attempt + 1))


def clean(hit):
    """Keep only what the analysis needs. Never keeps author or story text."""
    return {"id": int(hit["objectID"]), "t": hit["created_at_i"], "title": hit.get("title") or "",
            "url": hit.get("url") or "", "points": hit.get("points"), "comments": hit.get("num_comments")}


def query(start, end, get=http_get):
    params = {"tags": "story,show_hn", "hitsPerPage": 1000,
              "attributesToRetrieve": "title,url,points,num_comments,created_at_i",
              "numericFilters": f"created_at_i>={start},created_at_i<{end}"}
    return [clean(h) for h in get(API + "?" + urllib.parse.urlencode(params))["hits"]]


def fetch(start, end, get=http_get):
    """All rows in [start, end), halving the window until each query is safely under the cap."""
    rows = query(start, end, get)
    if len(rows) < SPLIT_AT:
        return rows
    if end - start <= 60:
        raise RuntimeError(f"window {start}-{end} cannot be split further")
    mid = (start + end) // 2
    return fetch(start, mid, get) + fetch(mid, end, get)


def windows(start, end, size=WINDOW):
    while start < end:
        yield start, min(start + size, end)
        start += size


def require_prereg():
    """The lock: PREREG.md must be committed under the tag and unchanged since."""
    ok = subprocess.run(["git", "diff", "--quiet", PREREG_TAG, "--", "PREREG.md"], cwd=ROOT,
                        capture_output=True).returncode == 0
    has = subprocess.run(["git", "cat-file", "-e", PREREG_TAG + ":PREREG.md"], cwd=ROOT,
                         capture_output=True).returncode == 0
    if not (ok and has):
        sys.exit(f"Refusing: PREREG.md must be committed, tagged {PREREG_TAG} and unmodified first.")


def collect(phase):
    if phase == "dev":
        start, end = START, BOUNDARY
    else:
        require_prereg()
        out = RAW / "test"
        out.mkdir(parents=True, exist_ok=True)
        meta = out / "_meta.json"
        if meta.exists():                      # freeze the cutoff at the first fetch
            end = json.loads(meta.read_text())["end"]
        else:
            now = dt.datetime.now(UTC)
            midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end = int((midnight - dt.timedelta(days=MIN_AGE_DAYS)).timestamp())
            meta.write_text(json.dumps({"end": end, "first_fetch_utc": now.isoformat()}))
        start = BOUNDARY
    out = RAW / phase
    out.mkdir(parents=True, exist_ok=True)
    total = 0
    for a, b in windows(start, end):
        f = out / f"{a}_{b}.json"
        if not f.exists():
            rows = fetch(a, b)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(rows), encoding="utf-8")
            tmp.replace(f)
        n = len(json.loads(f.read_text(encoding="utf-8")))
        total += n
        print(dt.datetime.fromtimestamp(a, UTC).date(), n, total, flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("dev", "test"):
        sys.exit(__doc__)
    collect(sys.argv[1])
