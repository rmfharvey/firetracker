# HSA — how it works

*Implemented: `HSA` in [`accounts.py`](accounts.py). Health Savings Account,
funded while on an HDHP. Position: `HSA` ($79,739.55, all but $2,000 invested).*

The only **triple** tax-advantaged account in the US code: deductible going in,
untaxed while compounding, untaxed coming out for medical expenses. Treated
correctly it is not a healthcare account at all — it is the best retirement
account you own, with a healthcare-shaped withdrawal rule.

## What makes it grow

- **Contributions**, but only while covered by a qualifying HDHP (2026 family
  limit **\$8,750**, +\$1,000 at 55+; the family limit is per household, not per
  spouse). Payroll contributions also dodge FICA, which no other account does.
- **Invested compounding.** Most HSAs default to cash at ~0% — the account only
  works if you move the balance into funds.
- **Not spending it.** Reimbursing today's medical bills from the HSA converts a
  tax-free compounding dollar into a consumed one.

## How it's taxed

- **Federal:** deduction on the way in, no tax on growth, no tax on qualified
  medical withdrawals — ever, at any age.
- **After 65** a non-medical withdrawal is simply **ordinary income, no penalty** —
  i.e. the account degrades gracefully into a Traditional IRA. Before 65 a
  non-medical withdrawal is income **plus a 20% penalty**.
- **No deadline on reimbursement.** An expense incurred today (while the HSA
  exists) can be reimbursed tax-free in 30 years. Receipts are the asset.
- **California does not recognize HSAs.** Contributions get no CA deduction, and
  **dividends, interest, and realized gains inside the account are CA-taxable
  every year**, reported on the CA return. So in CA it is "double" tax-advantaged,
  and it needs CA-level basis and income tracking that no other account needs.
- Medical withdrawals never touch **ACA MAGI**, which makes the HSA the second
  MAGI-free spending source alongside taxable-account basis.

## MAGI impact

The HSA is the only position that can **actively lower** MAGI, which makes it
disproportionately valuable in the ACA years:

- **Contributions are an above-the-line deduction**, so they reduce AGI and
  therefore ACA MAGI dollar for dollar — **\$8,750** (family, 2026) of subsidy
  headroom bought outright, +\$1,000 at 55+. No earned income is required; only HDHP
  coverage is.
- **Many bronze/silver marketplace plans are HSA-qualified.** So in the bridge
  years you can hold a marketplace HDHP, contribute the family max, and shave
  \$8,750 off the MAGI that the same marketplace uses to compute your subsidy. That
  is the rare lever that improves both sides of the equation at once.
- **Qualified distributions are zero MAGI** — the second MAGI-free spending source
  after taxable-account basis, and it covers a category (healthcare) that is
  otherwise the largest expense of early retirement.
- **Non-qualified distributions are full MAGI** (plus the 20% penalty before 65),
  so the account only works as a MAGI tool if the spending is genuinely medical —
  or reimburses receipts that were.
- **Premiums are the exception.** Health-insurance premiums are *not* qualified
  expenses, so a marketplace premium cannot be paid from the HSA before 65 — only
  COBRA premiums, premiums while collecting unemployment, long-term-care premiums,
  and (after 65) Medicare Part B/D qualify. Deductibles, coinsurance, dental,
  vision, and prescriptions do qualify, and those are the bulk of an HDHP's real
  cost.
- Combined effect in one bridge year: an \$8,750 contribution plus paying the
  family's deductible and out-of-pocket costs from the HSA moves \$15k+ of spending
  entirely outside the MAGI calculation.

## Tax minimization

1. **Max it every year you are HDHP-eligible.** This is the highest-value
   contribution dollar available, ahead of the rest of the 401(k).
2. **Pay medical costs out of pocket and never touch the HSA.** Keep the receipts
   (a folder and a spreadsheet) and let the balance compound for decades; reimburse
   later, tax-free, at any time. This is the single strategy that turns an HSA into
   a retirement account.
3. **Invest it aggressively** — equities, minimal cash sleeve. Tax-free growth is
   worth more than in any other bucket, so put the highest-expected-return asset
   here.
4. **Because CA taxes the internal income**, prefer low-dividend, low-turnover
   holdings inside a CA-resident HSA — the CA drag is proportional to distributions.
