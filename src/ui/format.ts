export const usd = (n: number, frac = 0): string =>
  n.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: frac, minimumFractionDigits: frac });

/** Compact currency, e.g. $1.4M, $317K. */
export const usdShort = (n: number): string => {
  const abs = Math.abs(n);
  const sign = n < 0 ? "-" : "";
  if (abs >= 1e9) return `${sign}$${(abs / 1e9).toFixed(2)}B`;
  if (abs >= 1e6) return `${sign}$${(abs / 1e6).toFixed(2)}M`;
  if (abs >= 1e3) return `${sign}$${(abs / 1e3).toFixed(0)}K`;
  return `${sign}$${abs.toFixed(0)}`;
};

export const pct = (n: number, frac = 1): string => `${(n * 100).toFixed(frac)}%`;
