# Retirement accounts — how they work

*Implemented: `TraditionalAccount`, `RothAccount` in [`accounts.py`](accounts.py) —
401(k) and IRA, both flavors. Positions: `Tesla 401(k) traditional`,
`Tesla 401(k) Roth`, `Roth IRA`.*

Traditional and Roth are the same account with the tax bill moved to the other
end. Traditional deducts now and taxes withdrawals; Roth taxes now and never
again. Everything interesting follows from a single question: **is your marginal
rate higher today or in the year you take the money out?** A FIRE plan makes that
question answerable, because the low-income years are on purpose.

## What makes them grow

- **Contributions** (2026: 401(k) elective deferral **\$24,500**, +\$8,000 at 50+,
  +\$11,250 at 60–63; IRA **\$7,500**, +\$1,100 at 50+). Under SECURE 2.0 the
  catch-up must be Roth if prior-year wages exceeded \$145,000.
- **Employer match** — an instant, unrepeatable return. Always take it all.
- **Untaxed internal compounding.** No tax on dividends, interest, or rebalancing,
  so there is zero drag: this is the cleanest compounding machine you have.
- **Conversions** move value between the two (Traditional → Roth) at a known tax
  cost, which is a growth lever, not just a tax one.

## How they're taxed

**Traditional (tax-deferred).** Contribution deductible; growth untaxed; **every
dollar out is ordinary income** — principal, growth, all of it. So a \$600k
Traditional balance is not \$600k of spending power; haircut it by your expected
withdrawal rate. Withdrawals before 59½ take a 10% penalty unless an exception
applies (**rule of 55** for a 401(k) left at/after 55; **72(t)** substantially
equal payments; disability; certain medical). **RMDs** begin at **75** for anyone
born 1960 or later. Withdrawals count fully toward ACA MAGI.

**Roth.** No deduction; growth untaxed; qualified withdrawals **entirely tax-free**
and **not MAGI**. "Qualified" = 59½ *and* the account 5+ years old. Before then
the ordering rules are generous: your own **contributions come out anytime, tax-
and penalty-free**; **converted** amounts come out free once *that conversion* is
5 years old; only earnings are penalized. Roth 401(k)s no longer have RMDs (2024+).

**California** conforms to both regimes — no state-level surprise here (unlike
HSA and QSBS).

## MAGI impact

These accounts *are* the MAGI problem, and also the reason the constraint matters.

- **Traditional withdrawals: 100% MAGI.** Every dollar, principal included. The
  worst MAGI efficiency of any funding source — \$1 spent costs \$1 of subsidy room.
- **Roth conversions: 100% MAGI**, even though no cash reaches you. This is the
  central trade-off of the whole plan: the same ~\$128,600 of room must be shared
  between conversions, dividends, interest, harvested gains, and any earned income.
  Convert to the cliff and no further — the marginal cost of the first dollar over
  is the entire year's premium tax credit, an effective marginal rate of several
  hundred percent.
- **Qualified Roth withdrawals: zero MAGI.** Contribution basis and seasoned
  conversion dollars come out invisible to the ACA test, which is what makes a
  mature Roth ladder the ideal ACA-era spending source.
- **Pre-tax deferrals reduce MAGI** (above the line) — so part-time work in the
  bridge years can be partly neutralized by deferring into a 401(k).
- The 10% early-withdrawal penalty does **not** change MAGI; it is a separate cost.
- **After 65 the constraint changes, not disappears:** RMDs at 75 are forced MAGI,
  but the binding test becomes **IRMAA** (Medicare surcharges, 2-year lookback),
  which is a tiered surcharge rather than a cliff. Converting hard in the 50–64
  window shrinks both problems at once.

## Tax minimization

1. **Roth-conversion ladder in the low-income years.** Between stopping work and
   Medicare, convert Traditional → Roth each year, filling bracket space that
   would otherwise go unused. Two hard ceilings compete for the same room: the
   ACA cliff at **\$128,600 MAGI** and the top of the 0% LTCG bracket (~\$131,100
   MAGI once the \$32,200 standard deduction is added back). Converting more than
   that costs subsidies at the margin, not just tax.
2. **Each conversion has its own 5-year clock** — a ladder started at 50 makes the
   first rung spendable at 55, which is how a pre-59½ retirement gets funded
   without penalty.
3. **Contribute pre-tax while working at a 32–37% marginal rate; withdraw or
   convert at 10–12%.** That spread is the entire product.
4. **Asset location**: highest-growth holdings in Roth (growth is permanently
   free), bonds/REITs in Traditional (their income is ordinary either way, and
   holding them there keeps the taxable-later balance from ballooning).
