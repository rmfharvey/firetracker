// ===========================================================================
// FIRE Tracker — Core engine types
//
// CONVENTION: Everything is in REAL (today's) dollars unless a field name ends
// in `Nominal`. Returns and growth rates are REAL (above-inflation) rates.
// A line item that only rises with general inflation has 0% real growth.
// See PLAN.md §"Modeling conventions".
// ===========================================================================

export type AccountType = "taxable" | "trad" | "roth" | "hsa";

export interface Account {
  id: string;
  label: string;
  owner: "ross" | "emily" | "joint";
  type: AccountType;
  balance: number;
  /**
   * For taxable accounts: fraction of the balance that is unrealized gain
   * (the rest is cost basis). Used to estimate LTCG on withdrawals.
   * Ignored for non-taxable accounts.
   */
  gainFraction?: number;
}

export interface Property {
  id: string;
  label: string;
  value: number;
  mortgageBalance: number;
  /** All-in monthly carrying cost today (mortgage P&I + tax + ins + HOA + util). */
  monthlyCost: number;
  /** Fraction taken by a sale (agent fees, transfer, etc.). e.g. 0.045 */
  sellingCostPct: number;
  /** Mortgage interest rate (informational / payoff decisions). */
  mortgageRate?: number;
}

/**
 * Liquidation-waterfall parameters for a single cap-table assumption case.
 * The waterfall computes common-stock proceeds from a company exit valuation.
 */
export interface CapTableCase {
  label: string;
  /** Total fully-diluted shares at exit. */
  fullyDilutedShares: number;
  /** Total liquidation preference stack ahead of common, in dollars. */
  preferenceStack: number;
  /**
   * Fraction of fully-diluted shares that are preferred (participate in the
   * "everyone converts" pro-rata once exit clears the stack). Common =
   * 1 - preferredFraction. Used to find the conversion threshold.
   */
  preferredFraction: number;
}

export interface SpecterEquity {
  shares: number;
  strikePrice: number;
  costBasis: number;
  current409a: number;
  /** QSBS 5-year (100% federal exclusion) completion date, ISO string. */
  qsbsCompletionDate: string;
  lean: CapTableCase;
  heavy: CapTableCase;
}

export interface SummitryEquity {
  shares: number;
  costBasis: number;
  currentFmv: number;
  ltcgRate: number; // fraction, e.g. 0.20
}

// --------------------------------------------------------------------------
// Scenario selection (the things the user toggles)
// --------------------------------------------------------------------------

export type HousingScenario = "condo" | "buyHouse" | "buyHouseRentCondo";
export type WorkScenario = "fullFire" | "baristaFire" | "partTime";
export type CapCase = "lean" | "heavy";

export interface ScenarioSelection {
  housing: HousingScenario;
  work: WorkScenario;
  /** Layer the startup exit on top of the base (no-startup) plan. */
  includeStartup: boolean;
  /** Headline company exit valuation in dollars (drives the waterfall). */
  exitValuation: number;
  /** Calendar year the startup exit happens (cash hits the portfolio). */
  exitYear: number;
  /** Which cap-table assumption to use for the waterfall. */
  capCase: CapCase;
  /** Age at which the family moves to Truckee. */
  moveAge: number;
  /** Age at which part-time / barista work stops. */
  stopWorkAge: number;
}

// --------------------------------------------------------------------------
// Assumptions (editable knobs) + tax constants
// --------------------------------------------------------------------------

export interface TaxConstants {
  /** Tax year these constants apply to. */
  year: number;
  stdDeductionMFJ: number;
  /** Taxable-income ceiling for the 0% LTCG bracket (MFJ). */
  ltcg0PctCeiling: number;
  /** Taxable-income ceiling for the 15% LTCG bracket (MFJ); above = 20%. */
  ltcg15PctCeiling: number;
  /** Blended effective federal ordinary rate applied to Trad withdrawals/conversions (simplified). */
  fedOrdinaryEffectiveRate: number;
  /** CA marginal rate on capital gains / ordinary income (top-ish blended). */
  caIncomeRate: number;
  /** CA rate applied to QSBS gains (CA does not conform to §1202). */
  caQsbsRate: number;
  // --- ACA ---
  /** 2026 Federal Poverty Level for a family of 4 (annual). */
  fpl4: number;
  /**
   * Whether the enhanced ACA premium tax credits are in effect (no 400% FPL
   * cliff) for the modeled years. If false, MAGI above acaCliffPctFpl * FPL
   * gets ZERO subsidy (the cliff is back).
   */
  acaEnhancedSubsidies: boolean;
  /** Income (as % of FPL) above which subsidies vanish when the cliff applies. */
  acaCliffPctFpl: number;
  /** Expected % of income a household pays for the benchmark plan at the cliff edge (cap). */
  acaExpectedContribPct: number;
}

