import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { ExecutionNotice } from "../components/report/ExecutionNotice";
import { parseGraph } from "../utils/graph";
import { researchEvidence } from "../utils/evidence";
import { useAnalysisStore } from "../state/analysisStore";
import { InputPanel } from "../components/input/InputPanel";
import {
  PageHeader,
  Panel,
  Badge,
  EmptyState,
} from "../components/ui/Primitives";
import { CurrentEventCard } from "../components/event/CurrentEventCard";
import { CredibilityPanel } from "../components/event/CredibilityPanel";
import { HistoricalAnalogueView } from "../components/historical/HistoricalAnalogueView";
import { EvidencePanel } from "../components/evidence/EvidencePanel";
import { ResearchPanel } from "../components/research/ResearchPanel";
import { ScenarioDistribution } from "../charts/ScenarioDistribution";
import { IndicatorsPanel } from "../components/indicators/IndicatorsPanel";
import { ProvenancePanel } from "../components/provenance/ProvenancePanel";
import { CausalGraph } from "../components/report/CausalGraph";
import { IntelligenceReportView } from "../components/report/IntelligenceReportView";

export function NewAnalysis() {
  const navigate = useNavigate();
  return (
    <>
      <PageHeader
        title="New analysis"
        description="Describe an event, set a temporal cutoff, and generate scenario forecasts."
      />
      <InputPanel onComplete={() => navigate("/analysis/results")} />
    </>
  );
}

export function AnalysisResults() {
  const { report, history } = useAnalysisStore();
  const [tab, setTab] = useState("Summary");
  const entry = history.find((h) => h.report === report);

  if (!report)
    return (
      <>
        <PageHeader
          title="Analysis report"
          description="Forecast scenarios, evidence, and historical analogues."
        />
        <EmptyState
          title="No analysis selected"
          description="Run an analysis or select a past result from Overview."
          action={
            <Link className="button primary" to="/analysis/new">
              New Analysis
              <ArrowRight size={15} />
            </Link>
          }
        />
      </>
    );

  const tabList = [
    "Summary",
    "Briefing",
    "Research & Evidence",
    "Historical & Graph",
    "Indicators",
    "Provenance",
  ];

  return (
    <>
      <PageHeader
        title="Analysis report"
        description={`Cutoff: ${report.provenance.prediction_cutoff}`}
        action={
          <Link to="/" className="button secondary">
            <ArrowLeft size={15} />
            Overview
          </Link>
        }
      />
      <ExecutionNotice />
      <div className="report-meta">
        <span>
          Recorded{" "}
          <time className="mono">{entry?.receivedAt || "From history"}</time>
        </span>
        <span>
          Calibration <Badge tone="warning">{report.calibration_status}</Badge>
        </span>
      </div>
      <div className="tabs" role="tablist" aria-label="Report sections">
        {tabList.map((t) => (
          <button
            role="tab"
            tabIndex={tab === t ? 0 : -1}
            aria-selected={tab === t}
            onKeyDown={(e) => {
              let index = tabList.indexOf(t);
              if (e.key === "ArrowRight") index = (index + 1) % tabList.length;
              else if (e.key === "ArrowLeft")
                index = (index + tabList.length - 1) % tabList.length;
              else if (e.key === "Home") index = 0;
              else if (e.key === "End") index = tabList.length - 1;
              else return;
              e.preventDefault();
              setTab(tabList[index]);
              document
                .getElementById(`tab-${tabList[index].replace(/[^a-zA-Z0-9]/g, "-")}`)
                ?.focus();
            }}
            aria-controls="report-section"
            id={`tab-${t.replace(/[^a-zA-Z0-9]/g, "-")}`}
            key={t}
            onClick={() => setTab(t)}
            className={tab === t ? "active" : ""}
          >
            {t}
          </button>
        ))}
      </div>
      <div
        id="report-section"
        role="tabpanel"
        aria-labelledby={`tab-${tab.replace(/[^a-zA-Z0-9]/g, "-")}`}
      >
        {tab === "Summary" && (
          <>
            <div className="two-column">
              <Panel title="Current event">
                <CurrentEventCard event={report.current_event} />
              </Panel>
              <Panel title="Credibility assessment">
                <CredibilityPanel credibility={report.credibility_assessment} />
              </Panel>
            </div>
            <Panel title="Scenario forecasts">
              <ScenarioDistribution
                scenarios={report.scenarios}
                report={report}
              />
            </Panel>
          </>
        )}
        {tab === "Briefing" && (
          <IntelligenceReportView
            report={report.intelligence_report || report.live_research_report?.intelligence_report}
            dossier={report.live_research_report?.dossier}
            cutoff={report.provenance.prediction_cutoff}
            calibrationStatus={report.calibration_status}
          />
        )}
        {tab === "Research & Evidence" && (
          <>
            <Panel title="Live research">
              <ResearchPanel research={report.live_research_report} />
            </Panel>
            <Panel title="Supporting and conflicting evidence">
              <EvidencePanel
                evidence={[
                  ...report.evidence,
                  ...researchEvidence(report.live_research_report),
                ]}
              />
            </Panel>
          </>
        )}
        {tab === "Historical & Graph" && (
          <>
            <Panel title="Historical analogues">
              <HistoricalAnalogueView analogues={report.historical_analogues} />
            </Panel>
            <Panel title="Causal graph">
              <CausalGraph graph={parseGraph(report.current_event)} />
            </Panel>
          </>
        )}
        {tab === "Indicators" && (
          <Panel title="Indicators">
            <IndicatorsPanel indicators={report.indicators} />
          </Panel>
        )}
        {tab === "Provenance" && (
          <Panel title="Analysis provenance">
            <ProvenancePanel provenance={report.provenance} />
          </Panel>
        )}
      </div>
      {report.limitations.length > 0 && (
        <Panel title="Reported limitations">
          <ul className="limitations">
            {report.limitations.map((l, i) => (
              <li key={i}>{l}</li>
            ))}
          </ul>
        </Panel>
      )}
    </>
  );
}
