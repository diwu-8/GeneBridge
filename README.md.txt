# GeneBridge PDF-to-JSON Converter

## Overview

The PDF-to-JSON converter extracts structured information from genetic laboratory reports and converts it into JSON format for downstream processing.

## Features

- PDF text extraction using PyMuPDF.
- Report metadata extraction.
- Patient information extraction.
- Test and specimen information extraction.
- Genetic variant extraction.
- HGVS coding and protein notation extraction.
- Clinical classification extraction.
- Report summary and findings extraction.
- Extraction audit identifying missing fields.

## Requirements

- Python 3.10 or later
- PyMuPDF 1.28.2

## Installation

Install dependencies:

```bash
py -m pip install -r requirements.txt
```

## Usage

Run the converter from the project directory:

```bash
py converter.py "path/to/input.pdf"
```

The extracted structured JSON is saved to the output directory specified by the converter.

## Output

The JSON contains:

- Report metadata
- Patient information
- Test information
- Variant information
- Report summary
- Extraction audit

## Limitations

- Currently tested against one synthetic genetic laboratory report format.
- Scanned PDFs requiring OCR are not currently supported.
- Extraction accuracy depends on PDF text structure and formatting.
- Automated extraction does not constitute clinical interpretation or validation.
- Extracted values require verification against the original report.

## Integration

The converter is intended to provide structured JSON input for downstream GeneBridge processing modules.