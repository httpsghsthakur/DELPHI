# DELPHI — Complete Viva & Code Demonstration Guide

This guide documents **every framework, entry point, execution flow, dataset pipeline, neural model, live web search module, and anticipated viva Q&A** in the DELPHI repository, grounded directly in the codebase.

---

## 1. Project Overview & Architectural Laws

**DELPHI** is an explainable, temporally isolated **Predictive Event Intelligence Engine** that forecasts future event trajectories from news/event descriptions without using any external LLM APIs or pretrained foundation weights (no GPT, BERT, Llama, or Mistral).

Its design is strictly governed by [`AGENTS.md`](AGENTS.md):
1. **Zero external LLM APIs & zero pretrained weights**: All 4 neural models (`EventEmbed`, `EventNet`, `CredNet`, `CausalSeq`) are custom-built and trained in PyTorch on real GDELT event corpora (**3,935,725 total parameters**).
2. **Strict Temporal Isolation ($T_{\text{cutoff}}$)**: No training checkpoint, historical analogue, or live research article with a timestamp newer than `prediction_information_cutoff` is permitted during inference or backtesting.
3. **Explainable & Backtestable**: Every forecast outputs structured extracted events, credibility scores, FAISS historical analogues, multi-branch causal trajectories, watchable indicators, provenance metadata, and a grounded multi-section briefing.

---

## 2. Frameworks, Libraries & Tools Used

### 2.1 Backend & API (`requirements.txt`, `pyproject.toml`)
| Category | Library / Framework | Purpose in DELPHI |
| :--- | :--- | :--- |
| **Language** | Python 3.12 (`3.12.8` in `.python-version` / `render.yaml`) | Core backend runtime |
| **Web Framework** | **FastAPI** | REST API routing, Pydantic validation, OpenAPI (`/docs`), dependency injection, lifespan hooks |
| **ASGI Server** | **Uvicorn** | Serves `delphi.api.app:app` in development and on Render (`--host 0.0.0.0 --port $PORT`) |
| **Validation & Config** | **Pydantic v2** & **pydantic-settings** | Request/response schemas (`schemas/`), `Settings` env loading (`DELPHI_*` + `DATABASE_URL`/`CORS_ORIGINS` fallbacks) |
| **ORM & Database** | **SQLAlchemy** & **Alembic** (+ `psycopg2-binary`) | Persists `AnalysisRun`, `ForecastRecord`, `ScenarioRecord`, `EvidenceRecord`, `BacktestRun`, `ResearchRunRecord`, `ResearchDocumentRecord` in SQLite (`sqlite:///delphi.db`) or PostgreSQL |
| **Deep Learning** | **PyTorch (`torch`)** | Custom neural network architectures, training loops, checkpoint saving/loading (`model.pt`), CPU inference |
| **Vector Search** | **FAISS (`faiss-cpu`)** | Exact inner-product / L2 similarity search over 256-D event embeddings (`indexes/index.faiss`) |
| **Dataframes & Parquet** | **Polars**, **PyArrow**, **Pandas**, **DuckDB** | `Polars` reads Parquet metadata at runtime with low RAM; `PyArrow`/`Pandas` used in dataset/index build pipelines |
| **Numerics & Calibration** | **NumPy**, **Scikit-Learn** | Vector normalization (`numpy`) and calibration/evaluation metrics (`sklearn` lazy-loaded only for training/eval) |
| **Experiment Tracking** | **MLflow** | Experiment and metric logging during model training/evaluation runs |
| **Graph & Config** | **NetworkX**, **PyYAML** | Causal graph/DAG structures and YAML configuration support |
| **Live Web Search / HTTP** | **Requests** + stdlib `concurrent.futures.ThreadPoolExecutor` | Multi-provider web search (`Wikipedia`, `DuckDuckGo`, `GDELT`, `SerpAPI`) and concurrent HTML fetching with thread-local `requests.Session` |

### 2.2 Frontend (`frontend/package.json`)
| Category | Library / Framework | Purpose in DELPHI |
| :--- | :--- | :--- |
| **UI Library** | **React 18** + **TypeScript 5** | Type-safe Single Page Application (SPA) |
| **Build Tool** | **Vite 5** (`@vitejs/plugin-react`) | Dev server with `/api` proxy to `:8000` and production bundler (`frontend/dist/`) |
| **Routing** | **React Router DOM v7** | Client-side routes (`/`, `/analysis/new`, `/analysis/results`, `/research`, `/historical`, `/backtests`, `/status`) |
| **State Management** | **Zustand v5** | Global workspace store (`frontend/src/state/analysisStore.ts`) |
| **Visualization** | **D3.js v7** (`d3`) | Interactive force-directed/SVG causal graph (`CausalGraph.tsx`) & scenario probability distribution charts (`ScenarioDistribution.tsx`) |
| **Styling & Icons** | **Tailwind CSS 3**, **PostCSS**, **Lucide React** | Dark analytical workspace theme and crisp iconography |

