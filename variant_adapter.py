"""Converts variant_extractor output into the format variant_matcher expects."""

from variant_matcher import check_variant_match


def to_matcher_records(variant):
    """Return one matcher record per gene in an extracted variant."""
    transcripts = []
    hgvs = []

    for expression in variant.get("hgvs_expressions", []):
        transcript = expression.get("transcript")
        change = expression.get("change")
        full = expression.get("full_hgvs")

        if transcript and transcript not in transcripts:
            transcripts.append(transcript)

        # Keep the transcript prefix, so a change on one transcript
        # can't be mistaken for the same change on another.
        if transcript and change:
            hgvs.append(f"{transcript}:{change}")
        elif full:
            hgvs.append(full)

    # A variant with no gene still gives one record (reported as incomplete).
    genes = variant.get("genes") or [None]

    return [
        {"gene": gene, "transcripts": transcripts, "hgvs": hgvs}
        for gene in genes
    ]


def match_extracted_variant(report, variant):
    """Match a report against one extracted variant, trying each gene."""
    results = [
        check_variant_match(report, record)
        for record in to_matcher_records(variant)
    ]

    for result in results:
        if result["status"] == "MATCH_ON_AVAILABLE_IDENTIFIERS":
            return result

    return results[0]
