export const API_BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";
export async function getHealth() {
  return checked<{ status: string }>(await fetch(`${API_BASE}/healthz`));
}
export type Manifest = {
  symbol: string;
  rows: number;
  first_date: string;
  last_date: string;
  sha256: string;
  source: string;
  adjustment_basis: string;
};
export type RunResult = {
  evaluation?: string;
  development_metrics?: Record<string, Record<string, unknown>>;
  metrics: Record<string, unknown>;
  equity: { date: string; nav: number }[];
  decisions: {
    date: string;
    signal: string;
    score: number | null;
    reason: string;
    factors: Record<string, number | null>;
  }[];
  trades: {
    date: string;
    side: string;
    quantity: number;
    price: number;
    fee: number;
    reason: string;
  }[];
  ablation: Record<
    string,
    { net_profit: number; largest_drawdown_fraction: number }
  >;
  cost_sensitivity?: {
    cost_multiplier: number;
    net_profit: number;
    largest_drawdown_fraction: number;
  }[];
  lookback_sensitivity?: {
    lookback_multiplier: number;
    net_profit: number;
    largest_drawdown_fraction: number;
  }[];
  weight_sensitivity?: {
    scenario: string;
    net_profit: number;
    largest_drawdown_fraction: number;
  }[];
};
async function checked<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as {
      detail?: string;
    } | null;
    throw new Error(body?.detail ?? `Request failed (${response.status})`);
  }
  return (await response.json()) as T;
}
export async function importDataset(
  file: File,
  source: string,
  adjustment: string,
): Promise<{ dataset_id: string; manifest: Manifest }> {
  const body = new FormData();
  body.set("file", file);
  body.set("source", source);
  body.set("adjustment_basis", adjustment);
  body.set("require_two_years", "true");
  return checked(
    await fetch(`${API_BASE}/api/v1/datasets`, { method: "POST", body }),
  );
}
export async function runBacktest(
  datasetId: string,
  strategy: Record<string, number>,
) {
  return checked<{ run_id: string; status: string }>(
    await fetch(`${API_BASE}/api/v1/backtests`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dataset_id: datasetId, strategy }),
    }),
  );
}
export async function getRun(id: string) {
  return checked<{ status: string; result: RunResult | null; error?: string }>(
    await fetch(`${API_BASE}/api/v1/backtests/${id}`),
  );
}
export async function listRuns() {
  return checked<{
    runs: {
      id: string;
      status: string;
      created_at: string;
      error: string | null;
    }[];
  }>(await fetch(`${API_BASE}/api/v1/backtests?limit=50`));
}
export async function runFinalEvaluation(
  datasetId: string,
  strategy: Record<string, number>,
) {
  return checked<{ run_id: string; status: string }>(
    await fetch(`${API_BASE}/api/v1/final-evaluations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dataset_id: datasetId, strategy }),
    }),
  );
}
export async function getFinalStatus(datasetId: string) {
  return checked<{ status: string }>(
    await fetch(`${API_BASE}/api/v1/final-evaluations/${datasetId}`),
  );
}
export function exportUrl(id: string, kind: "json" | "csv" | "markdown") {
  return `${API_BASE}/api/v1/backtests/${id}/export/${kind}`;
}
