"""Fetches real ClinVar XML for one gene, then tests the extractor on it."""

import json

from clinvar import search_clinvar, fetch_clinvar_xml
from variant_extractor import extract_variant_information

# 1. esearch: find record IDs
ids = search_clinvar("BRCA1[gene]")[:5]
print("IDs found:", ids)
if not ids:
    raise SystemExit("No records found.")

# 2. efetch: get the XML
xml = fetch_clinvar_xml(ids)

# 3. Save it
with open("real_clinvar.xml", "w", encoding="utf-8") as file:
    file.write(xml)

# 4. Run the extractor
records = extract_variant_information("real_clinvar.xml")
print("Records read:", len(records))

fields = ["genes", "hgvs_expressions", "germline_classification",
          "review_status"]

for record in records:
    print("\n" + str(record["accession"]))
    for field in fields:
        print(f"  {field}: {len(record[field])} found, e.g. {record[field][:1]}")

# 5. Record the result
with open("extraction_result.json", "w") as file:
    json.dump(records, file, indent=2)

print("\nSaved real_clinvar.xml and extraction_result.json")
