import xml.etree.ElementTree as ET


def extract_variant_information(xml_file):

    tree = ET.parse(xml_file)
    root = tree.getroot()

    results = []

    for record in root.findall(".//VariationArchive"):

        variant = {
            "accession": record.get("Accession"),
            "genes": [],
            "hgvs_expressions": [],
            "conditions": [],
            "germline_classification": [],
            "review_status": [],
            "assertion": []
        }

        # 1. Extract genes
        for gene in record.findall(".//Gene"):

            symbol = gene.get("Symbol")

            if symbol and symbol not in variant["genes"]:
                variant["genes"].append(symbol)

        # 2. Extract nucleotide HGVS
        for nucleotide in record.findall(
            ".//HGVS/NucleotideExpression"
        ):

            variant["hgvs_expressions"].append({
                "transcript": nucleotide.get(
                    "sequenceAccessionVersion"
                ),
                "change": nucleotide.get("change"),
                "full_hgvs": nucleotide.findtext("Expression")
            })

        # 3. Extract conditions
        for condition in record.findall(
            ".//Trait/Name/ElementValue"
        ):

            if condition.text:
                variant["conditions"].append(
                    condition.text.strip()
                )

        # 4. Extract germline classification (the variant-level summary)
        germline = record.find(
            "./ClassifiedRecord/Classifications/GermlineClassification"
        )

        # 5. Extract its review status
        if germline is not None:

            description = germline.findtext("Description")
            status = germline.findtext("ReviewStatus")

            if description:
                variant["germline_classification"].append(
                    description.strip()
                )

            if status:
                variant["review_status"].append(status.strip())

        # 6. Extract assertion
        for assertion in record.findall(".//Assertion"):

            if assertion.text:
                variant["assertion"].append(
                    assertion.text.strip()
                )

        results.append(variant)

    return results


if __name__ == "__main__":

    data = extract_variant_information("clinvar_records.xml")

    print("\nGENEBRIDGE CLINVAR RESULTS")

    for variant in data:

        print("\n--------------------------")

        for key, value in variant.items():

            print(f"{key}: {value}")
