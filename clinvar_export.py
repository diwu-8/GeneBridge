
import json

from variant_extractor import extract_variant_information


def export_clinvar_data():

    data = extract_variant_information("clinvar_records.xml")

    output = {
        "project": "GeneBridge",
        "source": "NCBI ClinVar",
        "records_retrieved": len(data),
        "variants": data
    }

    with open("clinvar_output.json", "w", encoding="utf-8") as file:

        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nGENEBRIDGE JSON EXPORT SUCCESSFUL")
    print("Records exported:", len(data))
    print("File created: clinvar_output.json")


if __name__ == "__main__":
    export_clinvar_data()
