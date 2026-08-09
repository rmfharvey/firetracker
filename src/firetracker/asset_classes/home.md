# Real estate — how it works

*Implemented: `Home` in [`home.py`](home.py) — levered or unlevered, owner-occupied
or rented, with Prop-13 property tax and §121 treatment on sale.*

A house is four positions wearing one coat: a slowly-appreciating asset, a
leveraged bet on that appreciation, a forced-savings plan (amortization), and a
consumption expense (taxes, insurance, upkeep). Most housing arguments are people
comparing different ones of those four.

## What makes it grow

- **Market appreciation.** Long-run US real appreciation is only ~1%/yr above
  inflation; the eye-watering nominal numbers are mostly inflation. Set
  `growth_rate` as a *real* rate and the fantasy disappears.
- **Leverage multiplies it.** 20% down turns 1% real appreciation on the property
  into ~5% on your equity — and the same multiplier applies downward.
- **Amortization.** Every payment converts cash into equity. Not a return, but it
  is savings you will not skip.
- **Imputed rent.** An owner-occupied home pays a dividend in kind: the rent you
  don't pay. It never shows up as cash flow, which is why a paid-off house looks
  like a 0%-yield asset in a ledger and isn't.
- **Rental income**, if let: rent net of vacancy, management, and opex — and rents
  track local wages, so they grow with (or slightly above) inflation.
- **A low Prop-13 assessment**, which is a growing annual subsidy: tax is charged
  on an assessed value capped at 2% *nominal* growth, so in real terms the tax bill
  shrinks every year you stay. Over 45 years this is large, and `home.py` models it
  explicitly rather than as a flat % of market value.

## How it's taxed

**Holding.** No tax on appreciation. Property tax on the **assessed** value
(CA: reset to purchase price on a change of ownership, then +2% nominal/yr max;
`property_tax_rate` ~1.25% all-in). Mortgage interest deductible on up to \$750k of
acquisition debt **if itemizing** (see [debt.md](debt.md)); property tax counts
toward the SALT cap.

**Selling a primary residence.** **§121** excludes **\$500,000** of gain (MFJ;
\$250k single) if you owned *and* lived in it 2 of the last 5 years. Usable
repeatedly, but not more than once every 2 years. Gain above the exclusion is
LTCG federally and ordinary income in CA. Selling costs and capital improvements
reduce the gain; maintenance does not.

**Renting it out.** Rent is ordinary income, but it is *net* income: opex,
interest, and **depreciation** (building basis / 27.5 yrs, straight line) all
offset it — depreciation frequently makes a cash-flow-positive rental
taxable-income-negative. Losses beyond that are **passive**: up to \$25k deductible
against other income, phased out between \$100k–\$150k AGI, the rest suspended until
the property is sold. On sale, depreciation taken (or *allowable* — you don't get
credit for skipping it) is recaptured as **unrecaptured §1250 gain at up to 25%**.
A **1031 exchange** defers the whole thing into a replacement property.

**At death**, basis steps up to market value — every embedded gain and all
depreciation recapture vanish for the heirs.

## MAGI impact

- **Owner-occupied, not sold: zero MAGI.** Appreciation is invisible, and the
  imputed rent is a benefit the tax code never sees. Housing wealth is the most
  ACA-friendly wealth you can hold — and property tax and mortgage interest, being
  itemized deductions, don't reduce MAGI either (see [debt.md](debt.md)).
- **Selling a primary residence:** §121-excluded gain is **not** MAGI; gain above
  the exclusion **is**, in full. A long-held Bay Area house will usually exceed the
  \$500k exclusion, so the sale year is a lost-subsidy year. Plan it as one — and
  since the subsidy is already gone, that is the year to stack a large Roth
  conversion or gain harvest too.
- **Rental income counts net**, after opex, interest, *and* depreciation. This is
  the model's best MAGI arbitrage: depreciation is a paper deduction, so a rental
  can be cash-flow positive and MAGI-negative at the same time. A property throwing
  off \$40k of cash can add near-zero MAGI.
- **Suspended passive losses release at sale** and reduce MAGI that year, partly
  offsetting the recapture and gain.
- **Depreciation recapture and gain above the exclusion both count** — an investment
  property sale is a big MAGI event with no §121 shelter at all.
- **A 1031 exchange defers the gain, so it generates no MAGI** — the only way to
  rotate real estate during the subsidy years without a subsidy cost.

## Tax minimization

1. **Use §121 deliberately.** A \$500k exclusion is worth ~\$70k federal on a fully
   appreciated primary residence. Confirm the 2-of-5 test *before* moving out; a
   home rented too long loses it.
2. **Prop 19 (CA, age 55+): transfer your Prop-13 assessed base to a replacement
   primary residence anywhere in California, up to three times.** For a
   long-held Bay Area house traded for a mountain house, this can be worth
   thousands a year forever, and it is the single most valuable CA-specific move
   in a plan like this one. ❓ verify current filing mechanics/deadlines at the
   time of the move.
