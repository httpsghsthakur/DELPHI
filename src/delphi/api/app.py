from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from delphi.api.config import settings
from delphi.api.routes.health import health_router, models_router
from delphi.api.routes.analysis import analysis_router
from delphi.api.routes.forecasts import forecasts_router
from delphi.api.routes.historical import historical_router
from delphi.api.routes.backtests import backtests_router
from delphi.api.routes.research import research_router
from delphi.api.routes.events import events_router
from delphi.api.routes.history import history_router
from delphi.api.middleware.request_id import RequestIDMiddleware
from delphi.api.middleware.error_handler import custom_exception_handler
from delphi.api.schemas.errors import TemporalLeakageError, CheckpointIncompatibleError

from contextlib import asynccontextmanager
from delphi.api.dependencies import warm_orchestrator_async
from delphi.api.services.persistence import init_db, create_tables

API_ROUTERS = (
    (health_router, "/health", ["health"]),
    (models_router, "/models", ["models"]),
    (analysis_router, "/analysis", ["analysis"]),
    (forecasts_router, "/forecasts", ["forecasts"]),
    (historical_router, "/historical", ["historical"]),
    (history_router, "/historical", ["historical"]),
    (events_router, "/events", ["events"]),
    (backtests_router, "/backtests", ["backtests"]),
    (research_router, "/research", ["research"]),
)

RESERVED_NON_SPA_PREFIXES = ("/api", "/docs", "/redoc", "/openapi.json", "/health")


def _mount_api_routers(app: FastAPI, prefix: str = "") -> None:
    """Mount all DELPHI API routers under the given path prefix."""
    for router, route_path, tags in API_ROUTERS:
        app.include_router(router, prefix=f"{prefix}{route_path}", tags=tags)


def _resolve_static_file(dist_dir: Path, request_path: str) -> Path | None:
    """Safely resolve a static asset path inside the built frontend directory."""
    if not dist_dir.is_dir():
        return None
    relative_path = request_path.lstrip("/")
    if not relative_path:
        return None
    try:
        dist_root = dist_dir.resolve()
        candidate = (dist_root / relative_path).resolve()
        candidate.relative_to(dist_root)
    except (ValueError, OSError):
        return None
    return candidate if candidate.is_file() else None


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db(settings.database_url)
    # For local sqlite dev, auto-create tables. 
    # Production should use proper migrations.
    if settings.database_url.startswith("sqlite"):
        create_tables()
    warm_orchestrator_async()
    yield

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description="DELPHI Forecast API - Machine-Readable Intelligence",
        lifespan=lifespan,
    )

    # Middlewares
    app.add_middleware(RequestIDMiddleware)
    
    @app.middleware("http")
    async def limit_payload_size(request: Request, call_next):
        if request.headers.get("content-length"):
            if int(request.headers.get("content-length")) > settings.max_payload_length:
                return JSONResponse(status_code=413, content={"detail": "Payload too large"})
        return await call_next(request)

    @app.middleware("http")
    async def serve_spa_navigation(request: Request, call_next):
        if request.method == "GET":
            dist_dir = Path(settings.frontend_dist_dir)
            static_file = _resolve_static_file(dist_dir, request.url.path)
            if static_file is not None:
                return FileResponse(static_file)

            accept_header = request.headers.get("accept", "")
            is_html_nav = "text/html" in accept_header
            is_reserved = any(
                request.url.path == p or request.url.path.startswith(f"{p}/")
                for p in RESERVED_NON_SPA_PREFIXES
            )
            index_file = dist_dir / "index.html"
            if is_html_nav and not is_reserved and index_file.is_file():
                return FileResponse(index_file)
        return await call_next(request)
        
    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
    allow_wildcard = "*" in origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if allow_wildcard else origins,
        allow_credentials=not allow_wildcard,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Error handlers
    app.add_exception_handler(TemporalLeakageError, custom_exception_handler)
    app.add_exception_handler(CheckpointIncompatibleError, custom_exception_handler)
    app.add_exception_handler(Exception, custom_exception_handler)

    # Routes (mounted at both root and /api for single-origin SPA + direct API callers)
    _mount_api_routers(app, prefix="")
    _mount_api_routers(app, prefix="/api")

    @app.get("/", include_in_schema=False)
    def root_index():
        index_file = Path(settings.frontend_dist_dir) / "index.html"
        if index_file.is_file():
            return FileResponse(index_file)
        return {
            "service": settings.app_name,
            "version": settings.version,
            "status": "ok",
            "docs": "/docs",
            "health": "/health/ready",
        }

    return app

app = create_app()
