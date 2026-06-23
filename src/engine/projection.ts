// ===========================================================================
// Year-by-year deterministic projection engine (ages currentAge -> endAge).
//
// All real (today's) dollars. Tracks four account buckets so withdrawals are
// taxed correctly and drawn in the standard order (HSA->medical, then
// taxable -> trad -> roth). Healthcare/ACA and trad-withdrawal taxes are
// resolved with a short internal iteration to break their circular dependency.
// ===========================================================================

import type { ModelInput, ProjectionResult, YearRow, AccountType } from "./types";
import { grossHealthcareAnnual, netHealthcare, tradWithdrawalTax, taxableGainTax, rentalTax } from "./tax";
import { postMoveHousingMonthly, netRentalMonthly, moveCashFlow, retainedRealEstateEquity } from "./housing";
import { specterExitNet } from "./waterfall";

interface Buckets {
  taxable: number;
  trad: number;
  roth: number;
  hsa: number;
}

function initBuckets(m: ModelInput): Buckets {
  const b: Buckets = { taxable: 0, trad: 0, roth: 0, hsa: 0 };
  for (const a of m.accounts) b[a.type] += a.balance;
  return b;
}

function totalLiquid(b: Buckets): number {
  return b.taxable + b.trad + b.roth + b.hsa;
}

/** Withdraw `amount` (net cash desired) in order, mutating buckets. Returns the
 *  gross pulled from each bucket and the realized taxable gain from `taxable`. */
function withdraw(b: Buckets, amount: number, gainFraction: number) {
  let remaining = amount;
  const pulled = { taxable: 0, trad: 0, roth: 0, hsa: 0 };
  const order: AccountType[] = ["taxable", "trad", "roth", "hsa"];
  for (const t of order) {
    if (remaining <= 0) break;
    const take = Math.min(b[t], remaining);
    b[t] -= take;
    pulled[t] += take;
    remaining -= take;
  }
  return { pulled, realizedGain: pulled.taxable * gainFraction, shortfall: remaining };
}

function phaseFor(age: number, m: ModelInput): YearRow["phase"] {
  if (age < m.scenario.moveAge) return "preMove";
  if (age < m.scenario.stopWorkAge) return "ptWork";
  if (age < m.expenses.medicareAge) return "preMedicare";
  return "medicare";
}

function workIncomeFor(age: number, m: ModelInput, nonHealthcareExpenses: number): number {
  const { moveAge, stopWorkAge, work } = m.scenario;
  if (age < moveAge || age >= stopWorkAge) return 0;
  switch (work) {
    case "fullFire":
      return 0;
    case "partTime":
      return 60_000;
    case "baristaFire":
      return m.assumptions.baristaCoverage * nonHealthcareExpenses;
  }
}

export interface ProjectOptions {
  /** Per-year real return override (Monte Carlo). returns[i] for year index i. */
  returns?: number[];
}

