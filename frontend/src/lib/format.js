export function fmtINR(n) {
  if (n === null || n === undefined) return "—";
  return "\u20b9" + Math.round(n).toLocaleString("en-IN");
}

export function fmtPct(n, decimals = 2) {
  if (n === null || n === undefined) return "—";
  const s = n >= 0 ? "+" : "";
  return s + n.toFixed(decimals) + "%";
}
