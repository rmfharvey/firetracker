# FIRE Tracker — Financial Planning Spec

## Overview

This document captures the complete financial picture for building a FIRE (Financial Independence, Retire Early) tracker application. It consolidates data from multiple planning sessions and serves as the basis for a Claude Code implementation.

---

## Family Profile

- **Husband:** Ross Harvey, age 37 (born ~1989)
- **Wife:** Emily Harvey, age 37 (born ~1989)
- **Children:** 2 kids — one age 4, one 5 months (as of June 2026)
- **Filing status:** Married filing jointly
- **Current location:** San Mateo, Bay Area, California
- **Target location:** Truckee, California (move in ~7 years, by age 44)

---

## Career & Income

### Ross
- **Role:** Founding engineer at Specter (AI hardware/software startup)
- **Company:** Specter — "The autopilot for all physical environments." Builds ruggedized **Vision Sensor Nodes (VSN)** — PoE-powered edge-AI camera/sensor units in sealed metal enclosures (IP66–67, –20°C to 55°C), coordinated by "Mother Node" control boards, running on-device ML (Rockchip/RKNN runtime, VQA models) with a cloud platform (specter-app) for fleet management and customer deployments
- **Category:** Industrial / outdoor physical-environment monitoring & automation (edge AI + embedded hardware). Comparable cohort: industrial-AI/robotics (Bedrock Robotics, Sereact, Rebar AI tier)
- **Stage:** ~Year one of commercialization
- **Company size:** ~65 people (as of June 2026)
- **Company valuation:** ~$100,000,000 (pre-Series A)
- **Funding raised:** ~$50M via **SAFEs** (tranches, likely climbing caps) — **NOT priced preferred**. Series A is still pending/not yet priced. SAFEs convert to preferred at pricing; a below-cap Series A would convert SAFE holders at the lower price, diluting common (Ross) hardest
- **ARR:** ~$4M with path to ~$10M (as of ~March 2026) — rapid trajectory, with hardware margin drag vs. pure-software comps
- **Profitability:** Not near-term; capital-intensive hardware scaling expected across 3–5 more private rounds before IPO is realistic (industrial-hardware median 10–12 years from founding)
- **Investors:** ❓ Not confirmed — request pro-forma cap table
- **Ross's focus areas:** Electrical engineering (PCB design, PoE power systems, vision sensor hardware, IR LED drivers, Ethernet, ESD protection)

### Emily
- **Role:** Financial advisor at an RIA (Registered Investment Advisor)
- **Base salary:** ~$225,000/year
- **Bonus:** ~$100,000/year
- **Total compensation:** ~$325,000/year

### Post-Move Plan
- Both work part-time, combined ~$5,000/month ($60,000/year)
- Part-time work duration: Ages 44–55 (plan to stop at 55)

### Current Spending
- ~$22,000/month total (roughly breaking even, not saving beyond retirement contributions)
- This includes both the San Mateo house ($8,500/mo) and Truckee condo ($3,000/mo) costs
- Non-housing expenses: ~$10,500/month (includes expensive Bay Area childcare)

---

## Retirement Accounts (Detailed Breakdown)

| Account | Ross | Emily | Total |
|---------|-----:|------:|------:|
| 401(k) | $214,079.24 | $392,392.00 | $606,471.24 |
| Roth 401(k) | $142,719.49 | $163,758.00 | $306,477.49 |
| IRA | $9.01 | — | $9.01 |
| Roth IRA | $51,272.58 | $100,000.00 | $151,272.58 |
| HSA | $76,758.32 | $0.00 | $76,758.32 |
| **Total** | **$484,838.64** | **$656,150.00** | **$1,140,988.64** |

### Account Type Summary (for asset location strategy)
- **Tax-deferred (Traditional 401k + IRA):** $606,480.25
- **Tax-free (Roth 401k + Roth IRA):** $457,750.07
- **HSA (triple tax-advantaged):** $76,758.32
- **Total retirement accounts:** $1,140,988.64

---

## Startup Equity (Detailed)

