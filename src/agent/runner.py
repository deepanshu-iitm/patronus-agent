import json
import os
from typing import Any, Optional

from dotenv import load_dotenv
load_dotenv()

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    AIMessage,
    ToolMessage,
)
from langchain_core.tools import tool

from src.agent.tools import (
    tool_search_documents,
    tool_search_tables,
    tool_get_full_table,
    tool_compute_cagr,
)


SYSTEM_PROMPT = """You are a precise assistant for the Cyber Ireland 2022 Report. You must:
- Answer only from the document. If something is not found, say so.
- Always cite page numbers and short quotes for factual claims.
- For numbers (jobs, employment, targets), use the search and table tools to get exact figures.
- For growth rate (CAGR), use the compute_cagr tool with the exact baseline and target numbers—do not do math yourself.
- For "Pure-Play" or "South-West" vs national, use table search and get_full_table to extract the right metrics, then compare.
- Return a clear answer plus a "citations" list with page_number and quote where applicable."""


def _make_tools():
    @tool(
        description="Search the report text for relevant passages. Use for jobs, employment, citations, page numbers."
    )
    def search_documents(query: str, n_results: int = 6) -> str:
        out = tool_search_documents(query, n_results=n_results)
        return json.dumps(out, default=str)

    @tool(
        description="Search table summaries for regional data, employment, GVA, dedicated/pure-play, 2030 targets."
    )
    def search_tables(query: str, n_results: int = 5) -> str:
        out = tool_search_tables(query, n_results=n_results)
        return json.dumps(out, default=str)

    @tool(
        description="Retrieve full table data by index (from search_tables). Use for exact numbers."
    )
    def get_full_table(table_index: int) -> str:
        out = tool_get_full_table(table_index)
        return json.dumps(out, default=str)

    @tool(
        description="Compute CAGR from start_value to end_value over years. Use for 2022 baseline to 2030 target."
    )
    def compute_cagr(start_value: float, end_value: float, years: float) -> str:
        out = tool_compute_cagr(start_value, end_value, years)
        return json.dumps(out, default=str)

    return [search_documents, search_tables, get_full_table, compute_cagr]


def run_query(
    query: str,
    *,
    model: Optional[str] = None,
    temperature: float = 0,
) -> dict[str, Any]:
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return {
            "answer": "GOOGLE_API_KEY is not set. Set it to run the agent.",
            "citations": [],
            "trace": [],
            "error": "missing_api_key",
        }

    if model is None:
        model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

    llm = ChatGoogleGenerativeAI(
        model=model,
        temperature=temperature,
        google_api_key=api_key,
    ).bind_tools(_make_tools())
    tools_by_name = {t.name: t for t in _make_tools()}
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=query),
    ]
    trace = []

    while True:
        response = llm.invoke(messages)
        trace.append({"step": "llm", "content": response.content or ""})

        if not response.tool_calls:
            break

        for tc in response.tool_calls:
            name = tc["name"]
            args = tc.get("args") or {}
            tool_call_id = tc.get("id", "")
            trace.append({"step": "tool_call", "tool": name, "args": args})
            if name not in tools_by_name:
                tool_output = json.dumps({"error": f"Unknown tool: {name}"})
            else:
                try:
                    result = tools_by_name[name].invoke(args)
                    tool_output = result if isinstance(result, str) else json.dumps(result)
                except Exception as e:
                    tool_output = json.dumps({"error": str(e)})
            trace.append({"step": "tool_result", "tool": name, "result_preview": tool_output[:500]})
            messages.append(ToolMessage(content=tool_output, tool_call_id=tool_call_id))

        messages.append(
            AIMessage(content=response.content or "", tool_calls=response.tool_calls)
        )

    # Final answer: last LLM content
    answer = (response.content or "").strip()
    return {
        "answer": answer,
        "citations": [],  # LLM can include in answer; optional extraction
        "trace": trace,
    }
