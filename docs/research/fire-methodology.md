# FIRE Projection Engine — Methodology Cheat-Sheet

*Applied directly in `src/engine`. Summary of the methodology research.*

## 1. Model in REAL (today's-dollar) terms
- One real-return knob (~7% deterministic). Expenses flat in real terms.
- Every growth rate is a REAL (above-inflation) rate. A line that only tracks CPI has 0% real growth.
- The one legitimate real-excess input: healthcare growing faster than CPI (~1.5–2.5% real). The spec's "3% above CPI" is a real rate — fine; do NOT also inflate it by CPI (double counting).

## 2. Safe withdrawal rate
- 4% rule = Bengen/Trinity, calibrated to a **30-year** horizon and US history. It's an *initial* withdrawal grown with inflation, i.e. 25× expenses.
- This family retires ~44 → **~46-year horizon**, where the safe rate is closer to **3.25–3.5% (≈28–31×)**. Don't hardcode 25×; expose SWR as an input (default 3.5% recommended for the long horizon, 4% for headline comparison).
- Compute BOTH: the headline multiple target (the finish-line gate) AND a year-by-year depletion sim (the truth check, captures lumpy cash flows: mortgage payoff, healthcare, startup exit, Social Security).

## 3. Sequence-of-returns risk
- A flat constant-return path has zero sequence risk by construction and will overstate safety.
- Add a lognormal Monte Carlo: per-year real return drawn from LogNormal calibrated to ~**5% mean / ~12% sd** (5% is the conservative MC mean vs the 7% deterministic). Run 1,000–10,000 trials; report **success rate** (% surviving to 90) and percentile balance bands.

## 4. Withdrawal ordering (early retirement)
1. **Taxable** first (often 0% LTCG bracket; let tax-advantaged compound).
2. **Tax-deferred (Trad)** — ordinary income; also the source for Roth conversions. Fill low brackets.
3. **Roth** last — tax-free, no RMDs; preserve for late life/heirs.
4. **HSA** — qualified medical only (stealth medical-Roth).

## 5. Pre-59.5 access (retire at 44)
- Roth conversion ladder (5-year seasoning per tranche) — primary bridge.
- Roth contribution basis (withdrawable anytime).
- 72(t)/SEPP (locked, formula-fixed).
- Rule of 55 (doesn't help at 44).
- HSA for medical; taxable brokerage always available.
- Practical: live off taxable + Roth basis + HSA for years 1–5 while the conversion ladder seasons.

## 6. Top modeling errors to avoid
1. Double-counting inflation (real returns + CPI-inflated expenses).
2. Counting Trad 401k at full face — it's pre-tax; net it down.
3. Adding an inflation cushion on top of a 25× target (the rule already bakes inflation in).
4. Treating illiquid/uncertain assets (startup equity, home equity) as spendable.
5. Reporting only the deterministic path as the verdict (ignoring sequence risk).
6. Ignoring lumpy cash flows (mortgage payoff, healthcare pre-Medicare, SS, RMDs at 73+).
7. Hand-waving pre-59.5 access.
8. Tax-naive withdrawal ordering.

## 7. Outputs that matter most
1. Portfolio-value-vs-age curve (the spine) with zero line + earliest FIRE-target age.
2. Can-we-retire flag + FIRE date.
3. Surplus/gap to target (today's dollars).
4. Monte Carlo success rate + fan chart (5th/25th/50th/95th percentile bands).
5. Sensitivity / tornado on spend, real return, retirement age.