### 2.3 Testing & Deployment
- **Backend Tests**: **Pytest** (`tests/api/`, `tests/model/`, `tests/retrieval/`, `tests/research/`, etc.)
- **Frontend Tests**: **Vitest** + **React Testing Library** + **jsdom** (`frontend/src/tests/`)
- **Containers / Cloud**: **Docker Compose** (`docker-compose.yml` with `postgres:15-alpine`, Python backend, Nginx frontend) and **Render Blueprint** (`render.yaml` single-service Python + CPU PyTorch serving built SPA + API)

---

## 3. Where the Program Starts & End-to-End Execution Flow

### 3.1 Backend Startup (`uvicorn delphi.api.app:app`)
1. **Entry Module**:
   - [`src/delphi/api/main.py`](src/delphi/api/main.py) re-exports `app` and `create_app` from [`src/delphi/api/app.py`](src/delphi/api/app.py).
   - At module import time, `app = create_app()` executes in `src/delphi/api/app.py`.
2. **Configuration Loading**:
   - [`src/delphi/api/config.py`](src/delphi/api/config.py) instantiates `settings = Settings()`, reading environment variables (`DELPHI_EXECUTION_MODE`, `DELPHI_STRICT_TEMPORAL_MODE`, `DELPHI_DB_URL` / `DATABASE_URL`, `DELPHI_CORS_ORIGINS` / `CORS_ORIGINS`, `DELPHI_MODELS_DIR`, `DELPHI_INDEXES_DIR`, `DELPHI_FRONTEND_DIST_DIR`).
3. **Middlewares & Routing Registration** (`create_app()` in `src/delphi/api/app.py`):
   - `RequestIDMiddleware` (`src/delphi/api/middleware/request_id.py`) attaches a unique `X-Request-ID` UUID to every request/response.
   - `limit_payload_size` rejects requests exceeding `settings.max_payload_length` (`50000` bytes) with HTTP `413`.
   - `serve_spa_navigation` serves built static assets from `frontend/dist` and returns `frontend/dist/index.html` for browser HTML page loads/refreshes.
   - `CORSMiddleware` configures allowed origins (properly supporting wildcard `*` when configured).
   - `_mount_api_routers()` mounts all 9 FastAPI routers (`/health`, `/models`, `/analysis`, `/forecasts`, `/historical`, `/events`, `/backtests`, `/research`) under **both** root paths (`/health/...`) and `/api` prefixes (`/api/health/...`).
   - `@app.get("/")` serves `frontend/dist/index.html` (or JSON service metadata if no frontend build exists).
4. **Lifespan Startup Hook** (`lifespan(app)` in `src/delphi/api/app.py`):
   - Calls `init_db(settings.database_url)` and (for SQLite) `create_tables()` in `src/delphi/api/services/persistence.py`.
   - Calls `warm_orchestrator_async()` in `src/delphi/api/dependencies.py`, which spawns a daemon thread (`delphi-prewarm`) to initialize `ModelRegistry` and `ForecastOrchestrator` in the background so user requests do not pay cold-start latency.

### 3.2 Frontend Startup (`frontend/index.html` -> `src/main.tsx` -> `src/App.tsx`)
1. Browser loads `/` -> FastAPI serves `frontend/dist/index.html`.
2. [`frontend/src/main.tsx`](frontend/src/main.tsx) mounts `<App />` into `<div id="root">`.
3. [`frontend/src/App.tsx`](frontend/src/App.tsx) wraps routes in `<BrowserRouter>` and `<Layout>`.
4. [`frontend/src/components/layout/Layout.tsx`](frontend/src/components/layout/Layout.tsx) calls `refreshSystem()` on mount via Zustand [`useAnalysisStore`](frontend/src/state/analysisStore.ts), which concurrently calls `GET /api/health/ready`, `GET /api/models`, and `GET /api/analysis?limit=50` through [`APIClient`](frontend/src/api/client.ts).

### 3.3 End-to-End Request Flow: Clicking **"Run Analysis"** (`POST /api/analysis`)
1. **Frontend Validation & Submission**:
   - [`InputPanel.tsx`](frontend/src/components/input/InputPanel.tsx) checks that event text is non-empty, `publication_timestamp <= prediction_information_cutoff`, horizon is a positive integer, and at least one domain exists.
   - Sends `POST /api/analysis` with an `Idempotency-Key` (`crypto.randomUUID()`).
