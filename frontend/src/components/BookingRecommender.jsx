import { motion } from "framer-motion";
import { fmtINR } from "../lib/format";

const CONFIDENCE_COLOR = {
  high: "text-signal-green",
  medium: "text-amber",
  low: "text-text-mute",
};

export default function BookingRecommender({ data }) {
  if (!data) {
    return <div className="bg-panel border border-border rounded-2xl p-5 text-sm text-text-dim">Loading…</div>;
  }
  if (!data.recommended_window) {
    return <div className="bg-panel border border-border rounded-2xl p-5 text-sm text-text-dim">No recommendation available for this route yet.</div>;
  }

  return (
    <motion.div
      key={data.route_code}
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="bg-panel border border-border rounded-2xl p-5"
    >
      <div className="flex gap-6 flex-wrap items-baseline mb-3.5">
        <div>
          <div className="text-[10.5px] uppercase text-text-mute mb-1">Recommended window</div>
          <div className="mono text-xl font-bold">T+{data.recommended_window} days</div>
        </div>
        <div>
          <div className="text-[10.5px] uppercase text-text-mute mb-1">Fare</div>
          <div className="mono text-xl font-bold text-amber">{fmtINR(data.recommended_fare)}</div>
        </div>
        <div>
          <div className="text-[10.5px] uppercase text-text-mute mb-1">Confidence</div>
          <div className={`mono text-base font-bold capitalize ${CONFIDENCE_COLOR[data.confidence]}`}>
            {data.confidence}
          </div>
        </div>
      </div>
      <p className="text-sm leading-relaxed text-text-dim">{data.note}</p>
    </motion.div>
  );
}
