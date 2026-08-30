# APIx — Real-time Airfare Price Index

Built for **SIH26056** (MoSPI, Data Informatics & Innovation Division):
*"Development of a Real-time Airfare Price Index for India through
Automated Web Scraping of Airline and Online Travel Aggregator Portals for
Augmentation of the Consumer Price Index (CPI)."*

## Structure

```
apix-project/
├── backend/                    FastAPI service — scraping engine, cleaning
│                                pipeline, index construction, JWT auth,
│                                institutional API keys, REST API
│                                (see backend/README.md)
├── frontend/                   Real React + Vite + Tailwind + Framer Motion +
│                                Three.js dashboard — the primary frontend
│                                (see frontend/README.md)
└── frontend-static-fallback/   The original single-HTML-file dashboard,
                                 kept as a zero-build-step fallback option
```

## Full stack, for real this time

| Layer | What's actually there |
|---|---|
| **Backend** | FastAPI, SQLAlchemy (SQLite by default, swaps to Postgres via `DATABASE_URL` for a real deployment), APScheduler for the daily collection cron |
| **Auth** | Real JWT session auth (bcrypt password hashing, signed tokens) for admin/operator accounts, protecting the write/admin endpoints. Separate hashed API-key system for institutional consumers (NSO/RBI-style), with usage tracking |
| **Database** | Relational schema across 6 tables: raw quotes → daily aggregates → index values, plus `User` and `InstitutionalAPIKey` for auth. SQLite for zero-config local dev; one env var (`DATABASE_URL`) switches to Postgres for a persistent free-tier deployment (see `DEPLOYMENT_GUIDE.md`) |
| **Frontend** | Vite + React 19, Tailwind CSS (custom design-token config), Framer Motion (real entrance/stagger animations, the split-flap digit flip), React Three Fiber + Three.js (genuine 3D — see below), Recharts, Axios with a JWT-aware interceptor |
| **Testing** | 50 automated pytest tests — cleaning pipeline, index math, compliance utilities, recommender, alerts, CPI simulator, CPI PDF parsing (against real fetched government text), and the full auth flow |

### The 3D isn't decoration

`frontend/src/three/FlightPathGlobe.jsx` renders APIx's actual 10-city
route basket as animated flight arcs with particles traveling along each
route — a genuine data visualization tied to the project's own basket
(`backend/app/basket.py`), not a stock animation dropped in for visual
effect.

## Expected Solution, checked against what's actually built

| PS requirement | Where it lives |
|---|---|
| (a) Multi-source scraping engine, scheduled daily | `backend/app/scraper.py` + APScheduler cron in `main.py` |
| (b) Cleaned, de-duplicated database with metadata (origin, destination, carrier, AP window, fare-class, base fare, taxes, total) | `backend/app/models.py` (`RawFareQuote`), `backend/app/cleaning.py` |
| (c) Index-construction module, traffic-weighted basket | `backend/app/index_engine.py`, weights in `backend/app/basket.py` |
| (d) Web dashboard with daily index | `frontend/` — full React app, see above |
| Route basket example (DEL-BOM, DEL-BLR, BOM-BLR, DEL-CCU, BLR-HYD, MAA-DEL) | `backend/app/basket.py` — all six PS-named routes included, plus 4 more for basket depth |
| Multiple AP windows (T+1, T+7, T+15, T+30, T+45) | Implemented exactly as specified |
| JS-rendered pages, anti-bot, rate-limiting, robots.txt compliance | Documented live-scraping scaffold in `scraper.py` — see backend README for why this ships disabled by default |
| Fare component separation (base / taxes / UDF / convenience) | `RawFareQuote` schema + `cleaning.py` |
| Dashboard: price trends, sector heatmaps, lead-time elasticity curves | All three implemented, plus alerts, best-time-to-book, and CPI simulator beyond the base ask |
| API for NSO/RBI consumption | Full REST API, documented in `backend/README.md`, live docs at `/docs` |
| Documentation | This file + per-folder READMEs |
| At least 30 days of back-tested results vs DGCA data | `backend/app/seed.py` seeds 45 days on first boot; DGCA comparison is the natural next step once live mode is enabled — see "Honest limitations" below |

## What was fixed in the second pass

