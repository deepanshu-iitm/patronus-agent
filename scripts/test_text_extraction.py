from src.etl.pdf_text_extractor import extract_text_from_pdf
from src.etl.save_processed_data import save_documents

PDF_PATH = "data/raw/cyber_ireland_report_2022.pdf"

docs = extract_text_from_pdf(PDF_PATH)
save_documents(docs, "data/processed/text_documents.json")

print("Saved extracted documents")
print("Total pages extracted:", len(docs))
print("\nSample output:\n")
print(docs[0])