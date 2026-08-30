# APIx dashboard — React + Three.js

A real multi-file frontend, not a single HTML file: Vite + React 19 +
Tailwind CSS + Framer Motion + React Three Fiber (Three.js) + Recharts.

## Stack, and why each piece is there

| Tool | Why |
|---|---|
| **Vite + React** | Fast dev server, real component architecture, production-grade build/bundling |
| **Tailwind CSS** | Design tokens (navy/amber palette) as a config, not hand-rolled CSS |
| **Framer Motion** | Real entrance animations, staggered reveals, the split-flap digit flip |
| **React Three Fiber + drei** | Genuine 3D — see below, not decoration |
| **Recharts** | Trend line + elasticity bar chart |
| **Axios + JWT interceptor** | Talks to the backend's real auth system |

## The 3D visual is not decorative

`src/three/FlightPathGlobe.jsx` renders APIx's **actual 10-city route
basket** as animated flight arcs with particles traveling along each
route, using real (approximate) lat/lon coordinates projected onto a
plane. It's a genuine data visualization of the project's own basket —
if the basket changes in `backend/app/basket.py`, this component would
need the same routes updated to stay accurate. It sits behind the hero
index panel at reduced opacity and is lazy-loaded (`React.lazy`) so it
doesn't block the initial dashboard paint.

## Project structure

```
src/
├── components/       # Header, Ticker, SplitFlapIndex, TrendChart,
│                      Heatmap, ElasticityChart, AlertsPanel,
│                      BookingRecommender, CpiSimulator,
│                      ValidationPanels, AdminLogin, Section,
│                      MethodologyStrip
├── three/
│   └── FlightPathGlobe.jsx   # the real 3D route visualization
├── lib/
│   ├── api.js         # axios client + JWT interceptor + endpoint map
│   └── format.js      # currency/percent formatting helpers
└── App.jsx             # assembles everything
```

## Run locally

```bash
npm install
cp .env.example .env    # then edit VITE_API_BASE if your backend isn't on :8811
npm run dev
```

Opens at `http://localhost:5173`, talking to whatever `VITE_API_BASE`
points to (default `http://localhost:8811`).

## Build for production

```bash
npm run build
```

Output goes to `dist/`. Verified during this project's build process:
compiles cleanly with proper code-splitting — three.js, recharts, and
framer-motion are each in their own vendor chunk, so the ~900KB three.js
bundle only loads when the lazy-loaded 3D component actually mounts, not
on initial page load.

**Note on this Vite version:** it builds on Rolldown rather than classic
Rollup. If you add more manual chunking in `vite.config.js`,
`manualChunks` must be a **function**, not an object map — the object
form (common in older Vite/Rollup tutorials) fails the build. This was
caught by actually running the build during development, not assumed.

## Admin login

The dashboard includes a real admin login (top-right "Admin login"
button) that authenticates against the backend's JWT system
(`backend/app/auth.py`). Logging in lets you manually trigger a
collection run from the UI. Default credentials come from the backend's
`APIX_ADMIN_USERNAME` / `APIX_ADMIN_PASSWORD` environment variables (or
a generated one-time password logged to the backend's console on first
boot if unset — check the Render logs).

## Deploy free-tier (Vercel)

1. Push this repo to GitHub (see `../DEPLOYMENT_GUIDE.md` at the project root).
2. On Vercel: **Add New → Project** → select the repo.
3. **Root Directory:** `frontend`
4. **Framework Preset:** Vite (Vercel auto-detects this)
5. **Environment Variables:** add `VITE_API_BASE` = your deployed Render backend URL
6. Deploy.

Vercel will run `npm run build` and serve the `dist/` output automatically
— no manual build-command configuration needed once the framework preset
is detected.
