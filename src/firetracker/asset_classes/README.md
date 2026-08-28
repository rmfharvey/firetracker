# Asset-class notes

One `.md` per asset class, sitting next to the code that models it. Each answers
the same four questions — **what makes it grow**, **how it's taxed**, **how to
minimize the tax**, **how to maximize the growth** — plus the traps and how the
class in this repo represents it.

These are learning notes, not tax advice. Every number carries the year it is
true for. Federal/CA parameters are post-OBBBA 2026 and cross-checked against
`docs/research/2026-tax-aca-findings.md`; anything unverified is marked ❓.

| Notes | Class | Module | Status |
|---|---|---|---|
| [cash.md](cash.md) | `Cash` | `accounts.py` | done |
| [cash_on_hand.md](cash_on_hand.md) | `CashOnHand` | `accounts.py` | done |
| [taxable_brokerage.md](taxable_brokerage.md) | `TaxableBrokerage` | `accounts.py` | done, no position |
| [retirement_accounts.md](retirement_accounts.md) | `TraditionalAccount`, `RothAccount` | `accounts.py` | done |
| [hsa.md](hsa.md) | `HSA` | `accounts.py` | done |
| [debt.md](debt.md) | `AmortizingLoan`, `Mortgage` | `debt.py` | done |
| [home.md](home.md) | `Home` | `home.py` | done |
| [startup_equity.md](startup_equity.md) | `StartupEquity` | `startup_equity.py` | done |
| [flows.md](flows.md) | `OneTimeFlow` | `flows.py` | done — a bookkeeping device, not an asset class |

## The four tax buckets

Nearly every strategy in these notes is a consequence of which bucket a dollar
sits in, so it is worth holding all four in your head at once:

| Bucket | In | Growth | Out | Positions |
|---|---|---|---|---|
| Taxable | after-tax | dividends + realized gains taxed yearly | basis returns free, gain at LTCG rates | cash, brokerage |
| Tax-deferred | pre-tax | untaxed | 100% ordinary income | Traditional 401(k)/IRA |
| Tax-free | after-tax | untaxed | untaxed | Roth 401(k)/IRA, QSBS gain, §121 gain |
| Triple-free | pre-tax | untaxed | untaxed *if medical* | HSA (federal only — not CA) |

**Asset location** falls straight out of the table: the highest-expected-growth
holdings belong in the tax-free bucket (growth is never taxed), interest-bearing
and high-turnover holdings belong in the tax-deferred bucket (their income would
be taxed at ordinary rates either way), and the taxable bucket wants
low-turnover equity that can be held for decades and harvested deliberately.

**California conforms to none of the good parts.** No QSBS exclusion, no HSA
recognition, no preferential capital-gains rate (gains are ordinary income, up to
13.3%). Assume a federal strategy is CA-taxable until you have checked otherwise.

## MAGI — the constraint that shapes the plan

Ages ~50–64, before Medicare, the binding constraint is not the tax bill; it is
**ACA MAGI** against a hard **\$128,600** cliff (400% FPL, family of four, 2026).
One dollar over and the entire year's premium tax credit is \$0 — an effective
marginal rate in the hundreds of percent. Every note has a `## MAGI impact`
section; this is the summary.

**"MAGI" is four different numbers.** In this repo, unqualified MAGI means **ACA
MAGI (§36B) = AGI + tax-exempt interest + excluded foreign earned income +
non-taxable Social Security**, computed on the *household* (filer, spouse, and any
dependent required to file). The others — IRMAA (65+, 2-year lookback), NIIT
(\$250k MFJ), Roth-contribution MAGI — must be named explicitly. Definitions and
sources: `docs/research/2026-tax-aca-findings.md` §8.

Because it starts from **AGI**, only **above-the-line** items move it. The standard
deduction, itemized deductions, and personal-residence mortgage interest do not.

| Source | MAGI added per \$1 of spending funded | Notes |
|---|---|---|
| HSA contribution | **−\$1** | above-the-line; the only lever that *lowers* MAGI |
| Qualified HSA distribution | \$0 | premiums don't qualify pre-65; deductibles/copays do |
| Qualified Roth withdrawal | \$0 | contribution basis + seasoned conversions |
| Loan proceeds (HELOC, margin, cash-out) | \$0 | borrowing is not income |
| Cash principal spent | \$0 | but the interest it earns is unavoidable MAGI |
| §121-excluded home-sale gain | \$0 | first \$500k of primary-residence gain |
| **QSBS-excluded gain** | **\$0** | tax-free exit *and* keep subsidies |
| 1031 exchange | \$0 | deferral, so no MAGI event |
| ISO exercise | \$0 | AMT item only, not regular income |
| Taxable brokerage sale | **gain fraction of the lot** | basis is invisible — high basis = cheap spending |
| Net rental income | after opex, interest, **and depreciation** | depreciation makes it cash-positive, MAGI-light |
| Traditional withdrawal | **\$1** | worst efficiency of any funding source |
| Roth conversion | **\$1 with no cash received** | competes for the same room |
| Interest, dividends, non-QSBS gain | **\$1** | arrives whether or not you want it |