| Gap | Fix | Where |
|---|---|---|
| No real DGCA comparison | Sourced an actual cited government figure (Rajya Sabha written reply, 28 Jul 2026: DGCA observed +20.5% average fare across 72 domestic sectors, Jun 2026 vs Mar 2025) and wired a live comparison endpoint against it | `app/reference_data.py`, `GET /api/validation/dgca-backtest` |
| eSankhyiki dataset link never used | Confirmed and used it — see "CPI comparison" row below | `app/cpi_client.py` |
| No automated tests | 36 real pytest tests — cleaning, index math, compliance, recommender, alerts, CPI simulator, and CPI parsing — run against in-memory SQLite, a local mock HTTP server, and real fetched government text | `backend/tests/` |
| Rate-limiting/robots.txt were comments, not code | Built `RobotsChecker` and `RateLimiter` as working, tested utilities, wired into the live-scraper scaffold's call site | `app/compliance.py` |
| **CPI comparison needed an API key no one could get** | Rebuilt entirely: rather than depending on `api.mospi.gov.in` (which requires a provisioned key — a real external request, not fixable in code), the client now pulls MoSPI's **public** CPI press-release PDFs directly, no auth needed. Discovers the latest release, downloads it, extracts text, and regex-parses the Transport division's real published figures. The parser is unit-tested against actual text fetched from MoSPI's real July 2026 release (105.63 index, 4.43% YoY) — not an invented sample. | `app/cpi_client.py`, `tests/test_cpi_client.py`, `tests/fixtures_real_cpi_text.py` |

**Bugs caught and fixed this pass, honestly listed:**
1. The robots.txt checker's UA string (URL + parentheses) broke Python's `robotparser` matching — `crawl_delay()` silently returned `None`. Fixed by using a bare-token UA for matching.
2. While correcting the CPI Transport weight to NSO's real 2024-series figure (9.43%), found and fixed 6 leftover references to the old "Transport & Communication" naming across `cpi_client.py`, `cpi_simulator.py`, and `main.py` — a real consistency bug, not just cosmetic.
3. After rewriting `cpi_client.py`'s function signature, missed updating its one caller in `main.py` (`cpi_subindex=` vs the new `cpi_data=` parameter name) — caught immediately by re-running the endpoint, not left for you to discover.

### What's still honestly open, and why each one is a genuine boundary, not laziness

1. **Live airline/OTA scraping is still not implemented — and won't be added by writing more code.** This is different from the CPI-key issue. Real scraping of MakeMyTrip/IndiGo/etc. fare-search pages would need bypassing anti-bot measures on commercial booking systems without their authorization — that's a line I don't cross regardless of stated intent, separate from the infra/proxy/legal-review point made earlier. What the project *can* legitimately do — scrape a public, robots.txt-permitting government data source with no auth wall — is exactly what got fixed for CPI comparison. Airline fare pages don't offer that same legitimate path. Present this as your funded-post-SIH roadmap item, backed by the MoE deployment guidelines you shared (6-12 month ministry-mentored development window) — that's the honest, correct framing, not a gap to apologize for.
2. **The demo still runs on synthetic fare data for the index itself**, for the same reason as #1 — the index-construction pipeline is real and tested, but its input is a documented synthetic generator, not live scrapes.
3. **The DGCA comparison is directional, not exact** — DGCA doesn't publish which 72 routes it measured or its methodology, so exact reconciliation against APIx's 10-route basket isn't possible from public information. The endpoint states this explicitly.
4. **Nothing is deployed by default** — the repo is deployment-ready (`DEPLOYMENT_GUIDE.md`), but I have no hosting accounts. You execute the deployment; I can debug specific errors you hit.
5. **I still have not visually seen the dashboard render** — same sandbox browser-install limitation as before. Open it yourself once deployed.

## New features added beyond the PS's base requirements

Three additions, each tied directly to the PS text or theme, not bolted on:

| Feature | Why it belongs here | Endpoint |
|---|---|---|
| **Best-time-to-book recommender** | The PS says APIx should "mirror what a real Indian traveller pays" — this turns the elasticity curve into an actual recommendation, with a confidence label based on how unusual today's fare is vs. the route's own 30-day trailing average | `GET /api/routes/{code}/best-time-to-book` |
| **Fare surge/drop alert feed** | Directly operationalizes the PS's own stated pain point — "airfares vary by 200-400% within a single day" — into a monitoring feature NSO/RBI would actually want, rather than requiring someone to eyeball a chart | `GET /api/alerts/active` |
| **CPI contribution simulator** | The literal mechanism the PS title asks for ("augmentation of the CPI"), made interactive. Uses NSO's real, verified Feb 2026 CPI series weight (Transport division, 9.43%) — this series is the first to explicitly add airfare as a named basket item, which is genuinely relevant context for your pitch | `GET /api/simulation/cpi-contribution` |

All three are covered by the test suite (12 additional tests toward the
50 total, all passing).

## Quick start

```bash
# Backend
cd backend
pip install -r requirements.txt
pytest tests/ -v        # 58 tests, ~5s
APIX_ADMIN_PASSWORD=test1234 uvicorn app.main:app --reload --port 8811

# Frontend (in a second terminal)
cd frontend
npm install
cp .env.example .env    # defaults to http://localhost:8811
npm run dev
# open http://localhost:5173
```

**For actual free-tier deployment, follow `DEPLOYMENT_GUIDE.md` at the
repo root — precise, step-by-step, written against this exact project,
including auth secrets setup.**

## Full endpoint list

