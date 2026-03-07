import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.agent.runner import run_query

try:
    from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError
except ImportError:
    ChatGoogleGenerativeAIError = Exception  # fallback if name changes

# Delay between the three queries to avoid rate limits (seconds)
DELAY_BETWEEN_QUERIES = 25
# On 429, wait this long before retry (seconds)
RETRY_WAIT_SECONDS = 35
MAX_RETRIES = 5


EVALUATION_QUERIES = [
    {
        "id": "test1_verification",
        "query": "What is the total number of jobs reported, and where exactly is this stated?",
    },
    {
        "id": "test2_data_synthesis",
        "query": "Compare the concentration of 'Pure-Play' cybersecurity firms in the South-West against the National Average.",
    },
    {
        "id": "test3_forecasting",
        "query": "Based on our 2022 baseline and the stated 2030 job target, what is the required compound annual growth rate (CAGR) to hit that goal?",
    },
]


def main():
    if not os.environ.get("GOOGLE_API_KEY"):
        print("GOOGLE_API_KEY is not set. Set it and run again.")
        sys.exit(1)

    out_dir = Path("data/traces")
    out_dir.mkdir(parents=True, exist_ok=True)

    all_results = []
    for i, item in enumerate(EVALUATION_QUERIES):
        if i > 0:
            print(f"\nWaiting {DELAY_BETWEEN_QUERIES}s before next query to avoid rate limits...")
            time.sleep(DELAY_BETWEEN_QUERIES)

        qid = item["id"]
        query = item["query"]
        print(f"\n--- {qid} ---")
        print(f"Query: {query}")

        for attempt in range(MAX_RETRIES):
            try:
                result = run_query(query)
                break
            except Exception as e:
                is_429 = "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e) or "quota" in str(e).lower()
                if is_429 and attempt < MAX_RETRIES - 1:
                    print(f"Rate limit hit. Waiting {RETRY_WAIT_SECONDS}s before retry (attempt {attempt + 1}/{MAX_RETRIES})...")
                    time.sleep(RETRY_WAIT_SECONDS)
                else:
                    raise

        if result.get("error"):
            print("Error:", result.get("answer", result.get("error")))
        else:
            print("Answer:", (result.get("answer") or "")[:400], "...")
        trace_path = out_dir / f"{qid}_trace.json"
        with open(trace_path, "w", encoding="utf-8") as f:
            json.dump(
                {"id": qid, "query": query, "answer": result.get("answer"), "trace": result.get("trace", [])},
                f,
                indent=2,
            )
        print(f"Trace saved: {trace_path}")
        all_results.append({"id": qid, "query": query, "answer": result.get("answer")})

    summary_path = out_dir / "evaluation_summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2)
    print(f"\nSummary saved: {summary_path}")


if __name__ == "__main__":
    main()