export interface Assumptions {
  /** Real (after-inflation) expected portfolio return, deterministic path. */
  realReturn: number;
  /** Mean real return for Monte Carlo. */
  mcMeanReturn: number;
  /** Stdev of annual real return for Monte Carlo. */
  mcStdev: number;
  /** Safe withdrawal rate for the headline FIRE target. */
  swr: number;
  /** Portfolio dividend yield (counts toward MAGI). */
  dividendYield: number;
  /** Real (above-CPI) excess growth of healthcare premiums. */
  healthcareRealInflation: number;
  /** Barista FIRE: fraction of expenses covered by part-time income. */
  baristaCoverage: number;
  /** Annual real retirement-account contributions while working full-time pre-move. */
  preMoveAnnualContribution: number;
  /** Projection end age. */
  endAge: number;
  /** Social Security: annual household benefit (real), 0 to disable. */
  socialSecurityAnnual: number;
  /** Age Social Security begins. */
  socialSecurityStartAge: number;
  tax: TaxConstants;
}

// --------------------------------------------------------------------------
// Expense model
// --------------------------------------------------------------------------

export interface ExpenseProfile {
  /** Pre-move total monthly spend (Bay Area, includes both homes + childcare). */
  preMoveMonthly: number;
  /** Post-move non-housing monthly spend (post-childcare). */
  postMoveNonHousingMonthly: number;
  /** Age-banded monthly healthcare premiums (unsubsidized). */
  healthcareBands: { fromAge: number; toAge: number; monthly: number }[];
  /** Medicare monthly cost (both, supplemental) from age 65. */
  medicareMonthly: number;
  medicareAge: number;
}

// --------------------------------------------------------------------------
// Family
// --------------------------------------------------------------------------

export interface Family {
  currentYear: number;
  currentAge: number; // both are the same age in this profile
}

// --------------------------------------------------------------------------
// Rental (scenario C: buy house + rent out condo)
// --------------------------------------------------------------------------

export interface RentalAssumptions {
  /** Gross monthly rent for the condo. */
  grossMonthlyRent: number;
  /** Vacancy allowance (fraction of gross). */
  vacancyPct: number;
  /** Property management fee (fraction of collected rent). */
  managementPct: number;
  /** Monthly maintenance/capex reserve (interior; HOA covers exterior). */
  maintenanceMonthly: number;
  /**
   * Owner's all-in monthly carrying cost the LANDLORD still pays regardless of
   * the tenant: condo mortgage P&I + HOA + property tax + landlord insurance.
   * (≈ the condo's all-in monthly cost minus utilities the tenant pays.)
   * Keeping this as one transparent number avoids double-counting.
   */
  ownerCarryMonthly: number;
  /** Effective tax rate on positive net rental income (after depreciation shield). */
  taxRate: number;
}

// --------------------------------------------------------------------------
// New Truckee house (scenarios B and C)
// --------------------------------------------------------------------------

export interface NewHouse {
  price: number;
  downPaymentPct: number;
  mortgageRate: number;
  termYears: number;
  /** Monthly non-mortgage carry (property tax + insurance + utilities + HOA). */
  monthlyCarryExMortgage: number;
}

// --------------------------------------------------------------------------
// Full model input
// --------------------------------------------------------------------------

export interface ModelInput {
  family: Family;
  assumptions: Assumptions;
  accounts: Account[];
  expenses: ExpenseProfile;
  sanMateo: Property;
  truckeeCondo: Property;
  newHouse: NewHouse;
  rental: RentalAssumptions;
  specter: SpecterEquity;
  summitry: SummitryEquity;
  scenario: ScenarioSelection;
}

// --------------------------------------------------------------------------
// Outputs
// --------------------------------------------------------------------------

export interface YearRow {
  year: number;
  age: number;
  phase: "preMove" | "ptWork" | "preMedicare" | "medicare";
  startBalance: number;
  /** Pre-move retirement savings added this year (0 post-move). */
  contribution: number;
  workIncome: number;
  rentalNetIncome: number;
  socialSecurity: number;
  expenses: number;
  housingCost: number;
  healthcareCost: number;
  /** Cash inflow from one-time events this year (house sales, startup exit, net of tax). */
  oneTimeInflow: number;
  /** Gross portfolio withdrawal to cover shortfall (incl. taxes grossed up). */
  withdrawal: number;
  /** Estimated taxes paid this year (withdrawal tax + rental + startup CA). */
  taxes: number;
  /** Modified AGI for ACA purposes this year. */
  magi: number;
  /** ACA subsidy received (positive = savings vs unsubsidized premium). */
  acaSubsidy: number;
  investmentGrowth: number;
  endBalance: number;
}

export interface ProjectionResult {
  rows: YearRow[];
  /** Liquid portfolio at the move year (age = moveAge). */
  portfolioAtMove: number;
  /** Whether the liquid portfolio stays >= 0 through endAge. */
  survives: boolean;
  /** First age at which endBalance goes negative (or null if never). */
  depletionAge: number | null;
  /** Terminal (estate) liquid portfolio at endAge. */
  terminalBalance: number;
  /** Plus illiquid real-estate equity at end (rough). */
  terminalRealEstateEquity: number;
}

export interface FireTarget {
  housing: HousingScenario;
  work: WorkScenario;
  /** Annual spend used for the target (incl. healthcare midpoint). */
  annualSpend: number;
  /** Headline target = annualSpend / swr. */
  target: number;
}

export interface WaterfallPoint {
  exitValuation: number;
  leanNetPreTax: number;
  heavyNetPreTax: number;
  leanNetAfterCaTax: number;
  heavyNetAfterCaTax: number;
}
