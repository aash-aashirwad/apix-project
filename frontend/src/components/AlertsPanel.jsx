import { motion, AnimatePresence } from "framer-motion";
import { fmtINR } from "../lib/format";

export default function AlertsPanel({ data }) {
  if (!data) {
    return <div className="bg-panel border border-border rounded-2xl p-5 text-sm text-text-dim">Loading…</div>;
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="bg-panel border border-border rounded-2xl p-5"
    >
      {data.alert_count === 0 ? (
        <p className="text-sm text-text-dim">
          No routes moving more than 12% day-over-day right now — pricing is within normal booking-curve range across the basket.
        </p>
      ) : (
        <div className="flex flex-col gap-2.5">
          <AnimatePresence>
            {data.alerts.map((a, i) => {
              const isSurge = a.alert_type === "surge";
              return (
                <motion.div
                  key={a.route_code + a.alert_type}
                  initial={{ opacity: 0, x: -12 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.06 }}
                  className={`flex justify-between items-center px-3.5 py-3 rounded-lg ${isSurge ? "bg-signal-redDim" : "bg-signal-greenDim"}`}
                >
                  <div>
                    <div className="mono font-semibold text-sm">
                      {a.route_code}{" "}
                      <span className="text-text-mute font-normal">{a.origin_city} → {a.dest_city}</span>
                    </div>
                    <div className="text-[11.5px] text-text-mute mt-0.5">
                      {isSurge ? "Surge" : "Drop"} detected · {fmtINR(a.yesterday_fare)} → {fmtINR(a.today_fare)}
                    </div>
                  </div>
                  <div className={`mono font-bold text-base ${isSurge ? "text-signal-red" : "text-signal-green"}`}>
                    {isSurge ? "↑" : "↓"} {Math.abs(a.pct_change).toFixed(1)}%
                  </div>
                </motion.div>
              );
            })}
          </AnimatePresence>
        </div>
      )}
    </motion.div>
  );
}
