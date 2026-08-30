import { motion } from "framer-motion";
import { fmtINR, fmtPct } from "../lib/format";

export default function Heatmap({ routes }) {
  if (!routes || routes.length === 0) return null;
  const maxFare = Math.max(...routes.map((r) => r.avg_fare));

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="bg-panel border border-border rounded-2xl p-5"
    >
      <table className="w-full text-sm border-collapse">
        <thead>
          <tr>
            {["Route", "Basket weight", "Median fare", "Relative level", "7-day change"].map((h) => (
              <th key={h} className="text-left text-[10.5px] uppercase tracking-wide text-text-mute font-semibold px-2.5 py-2 border-b border-border">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {routes.map((r) => {
            const pct = Math.max(6, Math.round((r.avg_fare / maxFare) * 100));
            const isUp = r.wow_change_pct >= 0;
            return (
              <tr key={r.route_code} className="border-b border-border-soft last:border-none">
                <td className="px-2.5 py-3">
                  <div className="mono font-semibold text-[12.5px]">{r.route_code}</div>
                  <div className="text-[11px] text-text-mute mt-0.5">{r.origin_city} → {r.dest_city}</div>
                </td>
                <td className="px-2.5 py-3 mono text-text-dim">{(r.weight * 100).toFixed(0)}%</td>
                <td className="px-2.5 py-3 mono font-semibold">{fmtINR(r.avg_fare)}</td>
                <td className="px-2.5 py-3 min-w-[140px]">
                  <div className="h-[5px] w-full bg-navy-0 rounded overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${pct}%` }}
                      transition={{ duration: 0.8, ease: "easeOut" }}
                      className="h-full bg-amber rounded"
                    />
                  </div>
                </td>
                <td className={`px-2.5 py-3 mono text-xs font-semibold ${isUp ? "text-signal-red" : "text-signal-green"}`}>
                  {fmtPct(r.wow_change_pct, 1)}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </motion.div>
  );
}
