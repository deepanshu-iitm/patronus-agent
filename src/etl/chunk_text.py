import re
from typing import Any


def chunk_documents(
    documents: list[dict],
    chunk_size: int = 800,
    overlap: int = 100,
) -> list[dict[str, Any]]:
   
    chunks = []
    for doc in documents:
        text = doc.get("text", "")
        page_number = doc.get("page_number")
        source = doc.get("source", "")
        if not text or not text.strip():
            continue
        parts = re.split(r"\n\s*\n", text)
        current = []
        current_len = 0
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if current_len + len(part) + 1 <= chunk_size and current:
                current.append(part)
                current_len += len(part) + 1
            else:
                if current:
                    chunk_text = "\n\n".join(current)
                    chunks.append({
                        "text": chunk_text,
                        "page_number": page_number,
                        "source": source,
                    })
                if current_len > overlap and current:
                    overlap_parts = []
                    overlap_len = 0
                    for p in reversed(current):
                        if overlap_len + len(p) + 1 > overlap:
                            break
                        overlap_parts.insert(0, p)
                        overlap_len += len(p) + 1
                    current = overlap_parts
                    current_len = overlap_len
                else:
                    current = []
                    current_len = 0
                current.append(part)
                current_len += len(part) + 1
        if current:
            chunk_text = "\n\n".join(current)
            chunks.append({
                "text": chunk_text,
                "page_number": page_number,
                "source": source,
            })
    return chunks
