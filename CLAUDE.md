# FIRE Tracker — CLAUDE.md

## Re-architecture (in progress, branch `Rearchitect`)

Old v1 (Vite/React/TS) engine+UI deleted. Rebuilding Python-first.

**Why Python-first:** Ross must be able to read and hand-edit the model directly —
no black-box UI layer standing between him and the numbers.

### Core architecture

- **Everything is a parameterized class instance modeling one financial position**
  (an equity holding, a debt/mortgage, a cash/brokerage account, a retirement
  account, a real-estate position, startup equity w/ vesting+waterfall, etc.).
- **Every class has a temporal component.** Each instance knows how to project
  itself forward year-by-year (or period-by-period) from *today* into the future,
  given its parameters — not a separate "engine" that mutates opaque state.
- **Parameters are explicit and user-settable** at construction: expected YoY
  growth/return, contribution/withdrawal schedule, tax treatment, vesting
  schedule, mortgage terms, etc. No hardcoded assumptions buried in logic.
- Base plan (no startup) must stand alone; startup positions are additive overlays,
  not a fork of the model.
- Prefer plain dataclasses + explicit methods over frameworks/magic. Ross should
  be able to open a class file and understand + tweak it without spelunking.
- **No `__all__` in individual modules.** It is bookkeeping that drifts out of
  sync with the code and adds nothing when reading a file. The one export list
  lives in `asset_classes/__init__.py`, as explicit imports.

### Data / testing

- **Polars** is the time-series representation for projections — asset
  class projection methods return/accept `pl.DataFrame` (or produce one when
  composed into a portfolio-level projection). Use polars in tests to assert
  on projected series (values at specific years, growth trajectories) rather
  than hand-rolled loops.
- No pandas. No JS/TS anywhere in the new architecture.

### Domain reference

**Two goals, not one.** Fund retirement *and* plan what reaches the two daughters
at the second death. Legacy value must be reported **net of inheritance tax
treatment** — a Roth dollar, a stepped-up brokerage dollar, a Traditional dollar
and an HSA dollar are worth very different amounts to a daughter. Estate
parameters: `docs/research/estate-transfer-findings.md`.

Full spec: `docs/initial_info.md`. Prior design notes / research corrections
(still valid): `PLAN.md`, `docs/research/`. Known asset classes needed: cash,
taxable brokerage, trad/Roth retirement accounts, HSA, mortgage/debt, real
estate positions (San Mateo house, Truckee condo, potential Truckee house),
startup equity with vesting + liquidation waterfall (Specter, Summitry) incl.
QSBS treatment.

### Asset-class notes (this repo is also a teaching tool)

Every asset class ships a sibling `.md` in `src/firetracker/asset_classes/` —
plain English on **what makes it grow, how it's taxed, MAGI impact, tax
minimization, growth maximization, passing it on**, plus traps and which
parameters implement each tax fact. Ross
uses these to learn the domain, so: concise (70–110 lines), every number carries
its year and filing status, California non-conformity and ACA-MAGI impact always
called out, unverified claims marked ❓.

Index + shared conventions (the four tax buckets, how tax facts map onto
`LedgerRow`): `src/firetracker/asset_classes/README.md`.

**Adding or re-taxing an asset class updates its `.md` in the same change.** Use
the `asset-class-research` skill (`.claude/skills/asset-class-research/`) — it
carries the template, the workflow, and the style rules.

### Layout

```
src/firetracker/asset_classes/   # all position classes live here
  base.py    EquityType — conventions, project() -> pl.DataFrame, JSON load/save
  debt.py    AmortizingLoan, Mortgage        + debt.md
  home.py    Home                            + home.md
  startup_equity.py  StartupEquity           + startup_equity.md
  accounts.py  InvestmentAccount base + Cash, TaxableBrokerage,
               TraditionalAccount, RothAccount, HSA, CashOnHand
               + cash.md, taxable_brokerage.md, retirement_accounts.md, hsa.md,
                 cash_on_hand.md
  flows.py   OneTimeFlow — single-year cash lines   + flows.md
  README.md  index of the asset-class notes, the four tax buckets, MAGI, legacy
src/firetracker/events.py        # scenario events: SellPosition, SellAndReinvest,
                                 #   AcquirePosition, ChangeLiquidity
src/firetracker/tax/             # rules that span positions
  qsbs.py    the per-issuer §1202 cap: apply_issuer_caps, cap_projection
  capital_gains.py  sale_tax — flat-rate first cut, ahead of the brackets engine
src/firetracker/portfolio.py     # Portfolio: all positions summed over time
src/firetracker/tracking.py      # Scenario(Portfolio): loads a snapshot directory
src/firetracker/ui/
  inspector.py            AssetInspector — one position
  portfolio_inspector.py  PortfolioInspector — the whole balance sheet
equity_tracking/
  2026-08-08/                    # a dated vintage of reality, one JSON per position
  <scenario>/scenario.json       # a scenario plan: {"base": "latest"|dir, "events": [...]}
  <not-a-date>/                  # alternative models / futures
test_scripts/                    # hand-run launchers, edited by commenting lines out
tests/                           # pytest, asserts on polars frames
.claude/skills/scenario-planning/  # turning a what-if request into a scenario.json
```

