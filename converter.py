
import pymupdf
import json
import re
import argparse
from pathlib import Path
from datetime import datetime, timezone


# ============================================================
# GENEBRIDGE - GENERIC GENETIC REPORT PDF TO JSON CONVERTER
# ============================================================

SCHEMA_VERSION = "1.0"


def normalize_text(text):
    """Normalize whitespace without changing the original source."""
    return re.sub(r"\s+", " ", text or "").strip()


def clean_value(value):
    """Clean an extracted field."""
    if value is None:
        return None

    value = normalize_text(value)
    return value if value else None


def extract_first(text, patterns):
    """Try multiple patterns and return the first captured value."""
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            value = clean_value(match.group(1))

            if value:
                return value

    return None


def extract_all(text, pattern):
    """Extract all non-empty matches for a pattern."""
    matches = re.findall(pattern, text, re.IGNORECASE)

    return [
        clean_value(match)
        for match in matches
        if clean_value(match)
    ]


# ------------------------------------------------------------
# 1. PDF TEXT EXTRACTION
# ------------------------------------------------------------

def extract_pdf_text(pdf_path):
    """Extract text and page-level information from a PDF."""

    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    pages = []
    full_text_parts = []

    with pymupdf.open(pdf_path) as document:

        for page_number, page in enumerate(document, start=1):

            page_text = page.get_text("text")

            pages.append({
                "page_number": page_number,
                "original_text": page_text
            })

            full_text_parts.append(page_text)

    full_text = "\n".join(full_text_parts)

    if not full_text.strip():
        raise ValueError(
            "No selectable text found. This may be a scanned PDF "
            "and require OCR."
        )

    return pages, full_text


# ------------------------------------------------------------
# 2. REPORT METADATA
# ------------------------------------------------------------

def extract_report_metadata(text):

    patterns = {
        "report_id": [
            r"(?:Report ID|Report Number|Accession Number)\s*[:#]?\s*([A-Z0-9_-]+)"
        ],
        "report_status": [
            r"(?:Report Status|Status)\s*:\s*([A-Za-z -]+)"
        ],
        "report_date": [
            r"(?:Report Date|Date of Report|Issued Date|Reported)\s*:\s*([0-9A-Za-z/-]+)"
        ],
        "laboratory": [
            r"(?:Performing Lab|Laboratory|Lab Name|Performing Laboratory)\s*:\s*([^\n]+)"
        ],
    }

    return {
        field: extract_first(text, field_patterns)
        for field, field_patterns in patterns.items()
    }


# ------------------------------------------------------------
# 3. PATIENT INFORMATION
# ------------------------------------------------------------

def extract_patient_information(text):

    dob_age_match = re.search(
        r"DOB\s*/\s*Age\s*:\s*([0-9/-]+)\s*/\s*(\d+\s*Y)",
        text,
        re.IGNORECASE
    )

    date_of_birth = None
    age = None

    if dob_age_match:
        date_of_birth = dob_age_match.group(1)
        age = dob_age_match.group(2)

    else:
        date_of_birth = extract_first(
            text,
            [
                r"(?:Date of Birth|DOB|Birth Date)\s*:\s*([0-9A-Za-z/-]+)"
            ]
        )

        age = extract_first(
            text,
            [
                r"(?:Age)\s*:\s*(\d+\s*(?:years?|yrs?|Y)?)"
            ]
        )

    patterns = {
        "name": [
            r"(?:Patient Name|Name of Patient|Patient)\s*:\s*([^\n]+)"
        ],
        "medical_record_number": [
            r"(?:MRN|Medical Record Number|Patient ID)\s*:\s*([A-Z0-9_-]+)"
        ],
    }

    patient = {
        field: extract_first(text, field_patterns)
        for field, field_patterns in patterns.items()
    }

    patient["date_of_birth"] = date_of_birth
    patient["age"] = age

    patient["sex"] = extract_first(
        text,
        [
            r"(?:Sex|Gender)\s*:\s*(Male|Female|Other|Unknown|M|F)"
        ]
    )

    return patient


# ------------------------------------------------------------
# 4. SPECIMEN AND TEST INFORMATION
# ------------------------------------------------------------

