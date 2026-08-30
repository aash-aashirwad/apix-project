import { useEffect, useState, Suspense, lazy } from "react";
import { motion } from "framer-motion";

import Header from "./components/Header";
import Ticker from "./components/Ticker";
import SplitFlapIndex from "./components/SplitFlapIndex";
import TrendChart from "./components/TrendChart";
import Heatmap from "./components/Heatmap";
import ElasticityChart from "./components/ElasticityChart";
import AlertsPanel from "./components/AlertsPanel";
import BookingRecommender from "./components/BookingRecommender";
import CpiSimulator from "./components/CpiSimulator";
import { DgcaPanel, CpiComparisonPanel } from "./components/ValidationPanels";
import Section from "./components/Section";
import { MethodologyStrip, SourceList } from "./components/MethodologyStrip";
import { endpoints } from "./lib/api";
import { fmtPct } from "./lib/format";

const FlightPathGlobe = lazy(() => import("./three/FlightPathGlobe"));

export default function App() {
  const [latest, setLatest] = useState(null);
  const [series, setSeries] = useState([]);
  const [heatmap, setHeatmap] = useState([]);
  const [routes, setRoutes] = useState([]);
  const [summary, setSummary] = useState(null);
  const [dgca, setDgca] = useState(null);
  const [cpi, setCpi] = useState(null);
  const [alerts, setAlerts] = useState(null);
  const [booking, setBooking] = useState(null);
  const [selectedRoute, setSelectedRoute] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([
      endpoints.latest(),
      endpoints.timeseries(45),
      endpoints.heatmap(),
      endpoints.routes(),
      endpoints.quotesSummary(),
    ])
      .then(([l, s, h, r, sum]) => {
        setLatest(l.data);
        setSeries(s.data);
        setHeatmap(h.data.routes);
        setRoutes(r.data);
        setSummary(sum.data);
      })
      .catch(() => setError(true));

    endpoints.dgcaBacktest().then((r) => setDgca(r.data)).catch(() => setDgca({ error: true }));
    endpoints.cpiComparison().then((r) => setCpi(r.data)).catch(() => {});
    endpoints.activeAlerts().then((r) => setAlerts(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    if (selectedRoute) {
      endpoints.bestTimeToBook(selectedRoute).then((r) => setBooking(r.data)).catch(() => {});
    }
  }, [selectedRoute]);

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center px-6">
        <div className="bg-panel border border-border rounded-2xl p-10 text-center max-w-md">
          <div className="display text-lg mb-2">Can't reach the APIx API</div>
          <div className="text-text-dim text-sm">
            Set <code className="mono bg-navy-0 px-1.5 py-0.5 rounded">VITE_API_BASE</code> in your
            environment, or run the backend locally on port 8811.
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen">
      <Ticker routes={heatmap} />
      <Header lastUpdated={latest?.index_date} />

      <div className="max-w-6xl mx-auto px-6 pt-7 relative">
        <div className="grid grid-cols-1 lg:grid-cols-[1.15fr_0.85fr] gap-6 items-stretch">
          {/* Hero index panel with 3D flight-route visual behind it */}
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="relative bg-panel border border-border rounded-2xl p-7 overflow-hidden min-h-[340px]"
          >
            <div className="absolute inset-0 opacity-40 pointer-events-none">
              <Suspense fallback={null}>
                <FlightPathGlobe />
              </Suspense>
            </div>
            <div className="relative z-10">
              <div className="text-[11.5px] uppercase tracking-wide text-text-mute font-semibold mb-3.5">
                Today's national airfare price index
              </div>
              <SplitFlapIndex value={latest?.apix_value} />
              <div className="flex items-baseline gap-3.5 mt-4 flex-wrap">
                <span className="text-[12.5px] text-text-mute">points · base period = 100.00</span>
                {latest && (
                  <>
                    <ChangePill value={latest.pct_change_dod} suffix="d/d" />
                    <ChangePill value={latest.pct_change_mom} suffix="m/m" />
                  </>
                )}
              </div>
              <div className="grid grid-cols-3 gap-px bg-border rounded-lg overflow-hidden mt-6 border border-border">
                <StatCell label="Routes tracked" value={latest?.routes_covered ?? "—"} />
                <StatCell label="Quotes / day" value={latest?.total_quotes_used?.toLocaleString() ?? "—"} />
                <StatCell label="Sources polled" value={summary?.sources?.length ?? "—"} />
              </div>
            </div>
          </motion.div>

          <TrendChart series={series} />
        </div>

        <Section eyebrow="Sector-wise view" title="Route heatmap"
          description="Latest median fare per basket route, weighted by DGCA passenger-traffic share, with week-on-week movement.">
          <Heatmap routes={heatmap} />
        </Section>

        <Section eyebrow="Live monitoring" title="Fare surge & drop alerts"
          description='Routes moving >12% day-over-day against their own booking-curve baseline — the "200-400% swing" behaviour the PS itself flags, caught automatically.'>
          <AlertsPanel data={alerts} />
        </Section>

        <Section eyebrow="Booking behaviour" title="Lead-time elasticity curve"
          description="How fare changes with advance-purchase window, per route.">
          <ElasticityChart routes={routes} onRouteChange={setSelectedRoute} />
        </Section>

        <Section eyebrow="Traveller tool" title="Best time to book"
          description="Is the selected route's current fare genuinely cheap right now, versus its own 30-day average?">
          <BookingRecommender data={booking} />
        </Section>

        <Section eyebrow="The core mechanism" title="CPI contribution simulator"
          description="NSO's Feb 2026 CPI series added airfare as a named Transport-division item, but hasn't published its item-level weight. Adjust the assumed share to see the implied effect on all-India CPI.">
          <CpiSimulator />
        </Section>

        <Section eyebrow="Ground truth" title="Validation against official data"
          description="Checked against the real DGCA airfare figure and MoSPI's own published CPI Transport division index.">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <DgcaPanel data={dgca} />
            <CpiComparisonPanel data={cpi} />
          </div>
        </Section>

        <Section eyebrow="Under the hood" title="How the index is built">
          <MethodologyStrip />
        </Section>

        <Section eyebrow="Data provenance" title="Sources polled">
          <SourceList sources={summary?.sources} />
        </Section>

        <footer className="border-t border-border-soft mt-14 py-7 text-center">
          <p className="text-[11.5px] text-text-mute">
            APIx — built for SIH26056 · Data Informatics &amp; Innovation Division, MoSPI · Reference dataset:{" "}
            <a href="https://esankhyiki.mospi.gov.in" target="_blank" rel="noopener noreferrer" className="text-text-dim hover:text-amber">
              esankhyiki.mospi.gov.in
            </a>
          </p>
        </footer>
      </div>
    </div>
  );
}

function ChangePill({ value, suffix }) {
  const isUp = value >= 0;
  return (
    <span className={`mono font-semibold text-sm px-2.5 py-1 rounded-md ${
      isUp ? "bg-signal-redDim text-signal-red" : "bg-signal-greenDim text-signal-green"
    }`}>
      {fmtPct(value)} {suffix}
    </span>
  );
}

function StatCell({ label, value }) {
  return (
    <div className="bg-navy-1 px-4 py-3.5">
      <div className="text-[10.5px] uppercase tracking-wide text-text-mute mb-1.5">{label}</div>
      <div className="mono text-lg font-semibold">{value}</div>
    </div>
  );
}