Run: `uv sync --extra dev && uv run pytest`

### Portfolio — combining positions

`Portfolio` sums the positions into one balance sheet through time. The maths is
deliberately dull (stack each ledger, group by year); all the behaviour lives in
the positions where it can be read and changed.

```python
book.totals(40)          # one row/year: asset_value, liability, equity/net_worth,
                         #   cash flow, tax columns, net_worth_change, net_worth_growth
book.by_position(40)     # wide: one column per position
book.by_kind(40)         # wide: one column per asset class
book.summary(40)         # start/end net worth, real CAGR, peak liability
book.without("Specter founder grant", ...)   # copy minus those — the base plan
book.only("real_estate")                     # copy of just that KIND
```

- `net_worth_change` / `net_worth_growth` are **null in row 0** — no prior year to
  compare against, and a zero there would read as "flat" rather than "unknown".
- `start_year` **raises** if positions carry different vintages. Summing a 2026
  snapshot with a 2027 one puts different years' dollars in one row.
- `Scenario(Portfolio)` adds only loading + provenance; the projection maths is shared.

### Snapshot vintages are a record, never overwritten

Directories under `equity_tracking/` **named as ISO dates** are vintages of
reality. Take a new one by copying the last and updating numbers; the old stays.
`Scenario.reality()` picks the newest, so a new snapshot needs no code change
(`latest_vintage()`, `snapshot_vintages()`). Non-date directories are models of
futures, loaded by name.

Simulations project over a copy and **never write back**. `Portfolio` has no
save at all. `Scenario.save(dir)` requires an explicit target and raises
`FileExistsError` rather than clobbering — a projection that quietly rewrote a
snapshot would destroy the only copy of what it was checked against.

### Scratchpad UI

Two classes, both "controls left, pyqtgraph plot right". Test tools for building
intuition, not an app; keep them plain.

`AssetInspector` — one position, every parameter editable.
`PortfolioInspector` — all positions, tick/untick each, totals or breakdown views.

```python
position.ui / position.launch_ui()     # AssetInspector
portfolio.ui / portfolio.launch_ui()   # PortfolioInspector
```
```bash
uv run --extra ui python -m firetracker.ui                            # portfolio, newest vintage
uv run --extra ui python -m firetracker.ui equity_tracking/2026-08-08 # position picker
uv run --extra ui python -m firetracker.ui equity_tracking/2026-08-08/hsa.json
uv run --extra ui python test_scripts/launch_portfolio.py
uv run --extra ui python test_scripts/launch_inspectors.py
```

- **Never writes to disk.** Nothing in `ui/` calls `to_json`. Enforced by a test.
- Unticking a position in the portfolio view **rebuilds the projection without
  it** rather than subtracting its line, so its liabilities go too.
- Edits go to a copy of `to_dict()`, and each change **rebuilds** the position via
  `from_dict` rather than setting attributes — so `__post_init__` still runs
  (`Home` re-syncs its mortgage) and the window matches what the same numbers in
  a file would give.
- Editors are generated from `dataclasses.fields` + type hints, so a new asset
  class gets a UI for free. Nested `EquityType` fields recurse into a group box.
- Qt is an optional extra (`--extra ui`) and is imported lazily inside
  `EquityType.ui` — the model layer stays polars-only.
- `_ui` is a plain class attribute on both `EquityType` and `Portfolio`,
  deliberately un-annotated so dataclass ignores it and it never reaches `to_dict`.

### Snapshots

Every position initializes from JSON. One file = one position as of one date.

