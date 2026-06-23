import {
  ComposedChart,
  Area,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Legend,
} from "recharts";
import type { ModelInput, ProjectionResult } from "../engine/types";
import type { MonteCarloResult } from "../engine/montecarlo";
import { waterfallCurve } from "../engine";
import { fireTarget } from "../engine/fireTargets";
import { usdShort } from "./format";

interface PortfolioProps {
  model: ModelInput;
  base: ProjectionResult;
  withStartup: ProjectionResult;
  mc: MonteCarloResult;
}

export function PortfolioChart({ model, base, withStartup, mc }: PortfolioProps) {
  const s = model.scenario;
  const target = fireTarget(model, s.housing, s.work).target;
  const data = base.rows.map((row, i) => {
    const band = mc.bands[i];
    return {
      age: row.age,
      base: Math.round(row.endBalance),
      startup: s.includeStartup ? Math.round(withStartup.rows[i].endBalance) : undefined,
      range5_95: [Math.round(band.p5), Math.round(band.p95)],
      range25_75: [Math.round(band.p25), Math.round(band.p75)],
      median: Math.round(band.p50),
    };
  });

  return (
    <div className="panel">
      <h2>Portfolio vs age — base plan, Monte Carlo fan, startup overlay</h2>
      <ResponsiveContainer width="100%" height={360}>
        <ComposedChart data={data} margin={{ top: 8, right: 12, bottom: 4, left: 8 }}>
          <CartesianGrid stroke="#2a323c" strokeDasharray="3 3" />
          <XAxis dataKey="age" stroke="#8b97a5" tick={{ fontSize: 11 }} />
          <YAxis stroke="#8b97a5" tick={{ fontSize: 11 }} tickFormatter={usdShort} width={56} />
          <Tooltip
            contentStyle={{ background: "#161b22", border: "1px solid #2a323c", borderRadius: 8, fontSize: 12 }}
            formatter={(v: number | number[]) => (Array.isArray(v) ? `${usdShort(v[0])} – ${usdShort(v[1])}` : usdShort(v))}
            labelFormatter={(l) => `Age ${l}`}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Area name="MC 5–95%" dataKey="range5_95" stroke="none" fill="#4cc2ff" fillOpacity={0.1} />
          <Area name="MC 25–75%" dataKey="range25_75" stroke="none" fill="#4cc2ff" fillOpacity={0.18} />
          <Line name="MC median" dataKey="median" stroke="#8b97a5" dot={false} strokeWidth={1} strokeDasharray="4 3" />
          <Line name="Base (no startup)" dataKey="base" stroke="#4cc2ff" dot={false} strokeWidth={2.2} />
          {s.includeStartup && <Line name="With startup" dataKey="startup" stroke="#bc8cff" dot={false} strokeWidth={2.2} />}
          <ReferenceLine y={target} stroke="#3fb950" strokeDasharray="5 4" label={{ value: "FIRE target", fill: "#3fb950", fontSize: 11, position: "insideTopLeft" }} />
          <ReferenceLine y={0} stroke="#f85149" />
          <ReferenceLine x={s.moveAge} stroke="#d29922" strokeDasharray="2 2" label={{ value: "move", fill: "#d29922", fontSize: 10 }} />
          <ReferenceLine x={s.stopWorkAge} stroke="#d29922" strokeDasharray="2 2" label={{ value: "stop work", fill: "#d29922", fontSize: 10 }} />
          <ReferenceLine x={model.expenses.medicareAge} stroke="#d29922" strokeDasharray="2 2" label={{ value: "Medicare", fill: "#d29922", fontSize: 10 }} />
        </ComposedChart>
      </ResponsiveContainer>
      <div className="legend">
        <span style={{ color: "#4cc2ff" }}>Base path (deterministic {Math.round(model.assumptions.realReturn * 100)}% real)</span>
        <span style={{ color: "#bc8cff" }}>With startup exit</span>
        <span style={{ color: "#8b97a5" }}>Monte Carlo bands</span>
      </div>
    </div>
  );
}

export function WaterfallChart({ model }: { model: ModelInput }) {
  const s = model.scenario;
  const curve = waterfallCurve(model).map((p) => ({
    exit: p.exitValuation,
    lean: Math.round(p.leanNetAfterCaTax),
    heavy: Math.round(p.heavyNetAfterCaTax),
  }));
  const leanStack = model.specter.lean.preferenceStack;
  const heavyStack = model.specter.heavy.preferenceStack;

  return (
    <div className="panel">
      <h2>Startup liquidation waterfall — Ross net (after CA tax) vs company exit</h2>
      <ResponsiveContainer width="100%" height={320}>
        <ComposedChart data={curve} margin={{ top: 8, right: 12, bottom: 4, left: 8 }}>
          <CartesianGrid stroke="#2a323c" strokeDasharray="3 3" />
          <XAxis dataKey="exit" stroke="#8b97a5" tick={{ fontSize: 11 }} tickFormatter={usdShort} />
          <YAxis stroke="#8b97a5" tick={{ fontSize: 11 }} tickFormatter={usdShort} width={56} />
          <Tooltip
            contentStyle={{ background: "#161b22", border: "1px solid #2a323c", borderRadius: 8, fontSize: 12 }}
            formatter={(v: number) => usdShort(v)}
            labelFormatter={(l) => `Exit ${usdShort(Number(l))}`}
          />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Line name="Lean cap table" dataKey="lean" stroke="#4cc2ff" dot={false} strokeWidth={2.2} />
          <Line name="Heavy cap table" dataKey="heavy" stroke="#bc8cff" dot={false} strokeWidth={2.2} />
          <ReferenceLine x={leanStack} stroke="#4cc2ff" strokeDasharray="3 3" label={{ value: "Lean cliff", fill: "#4cc2ff", fontSize: 10 }} />
          <ReferenceLine x={heavyStack} stroke="#bc8cff" strokeDasharray="3 3" label={{ value: "Heavy cliff", fill: "#bc8cff", fontSize: 10 }} />
          {s.includeStartup && (
            <ReferenceLine x={s.exitValuation} stroke="#3fb950" label={{ value: "current", fill: "#3fb950", fontSize: 10 }} />
          )}
        </ComposedChart>
      </ResponsiveContainer>
      <p className="muted small">
        The cliff: below the preference stack (Lean {usdShort(leanStack)}, Heavy {usdShort(heavyStack)}), common
        is wiped out. Each curve goes pro-rata once preferred converts. A 12x "base case" implies a ~$1B exit —
        an upside case, not a base case.
      </p>
    </div>
  );
}
