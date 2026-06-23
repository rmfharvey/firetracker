// Persistence: the model lives in localStorage so your edits survive reloads.
// Export/import lets you snapshot or version your numbers (e.g. commit a JSON
// file to git for history). Defaults are merged so new fields appear on upgrade.

import { defaultModel } from "../engine/defaults";
import type { ModelInput } from "../engine/types";

const KEY = "firetracker.model.v1";

/** Shallow-ish merge so newly added default fields appear for older saves. */
function mergeDefaults(saved: Partial<ModelInput>): ModelInput {
  return {
    ...defaultModel,
    ...saved,
    family: { ...defaultModel.family, ...saved.family },
    assumptions: {
      ...defaultModel.assumptions,
      ...saved.assumptions,
      tax: { ...defaultModel.assumptions.tax, ...saved.assumptions?.tax },
    },
    expenses: { ...defaultModel.expenses, ...saved.expenses },
    newHouse: { ...defaultModel.newHouse, ...saved.newHouse },
    rental: { ...defaultModel.rental, ...saved.rental },
    specter: { ...defaultModel.specter, ...saved.specter },
    summitry: { ...defaultModel.summitry, ...saved.summitry },
    sanMateo: { ...defaultModel.sanMateo, ...saved.sanMateo },
    truckeeCondo: { ...defaultModel.truckeeCondo, ...saved.truckeeCondo },
    scenario: { ...defaultModel.scenario, ...saved.scenario },
    accounts: saved.accounts && saved.accounts.length ? saved.accounts : defaultModel.accounts,
  };
}

export function loadModel(): ModelInput {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return defaultModel;
    return mergeDefaults(JSON.parse(raw));
  } catch {
    return defaultModel;
  }
}

export function saveModel(m: ModelInput): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(m));
  } catch {
    /* ignore quota errors */
  }
}

export function resetModel(): ModelInput {
  localStorage.removeItem(KEY);
  return defaultModel;
}

export function exportModel(m: ModelInput): void {
  const blob = new Blob([JSON.stringify(m, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `firetracker-${new Date().toISOString().slice(0, 10)}.json`;
  a.click();
  URL.revokeObjectURL(url);
}

export function importModel(file: File): Promise<ModelInput> {
  return file.text().then((t) => mergeDefaults(JSON.parse(t)));
}