- `"type"` names the class (registry is auto-populated by `__init_subclass__`),
  so `from_json(path)` builds the right class without the caller knowing.
- `as_of` dates the snapshot and drives `start_year` — period 0 is the year the
  numbers were actually true. It is the file *content*, not the filename or the
  directory, that dates a snapshot; layout is therefore free-form.
- `Scenario.load(dir)` takes the newest snapshot per position (keyed on `name`);
  `as_of=` rewinds to what was known on a date.
- Loading is **strict**: unknown keys raise rather than silently defaulting.
  These files are hand-edited, and a typo that becomes a default is a wrong
  answer with no symptom. Keys starting with `_` are comments.
- `notes` on every position records where the numbers came from and what is a
  guess. Enforced by a test for the dated vintages under `equity_tracking/`.
- **`market_value` is today's value, `cost_basis` is what was paid.** The field was
  called `initial_value` and that read as "purchase price" to everyone including
  Ross, so it was renamed (the projection method `market_value(period)` became
  `value_at(period)` to free the name). A leftover `initial_value` key now fails to
  load rather than silently defaulting. Note `cost_basis` defaults to
  `market_value` when omitted — i.e. **no embedded gain, so a sale looks tax-free**;
  set it explicitly on anything with appreciation.
- `to_json()` writes every parameter including defaults, so a saved file doubles
  as a menu of what can be tuned.

### Status

Old JS/TS engine deleted (staged in working tree, not yet committed — confirm
with Ross before committing).

Done: `EquityType`, `AmortizingLoan`/`Mortgage`, `Home` (levered, Prop-13
property tax, rentals, sale with §121 exclusion), `StartupEquity` (waterfall +
OBBBA QSBS tiers), the account family in `accounts.py` (all four tax buckets),
JSON snapshots + `Scenario`, `tax/qsbs.py`. **282 tests green.**

All four tax buckets now exist, so the ledger can express a first-cut ACA MAGI:
`taxable_income + realized_gain − above_the_line_deduction`. `LedgerRow` gained
`above_the_line_deduction` for HSA contributions and pre-tax deferrals — the only
entries that *lower* MAGI, since ACA MAGI starts from AGI.

**A Roth conversion is a `TraditionalAccount` withdrawal plus an equal
`RothAccount` contribution** — taxable income appears, cash nets to zero.

`LedgerRow` also gained `excluded_gain` — gain excluded from *federal* gross income
(§121, §1202), so never in AGI and never in ACA MAGI. State conformity differs
per exclusion: CA conforms to §121, not to §1202, so a QSBS position's CA-taxable
gain is `realized_gain + excluded_gain`.

The dated vintages under `equity_tracking/` — 10 positions, **household equity \$1,740,525 today**
(\$1,434,285 excluding the startup): real estate \$882,831, startup \$306,240,
tax-deferred \$219,313, tax-free \$198,446, HSA \$79,740, cash \$53,956.

Real estate (Ross, 2026-08-08): San Mateo **\$1,570,000 market / \$1,300,000
purchase price**, Truckee condo **\$570,000 / \$380,000**. `market_value` is market
value, `cost_basis` is the purchase price — the distinction decides the tax on a
sale, and today it means a San Mateo sale is **fully §121-excluded (~\$199k gain,
zero tax, zero ACA MAGI)** while the condo's ~\$156k gain is **fully taxable** with
no exclusion. Both `assessed_value` figures are still placeholders: Prop 13 sets the
base to the purchase price at close and grows it 2% nominal, so **the purchase year
of each property is the missing input.** San Mateo's 6% rate now reconciles the
carrying cost with the spec (\$8,372/mo ex-maintenance vs ~\$8,500) — the old
mismatch was the placeholder 3% rate.

It also has **two** Specter grants — 30,000 shares on a 4-year vest and 57,000 on a 6-year vest, both from
2025-05-26 with a 1-year cliff, both exercised together on 2025-09-03. Split
because the schedules differ; the waterfall is linear in `ownership_pct` so the
split is payout-neutral.

### Cross-position tax rules live in `src/firetracker/tax/`

A position knows its own facts. Anything that depends on the rest of the
household — brackets, ACA MAGI and the cliff, NIIT, withdrawal ordering — belongs
here, operating on a set of positions.

