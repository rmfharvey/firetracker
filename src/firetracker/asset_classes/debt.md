# Debt — how it works

*Implemented: `AmortizingLoan`, `Mortgage` in [`debt.py`](debt.py).*

A loan is a negative position: it owns no asset, so its entire balance-sheet
contribution is liability, and its entire cash-flow contribution is negative. But
a **fixed-rate** loan is also the only position in the model that is *helped* by
inflation, which is why the code runs its schedule in nominal dollars and deflates
each year back into real ones.

## What makes it grow (and shrink)

- **Interest accrues** on the outstanding balance monthly — the loan "grows" only
  in the sense that the cost is proportional to what is still owed.
- **Amortization shrinks it.** A level payment is mostly interest early and mostly
  principal late, so early years build almost no equity and late years build it
  fast. Prepayments hit principal directly and remove all future interest on that
  dollar — the return on a prepayment is exactly the loan rate, risk-free.
- **Inflation shrinks it in real terms, which is the point.** A fixed \$6,500/mo
  payment at 2.5% inflation costs ~55% as much in year 25. The nominal balance is
  contractual; its real burden decays every year. `AmortizingLoan` models this
  explicitly (`inflation_rate`; set it to 0 to read the schedule nominally).

## How it's taxed

- Borrowed money is not income, and repaying principal is not deductible.
- **Mortgage interest** on up to **\$750,000** of acquisition debt on a primary or
  second home is deductible — but only if you **itemize**, which means the total of
  mortgage interest + SALT + charity must beat the **\$32,200** standard deduction
  (MFJ 2026). The SALT cap is ~\$40k for 2026 with a high-income phase-down and a
  scheduled drop back to \$10k in 2030 ❓ verify before relying on it.
- **Rental-property interest** is different and better: a business expense netted
  against rent, no itemizing required, no \$750k limit.
- Consumer/auto/student interest: not deductible (narrow student-loan exception).
- **HELOC/second-lien interest** is deductible only to the extent the proceeds
  bought or improved the home.
- Because deductibility is conditional, the honest comparison for a paydown
  decision is the **after-tax** rate: `rate × (1 − marginal_rate)` only if the
  interest is actually deducted at the margin, otherwise the full rate.

## MAGI impact

- **Borrowing is not income, so loan proceeds are zero MAGI.** A HELOC draw, a
  margin loan, or a cash-out refi funds spending with no effect on ACA eligibility
  at all. That makes debt the emergency valve in a December when a conversion or a
  forced distribution has pushed you toward the \$128,600 cliff.
- **Repaying principal is not deductible**, so debt service does not reduce MAGI —
  a large mortgage raises the cash you must raise each year without buying any
  subsidy headroom. Leverage is MAGI-neutral on the way in and MAGI-hostile on the
  way out.
- **Personal-residence mortgage interest does NOT reduce MAGI.** It is an itemized
  deduction, below AGI, and ACA MAGI starts from AGI. This is the most commonly
  misunderstood item in the whole calculation.
- **Rental-property interest DOES reduce MAGI**, because it nets against rent above
  the line. Same dollar of interest, completely different ACA consequence,
  depending on whether the property is rented.
- Net: keep borrowing capacity available (an unused HELOC established *while* you
  still have income) as cliff insurance, and remember that servicing debt from
  Traditional withdrawals is the most MAGI-expensive way to pay it.

## Tax minimization

1. **Keep the deductible debt, retire the non-deductible debt.** Order paydowns by
   after-tax rate, not by balance or by which one annoys you.
2. **Check whether you are itemizing at all.** For a mid-size mortgage in a
   post-OBBBA world, many households take the standard deduction and get *no*
   benefit from mortgage interest — which makes the effective cost the full rate.
3. **A rental converts the same interest into an always-deductible expense.** If a
   property is going to be rented, the interest treatment improves.
4. **Trace HELOC proceeds to improvements** if you want the interest deductible;
   keep the paperwork that proves it.
5. **Borrowing instead of selling** avoids realizing a gain — a margin loan or
   HELOC can bridge a spending need in a year you are protecting the ACA cliff or
   the 0% LTCG bracket. It is leverage; price the risk honestly.

## Cost minimization (the "growth max" analogue)

- **Do not prepay a fixed loan whose rate is below your expected real return.** A
  3% mortgage against a 5% real portfolio is a spread you are paid to keep, and
  inflation is eroding the payment besides. Prepaying is a guaranteed 3% — fine as
  a bond substitute, poor as a growth strategy.
- **Do prepay anything above your expected return**, and anything non-deductible.
- **Refinance when the rate saving recovers closing costs inside your remaining
  horizon**; recasting (after a lump-sum paydown) lowers the payment without a
  new note.
- **Never take an ARM you cannot survive at its cap** in a plan whose whole
  premise is that fixed payments decay in real terms.
- In FIRE terms, a large fixed mortgage raises required withdrawals early and
  frees them later — a sequence-of-returns risk you can see in the projection.

## Traps

- **Payment ≠ cost.** Escrowed tax and insurance ride along in the payment but are
  not debt service; in this repo the `Home` owns those, and the loan reports only
  P&I.
- A payment that does not cover monthly interest never amortizes — `debt.py`
  raises rather than silently modeling negative amortization.
- Prepayment saves the *interest on the removed principal*, which is largest early
  in the loan and near zero late; the "save \$200k in interest!" headline shrinks
  drastically once you discount it and net out inflation.

## Passing it on

- **Debt does not die.** The lien stays on the property: the estate pays it, a
  daughter takes the house subject to it, or the property is sold to satisfy it.
  The asset's basis steps up at death — the loan does not shrink to match.
- **A cheap fixed mortgage is inheritable, and that makes it an asset.**
  Garn-St Germain (12 U.S.C. §1701j-3(d)) bars a lender from enforcing a
  due-on-sale clause on a transfer at the borrower's death to a relative who
  occupies the property. A 3% note in a 6% world is worth keeping — say so in the
  estate documents so nobody helpfully refinances or pays it off.
- **This strengthens the don't-prepay argument.** Prepaying converts a
  below-market fixed loan (inheritable, inflation-eroded) into home equity that
  would have stepped up anyway. Cheap debt at death is a gift.
- **Liquidity is the real risk.** Payments, property tax, and insurance keep
  running while an estate is settled and a house is marketed. Term life sized to
  the balance, or a cash reserve, is what stops a forced sale in a bad month.
- After death, mortgage interest is deductible to whoever owns and pays it — the
  estate/trust, or the daughter who took the property.

## In this model

`balance` and `monthly_payment` are quoted in **today's** dollars; the class
inflates them to the origination year, runs 12 real monthly payments per period,
then deflates balance, cash flow, and interest back to today's dollars.
`annual_rate` is the one **nominal** rate in the codebase. `extra_annual_payment`
is a real-dollar voluntary paydown; `payoff_year` retires the balance in a lump.
Interest is reported as `deductible_expense` — whether it is *actually* deducted
is the household layer's problem.
