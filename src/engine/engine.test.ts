import { describe, it, expect } from "vitest";
import { defaultModel } from "./defaults";
import { commonProceeds, specterExitNet, selectCase, thresholds } from "./waterfall";
import { fireTarget, annualSpend } from "./fireTargets";
import { project } from "./projection";
import { monteCarlo } from "./montecarlo";
import { netRentalMonthly, netSaleProceeds, newHouseMonthlyCost } from "./housing";

const m = defaultModel;

describe("liquidation waterfall (verified vs spec table)", () => {
  const lean = selectCase(m.specter, "lean");
  const heavy = selectCase(m.specter, "heavy");

  it("$100M exit wipes out common in both cases", () => {
    expect(commonProceeds(100e6, m.specter.shares, lean)).toBe(0);
    expect(commonProceeds(100e6, m.specter.shares, heavy)).toBe(0);
  });

  it("Lean $250M ≈ $970K, Heavy $250M ≈ $0", () => {
    expect(commonProceeds(250e6, m.specter.shares, lean)).toBeCloseTo(966_700, -4);
    expect(commonProceeds(250e6, m.specter.shares, heavy)).toBe(0);
  });

  it("Lean $500M ≈ $2.18M, Heavy $500M ≈ $1.45M", () => {
    expect(commonProceeds(500e6, m.specter.shares, lean)).toBeCloseTo(2_175_000, -4);
    expect(commonProceeds(500e6, m.specter.shares, heavy)).toBeCloseTo(1_450_000, -4);
  });

  it("$1B goes pro-rata (Lean 0.435%, Heavy 0.29%)", () => {
    expect(commonProceeds(1e9, m.specter.shares, lean)).toBeCloseTo(4_350_000, -4);
    expect(commonProceeds(1e9, m.specter.shares, heavy)).toBeCloseTo(2_900_000, -4);
  });

  it("monotonic and never negative", () => {
    let prev = -1;
    for (let v = 0; v <= 2e9; v += 50e6) {
      const p = commonProceeds(v, m.specter.shares, lean);
      expect(p).toBeGreaterThanOrEqual(0);
      expect(p).toBeGreaterThanOrEqual(prev);
      prev = p;
    }
  });

  it("thresholds: common starts at the preference stack", () => {
    expect(thresholds(lean).commonStartsAt).toBe(150e6);
    expect(thresholds(lean).proRataAt).toBeCloseTo(150e6 / 0.55, -3);
  });

  it("after-tax applies CA 13.3% only when QSBS qualified (post-2030)", () => {
    const exit = specterExitNet(m.specter, 1e9, "lean", 2032, m.assumptions.tax);
    expect(exit.qsbsQualified).toBe(true);
    // net ≈ preTax * (1 - 0.133) on the gain
    expect(exit.afterTax).toBeLessThan(exit.preTax);
    expect(exit.afterTax / exit.preTax).toBeGreaterThan(0.86);
  });
});

describe("FIRE targets (verified vs spec @ 4% SWR)", () => {
  const m4 = { ...m, assumptions: { ...m.assumptions, swr: 0.04 } };
  it("condo annual spend ≈ $136K", () => {
    expect(annualSpend(m4, "condo")).toBeCloseTo(136_200, -3);
  });
  it("condo full FIRE ≈ $3.4M, barista ≈ $1.7M, part-time ≈ $1.9M", () => {
    expect(fireTarget(m4, "condo", "fullFire").target).toBeCloseTo(3_405_000, -4);
    expect(fireTarget(m4, "condo", "baristaFire").target).toBeCloseTo(1_702_500, -4);
    expect(fireTarget(m4, "condo", "partTime").target).toBeCloseTo(1_905_000, -4);
  });
  it("buy-house target is much larger than condo", () => {
    expect(fireTarget(m4, "buyHouse", "fullFire").target).toBeGreaterThan(
      fireTarget(m4, "condo", "fullFire").target
    );
  });
});

