"""
FastAPI backend: single /query endpoint with agent and tracing.
"""
import json
import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.agent.runner import run_query


app = FastAPI(
    title="Cyber Ireland 2022 Report QA",
    description="Agentic backend for the State of the Cyber Security Sector in Ireland 2022 report.",
)

TRACES_DIR = Path("data/traces")
TRACES_DIR.mkdir(parents=True, exist_ok=True)


class QueryRequest(BaseModel):
    query: str
    include_trace: bool = True


class QueryResponse(BaseModel):
    answer: str
    citations: list
    trace_id: Optional[str] = None
    trace: Optional[list] = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="query must be non-empty")
    result = run_query(req.query)
    trace_id = None
    if req.include_trace and result.get("trace"):
        trace_id = str(uuid.uuid4())
        trace_path = TRACES_DIR / f"{trace_id}.json"
        with open(trace_path, "w", encoding="utf-8") as f:
            json.dump(
                {"query": req.query, "answer": result["answer"], "trace": result["trace"]},
                f,
                indent=2,
            )
    return QueryResponse(
        answer=result["answer"],
        citations=result.get("citations", []),
        trace_id=trace_id,
        trace=result.get("trace") if req.include_trace else None,
    )