First tenant: `tax/qsbs.py`. **The §1202 cap is per taxpayer, per issuer, and
cumulative** (greater of \$15M reduced by eligible gain used in prior years, or
10× the basis of that issuer's stock sold this year). It is *not* per grant, so no
position can enforce it. Each snapshot therefore carries the full \$15M and
`apply_issuer_caps()` / `cap_projection()` allocate the single cap across every
position sharing an `issuer`, in year order, best exclusion tier first.
**Projecting QSBS positions with plain `combine()` double-counts the exclusion** —
use `cap_projection()`. Note the reduction is by *eligible* gain, not excluded
gain: a 3-year sale spends \$15M of cap to exclude only \$7.5M.
**Placeholders flagged in each file's `notes`:** mortgage rate and remaining term
on both homes (the San Mateo all-in does not reconcile with the spec's $8,500/mo),
and Specter's whole cap table — `ownership_pct`, `common_pool_pct` and
`preference_stack` are the spec's LEAN guesses. Three facts from Specter's
founder/CFO replace all of them: pro-forma fully-diluted share count,
participating vs non-participating preferred, blended SAFE cap.

Specter facts confirmed by Ross (2026-08-08): 87,000 ISOs early-exercised in full
on 2025-09-03 at \$0.35 with **zero spread** (so no AMT preference ever existed,
and a disqualifying disposition would create \$0 of ordinary income), 83(b) filed
on **Form 15620**. Exercise was ~3 months into vesting, before the cliff. QSBS
100% federal exclusion from 2030-09-03 for both grants, since the clock runs from
acquisition (= exercise), not from vesting. 20,433 of 87,000 shares vested today.

Asset-class notes written for all seven classes (two implemented, five ahead of
the code — they double as the design brief for each). Known gap called out in
`home.md`: depreciation and §1250 recapture are not modeled, so rental scenarios
are not yet trustworthy.

The 2026-08-08 vintage also holds six accounts read off the portals on
2026-08-08: Tesla 401(k) **split traditional/Roth on the spec's 60/40 guess — the
portal shows only the $365,520.93 plan total, and this split is the single most
valuable number still missing**; Roth IRA $52,237.63; joint savings $27,619.32 and
joint checking $26,336.31 (modeled as `Cash`; savings is labelled "Brokerage", so
if it holds funds rather than a money market it should become `TaxableBrokerage`);
HSA $79,739.55 with a $2,000 `cash_sleeve`. **No contributions are modeled on any
of them** — Ross's salary and deferral rate are still unknown, so these balances
only grow. There is no taxable brokerage account among them; worth confirming.

Branch `ScenarioPlanning` added the events overlay system (`events.py`):
`SellPosition`, `SellAndReinvest`, `AcquirePosition`, `ChangeLiquidity`, applied
pure over a base vintage via `equity_tracking/<name>/scenario.json`
(`{"base": "latest"|dir, "events": [...]}` — scenario dirs hold *only* that
file; `Scenario.save` refuses on a plan). Sale bookkeeping nets the household
to zero in the sale year: sold position `+P`, destination `−(P − T)`, a
`OneTimeFlow` (`asset_classes/flows.py`) books the tax `−T`. Tax is the
flat-rate `sale_tax` in `tax/capital_gains.py` (fed LTCG + NIIT + CA, with
`ca_taxes_excluded_gain` for §1202 non-conformity) — a placeholder until the
brackets/MAGI engine exists. `CashOnHand` is the household cash pool proceeds
settle against: zero growth by construction, `scheduled_flows`, raises on
overdraft. The 2026-08-09 vintage merged joint savings + checking into one
"Cash on hand" position (\$53,955.63). Positions also carry per-year liquidity
(liquid/semiliquid/illiquid) with a `liquidity_changes` schedule, a ledger
`liquidity` column and a `by_liquidity` pivot; `PortfolioInspector` gained
hoverable event markers, an event editor panel, and a by-liquidity view.
Worked example: `equity_tracking/sell_sanmateo_2028/`. Authoring a scenario
from a natural-language what-if: the `scenario-planning` skill
(`.claude/skills/scenario-planning/`).

Next: household composition over the positions — the ACA-MAGI budget (the
constraint the whole drawdown is solved against), withdrawal ordering, brackets,
and contributions once income is captured.

Known gaps: no position reports a capital **loss** (`realized_gain` is clamped at
0 repo-wide), so a \$0 startup exit shows no deductible loss and no §1244 ordinary
loss. `Home` does not model depreciation or §1250 recapture, so rental scenarios
are not yet trustworthy.
