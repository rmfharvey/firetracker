---
name: asset-class-research
description: Research an asset class and write or refresh its learning notes in src/firetracker/asset_classes/<name>.md — growth drivers, taxation, tax minimization, growth maximization. Use when adding a new asset-class position, when changing how an existing one is taxed or projected, when Ross asks "how does X actually work" about cash, brokerage, 401(k)/IRA/Roth, HSA, mortgage/debt, real estate, or startup equity/QSBS, or when a tax parameter needs re-verifying for the current year.
---

# Asset-class research

Every asset class in this repo ships a sibling `.md` next to its module. The
notes exist so Ross can *learn the domain*, not just run the model — a class
whose tax treatment he cannot explain is a class he cannot trust.

## Scope check

One `.md` per asset class, in `src/firetracker/asset_classes/`, named after the
module (`home.py` → `home.md`) or after the concept when several classes share
one story (`retirement_accounts.md` covers Traditional and Roth). Update
[`README.md`](../../../src/firetracker/asset_classes/README.md)'s index table in
the same change.

## Workflow

1. **Read what exists** — the module, its tests, the existing `.md`, and
   `docs/initial_info.md` for the household's actual position. The notes must
   describe *this* household's situation: MFJ, California, family of four, FIRE
   target ~50, ACA-subsidy-constrained, one QSBS-eligible startup position.
2. **Reuse verified parameters before researching new ones.**
   `docs/research/2026-tax-aca-findings.md` holds dated, sourced federal/CA
   figures (brackets, standard deduction, LTCG thresholds, contribution limits,
   QSBS tiers, ACA cliff). Cite those rather than recalling numbers.
3. **Research only the gaps**, with real sources — IRS publications and revenue
   procedures, the CA FTB for state treatment, and practitioner analysis for
   post-OBBBA changes. Then add anything newly verified to `docs/research/` with
   its date and source, so the next class can reuse it.
4. **Write to the template below.** Same headings, same order, every time — the
   notes are meant to be diffable and skimmable side by side.
5. **Close the loop with the code.** Name the parameters that implement each tax
   fact, and state plainly what the class does *not* model yet (e.g. depreciation
   recapture in `Home`). An unmodeled gap that is written down is a known
   limitation; an unwritten one is a wrong answer.

## Template

```markdown
# <Asset class> — how it works

*Implemented: `Class` in [`module.py`](module.py).*  |  *Planned: `Class`.*

<Two or three sentences: what this position actually is, and the one insight that
makes the rest of the note make sense.>

## What makes it grow
## How it's taxed
## MAGI impact             <- ACA MAGI per dollar, both directions
## Tax minimization        <- numbered, ordered by how much money it moves
## Growth maximization     <- for debt, retitle as cost minimization
## Traps
## Passing it on           <- what the two daughters get at the second death
## In this model           <- parameters, ledger columns, what is not modeled yet
```

`MAGI impact` must answer, in per-dollar terms: how much **ACA MAGI (§36B)** each
dollar of income or funded spending from this position adds — \$1, a fraction, \$0,
or (HSA contributions, pre-tax deferrals) **−\$1**; which parts are excluded from
gross income and so never enter AGI at all; whether any of it is involuntary
(dividends, interest, RMDs) rather than chosen; and what that implies for the
year's conversion/harvest budget against the \$128,600 cliff. Never write bare
"MAGI" for a non-ACA definition — say IRMAA MAGI, NIIT MAGI, Roth-contribution
MAGI. Definitions in `docs/research/2026-tax-aca-findings.md` §8.

`Passing it on` must answer: does basis step up; what the surviving spouse gets
vs what a non-spouse child gets; the tax the daughter actually pays and when; how
the asset transfers (beneficiary form, TOD, trust, deed); and what to do
differently *now* because of it. Parameters and sources live in
`docs/research/estate-transfer-findings.md` — reuse them, don't re-derive.

## Style rules

- **Concise beats complete.** Target 85–125 lines; ~150 only for the genuinely
  multi-headed ones (real estate, startup equity). If a fact would not change a
  decision or a model parameter, cut it.
- **Every number carries its year and filing status**: "\$500,000 (MFJ)",
  "2026: \$24,500". Undated numbers rot silently.
- **Escape every dollar sign as `\$`.** Markdown renderers (GitHub, VS Code
  preview) parse a `$...$` pair as inline LaTeX, so two unescaped amounts on the
  same line silently eat the text between them.
- **Always state the California treatment.** CA conforms to none of the good
  parts — no QSBS exclusion, no HSA recognition, no preferential LTCG rate,
  Prop 13 and Prop 19 on real estate. If a federal strategy is CA-taxable, say so.
- **The \$128,600 ACA cliff is the binding constraint on the whole plan** — which is
  why `MAGI impact` is its own section rather than a footnote in the tax section.
- **Mark unverified claims with ❓** and say what would verify them. Do not
  launder a guess into prose.
- Ordinary prose, no hedging boilerplate, no "consult a professional" filler
  beyond the one disclaimer already in `README.md`.
- Cross-link siblings with relative links (`[debt.md](debt.md)`) where the story
  genuinely continues there.
