import importlib
from .config import CausalSeqConfig
from .model import CausalSeq, EncoderLSTM, DecoderLSTM, BahdanauAttention

_LAZY_IMPORTS = {
    "CausalSeqDataset": (".dataset", "CausalSeqDataset"),
    "construct_sequences_with_temporal_guard": (".dataset", "construct_sequences_with_temporal_guard"),
    "create_causal_temporal_split": (".dataset", "create_causal_temporal_split"),
    "SequenceExample": (".dataset", "SequenceExample"),
    "CausalSeqLoss": (".losses", "CausalSeqLoss"),
    "compute_sequence_metrics": (".metrics", "compute_sequence_metrics"),
    "generate_greedy": (".generation", "generate_greedy"),
    "generate_beam_search": (".generation", "generate_beam_search"),
    "CausalSeqTrainer": (".trainer", "CausalSeqTrainer"),
    "CausalSeqBacktester": (".backtesting", "CausalSeqBacktester"),
    "FutureEventPrediction": (".schemas", "FutureEventPrediction"),
    "FutureEventSequence": (".schemas", "FutureEventSequence"),
    "ScenarioCandidate": (".schemas", "ScenarioCandidate"),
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
    "CausalSeqConfig",
    "CausalSeq",
    "EncoderLSTM",
    "DecoderLSTM",
    "BahdanauAttention",
    "CausalSeqDataset",
    "construct_sequences_with_temporal_guard",
    "create_causal_temporal_split",
    "SequenceExample",
    "CausalSeqLoss",
    "compute_sequence_metrics",
    "generate_greedy",
    "generate_beam_search",
    "CausalSeqTrainer",
    "CausalSeqBacktester",
    "FutureEventPrediction",
    "FutureEventSequence",
    "ScenarioCandidate",
]
