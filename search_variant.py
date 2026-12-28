"""Usage: python3 search_variant.py <gene|hgvs|rsid|id> "<value>" """

import json
import sys

from clinvar import find_record_ids, fetch_clinvar_xml
from variant_extractor import extract_variant_information


def has_hgvs(record, hgvs):
    """True if the record lists exactly this transcript and change."""
    wanted = hgvs.strip().upper()
    return any(
        f"{e['transcript']}:{e['change']}".upper() == wanted
        for e in record["hgvs_expressions"]
    )


def search_variant(search_type, value):
    ids = find_record_ids(search_type, value)
    if not ids:
        return []

    with open("search_results.xml", "w", encoding="utf-8") as file:
        file.write(fetch_clinvar_xml(ids))

    records = extract_variant_information("search_results.xml")

    # ClinVar's search can be broad, so keep only exact HGVS matches.
    if search_type == "hgvs":
        records = [r for r in records if has_hgvs(r, value)]

    return records


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)

    try:
        records = search_variant(sys.argv[1], sys.argv[2])
    except ValueError as error:
        raise SystemExit(error)

    with open("search_results.json", "w", encoding="utf-8") as file:
        json.dump(records, file, indent=2)

    print("Records found:", len(records))
    for r in records:
        print(r["accession"], r["genes"][:3], r["germline_classification"])