### Specter (Ross's company)
- **Shares:** 87,000
- **Share type:** Class B common stock (ISOs exercised to common)
- **Strike/exercise price:** $0.35/share
- **Exercise date:** September 3, 2025
- **All shares exercised:** Yes (full early exercise)
- **83(b) election:** Filed
- **Cost basis:** $30,450.00 (87,000 × $0.35)
- **Current 409A FMV:** $3.52/share (10x increase from exercise price)
- **Current value:** $306,240.00 (87,000 × $3.52)
- **Unrealized capital gain:** $275,790.00
- **Pending 409A revaluation:** A Series A priced round will almost certainly reset the 409A upward. This affects future grants/AMT but NOT Ross's already-exercised shares (basis locked at $0.35)
- **QSBS status:** Qualified — Section 1202 eligible
  - 5-year holding period clock started September 3, 2025
  - Full 100% federal exclusion available after September 3, 2030
  - OBBBA tiered exclusions apply (acquired after July 4, 2025): 50% at 3yr, 75% at 4yr, 100% at 5yr
  - **Federal exclusion cap: greater of $15M (inflation-indexed) or 10x adjusted basis** (OBBBA raised from $10M). 10x basis ≈ $304,500, so the **$15M cap governs**
  - **Confirm with CPA:** OBBBA applicability for September 2025 exercise
- **Fully-diluted ownership:** ~0.3%–0.5% (post-SAFE-conversion, declining toward exit). The naive 87,000 / ~10M existing shares = 0.87% is **pre-conversion and overstated**. ❓ Confirm pro-forma fully-diluted share count
- **Liquidation preference (CORRECTED):**
  - Current ~$50M in SAFEs converts to preferred at Series A pricing
  - **The $50M preference is NOT static** — it grows with every future round. At a real exit (post Series A/B/C), the preference ahead of common is likely **$100M–$300M, not $50M**
  - Preference terms: Assume standard **1x non-participating** ❓ (UNCONFIRMED). Participating vs. non-participating is the single biggest unknown for Ross's payout — **confirm from SAFE + charter docs**