export function project(m: ModelInput, opts: ProjectOptions = {}): ProjectionResult {
  const b = initBuckets(m);
  const taxableGainFraction = m.accounts.find((a) => a.type === "taxable")?.gainFraction ?? 0.5;
  const rows: YearRow[] = [];
  const { assumptions: a, scenario: s, expenses: ex } = m;
  const years = a.endAge - m.family.currentAge;
  let portfolioAtMove = 0;
  let depletionAge: number | null = null;

  for (let i = 0; i <= years; i++) {
    const year = m.family.currentYear + i;
    const age = m.family.currentAge + i;
    const phase = phaseFor(age, m);
    const startBalance = totalLiquid(b);

    let contribution = 0;
    let workIncome = 0;
    let rentalNetIncome = 0;
    let socialSecurity = 0;
    let housingCost = 0;
    let nonHousing = 0;
    let healthcareNet = 0;
    let oneTimeInflow = 0;
    let withdrawalGross = 0;
    let taxes = 0;
    let magi = 0;

    // --- One-time events ---------------------------------------------------
    if (age === s.moveAge) oneTimeInflow += moveCashFlow(m);
    if (s.includeStartup && year === s.exitYear) {
      oneTimeInflow += specterExitNet(m.specter, s.exitValuation, s.capCase, year, a.tax).afterTax;
    }

    if (phase === "preMove") {
      // Working full-time, breaking even, saving = retirement contributions.
      contribution = a.preMoveAnnualContribution;
      nonHousing = ex.preMoveMonthly * 12; // informational (covered by salary)
      // Apply: contributions to trad, one-time inflow (only if move==this age, n/a) to taxable.
      b.trad += contribution;
      b.taxable += oneTimeInflow;
    } else {
      // --- Retirement / part-time years -----------------------------------
      housingCost = postMoveHousingMonthly(m) * 12;
      nonHousing = ex.postMoveNonHousingMonthly * 12;
      const rentalCash = s.housing === "buyHouseRentCondo" ? netRentalMonthly(m.rental) * 12 : 0;
      rentalNetIncome = rentalCash;
      socialSecurity = age >= a.socialSecurityStartAge ? a.socialSecurityAnnual : 0;
      const nonHealthcareExpenses = housingCost + nonHousing;
      workIncome = workIncomeFor(age, m, nonHealthcareExpenses);

      const dividends = b.taxable * a.dividendYield;
      const grossHC = grossHealthcareAnnual(age, i, ex, a);
      const rTax = rentalCash > 0 ? rentalTax(rentalCash, m.rental.taxRate) : 0;
      const nonPortfolioIncome = workIncome + socialSecurity + rentalCash;

      // Add the one-time inflow into the portfolio before this year's draw.
      b.taxable += oneTimeInflow;

      // Resolve healthcare subsidy <-> MAGI <-> withdrawals via short iteration
      // (estimates only; buckets are not mutated inside the loop).
      let tradWithdrawalGuess = 0;
      let realizedGainGuess = 0;
      let cashNeed = 0;
      let hsaForHealth = 0;
      let wTax = 0;
      for (let iter = 0; iter < 4; iter++) {
        // MAGI: ordinary income + 0.85*SS + dividends + positive rental + trad
        // withdrawals + realized LTCG. QSBS exit & Roth withdrawals are excluded.
        magi =
          workIncome +
          0.85 * socialSecurity +
          dividends +
          Math.max(0, rentalCash) +
          tradWithdrawalGuess +
          realizedGainGuess;

        healthcareNet = netHealthcare(grossHC, magi, age, ex, a.tax).net;
        const totalExpenses = nonHousing + housingCost + healthcareNet;

        // HSA funds healthcare first (tax-free) only when a draw is needed.
        const needBeforeHsa = totalExpenses + rTax - nonPortfolioIncome;
        hsaForHealth = needBeforeHsa > 0 ? Math.min(b.hsa, healthcareNet) : 0;
        cashNeed = needBeforeHsa - hsaForHealth;

        if (cashNeed <= 0) {
          tradWithdrawalGuess = 0;
          realizedGainGuess = 0;
          wTax = 0;
          break;
        }
        // Estimate withdrawals on a snapshot to size the trad/gain tax.
        const snap = { ...b };
        const first = withdraw(snap, cashNeed, taxableGainFraction);
        wTax =
          tradWithdrawalTax(first.pulled.trad, a.tax) +
          taxableGainTax(first.realizedGain, workIncome + first.pulled.trad, a.tax);
        const second = withdraw(snap, wTax, taxableGainFraction);
        tradWithdrawalGuess = first.pulled.trad + second.pulled.trad;
        realizedGainGuess = first.realizedGain + second.realizedGain;
      }

      // Apply the resolved result to the real buckets exactly once.
      taxes = wTax + rTax;
      if (cashNeed <= 0) {
        // Surplus: invest into taxable (HSA untouched).
        b.taxable += -cashNeed; // -cashNeed is the surplus magnitude
        withdrawalGross = 0;
      } else {
        b.hsa -= hsaForHealth;
        withdraw(b, cashNeed + wTax, taxableGainFraction);
        withdrawalGross = cashNeed + wTax;
      }
    }

    // --- Growth ------------------------------------------------------------
    const preGrowth = totalLiquid(b);
    const r = opts.returns ? opts.returns[i] ?? a.realReturn : a.realReturn;
    b.taxable *= 1 + r;
    b.trad *= 1 + r;
    b.roth *= 1 + r;
    b.hsa *= 1 + r;
    const endBalance = totalLiquid(b);
    const investmentGrowth = endBalance - preGrowth;

    if (age === s.moveAge) portfolioAtMove = preGrowth;
    if (endBalance < 0 && depletionAge === null) depletionAge = age;

    const grossHC = phase === "preMove" ? 0 : grossHealthcareAnnual(age, i, ex, a);
    rows.push({
      year,
      age,
      phase,
      startBalance,
      contribution,
      workIncome,
      rentalNetIncome,
      socialSecurity,
      expenses: nonHousing + housingCost + healthcareNet,
      housingCost,
      healthcareCost: healthcareNet,
      oneTimeInflow,
      withdrawal: phase === "preMove" ? -contribution : withdrawalGross,
      taxes,
      magi,
      acaSubsidy: phase === "preMove" ? 0 : Math.max(0, grossHC - healthcareNet),
      investmentGrowth,
      endBalance,
    });
  }

  const terminal = rows[rows.length - 1].endBalance;
  return {
    rows,
    portfolioAtMove,
    survives: depletionAge === null,
    depletionAge,
    terminalBalance: terminal,
    terminalRealEstateEquity: retainedRealEstateEquity(m),
  };
}
