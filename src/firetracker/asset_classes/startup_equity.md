# Startup equity — how it works

*Implemented: `StartupEquity` in [`startup_equity.py`](startup_equity.py) —
shares, a vesting schedule, a liquidation waterfall, and QSBS tiers. Positions:
Specter (`tracking/reality/specter_equity.json`), Summitry (not yet entered).*

Startup equity is the only position in the plan whose value is a **lottery over a
waterfall**, not a compounding series. Its paper value moves with 409A marks, but
nothing is real until a liquidity event, and at that event you are paid *after*
the preferred stack. Model it as scenarios, never as a line on a chart.

## What makes it grow

- **Company value**, which for an early-stage company means revenue growth × the
  multiple a buyer/market will pay, discounted by execution risk.
- **409A revaluations** mark the shares up, which matters for *future* grants and
  for AMT on *future* exercises — it does nothing for shares already owned.
- **Vesting** grows your *count*, not the price: a 4-year schedule with a 1-year
  cliff, monthly thereafter. Unvested shares are a claim on staying employed.
- **Dilution shrinks your percentage** at every round. This is the term people
  model wrong: `shares / current_shares` overstates ownership badly, because SAFEs
  convert, the option pool is refreshed, and each round issues new preferred. Use a
  **pro-forma fully-diluted** count, and let ownership *decline* over time.
- **The preference stack grows too.** Every round adds dollars that get paid before
  common. A company can triple in value while common holders gain nothing if the
  stack tripled alongside it.

**The waterfall, in order:** (1) secured debt/venture debt; (2) preferred
liquidation preference, usually 1× non-participating, paid by seniority (stacked)
or pro rata (pari passu); (3) participating preferred, if any, also shares the
remainder; (4) common and exercised options split what's left, pro rata. Preferred
holders take the greater of their preference or their as-converted share, so the
common payout curve is flat at ~\$0 up to the stack, then linear above it.

## How it's taxed

Four separate tax events, easily confused:

1. **Grant.** Options: nothing. Restricted stock: nothing if an **83(b) election**
   is filed within 30 days — which taxes the (tiny) value now instead of the
   (large) value at each vest. Missing the 30-day window is unrecoverable.
2. **Exercise.** ISOs: no regular tax, but the bargain element (FMV − strike) is
   an **AMT preference item** in the exercise year — the classic way people owe
   six figures on stock they cannot sell. NSOs: bargain element is ordinary income
   plus payroll tax immediately.
3. **Sale.** Long-term capital gain if held > 1 year after exercise (ISOs also need
   > 2 years from grant for a qualifying disposition). Otherwise ordinary.
