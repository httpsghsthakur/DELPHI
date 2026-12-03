import { RefreshCw } from "lucide-react";
import { useAnalysisStore } from "../state/analysisStore";
import { apiClient } from "../api/client";
import {
  PageHeader,
  Panel,
  EmptyState,
  ErrorState,
  Loading,
  Metadata,
  Status,
} from "../components/ui/Primitives";

export function Operations() {
  const {
    systemStatus: health,
    models,
    healthError,
    modelsError,
    refreshSystem,
    checkingHealth,
  } = useAnalysisStore();

  return (
    <>
      <PageHeader
        title="System status"
        description="API connectivity, dependency readiness, and loaded model checkpoints."
        action={
          <button
            className="button secondary"
            onClick={() => void refreshSystem()}
            disabled={checkingHealth}
          >
            <RefreshCw size={15} className={checkingHealth ? "spin" : ""} />
            {checkingHealth ? "Checking…" : "Refresh"}
          </button>
        }
      />

      {healthError && (
        <ErrorState message={healthError} retry={() => void refreshSystem()} />
      )}
      {modelsError && (
        <ErrorState message={modelsError} retry={() => void refreshSystem()} />
      )}

      <div className="two-column">
        <Panel title="API connectivity">
          {health ? (
            <>
              <Status value={health.status} />
              <Metadata
                data={{
                  api_connection: apiClient.baseUrl,
                  api_version: health.api_version,
                  models_loaded: health.models_loaded,
                  execution_mode: health.execution_mode,
                  temporal_mode: health.temporal_mode,
                }}
              />
            </>
          ) : (
            <EmptyState
              compact
              title="API unavailable"
              description="No readiness response received."
            />
          )}
        </Panel>

        <Panel title="Dependency readiness">
          {health ? (
            <div className="dependency-list">
              {Object.entries(health.dependencies).map(([key, value]) => (
                <div key={key}>
                  <span>{key.replace(/_/g, " ")}</span>
                  <Status value={value} />
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              compact
              title="Readiness unknown"
              description="Dependency states are unavailable while disconnected."
            />
          )}
        </Panel>
      </div>

      <Panel title="Model registry">
        {checkingHealth && !models ? (
          <Loading />
        ) : models ? (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Artifact</th>
                  <th>Version</th>
                  <th>Status</th>
                  <th>Checkpoint timestamp</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(models)
                  .filter(([k]) => k.endsWith("_version"))
                  .map(([key, version]) => {
                    const name = key.replace("_version", "");
                    return (
                      <tr key={key}>
                        <td>{name}</td>
                        <td className="mono">
                          {String(version) || "Unavailable"}
                        </td>
                        <td>
                          <Status value={health?.dependencies[name]} />
                        </td>
                        <td className="mono">
                          {models.checkpoint_timestamps?.[name] || "—"}
                        </td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState
            compact
            title="Registry unavailable"
            description="Connect the API to inspect model versions."
          />
        )}
      </Panel>
    </>
  );
}
