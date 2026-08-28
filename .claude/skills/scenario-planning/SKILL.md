---
name: scenario-planning
description: Turn a natural-language what-if into a scenario plan — a scenario.json of events overlaid on a base vintage under equity_tracking/. Use when Ross asks to model a scenario or what-if, e.g. "in 2028, sell the San Mateo house, calculate taxes, put the proceeds in an S&P index fund", "model a Specter exit in 2031 that makes the stock liquid", "what if we buy the Truckee house in 2029", or any "in year X sell / buy / convert / exit" request.
---

# Scenario planning

A scenario is the base plan plus events: `equity_tracking/<name>/scenario.json`
holds `{"base": ..., "events": [...]}` and nothing else. `Scenario.load` applies
the events over the base vintage's positions at load time — the base stands
alone, and taking a new reality vintage flows into every `"latest"`-based plan
automatically. Events live in `src/firetracker/events.py`; the flat-rate sale
tax in `src/firetracker/tax/capital_gains.py`.

## Workflow

1. **Parse the request into events.** One directory per scenario,
   `equity_tracking/<snake_case_name>/`, holding **only** a `scenario.json`.
   `"base": "latest"` unless Ross names a specific vintage or sibling model.
   Match `position` / `source` strings to the exact `name` in the base
   vintage's files (`_find` raises listing what exists, so a typo is loud —
   but check first).
2. **Verify the tax treatment before writing rates.** Read the position's
   sibling `.md` note in `src/firetracker/asset_classes/` and `docs/research/`.
   A §121 primary-residence sale leaves `ca_taxes_excluded_gain` false (CA
   conforms); a §1202/QSBS sale sets it **true** (CA does not conform, so its
   taxable gain is `realized_gain + excluded_gain`). Write the reasoning —
   which exclusion applies, why these rates, what is a guess (❓) — into the
   event's `notes`. NEVER silently keep the defaults if the position's facts
   differ from them.
3. **Missing asset class?** If a reinvestment target needs a class that does
   not exist yet, create it *and* its sibling `.md` via the
   `asset-class-research` skill, in the exact same change.
4. **Load and sanity-check.** `Scenario.load("equity_tracking/<name>")`,
   project, and confirm the sale-year plumbing: sold position books `+P`,
   destination `−(P − T)`, tax `OneTimeFlow` `−T`, household `cash_flow` nets
   to zero; the sold position's `held` goes False from the sale year; no
   `CashOnHand` overdraft raise over the horizon.
5. **Report deltas vs base** (`Scenario.reality()`): horizon net worth, total
   tax paid, sale-year `cash_flow`, and the liquidity mix shift
   (`by_liquidity`). Flag known optimism explicitly — e.g. selling the primary
   residence models **no replacement housing cost**, so spending is understated
   from the sale year on.
6. **Offer the UI:**
   `uv run --extra ui python -m firetracker.ui equity_tracking/<name>`.
   Never write via the UI — `scenario.json` is the artifact.

## Event reference

All events share `name`, `year`, `description` (empty ⇒ generated one-liner),
`enabled` (false = skipped, for A/B-ing), `notes` (provenance — why it's here,
what is a guess). `"type"` names the class; unknown keys raise; `_`-prefixed
keys are comments. Sale events share the flat rates `fed_ltcg_rate` (0.15),
`ca_rate` (0.093), `niit_rate` (0.038) and `ca_taxes_excluded_gain` (false).

| Event | Does | Key params |
|---|---|---|
| `SellPosition` | Sell an existing position; after-tax proceeds land in a `CashOnHand` pool (created at zero if absent) | `position`, `deposit_to` (default `"Cash on hand"`), rates |
| `SellAndReinvest` | Sell one position; `P − T` becomes the opening balance of a NEW `InvestmentAccount` built from `target` | `source`, `target` (snapshot-style dict), rates |
| `AcquirePosition` | Inject a position bought in `year` — it books its own purchase outflow | `position` (snapshot-style dict) |
| `ChangeLiquidity` | Change a position's liquidity from `year` onward (exit/IPO makes stock sellable without selling it) | `position`, `to` (`liquid` / `semiliquid` / `illiquid`) |

```json
{"type": "SellPosition", "name": "Sell the condo", "year": 2029,
 "position": "Truckee condo", "deposit_to": "Cash on hand",
 "fed_ltcg_rate": 0.15, "ca_rate": 0.093, "niit_rate": 0.038,
 "ca_taxes_excluded_gain": false,
 "notes": "Rental condo, no §121 — ~$156k gain fully taxable at the flat first-cut rates."}
```
```json
{"type": "SellAndReinvest", "name": "Sell San Mateo, buy S&P", "year": 2028,
 "source": "San Mateo house",
 "target": {"type": "TaxableBrokerage", "name": "S&P 500 index fund",
            "growth_rate": 0.05, "notes": "real-return guess"},
 "fed_ltcg_rate": 0.15, "ca_rate": 0.093, "niit_rate": 0.038,
 "ca_taxes_excluded_gain": false,
 "notes": "Gain inside the $500k (MFJ) §121 exclusion, so T = 0; CA conforms to §121."}
```
Leave `acquired_year`, `market_value` and `start_year` **out of `target`** —
the event overwrites them (`market_value` becomes `P − T` at acquisition, not a
today-value to pre-compound). Only `InvestmentAccount` subclasses are accepted
as targets (first cut — they book the purchase outflow).

```json
{"type": "AcquirePosition", "name": "Buy the Truckee house", "year": 2029,
 "position": {"type": "Home", "name": "Truckee house", "market_value": 1500000,
              "notes": "spec's target price ❓"}}
```
```json
{"type": "ChangeLiquidity", "name": "Specter exit", "year": 2031,
 "position": "Specter founder grant", "to": "liquid",
 "notes": "IPO/exit makes the shares sellable; the position is not sold."}
```

## Hard rules

- **Scenario dirs hold ONLY `scenario.json`.** A position file alongside it
  raises at load. Dated vintages are a record — never write into one.
- **QSBS across multiple positions needs `cap_projection`, not plain
  `combine()`** — the §1202 cap is per issuer and plain summing double-counts
  the exclusion. See `src/firetracker/tax/qsbs.py`.
- **The flat rates are placeholders** until the household brackets/MAGI engine
  exists — good enough to rank scenarios, not to file. Say so in the event's
  `notes` every time.
- A sale in the vintage's own start year raises — period 0 is a snapshot, not
  a year of activity. Pick `year > start_year`.
- Events are pure overlays: nothing here mutates the base positions or writes
  to disk. `Scenario.save` refuses on a plan by design.