- **Tax treatment at exit (qualified disposition, QSBS):**
  - Federal: $0 (100% exclusion under Section 1202, up to $15M cap)
  - California: ~13.3% on gains (CA does not honor Section 1202)
  - ACA MAGI impact: $0 (excluded gain doesn't count)
  - Net-of-CA-tax multiplier: ~0.867

#### Exit Scenarios & Liquidation Waterfall

**⚠️ CRITICAL:** The earlier sensitivity analysis treated exit outcomes as a smooth linear ramp. Reality is nonlinear: below the preferred's conversion threshold, common can be **$0** regardless of headline exit price, then jumps once the exit clears the stack.

Because total shares and the full preference stack aren't confirmed, modeled as **Lean** and **Heavy** cases. Both assume 1x non-participating preferred. Replace with real cap-table numbers when available.

**Modeling assumptions (flagged — replace with real figures):**
- **LEAN:** ~20M fully-diluted shares (Ross ≈ 0.435%), ~55% preferred, ~$150M total preference stack at exit
- **HEAVY:** ~30M fully-diluted shares (Ross ≈ 0.29%), ~65% preferred, ~$250M total preference stack at exit
- **Mechanic:** Preferred takes max(preference, as-converted). Below conversion threshold, common splits (Exit − Preference); above it, everyone converts and Ross gets FD% × Exit

| Exit Valuation | Ross net — LEAN | Ross net — HEAVY | Notes |
|---------------:|----------------:|-----------------:|-------|
| $100M | $0 | $0 | Below the preference stack — common wiped out |
| $250M | ~$970,000 | ~$0 | Near/under the stack; outcome swings on stack size |
| $500M | ~$2,180,000 | ~$1,450,000 | Above conversion threshold; preference now minor |
| $1B | ~$4,350,000 | ~$2,900,000 | Pro-rata; preference is a rounding error |
| $2B | ~$8,700,000 | ~$5,800,000 | Pro-rata |

*Figures are pre-tax. With QSBS (post-Sept 2030, 100% federal exclusion), federal ≈ $0 but CA still taxes ~13.3% — multiply by ~0.867 for net-of-CA-tax cash.*

#### Mapping old "exit multiple" language to real company exits

| Spec Multiple | Implied $ to Ross | Required Company Exit |
|--------------:|------------------:|----------------------:|
| 4x | ~$1.2M | ~$350M–$600M |
| 8x | ~$2.45M | ~$560M–$900M |
| 12x | ~$3.67M | ~$840M–$1.3B |
| 20x | ~$6.1M | ~$1.4B–$2.1B |

**Key takeaways:**
- Each "multiple point" implies a much larger company valuation than a naive reader assumes
- The low end is a **cliff, not a ramp** (a $100–250M exit can mean $0 to common)
- The 12x base case bets on a ~$1B outcome — an **upside case, not a base case** given ~$4M ARR and year-one commercialization
- Sector comps: Bedrock Robotics ~$400M Series A, Sereact ~$26M Series A

#### Three facts that collapse most of the uncertainty
Get these from the founder/CFO and the modeled ranges become real numbers:
1. **Pro-forma fully-diluted share count** (post-SAFE-conversion) → fixes Ross's real ownership %
2. **Participating vs. non-participating** preferred → can swing mid-size exits by 30%+
3. **Blended SAFE cap**, and whether the 0.87% was quoted pre- or post-conversion

### Summitry (second equity position)
- **Shares:** 65,000
- **Cost basis:** $65,000.00 ($1.00/share)
- **Current FMV:** $1.00/share
- **Current value:** $65,000.00
- **Capital gains:** $0.00 (no appreciation yet)
- **Tax rate (if sold):** 20% LTCG
- **Estimated taxes if sold:** $13,000
- **Realized value:** $52,000.00
- **QSBS status:** Unknown — needs verification

### Equity Summary
| | Specter | Summitry | Total |
|---|---:|---:|---:|
| Value | $306,240.00 | $65,000.00 | $371,240.00 |
| Cost Basis | $30,450.00 | $65,000.00 | $95,450.00 |
| Gains | $275,790.00 | $0.00 | $275,790.00 |
| Taxes Owed | $0.00 | $13,000.00 | $13,000.00 |
| Realized Value | $306,240.00 | $52,000.00 | $358,240.00 |

---

## Real Estate

### San Mateo House (Primary Residence)
- **Current value:** $1,500,000.00
- **Mortgage balance:** $1,005,377.09
- **Equity:** $494,622.91
- **Monthly cost (all-in):** $8,500 (mortgage, taxes, insurance, utilities)
- **Plan:** Sell in ~7 years
- **Selling costs:** 4–5% (using 4.5% for modeling)
- **Capital gains taxes:** $0 (primary residence exclusion)
- **Net proceeds (at 4.5%):** ~$427,123 ($1,500,000 × 0.955 - $1,005,377)

### Truckee Condo
- **Current value:** $605,000.00
- **Mortgage balance:** $251,791.54
- **Equity:** $353,208.46
- **Monthly cost (all-in):** $3,000 (mortgage, HOA, taxes, insurance, utilities)
- **Plan:** Either move into it (Scenario 1) or sell it (Scenario 2)
- **Selling costs:** ~6%
- **Net proceeds (if sold):** ~$316,908 ($605,000 × 0.94 - $251,792)

### Potential: New Truckee House (Scenario 2 only)
- **Target purchase price:** ~$1,500,000
- **Estimated monthly cost:** ~$6,650 (mortgage P&I ~$4,900 at ~6.5%, property tax ~$1,250, insurance ~$250, utilities ~$400)

### Real Estate Equity Summary
| | Truckee Condo | San Mateo House | Total |
|---|---:|---:|---:|
| Home Value | $605,000.00 | $1,500,000.00 | |
| Mortgage | $251,791.54 | $1,005,377.09 | |
| Equity | $353,208.46 | $494,622.91 | $847,831.37 |

---

## Net Worth Summary

| Category | Amount |
|----------|-------:|
| Retirement accounts | $1,140,988.64 |
| Startup equity (realized value) | $358,240.00 |
| Real estate equity | $847,831.37 |
| **Total (with equity)** | **$2,347,060.01** |
| **Total (without startup equity)** | **$2,084,270.01** |

### Investable Assets (non-RE, non-startup)
- Total investable: ~$1,140,989 (retirement accounts)
- Note: This is almost entirely in retirement accounts. Unclear how much is in taxable brokerage.
- **Question to resolve:** Is there any taxable brokerage balance beyond what's listed above? The earlier $850K "invested assets" estimate may need reconciliation against the detailed account breakdown.

---

## FIRE Scenarios

### Two Housing Scenarios
1. **Move into Truckee condo** — Sell SM house, pay off condo mortgage, live mortgage-free
2. **Buy a Truckee house (~$1.5M)** — Sell both properties, buy a larger home

### Three FIRE Types
1. **Full FIRE** — No work income, portfolio covers 100% of expenses (4% safe withdrawal rate)
2. **Barista FIRE** — Part-time income covers ~50% of expenses
3. **Part-Time FIRE** — Both work part-time at combined $5K/month ($60K/year)

### Post-Move Monthly Expenses (at age 44)

| Category | Condo Scenario | Buy House Scenario |
|----------|---------------:|-------------------:|
| Non-housing (post-childcare) | $7,000 | $7,000 |
| Housing | $1,350 | $6,650 |
| Healthcare (age-dependent) | $2,200–$3,800 | $2,200–$3,800 |
| **Total** | **$10,550–$12,150** | **$15,850–$17,450** |

### FIRE Target Numbers (with healthcare)

| | Full FIRE | Barista FIRE | Part-Time ($60K/yr) |
|---|---:|---:|---:|
| **Condo** | $3,394,000 | $1,697,000 | $1,894,000 |
| **Buy House** | $4,984,000 | $2,492,000 | $3,484,000 |

### 7-Year Projection (at age 44)

| Asset | Amount |
|-------|-------:|
| Invested assets (~$850K grown at 7% real, 7 years) | ~$1,365,000 |
| SM house sale net proceeds | ~$427,000 |
| Startup net proceeds (if 12x, after CA tax) | ~$3,688,000 |

**Condo path totals:**
- Without startup: ~$1,547,000 (extra ~$175K after paying off condo mortgage)
- With startup (12x): ~$5,235,000

**Buy house path totals:**
- Without startup: ~$1,365,000 (sale proceeds go into house purchase)
- With startup (12x): ~$5,053,000

---

## Tax Strategy

### QSBS (Section 1202) Treatment — Specter Shares
- **Federal:** 100% gain exclusion (up to $10M or 10x basis) — $0 federal tax
- **California:** Does NOT honor Section 1202 — full state income tax on gains (~13.3%)
- **ACA MAGI impact:** Excluded gain does NOT count toward ACA MAGI
- **Estimated CA tax on 12x exit:** ~$512,000
- **Net startup proceeds after CA tax:** ~$3,688,000
- **QSBS holding period complete:** September 3, 2030 (5 years from exercise)

### ACA Subsidy Optimization (MAGI Management)
- **ACA subsidy cliff (family of 4, MFJ):** ~$128,600 MAGI
- **Standard deduction (MFJ, 2026):** $32,200
- **0% LTCG bracket (MFJ):** up to $98,900 taxable income ($131,100 MAGI with standard deduction)
- **Strategy:** Keep MAGI under $128,600 to qualify for ACA subsidies AND stay in 0% federal LTCG bracket simultaneously

**MAGI budget by phase:**

| Phase | Age | Part-Time Income | Est. Dividends | MAGI Room for Gains | Max Sellable (50% basis) |
|-------|-----|------------------:|---------------:|--------------------:|-------------------------------:|
| Working part-time | 44–54 | $60,000 | ~$12,000–$23,000 | ~$46,000–$57,000 | ~$92,000–$114,000 |
| No work | 55–64 | $0 | ~$25,000–$40,000 | ~$89,000–$104,000 | ~$178,000–$208,000 |
| Medicare | 65+ | $0 | varies | Full 0% LTCG bracket | N/A (no ACA constraint) |

**Lifetime tax optimization value (no-startup scenario):**
- Federal tax avoided (vs 15% LTCG): ~$594,000
- ACA subsidy savings (21 years): ~$504,000
- Total combined savings: ~$1,098,000
- CA state tax paid (unavoidable): ~$369,000
- Net benefit: ~$730,000

### Asset Location Strategy
- **Roth IRA/401k (tax-free):** High-growth assets (stock index funds) — all growth permanently tax-free
- **Traditional IRA/401k (tax-deferred):** Bonds, REITs — taxed at ordinary rates on withdrawal anyway
- **Taxable brokerage:** Tax-efficient index funds — minimal dividends, control over gain realization timing
- **HSA:** Most tax-advantaged account of all — invest for growth, use for healthcare in early retirement

### Roth Conversion Ladder
- **Concept:** Convert traditional IRA/401k → Roth during low-income years
- **Best window:** Ages 55–64 (no earned income, maximum conversion headroom before Medicare)
- **Annual conversion room:** Up to ~$100K+ while staying under ACA cliff
- **Benefit:** Moves assets from taxable-on-withdrawal to permanently-tax-free; Roth withdrawals don't count as MAGI

### Emily's Professional Advantage
- As a financial advisor at an RIA, Emily likely has deep knowledge of investment management, tax optimization, and retirement planning
- Her professional network may include CPAs and estate attorneys
- Her industry knowledge should be leveraged in building the actual strategy

---

## Healthcare Costs

### Pre-Medicare (Ages 44–64) — 21 years
Assumes unsubsidized ACA marketplace Silver plan, family of 4, rural CA (Truckee area):

| Age Band | Monthly Premium | Annual Cost |
|----------|----------------:|------------:|
| 44–49 | $2,200 | $26,400 |
| 50–54 | $2,800 | $33,600 |
| 55–59 | $3,200 | $38,400 |
| 60–64 | $3,800 | $45,600 |

- **Real premium inflation (above CPI):** ~3%/year
- **With ACA subsidies (if MAGI managed):** Estimated ~$800/month — savings of $24,000–$36,000/year

### Medicare (Ages 65+)
- **Monthly cost (both, supplemental):** ~$800/month
- **Annual:** ~$9,600

### Lifetime Healthcare Cost (ages 44–90)
- **Total estimated:** ~$1,304,000
- **Impact on legacy:** Reduces estate at 90 by ~$12M in compounded value

---

## Legacy Projections (Condo + Part-Time Scenario)

### Without Healthcare Factored In

| Age | Without Startup | With Startup (12x) |
|-----|----------------:|-------------------:|
| 44 (move) | $1,616,000 | $5,562,000 |
| 55 (stop PT) | $2,706,000 | $11,012,000 |
| 65 (Medicare) | $3,939,000 | $20,278,000 |
| **90 (estate)** | **$15,039,000** | **$103,718,000** |
| Per child | $7,520,000 | $51,859,000 |

### With Healthcare Factored In

| Age | Without Startup | With Startup (12x) |
|-----|----------------:|-------------------:|
| 44 (move) | $1,589,000 | $5,535,000 |
| 55 (stop PT) | $2,088,000 | $10,394,000 |
| 65 (Medicare) | $1,857,000 | $18,196,000 |
| **90 (estate)** | **$3,131,000** | **$91,811,000** |
| Per child | $1,566,000 | $45,905,000 |

---

## Startup Sensitivity Analysis

**⚠️ NOTE:** This table uses the simplified "Nx of current paper value" framing from the initial model. See the Liquidation Waterfall section above for why the real payout is nonlinear and cliff-shaped — a $100–250M company exit can mean $0 to common. These numbers should be recalculated using the waterfall model once cap table details are confirmed.

Shows surplus/(gap) to Full FIRE target at age 44:

### Condo Scenario

| Exit Multiple | 0x | 2x | 4x | 8x | 12x | 16x | 20x |
|---|---:|---:|---:|---:|---:|---:|---:|
| Surplus/(Gap) | ($949K) | ($645K) | ($341K) | $267K | $875K | $1,483K | $2,091K |

**Condo path breaks even on Full FIRE at ~4x.**

### Buy House Scenario

| Exit Multiple | 0x | 2x | 4x | 8x | 12x | 16x | 20x |
|---|---:|---:|---:|---:|---:|---:|---:|
| Surplus/(Gap) | ($2,730K) | ($2,426K) | ($2,122K) | ($1,514K) | ($906K) | ($298K) | $310K |

**Buy house path needs ~16x+ for Full FIRE without part-time income.**

---

## Key Assumptions & Editable Parameters

| Parameter | Default Value |
|-----------|:-------------|
| Real investment return (after inflation) | 7.0% |
| Safe withdrawal rate | 4.0% |
| Barista FIRE income coverage | 50% |
| Coast FIRE growth rate | 7.0% |
| SM house selling costs | 4.5% |
| Truckee condo selling costs | 6.0% |
| Portfolio dividend yield | 1.5% |
| Average cost basis (% of portfolio value) | 50% |
| Real healthcare premium inflation | 3.0% |
| CA state tax rate on capital gains | 9.3% |
| CA state tax rate on QSBS gains | 13.3% |
| Startup exit multiple (Specter) | 12x |
| Part-time monthly income | $5,000 |
| Stop part-time work at age | 55 |
| Medicare starts at age | 65 |
| Projection end age | 90 |

---

## Key Insights & Decision Framework

1. **Condo path is the safety net.** It's fully funded for Part-Time FIRE at age 44 even if the startup goes to zero. The buy-house path requires the startup to work out.

2. **The startup is the swing variable.** At 12x, both paths work. At 0x, only the condo path (with part-time work) is viable.

3. **Healthcare is the hidden $1.3M expense.** Proper MAGI management to qualify for ACA subsidies saves ~$500K over 21 years.

4. **QSBS + ACA is a powerful combo.** The startup exit doesn't count toward ACA MAGI, meaning you can take a multi-million dollar tax-free exit and still qualify for healthcare subsidies the same year.

5. **Roth conversions between ages 55–64 are critical.** The decade between stopping part-time work and Medicare is the optimal window for tax-free Roth conversions.

6. **Even in the worst case, the kids are well provided for.** Without startup, with healthcare, the estate at 90 is still ~$3.1M (~$1.6M per child).

7. **The startup exit is a cliff, not a ramp.** Due to the liquidation preference stack (likely $100M–$300M by exit after future rounds), exits below ~$250–$350M could mean **$0 to common**. The 12x base case (~$3.67M to Ross) requires a ~$1B company exit — an upside scenario, not a base case.

8. **Specter's rapid growth ($4M→$10M ARR) is promising but early.** Year-one commercialization with hardware margin drag. Expect 3–5 more private rounds and 10–12 years to IPO (industrial-hardware median). The preference stack will grow with each round.

9. **The $50M in funding is SAFEs, not priced preferred.** This is structurally different — SAFEs convert to preferred at Series A pricing. A below-cap Series A dilutes common hardest. Ross's naive 0.87% ownership is pre-conversion; realistic fully-diluted ownership is ~0.3%–0.5%.

10. **Summitry is a small wildcard.** $65K current value with no gains yet — worth tracking but not material to the FIRE plan unless it appreciates significantly.

11. **The FIRE plan must work WITHOUT the startup, but should model WITH it.** Given the liquidation cliff risk and long timeline to exit, the base plan (condo + part-time) should be viable at 0x. The startup is modeled as upside with a realistic waterfall, not as a guaranteed outcome.

---

## Open Questions to Resolve

### Cap Table & Startup (highest priority — drives the biggest uncertainty)
1. **Pro-forma fully-diluted share count** (post-SAFE-conversion) → fixes Ross's real ownership %
2. **Participating vs. non-participating preferred** → can swing mid-size exit outcomes by 30%+
3. **Blended SAFE cap** and whether the 0.87% was quoted pre- or post-conversion
4. **Investors** — not confirmed; request pro-forma cap table from founder/CFO
5. **Additional option grants or refresh grants expected?**

### Personal Financial
7. **Taxable brokerage balance:** The retirement account total ($1.14M) plus equity ($358K) plus RE equity ($848K) = $2.35M, matching the net worth figure. Is there any additional taxable brokerage balance not captured here? This matters for the MAGI/tax optimization strategy.
8. **Ross's salary at Specter:** Not captured — needed for current savings rate modeling and to understand total household income (~$325K Emily + Ross's salary).
9. **Summitry QSBS status:** Are these shares also QSBS-eligible? What kind of company is Summitry?
10. **Emily's retirement account asset allocation:** What's currently in her 401(k) vs Roth 401(k)? This affects the Roth conversion ladder strategy.
11. **Mortgage interest rates:** Not captured for either property — affects refinancing decisions and payoff strategy.
12. **Kids' education plans:** 529 plans? Public vs. private school in Truckee? College savings? This could be a significant expense not currently modeled.

