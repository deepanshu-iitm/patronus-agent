import pdfplumber
import camelot
import pandas as pd
from pathlib import Path

def extract_tables_with_pdfplumber(pdf_path):
    tables = []
    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            extracted = page.extract_tables()
            for table in extracted:
                df = pd.DataFrame(table)
                if df.shape[0] < 2 or df.shape[1] < 2:
                    continue
                tables.append(
                    {
                        "data": df,
                        "page_number": page_number,
                        "source": Path(pdf_path).name,
                        "method": "pdfplumber"
                    }
                )
    return tables

def extract_tables_with_camelot(pdf_path):
    tables = []
    camelot_tables = camelot.read_pdf(
        pdf_path,
        pages="all",
        flavor="stream"
    )
    for table in camelot_tables:
        df = table.df
        if df.shape[0] < 2 or df.shape[1] < 2:
            continue
        tables.append(
            {
                "data": df,
                "page_number": table.page,
                "source": Path(pdf_path).name,
                "method": "camelot"
            }
        )
    return tables

def extract_tables_from_pdf(pdf_path):
    pdfplumber_tables = extract_tables_with_pdfplumber(pdf_path)
    camelot_tables = extract_tables_with_camelot(pdf_path)
    tables = pdfplumber_tables + camelot_tables
    return tables