import { useEffect, useState, type FormEvent } from "react";
import { FlaskConical, RefreshCw } from "lucide-react";
import { apiClient } from "../api/client";
import type { BacktestRunResponse } from "../api/types";
import {
  CopyButton,
  EmptyState,
  ErrorState,
  Metadata,
  PageHeader,
  Panel,
  RawDetails,
  Status,
} from "../components/ui/Primitives";

export function Backtests() {
  const [domain, setDomain] = useState("geopolitics"),
    [days, setDays] = useState(7),
    [run, setRun] = useState<BacktestRunResponse | null>(null);
  const [runId, setRunId] = useState(""),
    [loading, setLoading] = useState(false),
    [error, setError] = useState<string | null>(null);
  const active = run && ["QUEUED", "RUNNING"].includes(run.status);

  useEffect(() => {
    if (!active || !run) return;
    let cancelled = false;
    const id = window.setTimeout(async () => {
      try {
        const next = await apiClient.getBacktest(run.run_id);
        if (!cancelled) setRun(next);
      } catch (e) {
        if (!cancelled)
          setError(e instanceof Error ? e.message : "Status check failed");
      }
    }, 2000);
    return () => {
      cancelled = true;
      window.clearTimeout(id);
    };
  }, [active, run]);

  async function start(e: FormEvent) {
    e.preventDefault();
    if (!domain.trim() || !Number.isInteger(days) || days < 1) {
      setError("Enter a domain and a positive integer window.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const result = await apiClient.startBacktest({
        domain: domain.trim(),
        window_days: days,
      });
      setRun(result);
      setRunId(result.run_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Backtest submission failed");
    } finally {
      setLoading(false);
    }
  }

  async function inspect(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      setRun(await apiClient.getBacktest(runId.trim()));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Run not found");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageHeader
        title="Backtests"
        description="Run walk-forward sequence evaluation and inspect run metrics."
      />
      <div className="two-column">
        <Panel title="Start backtest">
          <form onSubmit={start}>
            <div className="field-grid">
              <div>
                <label htmlFor="backtest-domain">Domain</label>
                <input
                  id="backtest-domain"
                  value={domain}
                  onChange={(e) => setDomain(e.target.value)}
                  disabled={loading}
                />
              </div>
              <div>
                <label htmlFor="backtest-window">Window (days)</label>
                <input
                  id="backtest-window"
                  type="number"
                  min="1"
                  value={days}
                  onChange={(e) => setDays(Number(e.target.value))}
                  disabled={loading}
                />
              </div>
            </div>
            <div className="form-action">
              <button
                className="button primary"
                disabled={loading || !!active}
              >
                <FlaskConical size={15} />
                {loading ? "Submitting…" : "Run Backtest"}
              </button>
            </div>
          </form>
        </Panel>
        <Panel title="Inspect existing run">
          <form onSubmit={inspect}>
            <label htmlFor="backtest-id">Run identifier</label>
            <input
              id="backtest-id"
              value={runId}
              onChange={(e) => setRunId(e.target.value)}
              placeholder="Paste a returned run ID"
            />
            <div className="form-action">
              <button
                className="button secondary"
                disabled={loading || !runId.trim()}
              >
                <RefreshCw size={15} />
                Fetch status
              </button>
            </div>
          </form>
        </Panel>
      </div>
      {error && <ErrorState message={error} />}
      <Panel title="Execution status">
        {run ? (
          <>
            <div className="section-intro">
              <Status value={run.status} />
              <CopyButton value={run.run_id} />
            </div>
            <Metadata
              data={{
                run_id: run.run_id,
                created_at: run.created_at,
                completed_at: run.completed_at,
              }}
            />
            {run.metrics && (
              <>
                <h3 className="subheading">Backtest metrics</h3>
                <Metadata data={run.metrics} />
              </>
            )}
            <RawDetails data={run} title="Full backtest response" />
          </>
        ) : (
          <EmptyState
            compact
            title="No backtest selected"
            description="Start a backtest or paste an existing run ID."
          />
        )}
      </Panel>
    </>
  );
}