---

## Tracker App Requirements

### Core Design Principle: With & Without Startup

Every view, projection, and target number in the tracker must show **parallel tracks**:
- **Base plan (no startup):** Assumes startup equity = $0. This is the plan that must work on its own. It should be the default/primary view.
- **With startup:** Layered on top as upside. User inputs a company exit valuation (not a naive multiple), and the waterfall model computes Ross's actual payout after the preference stack.

This means:
- Dashboard progress bars show both tracks side by side
- FIRE target gap analysis always shows "without startup" first, "with startup" as the overlay
- Legacy projections run both tracks year-by-year
- Tax optimization handles the startup exit year correctly (QSBS exclusion from MAGI, CA tax hit, sudden portfolio jump)
- The user can adjust the startup exit valuation with a slider ($0 to $2B+) and see real-time updates across all views, with the liquidation waterfall computing the actual payout — not a linear multiple

### Feature Requirements

1. **Dashboard** — Current net worth, FIRE progress bars for each scenario (condo/house × with/without startup), time-to-FIRE estimates. Default view highlights the base plan (no startup). Startup upside shown as an overlay or secondary indicator.

2. **Asset tracking** — Input/update values for each asset category:
   - Individual retirement accounts (Ross 401k, Emily Roth 401k, etc. — per the account table)
   - Real estate (value + mortgage balance for each property)
   - Startup equity (Specter + Summitry, with 409A FMV updates)
   - Taxable brokerage (if any)
   - HSA

