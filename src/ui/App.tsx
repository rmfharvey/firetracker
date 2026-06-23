import { useEffect, useMemo, useRef, useState } from "react";
import type { ModelInput } from "../engine/types";
import { project } from "../engine/projection";
import { monteCarlo } from "../engine/montecarlo";
import { specterExitNet } from "../engine/waterfall";
import { loadModel, saveModel, resetModel, exportModel, importModel } from "../state/store";
import { Controls } from "./Controls";
import { Dashboard } from "./Dashboard";
import { PortfolioChart, WaterfallChart } from "./Charts";
import { ProjectionTable } from "./ProjectionTable";
import { Editors } from "./Editors";
import { usd } from "./format";

type Tab = "dashboard" | "projection" | "startup" | "inputs";
const TRIALS = 500;

export function App() {
  const [model, setModel] = useState<ModelInput>(() => loadModel());
  const [tab, setTab] = useState<Tab>("dashboard");
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => saveModel(model), [model]);

  const set = (updater: (m: ModelInput) => ModelInput) => setModel(updater);

  // The base (no-startup) plan is the one that must work on its own.
  const baseModel = useMemo(() => ({ ...model, scenario: { ...model.scenario, includeStartup: false } }), [model]);
  const upModel = useMemo(() => ({ ...model, scenario: { ...model.scenario, includeStartup: true } }), [model]);

  const base = useMemo(() => project(baseModel), [baseModel]);
  const withStartup = useMemo(() => project(upModel), [upModel]);
  const mc = useMemo(() => monteCarlo(baseModel, TRIALS), [baseModel]);

  const liquidNow = model.accounts.reduce((s, a) => s + a.balance, 0);
  const reEquityNow = model.sanMateo.value - model.sanMateo.mortgageBalance + (model.truckeeCondo.value - model.truckeeCondo.mortgageBalance);
  const startupRealizedNow = model.specter.shares * model.specter.current409a + (model.summitry.currentFmv * model.summitry.shares - model.summitry.ltcgRate * Math.max(0, model.summitry.currentFmv * model.summitry.shares - model.summitry.costBasis));

  const exitNet = specterExitNet(model.specter, model.scenario.exitValuation, model.scenario.capCase, model.scenario.exitYear, model.assumptions.tax).afterTax;

  const onImport = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) importModel(f).then(setModel).catch(() => alert("Could not parse that file."));
  };

  return (
    <div className="app">
      <header className="topbar">
        <div>
          <h1>FIRE Tracker — Harvey Family</h1>
          <div className="sub">
            Today's dollars · liquid {usd(liquidNow)} · net worth {usd(liquidNow + reEquityNow + startupRealizedNow)} ·
            {" "}base plan {base.survives ? "survives to 90 ✓" : `depletes @ ${base.depletionAge}`} · MC {Math.round(mc.successRate * 100)}%
          </div>
        </div>
        <div className="toolbar">
          <button onClick={() => exportModel(model)}>Export JSON</button>
          <button onClick={() => fileRef.current?.click()}>Import JSON</button>
          <input ref={fileRef} type="file" accept="application/json" style={{ display: "none" }} onChange={onImport} />
          <button className="warn" onClick={() => { if (confirm("Reset all numbers to the seeded defaults?")) setModel(resetModel()); }}>Reset</button>
        </div>
      </header>

      {!model.assumptions.tax.acaEnhancedSubsidies && (
        <div className="callout">
          <strong>2026 ACA reality baked in:</strong> the enhanced premium subsidies expired 12/31/2025 — the 400%-FPL
          cliff is back. MAGI above {usd(model.assumptions.tax.fpl4 * model.assumptions.tax.acaCliffPctFpl)} (family of 4) = $0 subsidy.
          Managing MAGI under that line (and QSBS gains don't count) is the key healthcare lever. Toggle in Inputs if the law changes.
        </div>
      )}

      <div className="grid cols-sidebar">
        <Controls model={model} set={set} />

        <div>
          <div className="tabs">
            <button className={tab === "dashboard" ? "active" : ""} onClick={() => setTab("dashboard")}>Dashboard</button>
            <button className={tab === "projection" ? "active" : ""} onClick={() => setTab("projection")}>Projection</button>
            <button className={tab === "startup" ? "active" : ""} onClick={() => setTab("startup")}>Startup waterfall</button>
            <button className={tab === "inputs" ? "active" : ""} onClick={() => setTab("inputs")}>Inputs</button>
          </div>

          {tab === "dashboard" && (
            <div className="grid">
              <Dashboard
                model={model}
                base={base}
                withStartup={withStartup}
                mc={mc}
                liquidNow={liquidNow}
                reEquityNow={reEquityNow}
                startupRealizedNow={startupRealizedNow}
              />
              <PortfolioChart model={model} base={base} withStartup={withStartup} mc={mc} />
            </div>
          )}

          {tab === "projection" && <ProjectionTable model={model} result={model.scenario.includeStartup ? withStartup : base} />}

          {tab === "startup" && (
            <div className="grid">
              <WaterfallChart model={model} />
              <div className="panel">
                <h2>Current exit assumptions</h2>
                <p>
                  At a <strong>{usd(model.scenario.exitValuation)}</strong> exit ({model.scenario.capCase} cap table) in {model.scenario.exitYear},
                  Ross nets <strong style={{ color: "var(--startup)" }}>{usd(exitNet)}</strong> after CA tax.
                </p>
                <p className="muted small">
                  Three facts collapse the uncertainty: (1) pro-forma fully-diluted share count, (2) participating vs
                  non-participating preferred, (3) blended SAFE cap. Until confirmed, compare Lean vs Heavy.
                </p>
              </div>
            </div>
          )}

          {tab === "inputs" && <Editors model={model} set={set} />}
        </div>
      </div>

      <footer className="muted small" style={{ marginTop: 20, textAlign: "center" }}>
        Planning tool, not tax/financial advice. Assumptions in <code>docs/research/</code>. Verify QSBS & cap-table specifics with a CPA.
      </footer>
    </div>
  );
}