Four rules that fall out of the table:

1. **A 0% tax rate is not 0 MAGI.** Harvested gains count in full even when the
   federal tax is zero. The 0% LTCG ceiling (~\$98,900 taxable) and the ACA ceiling
   (\$128,600 MAGI) are separate tests; the tighter one governs.
2. **Munis don't help.** Tax-exempt interest is added back.
3. **Conversions and harvests compete for one budget.** Dividends and interest are
   drawn first, involuntarily; what's left is the discretionary room. Model it as a
   yearly budget, not a per-strategy limit.
4. **Big-income years are efficient years.** Once the cliff is crossed (a house
   sale, a taxable exit slice), the subsidy is already gone — stack conversions and
   harvests into that same year.

**What the ledger can express now.** Two of the three gaps are closed:
`above_the_line_deduction` carries HSA contributions and pre-tax deferrals (the
only entries that *lower* MAGI), and `excluded_gain` carries §121 and §1202 gain
that never enters AGI. So a first-cut ACA MAGI is:

```
taxable_income + realized_gain − above_the_line_deduction
```

**Still missing.** No muni add-back. No way to mark a `taxable_income` dollar as a
Roth conversion rather than a withdrawal — they are taxed identically but only one
of them hands you cash. No household aggregation, no dependents' income, and no
non-taxable Social Security. The cliff must be evaluated as a **hard step** with a
December true-up (it is reconciled on Form 8962), not as a smooth annual function.
All of that belongs in `src/firetracker/tax/`, alongside the QSBS cap that already
lives there.

## What the daughters actually inherit

The plan has a second goal beyond funding retirement: what reaches two daughters
at the second death. A gross estate number is misleading, because **a dollar is
worth wildly different amounts depending on which bucket it dies in**. Each note
has a `## Passing it on` section; this is the summary. Parameters and sources:
`docs/research/estate-transfer-findings.md`.

| Dies in | What she gets | Her tax | Rank |
|---|---|---|---|
| Roth 401(k)/IRA | 10 more years of tax-free compounding, then a lump | **none** | best |
| Taxable brokerage | basis stepped up to death-date value | ~none on immediate sale | best |
| Real estate | basis stepped up; recapture and 1031 deferral erased | ~none on sale, **but reassessed property tax if kept** | good |
| Startup equity held to death | basis stepped up; CA 13.3% defused | ~none | good |
| Cash | face value | none — but no gain was there to step up | neutral |
| Traditional 401(k)/IRA | must be emptied within 10 years | **100% ordinary income** at her rate | bad |
| HSA | entire balance, immediately | **100% ordinary income in one year** | worst |

Three consequences the projection should reflect:

1. **Report legacy value net of this haircut**, not as one gross number. A \$600k
   Traditional balance is not \$600k to a daughter in her 32% bracket.
2. **Roth conversions are legacy planning.** They move tax from your 10–12%
   retirement bracket to her 32%+ working bracket — a reason to convert past your
   own break-even.
3. **Spend order flips.** Spend cash, then Traditional, then the HSA (reimbursing
   the receipt shoebox before the second death); hold stepped-up assets to the end.

**The mechanics that are not any one asset's problem:**

- **Beneficiary designations override the will and the trust.** Retirement accounts
  and HSAs pass by form, TOD/POD covers bank and brokerage accounts. Stale forms
  are the single most common failure in an otherwise good estate plan.
- **A revocable living trust** is how California probate is avoided — CA statutory
  fees are computed on **gross** value, so a house alone justifies it. It is also
  the only place staggered distribution ages, a trustee, and guardian nominations
  can live.
- **Title community assets as community property** (with right of survivorship) for
  the **100% step-up at the first death**. Joint tenancy gets half.
- **File Form 706 at the first death** even with no tax due — that is the only way
  the survivor keeps the deceased spouse's \$15M exclusion (portability).
- **Equalization between two daughters** is the practical hard part, because the
  assets are not divisible: one house, one startup position, several accounts.
  Decide sale-vs-buyout in advance rather than leaving them to negotiate.
- California has **no estate or inheritance tax**. Federal is \$15M/person,
  \$30M/couple (2026), 40% above — only the startup-exit scenario reaches it.

## How tax facts map onto the ledger

`LedgerRow` (see `base.py`) is deliberately thin — a position reports *facts*,
and bracket math happens later in one place:

- `taxable_income` — ordinary income thrown off this year: interest, net rent,
  Traditional withdrawals, Roth conversions.
- `realized_gain` — capital gain actually realized, **after** exclusions (§121,
  QSBS), because the exclusion is a property of the position, not of the household.
- `deductible_expense` — mortgage interest and similar, for a household that may
  or may not itemize.
- `cash_flow` — pre-tax cash to/from the household. Tax on it is not netted here.

What the ledger deliberately cannot express yet, and what a household-level tax
model will have to own: brackets and the standard deduction, ACA MAGI and the
\$128,600 cliff, AMT, NIIT, withdrawal ordering across positions, and the
pre-tax-to-after-tax haircut on tax-deferred balances.
