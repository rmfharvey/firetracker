// ===========================================================================
// Headline FIRE target numbers (the finish-line gate). The year-by-year
// projection is the truth check; this is the quick "what's our number".
// ===========================================================================

import type { FireTarget, HousingScenario, ModelInput, WorkScenario } from "./types";
import { postMoveHousingMonthly } from "./housing";

const HOUSING: HousingScenario[] = ["condo", "buyHouse", "buyHouseRentCondo"];
const WORK: WorkScenario[] = ["fullFire", "baristaFire", "partTime"];

/** Representative annual healthcare cost (unsubsidized midpoint across bands). */
export function healthcareMidpointAnnual(m: ModelInput): number {
  const bands = m.expenses.healthcareBands;
  const avgMonthly = bands.reduce((s, b) => s + b.monthly, 0) / bands.length;
  return avgMonthly * 12;
}

/** Representative annual spend post-move for a housing scenario (incl. healthcare). */
export function annualSpend(m: ModelInput, housing: HousingScenario): number {
  const saved = m.scenario.housing;
  // Temporarily evaluate housing for the requested scenario.
  const housingMonthly = postMoveHousingMonthly({ ...m, scenario: { ...m.scenario, housing } });
  void saved;
  const nonHousing = m.expenses.postMoveNonHousingMonthly * 12;
  let rentalOffset = 0;
  if (housing === "buyHouseRentCondo") {
    // Net rental income reduces effective spend (can be negative).
    const r = m.rental;
    const net = (r.grossMonthlyRent * (1 - r.vacancyPct) * (1 - r.managementPct) - r.maintenanceMonthly - r.ownerCarryMonthly) * 12;
    rentalOffset = net;
  }
  return nonHousing + housingMonthly * 12 + healthcareMidpointAnnual(m) - rentalOffset;
}

export function fireTarget(m: ModelInput, housing: HousingScenario, work: WorkScenario): FireTarget {
  const spend = annualSpend(m, housing);
  let effectiveSpend = spend;
  switch (work) {
    case "fullFire":
      effectiveSpend = spend;
      break;
    case "partTime":
      effectiveSpend = Math.max(0, spend - 60_000);
      break;
    case "baristaFire":
      effectiveSpend = spend * (1 - m.assumptions.baristaCoverage);
      break;
  }
  return { housing, work, annualSpend: spend, target: effectiveSpend / m.assumptions.swr };
}

export function allFireTargets(m: ModelInput): FireTarget[] {
  const out: FireTarget[] = [];
  for (const h of HOUSING) for (const w of WORK) out.push(fireTarget(m, h, w));
  return out;
}