3. **Track capital improvements for decades.** Every documented improvement is
   dollar-for-dollar gain you never pay tax on.
4. **1031** if the property is an investment and the plan is to keep owning real
   estate; combine with a step-up at death for permanent deferral.
5. **Rentals: don't leave depreciation on the table** — it is recaptured whether
   or not you claimed it.
6. **Time the sale into a low-income year**, and remember a large gain lands in
   ACA MAGI, so a sale year and a subsidized-healthcare year are hard to combine.
7. **Live-in-then-rent** (or the reverse) mixes §121 and depreciation; the ordering
   and the "non-qualified use" fraction decide how much exclusion survives.

## Growth maximization

- **Fixed-rate leverage is the whole engine.** A long fixed mortgage on an
  appreciating asset, with payments decaying in real terms, is the best-structured
  leverage a household can get. Don't prepay it cheaply (see [debt.md](debt.md)).
- **Buy the location, and buy time.** Holding period beats timing: transaction
  costs are ~6–8% round trip, so a short hold usually loses.
- **Rent out unused capacity** — a second property that is empty half the year is
  paying full carry for partial use.
- **Control opex**, the only line you actually govern: insurance, HOA, and upkeep
  compound against you the same way appreciation compounds for you.
- Be honest that concentration is the flip side: one asset, one metro, illiquid,
  and levered. Diversified equity has beaten housing over most long windows.

## Traps

- **Comparing gross appreciation to portfolio returns** while ignoring the ~2–3%
  of value per year burned on tax, insurance, and maintenance.
- **Assuming assessed = market.** In CA those diverge enormously, in your favor.
- **Buying in a low-rate year and modeling a refi that never comes.**
- **Second homes** get no §121 exclusion (only a primary residence does) and often
  worse insurance/rates. A Truckee condo sold as an investment is fully taxable.
- **Rental conversion resets nothing about depreciation** — the clock starts, and
  so does eventual recapture.

## Passing it on

**Basis steps up, property tax does not.** Those two facts pull in opposite
directions, and they decide whether a daughter should keep a house or sell it.

- **The good half:** basis resets to market value at death, so decades of
  appreciation — and any depreciation recapture on a rental, and any gain deferred
  through a 1031 — vanish. The daughters can sell at the death-date value and owe
  ~nothing. In California, a community-property home gets a **100% step-up at the
  first death** and steps up again at the second.
- **The bad half — Prop 19.** It repealed the old parent-child assessed-value
  transfer. An inherited property is **reassessed to market value** unless it was
  your principal residence *and* the daughter makes it **her** primary residence
  within 1 year and files the homeowners' exemption — and even then only base +
  **\$1,044,586** is excluded (transfers 2/16/2025–2/15/2027, adjusted biennially
  ❓ re-check at transfer). A rental or second home is **always** fully reassessed.
- **Consequence for a Prop-13-protected San Mateo house:** your ~1.25% of a stale
  assessed value becomes ~1.25% of full market value for a daughter who doesn't
  move in. The house is cheap for you to hold, cheap to sell (step-up), and
  expensive for her to keep. Decide which it is *before* writing the plan.
- **Two daughters, one house, is the classic family fight.** Co-owning an illiquid
  asset with a mortgage and a tax bill goes badly. Either direct a sale and split
  the cash, or fund a buyout (life insurance, or other assets) so one takes the
  house and the other takes equal value.
- **Hold real estate in the revocable trust.** CA probate fees are statutory and
  computed on **gross** value — six figures on a multi-million-dollar house, for
  paperwork.

## In this model

`Home` carries its own costs: `cash_flow` is the all-in cheque you write (P&I,
property tax, insurance, HOA, utilities, maintenance) netted against
`rental_income_monthly` less `vacancy_rate` and `management_fee_rate` — so
household spending assumptions elsewhere must **exclude housing**.
`assessed_value` + `assessment_growth_nominal` implement Prop 13;
`is_primary_residence` + `capital_gains_exclusion` implement §121;
`disposal_cost_pct` is the realtor haircut; a future purchase uses
`acquired_year`, `purchase_cost_pct`, and `price_grows_until_purchase`.

**`cost_basis` is the purchase price** of an already-owned home (and
`purchase_price()` derives it for one bought later). Capital improvements add to
it, so it should be raised as work is done — every documented dollar is gain you
never pay tax on. `assessed_value` is a *separate* number: Prop 13 set the base to
the purchase price at close and caps its growth at 2% nominal, so the assessed
value today is `purchase_price × 1.02^(years owned)` — which is why it drifts far
below market and why it needs the purchase year to be right.

**Not modeled.** Depreciation and §1250 recapture — the gap to close before any
rental scenario is trustworthy. Also: **basis is nominal while the projection is
real.** The tax code computes gain on a nominal purchase price against a nominal
sale price; this model compares a *real* projected value against that nominal
basis, so it **understates the gain, and the tax, on a sale decades out** — the
error compounds at roughly the inflation rate. Fine for a sale today, wrong for a
sale in 2045. Prop 19's parent-child reassessment is described above but not
computed anywhere.
