"""Refresh the public dashboard's FRED snapshots as one validated batch."""
from datetime import date, datetime, timezone
import json
import math
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

SERIES = {
    "T10Y2Y": 36, "UNRATE": 36, "CFNAIMA3": 36,
    "FEDFUNDS": 36, "PCEPILFE": 48, "BAMLH0A0HYM2": 36,
}
ENDPOINT = "https://api.stlouisfed.org/fred/series/observations"


def latest_valid(observations):
    dates = []
    for row in observations:
        try:
            if math.isfinite(float(row["value"])):
                dates.append(date.fromisoformat(row["date"]))
        except (KeyError, ValueError, TypeError):
            continue
    return max(dates) if dates else None


def fetch_series(series, limit, key):
    params = urlencode({
        "series_id": series, "api_key": key, "file_type": "json",
        "limit": limit, "sort_order": "desc",
    })
    try:
        with urlopen(f"{ENDPOINT}?{params}", timeout=25) as response:
            payload = json.load(response)
    except HTTPError as exc:
        raise SystemExit(f"{series}: FRED HTTP {exc.code}") from None
    except (URLError, TimeoutError, ValueError):
        raise SystemExit(f"{series}: FRED request failed or response was invalid") from None
    if not isinstance(payload, dict) or not isinstance(payload.get("observations"), list):
        raise SystemExit(f"{series}: no observation list in FRED response")
    return payload["observations"]


def refresh(key, data_dir=Path("data"), fetch=fetch_series, now=None):
    now = now or datetime.now(timezone.utc)
    pending = {}
    for series, limit in SERIES.items():
        path = data_dir / f"{series}.json"
        observations = fetch(series, limit, key)
        latest = latest_valid(observations)
        if not latest or latest > now.date():
            raise SystemExit(f"{series}: invalid latest observation date")
        if path.exists():
            previous = latest_valid(json.loads(path.read_text())["observations"])
            if previous and latest < previous:
                raise SystemExit(f"{series}: latest observation regressed ({previous} to {latest})")
        pending[path] = {"fetched_at": now.isoformat(), "observations": observations}
        print(f"{series}: latest observation {latest}", flush=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    for path, payload in pending.items():
        staged = path.with_suffix(".json.tmp")
        staged.write_text(json.dumps(payload, separators=(",", ":")) + "\n")
        staged.replace(path)


if __name__ == "__main__":
    api_key = os.environ.get("FRED_API_KEY")
    if not api_key:
        raise SystemExit("Missing repository secret FRED_API_KEY")
    refresh(api_key)