2. **API Route & Guards** ([`src/delphi/api/routes/analysis.py`](src/delphi/api/routes/analysis.py)):
   - `analyze()` checks `AnalysisRun` in the DB for a matching `idempotency_key`; if already `SUCCESS`, returns the persisted `ForecastRecord` immediately.
   - Parses `publication_timestamp` and `prediction_information_cutoff`; if `pub_time > cutoff_time`, raises `TemporalLeakageError` (HTTP `400`, `error_code: "TEMPORAL_LEAKAGE"`).
   - Converts `AnalysisRequest` into `ForecastRequest` and invokes `orchestrator.generate_forecast(forecast_req)`.
3. **Orchestrator Pipeline** ([`src/delphi/forecast/orchestrator.py`](src/delphi/forecast/orchestrator.py)):
   - **Step 1**: Creates an `EvidenceRegistry` (`src/delphi/forecast/evidence.py`).
   - **Step 2 (`EventEmbed` + `EventNet`)**: `self.event_extractor.extract(request)` tokenizes text via `CustomTokenizer`, embeds tokens & sequence via `RealEventEmbed`, and predicts event type + BIO token tags via `RealEventNet` (`src/delphi/forecast/real_adapters.py`).
   - **Step 3 (`CredNet`)**: `self.credibility_assessor.assess(current_event)` predicts raw credibility logit & probability via `RealCredNet` and applies temperature calibration from `models/calibration/calibration.json`.
   - **Step 4 (Optional Live Web Research — Layer 13)**: If `live_research=True`, calls `self.research_engine.run_research(current_event, cutoff)` (`src/delphi/research/engine.py`) to search web/historical sources, filter by cutoff, extract claims, and score source credibility.
   - **Step 5 (`FAISS` Historical Retrieval)**: `self.historical_retriever.retrieve(current_event, cutoff)` queries `RealHistoricalMatcher` (`indexes/index.faiss` + Polars metadata) and strictly filters `doc_date <= cutoff`.
   - **Step 6 (`CausalSeq`)**: `self.causal_forecaster.forecast(...)` runs `RealCausalSeq` encoder-decoder LSTM with Bahdanau attention to autoregressively generate 3 diverse 4-step trajectories (`T+3`, `T+7`, `T+14`, `T+30` days).
   - **Step 7 (Scenario Building & Scoring)**: `ScenarioBuilder` (`scenario_builder.py`) hashes and deduplicates trajectories; `ScenarioScorer` (`scenario_scorer.py`) computes weighted linear combination of `sequence_score`, `historical_support_score`, `evidence_score`, and `model_support_score`.
   - **Step 8 (Probability Calibration)**: `ProbabilityCalibrator` (`calibration.py`) applies temperature-scaled softmax (`T = 1.3612` from `models/calibration/calibration.json`) so scenario probabilities sum to `1.0 ± 1e-4`.
   - **Step 9 (Confidence & Indicators)**: `ConfidenceEvaluator` (`confidence.py`) evaluates confidence; `IndicatorDetector` (`indicators.py`) generates watchable real-world tripwire indicators linked to each scenario.
   - **Step 10 (Grounded Report Composition)**: `GroundedReportComposer.compose_report()` (`src/delphi/research/composer.py`) compiles the structured multi-section `IntelligenceReport` with inline citations (`[1]`, `[2]`, ...).
   - **Step 11 (Strict Validation)**: `ForecastValidator.validate(report)` (`src/delphi/forecast/validation.py`) verifies probability sum == 1.0, unique scenario IDs, all model checkpoint timestamps `<= cutoff`, and all evidence timestamps `<= cutoff`.
4. **Database Persistence & Response**:
   - `analyze()` writes `AnalysisRun`, `ForecastRecord`, `ScenarioRecord`s, and `EvidenceRecord`s to SQLite/PostgreSQL, commits, and returns `APIForecastReport`.
   - Frontend saves the report in Zustand (`setReport`) and navigates to `/analysis/results` (`AnalysisResults`).

---

## 4. Module-by-Module Code Map ("Which Code Does What Work")