def extract_test_information(text):

    patterns = {
        "specimen_type": [
            r"(?:Specimen Type|Sample Type|Specimen)\s*:\s*([^\n]+)"
        ],
        "collection_date": [
            r"(?:Collection Date|Collected Date|Date Collected|Collected)\s*:\s*([0-9A-Za-z/-]+)"
        ],
        "test_ordered": [
            r"(?:Test Ordered|Test Name|Test Performed)\s*:\s*([^\n]+)"
        ],
        "genome_build": [
            r"(?:Reference Genome Build|Genome Build)\s*:\s*(GRCh\d+|hg\d+)"
        ],
    }

    return {
        field: extract_first(text, field_patterns)
        for field, field_patterns in patterns.items()
    }

# ------------------------------------------------------------
# 5. VARIANT EXTRACTION - TABLE-AWARE VERSION
# ------------------------------------------------------------

def extract_variants(text):

    variants = []

    # Isolate the detailed variant table.
    # This prevents unrelated clinical interpretation text
    # from being mistaken for variant-level information.

    section_match = re.search(
        r"4\.\s*Detailed Variant Table(.*?)"
        r"5\.\s*Evidence Review",
        text,
        re.IGNORECASE | re.DOTALL
    )

    if not section_match:
        return variants

    table_text = section_match.group(1)

    lines = [
        line.strip()
        for line in table_text.splitlines()
        if line.strip()
    ]

    hgvs_pattern = re.compile(
        r"(?P<transcript>NM_\d+(?:\.\d+)?|NR_\d+(?:\.\d+)?)"
        r"\s*:\s*"
        r"(?P<hgvs_c>c\.[A-Za-z0-9_>*+\-=?]+)",
        re.IGNORECASE
    )

    coordinate_pattern = re.compile(
        r"chr(?:[0-9]{1,2}|X|Y|M|MT):\d+(?:[-_]\d+)?",
        re.IGNORECASE
    )

    classification_values = {
        "vus",
        "variant of uncertain significance",
        "pathogenic",
        "likely pathogenic",
        "likely benign",
        "benign"
    }

    for index, line in enumerate(lines):

        match = hgvs_pattern.search(line)

        if not match:
            continue

        transcript = match.group("transcript")
        hgvs_c = match.group("hgvs_c")

        # Gene is normally the preceding table entry.
        gene = None

        if index > 0:
            previous_line = lines[index - 1]

            if re.fullmatch(
                r"[A-Z][A-Z0-9-]{1,14}",
                previous_line
            ):
                gene = previous_line

        # Collect the current variant row's lines.
        # Stop before another variant expression.
        row_lines = [line]

        for next_line in lines[index + 1:index + 9]:

            if hgvs_pattern.search(next_line):
                break

            row_lines.append(next_line)

        row_text = " ".join(row_lines)

        # Protein HGVS.
        protein_match = re.search(
            r"p\.[A-Za-z0-9_>*+\-=?]+",
            row_text,
            re.IGNORECASE
        )

        hgvs_p = (
            protein_match.group(0)
            if protein_match
            else None
        )

        # Genomic coordinate.
        coordinate_match = coordinate_pattern.search(row_text)

        genomic_coordinate = (
            coordinate_match.group(0)
            if coordinate_match
            else None
        )

        # Extract individual table values.
        zygosity = None
        inheritance = None
        classification = None

        for row_line in row_lines:

            normalized_line = row_line.strip().lower()

            if normalized_line in {
                "het",
                "hom",
                "heterozygous",
                "homozygous",
                "hemizygous"
            }:
                zygosity = row_line

            elif normalized_line in {
                "ad",
                "ar",
                "xl",
                "x-linked",
                "autosomal dominant",
                "autosomal recessive"
            }:
                inheritance = row_line

            elif normalized_line in classification_values:
                classification = row_line

        variant = {
            "gene": gene,
            "transcript": transcript,
            "hgvs_c": hgvs_c,
            "hgvs_p": hgvs_p,
            "genomic_coordinate": genomic_coordinate,
            "zygosity": zygosity,
            "inheritance": inheritance,
            "classification": classification,
            "source_context": row_text,
            "extraction_status": (
                "CANDIDATE_EXTRACTED"
                if all([
                    gene,
                    transcript,
                    hgvs_c,
                    classification
                ])
                else "PARTIAL"
            )
        }

        duplicate = any(
            existing["transcript"] == transcript
            and existing["hgvs_c"] == hgvs_c
            for existing in variants
        )

        if not duplicate:
            variants.append(variant)

    return variants

# ------------------------------------------------------------
# 6. REPORT SUMMARY
# ------------------------------------------------------------

