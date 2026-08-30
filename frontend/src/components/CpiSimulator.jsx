import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { endpoints } from "../lib/api";

export default function CpiSimulator() {
  const [share, setShare] = useState(8);
  const [data, setData] = useState(null);

  useEffect(() => {
    endpoints.cpiSimulation(share).then((r) => setData(r.data)).catch(() => {});
  }, [share]);

  return (
    <div className="bg-panel border border-border rounded-2xl p-5">
      <div className="flex items-center gap-3.5 mb-4 flex-wrap">
        <label className="text-xs text-text-dim">Assumed air-travel share of Transport division:</label>
        <input
          type="range" min="1" max="30" value={share}
          onChange={(e) => setShare(Number(e.target.value))}
          className="w-44 accent-amber"
        />
        <span className="mono text-amber font-semibold">{share}%</span>
      </div>

      {!data ? (
        <div className="text-sm text-text-dim">Loading…</div>
      ) : (
        <motion.div key={share} initial={{ opacity: 0.4 }} animate={{ opacity: 1 }} transition={{ duration: 0.25 }}>
          <div className="flex gap-6 flex-wrap mb-3.5">
            <div>
              <div className="text-[10.5px] uppercase text-text-mute mb-1">APIx change</div>
              <div className="mono text-xl font-bold">{data.apix_pct_change_input}%</div>
            </div>
            <div>
              <div className="text-[10.5px] uppercase text-text-mute mb-1">Implied CPI effect</div>
              <div className="mono text-xl font-bold text-amber">
                {data.implied_overall_cpi_contribution_pct_points > 0 ? "+" : ""}
                {data.implied_overall_cpi_contribution_pct_points} pts
              </div>
            </div>
          </div>
          <p className="text-sm leading-relaxed text-text-dim">{data.interpretation}</p>
          <p className="mt-2.5 text-[11.5px] text-text-mute">{data.methodology_note}</p>
        </motion.div>
      )}
    </div>
  );
}
