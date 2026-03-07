"""
Single entrypoint for ETL: extract text + tables from PDF, chunk, and save.
"""
import json
from pathlib import Path

from src.etl.pdf_text_extractor import extract_text_from_pdf
from src.etl.table_extractor import extract_tables_from_pdf
from src.etl.chunk_text import chunk_documents
from src.etl.save_tables import save_tables
from src.etl.save_processed_data import save_documents


def run_pipeline(pdf_path: str, output_dir: str = "data/processed") -> None:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # 1. Extract text and tables
    documents = extract_text_from_pdf(pdf_path)
    tables = extract_tables_from_pdf(pdf_path)

    # 2. Save raw page-level text
    text_path = output_path / "text_documents.json"
    save_documents(documents, str(text_path))

    # 3. Save tables (records format)
    tables_path = output_path / "tables.json"
    save_tables(tables, str(tables_path))

    # 4. Chunk text for RAG
    chunks = chunk_documents(documents, chunk_size=800, overlap=100)
    chunks_path = output_path / "text_chunks.json"
    with open(chunks_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, indent=2)

    return {
        "pages": len(documents),
        "tables": len(tables),
        "chunks": len(chunks),
        "text_path": str(text_path),
        "tables_path": str(tables_path),
        "chunks_path": str(chunks_path),
    }


if __name__ == "__main__":
    import sys
    pdf_path = sys.argv[1] if len(sys.argv) > 1 else "data/raw/cyber_ireland_report_2022.pdf"
    result = run_pipeline(pdf_path)
    print("ETL complete:", result)
