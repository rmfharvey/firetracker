# FIRE Tracker — Harvey Family

A local-first retirement-scenario modeling tool. Tweak inputs, toggle housing &
work scenarios, layer in the startup exit, and see whether — and when — you can
retire. All figures are in **today's (real) dollars**. Nothing leaves your
machine; numbers persist in your browser and you can export/import a JSON
snapshot.

## Run it

```bash
npm install
npm run dev      # open http://localhost:5173
```

Other commands:

```bash
npm test         # engine unit tests (verified against the spec's known numbers)
npm run build    # production build
npm run typecheck
```

## What you can do

- **Housing scenarios:** move into the condo · buy a house (sell condo) · buy a
  house + rent the condo.
- **Work scenarios:** full retire · part-time ($60k) · barista (covers 50% of spend).
- **Startup upside:** toggle on, drag the company-exit-valuation slider ($0–$2B),
  pick Lean/Heavy cap-table assumptions, and watch the liquidation **waterfall**
  compute Ross's actual after-tax payout (it's a cliff, not a ramp).
- **Sliders** for move age, stop-work age, real return, and withdrawal rate.
- **Monte Carlo** success rate + fan chart (sequence-of-returns risk).
- **Inputs tab** to update account balances, expenses, real estate, and assumptions
  as your real numbers change over time.

## How the model works (and what it simplifies)

See [`PLAN.md`](PLAN.md) for the full design, the research-driven corrections to
the original spec (the **2026 ACA cliff is back**; Truckee **STR is closed** so
scenario C uses long-term rental), the methodology, and the roadmap.

Research backing the constants lives in [`docs/research/`](docs/research/).

> This is a planning tool, not tax or financial advice. Confirm QSBS specifics and
> the Specter cap table with a CPA — those are the biggest unknowns.
