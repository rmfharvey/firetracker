// ===========================================================================
// Default model input — seeded from docs/initial_info.md and the June 2026
// research findings (docs/research/*). These are the numbers you update over
// time. The UI lets you edit any of them; this is the starting snapshot.
// ===========================================================================

import type {
  Account,
  Assumptions,
  ExpenseProfile,
  Family,
  ModelInput,
  NewHouse,
  Property,
  RentalAssumptions,
  ScenarioSelection,
  SpecterEquity,
  SummitryEquity,
  TaxConstants,
} from "./types";

export const family: Family = {
  currentYear: 2026,
  currentAge: 37,
};

// 2026 tax constants — verified June 2026 (see docs/research/2026-tax-aca-findings.md).
export const tax2026: TaxConstants = {
  year: 2026,
  stdDeductionMFJ: 32_200,
  ltcg0PctCeiling: 98_900, // taxable income
  ltcg15PctCeiling: 613_700,
  fedOrdinaryEffectiveRate: 0.12, // blended effective rate on modest Trad withdrawals in retirement
  caIncomeRate: 0.093, // CA marginal on ordinary/gains for this income band
  caQsbsRate: 0.133, // CA fully taxes QSBS gains (top blended w/ MHST)
  // ACA — cliff is BACK for 2026 (enhanced subsidies expired 12/31/2025).
  fpl4: 32_150, // 2025 HHS guideline used for 2026 coverage, family of 4
  acaEnhancedSubsidies: false, // set true if Congress restores enhanced PTC
  acaCliffPctFpl: 4.0, // 400% FPL = $128,600
  acaExpectedContribPct: 0.095, // ~9.5% of income near the top of the band
};

export const assumptions: Assumptions = {
  realReturn: 0.07,
  mcMeanReturn: 0.05,
  mcStdev: 0.12,
  swr: 0.035, // 3.5% for a ~46yr horizon (toggle to 0.04 for headline comparison)
  dividendYield: 0.015,
  healthcareRealInflation: 0.03,
  baristaCoverage: 0.5,
  // "Roughly breaking even, not saving beyond retirement contributions."
  // Approx: both maxing 401k ($24.5k each) + employer match + HSA ≈ ~$70k/yr real.
  preMoveAnnualContribution: 70_000,
  endAge: 90,
  socialSecurityAnnual: 0, // conservative default OFF; turn on to model SS
  socialSecurityStartAge: 67,
  tax: tax2026,
};

export const accounts: Account[] = [
  { id: "ross-401k", label: "Ross 401(k)", owner: "ross", type: "trad", balance: 214_079.24 },
  { id: "ross-roth401k", label: "Ross Roth 401(k)", owner: "ross", type: "roth", balance: 142_719.49 },
  { id: "ross-ira", label: "Ross IRA", owner: "ross", type: "trad", balance: 9.01 },
  { id: "ross-rothira", label: "Ross Roth IRA", owner: "ross", type: "roth", balance: 51_272.58 },
  { id: "ross-hsa", label: "Ross HSA", owner: "ross", type: "hsa", balance: 76_758.32 },
  { id: "emily-401k", label: "Emily 401(k)", owner: "emily", type: "trad", balance: 392_392.0 },
  { id: "emily-roth401k", label: "Emily Roth 401(k)", owner: "emily", type: "roth", balance: 163_758.0 },
  { id: "emily-rothira", label: "Emily Roth IRA", owner: "emily", type: "roth", balance: 100_000.0 },
  // Taxable brokerage — UNCONFIRMED in the spec (open question #7). Start at 0; edit when known.
  { id: "taxable", label: "Taxable brokerage", owner: "joint", type: "taxable", balance: 0, gainFraction: 0.5 },
];

export const expenses: ExpenseProfile = {
  preMoveMonthly: 22_000,
  postMoveNonHousingMonthly: 7_000,
  healthcareBands: [
    { fromAge: 44, toAge: 49, monthly: 2_200 },
    { fromAge: 50, toAge: 54, monthly: 2_800 },
    { fromAge: 55, toAge: 59, monthly: 3_200 },
    { fromAge: 60, toAge: 64, monthly: 3_800 },
  ],
  medicareMonthly: 800,
  medicareAge: 65,
};

export const sanMateo: Property = {
  id: "san-mateo",
  label: "San Mateo house",
  value: 1_500_000,
  mortgageBalance: 1_005_377.09,
  monthlyCost: 8_500,
  sellingCostPct: 0.045,
};

export const truckeeCondo: Property = {
  id: "truckee-condo",
  label: "Truckee condo",
  value: 605_000,
  mortgageBalance: 251_791.54,
  monthlyCost: 3_000,
  sellingCostPct: 0.06,
};

export const newHouse: NewHouse = {
  price: 1_500_000,
  downPaymentPct: 0.2,
  mortgageRate: 0.065,
  termYears: 30,
  // property tax ~1.25% ($1,560/mo) + insurance $250 + utilities $400 = ~$2,210/mo
  monthlyCarryExMortgage: 2_210,
};

// Long-term rental only — STR is effectively closed (permit cap full).
// See docs/research/truckee-real-estate-findings.md.
export const rental: RentalAssumptions = {
  grossMonthlyRent: 3_200,
  vacancyPct: 0.06,
  managementPct: 0.1,
  maintenanceMonthly: 200,
  // Condo all-in ~$3,000/mo (incl. its $251.8k mortgage) minus ~$150 utilities
  // the tenant pays. This makes a leveraged condo rental roughly cash-neutral —
  // the honest result; the value is equity build-up, not cash flow.
  ownerCarryMonthly: 2_850,
  taxRate: 0.25,
};

export const specter: SpecterEquity = {
  shares: 87_000,
  strikePrice: 0.35,
  costBasis: 30_450,
  current409a: 3.52,
  qsbsCompletionDate: "2030-09-03",
  lean: {
    label: "Lean",
    fullyDilutedShares: 20_000_000,
    preferenceStack: 150_000_000,
    preferredFraction: 0.55,
  },
  heavy: {
    label: "Heavy",
    fullyDilutedShares: 30_000_000,
    preferenceStack: 250_000_000,
    preferredFraction: 0.65,
  },
};

export const summitry: SummitryEquity = {
  shares: 65_000,
  costBasis: 65_000,
  currentFmv: 1.0,
  ltcgRate: 0.2,
};

export const scenario: ScenarioSelection = {
  housing: "condo",
  work: "partTime",
  includeStartup: false,
  exitValuation: 1_000_000_000,
  exitYear: 2032,
  capCase: "lean",
  moveAge: 44,
  stopWorkAge: 55,
};

export const defaultModel: ModelInput = {
  family,
  assumptions,
  accounts,
  expenses,
  sanMateo,
  truckeeCondo,
  newHouse,
  rental,
  specter,
  summitry,
  scenario,
};
