import json
from pathlib import Path
from typing import Any, Optional

from src.store.vector_store import (
    search_text,
    search_tables,
    get_table_by_index,
)


def tool_search_documents(query: str, n_results: int = 6) -> dict[str, Any]:
    results = search_text(query, n_results=n_results)
    return {
        "results": [
            {"text": r["text"][:2000], "page_number": r["page_number"], "source": r["source"]}
            for r in results
        ],
    }


def tool_search_tables(query: str, n_results: int = 5) -> dict[str, Any]:
    results = search_tables(query, n_results=n_results)
    return {
        "tables": [
            {"index": r["index"], "summary": r["summary"][:1500], "page_number": r["page_number"]}
            for r in results
        ],
    }


def tool_get_full_table(table_index: int) -> dict[str, Any]:
    table = get_table_by_index(table_index)
    if table is None:
        return {"error": f"Table index {table_index} not found."}
    return {
        "page_number": table.get("page_number"),
        "source": table.get("source"),
        "data": table.get("data", []),
    }


def tool_compute_cagr(
    start_value: float,
    end_value: float,
    years: float,
) -> dict[str, Any]:
    """
    Compute Compound Annual Growth Rate (CAGR).
    CAGR = (end_value / start_value) ** (1 / years) - 1
    Use for growth from baseline year to 2030.
    """
    if start_value <= 0 or years <= 0:
        return {"error": "start_value and years must be positive."}
    cagr = (end_value / start_value) ** (1 / years) - 1
    return {
        "cagr_decimal": round(cagr, 6),
        "cagr_percent": round(cagr * 100, 2),
        "start_value": start_value,
        "end_value": end_value,
        "years": years,
    }
