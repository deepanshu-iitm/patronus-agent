from src.etl.table_extractor import extract_tables_from_pdf
from src.etl.save_tables import save_tables

PDF_PATH = "data/raw/cyber_ireland_report_2022.pdf"
tables = extract_tables_from_pdf(PDF_PATH)


print("Tables found:", len(tables))

for i, table in enumerate(tables[:5]):
    print("\n--- Table", i + 1, "---")
    print("Method:", table["method"])
    print("Page:", table["page_number"])
    print(table["data"].head())

save_tables(tables, "data/processed/tables.json")
print("\nTables saved to data/processed/")