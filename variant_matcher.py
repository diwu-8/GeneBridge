
# GENEBRIDGE VARIANT MATCHING ENGINE

def normalize(value):
    if value is None:
        return ""
    return str(value).strip().upper()


def normalize_hgvs(hgvs, transcript):
    """
    Removes the transcript prefix only when it matches
    the supplied transcript exactly.
    """
    hgvs = normalize(hgvs)
    transcript = normalize(transcript)

    prefix = transcript + ":"

    if transcript and hgvs.startswith(prefix):
        hgvs = hgvs[len(prefix):]

    return hgvs


def check_variant_match(report, clinvar_record):

    report_gene = normalize(report.get("gene"))
    report_transcript = normalize(report.get("transcript"))
    report_hgvs = normalize_hgvs(
        report.get("hgvs_c"),
        report_transcript
    )

    clinvar_gene = normalize(clinvar_record.get("gene"))

    clinvar_transcripts = [
        normalize(x)
        for x in clinvar_record.get("transcripts", [])
    ]

    clinvar_hgvs = [
        normalize_hgvs(x, report_transcript)
        for x in clinvar_record.get("hgvs", [])
    ]

    if not all([
        report_gene,
        report_transcript,
        report_hgvs,
        clinvar_gene,
        clinvar_transcripts,
        clinvar_hgvs
    ]):
        return {
            "status": "INCOMPLETE_DATA",
            "message": "Required variant information is missing."
        }

    gene_match = report_gene == clinvar_gene
    transcript_match = report_transcript in clinvar_transcripts
    hgvs_match = report_hgvs in clinvar_hgvs

    checks = {
        "gene_match": gene_match,
        "transcript_match": transcript_match,
        "hgvs_match": hgvs_match
    }

    if all(checks.values()):
        return {
            "status": "MATCH_ON_AVAILABLE_IDENTIFIERS",
            "checks": checks,
            "message": "All checked identifiers match."
        }

    return {
        "status": "MISMATCH",
        "checks": checks,
        "message": "One or more identifiers do not match."
    }


if __name__ == "__main__":

    report = {
        "gene": "BRCA1",
        "transcript": "NM_007294.4",
        "hgvs_c": "c.439T>G"
    }

    clinvar_record = {
        "gene": "BRCA1",
        "transcripts": ["NM_007294.4"],
        "hgvs": ["NM_007294.4:c.439T>G"]
    }

    result = check_variant_match(report, clinvar_record)

    print("\nGENEBRIDGE MATCHING RESULT")
    print(result)