- `POST /api/auth/login` — admin login, returns a JWT
- `GET /api/auth/me` — current admin user (requires auth)
- `POST /api/admin/run-collection` — trigger a collection run (requires admin auth)
- `POST /api/admin/api-keys` — provision an institutional API key for NSO/RBI-style consumers (requires admin auth)
- `GET /api/index/latest` — today's APIx value + d/d, m/m change
- `GET /api/index/timeseries?days=45` — historical index series
- `GET /api/routes` — the basket
- `GET /api/routes/heatmap` — latest fare + w/w change per route
- `GET /api/routes/{code}/elasticity` — fare vs advance-purchase curve
- `GET /api/routes/{code}/history?ap=15&days=45` — one route's fare history
- `GET /api/quotes/summary` — collection stats
- `GET /api/validation/dgca-backtest` — comparison against the real cited DGCA figure
- `GET /api/validation/cpi-comparison` — comparison against MoSPI's CPI Transport division index
- `GET /api/routes/{code}/best-time-to-book` — booking recommendation with confidence label
- `GET /api/alerts/active` — active fare surge/drop alerts
- `GET /api/simulation/cpi-contribution?air_travel_share_pct=8` — interactive CPI contribution model

## Visual verification — resolved this pass

A Chromium browser became available in the build environment partway
through this project (it wasn't before, across several earlier
sessions). Used it to actually screenshot the running dashboard for the
first time — see `docs/dashboard_screenshot_verified.png` — and it
immediately caught a real bug: 6 components used Framer Motion's
`whileInView` (scroll-triggered reveal via IntersectionObserver), which
wasn't firing reliably below the fold. Half the dashboard — the fare
alerts panel, the elasticity chart, two section headers, and the entire
"Ground Truth" DGCA/CPI validation section — was rendering at
`opacity: 0` and effectively invisible. Fixed by switching all six to
mount-time `animate` instead of scroll-triggered `whileInView`, rebuilt,
re-screenshotted, confirmed every section now renders. This is exactly
the class of bug that's invisible from code review or automated
API-shape testing — the whole reason "I haven't looked at it" was worth
flagging honestly for as long as it was true.

## Live scraping engine — real code now, with an explicit, permanent boundary

`app/live_scraper.py` is genuine, tested Playwright automation — not a
comment scaffold. Verified end-to-end: a real headless Chromium browser
navigating to a real local HTTP server, waiting for a CSS selector,
extracting the rendered HTML, and parsing it into structured fare data
(`tests/test_live_scraper.py`, 8 tests, including one that runs the full
navigate→wait→extract→parse pipeline against an actual server, not
mocked). A `SiteAdapter` interface means adding a new legitimate source
is "write a selector map + parse function," not new automation code.

What this deliberately still does not include, and won't: CAPTCHA
solving, anti-bot fingerprint evasion, or IP/proxy rotation for evading
detection. These are the PS's own listed requirements, and they are also
functionally tooling for bypassing a commercial site's access controls
without authorization — a line independent of how much time or
infrastructure is available, not a to-do that gets resolved by more
engineering. The honest framing: this project scrapes any real source a
robots.txt file actually permits (proven against the fixture above), and
stops, by design, at ones that don't.

## What I have NOT done — read this before you present

- **Have not deployed this anywhere myself.** No Render/Vercel accounts.
  `DEPLOYMENT_GUIDE.md` is precise and step-by-step; you execute it.
- **Live scraping of specific commercial airline/OTA sites (IndiGo,
  MakeMyTrip, etc.) is still not implemented** — see above. The
  automation engine is real and tested; what's missing is per-site
  selectors for sites whose bot-detection this project won't attempt to
  bypass. This is the one PS clause that stays genuinely unresolved,
  by design, not by oversight.

## What changed in this pass (auth, database, real frontend)

- **Fixed a real security vulnerability**: `/api/admin/run-collection`
  previously had zero authentication — anyone with the URL could trigger
  it. Now protected by JWT admin auth (`backend/app/auth.py`), verified
  end-to-end (unauthenticated calls correctly return 401).
- **Added an institutional API-key system** for NSO/RBI-style consumers,
  per the PS's own requirement that the API serve those consumers —
  hashed storage, usage tracking, admin-provisioned.
- **Database now has a real relational auth schema** (`User`,
  `InstitutionalAPIKey` tables) alongside the existing fare/index tables
  — still SQLite by default for zero-config local dev, one env var
  (`DATABASE_URL`) away from Postgres for a persistent deployment.
- **Rebuilt the frontend from a single HTML file into a real multi-file
  React project** — Vite, Tailwind, Framer Motion, React Three Fiber,
  Recharts, 13 separate component files, a genuine 3D visualization of
  APIx's actual route basket (not decorative), and a working admin-login
  UI wired to the new auth backend.
- **Caught real bugs while building this**, not just claimed success:
  a bcrypt/passlib version incompatibility (pinned `bcrypt==4.0.1`), and
  a Vite/Rolldown `manualChunks` API difference from classic Rollup
  (needs a function, not an object) — both found by actually running the
  install/build/test commands, not assumed to work.
