import { useState, useEffect } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell } from "recharts";
import { motion } from "framer-motion";
import { endpoints } from "../lib/api";
import { fmtINR } from "../lib/format";

export default function ElasticityChart({ routes, onRouteChange }) {
  const [selected, setSelected] = useState(null);
  const [curve, setCurve] = useState([]);

  const activeRoute = selected || routes?.[0]?.code;

  useEffect(() => {
    if (!activeRoute) return;
    endpoints.elasticity(activeRoute).then((r) => setCurve(r.data.curve));
    onRouteChange?.(activeRoute);
  }, [activeRoute, onRouteChange]);

  const data = curve.map((c) => ({ label: `T+${c.advance_purchase_days}`, fare: c.median_fare }));

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="bg-panel border border-border rounded-2xl p-5"
    >
      <div className="flex gap-2 flex-wrap mb-4">
        {routes?.map((r) => (
          <button
            key={r.code}
            onClick={() => setSelected(r.code)}
            className={`mono text-xs px-3 py-1.5 rounded-full border transition-colors
              ${activeRoute === r.code
                ? "bg-amber-dim border-amber text-amber"
                : "border-border text-text-dim hover:border-amber hover:text-amber"}`}
          >
            {r.code}
          </button>
        ))}
      </div>
      <div style={{ height: 280 }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <CartesianGrid stroke="#1A2438" vertical={false} />
            <XAxis dataKey="label" tick={{ fill: "#9AA6BC", fontSize: 11, fontFamily: "JetBrains Mono" }}
                   axisLine={false} tickLine={false} />
            <YAxis tick={{ fill: "#5A6785", fontSize: 10, fontFamily: "JetBrains Mono" }}
                   axisLine={false} tickLine={false}
                   tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`} width={44} />
            <Tooltip
              contentStyle={{ background: "#121B2E", border: "1px solid #243252", borderRadius: 8 }}
              formatter={(v) => [fmtINR(v), "Median fare"]}
            />
            <Bar dataKey="fare" radius={[4, 4, 0, 0]} maxBarSize={46}>
              {data.map((_, i) => <Cell key={i} fill="#F5A623" />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </motion.div>
  );
}
