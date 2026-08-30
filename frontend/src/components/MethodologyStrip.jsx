import { motion } from "framer-motion";

const STEPS = [
  { num: "01 · Collect", title: "Scheduled scraping",
    desc: "Daily automated collection from airline sites and OTAs across a fixed 10-route basket, 5 advance-purchase windows, rate-limited and robots.txt-compliant." },
  { num: "02 · Clean", title: "Cleaning pipeline",
    desc: "Fare decomposition into base fare, taxes, fuel surcharge and convenience fee, sold-out exclusion, and IQR-based outlier fencing per route." },
  { num: "03 · Aggregate", title: "Median aggregation",
    desc: "One robust median fare computed per route per advance-purchase window per day, resilient to single-source pricing noise." },
  { num: "04 · Index", title: "Weighted construction",
    desc: "Traffic-weighted, booking-curve-blended Laspeyres-style index, published daily against a fixed base period of 100." },
];

export function MethodologyStrip() {
  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      {STEPS.map((s, i) => (
        <motion.div
          key={s.num}
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: i * 0.08 }}
          className="bg-panel border border-border rounded-xl p-4.5"
        >
          <div className="mono text-amber text-xs font-bold mb-2.5">{s.num}</div>
          <div className="text-sm font-semibold mb-1.5">{s.title}</div>
          <div className="text-[12.5px] text-text-dim leading-relaxed">{s.desc}</div>
        </motion.div>
      ))}
    </div>
  );
}

const KNOWN_TYPES = {
  "IndiGo Direct": "airline", "Air India Direct": "airline", "Akasa Air Direct": "airline",
  "MakeMyTrip": "ota", "Ixigo": "ota", "Cleartrip": "ota", "EaseMyTrip": "ota",
};

export function SourceList({ sources }) {
  if (!sources) return null;
  return (
    <div className="bg-panel border border-border rounded-2xl p-5 flex flex-wrap gap-2.5">
      {sources.map((s) => {
        const type = KNOWN_TYPES[s.name] || "ota";
        return (
          <div key={s.name} className="flex items-center gap-2 bg-navy-1 border border-border rounded-lg px-3.5 py-2.5 text-[12.5px]">
            <span className={`text-[9.5px] uppercase tracking-wide px-1.5 py-0.5 rounded font-bold ${
              type === "airline" ? "bg-amber-dim text-amber" : "bg-signal-greenDim text-signal-green"
            }`}>
              {type}
            </span>
            {s.name} <span className="text-text-mute">· {s.count.toLocaleString()} quotes</span>
          </div>
        );
      })}
    </div>
  );
}
