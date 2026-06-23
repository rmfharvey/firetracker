import type { ModelInput, HousingScenario, WorkScenario, CapCase } from "../engine/types";
import { housingLabel } from "../engine/housing";
import { usdShort, pct } from "./format";

interface Props {
  model: ModelInput;
  set: (updater: (m: ModelInput) => ModelInput) => void;
}

const HOUSING: HousingScenario[] = ["condo", "buyHouse", "buyHouseRentCondo"];
const WORK: { id: WorkScenario; label: string }[] = [
  { id: "fullFire", label: "Full retire" },
  { id: "partTime", label: "Part-time $60k" },
  { id: "baristaFire", label: "Barista (50%)" },
];

export function Controls({ model, set }: Props) {
  const s = model.scenario;
  const setScenario = (patch: Partial<ModelInput["scenario"]>) =>
    set((m) => ({ ...m, scenario: { ...m.scenario, ...patch } }));
  const setAssumption = (patch: Partial<ModelInput["assumptions"]>) =>
    set((m) => ({ ...m, assumptions: { ...m.assumptions, ...patch } }));

  return (
    <div className="panel">
      <h2>Scenario</h2>

      <div className="lbl muted small">Housing</div>
      <div className="seg" style={{ marginBottom: 12 }}>
        {HOUSING.map((h) => (
          <button key={h} className={s.housing === h ? "active" : ""} onClick={() => setScenario({ housing: h })}>
            {housingLabel(h)}
          </button>
        ))}
      </div>

      <div className="lbl muted small">Work</div>
      <div className="seg" style={{ marginBottom: 12 }}>
        {WORK.map((w) => (
          <button key={w.id} className={s.work === w.id ? "active" : ""} onClick={() => setScenario({ work: w.id })}>
            {w.label}
          </button>
        ))}
      </div>

      <Slider
        label="Move to Truckee at age"
        value={s.moveAge}
        min={40}
        max={55}
        step={1}
        fmt={(v) => `${v}`}
        onChange={(v) => setScenario({ moveAge: v })}
      />
      <Slider
        label="Stop part-time work at age"
        value={s.stopWorkAge}
        min={s.moveAge}
        max={70}
        step={1}
        fmt={(v) => `${v}`}
        onChange={(v) => setScenario({ stopWorkAge: v })}
      />
      <Slider
        label="Real return"
        value={model.assumptions.realReturn}
        min={0.02}
        max={0.1}
        step={0.0025}
        fmt={(v) => pct(v)}
        onChange={(v) => setAssumption({ realReturn: v })}
      />
      <Slider
        label="Safe withdrawal rate (headline target)"
        value={model.assumptions.swr}
        min={0.025}
        max={0.05}
        step={0.0025}
        fmt={(v) => pct(v)}
        onChange={(v) => setAssumption({ swr: v })}
      />

      <h3 style={{ color: "var(--startup)" }}>Startup upside (Specter)</h3>
      <label className="field">
        <span className="lbl">
          <span>Include startup exit</span>
          <input
            type="checkbox"
            checked={s.includeStartup}
            onChange={(e) => setScenario({ includeStartup: e.target.checked })}
          />
        </span>
      </label>
      {s.includeStartup && (
        <>
          <Slider
            label="Company exit valuation"
            value={s.exitValuation}
            min={0}
            max={2_000_000_000}
            step={25_000_000}
            fmt={usdShort}
            accent="startup"
            onChange={(v) => setScenario({ exitValuation: v })}
          />
          <Slider
            label="Exit year"
            value={s.exitYear}
            min={2027}
            max={2045}
            step={1}
            fmt={(v) => `${v}`}
            accent="startup"
            onChange={(v) => setScenario({ exitYear: v })}
          />
          <div className="lbl muted small">Cap-table assumption</div>
          <div className="seg">
            {(["lean", "heavy"] as CapCase[]).map((c) => (
              <button key={c} className={s.capCase === c ? "active" : ""} onClick={() => setScenario({ capCase: c })}>
                {c === "lean" ? "Lean" : "Heavy"}
              </button>
            ))}
          </div>
          <p className="muted small" style={{ marginTop: 8 }}>
            Below the preference stack, common is wiped out regardless of headline price. QSBS (100% federal
            exclusion) completes Sept 3, 2030 — CA still taxes ~13.3%.
          </p>
        </>
      )}
    </div>
  );
}

function Slider({
  label,
  value,
  min,
  max,
  step,
  fmt,
  onChange,
  accent,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  fmt: (v: number) => string;
  onChange: (v: number) => void;
  accent?: "startup";
}) {
  return (
    <label className="field">
      <span className="lbl">
        <span>{label}</span>
        <strong style={{ color: accent === "startup" ? "var(--startup)" : "var(--accent)" }}>{fmt(value)}</strong>
      </span>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} />
    </label>
  );
}