| File / Directory | Responsibility |
| :--- | :--- |
| `src/delphi/api/app.py` | FastAPI factory `create_app()`, lifespan startup, CORS, payload limit, SPA serving, `/api` + root router mounting |
| `src/delphi/api/config.py` | Environment-driven `Settings` (`DELPHI_*` + Render/Docker fallbacks) |
| `src/delphi/api/dependencies.py` | Thread-safe singletons `get_registry()`, `get_orchestrator()`, and `warm_orchestrator_async()` |
| `src/delphi/api/registry/model_registry.py` | Reads `models/*/metadata.json`, `models/vocab/`, `indexes/historical/manifest.json`, `models/calibration/calibration.json` for `/health/ready` and `/models` |
| `src/delphi/api/services/persistence.py` | SQLAlchemy models (`AnalysisRun`, `ForecastRecord`, `ScenarioRecord`, `EvidenceRecord`, `BacktestRun`, `ResearchRunRecord`, `ResearchDocumentRecord`) and DB session management |
| `src/delphi/api/routes/health.py` | `/health/live`, `/health/ready`, `/health`, and `/models` endpoints |
| `src/delphi/api/routes/analysis.py` | `POST /analysis` (run & persist forecast), `GET /analysis` (list past runs), `GET /analysis/{run_id}` |
| `src/delphi/api/routes/research.py` | `POST /research` standalone `LiveResearchEngine` execution + persistence |
| `src/delphi/api/routes/historical.py` & `history.py` | `POST /historical/search` (FAISS semantic search) and `GET /historical/{event_id}` |
| `src/delphi/api/routes/events.py` | `POST /events` (EventEmbed + EventNet extraction) and `GET /events/{event_id}` |
| `src/delphi/api/routes/backtests.py` | `POST /backtests` & `GET /backtests/{run_id}` background walk-forward evaluation using `CausalSeq` checkpoint + `data/processed/causal_seqs.json` |
| `src/delphi/api/middleware/` | `RequestIDMiddleware` (`request_id.py`) and `custom_exception_handler` (`error_handler.py` mapping `TemporalLeakageError` -> 400, `CheckpointIncompatibleError` -> 500) |
| `src/delphi/tokenizer/` | Deterministic text normalization, `VocabularyBuilder`, `CustomTokenizer` (`models/vocab/vocabulary.json`) |
| `src/delphi/models/eventembed/` | Word embedding + Character CNN + Fusion layer producing 256-D token and sequence embeddings |
| `src/delphi/models/eventnet/` | BiLSTM + Multi-Head Self-Attention + Token/Event classification heads |
| `src/delphi/models/crednet/` | 12-feature MLP (`Linear(12,32) -> GELU -> Linear(32,16) -> GELU -> Linear(16,1)`) for source/event credibility |
| `src/delphi/models/causalseq/` | Bidirectional LSTM Encoder + Bahdanau Attention + Autoregressive LSTM Decoder with 5 output heads (`event_type`, `time_bin`, `actor`, `target`, `domain`) |
| `src/delphi/retrieval/` | `FaissHistoricalIndex`, `HistoricalIndexBuilder`, `TemporalHistoricalFilter`, `DeterministicReranker`, `HistoricalOutcomeBuilder` |
| `src/delphi/research/` | `QueryPlanner`, parallel `LiveResearchEngine`, search providers (`wikipedia`, `duckduckgo`, `local_historical`, `gdelt`, `serpapi`), `HttpClient`, `ContentExtractor`, `Deduplicator`, `SourceClusterer`, `GroundedReportComposer` |
| `src/delphi/forecast/` | `ForecastOrchestrator`, `real_adapters.py`, `ScenarioBuilder`, `ScenarioScorer`, `ProbabilityCalibrator`, `IndicatorDetector`, `ConfidenceEvaluator`, `ForecastValidator` |
| `frontend/src/` | React SPA: `Layout.tsx`, `navigation.ts`, `Dashboard.tsx`, `Analysis.tsx`, `InputPanel.tsx`, `Research.tsx`, `Historical.tsx`, `Backtests.tsx`, `Operations.tsx`, `CausalGraph.tsx`, `ScenarioDistribution.tsx`, `analysisStore.ts`, `api/client.ts` |

---

## 5. Datasets, Ingestion & Model Training ("Which Code Imported Datasets")

### 5.1 Dataset Acquisition & Processing
- **Primary Ingestion Script**: [`scripts/fetch_real_gdelt_data.py`](scripts/fetch_real_gdelt_data.py)
  - Downloads real GDELT v2 daily event export ZIP files (`http://data.gdeltproject.org/events/YYYYMMDD.export.CSV.zip`) into `data/raw/`.
  - Parses all 58 GDELT TSV columns (`GLOBALEVENTID`, `SQLDATE`, `Actor1Name`, `Actor2Name`, `EventCode` CAMEO code, `GoldsteinScale`, `SOURCEURL`, etc.) using Pandas.
  - Produces two canonical processed datasets (tracked in Git under `data/processed/`):
    1. `data/processed/gdelt_real_large.json`: Structured real event records (up to 100,000 events) with `event_id`, `date`, `event_code`, `domain`, `url`, `headline`, `actor1`, `actor2`, and `goldstein`.
    2. `data/processed/causal_seqs.json`: Real temporal event trajectories constructed by grouping events by sorted `(actor1, actor2)` pairs, sorting chronologically by `date`, and extracting sequences of CAMEO `event_code`s (length $\ge 3$).