5. **Mega-backdoor Roth** if the 401(k) allows after-tax contributions plus
   in-plan conversion; **backdoor Roth IRA** when income blocks direct
   contributions (watch the pro-rata rule across all Traditional IRAs).
6. **NUA** if the plan holds appreciated employer stock — a rare chance to convert
   ordinary income into LTCG.
7. Convert in a **down market**: same shares, fewer taxed dollars.

## Growth maximization

- Match first, then HSA, then the rest of the 401(k) — the ordering is about
  guaranteed return and tax treatment, not expected market return.
- Equities in Roth, because you are compounding a tax-free dollar; a Roth dollar
  is worth strictly more than a Traditional dollar, so put the volatility there.
- Roll old 401(k)s to an IRA to escape bad fund menus and fees — but keep the
  rule-of-55 and backdoor-Roth pro-rata consequences in mind before you do.
- Don't stop converting once the ladder is funding spending: unconverted
  Traditional balances keep growing into RMDs at 75, when the withdrawal is no
  longer optional.

## Traps

- **Comparing Traditional and Roth balances as if they were the same dollars.**
  They are not. The model must carry the tax status.
- **The 5-year clocks** (one for the Roth account, one per conversion) are the
  most commonly missed detail in a conversion ladder.
- **RMDs plus Social Security** can push a late-retirement household into a higher
  bracket than it ever paid while working — the argument for converting early and
  aggressively.
- A conversion is **irrevocable** (recharacterization died in 2018). Size it to
  the bracket, and true it up in December when income is known.

## Passing it on

**Beneficiary designations control these accounts** — not the will, not the trust.
They are the highest-leverage hour in the estate plan, and the most commonly stale
document in anyone's file.

- **Spouse first.** A surviving spouse can roll the account into their own and
  treat it as theirs, with RMDs on their own schedule. Unlimited marital
  deduction, no estate tax. This is why the binding event is the *second* death.
- **Adult daughters are "non-eligible designated beneficiaries" → the 10-year
  rule**: the account must be emptied by 12/31 of the 10th year after death.
  Retirement accounts get **no step-up**, ever.
- **Inherited Traditional is the bad one.** Every dollar out is ordinary income at
  the daughter's marginal rate, in her likely peak-earning years, plus her state's
  tax — and if you die on or after your RBD (age 75), she must also take annual
  RMDs in years 1–9, so she can't even defer it all to year 10.
- **Inherited Roth is the best asset in the estate.** Same 10-year deadline, but a
  Roth owner is always treated as dying before the RBD, so there are **no annual
  RMDs** — the account compounds **tax-free for 10 more years**, then comes out
  tax-free in a lump.
- **So the conversion ladder is legacy planning.** Every dollar converted at your
  10–12% moves a dollar out of her 32%+ bracket. Converting past your own break-even
  can still be correct once her rate is in the calculation.
- **Never name the estate or leave the beneficiary blank** — that drops to a 5-year
  rule and drags the account through probate. A trust as beneficiary works
  (conduit vs accumulation) but an accumulation trust hits the 37% trust bracket at
  ~\$16k of retained income; name the daughters directly unless you specifically
  want control.

## In this model

All five account classes share `InvestmentAccount` in
[`accounts.py`](accounts.py): `annual_contribution`, `employer_match`,
`annual_withdrawal`, inclusive `*_start_year`/`*_end_year` windows, `cash_sleeve`
(dollars held uninvested, which do not grow), and `distribution_yield`. Growth
applies to the opening balance **before** contributions land, a contribution is
negative `cash_flow` and a withdrawal positive, and an **employer match grows the
balance without touching household cash**. Withdrawals are capped at the available
balance; `depletion_year()` reports when it runs dry.

The two classes differ in four lines of tax treatment and nothing else:

- `TraditionalAccount` reports withdrawals as `taxable_income` (all of it,
  principal included) and contributions as `above_the_line_deduction` when
  `contributions_pre_tax`.
- `RothAccount` reports **nothing** — invisible to the tax return and to ACA MAGI.

**A Roth conversion is a `TraditionalAccount` withdrawal paired with an equal
`RothAccount` contribution.** The taxable income appears, the cash nets to zero,
which is exactly what a conversion is — there is a test for it. Sizing the pair
against the \$128,600 cliff is the household layer's job.

Not modeled: the 59½ rule and the 10% penalty, the rule of 55 and 72(t), **RMDs at
75** (they need an age, which is household-level), per-conversion 5-year clocks,
contribution limits, and the pro-rata rule on backdoor contributions. The tiny
\$9.01 traditional IRA from the spec is not entered — immaterial in dollars, but any
traditional IRA balance poisons a backdoor Roth via pro-rata, so it is worth
zeroing rather than ignoring.
