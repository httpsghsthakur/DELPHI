import pytest
import os
import tempfile
from delphi.retrieval import HistoricalIndexBuilder, FaissHistoricalIndex, HistoricalEventDocument

def test_index_integrity():
    dim = 256
    builder = HistoricalIndexBuilder(dimension=dim)
    
    events = [
        HistoricalEventDocument(
            event_id="E1",
            event_date="2021-01-01",
            event_type="TRADE",
            event_embedding=[0.1] * dim
        ),
        HistoricalEventDocument(
            event_id="E2",
            event_date="2021-02-01",
            event_type="CONFLICT",
            event_embedding=[0.2] * dim
        )
    ]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        config = {"environment": "development"}
        manifest = builder.build(events, tmpdir, config)
        
        # Test saved files exist
        assert os.path.exists(os.path.join(tmpdir, "index.faiss"))
        assert os.path.exists(os.path.join(tmpdir, "metadata.parquet"))
        assert os.path.exists(os.path.join(tmpdir, "manifest.json"))
        
        # Reload and test integrity
        idx = FaissHistoricalIndex(dimension=dim)
        idx.load(tmpdir)
        
        assert idx.index.ntotal == 2
        assert len(idx.metadata) == 2
        
        # Mismatch vector dimensions should fail at search time or build time
        with pytest.raises(ValueError):
            idx.search([0.1] * 128)

        # Loading without embeddings should still allow search and preserve metadata
        idx_compact = FaissHistoricalIndex(dimension=dim)
        idx_compact.load(tmpdir, include_embeddings=False)
        assert idx_compact.index.ntotal == 2
        assert len(idx_compact.metadata) == 2
        results = idx_compact.search([0.1] * dim, top_k=2)
        assert len(results) == 2
        assert results[0][1].event_embedding == []
            
        del idx
        del idx_compact
        import gc
        gc.collect()