4. **QSBS §1202** — the reason a founding engineer's exercise timing matters:

   - Post-OBBBA, for stock **acquired after 7/4/2025**: **50% exclusion at ≥3
     years, 75% at ≥4, 100% at ≥5**. The non-excluded slice is taxed at the §1202
     **28%** rate (plus 3.8% NIIT on it).
   - **Per-issuer cap: the greater of \$15M or 10× basis** (\$15M inflation-indexed
     after 2026). The cap is **per taxpayer, per issuer, and cumulative** — see
     [the cap is not per grant](#the-cap-is-not-per-grant) below.
   - Requirements: domestic **C-corp**, stock acquired at **original issue** (an
     option exercise counts, dated at exercise), company gross assets **≤ \$75M** at
     issuance, active qualified business.
   - **Excluded gain does not count toward ACA MAGI** — you can take a
     multi-million-dollar tax-free exit and still be subsidy-eligible that year.
   - **California does not conform.** The full gain is CA ordinary income, up to
     **13.3%**. Plan on federal ≈ \$0 and CA ≈ 13.3% after the 5-year mark.

## MAGI impact

The headline result of the whole plan lives here: **QSBS-excluded gain is excluded
from gross income, so it never enters AGI and never touches ACA MAGI.**

- **A fully-excluded exit produces \$0 of ACA MAGI.** You can bank a multi-million
  dollar tax-free federal gain and still collect premium subsidies that same year.
  (California still taxes it at ~13.3% — CA tax is a cash cost, not a MAGI event.)
- **The non-excluded slice counts in full**: a sale at the 3-year (50%) or 4-year
  (75%) tier, or gain above the greater-of-\$15M-or-10×-basis cap, is ordinary
  capital gain in AGI and will obliterate the cliff by orders of magnitude. Selling
  early costs subsidies *on top of* the exclusion forfeited.
- **ISO exercise creates no MAGI** — the bargain element is an AMT item only, not
  regular-tax income. So exercising is ACA-free even in a subsidy year. **NSO
  exercise and RSU vesting are W-2 income** and count fully.
- **Secondary sales pre-5-year** are partly MAGI; size them against the cliff, not
  just against the tax.
- **Coordinate the exit year.** If a taxable slice does blow the cliff, the subsidy
  is already lost — that is the year to also convert a large Traditional balance and
  harvest gains, because the marginal ACA cost has already been paid in full.

## The cap is not per grant

§1202(b)(1) limits, for **one taxpayer and one corporation**, the eligible gain
taken into account to the **greater of**:

1. **\$15M** (2026; \$7.5M married filing separately; indexed after 2026),
   **reduced by eligible gain already taken into account for that same corporation
   in prior years**, or
2. **10× the aggregate adjusted basis** of that issuer's stock sold **this year**.

Grants, certificates and lots do not appear in that test. Ross's two Specter
grants share **one \$15M**. Four consequences worth internalizing:

- **MFJ is one \$15M**, not two. Filing separately halves it rather than doubling it.
- **Cumulative, not annual.** Spreading sales across years does not multiply the
  cap. Only branch 2 is recomputed each year, on that year's basis.
- **The reduction is by *eligible* gain, not excluded gain.** A sale at the 3-year
  50% tier spends \$15M of cap to exclude only \$7.5M — and leaves nothing behind.
  Selling early wastes the cap as well as the exclusion.
- **Separate issuers, separate caps.** Summitry would get its own \$15M if it
  qualifies. **Stacking only works across taxpayers** — gifts to non-spouse donees
  or non-grantor trusts, each with their own cap.

With Specter's 10× basis at only \$304,500, branch 1 governs every realistic case.
At a \$5B exit the two grants produce \$21.72M of gain, \$15M excluded and **\$6.72M
federally taxable at the §1202 28% rate** (plus 3.8% NIIT), with CA taxing all
\$21.72M regardless.

## Tax minimization

1. **Hold to the 5-year QSBS mark before selling.** For Specter's 9/3/2025
   exercise that is **9/3/2030**; selling at 4 years costs 25% of the exclusion,
   at 3 years, 50%. This dominates every other lever here.
2. **§1045 rollover** if a sale is forced early: sell QSBS held > 6 months and
   reinvest in new QSBS within **60 days** to tack the holding period and defer.
3. **Exercise early, while the 409A is low.** It minimizes the AMT hit and starts
   the LTCG *and* QSBS clocks. This is the one decision that is entirely yours and
   entirely time-sensitive.
4. **Stack the per-issuer cap** by gifting shares to non-spouse family members or
   non-grantor trusts before an exit — each donee gets their own \$15M cap and tacks
   your holding period. Do this with counsel, well before a deal is signed.
5. **AMT management**: exercise in tranches across calendar years to stay under the
   AMT crossover point; watch for an AMT credit in later years.
6. **Model CA as unavoidable.** A residency change ahead of an exit is the only
   lever, it must be a genuine move, and CA audits it aggressively. Treat the
   ~13.3% as a cost of the plan.
7. **Verify QSBS status in writing** (a company QSBS attestation) rather than
   assuming it — Summitry's status is currently unknown.

## Growth maximization

You mostly cannot maximize this; you can avoid destroying it:

- **Don't let the option expiry or a post-termination exercise window kill the
  position.** 90 days after leaving is the usual window, and it forces the
  exercise-cash and AMT decision on someone else's schedule.
- **Exercise as early as cash and AMT allow**, for the clocks above.
- **Take secondary liquidity if offered at a fair price** — the correct amount to
  de-risk is "enough that a \$0 outcome does not change the retirement date."
  Sales before 5 years forfeit part of the exclusion, so price that in.
- **Read every new round's terms**, not just the headline valuation: preference
  multiple, participation, seniority, and pool refresh determine your payout far
  more than the mark does.
- **Diversify out of the correlated risk.** Salary, equity, and career all point at
  the same company; the rest of the portfolio should point elsewhere.

## Traps

- **Treating the paper 409A value as net worth.** Common stock in a
  preference-heavy cap table can be worth \$0 in a real acquisition that returns
  capital.
- **Naive ownership percentages** (`shares / shares_outstanding`) — pre-conversion
  and materially overstated.
- **Owing AMT on illiquid stock.** Real cash, no market to sell into.
- **10–12 years to a liquidity event** is the industrial-hardware median, so a base
  plan must stand on its own with this position valued at zero. That is exactly why
  this repo keeps startup equity as an additive overlay.
- Deal mechanics that trim the number: escrow holdbacks, earnouts, transfer
  restrictions, and whether vesting accelerates on change of control.

## Passing it on

This is the only position that can produce a **federal estate tax bill**, and the
only one where the inheritance strategy has to be chosen years before the exit.

- **QSBS status survives a gift or a death transfer** (§1202(h)(2)) and the
  donee/heir **tacks your holding period** — so shares given to a daughter or a
  trust keep the exclusion and the 5-year clock.
- **Two mutually exclusive strategies on the same shares:**
  1. **Exit while alive** → use QSBS. Gifting shares pre-exit **stacks the
     per-issuer cap** (each non-spouse donee or non-grantor trust gets its own
     greater-of-\$15M-or-10×-basis), at the cost of **carryover basis** — no step-up.
  2. **Never sell** → the **step-up at death** erases the entire gain, which makes
     the QSBS exclusion moot *and* defuses California's non-conformity: no gain,
     no CA 13.3%. Excellent tax outcome, terrible risk outcome — an illiquid,
     undiversified, single-company bet held for 40 more years.
- **Estate-tax exposure.** The couple's exemption is **\$30M** (2026, with a Form 706
  filed at the first death to claim portability); 40% applies above it. The base
  plan never gets there. The exit scenario does, by an order of magnitude.
