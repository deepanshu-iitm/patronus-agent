# Limitations and Scaling

## Current weaknesses

1. **Table extraction**  
   pdfplumber’s default table detection can miss tables with weak or no lines, or merge cells. The report’s regional and forecast tables are captured when they are grid-like; heavily formatted or image-based tables would need Camelot/Tabula or vision-based extraction.

2. **Region mapping**  
   The report uses specific regions (e.g. Cork, Galway, Dublin, Limerick, Belfast, Ireland). “South-West” is not a single table label; the agent must infer from text or from tables (e.g. Cork as part of South-West). We rely on the LLM to map query terms to table rows; a production system could add an explicit region taxonomy and structured filters.

3. **Single document**  
   The pipeline and index are built for one PDF. Adding more reports would require multi-document indexing, source filtering in retrieval, and possibly document-level metadata in the agent prompt.

4. **Embedding model**  
   all-MiniLM-L6-v2 is fast and local but not state-of-the-art. For harder semantic questions or larger corpora, a stronger embedding model (e.g. OpenAI or Cohere) and/or reranking would improve precision.

5. **No auth or rate limiting**  
   The API is open. Production would add authentication, rate limits, and input validation/sanitization.

6. **Trace storage**  
   Traces are written to the local filesystem. At scale, these would go to a proper log store or observability backend (e.g. LangSmith, OpenTelemetry).

## Scaling for production

- **ETL**: Add optional Camelot/Tabula for difficult pages; store raw + normalized tables in a DB (e.g. SQLite or Postgres) with schema for key tables (employment, regions, targets).
- **Retrieval**: Move to a scalable vector DB (e.g. Pinecone, Weaviate) and an API-based embedding model; add hybrid search (keyword + vector) and a reranker for top-k.
- **Agent**: Add retries and fallbacks (e.g. another LLM or a rule-based path for CAGR); validate tool outputs and support multi-document and multi-turn sessions with history.
- **API**: Add auth (e.g. API keys or OAuth), rate limits, and request logging; expose trace/span IDs for debugging and grading.
- **Evaluation**: Automate the three queries in CI; assert on presence of citations and numeric bounds (e.g. CAGR in an expected range) to guard against regressions.
