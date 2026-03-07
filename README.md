# Cyber Ireland 2022 Report — Agentic QA Backend

A headless Python backend that ingests the [Cyber Ireland 2022 Report](https://cyberireland.ie/wp-content/uploads/2022/05/State-of-the-Cyber-Security-Sector-in-Ireland-2022-Report.pdf), indexes it for retrieval, and answers complex queries via an LLM agent with tools (search, tables, CAGR).

## Setup

### 1. Clone and install

```bash
git clone https://github.com/deepanshu-iitm/patronus-agent
cd patronus-agent
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

### 2. PDF and API key

- **PDF**: Download the report and place it at `data/raw/cyber_ireland_report_2022.pdf`, or pass its path when running ETL.
- **Gemini**: Set `GOOGLE_API_KEY` for the agent (used for tool-calling LLM). Get a key at [Google AI Studio](https://aistudio.google.com/apikey).

```bash
# .env
GOOGLE_API_KEY=...
```

## Execution

### 1. ETL and indexing (one-time)

Extract text and tables from the PDF, chunk text, and build the vector index:

```bash
python scripts/run_etl.py
# Or with a custom PDF path:
python scripts/run_etl.py path/to/State-of-the-Cyber-Security-Sector-in-Ireland-2022-Report.pdf
```

This writes:

- `data/processed/text_documents.json` — page-level text  
- `data/processed/tables.json` — extracted tables (records)  
- `data/processed/text_chunks.json` — chunks for RAG  
- `data/chroma_db/` — ChromaDB index (text + table summaries)

### 2. Start the API

```bash
uvicorn src.api.main:app --reload
```

- **Health**: `GET http://127.0.0.1:8000//health`  
- **Query**: `POST http://127.0.0.1:8000/query` with body `{"query": "What is the total number of jobs reported?"}`  

Responses include `answer`, optional `citations`, and `trace` (and a `trace_id` for persisted traces under `data/traces/`).

### 3. Run evaluation queries and save traces

To reproduce the three “moments of truth” and save execution traces:

```bash
# Requires GOOGLE_API_KEY and ETL/index already run
python scripts/run_evaluation_queries.py
```

This writes:

- `data/traces/test1_verification_trace.json`  
- `data/traces/test2_data_synthesis_trace.json`  
- `data/traces/test3_forecasting_trace.json`  
- `data/traces/evaluation_summary.json`  

Each trace file contains the query, final answer, and step-by-step tool calls and results (the agent’s “thought process”).


## Architecture justification

- **ETL**: pdfplumber for text and tables; heuristics to drop contents/figures and long prose so only data-like tables are kept. Chunking by paragraph and size (800 chars, 100 overlap) for RAG.
- **Storage**: ChromaDB with sentence-transformers (`all-MiniLM-L6-v2`) so no embedding API key is needed for indexing; same model for query embedding.
- **Agent**: Single LLM (Google Gemini) with function calling; tools are search_documents, search_tables, get_full_table, compute_cagr. The CAGR tool guarantees correct math for the 2030 growth-rate question.
- **API**: FastAPI with one `/query` endpoint; optional persistence of traces to `data/traces/` for grading.

See `docs/ARCHITECTURE.md` for more detail and `docs/LIMITATIONS.md` for weaknesses and scaling.

## Limitations

- Table extraction is best-effort; complex or image-based tables may be missed or misparsed.
- South-West vs national “concentration” may require mapping report regions (e.g. Cork) to “South-West” in prompt or post-processing.
- No auth or rate limits; production would add both and consider a stronger embedding model and optional reranking.

See `docs/LIMITATIONS.md` for full discussion and scaling options.
