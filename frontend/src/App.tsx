import { useEffect, useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  ArrowDownToLine,
  ArrowUpRight,
  ChartNoAxesCombined,
  CircleAlert,
  Clock3,
  Database,
  FileUp,
  FlaskConical,
  Moon,
  ShieldCheck,
  Sun,
} from "lucide-react";
import { EquityChart } from "./components/EquityChart";
import {
  exportUrl,
  getFinalStatus,
  getHealth,
  getRun,
  importDataset,
  listRuns,
  runBacktest,
  runFinalEvaluation,
  type Manifest,
  type RunResult,
} from "./lib/api";

const factors = [
  ["Trend", "Short versus long moving-average spread, normalized by close."],
  ["Momentum", "Trailing close return captures recent price strength."],
  ["Volatility", "Trailing realized variation penalizes unstable movement."],
  [
    "Volume confirmation",
    "Relative participation signed by recent price direction.",
  ],
  [
    "Directional efficiency",
    "Net move divided by absolute path length, with flat paths set to zero.",
  ],
] as const;
const defaults: Record<string, number> = {
  short_window: 20,
  long_window: 50,
  momentum_window: 20,
  volatility_window: 20,
  volume_window: 20,
  efficiency_window: 20,
  entry_threshold: 0.12,
  exit_threshold: -0.08,
  risk_fraction: 0.01,
  stop_fraction: 0.05,
  daily_target_fraction: 0.01,
  max_drawdown_fraction: 0.2,
  commission_rate: 0.001,
  slippage_rate: 0.001,
};
const money = (v: unknown) =>
  typeof v === "number"
    ? `₹${v.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`
    : "—";