- **Additional Ingestion & Dataset Modules**:
  - [`src/delphi/ingestion/`](src/delphi/ingestion/): Ingestion adapter interfaces (`base.py`, `adapters.py`) for GDELT/Wikipedia/news sources.
  - [`src/delphi/datasets/`](src/delphi/datasets/): Dataset builders, schema definitions, temporal alignment, CAMEO label mapping, and dataset manifest versioning (`data/manifests/gdelt_manifest.json`, `data/manifests/wiki_manifest.json`).
  - [`src/delphi/preprocessing/`](src/delphi/preprocessing/): Deterministic text cleaning (`text.py`), deduplication (`deduplication.py`), temporal bounds checking (`temporal.py`), and schema validation (`validation.py`).

### 5.2 Unified Training & Index Build Pipeline
Orchestrated end-to-end by [`src/delphi/pipeline/train_all.py`](src/delphi/pipeline/train_all.py):
1. `scripts/fetch_real_gdelt_data.py` -> Fetches & processes GDELT data into `data/processed/gdelt_real_large.json` & `causal_seqs.json`.
2. `src/delphi/tokenizer/train.py` -> Builds custom vocabulary from `gdelt_real_large.json` and saves `models/vocab/vocabulary.json`.
3. `src/delphi/models/eventembed/train.py` -> Trains `EventEmbed` on `gdelt_real_large.json`, saves `models/eventembed/model.pt` (**281,120 params**).
4. `src/delphi/models/eventnet/train.py` -> Freezes `EventEmbed`, trains `EventNet` on CAMEO `event_code` labels from `gdelt_real_large.json`, saves `models/eventnet/model.pt` (**724,995 params**).
5. `src/delphi/models/crednet/train.py` -> Trains `CredNet` with `BCEWithLogitsLoss` on 12-dim credibility features derived from `gdelt_real_large.json`, saves `models/crednet/model.pt` (**961 params**).
6. `src/delphi/models/causalseq/train.py` -> Trains `CausalSeq` seq2seq LSTM on `data/processed/causal_seqs.json`, saves `models/causalseq/model.pt` (**2,928,649 params**).
7. `src/delphi/historical/build_index.py` -> Encodes 10,000 GDELT records using `EventEmbed`, normalizes L2 vectors, builds FAISS index (`indexes/historical/index.faiss` + `metadata.parquet` + `manifest.json`; and `indexes/index.faiss` holds 14,501 vectors).
8. `src/delphi/forecast/fit_calibration.py` -> Fits temperature scaling on `causal_seqs.json`, saves `models/calibration/calibration.json` (`temperature = 1.3612`, `ECE = 0.0998`, `MCE = 0.1498`, `Brier = 0.1995`).
9. `src/delphi/pipeline/verify_production.py` -> Audits that all checkpoints, datasets, FAISS vectors, and calibration files exist and zero `MockActual` / `torch.randint` placeholders remain.

---

## 6. Custom Neural Network Models (Total: 3,935,725 Parameters)

| Model | Parameters | Architecture (`src/delphi/models/`) | Input -> Output |
| :--- | :--- | :--- | :--- |
| **EventEmbed** | `281,120` | `WordEmbedding` (vocab 1000, dim 192) + `CharacterCNN` + `FusionLayer` + masked mean pooling | Token IDs `[B, T]` & Char IDs `[B, T, C]` -> `token_embeddings` `[B, T, 256]` & `sequence_embedding` `[B, 256]` |
| **EventNet** | `724,995` | `BiLSTM` + multi-head `SelfAttention` + residual connection (`lstm_out + attn_out`) + `TokenClassificationHead` + `EventClassificationHead` | `token_embeddings` `[B, T, 256]` -> `token_logits` `[B, T, 9]` & `event_logits` `[B, 250]` (CAMEO event type) |
| **CredNet** | `961` | 3-layer MLP: `Linear(12, 32) -> GELU -> Linear(32, 16) -> GELU -> Linear(16, 1)` | 12 source/article signal features -> `raw_logit` -> `sigmoid` credibility score $\in [0, 1]$ |
| **CausalSeq** | `2,928,649` | Bidirectional `EncoderLSTM` (dim 256) + `BahdanauAttention` + autoregressive `DecoderLSTM` with `event_embed`, `time_embed`, and 5 prediction heads | Context embedding `[1, 1, 256]` + initial event -> multi-step future trajectories (`event_type`, `time_bin`, `actor`, `target`, `domain`) |

---

## 7. Live Web Search & Research Pipeline ("Which Code Does Live Web Search")

Live web search is implemented in **Layer 13** under [`src/delphi/research/`](src/delphi/research/) and orchestrated by [`LiveResearchEngine`](src/delphi/research/engine.py):

1. **Deterministic Multi-Angle Query Planning** ([`src/delphi/research/query_planner.py`](src/delphi/research/query_planner.py)):
   - `QueryPlanner.generate_queries()` extracts capitalized named entities and non-stopword content terms from `source_text`, classifies domain templates (e.g., export/tech restrictions, monetary policy, or general geopolitical events), and deterministically generates up to 6 distinct investigative queries without using an LLM.
