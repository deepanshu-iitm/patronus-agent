# Architecture Justification

## ETL strategy

- **Library**: pdfplumber for both text and table extraction. It preserves page order and allows per-page table detection without extra dependencies for lattice/stream tables.
- **Text**: One document per page with `page_number` and `source` for citations. No OCR; we assume text-based PDF.
- **Tables**: `extract_tables()` with no custom strategy to avoid turning multi-column body text into fake tables. Validation then keeps only structures that look like data: minimum size, no contents/figure/legend text, max column count, max average cell length, and a minimum fraction of cells containing digits. This keeps numeric and regional tables while dropping prose.
- **Chunking**: Paragraph-splitting then size-based chunks (800 chars, 100 overlap) so retrieval returns coherent passages and we retain some context across chunk boundaries.
- **Output**: Page-level text, chunked text, and tables (as record lists) are written to JSON; the same artifacts are used for ChromaDB indexing so the agent has one consistent view of the document.

## Agent framework and toolset

- **Orchestration**: A single LLM (Google Gemini) with bound tools; no separate planner or multi-agent graph. The model is instructed to search first, then use tables for exact numbers and the CAGR tool for growth rate. This keeps the pipeline simple and traceable.
- **Tools**:
  - **search_documents**: Vector search over text chunks. Used for jobs, employment, and any question where we need a verbatim citation and page number.
  - **search_tables**: Vector search over table summaries (columns + first rows). Used to find the right table for regional, pure-play, or time-series data.
  - **get_full_table**: By-index access to full table JSON. Used after search_tables when the agent needs exact cell values (e.g. South-West vs Ireland totals).
  - **compute_cagr**: Deterministic CAGR from (start_value, end_value, years). Used so the 2030 growth-rate answer is computed by code, not by the LLM.
- **Why this toolset**: Direct retrieval + table lookup covers the verification and synthesis scenarios; a dedicated math tool satisfies the requirement that “LLMs are notoriously bad at math” and ensures a reliable, auditable CAGR for the forecasting scenario.

## Vector database and embeddings

- **ChromaDB**: Persistent, file-based, no separate server. Fits a single-document, single-user or demo setting and keeps setup to “run ETL, then run API.”
- **Embeddings**: sentence-transformers `all-MiniLM-L6-v2` for both indexing and query. No embedding API key; good enough for in-report retrieval. For production, we could switch to an API embedding model and/or add a reranker.

## API and tracing

- **FastAPI**: Single `POST /query` endpoint; request body is the query string and an optional flag to include a trace. Response includes the answer and either an inline trace or a `trace_id` that corresponds to a file under `data/traces/`.
- **Traces**: Each step (LLM turn, tool name + args, tool result preview) is appended to a trace list. For evaluation, `run_evaluation_queries.py` runs the three test queries and writes one JSON trace file per query so graders can see exactly how the agent planned, used tools, and arrived at each answer.
