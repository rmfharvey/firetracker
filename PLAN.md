# FIRE Tracker — Plan & Build Notes

*Written overnight, June 22–23, 2026. You asked for a plan in the morning — but
since the spec was already detailed and you delegated full autonomy, I went ahead
and **built a working v1** as well. This document is the plan: what I built, the
decisions I made, what the research changed, what's simplified, and where to take
it next. Read this first, then run `npm install && npm run dev`.*

---

## TL;DR

- **There's a working app.** `npm install && npm run dev` → http://localhost:5173. Built, type-checked, 23 engine tests passing, verified in-browser.
- **Two findings from research materially change the original spec** (details below):
  1. **The 2026 ACA subsidy cliff is BACK.** Enhanced subsidies expired 12/31/2025. Above ~$128,600 MAGI (family of 4) you get **$0** subsidy. The spec assumed an enhanced-subsidy world. The model bakes in the cliff (toggleable if Congress reverses it).
  2. **Truckee short-term rentals are effectively closed** (1,255-permit cap is full). Scenario C ("rent the condo") is modeled on **long-term** rental (~$3,200/mo gross), and a leveraged condo is roughly **cash-neutral** — its value is equity build-up, not income.
- **The engine reproduces your spec's known numbers** — the liquidation waterfall (Lean $250M→~$970K, Heavy $500M→~$1.45M), the FIRE targets ($3.4M / $1.7M / $1.9M condo), and the home-sale proceeds (~$427K / ~$317K). That's the confidence check that the math is right.
- **Headline result, unchanged from your spec's intuition:** the **condo + part-time** path is the safety net (works without the startup); **buy-house + full-retire** needs the startup to hit a large (~$1B+) exit. The startup is upside, not a base case.

---

## What I built

A local-first React + TypeScript app. No backend, no accounts, nothing leaves your
machine. Your numbers live in the browser (localStorage) and you can export/import
a JSON snapshot (commit it to this git repo if you want versioned history of your
financial picture over time).

**Four tabs:**
- **Dashboard** — net worth, projected portfolio at the move, "survives to 90?" flag, Monte Carlo success rate, estate at 90 (base vs with-startup), and FIRE-target progress bars for the current housing scenario.
- **Projection** — the year-by-year table (age 37→90): income, rental, housing, healthcare, ACA subsidy, one-time inflows, withdrawals, taxes, MAGI, end balance. Milestones highlighted.
- **Startup waterfall** — the cliff chart: Ross's after-CA-tax payout vs company exit valuation, Lean vs Heavy, with the preference-stack cliffs marked.
- **Inputs** — edit every account balance, expense, property, rental, and assumption. This is where you update numbers periodically.

**Always-on scenario controls** (left sidebar): housing (3 options), work (3 options),
move age, stop-work age, real return, withdrawal rate, and the startup toggle +
exit-valuation slider + Lean/Heavy + exit year.

### Core design principle (from your spec): base plan first, startup as overlay
Every view computes the **base plan (startup = $0)** as the primary track — the
plan that must work on its own — and layers the startup on top as upside. The
portfolio chart draws the base line solid; the startup line is a purple overlay
when toggled on. The waterfall computes the *actual* payout after the preference
stack, not a naive multiple.

---

## Research-driven corrections to the original spec

Full notes in [`docs/research/`](docs/research/). The three agents covered 2026
tax/ACA, Truckee real estate, and FIRE methodology.

### 1. ACA — the cliff is back (the big one)
The ARPA/IRA enhanced premium tax credits **expired Dec 31, 2025** and, as of June
2026, have not been extended (a House extension stalled in the Senate). For 2026:
- Above **400% FPL = $128,600 MAGI** (family of 4) → **$0** subsidy. Hard cliff.
- Below it, subsidies revert to the pre-ARPA sliding scale; subsidized premiums roughly **double** vs the enhanced years.
- **Why it matters:** keeping MAGI under $128,600 is now a *cliff* decision worth ~$25–45k/yr in premiums, not a soft optimization. The QSBS exit gain is *excluded* from MAGI — so you can take a multi-million-dollar tax-free-federal exit and still hold subsidies that year. The model has an `acaEnhancedSubsidies` toggle (Inputs tab) to flip back if the law changes.

