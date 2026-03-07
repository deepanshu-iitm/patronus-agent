import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.etl.run_pipeline import run_pipeline
from src.store.vector_store import index_text_chunks, index_tables


def main():
    pdf_path = sys.argv[1] if len(sys.argv) > 1 else "data/raw/cyber_ireland_report_2022.pdf"
    if not Path(pdf_path).exists():
        print(f"PDF not found: {pdf_path}")
        print("Usage: python scripts/run_etl.py [path/to/report.pdf]")
        sys.exit(1)

    print("Running ETL pipeline...")
    result = run_pipeline(pdf_path)
    print("ETL result:", result)

    print("Indexing text chunks...")
    n_chunks = index_text_chunks()
    print(f"Indexed {n_chunks} text chunks.")

    print("Indexing tables...")
    n_tables = index_tables()
    print(f"Indexed {n_tables} tables.")

    print("Done. Start API with: uvicorn src.api.main:app --reload")


if __name__ == "__main__":
    main()
