import json
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer


COLLECTION_TEXT = "cyber_ireland_text"
COLLECTION_TABLES = "cyber_ireland_tables"
PERSIST_DIR = "data/chroma_db"
DEFAULT_EMBED_MODEL = "all-MiniLM-L6-v2"


def get_embedding_model(model_name: str = DEFAULT_EMBED_MODEL) -> SentenceTransformer:
    return SentenceTransformer(model_name)


def get_client(persist_directory: str = PERSIST_DIR):
    return chromadb.PersistentClient(
        path=persist_directory,
        settings=Settings(anonymized_telemetry=False),
    )


def embed_texts(model: SentenceTransformer, texts: list[str]) -> list[list[float]]:
    return model.encode(texts, convert_to_numpy=True).tolist()


def index_text_chunks(
    chunks_path: str = "data/processed/text_chunks.json",
    persist_directory: str = PERSIST_DIR,
    model_name: str = DEFAULT_EMBED_MODEL,
) -> int:
    path = Path(chunks_path)
    if not path.exists():
        raise FileNotFoundError(f"Chunks not found: {chunks_path}. Run ETL first.")
    with open(path, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    client = get_client(persist_directory)
    model = get_embedding_model(model_name)
    texts = [c["text"] for c in chunks]
    embeddings = embed_texts(model, texts)
    ids = [f"chunk_{i}" for i in range(len(chunks))]
    metadatas = [
        {"page_number": c.get("page_number"), "source": c.get("source", "")}
        for c in chunks
    ]
    for m in metadatas:
        if m.get("page_number") is not None:
            m["page_number"] = int(m["page_number"])
        m["source"] = str(m.get("source", ""))

    collection = client.get_or_create_collection(
        COLLECTION_TEXT,
        metadata={"description": "Text chunks from Cyber Ireland 2022 report"},
    )
    collection.upsert(ids=ids, embeddings=embeddings, metadatas=metadatas, documents=texts)
    return len(chunks)


def index_tables(
    tables_path: str = "data/processed/tables.json",
    persist_directory: str = PERSIST_DIR,
    model_name: str = DEFAULT_EMBED_MODEL,
) -> int:
    path = Path(tables_path)
    if not path.exists():
        raise FileNotFoundError(f"Tables not found: {tables_path}. Run ETL first.")
    with open(path, "r", encoding="utf-8") as f:
        tables = json.load(f)

    summaries = []
    for i, t in enumerate(tables):
        rows = t.get("data", [])
        if isinstance(rows, dict):
            rows = [rows]
        parts = [f"Page {t.get('page_number')}. Table: "]
        for j, row in enumerate(rows[:8]):
            if isinstance(row, dict):
                parts.append(" | ".join(f"{k}: {v}" for k, v in row.items() if v))
            else:
                parts.append(str(row))
        summaries.append("\n".join(parts))

    client = get_client(persist_directory)
    model = get_embedding_model(model_name)
    embeddings = embed_texts(model, summaries)
    ids = [f"table_{i}" for i in range(len(tables))]
    metadatas = [
        {"page_number": int(t.get("page_number", 0)), "source": str(t.get("source", ""))}
        for t in tables
    ]

    collection = client.get_or_create_collection(
        COLLECTION_TABLES,
        metadata={"description": "Table summaries from Cyber Ireland 2022 report"},
    )
    collection.upsert(ids=ids, embeddings=embeddings, metadatas=metadatas, documents=summaries)
    return len(tables)


def search_text(
    query: str,
    n_results: int = 6,
    persist_directory: str = PERSIST_DIR,
    model_name: str = DEFAULT_EMBED_MODEL,
) -> list[dict]:
    client = get_client(persist_directory)
    model = get_embedding_model(model_name)
    q_embed = model.encode([query], convert_to_numpy=True).tolist()
    collection = client.get_collection(COLLECTION_TEXT)
    results = collection.query(
        query_embeddings=q_embed,
        n_results=n_results,
        include=["documents", "metadatas", "distances"],
    )
    out = []
    for i in range(len(results["ids"][0])):
        out.append({
            "text": results["documents"][0][i],
            "page_number": results["metadatas"][0][i].get("page_number"),
            "source": results["metadatas"][0][i].get("source"),
            "distance": results["distances"][0][i] if results["distances"] else None,
        })
    return out


def search_tables(
    query: str,
    n_results: int = 4,
    persist_directory: str = PERSIST_DIR,
    model_name: str = DEFAULT_EMBED_MODEL,
) -> list[dict]:
    client = get_client(persist_directory)
    model = get_embedding_model(model_name)
    q_embed = model.encode([query], convert_to_numpy=True).tolist()
    collection = client.get_collection(COLLECTION_TABLES)
    results = collection.query(
        query_embeddings=q_embed,
        n_results=n_results,
        include=["documents", "metadatas", "distances"],
    )
    out = []
    for i in range(len(results["ids"][0])):
        idx = int(results["ids"][0][i].replace("table_", ""))
        out.append({
            "index": idx,
            "summary": results["documents"][0][i],
            "page_number": results["metadatas"][0][i].get("page_number"),
            "source": results["metadatas"][0][i].get("source"),
        })
    return out


def get_table_by_index(index: int, tables_path: str = "data/processed/tables.json") -> Optional[dict]:
    path = Path(tables_path)
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        tables = json.load(f)
    if 0 <= index < len(tables):
        return tables[index]
    return None
