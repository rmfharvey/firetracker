# Cash on hand — the household cash pool

*Implemented: `CashOnHand` in [`accounts.py`](accounts.py). Checking and savings
rolled into one balance. Position: `Cash on hand` in
`equity_tracking/2026-08-09/`.*

This is the settlement account of the whole scenario model: sale proceeds land
here, tax bills and purchases draw it down. Its job is not growth — it is to
make the plan's cash arithmetic visible and to fail loudly when a plan spends
money it does not have.

## What makes it grow

- **Nothing, by construction.** `growth_rate` is forced to 0.0 — the class
  raises if you try to set anything else. The balance moves only when a
  `scheduled_flows` entry (or, later, a scenario event) moves it.
- That is a modeling choice, not a claim about banks: real checking earns ~0 and
  real savings earns roughly inflation, so a flat *real* balance is already the
  honest first-order answer (see [`cash.md`](cash.md)).
- Anything genuinely earning a yield does not belong here. A money-market or
  T-bill sleeve is a `Cash` position (its interest is taxable income every
  year); an invested balance is a `TaxableBrokerage`. Parking them in this
  class would hide their tax facts.

## How it's taxed

- **Not at all, inside the model** — a 0% yield throws off no interest, so there
  is nothing to report. The ledger's tax columns stay at zero every year.
- The *events* that move the pool carry the tax: a brokerage sale that deposits
  proceeds here books its `realized_gain` on the brokerage position, and the
  resulting tax bill arrives as a separate `OneTimeFlow` line
  ([`flows.md`](flows.md)). The pool itself just holds the cash.
- If the real accounts behind this pool start earning material interest, that
  interest is ordinary income and ACA MAGI in real life — model it by moving
  the yield-bearing slice into a `Cash` position, not by giving this one a rate.

## MAGI impact

*Unqualified "MAGI" means **ACA MAGI** (§36B) — the \$128,600 cliff (400% FPL,
family of four, 2026). See `docs/research/2026-tax-aca-findings.md` §8.*

- **Spending from this pool is MAGI-free.** Principal out of a bank account is
  not income, so in a year the household is threading the cliff, cash on hand is
  the cleanest funding source there is — it pays the bills while leaving the
  entire MAGI budget for a Roth conversion or gain harvest.
- Because the class earns nothing, it also *manufactures* no MAGI — unlike a
  real \$500k cash pile at 4%, which generates \$20k of MAGI you never chose.
  The model's zero-yield assumption is therefore slightly flattering; keep the
  pool right-sized so the error stays small.
- Deposits into the pool are not deductions and withdrawals are not income:
  every MAGI consequence lives on the position or event on the other side of
  the flow.

## Tax minimization

1. **Right-size it.** The pool exists to cover near-term spending and to absorb
   event proceeds; every dollar beyond that job is drag with no offsetting
   yield, even in the model.
2. **Route yield elsewhere.** If a slice of the real balance sits in a
   money-market fund, model that slice as `Cash` with a `distribution_yield` so
   its interest hits `taxable_income` — the ACA math is wrong otherwise.
3. In drawdown years, **spend this pool first** when under the cliff: \$0 of
   MAGI per dollar of spending, versus \$1 for a Traditional withdrawal.

## Growth maximization

Not applicable — deliberately. The lever is *size*, not return: hold enough to
cover the plan's scheduled outflows plus a buffer, and keep the rest in assets
that are allowed to grow. `scheduled_flows` makes the draw-down explicit, and
the class raises (naming the year) the moment a plan overdraws it — an
overdrawn plan is a wrong answer, not a warning.

## Traps

- **A zero balance year is one bad surprise from an overdraft.** The projection
  raising on a negative balance is the model catching what a real household
  would cover with a credit card or a forced sale.
- **The merged pool hides account-level detail.** FDIC limits, sweep yields and
  the checking/savings split are invisible here; the position's `notes` must
  say what was merged and when.
- The real savings account behind today's balance is labelled "Brokerage" on
  the portal — if it actually holds funds, it belongs in `TaxableBrokerage`
  with a real `cost_basis`, because a sale would then be a taxable event.

## Passing it on

Same story as any cash — see [`cash.md`](cash.md) for the full version:
POD/TOD or the revocable trust skips CA probate; **no step-up because there is
no gain**, so dying cash-rich wastes the step-up a stock dollar would have
gotten; the estate still needs some liquidity for final expenses and any estate
tax (due 9 months after death, federal only above \$15M/person, 2026).

## In this model

`CashOnHand` subclasses `EquityType` directly, not `InvestmentAccount` — it has
no growth, no yield, no contribution windows, so it gets none of that
machinery. `market_value` is the balance; `scheduled_flows` maps year → amount
**into** the pool in today's dollars (+deposit, −withdrawal). A deposit books
negative household `cash_flow` (the pool absorbed that cash) and a withdrawal
books positive, per the sign convention in `base.py`. Period 0 books no flows —
it is a snapshot. A projection that would take the balance negative raises a
`ValueError` naming the year.
