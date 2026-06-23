import type { ModelInput, ProjectionResult, FireTarget } from "../engine/types";
import type { MonteCarloResult } from "../engine/montecarlo";
import { fireTarget } from "../engine/fireTargets";
import { specterExitNet } from "../engine/waterfall";
import { housingLabel } from "../engine/housing";
import { usdShort, pct } from "./format";

interface Props {
  model: ModelInput;
  base: ProjectionResult;
  withStartup: ProjectionResult;
  mc: MonteCarloResult;
  liquidNow: number;
  reEquityNow: number;
  startupRealizedNow: number;
}

export function Dashboard({ model, base, withStartup, mc, liquidNow, reEquityNow, startupRealizedNow }: Props) {
  const s = model.scenario;
  const netWorthNow = liquidNow + reEquityNow + startupRealizedNow;
  const exit = specterExitNet(model.specter, s.exitValuation, s.capCase, s.exitYear, model.assumptions.tax);
  const targetForCurrent = fireTarget(model, s.housing, s.work);
  const gap = base.portfolioAtMove - targetForCurrent.target;

  const works: FireTarget["work"][] = ["fullFire", "baristaFire", "partTime"];
  const workLabel: Record<string, string> = { fullFire: "Full retire", baristaFire: "Barista 50%", partTime: "Part-time $60k" };

  return (
    <div className="panel">
      <h2>Dashboard — {housingLabel(s.housing)}</h2>

      <div className="kpis">
        <Kpi label="Net worth today" value={usdShort(netWorthNow)} note={`liquid ${usdShort(liquidNow)} + RE ${usdShort(reEquityNow)} + equity ${usdShort(startupRealizedNow)}`} />
        <Kpi label={`Portfolio at move (age ${s.moveAge})`} value={usdShort(base.portfolioAtMove)} note="base plan, no startup" />
        <Kpi
          label="Base plan to 90"
          value={base.survives ? "Survives" : `Depletes @ ${base.depletionAge}`}
          cls={base.survives ? "good" : "bad"}
          note={`gap to target ${gap >= 0 ? "+" : ""}${usdShort(gap)}`}
        />
        <Kpi
          label="Monte Carlo success"
          value={pct(mc.successRate, 0)}
          cls={mc.successRate >= 0.85 ? "good" : mc.successRate >= 0.7 ? "" : "bad"}
          note={`${mc.trials} trials · ${pct(model.assumptions.mcMeanReturn)}±${pct(model.assumptions.mcStdev)}`}
        />
        <Kpi label="Estate at 90 (base)" value={usdShort(base.terminalBalance)} note={`+ RE ${usdShort(base.terminalRealEstateEquity)}`} />
        <Kpi
          label="Estate at 90 (w/ startup)"
          value={usdShort(withStartup.terminalBalance)}
          cls="startup"
          note={s.includeStartup ? `exit ${usdShort(s.exitValuation)} ${s.capCase}` : "toggle startup on"}
        />
        <Kpi
          label="Startup net at exit"
          value={usdShort(exit.afterTax)}
          cls="startup"
          note={`after CA tax · ${exit.qsbsQualified ? "QSBS ✓" : "pre-QSBS"} · pre-tax ${usdShort(exit.preTax)}`}
        />
      </div>

      <h3>FIRE target progress — {housingLabel(s.housing)} (portfolio at move vs target @ {pct(model.assumptions.swr)} SWR)</h3>
      {works.map((w) => {
        const t = fireTarget(model, s.housing, w);
        const baseProg = t.target > 0 ? base.portfolioAtMove / t.target : 1;
        const upProg = t.target > 0 ? withStartup.portfolioAtMove / t.target : 1;
        return (
          <div className="progress" key={w}>
            <div className="row">
              <span>{workLabel[w]}</span>
              <span className="muted">
                {usdShort(base.portfolioAtMove)} / {usdShort(t.target)} ({pct(baseProg, 0)})
              </span>
            </div>
            <div className="bar">
              {s.includeStartup && upProg > baseProg && (
                <span className="startup" style={{ width: `${Math.min(100, upProg * 100)}%`, position: "absolute" }} />
              )}
              <span className="base" style={{ width: `${Math.min(100, baseProg * 100)}%`, position: "relative" }} />
            </div>
          </div>
        );
      })}
      <p className="muted small" style={{ marginTop: 4 }}>
        When the startup exit lands after the move, its value shows up in survival & estate (above), not in
        portfolio-at-move. The base plan is the one that must work on its own.
      </p>
    </div>
  );
}

function Kpi({ label, value, note, cls }: { label: string; value: string; note?: string; cls?: string }) {
  return (
    <div className="kpi">
      <div className="label">{label}</div>
      <div className={`value ${cls ?? ""}`}>{value}</div>
      {note && <div className="note">{note}</div>}
    </div>
  );
}