function readStoredTheme(): boolean {
  try {
    return window.localStorage.getItem("factorforge-theme") === "dark";
  } catch {
    return false;
  }
}
export default function App() {
  const healthQuery = useQuery({
    queryKey: ["api-health"],
    queryFn: getHealth,
    retry: false,
    refetchInterval: 15000,
  });
  const queryClient = useQueryClient();
  const runsQuery = useQuery({
    queryKey: ["backtest-runs"],
    queryFn: listRuns,
    retry: false,
  });
  const [darkMode, setDarkMode] = useState(readStoredTheme);
  useEffect(() => {
    document.documentElement.dataset.theme = darkMode ? "dark" : "light";
    try {
      window.localStorage.setItem(
        "factorforge-theme",
        darkMode ? "dark" : "light",
      );
    } catch {
      // The selected theme still works for this session when storage is unavailable.
    }
  }, [darkMode]);
  const [file, setFile] = useState<File | null>(null);
  const [source, setSource] = useState("");
  const [adjustment, setAdjustment] = useState("");
  const [manifest, setManifest] = useState<Manifest | null>(null);
  const [datasetId, setDatasetId] = useState("");
  const [result, setResult] = useState<RunResult | null>(null);
  const [finalStatus, setFinalStatus] = useState("not_started");
  const [runId, setRunId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [params, setParams] = useState(defaults);
  const [selectedDecision, setSelectedDecision] = useState<number | null>(null);
  const [decisionFilter, setDecisionFilter] = useState("ALL");
  const [decisionQuery, setDecisionQuery] = useState("");
  const [decisionLimit, setDecisionLimit] = useState(20);
  const visibleDecisions = useMemo(() => {
    const query = decisionQuery.trim().toLocaleLowerCase();
    return (result?.decisions ?? [])
      .slice(-100)
      .reverse()
      .filter(
        (decision) =>
          decisionFilter === "ALL" || decision.signal === decisionFilter,
      )
      .filter(
        (decision) =>
          !query ||
          `${decision.date} ${decision.signal} ${decision.reason}`
            .toLocaleLowerCase()
            .includes(query),
      );
  }, [decisionFilter, decisionQuery, result]);
  async function validate() {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const data = await importDataset(file, source, adjustment);
      setManifest(data.manifest);
      setDatasetId(data.dataset_id);
      setResult(null);
      const status = await getFinalStatus(data.dataset_id);
      setFinalStatus(status.status);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Import failed");
    } finally {
      setBusy(false);
    }
  }
  async function simulate(final = false) {
    if (!datasetId) return;
    if (
      final &&
      !window.confirm(
        "This evaluates the untouched final 20% once for this exact dataset. The attempt cannot be repeated. Continue with the current frozen settings?",
      )
    )
      return;
    setBusy(true);
    setError("");
    try {
      const started = final
        ? await runFinalEvaluation(datasetId, params)
        : await runBacktest(datasetId, params);
      setRunId(started.run_id);
      const done = await getRun(started.run_id);
      if (done.status !== "completed" || !done.result)
        throw new Error(done.error ?? "Run did not complete");
      setResult(done.result);
      void queryClient.invalidateQueries({ queryKey: ["backtest-runs"] });
      if (final) setFinalStatus("completed");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Simulation failed");
    } finally {
      setBusy(false);
    }
  }
  async function openRun(id: string) {
    setBusy(true);
    setError("");
    try {
      const previous = await getRun(id);
      if (!previous.result)
        throw new Error(previous.error ?? "This run has no completed report");
      setRunId(id);
      setResult(previous.result);
      setSelectedDecision(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load run");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#home">
          <span className="brand-mark">
            <ChartNoAxesCombined size={20} />
          </span>
          <span>
            factorforge<small>RESEARCH STUDIO</small>
          </span>
        </a>
        <nav aria-label="Main navigation">
          <a className="active" href="#overview">
            <Activity size={17} /> Overview
          </a>
          <a href="#dataset">
            <Database size={17} /> Data workspace
          </a>
          <a href="#strategy">
            <FlaskConical size={17} /> Strategy lab
          </a>
          <a href="#results">
            <ArrowUpRight size={17} /> Results
          </a>
          <a href="#history">
            <Clock3 size={17} /> Run history
          </a>
        </nav>
        <div className="sidebar-note">
          <ShieldCheck size={17} />
          <div>
            <strong>Historical only</strong>
            <p>No live data or order execution</p>
          </div>
        </div>
        <div className="side-footer">LOCAL RESEARCH BUILD · 0.1</div>
      </aside>
      <main id="home">
        <header className="topbar">
          <div>
            <p className="eyebrow">QUANTITATIVE RESEARCH / INDIA EQUITIES</p>
            <h1>Five-factor decision system</h1>
          </div>
          <div className="topbar-actions">
            <button
              className="theme-toggle"
              onClick={() => setDarkMode((v) => !v)}
              aria-label={
                darkMode ? "Switch to light theme" : "Switch to dark theme"
              }
            >
              {darkMode ? <Sun size={16} /> : <Moon size={16} />}
            </button>
            <div className="status-pill">
              <span className={healthQuery.isSuccess ? "" : "offline"} />
              {healthQuery.isSuccess ? "local simulation" : "API unavailable"}
            </div>
          </div>
        </header>
        <div className="banner">
          <CircleAlert size={18} />
          <p>
            <strong>Research disclaimer</strong> Simulated historical results
            are not investment advice or a guarantee of future outcomes. No
            broker connectivity is available.
          </p>
        </div>
        <section className="section" id="overview">
          <div className="section-heading">
            <div>
              <p className="eyebrow">YOUR WORKSPACE</p>
              <h2>Research overview</h2>
            </div>
            <span className="tag">
              {result ? "RUN COMPLETE" : "READY FOR DATA"}
            </span>
          </div>
          <div className="overview-grid">
            <article className="stat-card">
              <span>DATASET</span>
              <strong>{manifest?.symbol ?? "—"}</strong>
              <small>
                {manifest
                  ? `${manifest.rows.toLocaleString()} daily bars`
                  : "Import a documented CSV"}
              </small>
            </article>
            <article className="stat-card">
              <span>LAST RUN</span>
              <strong>{runId ? runId.slice(0, 8) : "—"}</strong>
              <small>
                {result
                  ? "Deterministic paper simulation"
                  : "No run in this session"}
              </small>
            </article>
            <article className="stat-card">
              <span>NET SIMULATED P&L</span>
              <strong
                className={
                  Number(result?.metrics.net_profit ?? 0) >= 0
                    ? "positive"
                    : "negative"
                }
              >
                {result ? money(result.metrics.net_profit) : "—"}
              </strong>
              <small>
                {result
                  ? `${(Number(result.metrics.net_return_fraction ?? 0) * 100).toFixed(2)}% net return`
                  : "Computed from imported bars"}
              </small>
            </article>
            <article className="stat-card">
              <span>LARGEST DRAWDOWN</span>
              <strong>
                {result
                  ? `${(Number(result.metrics.largest_drawdown_fraction) * 100).toFixed(2)}%`
                  : "—"}
              </strong>
              <small>Peak-to-trough on simulated NAV</small>
            </article>
          </div>
        </section>
        <section className="section" id="dataset">
          <div className="section-heading">
            <div>
              <p className="eyebrow">01 / MARKET DATA</p>
              <h2>Bring your historical bars</h2>
            </div>
            <Database size={20} />
          </div>
          <div className="panel data-panel">
            <div className="dropzone">
              <FileUp size={25} />
              <label htmlFor="csv-file">Choose a daily OHLCV CSV</label>
              <input
                id="csv-file"
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => setFile(e.currentTarget.files?.[0] ?? null)}
              />
              <small>
                {file
                  ? file.name
                  : "symbol, date, open, high, low, close, volume · 2+ years"}
              </small>
            </div>
            <div className="form-fields">
              <label>
                Data source description
                <input
                  value={source}
                  onChange={(e) => setSource(e.target.value)}
                  placeholder="Provider or local source"
                />
              </label>
              <label>
                Adjustment basis
                <input
                  value={adjustment}
                  onChange={(e) => setAdjustment(e.target.value)}
                  placeholder="Adjusted close / split-adjusted OHLC"
                />
              </label>
              <button
                className="button secondary"
                disabled={!file || !source || !adjustment || busy}
                onClick={validate}
              >
                {busy ? "Validating…" : "Validate dataset"}
              </button>
            </div>
          </div>
          {manifest && (
            <div className="manifest">
              <span>
                <strong>{manifest.symbol}</strong> · {manifest.first_date} →{" "}
                {manifest.last_date}
              </span>
              <span>
                {manifest.rows.toLocaleString()} bars · SHA-256{" "}
                {manifest.sha256.slice(0, 14)}…
              </span>
              <span className="synthetic-label">Source: {manifest.source}</span>
            </div>
          )}
        </section>
        <section className="section" id="strategy">
          <div className="section-heading">
            <div>
              <p className="eyebrow">02 / STRATEGY DESIGN</p>
              <h2>Five transparent hypotheses</h2>
            </div>
            <span className="tag">FIXED EQUAL WEIGHTS</span>
          </div>
          <div className="factor-grid">
            {factors.map(([name, detail], i) => (
              <article className="factor-card" key={name}>
                <span className="factor-index">0{i + 1}</span>
                <h3>{name}</h3>
                <p>{detail}</p>
              </article>
            ))}
          </div>
          <div className="panel config-panel">
            <div>
              <h3>Backtest configuration</h3>
              <p>
                Adjust the entry threshold, risk budget, stop and transaction
                costs. Compare changes on development periods.
              </p>
            </div>
            <div className="config-grid">
              {[
                ["entry_threshold", "Entry score"],
                ["exit_threshold", "Exit score"],
                ["risk_fraction", "Risk budget"],
                ["stop_fraction", "Stop distance"],
                ["daily_target_fraction", "Daily target"],
                ["commission_rate", "Commission"],
                ["slippage_rate", "Slippage"],
              ].map(([key, label]) => (
                <label key={key}>
                  {label}
                  <input
                    type="number"
                    step="0.005"
                    value={params[key]}
                    onChange={(e) =>
                      setParams((p) => ({
                        ...p,
                        [key]: Number(e.target.value),
                      }))
                    }
                  />
                </label>
              ))}
            </div>
            <div className="run-actions">
              <button
                className="button primary"
                disabled={!datasetId || busy}
                onClick={() => simulate()}
              >
                {busy ? "Running simulation…" : "Run development simulation"}
              </button>
              <button
                className="button final-button"
                disabled={!datasetId || busy || finalStatus !== "not_started"}
                onClick={() => simulate(true)}
              >
                {finalStatus === "not_started"
                  ? "Run final holdout once"
                  : `Final holdout ${finalStatus}`}
              </button>
            </div>
            <p className="final-note">
              Development runs stop before the final 20%. The final evaluation
              is a one-time action recorded against this dataset.
            </p>
          </div>
        </section>
        {error && (
          <div className="error" role="alert">
            <CircleAlert size={18} />
            <span>{error}</span>
          </div>
        )}
        {result && (
          <section className="section" id="results">
            <div className="section-heading">
              <div>
                <p className="eyebrow">03 / SIMULATION OUTPUT</p>
                <h2>Run results & explanations</h2>
              </div>
              <span className="tag">{result.equity.length} OBSERVATIONS</span>
            </div>
            <div className="result-mode">
              {result.evaluation ?? "Development simulation"} · this result
              describes only the dates shown in its equity curve.
            </div>
            {result.development_metrics && (
              <div className="panel split-summary">
                <h3>Chronological development periods</h3>
                <div className="split-grid">
                  {Object.entries(result.development_metrics).map(
                    ([name, metrics]) => (
                      <div key={name}>
                        <span>{name}</span>
                        <strong>{money(metrics.net_profit)}</strong>
                        <small>
                          {Number(metrics.closed_trades ?? 0)} closed trades ·{" "}
                          {(
                            Number(metrics.largest_drawdown_fraction ?? 0) * 100
                          ).toFixed(2)}
                          % drawdown
                        </small>
                      </div>
                    ),
                  )}
                </div>
              </div>
            )}
            <div className="results-grid">
              <article className="panel chart-panel">
                <div className="panel-title">
                  <div>
                    <h3>Portfolio value</h3>
                    <small>Daily close valuation · nominal rupees</small>
                  </div>
                  <a
                    className="download"
                    href={exportUrl(runId, "csv")}
                    download
                  >
                    <ArrowDownToLine size={15} /> CSV
                  </a>
                </div>
                <EquityChart points={result.equity} />
              </article>
              <article className="panel risk-panel">
                <h3>Risk & activity</h3>
                <dl>
                  <div>
                    <dt>Closed trades</dt>
                    <dd>{String(result.metrics.closed_trades ?? 0)}</dd>
                  </div>
                  <div>
                    <dt>Win rate</dt>
                    <dd>
                      {result.metrics.win_rate === null
                        ? "No closed trades"
                        : `${(Number(result.metrics.win_rate) * 100).toFixed(1)}%`}
                    </dd>
                  </div>
                  <div>
                    <dt>Commission / slippage</dt>
                    <dd>
                      {money(result.metrics.total_fees)} /{" "}
                      {money(result.metrics.total_slippage)}
                    </dd>
                  </div>
                  <div>
                    <dt>Buy & hold comparison</dt>
                    <dd>
                      {money(result.metrics.buy_and_hold_profit_pre_cost)}
                    </dd>
                  </div>
                  <div>
                    <dt>Daily target successes</dt>
                    <dd>
                      {String(
                        result.metrics.daily_target_success_sessions ?? 0,
                      )}
                    </dd>
                  </div>
                </dl>
              </article>
            </div>
            <div className="panel table-panel">
              <div className="panel-title">
                <div>
                  <h3>Decision ledger</h3>
                  <small>
                    Signals use data through close and execute at the next
                    observed open
                  </small>
                </div>
                <a
                  className="download"
                  href={exportUrl(runId, "json")}
                  download
                >
                  <ArrowDownToLine size={15} /> JSON
                </a>
                <a
                  className="download"
                  href={exportUrl(runId, "markdown")}
                  download
                >
                  <ArrowDownToLine size={15} /> Report
                </a>
              </div>
              <div className="ledger-controls">
                <label>
                  <span>Signal</span>
                  <select
                    aria-label="Filter decisions by signal"
                    value={decisionFilter}
                    onChange={(event) => {
                      setDecisionFilter(event.target.value);
                      setSelectedDecision(null);
                      setDecisionLimit(20);
                    }}
                  >
                    <option value="ALL">All signals</option>
                    <option value="BUY">BUY</option>
                    <option value="SELL">SELL</option>
                    <option value="STAY OUT">STAY OUT</option>
                  </select>
                </label>
                <label className="ledger-search">
                  <span>Search date or reason</span>
                  <input
                    aria-label="Search decisions"
                    placeholder="e.g. 2025-04 or risk stop"
                    value={decisionQuery}
                    onChange={(event) => {
                      setDecisionQuery(event.target.value);
                      setSelectedDecision(null);
                      setDecisionLimit(20);
                    }}
                  />
                </label>
                <small>{visibleDecisions.length} matching decisions</small>
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Signal</th>
                      <th>Score</th>
                      <th>Explanation</th>
                      <th>Inspect</th>
                    </tr>
                  </thead>
                  <tbody>
                    {visibleDecisions.slice(0, decisionLimit).map((d, i) => (
                      <tr key={`${d.date}-${i}`}>
                        <td>{d.date}</td>
                        <td>
                          <span
                            className={`signal ${d.signal === "BUY" ? "buy" : d.signal === "SELL" ? "sell" : "stay"}`}
                          >
                            {d.signal}
                          </span>
                        </td>
                        <td>
                          {d.score === null ? "warming up" : d.score.toFixed(3)}
                        </td>
                        <td>{d.reason}</td>
                        <td>
                          <button
                            className="text-button"
                            onClick={() =>
                              setSelectedDecision(
                                selectedDecision === i ? null : i,
                              )
                            }
                            aria-label={`Show factor values for ${d.date}`}
                          >
                            {selectedDecision === i ? "Hide" : "Factors"}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {visibleDecisions.length > decisionLimit && (
                <button
                  className="text-button older-decisions"
                  onClick={() => setDecisionLimit((limit) => limit + 20)}
                >
                  Show 20 older decisions
                </button>
              )}
            </div>
            {selectedDecision !== null && (
              <div className="panel explanation">
                <h3>Factor contributions</h3>
                {Object.entries(
                  visibleDecisions[selectedDecision]?.factors ?? {},
                ).map(([key, value]) => (
                  <span key={key}>
                    {key.replaceAll("_", " ")}{" "}
                    <strong>
                      {value === null ? "warming up" : value.toFixed(3)}
                    </strong>
                  </span>
                ))}
              </div>
            )}
            <div className="panel ablation">
              <h3>Leave-one-factor-out results</h3>
              <p>
                Equal remaining weights are renormalized. These are exploratory
                comparisons, not proof of predictive value.
              </p>
              <div className="ablation-grid">
                {Object.entries(result.ablation).map(([name, metrics]) => (
                  <div key={name}>
                    <span>{name.replaceAll("_", " ")}</span>
                    <strong>{money(metrics.net_profit)}</strong>
                    <small>
                      {(metrics.largest_drawdown_fraction * 100).toFixed(1)}%
                      drawdown
                    </small>
                  </div>
                ))}
              </div>
              {Boolean(result.cost_sensitivity?.length) && (
                <>
                  <h3 className="sensitivity-title">
                    Transaction cost sensitivity
                  </h3>
                  <p>
                    Same frozen strategy with commission and slippage scaled
                    together. Used for development analysis only.
                  </p>
                  <div className="ablation-grid">
                    {result.cost_sensitivity?.map((s) => (
                      <div key={s.cost_multiplier}>
                        <span>{s.cost_multiplier}× configured costs</span>
                        <strong>{money(s.net_profit)}</strong>
                        <small>
                          {(s.largest_drawdown_fraction * 100).toFixed(1)}%
                          drawdown
                        </small>
                      </div>
                    ))}
                  </div>
                </>
              )}
              {Boolean(result.lookback_sensitivity?.length) && (
                <>
                  <h3 className="sensitivity-title">Lookback sensitivity</h3>
                  <p>
                    All factor windows scaled together on development data.
                    Results are descriptive and do not select a setting.
                  </p>
                  <div className="ablation-grid">
                    {result.lookback_sensitivity?.map((s) => (
                      <div key={s.lookback_multiplier}>
                        <span>{s.lookback_multiplier}× windows</span>
                        <strong>{money(s.net_profit)}</strong>
                        <small>
                          {(s.largest_drawdown_fraction * 100).toFixed(1)}%
                          drawdown
                        </small>
                      </div>
                    ))}
                  </div>
                </>
              )}
              {Boolean(result.weight_sensitivity?.length) && (
                <>
                  <h3 className="sensitivity-title">
                    Fixed weight sensitivity
                  </h3>
                  <p>
                    Equal weights remain the baseline. Two prespecified tilts
                    show how different hypotheses change results.
                  </p>
                  <div className="ablation-grid">
                    {result.weight_sensitivity?.map((s) => (
                      <div key={s.scenario}>
                        <span>{s.scenario.replaceAll("_", " ")}</span>
                        <strong>{money(s.net_profit)}</strong>
                        <small>
                          {(s.largest_drawdown_fraction * 100).toFixed(1)}%
                          drawdown
                        </small>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          </section>
        )}
        <section className="section" id="history">
          <div className="section-heading">
            <div>
              <p className="eyebrow">LOCAL SQLITE RUN REGISTRY</p>
              <h2>Run history & reports</h2>
            </div>
            <span className="tag">PERSISTED LOCALLY</span>
          </div>
          <div className="panel table-panel">
            {runsQuery.isPending ? (
              <p className="muted">Loading saved runs…</p>
            ) : runsQuery.isError ? (
              <p className="muted">
                Run history is unavailable while the API is offline.
              </p>
            ) : runsQuery.data?.runs.length ? (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Run</th>
                      <th>Created (UTC)</th>
                      <th>Status</th>
                      <th>Report</th>
                    </tr>
                  </thead>
                  <tbody>
                    {runsQuery.data.runs.map((run) => (
                      <tr key={run.id}>
                        <td>{run.id.slice(0, 12)}</td>
                        <td>{run.created_at}</td>
                        <td>{run.status}</td>
                        <td>
                          <button
                            className="text-button"
                            disabled={busy || run.status !== "completed"}
                            onClick={() => void openRun(run.id)}
                          >
                            Open result
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="muted">
                No saved runs yet. A development or final evaluation will appear
                here.
              </p>
            )}
          </div>
        </section>
        <footer>
          <span>FACTORFORGE · HISTORICAL RESEARCH ONLY</span>
          <span>
            Data source, selection bias and adjustment are researcher
            responsibilities.
          </span>
        </footer>
      </main>
    </div>
  );
}