### 2. Truckee rental (scenario C) — long-term only, ~cash-neutral
- **STR is closed to new owners** — Truckee's 1,255-permit cap is full; many HOAs ban STRs anyway. Do not model scenario C on vacation-rental income.
- Long-term rent for a ~$605k condo: **~$2,800–$3,800/mo** (hinges on 2BR vs 3BR — verify with a local PM). The model uses $3,200.
- With its **existing mortgage**, the condo rental is roughly **cash-neutral**. The real return in scenario C is equity build-up + appreciation, set against the opportunity cost of ~$353k tied up at a modest yield vs a 6.5% mortgage on the new house.
- **Section 121 tax trap:** if you keep the condo as a rental, you must **sell within ~3 years of moving out** to keep the up-to-$500k married primary-residence gains exclusion. Hold longer → future appreciation becomes taxable + depreciation recapture.

### 3. Methodology — what the engine does
- **Everything in real (today's) dollars**, one real-return knob. Avoids the classic double-counting-inflation bug. Healthcare gets a real *excess* growth rate on top.
- **Horizon-adjusted SWR:** the 4% rule is a 30-year number. You're looking at ~46 years, where ~3.25–3.5% is safer. Default is **3.5%** (slider lets you compare 4%). This is why the tool's headline targets are a bit higher than your spec's 4%-based numbers — deliberately more conservative.
- **Year-by-year depletion sim** (the truth check) *plus* the headline 25×-style target (the finish-line gate).
- **Monte Carlo** (lognormal, ~5% mean / 12% sd, 500 trials, seeded for reproducibility) for sequence-of-returns risk and a success rate.
- **Account-aware withdrawals:** four buckets (taxable / trad / Roth / HSA), drawn HSA-for-medical → taxable → trad → Roth, with trad taxed as ordinary income and taxable gains at 0%/15% LTCG depending on the year's taxable income.

---

## How the engine is structured

Pure, UI-free, fully tested — `src/engine/`:

| File | Responsibility |
|---|---|
| `types.ts` | All input/output types + the modeling convention (real dollars). |
| `defaults.ts` | Your numbers, seeded from the spec + research. The starting snapshot. |
| `waterfall.ts` | Startup liquidation waterfall (the nonlinear cliff). |
| `tax.ts` | ACA subsidy (2026 cliff), trad/LTCG/rental tax, age-banded healthcare. |
| `housing.ts` | Mortgage amortization, sale proceeds, per-scenario housing cost, the move cash event. |
| `projection.ts` | The year-by-year engine (ages 37→90) with the account buckets. |
| `fireTargets.ts` | Headline FIRE target numbers per housing × work. |
| `montecarlo.ts` | Seeded lognormal Monte Carlo + percentile bands. |
| `index.ts` | Re-exports + the waterfall curve for the cliff chart. |

`src/ui/` is the React layer; `src/state/store.ts` is persistence. The engine has
no React dependency, so it's trivial to unit-test and could be reused in a CLI or
notebook later.

**Verification:** `npm test` — 23 tests, all green. They pin the waterfall against
your spec's table, the FIRE targets against your spec's numbers (at 4% SWR), the
home-sale proceeds, and projection invariants (condo+part-time survives; buy-house
is weaker; a $100M exit adds nothing; a $1B exit helps). I also drove it in a real
browser and confirmed the dashboard, charts, and waterfall render.

---

## What's modeled — and what's simplified (be honest about this)

**Modeled:** accumulation phase with contributions; the move (sell SM, pay off / roll
equity, buy house, keep+rent condo); three housing × three work scenarios; age-banded
ACA healthcare with the 2026 cliff and subsidy; Medicare transition; HSA-funds-medical;
account-type-aware withdrawal ordering and taxes; QSBS-aware startup exit with the
liquidation waterfall and CA tax; Monte Carlo; optional Social Security.

**Simplified (intentionally, for a v1 planning tool):**
- **Taxes are blended-effective, not bracket-by-bracket.** Trad withdrawals use a single effective ordinary rate; LTCG is 0% or 15% by a taxable-income threshold. Good enough to see the levers; not a tax return.
- **MAGI ↔ subsidy ↔ withdrawals** are resolved with a short fixed-point iteration each year. Converges, but it's an approximation.
- **Real estate after the move is held flat in real terms** for the terminal-estate figure (no Truckee appreciation modeled, no condo-mortgage paydown schedule tracked separately — the condo's P&I is folded into the rental "owner carry").
- **Roth conversion ladder is not yet an explicit optimizer** — the ages 55–64 window is the right place for it (see roadmap). Today the engine just draws in the standard order.
- **No RMDs at 73+** yet (minor at these balances/ages, but should be added).
- **Down payment = rolled home equity.** Buy-house rolls both homes' equity; rent-condo rolls only the SM equity (so it finances more and costs more monthly). This is realistic and makes the scenarios genuinely differ.
- **Summitry** is shown in net worth but excluded from the projection (immaterial at $52k).
- **Pre-move savings** is a single editable "contributions/yr" number (~$70k), since you're "roughly breaking even" otherwise. Ross's salary isn't in the spec — if you add it and a real savings rate, the accumulation phase gets sharper.

None of these change the headline conclusions; they affect precision. They're all
flagged in code comments and listed here so you know exactly what to trust.

---

## Roadmap — where to take it next

Roughly in priority order. Each is a self-contained next session.

1. **Plug in the real Specter cap table.** The three facts that collapse the uncertainty (below) turn Lean/Heavy guesses into a single real curve. This is the highest-leverage input by far.
2. **Tax optimization view.** A dedicated tab: year-by-year MAGI budget vs the $128,600 cliff, max-sellable-at-0%-LTCG, ACA subsidy status, and an explicit **Roth-conversion-ladder planner** for ages 55–64. The spec calls for this and the data's already in the projection.
3. **Bracket-level federal/CA tax** (replace the blended effective rates). The 2026 brackets are already captured in research.
4. **Side-by-side scenario compare.** Pick 2–3 scenarios and show their curves/targets together rather than toggling. (The engine is pure, so this is just UI.)
5. **Sensitivity / tornado chart** — how the FIRE date / success rate moves with spend, real return, and retirement age. High decision value for "what change should we make."
6. **RMDs at 73+, and Social Security defaults** (currently off/0 — conservative, but you'll likely have meaningful benefits; add an estimate).
7. **Truckee appreciation + condo amortization schedule** for a sharper scenario-C and estate picture.
8. **529 / kids' education** line item (open question #12 in the spec — not yet modeled).

---

## Open questions that most affect the answer

These are yours to resolve (no rush — the tool works with the current assumptions
and you can update any number in the Inputs tab):

1. **Specter pro-forma fully-diluted share count** (post-SAFE-conversion) → fixes the real ownership %.
2. **Participating vs non-participating preferred** → can swing mid-size exits 30%+.
3. **Blended SAFE cap**, and whether 0.87% was pre- or post-conversion.
4. **Taxable brokerage balance?** Defaulted to $0 (unconfirmed in the spec). If you have one, set it — it's the most tax-flexible bridge account and changes the early-retirement withdrawal math.
5. **Ross's Specter salary** → sharpens the pre-move savings rate.
6. **Condo bed/bath count** → pins the rent estimate ($2,800 vs $3,800) for scenario C.
7. **529 / school plans in Truckee** → a potentially significant unmodeled expense.

---

## Process note

I dispatched three research agents (tax/ACA, Truckee real estate, FIRE methodology),
folded their findings into the constants and design, built the engine test-first
against your spec's known values, then the UI, then verified it in a real browser.
Work is on the branch `build/firetracker-v1` and committed there — `git log` to see
it, and it's ready for you to run, poke at, and tell me what to change.
