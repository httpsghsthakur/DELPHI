import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "DELPHI Forecast API"
    version: str = "1.0.0"
    debug: bool = False
    
    # Temporal mode
    strict_temporal_mode: bool = True
    execution_mode: str = os.getenv("DELPHI_EXECUTION_MODE", "REAL")
    models_dir: str = os.getenv("DELPHI_MODELS_DIR", "models")
    indexes_dir: str = os.getenv("DELPHI_INDEXES_DIR", "indexes")
    
    # CORS
    cors_origins: str = os.getenv(
        "DELPHI_CORS_ORIGINS",
        os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"),
    )
    
    # Payload
    max_payload_length: int = 50000
    
    # Paths
    database_url: str = os.getenv("DELPHI_DB_URL", os.getenv("DATABASE_URL", "sqlite:///delphi.db"))
    model_registry_path: str = os.getenv("DELPHI_REGISTRY_PATH", "models/registry")
    frontend_dist_dir: str = os.getenv("DELPHI_FRONTEND_DIST_DIR", "frontend/dist")
    
    model_config = {"env_prefix": "DELPHI_", "protected_namespaces": ()}

settings = Settings()
