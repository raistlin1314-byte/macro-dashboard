# Macro Dashboard

The dashboard displays six FRED series. The **Update FRED Data** workflow
fetches and validates them every six hours and can also be run manually from
Actions on `main`. A failed series stops the run before any snapshot is committed.
The repository needs a GitHub Actions secret called `FRED_API_KEY`.

In **Settings → Pages → Build and deployment**, use **GitHub Actions** as the
publishing source. The update workflow deploys its own artifact because pushes
made by its automatic token do not trigger branch-based Pages deployments.

Each chart shows its latest observation date. The dashboard can use the
configured FRED proxy when a snapshot is missing or appears stale. Snapshots
past daily/monthly freshness thresholds are labeled, not advertised as live.