3. **Expense tracking** — Monthly expense categories with actuals vs. projections. Should distinguish housing, healthcare, childcare, and everything else since these change dramatically at the move.

4. **Scenario modeling** — Toggle between:
   - Condo vs. buy house
   - Full FIRE / Barista FIRE / Part-Time FIRE / Coast FIRE
   - With vs. without startup (with exit valuation slider)
   - Adjust all assumptions (withdrawal rate, return rate, PT income, stop-work age, etc.)

5. **Startup equity module** — This is NOT a simple multiplier. It must include:
   - Current 409A FMV and paper value
   - QSBS holding period countdown (September 3, 2030)
   - Liquidation preference waterfall: user inputs company exit valuation → model computes payout after preference stack using Lean/Heavy assumptions (or real cap table data once obtained)
   - QSBS tax treatment: $0 federal (up to $15M cap), ~13.3% CA on gains
   - ACA MAGI impact: $0 (excluded from MAGI)
   - Visual showing the cliff: at what exit valuation does common start receiving anything? Where does the waterfall go pro-rata?
   - Side-by-side: what the same exit means under Lean vs. Heavy cap assumptions

6. **Tax optimization view** — Year-by-year MAGI budget, max sellable assets at 0% federal LTCG, ACA subsidy status, Roth conversion planner. Must handle the startup exit year specially:
   - QSBS-excluded gain doesn't hit MAGI
   - CA tax creates a large one-time cash outflow
   - Sudden portfolio increase changes all subsequent years

