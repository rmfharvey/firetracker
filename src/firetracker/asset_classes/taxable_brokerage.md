# Taxable brokerage — how it works

*Implemented: `TaxableBrokerage` in [`accounts.py`](accounts.py). Ordinary
after-tax account holding index funds/ETFs. **No position yet** — Ross has no
taxable brokerage account among the ones entered, which is worth confirming.*

The most flexible account you own: no contribution limit, no withdrawal age, no
penalty. In a FIRE plan it is the **bridge** — the thing that funds the years
between quitting work and turning 59½, and the thing whose tax treatment gives
you the most control over MAGI.

## What makes it grow

- **Price appreciation** of the holdings (the dominant term over decades).
- **Dividends**, which compound only if reinvested — and reinvestment is taxed on
  the way through, so the taxable account compounds slightly slower than the same
  fund held in a Roth. That gap is "tax drag".
- **Contributions** — the only unlimited savings valve once 401(k)/IRA/HSA space
  is filled.
- What does *not* grow it: turnover. Trading converts unrealized gain (untaxed,
  compounding) into realized gain (taxed now). Fund-level turnover does this to
  you invisibly, which is why low-turnover index funds win here beyond fees.

## How it's taxed

- **Unrealized appreciation is never taxed.** Deferral is the whole advantage.
- **Qualified dividends** and **long-term gains** (held > 1 year) get preferential
  federal rates: **0% / 15% / 20%**. MFJ 2026: 0% up to **\$98,900** of taxable
  income, 15% to \$613,700, 20% above.
- **Non-qualified dividends, interest, and short-term gains** (≤ 1 year) are
  ordinary income.
- **NIIT**: extra 3.8% on investment income once MAGI exceeds \$250,000 (MFJ).
- **California** has no preferential rate — all of it is ordinary income, up to
  13.3%. A "0% capital gains" year is still a ~9.3% CA year.
- **Only the gain is taxed on sale, not the sale.** Selling \$100k with a \$70k
  basis realizes \$30k of gain — a fact that makes this account far cheaper to
  spend from than a Traditional 401(k), where the whole withdrawal is income.
- **Basis steps up at death**, wiping out every embedded gain for the heirs.

## MAGI impact

- **Only the gain counts, not the proceeds.** Selling \$100k of shares with a \$70k
  basis adds \$30k to MAGI, not \$100k. Return of basis is invisible to the ACA
  test — which makes **basis the most valuable thing about this account** during the
  subsidy years. MAGI per dollar spent = the lot's gain fraction.
- **A 0% federal tax rate is not 0 MAGI.** A harvested gain taxed at 0% still
  counts in full. The 0% LTCG ceiling (~\$98,900 taxable) and the ACA ceiling
  (\$128,600 MAGI) are two separate tests, and the tighter one governs — this is the
  most common way a "free" gain harvest costs \$20k of premiums.
- **Dividends are MAGI you don't control.** They arrive whether or not you sell,
  reinvested or not. A 2% yield on a \$2M account is \$40k of unavoidable MAGI, so
  pre-Medicare there is a real case for lower-yield, growth-tilted holdings in the
  taxable account.
- **Realized losses reduce MAGI** (against gains, then \$3k of ordinary income, then
  carried forward) — a harvested loss carryforward is stored ACA headroom.
- Practical ordering: **highest-basis lots first** while under the cliff, and do the
  big gain harvests either before the ACA years start or after 65, when the
  constraint becomes IRMAA instead.

## Tax minimization

1. **Hold low-turnover, tax-efficient index funds/ETFs.** Avoid actively managed
   funds and anything that distributes gains yearly.
2. **Specific-lot identification (HIFO), not the default average/FIFO.** Set this
   at the broker once; it changes every future sale.
3. **Harvest gains inside the 0% bracket.** In a low-income FIRE year, sell
   appreciated lots up to the top of the 0% LTCG bracket and rebuy — federal tax
   \$0, and basis resets permanently higher. This competes with Roth conversions
   for the same bracket space; you have to choose.