2. **Multi-Provider Fallback Registry** ([`src/delphi/research/search/registry.py`](src/delphi/research/search/registry.py)):
   - `ProviderRegistry.get_default_fallback_chain()` configures the fallback provider chain:
     1. [`WikipediaProvider`](src/delphi/research/search/wikipedia_provider.py): Queries `https://en.wikipedia.org/w/api.php` and emits canonical `/wiki/<Title>` URLs.
     2. [`DuckDuckGoProvider`](src/delphi/research/search/duckduckgo_provider.py): Queries `https://html.duckduckgo.com/html/` (with fallback to `https://api.duckduckgo.com/`).
     3. [`LocalHistoricalSearchProvider`](src/delphi/research/search/local_provider.py): Searches `indexes/historical/metadata.parquet` locally via `Polars` (`local://gdelt/event/{id}`) for offline/rate-limited resilience.
     4. [`GdeltProvider`](src/delphi/research/search/gdelt_provider.py): Queries GDELT DOC v2 API (`https://api.gdeltproject.org/api/v2/doc/doc`).
     5. [`SerpApiProvider`](src/delphi/research/search/serpapi_provider.py): Optional Google search via SerpAPI if `SERPAPI_API_KEY` is set.
3. **Concurrent Query Execution & HTTP Fetching** ([`engine.py`](src/delphi/research/engine.py), [`http_client.py`](src/delphi/research/fetch/http_client.py)):
   - `_run_search_queries()` dispatches all initial queries concurrently using `ThreadPoolExecutor` (`max_workers=6`).
   - `Deduplicator.deduplicate_results()` ([`deduplication.py`](src/delphi/research/deduplication.py)) normalizes URLs to remove duplicates before fetching.
   - `_fetch_and_extract_documents()` enforces strict temporal validity (`published_at <= cutoff` when `STRICT_TEMPORAL_MODE=true`), skips HTTP for `local://` records, and fetches web pages concurrently (`ThreadPoolExecutor`, `max_workers=8`) via `HttpClient` using thread-local `requests.Session` objects (`3s` connect / `5s` read timeout, 5 MB cap).
4. **Deterministic Text, Claim & Metric Extraction** ([`content_extractor.py`](src/delphi/research/fetch/content_extractor.py)):
   - `ContentExtractor` strips HTML tags/scripts/nav (`extract_text`), categorizes sentences into `official_statement`, `reported_fact`, `expert_analysis`, or `competing_account` (`extract_claims`), extracts numeric metrics/percentages (`extract_quantitative_data`), and captures unresolved questions (`extract_unresolved_questions`).
5. **Iterative Refinement (Pass 2), Clustering, Credibility & Composition**:
   - `QueryPlanner.generate_iterative_queries()` generates up to 2 follow-up queries from extracted claims if fewer than `max_docs` (`12`) were collected.
   - `SourceClusterer.cluster()` groups wire repetitions vs. independent reporting.
   - `RealCredNet` scores each source's credibility.
   - `GroundedReportComposer.compose_report()` ([`composer.py`](src/delphi/research/composer.py)) compiles the `ResearchDossier` and 9-section `IntelligenceReport` with numbered `[1]` citations—purely deterministically.

---

## 8. Step-by-Step Live Code Demonstration Script

Follow this sequence during your live demo (takes ~4–5 minutes):

1. **Show the Live Deployed App (`https://delphi-1.onrender.com/`)**:
   - **Overview (`/`)**: Point out the engine readiness panel (`tokenizer`, `eventembed`, `eventnet`, `crednet`, `causalseq`, `retrieval_index`, `calibration`, `database` all `ok` in `REAL` execution mode) and persisted SQLite analysis history.
   - **System Status (`/status`)**: Show loaded model versions and checkpoint timestamps (`2026-09-27`).
2. **Run a Live Forecast (`New Analysis` -> `/analysis/new`)**:
   - Click one of the presets (e.g., **Semiconductor Restrictions**), toggle **Live web research**, verify `Publication date <= Prediction cutoff`, and click **Run Analysis**.
   - While or after it loads, walk through the **6 tabs** in `/analysis/results`:
     - **Summary**: Extracted event type, CredNet score, and CausalSeq scenario distribution chart (D3).
     - **Briefing**: Multi-section grounded intelligence briefing with `[1]` source citations.
     - **Research & Evidence**: Executed queries, provider statuses, supporting vs. conflicting claims, and clickable source URLs.
     - **Historical & Graph**: Top-K FAISS historical GDELT analogues (`<= cutoff`) + D3 Causal Graph.
     - **Indicators & Provenance**: Watchable indicators + exact model versions and training end-time boundaries.
3. **Demonstrate Temporal Leakage Protection**:
   - Set **Publication date** *after* **Prediction cutoff** and click **Run Analysis** -> show the immediate frontend guard AND explain the backend `TemporalLeakageError` (`HTTP 400`) + `ForecastValidator.validate()`.
