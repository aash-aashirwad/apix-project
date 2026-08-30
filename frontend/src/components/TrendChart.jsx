import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { motion } from "framer-motion";

export default function TrendChart({ series }) {
  const data = (series || []).map((d) => ({ date: d.date.slice(5), apix: d.apix }));

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="bg-panel border border-border rounded-2xl p-6 flex flex-col h-full"
    >
      <div className="display text-sm font-semibold mb-1">45-day index trend</div>
      <div className="text-xs text-text-mute mb-4">Daily APIx value, traffic-weighted fixed basket</div>
      <div className="flex-1 min-h-[220px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid stroke="#1A2438" vertical={false} />
            <XAxis dataKey="date" tick={{ fill: "#5A6785", fontSize: 10, fontFamily: "JetBrains Mono" }}
                   axisLine={false} tickLine={false} interval="preserveStartEnd" minTickGap={30} />
            <YAxis tick={{ fill: "#5A6785", fontSize: 10, fontFamily: "JetBrains Mono" }}
                   axisLine={false} tickLine={false} width={40} />
            <Tooltip
              contentStyle={{ background: "#121B2E", border: "1px solid #243252", borderRadius: 8 }}
              labelStyle={{ color: "#E8ECF3" }}
              formatter={(v) => [`APIx ${v.toFixed(2)}`, ""]}
            />
            <Line type="monotone" dataKey="apix" stroke="#F5A623" strokeWidth={2}
                  dot={false} activeDot={{ r: 4 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </motion.div>
  );
}
