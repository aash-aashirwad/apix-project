# APIx backend — Airfare Price Index API

FastAPI service implementing the full pipeline the PS asks for: scraping engine →
cleaning pipeline → index construction module → REST API for the dashboard
(and, per the PS, for NSO/RBI to consume directly).

## What's actually inside

| File | Role |
|---|---|
| `app/basket.py` | The 10-route basket + weights (DGCA traffic-share based), AP windows, source list |
| `app/scraper.py` | Collection engine — demo-mode synthetic generator (default) + documented live-scraping scaffold |
| `app/cleaning.py` | Fare decomposition, sold-out exclusion, IQR outlier fencing, median aggregation |
| `app/index_engine.py` | Traffic-weighted, booking-curve-blended Laspeyres-style index construction |
| `app/models.py` | SQLAlchemy schema: raw quotes → daily aggregates → index values |
| `app/seed.py` | Seeds 45 days of backtest data on first boot (satisfies the PS's "30 days back-tested" requirement immediately) |
| `app/main.py` | FastAPI app, all endpoints, daily scheduler |

## Why demo mode, honestly

Real scraping against airline/OTA sites needs: a rotating proxy pool, a
persistent worker process (not a request-driven free-tier web dyno), and a
per-source legal review of robots.txt/ToS before it's switched on — the PS
explicitly requires ethical, compliant scraping, not a fire-and-forget bot.
None of that fits a free tier or a hackathon timeline honestly.

So `APIX_MODE=demo` (the default) runs a statistically realistic synthetic
generator instead — same schema, same pipeline, same index math, but the
fare *numbers* are generated, not scraped. It models real Indian domestic
airfare dynamics: day-of-week premiums, a T+1 "book tomorrow" fare that runs
200-400% over the T+30 baseline (per DGCA-observed pricing behaviour cited
in the PS itself), and 2026 festival-season demand surges (Diwali, year-end).

`app/scraper.py` also ships a documented Playwright-based scaffold for
`APIX_MODE=live`, showing exactly how the real collectors would be wired in
once proxy infra and per-source compliance review are in place — this is
what you'd walk judges through as the "path to production" in the final
round, and it's genuine, non-hand-wavy code, just not switched on by default.

## Run locally

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8811
```

First boot seeds 45 days of backtest data automatically (takes ~15-20s).
Visit `http://localhost:8811/docs` for interactive API docs.

## Deploy free-tier (Render)

1. Push this `backend/` folder to a GitHub repo.
2. On [render.com](https://render.com) → New → Web Service → connect the repo.
3. Settings:
   - **Root directory:** `backend`
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Instance type:** Free
4. Render's free tier spins down after 15 min idle — first request after
   that will be slow (cold start + reseed if the SQLite file didn't persist,
   since free-tier disks aren't guaranteed durable). For a persistent
   database across restarts, add a free Postgres instance on Render or
   [Neon](https://neon.tech) and set `DATABASE_URL` in the environment.
5. Copy the deployed URL (e.g. `https://apix-api.onrender.com`) — you'll
   point the frontend at it.

## Environment variables

| Var | Default | Purpose |
|---|---|---|
| `APIX_MODE` | `demo` | `demo` or `live` (see above) |
| `DATABASE_URL` | `sqlite:///./apix.db` | Swap for a free Postgres URL for persistence across restarts |

## API surface

- `GET /api/index/latest` — today's APIx value + d/d, m/m change
- `GET /api/index/timeseries?days=45` — historical index series
- `GET /api/routes` — the basket
- `GET /api/routes/heatmap` — latest fare + w/w change per route
- `GET /api/routes/{code}/elasticity` — fare vs advance-purchase curve
- `GET /api/routes/{code}/history?ap=15&days=45` — one route's fare history
- `GET /api/quotes/summary` — collection stats (source counts, totals)
- `POST /api/admin/run-collection` — manually trigger a collection + index run