describe("housing helpers", () => {
  it("SM net sale proceeds ≈ $427K", () => {
    expect(netSaleProceeds(m.sanMateo)).toBeCloseTo(427_123, -2);
  });
  it("condo net sale proceeds ≈ $317K", () => {
    expect(netSaleProceeds(m.truckeeCondo)).toBeCloseTo(316_908, -2);
  });
  it("buy-house monthly cost ~$6.5-7k once both homes' equity is rolled in", () => {
    const buyHouse = { ...m, scenario: { ...m.scenario, housing: "buyHouse" as const } };
    const c = newHouseMonthlyCost(buyHouse);
    expect(c).toBeGreaterThan(6_000);
    expect(c).toBeLessThan(7_500);
  });
  it("rent-condo scenario finances more (only SM equity rolled) -> higher cost", () => {
    const buyHouse = { ...m, scenario: { ...m.scenario, housing: "buyHouse" as const } };
    const rentCondo = { ...m, scenario: { ...m.scenario, housing: "buyHouseRentCondo" as const } };
    expect(newHouseMonthlyCost(rentCondo)).toBeGreaterThan(newHouseMonthlyCost(buyHouse));
  });
  it("leveraged condo rental is roughly cash-neutral (small magnitude)", () => {
    expect(Math.abs(netRentalMonthly(m.rental))).toBeLessThan(1_000);
  });
});

describe("projection engine", () => {
  it("produces a row per year through age 90", () => {
    const r = project(m);
    expect(r.rows.length).toBe(m.assumptions.endAge - m.family.currentAge + 1);
    expect(r.rows[0].age).toBe(37);
    expect(r.rows[r.rows.length - 1].age).toBe(90);
  });

  it("portfolio grows during the pre-move accumulation phase", () => {
    const r = project(m);
    const preMove = r.rows.filter((x) => x.phase === "preMove");
    expect(preMove[preMove.length - 1].endBalance).toBeGreaterThan(preMove[0].startBalance);
  });

  it("condo + part-time base plan (no startup) survives to 90", () => {
    // Spec key insight #1: condo path is fully funded for part-time FIRE at 0x.
    const r = project(m);
    expect(r.survives).toBe(true);
  });

  it("buy-house + full FIRE without startup is much weaker than condo", () => {
    const condo = project({
      ...m,
      scenario: { ...m.scenario, housing: "condo", work: "fullFire", includeStartup: false },
    });
    const house = project({
      ...m,
      scenario: { ...m.scenario, housing: "buyHouse", work: "fullFire", includeStartup: false },
    });
    expect(house.terminalBalance).toBeLessThan(condo.terminalBalance);
  });

  it("adding a $1B startup exit improves the terminal balance", () => {
    const base = project({ ...m, scenario: { ...m.scenario, includeStartup: false } });
    const withExit = project({
      ...m,
      scenario: { ...m.scenario, includeStartup: true, exitValuation: 1e9, exitYear: 2032 },
    });
    expect(withExit.terminalBalance).toBeGreaterThan(base.terminalBalance);
  });

  it("a $100M startup exit (below the stack) adds nothing", () => {
    const base = project({ ...m, scenario: { ...m.scenario, includeStartup: false } });
    const withExit = project({
      ...m,
      scenario: { ...m.scenario, includeStartup: true, exitValuation: 100e6, exitYear: 2032 },
    });
    expect(withExit.terminalBalance).toBeCloseTo(base.terminalBalance, -2);
  });
});

describe("monte carlo", () => {
  it("returns a success rate in [0,1] and percentile bands", () => {
    const mc = monteCarlo(m, 200);
    expect(mc.successRate).toBeGreaterThanOrEqual(0);
    expect(mc.successRate).toBeLessThanOrEqual(1);
    expect(mc.bands.length).toBe(m.assumptions.endAge - m.family.currentAge + 1);
    expect(mc.bands[mc.bands.length - 1].p95).toBeGreaterThanOrEqual(mc.bands[mc.bands.length - 1].p5);
  });

  it("is reproducible with a fixed seed", () => {
    expect(monteCarlo(m, 100, 42).successRate).toBe(monteCarlo(m, 100, 42).successRate);
  });
});
