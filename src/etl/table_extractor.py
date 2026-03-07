"""
Extract data tables from PDF using pdfplumber.
Filters out layout artefacts (contents, figures, multi-column prose).
"""
import re
from pathlib import Path

import pandas as pd
import pdfplumber

# Reject structures that look like multi-column body text rather than data tables
MAX_AVG_CELL_LENGTH = 55
MIN_NUMERIC_RATIO = 0.08
MAX_COLUMNS = 15


def extract_tables_from_pdf(pdf_path: str) -> list[dict]:
    """
    Extract candidate tables from a PDF.
    Returns list of dicts with: data (DataFrame), page_number, source, method.
    """
    tables = []
    pdf_name = Path(pdf_path).name

    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            if page_number == 2:  # contents page
                continue
            extracted_tables = page.extract_tables()
            for table in extracted_tables or []:
                df = pd.DataFrame(table)
                df = df.dropna(how="all").dropna(axis=1, how="all")
                if not is_valid_table(df):
                    continue
                tables.append({
                    "data": df,
                    "page_number": page_number,
                    "source": pdf_name,
                    "method": "pdfplumber",
                })
    return tables


def is_valid_table(df: pd.DataFrame) -> bool:
    """Keep real data tables; filter out contents, figures, and prose blocks."""
    if df.shape[0] < 2 or df.shape[1] < 2:
        return False
    if df.shape[1] > MAX_COLUMNS:
        return False

    values = df.astype(str).values.flatten()
    text = " ".join(values).lower()
    if "contents" in text:
        return False
    if "state of the cyber security sector in ireland" in text:
        return False
    if "figure" in text:
        return False
    if "lower density" in text or "greater density" in text:
        return False

    non_empty = [v.strip() for v in values if v.strip()]
    if len(non_empty) < 5:
        return False

    avg_len = sum(len(c) for c in non_empty) / max(1, len(non_empty))
    if avg_len > MAX_AVG_CELL_LENGTH:
        return False

    numeric_count = sum(1 for c in non_empty if re.search(r"\d", c))
    if numeric_count / max(1, len(non_empty)) < MIN_NUMERIC_RATIO:
        return False

    return True
