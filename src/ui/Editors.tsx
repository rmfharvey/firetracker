import type { ModelInput } from "../engine/types";
import { usd } from "./format";

interface Props {
  model: ModelInput;
  set: (updater: (m: ModelInput) => ModelInput) => void;
}

function Num({ label, value, onChange, step = 1000 }: { label: string; value: number; onChange: (v: number) => void; step?: number }) {
  return (
    <label className="field">
      <span className="lbl">
        <span>{label}</span>
      </span>
      <input type="number" value={value} step={step} onChange={(e) => onChange(Number(e.target.value))} />
    </label>
  );
}

export function Editors({ model, set }: Props) {
  const setAcct = (id: string, balance: number) =>
    set((m) => ({ ...m, accounts: m.accounts.map((a) => (a.id === id ? { ...a, balance } : a)) }));
  const setA = (patch: Partial<ModelInput["assumptions"]>) => set((m) => ({ ...m, assumptions: { ...m.assumptions, ...patch } }));
  const setTax = (patch: Partial<ModelInput["assumptions"]["tax"]>) =>
    set((m) => ({ ...m, assumptions: { ...m.assumptions, tax: { ...m.assumptions.tax, ...patch } } }));
  const setEx = (patch: Partial<ModelInput["expenses"]>) => set((m) => ({ ...m, expenses: { ...m.expenses, ...patch } }));
  const setProp = (key: "sanMateo" | "truckeeCondo", patch: Partial<ModelInput["sanMateo"]>) =>
    set((m) => ({ ...m, [key]: { ...m[key], ...patch } }));
  const setHouse = (patch: Partial<ModelInput["newHouse"]>) => set((m) => ({ ...m, newHouse: { ...m.newHouse, ...patch } }));
  const setRental = (patch: Partial<ModelInput["rental"]>) => set((m) => ({ ...m, rental: { ...m.rental, ...patch } }));
  const setSpecter = (patch: Partial<ModelInput["specter"]>) => set((m) => ({ ...m, specter: { ...m.specter, ...patch } }));

  const acctTotal = model.accounts.reduce((s, a) => s + a.balance, 0);

  return (
    <div className="grid cols-2">
      <div className="panel">
        <h2>Accounts ({usd(acctTotal)})</h2>
        {model.accounts.map((a) => (
          <div className="acct-row" key={a.id}>
            <span className="name">{a.label} <span className="muted">· {a.type}</span></span>
            <input type="number" step={1000} value={a.balance} onChange={(e) => setAcct(a.id, Number(e.target.value))} />
            <span className="muted small" style={{ textAlign: "right" }}>{usd(a.balance)}</span>
          </div>
        ))}
        <p className="muted small">Update these as your statements change. Taxable brokerage is $0 by default (unconfirmed in spec — set it if you have one).</p>
      </div>

      <div className="panel">
        <h2>Expenses (monthly, today's $)</h2>
        <Num label="Pre-move total / mo (Bay Area)" value={model.expenses.preMoveMonthly} onChange={(v) => setEx({ preMoveMonthly: v })} step={250} />
        <Num label="Post-move non-housing / mo" value={model.expenses.postMoveNonHousingMonthly} onChange={(v) => setEx({ postMoveNonHousingMonthly: v })} step={250} />
        <Num label="Medicare / mo (both)" value={model.expenses.medicareMonthly} onChange={(v) => setEx({ medicareMonthly: v })} step={50} />
        <h3>Pre-move annual savings</h3>
        <Num label="Retirement contributions / yr" value={model.assumptions.preMoveAnnualContribution} onChange={(v) => setA({ preMoveAnnualContribution: v })} step={5000} />
      </div>

      <div className="panel">
        <h2>Real estate</h2>
        <h3>San Mateo house</h3>
        <Num label="Value" value={model.sanMateo.value} onChange={(v) => setProp("sanMateo", { value: v })} step={25000} />
        <Num label="Mortgage balance" value={model.sanMateo.mortgageBalance} onChange={(v) => setProp("sanMateo", { mortgageBalance: v })} step={10000} />
        <h3>Truckee condo</h3>
        <Num label="Value" value={model.truckeeCondo.value} onChange={(v) => setProp("truckeeCondo", { value: v })} step={25000} />
        <Num label="Mortgage balance" value={model.truckeeCondo.mortgageBalance} onChange={(v) => setProp("truckeeCondo", { mortgageBalance: v })} step={10000} />
        <h3>New Truckee house (scenarios B & C)</h3>
        <Num label="Purchase price" value={model.newHouse.price} onChange={(v) => setHouse({ price: v })} step={50000} />
        <Num label="Mortgage rate" value={model.newHouse.mortgageRate} onChange={(v) => setHouse({ mortgageRate: v })} step={0.0025} />
        <Num label="Non-mortgage carry / mo" value={model.newHouse.monthlyCarryExMortgage} onChange={(v) => setHouse({ monthlyCarryExMortgage: v })} step={100} />
      </div>

      <div className="panel">
        <h2>Condo rental (scenario C)</h2>
        <Num label="Gross rent / mo" value={model.rental.grossMonthlyRent} onChange={(v) => setRental({ grossMonthlyRent: v })} step={100} />
        <Num label="Owner carry / mo (mortgage+HOA+tax+ins)" value={model.rental.ownerCarryMonthly} onChange={(v) => setRental({ ownerCarryMonthly: v })} step={100} />
        <Num label="Maintenance reserve / mo" value={model.rental.maintenanceMonthly} onChange={(v) => setRental({ maintenanceMonthly: v })} step={50} />
        <p className="muted small">STR is effectively closed in Truckee (permit cap full) — model long-term rental only.</p>
        <h2 style={{ marginTop: 16 }}>Specter equity</h2>
        <Num label="Shares" value={model.specter.shares} onChange={(v) => setSpecter({ shares: v })} step={1000} />
        <Num label="Current 409A FMV / share" value={model.specter.current409a} onChange={(v) => setSpecter({ current409a: v })} step={0.25} />
      </div>

      <div className="panel">
        <h2>Assumptions & taxes</h2>
        <div className="grid cols-2">
          <Num label="Healthcare real inflation" value={model.assumptions.healthcareRealInflation} onChange={(v) => setA({ healthcareRealInflation: v })} step={0.005} />
          <Num label="Dividend yield" value={model.assumptions.dividendYield} onChange={(v) => setA({ dividendYield: v })} step={0.0025} />
          <Num label="MC mean return" value={model.assumptions.mcMeanReturn} onChange={(v) => setA({ mcMeanReturn: v })} step={0.0025} />
          <Num label="MC stdev" value={model.assumptions.mcStdev} onChange={(v) => setA({ mcStdev: v })} step={0.005} />
          <Num label="Social Security / yr (0=off)" value={model.assumptions.socialSecurityAnnual} onChange={(v) => setA({ socialSecurityAnnual: v })} step={5000} />
          <Num label="End age" value={model.assumptions.endAge} onChange={(v) => setA({ endAge: v })} step={1} />
        </div>
        <h3>ACA (2026: cliff is back)</h3>
        <label className="field">
          <span className="lbl"><span>Enhanced subsidies in effect (no cliff)</span>
            <input type="checkbox" checked={model.assumptions.tax.acaEnhancedSubsidies} onChange={(e) => setTax({ acaEnhancedSubsidies: e.target.checked })} />
          </span>
        </label>
        <p className="muted small">Off = the 2026 reality: above {usd(model.assumptions.tax.fpl4 * model.assumptions.tax.acaCliffPctFpl)} MAGI (400% FPL, family of 4) → $0 subsidy. Flip on if Congress restores enhanced PTCs.</p>
      </div>
    </div>
  );
}
