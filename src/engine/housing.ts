// ===========================================================================
// Housing & rental cash-flow helpers (all in real / today's dollars).
// ===========================================================================

import type { HousingScenario, ModelInput, Property, RentalAssumptions } from "./types";

/** Standard fixed-rate monthly mortgage payment (P&I). */
export function monthlyMortgagePayment(principal: number, annualRate: number, termYears: number): number {
  if (principal <= 0) return 0;
  const r = annualRate / 12;
  const n = termYears * 12;
  if (r === 0) return principal / n;
  return (principal * r) / (1 - Math.pow(1 + r, -n));
}

/** Net cash proceeds from selling a property: value*(1-sellingCost) - mortgage. */
export function netSaleProceeds(p: Property): number {
  return p.value * (1 - p.sellingCostPct) - p.mortgageBalance;
}

/**
 * Equity rolled from home sales into the new-house down payment, by scenario:
 * - buyHouse: sell BOTH homes -> roll SM net + condo net.
 * - buyHouseRentCondo: sell SM only -> roll SM net (condo kept as rental).
 */
export function rolledEquity(m: ModelInput): number {
  const smNet = netSaleProceeds(m.sanMateo);
  if (m.scenario.housing === "buyHouse") return smNet + netSaleProceeds(m.truckeeCondo);
  if (m.scenario.housing === "buyHouseRentCondo") return smNet;
  return 0;
}

/** Financed principal on the new house = price - down payment (rolled equity). */
export function newHouseLoan(m: ModelInput): number {
  return Math.max(0, m.newHouse.price - rolledEquity(m));
}

/** New-house all-in monthly cost (mortgage P&I on the financed portion + carry). */
export function newHouseMonthlyCost(m: ModelInput): number {
  const loan = newHouseLoan(m);
  const pi = monthlyMortgagePayment(loan, m.newHouse.mortgageRate, m.newHouse.termYears);
  return pi + m.newHouse.monthlyCarryExMortgage;
}

/** Monthly net rental cash flow for the condo (scenario C). Can be negative. */
export function netRentalMonthly(r: RentalAssumptions): number {
  const effectiveRent = r.grossMonthlyRent * (1 - r.vacancyPct) * (1 - r.managementPct);
  return effectiveRent - r.maintenanceMonthly - r.ownerCarryMonthly;
}

/** Post-move monthly housing cost for the chosen scenario. */
export function postMoveHousingMonthly(m: ModelInput): number {
  switch (m.scenario.housing) {
    case "condo":
      // Sold SM, paid off condo mortgage from proceeds -> non-mortgage carry only.
      // Spec: ~$1,350/mo (HOA + tax + ins + utilities).
      return 1_350;
    case "buyHouse":
    case "buyHouseRentCondo":
      return newHouseMonthlyCost(m);
  }
}

/**
 * One-time liquid cash added to the portfolio at the move, by scenario.
 * - condo: sell SM, pay off condo mortgage, leftover -> portfolio.
 * - buyHouse: sell SM + condo, buy house (down payment), leftover -> portfolio.
 * - buyHouseRentCondo: sell SM only, buy house (down payment), keep condo;
 *   leftover SM proceeds -> portfolio.
 */
export function moveCashFlow(m: ModelInput): number {
  switch (m.scenario.housing) {
    case "condo":
      // Sell SM, pay off the condo mortgage, leftover -> portfolio.
      return netSaleProceeds(m.sanMateo) - m.truckeeCondo.mortgageBalance;
    case "buyHouse":
    case "buyHouseRentCondo":
      // Roll equity into the down payment; any excess over price -> portfolio.
      return Math.max(0, rolledEquity(m) - m.newHouse.price);
  }
}

/**
 * Illiquid real-estate equity retained AFTER the move (rough, held flat in real
 * terms for the terminal estate figure). Liquid proceeds are handled separately
 * by moveCashFlow and live in the portfolio.
 */
export function retainedRealEstateEquity(m: ModelInput): number {
  switch (m.scenario.housing) {
    case "condo":
      return m.truckeeCondo.value; // owned free and clear after payoff
    case "buyHouse":
      return Math.min(rolledEquity(m), m.newHouse.price); // starting equity in new house
    case "buyHouseRentCondo":
      return (
        Math.min(rolledEquity(m), m.newHouse.price) +
        (m.truckeeCondo.value - m.truckeeCondo.mortgageBalance)
      );
  }
}

export function housingLabel(h: HousingScenario): string {
  switch (h) {
    case "condo":
      return "Move into condo";
    case "buyHouse":
      return "Buy house (sell condo)";
    case "buyHouseRentCondo":
      return "Buy house + rent condo";
  }
}
