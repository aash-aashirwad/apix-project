import { motion } from "framer-motion";
import AdminLogin from "./AdminLogin";

export default function Header({ lastUpdated, onAuthChange }) {
  return (
    <motion.header
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="max-w-6xl mx-auto px-6 pt-9 pb-2 flex justify-between items-start flex-wrap gap-4"
    >
      <div className="flex items-center gap-3">
        <div className="w-9 h-9 border border-amber rounded-md flex items-center justify-center mono font-bold text-amber text-[13px] flex-shrink-0">
          Ax
        </div>
        <div>
          <div className="display font-semibold text-lg tracking-tight">
            APIx <span className="text-text-mute font-normal">/ Airfare Price Index</span>
          </div>
          <div className="text-[11.5px] text-text-mute mt-px">
            SIH26056 · Ministry of Statistics &amp; Programme Implementation (MoSPI)
          </div>
        </div>
      </div>
      <div className="flex items-center gap-2 flex-wrap">
        <span className="text-[11px] px-2.5 py-1.5 rounded-full border border-border text-text-dim flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-signal-green animate-pulse-slow" />
          Live collection engine
        </span>
        <span className="text-[11px] px-2.5 py-1.5 rounded-full border border-border text-text-dim">
          {lastUpdated ? `Last run ${lastUpdated}` : "Last run —"}
        </span>
        <AdminLogin onAuthChange={onAuthChange} />
      </div>
    </motion.header>
  );
}