4. **Demonstrate Standalone Live Research (`/research`) & Historical Search (`/historical`)**:
   - Run a query in **Historical Search** to show sub-second FAISS cosine retrieval over 14,501 GDELT vectors filtered by cutoff.
5. **Show Code Entry Points in IDE**:
   - `src/delphi/api/app.py` (`create_app`, `lifespan`) -> `src/delphi/api/routes/analysis.py` (`analyze`) -> `src/delphi/forecast/orchestrator.py` (`generate_forecast`) -> `src/delphi/models/` (4 PyTorch models) -> `src/delphi/research/engine.py` (`LiveResearchEngine`).
6. **Show Automated Verification**:
   - Run `.\.venv\Scripts\python.exe -m pytest tests/api/test_integration.py tests/retrieval/ tests/research/ tests/model/ -v` and `npm test` in `frontend/`.

---

## 9. Anticipated Viva Questions & Model Answers

### Architecture & Design Philosophy
**Q1. Why didn't you use ChatGPT / OpenAI / Gemini / BERT / Llama in DELPHI?**
> External LLMs and pretrained foundation models suffer from two critical issues for forecasting: (1) **temporal contamination**—they are trained on future internet data, invalidating historical backtests; and (2) **hallucination & non-reproducibility**. Per `AGENTS.md`, DELPHI replaces black-box LLMs with 4 purpose-built PyTorch models (`3,935,725` parameters total) trained strictly up to recorded timestamps, plus deterministic retrieval and template-grounded report composition.

**Q2. How do you prevent temporal data leakage across the whole system?**
> Temporal safety is enforced at four layers:
> 1. **API Request Guard** (`routes/analysis.py`, `routes/research.py`): Rejects `publication_timestamp > prediction_information_cutoff` with HTTP `400` (`TEMPORAL_LEAKAGE`).
> 2. **Historical Retrieval Filter** (`real_adapters.py` & `retrieval/filters.py`): Filters FAISS candidates so `doc.event_date <= cutoff`.
> 3. **Live Research Filter** (`research/engine.py`): `_is_temporally_valid()` rejects articles with missing dates (in strict mode) or `published_at > cutoff`.
> 4. **Post-Forecast Validator** (`forecast/validation.py`): `ForecastValidator.validate()` verifies that every model checkpoint's `training_information_end_time <= cutoff` and every evidence timestamp `<= cutoff` before returning a report.

**Q3. Where does the application start executing when launched?**
> On the backend, Uvicorn loads `delphi.api.app:app` (`src/delphi/api/app.py`), calls `create_app()`, mounts middlewares and dual `/` + `/api` routers, and runs `lifespan()` which initializes SQLAlchemy (`init_db` + `create_tables`) and starts background model prewarming (`warm_orchestrator_async()`). On the frontend, `index.html` loads `src/main.tsx`, renders `App.tsx` with React Router, and `Layout.tsx` triggers `refreshSystem()` to query `/api/health/ready` and `/api/models`.

---

### Neural Models & Mathematics
**Q4. Explain the pipeline of the 4 neural networks during inference.**
> 1. **`CustomTokenizer`** (`models/vocab/vocabulary.json`) normalizes text and encodes it to token IDs.
> 2. **`EventEmbed`** (`281,120` params) fuses word embeddings (192-D) and character CNN features into 256-D `token_embeddings` and a masked-mean-pooled `sequence_embedding`.
> 3. **`EventNet`** (`724,995` params) runs a BiLSTM + multi-head self-attention with residual connection over `token_embeddings` to classify the CAMEO `event_type` (250 classes) and BIO token tags (9 classes).
> 4. **`CredNet`** (`961` params) runs a 3-layer GELU MLP over 12 credibility signals to output a credibility logit -> sigmoid probability.
> 5. **`CausalSeq`** (`2,928,649` params) encodes the 256-D sequence representation via a bidirectional LSTM and decodes 3 diverse 4-step future event trajectories using Bahdanau attention and 5 prediction heads (`event_type`, `time_bin`, `actor`, `target`, `domain`).

**Q5. Why use both Word Embeddings and a Character CNN in `EventEmbed`?**
> Word embeddings capture semantic meaning for known vocabulary words, while the `CharacterCNN` extracts morphological/subword features so rare names, acronyms, and out-of-vocabulary (`OOV`) words still produce meaningful representations.

**Q6. What is Bahdanau Attention in `CausalSeq` and why use it?**
> Bahdanau (additive) attention (`Wa(decoder_hidden) + Ua(encoder_outputs)` passed through `tanh` and `Va`, then `softmax`) lets the decoder dynamically weight relevant encoder states at each autoregressive forecast step ($T+3$, $T+7$, $T+14$, $T+30$ days) rather than relying on a single fixed-length bottleneck vector.

