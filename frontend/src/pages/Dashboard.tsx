import { useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Plus, RefreshCw, Search } from "lucide-react";
import { useAnalysisStore } from "../state/analysisStore";
import {
  Badge,
  ErrorState,
  PageHeader,
  Panel,
  Status,
} from "../components/ui/Primitives";

export function Dashboard() {
  const {
    history,
    persistedAnalyses,
    systemStatus,
    healthError,
    checkingHealth,
    refreshSystem,
    selectReport,
    loadAnalysisById,
  } = useAnalysisStore();
  const navigate = useNavigate();

  useEffect(() => {
    void refreshSystem();
  }, [refreshSystem]);

  const dependencies = Object.entries(systemStatus?.dependencies || {});

  const allAnalyses = [
    ...history.map((h, idx) => ({
      key: `session-${idx}`,
      id: h.report.current_event?.event_id || `session-${idx}`,
      title: h.request.text.slice(0, 95) + (h.request.text.length > 95 ? "…" : ""),
      domain: h.request.domain,
      timestamp: h.receivedAt,
      sessionEntry: h,
    })),
    ...persistedAnalyses.map((p) => ({
      key: `persisted-${p.id}`,
      id: p.id,
      title: p.topic.slice(0, 95) + (p.topic.length > 95 ? "…" : ""),
      domain: p.domain,
      timestamp: p.created_at || p.publication_timestamp,
      sessionEntry: null,
    })),
  ];

  return (
    <>
      <PageHeader
        title="Overview"
        description="Run forecasts, inspect recent analyses, and monitor engine readiness."
        action={
          <Link className="button primary" to="/analysis/new">
            <Plus size={16} />
            New Analysis
          </Link>
        }
      />

      <div className="overview-status">
        <div>
          <Status value={healthError ? "Disconnected" : systemStatus?.status || "Ready"} />
          <span className="status-caption">
            {systemStatus
              ? `${systemStatus.execution_mode} execution · ${systemStatus.temporal_mode} temporal mode`
              : "Connecting to DELPHI backend…"}
          </span>
        </div>
        <button
          className="button ghost small"
          onClick={() => void refreshSystem()}
          disabled={checkingHealth}
        >
          <RefreshCw size={13} className={checkingHealth ? "spin" : ""} />
          {checkingHealth ? "Checking…" : "Refresh"}
        </button>
      </div>

      {healthError && (
        <ErrorState message={healthError} retry={() => void refreshSystem()} />
      )}

      <div className="overview-grid">
        <div className="overview-primary">
          <Panel
            title="Recent analyses"
            aside={<Badge tone="primary">{allAnalyses.length} Recorded</Badge>}
            className="recent-panel"
          >
            {!allAnalyses.length ? (
              <div className="overview-empty">
                <span className="document-outline">
                  <Search size={28} strokeWidth={1.2} />
                </span>
                <h2>No analyses yet</h2>
                <p>
                  Submit an article or event description to generate forecasts,
                  evidence, and historical analogues.
                </p>
                <Link className="button primary" to="/analysis/new">
                  Create your first analysis
                  <ArrowRight size={16} />
                </Link>
              </div>
            ) : (
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Topic</th>
                      <th>Domain</th>
                      <th>Recorded</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {allAnalyses.slice(0, 10).map((item) => {
                      const openItem = async () => {
                        if (item.sessionEntry) {
                          selectReport(item.sessionEntry);
                        } else {
                          await loadAnalysisById(item.id);
                        }
                        navigate("/analysis/results");
                      };
                      return (
                        <tr key={item.key}>
                          <td>
                            <button className="row-link" onClick={openItem}>
                              {item.title}
                            </button>
                          </td>
                          <td>
                            <Badge>{item.domain}</Badge>
                          </td>
                          <td className="mono">
                            {item.timestamp
                              ? new Date(item.timestamp).toLocaleDateString()
                              : "Recent"}
                          </td>
                          <td>
                            <button
                              className="button secondary small"
                              onClick={openItem}
                            >
                              Open
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
        </div>

        <aside className="overview-secondary">
          <Panel
            title="Engine readiness"
            aside={
              <Link
                to="/status"
                className="icon-link"
                aria-label="View full system status"
              >
                <ArrowRight size={15} />
              </Link>
            }
          >
            {dependencies.length ? (
              <div className="dependency-list">
                {dependencies.map(([key, status]) => (
                  <div key={key}>
                    <span>{key.replace(/_/g, " ")}</span>
                    <Status value={status} />
                  </div>
                ))}
              </div>
            ) : (
              <div className="quiet-empty">Checking model readiness…</div>
            )}
          </Panel>
        </aside>
      </div>
    </>
  );
}
