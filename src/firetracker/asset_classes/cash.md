# Cash and equivalents — how it works

*Implemented: `Cash` in [`accounts.py`](accounts.py). Checking, savings,
money-market funds, T-bill ladders, CDs. Positions: `Joint checking`,
`Joint savings` in `equity_tracking/reality/`.*

Cash is the only position whose job is not growth. It buys the ability to not
sell something else at a bad moment. Judge it by whether it is large enough to
cover that job, not by its return.

## What makes it grow

- **Interest, and nothing else.** Yield tracks the short-term policy rate, so it
  is not a parameter you control — it is a rate you are handed.
- **Real growth is ~0 by construction.** Short rates historically sit near
  inflation; after tax on the interest, real return is usually *negative*. In
  this model that means `growth_rate ≈ 0` or slightly below.
- Consequence: every extra dollar of cash is a permanent drag, and cash held
  "waiting for a better entry" costs the equity risk premium every year it waits.

## How it's taxed

- Interest is **ordinary income** in the year credited — the worst treatment
  available (up to 37% federal + up to 13.3% CA), and no deferral.
- It also lands in **ACA MAGI**, so a large cash pile can push a household over
  the \$128,600 cliff with income it never asked for.
- Exceptions worth knowing: **Treasury** interest (bills, and the Treasury-only
  money funds) is exempt from CA tax; **municipal** interest is exempt federally,
  and CA munis are exempt from both; **I-bonds** defer federal tax until
  redemption and are state-exempt.

## MAGI impact

*Unqualified "MAGI" here means **ACA MAGI** (§36B) — the number that decides
subsidy eligibility against the \$128,600 cliff. See
`docs/research/2026-tax-aca-findings.md` §8.*

- **Interest counts, in full, every year, whether or not you spend it.** Cash is
  the only asset whose MAGI you cannot switch off — a \$500k pile at 4% generates
  \$20k of MAGI you never chose, and that \$20k comes straight out of your
  Roth-conversion room.
- **Tax-exempt muni interest is added back**, so munis buy you nothing on the ACA
  test even though they cut the tax. Treasuries are CA-exempt but fully federal —
  also no MAGI relief.
- **Spending principal is MAGI-free.** This is what makes cash the plan's cleanest
  funding source in a year you are threading the cliff: it lets you pay the bills
  while leaving the entire MAGI budget for a Roth conversion or gain harvest.
- Net effect: hold *enough* cash to control MAGI, not *more* than enough, because
  the balance itself manufactures MAGI.

## Tax minimization

1. **Right-size first.** The cheapest tax on interest is not earning it — hold
   the buffer you need and no more.
2. **Treasury-only money fund or a T-bill ladder** rather than a bank savings
   account: same risk, ~13.3% less CA tax on the yield.
3. **Munis only when the after-tax yield actually wins.** Compare
   `muni_yield` vs `taxable_yield × (1 − federal − CA)`; at retirement bracket
   levels taxable Treasuries usually win.
4. **Never hold meaningful cash inside a Roth or HSA.** That wastes the scarcest
   thing you own — tax-free compounding space — on a 0%-real asset.
5. In the FIRE drawdown years, cash spent is the only funding source with **zero
   MAGI impact**, which makes it the lever that keeps a Roth-conversion year or
   a gain-harvesting year under the ACA cliff.

## Growth maximization

Reframe as *minimizing drag*:

- Size the buffer to a stated purpose — months of spending, plus known
  large outlays inside ~2 years, plus a bear-market bridge so equities are never
  sold into a drawdown.
- Everything beyond that purpose belongs in a growth asset.
- Ladder to capture yield without giving up access; don't reach for duration or
  credit risk in the buffer, because that defeats its only job.

## Traps

- **Emotional cash.** The buffer quietly ratchets upward after every scary
  headline and never ratchets back down.
- **Bank sweep yields** are often near zero while a money fund at the same
  broker pays the policy rate. Check what the idle sweep is actually earning.
- FDIC/SIPC limits are per-institution; a large buffer at one bank is a real
  (if unlikely) exposure.

## Passing it on

- Passes the most simply of anything you own: a POD/TOD registration on the
  account, or title it in the revocable trust. Either way it skips CA probate.
- **No step-up, because there is no gain to step up.** That is the hidden cost of
  dying cash-rich: a dollar of cash and a dollar of appreciated stock consume the
  same estate exemption, but the stock arrives with its gain erased. **Spend cash
  first while alive; leave appreciated assets.**
- The estate *needs* some cash anyway. Final expenses, the last tax return,
  property tax and mortgage payments while a house is marketed, and any estate tax
  (due 9 months after death) all come out of liquid assets. Leaving the daughters
  no liquidity means forcing them to sell something on a deadline.
- Included in the taxable estate at face value; no CA estate tax, federal only
  above \$15M/person.

## In this model

All five account classes share `InvestmentAccount` in
[`accounts.py`](accounts.py): `annual_contribution`, `employer_match`,
`annual_withdrawal`, inclusive `*_start_year`/`*_end_year` windows, `cash_sleeve`
(dollars held uninvested, which do not grow), and `distribution_yield`. Growth
applies to the opening balance **before** contributions land, a contribution is
negative `cash_flow` and a withdrawal positive, and an **employer match grows the
balance without touching household cash**. Withdrawals are capped at the available
balance; `depletion_year()` reports when it runs dry.

`Cash` uses `distribution_yield` as the **nominal** interest rate and reports that
interest as `taxable_income` every year, whether or not it is spent. `growth_rate`
is the *real* growth of the balance — roughly the yield less inflation, so ~0.01
for a money-market and **0.0 for checking**, which is a real loss by design.

Not modeled: the Treasury/muni state-exemption split (checking exemption flags
would go here), and FDIC limits. Joint checking is set to a 0% yield deliberately —
confirm what the savings balance is actually earning, since a sweep paying ~0 next
to a fund paying 4% is the most common unforced error in this bucket.