- **The leverage is all pre-exit.** Gifting shares while the 409A is low moves
  enormous future value out of the estate for a tiny slice of exemption — a \$0.35
  share gifted today is \$0.35 of exemption used, whatever it becomes. GRATs and
  irrevocable trusts done before a priced round or an acquisition are where the
  real money is; done afterward, they are 40% too late. This needs an estate
  attorney, and it needs to happen before a deal is on paper.
- **Practical blockers:** the company's transfer restrictions and ROFR govern who
  may hold shares — confirm the trust is an approved transferee, or the estate
  gets stuck. Valuation at death is an appraisal exercise; minority and
  illiquidity discounts help.

## Specter, concretely

**Two grants, one exercise.** Both vest from **2025-05-26** with a 1-year cliff:

| Grant | Shares | Vest | Basis | Value at \$3.52 | Fully vested |
|---|---:|---|---:|---:|---|
| Option grant | 30,000 | 4 years | \$10,500 | \$105,600 | 2029-05-26 |
| Founder grant | 57,000 | **6 years** | \$19,950 | \$200,640 | 2031-05-26 |
| **Total** | **87,000** | | **\$30,450** | **\$306,240** | |

| | |
|---|---|
| Share class | Class B common (ISOs, early-exercised **in full**) |
| Exercise | **2025-09-03** at \$0.35, **zero spread** (strike = 409A FMV) |
| 83(b) | Filed on **IRS Form 15620** (the standardized form since Nov 2024; 30-day deadline from exercise, now also fileable in an IRS online account) |
| Today | \$306,240, unrealized gain \$275,790 |
| Vested today | **20,433 of 87,000** (30.0% of the option grant, 20.0% of the founder grant) |
| QSBS | 50% from **2028-09-03**, 75% from **2029-09-03**, **100% from 2030-09-03** — both grants, since both were acquired at the same exercise |
| Cap | 10× basis is only \$304,500, so the **\$15M floor governs** |

The exercise happened **before the cliff**, three months into vesting — which is
precisely the case the 83(b) election exists for: it taxes the shares now (at a
\$0 spread) instead of at each vesting date, when the 409A would be far higher.

Two things the zero spread bought him, both worth understanding:

- **No AMT.** The whole AMT trap of exercising ISOs is the bargain element, and
  his was \$0. Nothing to pay, nothing to carry.
- **The ISO/NSO distinction is nearly moot.** Ordinary income on a disqualifying
  disposition is capped at the spread *at exercise* — also \$0 — so even a
  fast sale can't convert this into W-2 income. What remains is capital gain, and
  QSBS governs it.