5. **After 65 it pays Medicare Part B/D premiums and long-term-care premiums
   tax-free** (Medigap is not qualified) — a large, predictable, tax-free spend.
6. **Fund it before Medicare starts.** Enrolling in Medicare ends eligibility to
   contribute, and Part A can be retroactive 6 months — stop contributions early
   to avoid an excess-contribution penalty.

## Growth maximization

- Contribute the family max for every eligible year; the compounding window
  matters more than the amount.
- 100% equity, no cash floor beyond what the custodian forces, since out-of-pocket
  payment means the account has no near-term liabilities.
- Pick a custodian with real funds and low fees; roll a bad employer HSA out
  (trustee-to-trustee, unlimited frequency).
- Spend it **last** in retirement, after taxable and Traditional — its
  compounding is the most valuable, and after 65 it is at worst as good as a
  Traditional IRA.

## Traps

- **HDHP eligibility is not automatic.** A non-HDHP plan, a general-purpose FSA,
  or a spouse's plan covering you all break it.
- **CA reporting.** Missing the CA-taxable internal income is a real, recurring
  filing error for California HSA holders.
- **Cash by default.** Many HSAs require a minimum cash balance before investing;
  balances left uninvested for a decade lose most of the account's value.
- Once retired and off an HDHP, contributions stop — the account grows only by
  return, which is why the accumulation years are the whole game.

## Passing it on

**The worst asset in the estate to leave a child.** Everything good about an HSA
is a lifetime benefit; almost none of it survives you.

- **Spouse beneficiary:** it becomes their own HSA, fully intact, all three tax
  advantages preserved. Always name the spouse first.
- **Non-spouse beneficiary:** the account **stops being an HSA on the date of
  death** and the **entire balance is ordinary income to that daughter in that one
  year** — no 10-year spread, no step-up, no medical shelter. The only offset is
  your qualified medical expenses paid within 1 year of death. A \$400k HSA can
  arrive as a single-year income spike at her top marginal rate.
- **This puts a deadline on the receipt-shoebox strategy.** Decades of saved
  receipts are only worth something if they are reimbursed *before* the second
  death. Unreimbursed, they expire with you.
- Planning consequences: **spend the HSA down late in life** — ahead of Traditional
  dollars once the balance is large and health spending is winding down (the
  reverse of the usual "spend it last" advice, which assumes you'll use it all).
  Reimburse the shoebox while both of you are alive.
- If a balance is still going to be left over, **name a charity as its beneficiary**
  (a charity pays no tax on it) and leave the daughters an equal amount of
  taxable-brokerage assets instead. The step-up makes that swap strictly better for
  them at zero cost to you. Splitting the HSA between both daughters at least
  spreads the spike across two returns.

## In this model

All five account classes share `InvestmentAccount` in
[`accounts.py`](accounts.py): `annual_contribution`, `employer_match`,
`annual_withdrawal`, inclusive `*_start_year`/`*_end_year` windows, `cash_sleeve`
(dollars held uninvested, which do not grow), and `distribution_yield`. Growth
applies to the opening balance **before** contributions land, a contribution is
negative `cash_flow` and a withdrawal positive, and an **employer match grows the
balance without touching household cash**. Withdrawals are capped at the available
balance; `depletion_year()` reports when it runs dry.

`HSA` reports contributions as `above_the_line_deduction` — the only way any
position in this model **lowers** ACA MAGI — and qualified withdrawals as nothing
at all. `qualified_medical_withdrawals=False` flips withdrawals to
`taxable_income` (the 20% pre-65 penalty is not computed).

`distribution_yield` exists here **only for California**, which does not recognize
HSAs: `state_taxable_income()` returns the account's internal dividends and
interest, which are CA-taxable every year while the federal columns stay zero.
`cash_sleeve` is the uninvested balance — \$2,000 of Ross's \$79,739.55.

Not modeled: HDHP eligibility (contributions should stop when the HDHP does, and
again at Medicare, with the 6-month retroactive Part A trap), the reimbursable-receipt
balance the shoebox strategy depends on, and the non-spouse beneficiary event —
which turns the whole balance into one year of a daughter's ordinary income.
