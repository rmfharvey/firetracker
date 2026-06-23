// ===========================================================================
// Startup liquidation waterfall.
//
// Computes Ross's common-stock proceeds from a company exit valuation, under a
// 1x non-participating preferred stack. This is NOT a linear multiple — below
// the preferred's conversion threshold, common can be $0 regardless of the
// headline exit price (the "cliff"). Verified against the spec's Lean/Heavy
// table (e.g. Lean $250M -> ~$970K, Heavy $500M -> ~$1.45M).
// ===========================================================================

import type { CapCase, CapTableCase, SpecterEquity, TaxConstants } from "./types";

/** Pre-tax common-stock proceeds to Ross at a given company exit valuation. */
export function commonProceeds(
  exitValuation: number,
  rossShares: number,
  c: CapTableCase
): number {
  if (exitValuation <= 0) return 0;
  // Preferred takes the better of its fixed preference or its as-converted
  // pro-rata, but never more than the whole exit.
  const asConverted = c.preferredFraction * exitValuation;
  const preferredTake = Math.min(exitValuation, Math.max(c.preferenceStack, asConverted));
  const remainderToCommon = Math.max(0, exitValuation - preferredTake);

  const commonShares = c.fullyDilutedShares * (1 - c.preferredFraction);
  if (commonShares <= 0) return 0;
  const rossCommonFraction = rossShares / commonShares;
  return remainderToCommon * rossCommonFraction;
}

/**
 * The exit valuation at which common first starts receiving money, and the one
 * at which preferred converts (waterfall goes pro-rata). Useful for the cliff
 * visualization.
 */
export function thresholds(c: CapTableCase): { commonStartsAt: number; proRataAt: number } {
  // Common starts once exit exceeds the preference stack (preferred still on
  // preference until conversion, so common gets exit - preference).
  const commonStartsAt = c.preferenceStack;
  // Preferred converts when as-converted >= preference: pref% * exit = stack.
  const proRataAt = c.preferenceStack / c.preferredFraction;
  return { commonStartsAt, proRataAt };
}

/**
 * After-California-tax proceeds. Assumes QSBS qualified (100% federal exclusion
 * after the completion date) so federal = $0 and only CA taxes the gain.
 * If `qsbsQualified` is false, also applies federal LTCG via `fedLtcgRate`.
 */
export function afterTaxProceeds(
  preTax: number,
  costBasis: number,
  tax: TaxConstants,
  qsbsQualified: boolean,
  fedLtcgRate = 0.2
): number {
  const gain = Math.max(0, preTax - costBasis);
  const caTax = gain * tax.caQsbsRate;
  const fedTax = qsbsQualified ? 0 : gain * fedLtcgRate;
  return preTax - caTax - fedTax;
}

export function selectCase(specter: SpecterEquity, capCase: CapCase): CapTableCase {
  return capCase === "lean" ? specter.lean : specter.heavy;
}

/** Is the QSBS 5-year clock complete by the given calendar year (Sept 3 cutoff)? */
export function qsbsQualifiedByYear(specter: SpecterEquity, year: number): boolean {
  const completion = new Date(specter.qsbsCompletionDate).getFullYear();
  return year >= completion;
}

/** Net cash Ross receives from a Specter exit in `year`, after tax. */
export function specterExitNet(
  specter: SpecterEquity,
  exitValuation: number,
  capCase: CapCase,
  year: number,
  tax: TaxConstants
): { preTax: number; afterTax: number; qsbsQualified: boolean } {
  const c = selectCase(specter, capCase);
  const preTax = commonProceeds(exitValuation, specter.shares, c);
  const qsbsQualified = qsbsQualifiedByYear(specter, year);
  const afterTax = afterTaxProceeds(preTax, specter.costBasis, tax, qsbsQualified);
  return { preTax, afterTax, qsbsQualified };
}
