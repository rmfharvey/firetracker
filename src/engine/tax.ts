// ===========================================================================
// Tax & healthcare helpers.
//
// Simplified-but-honest: this is a planning tool, not a tax return. Trad
// withdrawals are taxed at a blended effective ordinary rate; taxable-account
// gains at LTCG (0% when taxable income is low, which it usually is here);
// Roth/HSA tax-free. ACA reflects the 2026 cliff (see research findings).
// ===========================================================================

import type { Assumptions, ExpenseProfile, TaxConstants } from "./types";

/** Age-banded unsubsidized monthly premium, grown at the real healthcare excess. */
export function grossHealthcareAnnual(
  age: number,
  yearsFromNow: number,
  expenses: ExpenseProfile,
  a: Assumptions
): number {
  if (age >= expenses.medicareAge) {
    return expenses.medicareMonthly * 12;
  }
  const band = expenses.healthcareBands.find((b) => age >= b.fromAge && age <= b.toAge);
  // Below the lowest band age, no marketplace cost yet (still on employer plan).
  if (!band) {
    const last = expenses.healthcareBands[expenses.healthcareBands.length - 1];
    const first = expenses.healthcareBands[0];
    if (age < first.fromAge) return 0;
    return last.monthly * 12 * Math.pow(1 + a.healthcareRealInflation, yearsFromNow);
  }
  return band.monthly * 12 * Math.pow(1 + a.healthcareRealInflation, yearsFromNow);
}

/** Applicable-percentage of income the household pays for the benchmark plan. */
function acaApplicablePct(magi: number, tax: TaxConstants): number | null {
  const fpl = tax.fpl4;
  const pctOfFpl = magi / fpl;
  if (tax.acaEnhancedSubsidies) {
    // Enhanced (ARPA-style): no cliff, capped at 8.5%, 0% below 150% FPL.
    if (pctOfFpl <= 1.5) return 0;
    return Math.min(0.085, ((pctOfFpl - 1.5) / (4.0 - 1.5)) * 0.085 + 0);
  }
  // Pre-ARPA sliding scale with a hard cliff at 400% FPL.
  if (pctOfFpl < 1.0) return null; // Medicaid territory; no marketplace PTC
  if (pctOfFpl > tax.acaCliffPctFpl) return null; // CLIFF: zero subsidy
  // Linear ~2% at 150% FPL to ~9.5% at 400% FPL (rough pre-ARPA shape).
  const lo = 1.5,
    hi = 4.0,
    loPct = 0.02,
    hiPct = tax.acaExpectedContribPct;
  const clamped = Math.max(lo, Math.min(hi, pctOfFpl));
  return loPct + ((clamped - lo) / (hi - lo)) * (hiPct - loPct);
}

/**
 * Net healthcare cost after ACA subsidy. Treats the family's plan premium as
 * the benchmark for subsidy purposes (a simplification).
 */
export function netHealthcare(
  grossAnnual: number,
  magi: number,
  age: number,
  expenses: ExpenseProfile,
  tax: TaxConstants
): { gross: number; subsidy: number; net: number } {
  if (age >= expenses.medicareAge || grossAnnual <= 0) {
    return { gross: grossAnnual, subsidy: 0, net: grossAnnual };
  }
  const applicable = acaApplicablePct(magi, tax);
  if (applicable === null) {
    return { gross: grossAnnual, subsidy: 0, net: grossAnnual }; // no subsidy
  }
  const expectedContribution = applicable * magi;
  const subsidy = Math.max(0, grossAnnual - expectedContribution);
  return { gross: grossAnnual, subsidy, net: grossAnnual - subsidy };
}

/** Tax on a Traditional (pre-tax) withdrawal: federal effective + CA. */
export function tradWithdrawalTax(amount: number, tax: TaxConstants): number {
  return amount * (tax.fedOrdinaryEffectiveRate + tax.caIncomeRate);
}

/** Tax on realizing gains from a taxable account given other taxable income. */
export function taxableGainTax(
  gainRealized: number,
  otherTaxableIncome: number,
  tax: TaxConstants
): number {
  // Federal LTCG: 0% while taxable income under the 0% ceiling, else 15%.
  const fedRate = otherTaxableIncome <= tax.ltcg0PctCeiling ? 0 : 0.15;
  return gainRealized * (fedRate + tax.caIncomeRate);
}

/** Tax on net rental income. */
export function rentalTax(netIncome: number, rate: number): number {
  return Math.max(0, netIncome) * rate;
}