And the one thing the early exercise bought: **the QSBS and long-term clocks
started at exercise, on all 87,000 shares including the unvested ones.** Vesting
affects whether he keeps the shares if he leaves, not the holding period. So the
two grants share one 5-year clock even though one takes 50% longer to vest.

The two schedules only matter for the leave-early question, and there they matter
a lot — the founder grant vests 16.7%/yr against the option grant's 25%/yr:

| | 2026 | 2027 | 2029 | 2031 |
|---|---:|---:|---:|---:|
| Option grant (4 yr) | 30% | 55% | **100%** | 100% |
| Founder grant (6 yr) | 20% | 37% | 70% | **100%** |
| Shares kept if he left | 20,433 | 37,421 | 69,925 | 87,000 |

Payouts (LEAN cap-table case, 1× non-participating, \$150M stack — all three
figures are guesses pending real cap-table numbers):

| Exit | Ross, pre-tax | Net, sold after 2030-09-03 |
|---:|---:|---:|
| \$100M | **\$0** | \$0 |
| \$250M | \$967k | ~\$842k (federal \$0, CA 13.3% of the gain) |
| \$1B | \$4.35M | ~\$3.78M (federal \$0, CA 13.3%) |
| \$5B | \$21.75M | ~\$16.7M (CA on all of it, **plus** 28% §1202 + 3.8% NIIT on the \$6.7M above the \$15M cap) |

## In this model

`StartupEquity` holds the shares (`shares`, `strike_price`, `fmv_per_share`,
`exercise_date`), a vesting schedule (`vesting_start`, `vesting_years`,
`cliff_years`, `value_vested_only`), the cap table (`ownership_pct` — pro-forma
fully diluted, `common_pool_pct`, `preference_stack`, `participating`,
`annual_dilution_rate`), the exit (`disposed_year`, `exit_valuation`,
`disposal_date` when the QSBS clock needs to be exact), and QSBS
(`qsbs_eligible`, `qsbs_cap`, `state_conforms_to_qsbs`).

- `market_value` and `cost_basis` are **derived** from the share facts, and
  **checked** if you also supply them — a file with 87,000 shares and a stale
  total fails to load rather than projecting the wrong one.
- `proceeds_for_valuation(v)` is the waterfall on its own; `exit_table([...])`
  prints the scenario grid. Use them directly — a single exit number is
  misleading when the payout is a cliff.
- At exit, `realized_gain` is the **federally taxable** gain and `excluded_gain`
  is the §1202 exclusion. CA-taxable = the sum of the two (`state_taxable_gain()`);
  ACA MAGI sees `realized_gain` only.
- `KIND = "startup_equity"` so a household roll-up can filter the position out and
  answer "does the plan work without it?" — the base plan reading.
- **One position per grant**, because the vesting schedules differ. The waterfall
  is linear in `ownership_pct`, so splitting pays exactly what one combined
  position would (there is a test for that).
- **The §1202 cap is enforced above the positions**, in
  [`firetracker.tax.qsbs`](../tax/qsbs.py), because it spans them. Each snapshot
  carries the full \$15M — that *is* the truth about the issuer — and
  `apply_issuer_caps()` / `cap_projection()` allocate the one cap across every
  position sharing an `issuer`, in year order, best exclusion tier first.
  **Projecting the grants with plain `combine()` double-counts the exclusion**
  (\$21.72M instead of \$15M at a \$5B exit); use `cap_projection()`.
  `issuer_summary()` prints cap used, cap remaining, and `cap_wasted` — the cap
  burned on a below-100% tier.
- `vested_fraction()` measures **real days** from `vesting_start`, using the
  `as_of` month/day as the reference point inside each projected year — a cliff on
  2026-05-26 is not "sometime in 2026". It treats post-cliff vesting as continuous
  rather than monthly, so it can run up to a month ahead of the true schedule.
- `growth_rate` grows the 409A mark. It is **informational** and does not feed the
  exit; the exit is driven entirely by `exit_valuation` and the waterfall.

**Not modeled yet.** A worthless exit produces \$0, not a deductible loss — the
\$30,450 basis would really be a capital loss, and possibly a §1244 *ordinary*
loss (up to \$100k MFJ), which is worth having in a \$0-exit scenario. Multi-tranche
preferred (per-series seniority and conversion decisions) is collapsed into one
aggregate stack. Escrow holdbacks, earnouts and acceleration on change of control
are absent.