7. **Legacy projection** — Year-by-year portfolio growth from age 44 to 90:
   - Four parallel columns: (no startup, no HC) / (no startup, with HC) / (with startup, no HC) / (with startup, with HC)
   - Estate value and per-child inheritance at projection end
   - Highlight key milestones (move, stop PT, Medicare, QSBS vesting)

8. **Healthcare cost modeling** — Age-banded premiums (editable), subsidy eligibility based on MAGI, Medicare transition at 65, lifetime cost accumulator

9. **Milestone timeline** —
   - QSBS 5-year holding period: September 3, 2030
   - Kids start school (childcare cost drops): ~2028–2030
   - Target move to Truckee: ~2033
   - Stop part-time work: age 55 (~2044)
   - Medicare eligibility: age 65 (~2054)
   - Projection end: age 90 (~2079)

10. **Account-level tracking** — Individual account balances with asset location recommendations (which account types should hold which investments)

---

## Reference: Existing Spreadsheet

An Excel model (`fire_calculator.xlsx`) was built during planning with 6 tabs:
- **Assumptions** — All editable inputs (yellow cells)
- **FIRE Targets** — Target numbers for both scenarios × 3 FIRE types, with and without healthcare
- **Projections** — 7-year growth projection and gap analysis
- **Startup Sensitivity** — Exit multiple sensitivity at 0x through 20x
- **Legacy Projection** — Year-by-year portfolio from age 44 to 90 with healthcare
- **Tax Optimization** — Year-by-year MAGI management, ACA savings, 0% LTCG harvesting

---

*Last updated: June 22, 2026*
*Generated from Claude planning sessions*