**Q7. How are scenario probabilities computed and calibrated?**
> `ScenarioScorer` computes `raw_scenario_score` as a weighted sum of `sequence_score`, `historical_support_score`, `evidence_score` (from `CredNet`), and `model_support_score`. `ProbabilityCalibrator` then applies temperature-scaled softmax:
> $$P(s_i) = \frac{\exp\left((S_i - S_{\max}) / T\right)}{\sum_j \exp\left((S_j - S_{\max}) / T\right)}$$
> using empirical `T = 1.3612` from `models/calibration/calibration.json` (which reported ECE `0.0998` and Brier `0.1995`), guaranteeing $\sum_i P(s_i) = 1.0 \pm 10^{-4}$.

---

### Datasets, FAISS & Live Research
**Q8. What real dataset was used and how was it processed?**
> We used real **GDELT v2** global event CSV exports fetched via `scripts/fetch_real_gdelt_data.py` from `data.gdeltproject.org`. It extracts structured CAMEO event codes, actors, Goldstein scales, dates, and URLs into `data/processed/gdelt_real_large.json`, and builds chronological `(actor1, actor2)` event trajectories in `data/processed/causal_seqs.json`.

**Q9. How does Historical Analogue Retrieval work so fast (<20ms)?**
> `build_index.py` precomputes L2-normalized 256-D `EventEmbed` vectors for historical GDELT events and stores them in a FAISS index (`indexes/index.faiss`), with metadata in `indexes/metadata.parquet`. At runtime, `FaissHistoricalIndex.search()` performs C++ SIMD similarity search (`top_k * 3` candidates) and filters results by `doc_date <= cutoff`.

**Q10. How does Live Web Search work without an LLM, and how did you optimize its speed?**
> `LiveResearchEngine` (`src/delphi/research/engine.py`) uses deterministic `QueryPlanner` templates to generate 6 multi-angle queries, searches `Wikipedia`, `DuckDuckGo`, `LocalHistoricalSearchProvider`, and `GDELT` concurrently via `ThreadPoolExecutor`, fetches HTML pages in parallel using thread-local `requests.Session` pools, strips HTML and extracts claims/metrics with `ContentExtractor`, deduplicates & clusters sources, scores credibility with `CredNet`, and synthesizes a 9-section report via `GroundedReportComposer`. Parallelizing search + fetch and eliminating an $O(N^2)$ backtracking regex in `extract_quantitative_data` reduced a full 12-document research run from 40–60s+ down to ~6s.

---

### Database, API, Deployment & Optimization
**Q11. How do you ensure API idempotency and persistence?**
> `POST /analysis` accepts an optional `Idempotency-Key` header. Before running inference, `routes/analysis.py` queries `AnalysisRun` for `(idempotency_key, status="SUCCESS")` and returns the cached `ForecastRecord` JSON if found—preventing duplicate runs and duplicate database rows on client retries.

**Q12. How did you deploy both React and FastAPI on Render and stay within the 512 MB Free Tier RAM limit?**
> 1. FastAPI (`src/delphi/api/app.py`) mounts all API routes under both `/` and `/api` and serves the built React SPA (`frontend/dist/`) with HTML navigation fallback, eliminating a separate frontend server.
> 2. To fix `HTTP 502` OOM crashes (>512 MB) on Render Free Tier: we added PEP 562 lazy imports to `crednet/__init__.py` and `causalseq/__init__.py` (preventing `sklearn` and `scipy` from loading at inference), switched `FaissHistoricalIndex.load()` from `pandas`/`pyarrow` to `polars.read_parquet` loading only the 4 needed columns without `event_embedding` strings, and set `WEB_CONCURRENCY=1`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1` in `render.yaml`. This cut orchestrator RSS from **646.4 MB down to 330.6 MB** and model load time from **11.36s to 0.28s**.

**Q13. What are the honest current limitations you can discuss in the viva?**
> - **CPU / Memory constraints on Free Tier**: `torch` + `faiss` + 4 models consume ~330 MB RSS, so high concurrency requires scaling RAM or workers.
> - **English / Template-based extraction**: `CustomTokenizer` (1,000-word vocab) and `ContentExtractor` regex heuristics are deterministic and fast, but less nuanced on complex syntax or non-English text than large multilingual encoders.
> - **SQLite Ephemeral Storage on Free Render**: Free Render instances have an ephemeral filesystem, so `delphi.db` resets on redeploy unless `DELPHI_DB_URL` points to an external PostgreSQL database.
> - **Provider Rate Limits**: Public search providers (`DuckDuckGo`, `GDELT`) can rate-limit cloud IPs, which is why `WikipediaProvider` and `LocalHistoricalSearchProvider` are included in the fallback chain.
