import pdfplumber
from pathlib import Path

def extract_text_from_pdf(pdf_path: str):
    """
    Extract text from each page of a PDF and attach metadata.

    Returns:
        List[dict] with keys:
        - text
        - page_number
        - source
    """

    documents = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            text = page.extract_text()
            if not text:
                continue
            documents.append(
                {
                    "text": text,
                    "page_number": page_number,
                    "source": Path(pdf_path).name
                }
            )
    return documents