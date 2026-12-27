
# GENEBRIDGE CLASSIFICATION COMPARATOR

def normalize_classification(value):
    if value is None:
        return ""

    return str(value).strip().lower()


def compare_classifications(lab_classification, clinvar_classification):

    lab = normalize_classification(lab_classification)
    clinvar = normalize_classification(clinvar_classification)

    if not lab or not clinvar:
        return {
            "status": "INSUFFICIENT_DATA",
            "message": "One or both classifications are missing."
        }

    if lab == clinvar:
        return {
            "status": "AGREEMENT",
            "lab_classification": lab,
            "clinvar_classification": clinvar,
            "message": "The classifications agree."
        }

    return {
        "status": "DISAGREEMENT",
        "lab_classification": lab,
        "clinvar_classification": clinvar,
        "message": "The classifications differ and require expert review."
    }


if __name__ == "__main__":

    lab_result = "Pathogenic"
    clinvar_result = "Likely pathogenic"

    result = compare_classifications(
        lab_result,
        clinvar_result
    )

    print("\nGENEBRIDGE CLASSIFICATION COMPARISON")
    print(result)
