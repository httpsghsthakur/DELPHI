import os
import threading
from delphi.api.config import settings
from delphi.api.registry.model_registry import ModelRegistry
from delphi.forecast.orchestrator import ForecastOrchestrator
from delphi.forecast.config import ForecastConfig

# Singleton registry and orchestrator
_registry = None
_orchestrator = None
_registry_lock = threading.Lock()
_orchestrator_lock = threading.Lock()

def get_registry() -> ModelRegistry:
    global _registry
    if _registry is None:
        with _registry_lock:
            if _registry is None:
                _registry = ModelRegistry()
    return _registry

def get_orchestrator() -> ForecastOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        with _orchestrator_lock:
            if _orchestrator is None:
                cfg = ForecastConfig(
                    strict_temporal_mode=settings.strict_temporal_mode,
                    execution_mode=settings.execution_mode,
                    models_dir=settings.models_dir,
                    indexes_dir=settings.indexes_dir
                )
                _orchestrator = ForecastOrchestrator(cfg)
    return _orchestrator


def warm_orchestrator_async() -> None:
    """Preload models and FAISS index in a background thread after startup."""
    if os.getenv("DELPHI_PREWARM_MODELS", "true").lower() in ("0", "false", "no"):
        return

    def _warm():
        try:
            get_registry()
            get_orchestrator()
        except Exception:
            # Startup warmup is best-effort; request handlers surface explicit errors.
            pass

    threading.Thread(target=_warm, daemon=True, name="delphi-prewarm").start()
