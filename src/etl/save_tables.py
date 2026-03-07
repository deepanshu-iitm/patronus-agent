import json

def save_tables(tables, output_path):
    serialized = []
    for table in tables:
        serialized.append(
            {
                "data": table["data"].to_dict(orient="records"),
                "page_number": table["page_number"],
                "source": table["source"]
            }
        )
    with open(output_path, "w") as f:
        json.dump(serialized, f, indent=2)