# 2026 Federal Tax & Healthcare Parameters — Research Findings

*Researched June 22, 2026. Sources: IRS Rev. Proc. 2025-32 (incorporates OBBBA), HHS 2025 poverty guidelines, post-OBBBA practitioner guidance. Re-verify the ACA item before relying on it — it is volatile.*

## 1. ACA Premium Subsidies — CRITICAL CORRECTION

**The enhanced ACA premium tax credits (ARPA/IRA) EXPIRED Dec 31, 2025. The 400%-of-FPL subsidy cliff is BACK for 2026.** The original spec assumed an "enhanced-subsidy world" (8.5%-of-income cap, no cliff). That is wrong for 2026.

- Above **\$128,600 MAGI** (= 400% of 2025 FPL for a family of 4 = \$32,150 × 4) → **\$0 premium tax credit**. Hard cliff.
- Below it, subsidies follow the pre-ARPA sliding "applicable percentage" scale, maxing ~9.5–9.96% of income near the top. KFF estimates subsidized enrollees' net premiums roughly **double** vs the enhanced-subsidy years.
- The \$128,600 MAGI figure coincidentally matches the spec — but it's now a hard zero-subsidy cliff, not a soft cap.
- **Caveat:** A 3-year extension passed the House (Jan 8, 2026) but stalled in the Senate; a bipartisan deal was being negotiated as of mid-Jan 2026. Mid-year retroactive action is possible. The engine exposes `acaEnhancedSubsidies` so this can be flipped if the law changes.
- **Re-checked August 8, 2026: still not enacted.** The cliff is live for plan year 2026 — \$0 credit above 400% FPL (\$62,600 single / **\$128,600** family of four, continental US), expected-contribution percentage up to 9.96%. The effect is visible in enrollment: the 400–500% FPL group was 3% of 2025 sign-ups but 27% of the year-over-year drop (−44%, >321k people). Model the cliff as real; keep the flag for a future extension. Sources: [KFF 2026 marketplace enrollment](https://www.kff.org/affordable-care-act/what-we-know-so-far-about-2026-aca-marketplace-enrollment-premiums-and-deductibles/), [healthinsurance.org](https://www.healthinsurance.org/blog/marketplace-enrollees-face-return-of-the-subsidy-cliff/), [CRS R48290](https://www.congress.gov/crs-product/R48290).

Sources: CRS R48290; healthinsurance.org "subsidy cliff returns"; KFF premium analysis; HHS/ASPE 2025 Poverty Guidelines.

## 2. Standard Deduction (MFJ, 2026): **\$32,200** ✓ (spec correct)

## 3. 0% LTCG bracket (MFJ, 2026, on taxable income)
- 0%: \$0 – **\$98,900**
- 15%: \$98,901 – \$613,700
- 20%: over \$613,700
- Defined on taxable income; with the \$32,200 std deduction that's ~\$131,100 MAGI of room. Spec correct & internally consistent. ✓

## 4. QSBS / Section 1202 under OBBBA
- Tiered exclusion for stock acquired after 7/4/2025: **50% @ ≥3yr, 75% @ ≥4yr, 100% @ ≥5yr**. Non-excluded portion taxed at the 28% §1202 rate.
- Per-issuer cap: **greater of \$15M or 10× basis** (the \$15M becomes inflation-indexed for tax years after 2026).
- **Ross's 9/3/2025 exercise qualifies under the NEW regime** — option-exercised stock is acquired on the exercise date, which is after 7/4/2025. 5-year clock → **100% federal exclusion after 9/3/2030**.
- **California does NOT conform** — fully taxes the federally-excluded gain as ordinary income.

Sources: Greenberg Traurig (Jul 2025); The Tax Adviser (Nov 2025); Carta; QSBS Expert.

## 5. California capital gains
- No preferential rate; LTCG taxed as ordinary income. Top **12.3% + 1% Mental Health Services Tax** on income over \$1M = effective **13.3%**. ✓

## 6. Federal ordinary brackets (MFJ, 2026, taxable income)
10% \$0–24,800 · 12% –100,800 · 22% –211,400 · 24% –403,550 · 32% –512,450 · 35% –768,700 · 37% over 768,700.

## 7. 2026 contribution limits
- 401(k) elective deferral: **\$24,500** (+\$8,000 age 50+; +\$11,250 ages 60–63)
- IRA: **\$7,500** (+\$1,100 age 50+)
- HSA family: **\$8,750** (+\$1,000 age 55+)
- SECURE 2.0: catch-up must be Roth if prior-year wages > \$145,000.

## 8. What "MAGI" means — and which MAGI

"MAGI" is four different numbers in the tax code. In this repo, unqualified
**MAGI means ACA MAGI (§36B)**; name the others explicitly.

| Which | Definition | Binds when |
|---|---|---|
| **ACA / PTC MAGI (§36B)** | **AGI + tax-exempt interest + excluded foreign earned income + non-taxable Social Security** | ages ~50–64, the FIRE bridge years |
| IRMAA MAGI | AGI + tax-exempt interest, on a **2-year lookback** | 65+, sets Medicare Part B/D surcharges |
| NIIT MAGI | AGI + excluded foreign income; threshold \$250k MFJ | any year with big investment income |
| Roth-contribution MAGI | AGI with several add-backs | only while contributing directly |

ACA specifics that change the model:

- It is **household** MAGI: filer + spouse + every dependent **required to file**.
  A daughter's summer job can count toward the household figure.
- It starts from **AGI**, so **only above-the-line deductions reduce it**. HSA
  contributions and pre-tax retirement deferrals do; the standard deduction,
  itemized deductions, and personal-residence mortgage interest **do not**.
- **Tax-exempt municipal interest is added back** — munis do not dodge the cliff.
- Income **excluded from gross income** never enters AGI, so it never touches ACA
  MAGI: **QSBS-excluded gain**, **§121-excluded home-sale gain**, qualified Roth
  withdrawals, qualified HSA distributions, return of basis, and loan proceeds.
- **Capital gains count in full even when taxed at 0%.** The 0% LTCG ceiling
  (~\$98,900 taxable) and the ACA ceiling (\$128,600 MAGI) are two separate tests on
  the same dollars, and the tighter one wins.
- Reconciled on **Form 8962** against the advance credit taken. With a hard cliff,
  crossing it by \$1 in December means repaying the entire year's APTC — so a plan
  needs a December true-up step, not just an annual average.

## Bottom line — what the model corrects vs the original spec
1. **ACA (critical):** cliff is back; above \$128,600 MAGI = \$0 subsidy; subsidized premiums ~double. Biggest correction.
2. Standard deduction, 0% LTCG, QSBS tiers/cap/exercise-date, CA 13.3%, brackets, contribution limits — all confirmed accurate.
