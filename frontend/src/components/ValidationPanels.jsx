import { motion } from "framer-motion";

export function DgcaPanel({ data }) {
  if (!data) return <div className="bg-panel border border-border rounded-2xl p-5 text-sm text-text-dim">Loading…</div>;
  if (data.error) return <div className="bg-panel border border-border rounded-2xl p-5 text-sm text-text-dim">Not enough index history yet.</div>;

  const cls = data.within_tolerance ? "text-signal-green" : "text-signal-red";

  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
      className="bg-panel border border-border rounded-2xl p-5">
      <div className="display text-sm font-semibold mb-1">DGCA backtest</div>
      <div className="text-xs text-text-mute mb-4">Directional comparison, not exact reconciliation</div>
      <div className="flex gap-6 flex-wrap mb-3.5">
        <Stat label="DGCA reference" value={`${data.reference_pct_change}%`} />
        <Stat label="APIx implied" value={`${data.apix_pct_change}%`} accent />
        <Stat label="Difference" value={`${data.absolute_difference_points} pts`} className={cls} />
      </div>
      <p className="text-sm leading-relaxed text-text-dim">{data.caveat}</p>
      <p className="mt-2 text-[11.5px] text-text-mute">
        Source: <a href={data.source_url} target="_blank" rel="noopener noreferrer" className="text-text-dim hover:text-amber underline">{data.source}</a>
      </p>
    </motion.div>
  );
}

export function CpiComparisonPanel({ data }) {
  if (!data) return <div className="bg-panel border border-border rounded-2xl p-5 text-sm text-text-dim">Loading…</div>;

  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
      className="bg-panel border border-border rounded-2xl p-5">
      <div className="display text-sm font-semibold mb-1">CPI augmentation comparison</div>
      <div className="text-xs text-text-mute mb-4">APIx vs MoSPI's Transport division index</div>
      <div className="flex gap-6 flex-wrap mb-3.5">
        <div>
          <div className="text-[10.5px] uppercase text-text-mute mb-1">CPI Transport index</div>
          <div className="mono text-xl font-bold">{data.cpi_transport_index}</div>
          <div className="text-[11px] text-text-mute mt-0.5">
            as of {data.cpi_as_of} {data.cpi_is_live ? "· live" : "· cached"}
          </div>
        </div>
        <Stat label="Transport YoY inflation" value={`${data.cpi_transport_inflation_yoy}%`} />
        <Stat label="APIx change from base" value={`${data.apix_pct_change_from_base}%`} accent />
      </div>
      <p className="text-sm leading-relaxed text-text-dim">{data.interpretation}</p>
      {data.cpi_data_note && <p className="mt-2 text-[11.5px] text-text-mute">{data.cpi_data_note}</p>}
    </motion.div>
  );
}

function Stat({ label, value, accent, className }) {
  return (
    <div>
      <div className="text-[10.5px] uppercase text-text-mute mb-1">{label}</div>
      <div className={`mono text-xl font-bold ${accent ? "text-amber" : ""} ${className || ""}`}>{value}</div>
    </div>
  );
}
