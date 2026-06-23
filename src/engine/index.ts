export * from "./types";
export * from "./defaults";
export * from "./waterfall";
export * from "./tax";
export * from "./housing";
export * from "./projection";
export * from "./fireTargets";
export * from "./montecarlo";

import type { ModelInput } from "./types";
import { commonProceeds, afterTaxProceeds, qsbsQualifiedByYear, selectCase } from "./waterfall";
import type { WaterfallPoint } from "./types";

/** Build a curve of Ross's payout (Lean & Heavy, pre- & after-CA-tax) across a
 *  range of company exit valuations, for the cliff chart. */
export function waterfallCurve(m: ModelInput, maxExit = 2_000_000_000, steps = 80): WaterfallPoint[] {
  const out: WaterfallPoint[] = [];
  const qualified = qsbsQualifiedByYear(m.specter, m.scenario.exitYear);
  const lean = selectCase(m.specter, "lean");
  const heavy = selectCase(m.specter, "heavy");
  for (let i = 0; i <= steps; i++) {
    const exitValuation = (maxExit / steps) * i;
    const leanPre = commonProceeds(exitValuation, m.specter.shares, lean);
    const heavyPre = commonProceeds(exitValuation, m.specter.shares, heavy);
    out.push({
      exitValuation,
      leanNetPreTax: leanPre,
      heavyNetPreTax: heavyPre,
      leanNetAfterCaTax: afterTaxProceeds(leanPre, m.specter.costBasis, m.assumptions.tax, qualified),
      heavyNetAfterCaTax: afterTaxProceeds(heavyPre, m.specter.costBasis, m.assumptions.tax, qualified),
    });
  }
  return out;
}
