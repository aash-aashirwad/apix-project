import { fmtINR } from "../lib/format";

export default function Ticker({ routes }) {
  if (!routes || routes.length === 0) {
    return <div className="h-[38px] bg-navy-1 border-b border-border-soft" />;
  }

  const doubled = [...routes, ...routes];

  return (
    <div className="relative h-[38px] bg-navy-1 border-b border-border-soft overflow-hidden flex items-center">
      <div className="pointer-events-none absolute inset-y-0 left-0 w-16 z-10 bg-gradient-to-r from-navy-1 to-transparent" />
      <div className="pointer-events-none absolute inset-y-0 right-0 w-16 z-10 bg-gradient-to-l from-navy-1 to-transparent" />
      <div className="flex gap-10 whitespace-nowrap animate-ticker pl-[100%]">
        {doubled.map((r, i) => {
          const isUp = r.wow_change_pct >= 0;
          return (
            <span key={i} className="mono text-[12.5px] text-text-dim inline-flex items-center gap-2">
              <b className="text-text font-semibold">{r.route_code}</b>
              {fmtINR(r.avg_fare)}
              <span className={isUp ? "text-signal-red" : "text-signal-green"}>
                {isUp ? "↑" : "↓"} {Math.abs(r.wow_change_pct).toFixed(1)}%
              </span>
            </span>
          );
        })}
      </div>
    </div>
  );
}
