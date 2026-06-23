// ===========================================================================
// Monte Carlo layer — draws per-year real returns from a lognormal calibrated
// to mcMeanReturn / mcStdev, runs the full projection per trial, and reports
// the success rate and percentile balance bands. Captures sequence-of-returns
// risk that the deterministic path cannot.
// ===========================================================================

import type { ModelInput } from "./types";
import { project } from "./projection";

/** Deterministic seeded PRNG (mulberry32) so results are reproducible. */
function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Standard normal via Box-Muller using a uniform source. */
function normal(rng: () => number): number {
  let u = 0,
    v = 0;
  while (u === 0) u = rng();
  while (v === 0) v = rng();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}

/** Lognormal annual real return with arithmetic mean `m` and stdev `s`. */
function drawReturn(rng: () => number, m: number, s: number): number {
  const variance = Math.log(1 + (s * s) / Math.pow(1 + m, 2));
  const sigma = Math.sqrt(variance);
  const mu = Math.log(1 + m) - variance / 2;
  return Math.exp(mu + sigma * normal(rng)) - 1;
}

export interface MonteCarloResult {
  trials: number;
  successRate: number;
  /** Per-age percentile bands of end balance. */
  bands: { age: number; p5: number; p25: number; p50: number; p75: number; p95: number }[];
  /** 5th-percentile terminal balance (honest worst-case estate). */
  terminalP5: number;
  terminalP50: number;
}

export function monteCarlo(m: ModelInput, trials = 1000, seed = 12345): MonteCarloResult {
  const a = m.assumptions;
  const nYears = a.endAge - m.family.currentAge + 1;
  const rng = mulberry32(seed);
  let successes = 0;
  // balancesByYear[i] = array of end balances across trials at year index i.
  const balancesByYear: number[][] = Array.from({ length: nYears }, () => []);

  for (let t = 0; t < trials; t++) {
    const returns = Array.from({ length: nYears }, () => drawReturn(rng, a.mcMeanReturn, a.mcStdev));
    const res = project(m, { returns });
    if (res.survives) successes++;
    res.rows.forEach((row, i) => balancesByYear[i].push(row.endBalance));
  }

  const pct = (arr: number[], p: number): number => {
    const sorted = [...arr].sort((x, y) => x - y);
    const idx = Math.min(sorted.length - 1, Math.max(0, Math.floor((p / 100) * sorted.length)));
    return sorted[idx];
  };

  const bands = balancesByYear.map((arr, i) => ({
    age: m.family.currentAge + i,
    p5: pct(arr, 5),
    p25: pct(arr, 25),
    p50: pct(arr, 50),
    p75: pct(arr, 75),
    p95: pct(arr, 95),
  }));

  return {
    trials,
    successRate: successes / trials,
    bands,
    terminalP5: bands[bands.length - 1].p5,
    terminalP50: bands[bands.length - 1].p50,
  };
}