def extract_summary(text):

    def extract_section(start_pattern, end_pattern):
        match = re.search(
            start_pattern + r"\s*:?\s*(.*?)" + end_pattern,
            text,
            re.IGNORECASE | re.DOTALL
        )

        if not match:
            return None

        value = re.sub(r"\s+", " ", match.group(1)).strip()

        return value if value else None

    return {
        "result_summary": extract_section(
            r"(?:Result Summary|Summary of Results)",
            r"(?=\s*(?:Primary Findings|Secondary Findings|\d+\.)|\Z)"
        ),

        "primary_findings": extract_section(
            r"Primary Findings",
            r"(?=\s*(?:Secondary Findings|\d+\.)|\Z)"
        ),

        "secondary_findings": extract_section(
            r"Secondary Findings",
            r"(?=\s*\d+\.|\Z)"
        )
    }

# ------------------------------------------------------------
# 7. SOURCE PAGE MAPPING
# ------------------------------------------------------------

def find_source_pages(value, pages):

    if not value:
        return []

    normalized_value = normalize_text(value).lower()
    found_pages = []

    for page in pages:

        page_text = normalize_text(
            page["original_text"]
        ).lower()

        if normalized_value in page_text:
            found_pages.append(page["page_number"])

    return found_pages


# ------------------------------------------------------------
# 8. EXTRACTION AUDIT
# ------------------------------------------------------------

def build_audit(report, pages):

    missing_fields = []

    for section in [
        "report_metadata",
        "patient",
        "test_information"
    ]:

        for field, value in report[section].items():

            if value is None:
                missing_fields.append(f"{section}.{field}")

    if not report["variants"]:
        missing_fields.append("variants")

    return {
        "missing_fields": missing_fields,
        "variant_count": len(report["variants"]),
        "page_count": len(pages),
        "verification_status": "REQUIRES_REVIEW",
        "note": (
            "Automated extraction is not clinical validation. "
            "All extracted values must be checked against the "
            "original laboratory report."
        )
    }


# ------------------------------------------------------------
# 9. MAIN CONVERSION FUNCTION
# ------------------------------------------------------------

def convert_pdf_to_json(pdf_path, output_path=None):

    pages, full_text = extract_pdf_text(pdf_path)

    normalized_text = normalize_text(full_text)

    report = {
        "schema_version": SCHEMA_VERSION,
        "source_file": Path(pdf_path).name,
        "extraction_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "report_metadata": extract_report_metadata(full_text),

        "patient": extract_patient_information(full_text),

        "test_information": extract_test_information(full_text),

        "variants": extract_variants(full_text),

        "summary": extract_summary(full_text),

        "source_pages": pages
    }

    # Source page references for each extracted variant.
    for variant in report["variants"]:

        variant["source_pages"] = find_source_pages(
            variant["hgvs_c"],
            pages
        )

    report["extraction_audit"] = build_audit(
        report,
        pages
    )

    if output_path:

        output_path = Path(output_path)
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as output_file:

            json.dump(
                report,
                output_file,
                indent=4,
                ensure_ascii=False
            )

    return report


# ------------------------------------------------------------
# 10. COMMAND LINE INTERFACE
# ------------------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="Convert genetic laboratory PDF reports to JSON."
    )

    parser.add_argument(
        "input_pdf",
        help="Path to the input PDF report."
    )

    parser.add_argument(
        "-o",
        "--output",
        help="Path for the output JSON file."
    )

    args = parser.parse_args()

    input_path = Path(args.input_pdf)

    output_path = (
        Path(args.output)
        if args.output
        else Path("output_json") / f"{input_path.stem}.json"
    )

    try:
        report = convert_pdf_to_json(input_path, output_path)

        print("\n========== GENEBRIDGE EXTRACTION RESULTS ==========")

        print("\nREPORT INFORMATION")
        print(json.dumps(report["report_metadata"], indent=4))

        print("\nPATIENT INFORMATION")
        print(json.dumps(report["patient"], indent=4))

        print("\nTEST INFORMATION")
        print(json.dumps(report["test_information"], indent=4))

        print("\nVARIANT INFORMATION")
        print(json.dumps(report["variants"], indent=4))

        print("\nREPORT SUMMARY")
        print(json.dumps(report["summary"], indent=4))

        print("\nEXTRACTION AUDIT")
        print(json.dumps(report["extraction_audit"], indent=4))

        print("\n===================================================")
        print("Output saved to:", output_path)

    except Exception as error:
        print("\nEXTRACTION FAILED")
        print("Reason:", str(error))


if __name__ == "__main__":
    main()

