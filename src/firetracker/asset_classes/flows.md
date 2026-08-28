# One-time flows — bookkeeping lines, not an asset class

*Implemented: `OneTimeFlow` in [`flows.py`](flows.py). No standing position —
instances are created by scenario events.*

A `OneTimeFlow` is a single-year cash event on the household ledger: the tax
bill on a sale, a year of tuition, a wedding. It exists so those events show up
as their own line instead of being smuggled into some account's parameters,
and so a scenario's cash arithmetic closes.

## What it is

- Two parameters: `amount` (signed, **positive = cash into the household**, the
  `base.py` convention) and `flow_year` (the calendar year the cash moves).
- `cash_flow` equals `amount` in `flow_year` and zero in every other year.
  Nothing else ever lights up: `asset_value` and `equity` are always zero, and
  `market_value` must be 0 — construction raises otherwise, because a flow has
  no balance. Money that persists belongs in a position (usually `CashOnHand`).
- `KIND` is `"flow"`, so these lines can be filtered in or out of any
  portfolio breakdown.

## What it deliberately does not carry

**No tax facts of its own.** A `OneTimeFlow` never books `taxable_income`,
`realized_gain`, or any deduction. The *event that creates it* decides the tax:
a sale books its gain on the position that was sold, and the resulting tax bill
then arrives here as plain negative cash. Giving the flow line its own tax
columns would double-count the event.

Amounts are in today's dollars like everything else in the model; a flow years
out is implicitly assumed to keep pace with inflation (state its nominal-year
value in `notes` if that matters).

## Traps

- **Sign errors.** A tax bill is *negative* (cash out). The class cannot detect
  a bill entered as a windfall — the sign is the meaning.
- A recurring cost is not a `OneTimeFlow`; one line per year is a smell that
  the cost belongs as a parameter on a real position or a future spending model.
