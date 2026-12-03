from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from delphi.api.schemas.errors import TemporalLeakageError
from delphi.api.schemas.requests import AnalysisRequest
from delphi.api.dependencies import get_orchestrator
from delphi.api.services.persistence import get_db, ResearchRunRecord, ResearchDocumentRecord
from delphi.forecast.schemas import ForecastRequest
from delphi.research.schemas import ResearchReport
from datetime import datetime, timezone
import json

research_router = APIRouter()

@research_router.post("", response_model=ResearchReport)
def run_standalone_research(
    request: AnalysisRequest,
    req: Request,
    orchestrator = Depends(get_orchestrator),
    db: Session = Depends(get_db)
):
    """
    Run the Live Research Engine standalone without the full forecast pipeline.
    """
    pub_time = datetime.fromisoformat(request.publication_timestamp.replace("Z", "+00:00"))
    cutoff_time = datetime.fromisoformat(request.prediction_information_cutoff.replace("Z", "+00:00"))
    if pub_time > cutoff_time:
        raise TemporalLeakageError("Publication timestamp cannot be after prediction cutoff.")

    forecast_req = ForecastRequest(
        article_text=request.text,
        publication_timestamp=request.publication_timestamp,
        prediction_information_cutoff=request.prediction_information_cutoff,
        domain=request.domain,
        requested_forecast_horizon=f"{request.forecast_horizon} days",
        source_id=request.source_id,
        article_id=request.article_id,
        live_research=True,
    )
    current_event = orchestrator.event_extractor.extract(forecast_req)
    
    report = orchestrator.research_engine.run_research(
        current_event, 
        request.prediction_information_cutoff
    )
    
    # Save ResearchRun
    run_rec = ResearchRunRecord(
        run_id=report.run_id,
        started_at=datetime.now(timezone.utc).isoformat(),
        completed_at=datetime.now(timezone.utc).isoformat(),
        cutoff=request.prediction_information_cutoff,
        status=report.status,
        provider_metadata={"providers_used": report.providers_used}
    )
    db.add(run_rec)
    db.commit()
    
    return report
