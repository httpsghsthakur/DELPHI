import importlib
from .model import CredNet

_LAZY_IMPORTS = {
    "CredibilityFeatureExtractor": (".features", "CredibilityFeatureExtractor"),
    "CredNetDataset": (".dataset", "CredNetDataset"),
    "create_source_disjoint_split": (".dataset", "create_source_disjoint_split"),
    "create_temporal_split": (".dataset", "create_temporal_split"),
    "CredibilityLoss": (".losses", "CredibilityLoss"),
    "PlattScaler": (".calibration", "PlattScaler"),
    "compute_metrics": (".metrics", "compute_metrics"),
    "expected_calibration_error": (".metrics", "expected_calibration_error"),
    "CredNetTrainer": (".trainer", "CredNetTrainer"),
    "CredNetInference": (".inference", "CredNetInference"),
    "CredibilityResult": (".inference", "CredibilityResult"),
}


def __getattr__(name: str):
    if name in _LAZY_IMPORTS:
        module_name, attr_name = _LAZY_IMPORTS[name]
        module = importlib.import_module(module_name, __name__)
        value = getattr(module, attr_name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "CredNet",
    "CredibilityFeatureExtractor",
    "CredNetDataset",
    "create_source_disjoint_split",
    "create_temporal_split",
    "CredibilityLoss",
    "PlattScaler",
    "compute_metrics",
    "expected_calibration_error",
    "CredNetTrainer",
    "CredNetInference",
    "CredibilityResult",
]
