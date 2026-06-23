import type { ModelInput, ProjectionResult } from "../engine/types";
import { usdShort } from "./format";

export function ProjectionTable({ model, result }: { model: ModelInput; result: ProjectionResult }) {
  const qsbsYear = new Date(model.specter.qsbsCompletionDate).getFullYear();
  const s = model.scenario;
  const isMilestone = (age: number, year: number) =>
    age === s.moveAge || age === s.stopWorkAge || age === model.expenses.medicareAge || year === qsbsYear || (s.includeStartup && year === s.exitYear);

  return (
    <div className="panel">
      <h2>Year-by-year projection ({model.scenario.includeStartup ? "with startup" : "base, no startup"})</h2>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Age</th>
              <th>Year</th>
              <th>Phase</th>
              <th>Start</th>
              <th>Work</th>
              <th>Rental</th>
              <th>Housing</th>
              <th>Health</th>
              <th>ACA sub</th>
              <th>One-time</th>
              <th>Draw</th>
              <th>Tax</th>
              <th>MAGI</th>
              <th>End</th>
            </tr>
          </thead>
          <tbody>
            {result.rows.map((r) => (
              <tr key={r.age} className={`${isMilestone(r.age, r.year) ? "milestone" : ""} ${r.endBalance < 0 ? "neg" : ""}`}>
                <td>{r.age}</td>
                <td>{r.year}</td>
                <td className="muted">{phaseLabel(r.phase)}</td>
                <td>{usdShort(r.startBalance)}</td>
                <td>{r.workIncome ? usdShort(r.workIncome) : "—"}</td>
                <td>{r.rentalNetIncome ? usdShort(r.rentalNetIncome) : "—"}</td>
                <td>{r.housingCost ? usdShort(r.housingCost) : "—"}</td>
                <td>{r.healthcareCost ? usdShort(r.healthcareCost) : "—"}</td>
                <td>{r.acaSubsidy ? usdShort(r.acaSubsidy) : "—"}</td>
                <td style={{ color: r.oneTimeInflow ? "var(--good)" : undefined }}>{r.oneTimeInflow ? usdShort(r.oneTimeInflow) : "—"}</td>
                <td>{r.withdrawal > 0 ? usdShort(r.withdrawal) : r.withdrawal < 0 ? `+${usdShort(-r.withdrawal)}` : "—"}</td>
                <td>{r.taxes ? usdShort(r.taxes) : "—"}</td>
                <td>{r.magi ? usdShort(r.magi) : "—"}</td>
                <td><strong>{usdShort(r.endBalance)}</strong></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="muted small">
        Highlighted rows = milestones (move, stop work, Medicare, QSBS {qsbsYear}{s.includeStartup ? `, exit ${s.exitYear}` : ""}). "Draw" shows
        portfolio withdrawals; a +value is net saving. All figures in today's dollars.
      </p>
    </div>
  );
}

function phaseLabel(p: ProjectionResult["rows"][number]["phase"]): string {
  return { preMove: "pre-move", ptWork: "part-time", preMedicare: "pre-65", medicare: "Medicare" }[p];
}