4. **Tax-loss harvest in drawdowns.** Realized losses offset gains, then \$3,000/yr
   of ordinary income, and carry forward forever. Respect the 30-day wash-sale
   window (and don't trip it via an IRA buying the same fund).
5. **Donate appreciated shares** instead of cash — deduction at market value, gain
   never realized. A donor-advised fund makes this lumpy-year-friendly.
6. **Asset location**: equities here, bonds/REITs in the Traditional account.
7. **Never realize a gain you could have held until death** if the goal is legacy —
   the step-up is a 100% exclusion.

## Growth maximization

- Fill the tax-advantaged buckets first *up to their utility*, then over-fund this
  account deliberately — a FIRE plan that retires before 59½ needs the bridge to
  be large, and money over-optimized into a Roth is money you cannot reach.
- 100% equity while the horizon is long; put the bond allocation in the
  tax-deferred bucket rather than dulling this account.
- Minimize fees and turnover; both are certain, while returns are not.
- Reinvest dividends automatically, but check that reinvestment isn't quietly
  breaking a tax-loss-harvest wash-sale window.

## Traps

- **Mutual-fund capital-gain distributions** tax you on gains you didn't ask for.
  ETFs largely avoid this.
- **Buying a fund in December** can hand you a distribution on money that never
  earned it.
- Dividends and realized gains both count toward **ACA MAGI**, so this account's
  income shares the \$128,600 cliff with everything else. QSBS gain does not — that
  asymmetry is worth exploiting.
- Reinvested dividends **add to basis**. Failing to track that means paying tax
  twice on the same dollars.

## Passing it on

Tied with real estate as the **best thing to leave**:

- **§1014 step-up**: basis resets to market value at death, so a lifetime of
  unrealized gain is erased. The daughters can liquidate the day after and owe
  ~nothing, federal or CA.
- **California community property gets a 100% step-up at the FIRST death** — both
  halves, not just the decedent's — and steps up again at the second. **Titling
  controls this**: hold it as *community property with right of survivorship*.
  Joint tenancy gets only half the step-up and silently costs the daughters real
  money.
- **Therefore: never gift appreciated shares while alive.** Gifts carry basis over;
  bequests reset it. If the daughters need help now, gift cash and keep the shares.
- This also settles drawdown order: spend cash and Traditional dollars, and hold
  the highest-gain lots to death. A lot you were "saving to harvest someday" is
  better simply never sold.
- Mechanics: a TOD registration skips probate but also skips the trust, so it
  ignores any staggered-age or equalization terms. If the plan has conditions, the
  account belongs **in the trust**, not on a TOD form.

## In this model

All five account classes share `InvestmentAccount` in
[`accounts.py`](accounts.py): `annual_contribution`, `employer_match`,
`annual_withdrawal`, inclusive `*_start_year`/`*_end_year` windows, `cash_sleeve`
(dollars held uninvested, which do not grow), and `distribution_yield`. Growth
applies to the opening balance **before** contributions land, a contribution is
negative `cash_flow` and a withdrawal positive, and an **employer match grows the
balance without touching household cash**. Withdrawals are capped at the available
balance; `depletion_year()` reports when it runs dry.

`TaxableBrokerage` treats `growth_rate` as the **total** real return including
reinvested dividends, and `distribution_yield` as the slice of it that is taxable
each year — reported as `taxable_income`, with the reinvestment added to basis so
it is not taxed twice. `cost_basis` is the parameter that decides how expensive
this account is to spend from; `gain_fraction()` reads it off directly.

**Withdrawals realize gain pro rata on basis** — the average-cost answer. Real
**HIFO lot selection does better and is not modeled**, so this class is pessimistic
about a deliberately managed account. Also absent: tax-loss harvesting and the
\$3,000 ordinary-income offset, wash-sale tracking, qualified vs non-qualified
dividend split, NIIT, and mutual-fund capital-gain distributions.
