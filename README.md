# Biomedical NLP & ETL Pipeline

A high-performance Python-based Biomedical NLP and ETL pipeline designed to ingest unstructured clinical text logs, normalize irregular formatting/casing using regular expressions, extract structured medication dosages, and export validated JSON payloads.

---

## Architecture Overview

```
biomedical-etl-pipeline/
├── data/
│   ├── raw/
│   │   └── sample_clinical_logs.json      # Sample EHR / clinical progress notes
│   └── processed/
│       └── extracted_clinical_data.json   # Exported structured JSON output
├── src/
│   ├── __init__.py                        # Package exports
│   ├── models.py                          # Pydantic schemas (Raw, Cleaned, Dosage, Output)
│   ├── cleaner.py                         # Regex-driven whitespace and casing normalizer
│   ├── extractor.py                       # Medication & dosage extraction engine
│   └── pipeline.py                        # ETL pipeline orchestrator
├── tests/
│   ├── __init__.py
│   ├── test_cleaner.py                    # Unit tests for text normalization
│   ├── test_extractor.py                  # Unit tests for dosage/frequency parsing
│   └── test_pipeline.py                   # Ingestion, transform, and export tests
├── pipeline.py                            # CLI entry point
├── requirements.txt                       # Dependencies (pandas, spacy, pydantic, pytest)
└── README.md                              # Documentation & reference guide
```

---

## Features

1. **Flexible Ingestion (Extract)**:
   - Ingests raw clinical notes from **JSON**, **CSV** (via `pandas`), **plain text (`.txt`, `.log`)**, or in-memory data structures.
   - Preserves patient identifiers, encounter timestamps, and clinical metadata.

2. **Regex Clinical Text Cleaning (Transform)**:
   - **Whitespace Standardization**: Strips trailing spaces, collapses erratic tabs, normalizes paragraph newlines, and fixes spacing around punctuation.
   - **Dosage Spacing**: Normalizes unit spacing (`500mg` $\rightarrow$ `500 mg`) and decimals (`.5 ml` $\rightarrow$ `0.5 ml`, `10 - 20 mg` $\rightarrow$ `10-20 mg`).
   - **Casing Normalization**: Converts ALL-CAPS or erratic EHR notes into standard sentence case while **strictly preserving clinical acronyms and abbreviations** (`PO`, `IV`, `IM`, `SC`, `BID`, `TID`, `QID`, `PRN`, `BP`, `HR`, `ECG`, `STAT`, `NPO`, etc.).

3. **Medication & Dosage Extraction (NLP & Regex)**:
   - **Drug Name Recognition**: Identifies common prescription drugs and recognizes novel pharmaceuticals via pharmacological suffix stems (`-cillin`, `-statin`, `-olol`, `-pril`, `-sartan`, `-dipine`, `-prazole`, etc.).
   - **Dosage Breakdown**:
     - `amount`: Numeric strength or range (`500`, `10-20`, `0.5`).
     - `unit`: Measurement unit (`mg`, `mcg`, `ml`, `g`, `units`, `tablets`, `puffs`, etc.).
     - `route`: Standardized route (`Oral (PO)`, `Intravenous (IV)`, `Subcutaneous (SC)`, `Inhalation`, etc.).
     - `frequency`: Normalized dosing schedule (`Once daily (QD)`, `Twice daily (BID)`, `Three times daily (TID)`, `As needed (PRN)`, `Every 4 hours (Q4H)`, `At bedtime (QHS)`, etc.).
     - `raw_mention`: Preserves original source text span.
   - **spaCy Integration**: Supports spaCy tokenization and linguistic entity matching with built-in zero-dependency regex fallback.

4. **Structured JSON Export (Load)**:
   - Exports typed, validated records adhering to Pydantic schemas with batch summary statistics.

---

## Installation & Setup

### 1. Clone or Open the Repository
```bash
cd biomedical-etl-pipeline
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

*(Optional) Download spaCy English model:*
```bash
python -m spacy download en_core_web_sm
```

---

## Quick Start / CLI Usage

Run the pipeline from the command line:

```bash
# Run with default sample dataset
python pipeline.py

# Specify custom input and output files
python pipeline.py --input data/raw/sample_clinical_logs.json --output data/processed/extracted_clinical_data.json --verbose
```

### Command Line Options
- `-i, --input`: Path to input raw clinical logs (`.json`, `.csv`, `.txt`).
- `-o, --output`: Path to output structured JSON file.
- `-v, --verbose`: Display detailed per-record cleaned text and logs.

---

## Python API Usage

The pipeline can be imported and executed inside existing workflows:

```python
from src.pipeline import BiomedicalETLPipeline

# Initialize pipeline
pipeline = BiomedicalETLPipeline()

# Ingest and process clinical text
raw_note = "PATIENT STARTED ON AMOXICILLIN 500MG PO BID FOR 10 DAYS."
result = pipeline.run(input_source=[{"raw_text": raw_note}])

# Access structured extracted data
for record in result.records:
    print(f"Cleaned Text: {record.cleaned_text}")
    for med in record.medications:
        print(f"Drug: {med.drug_name}")
        print(f"Dosage: {med.dosage.amount} {med.dosage.unit}")
        print(f"Route: {med.dosage.route}")
        print(f"Frequency: {med.dosage.frequency}")
```

---

## Output Schema Example

```json
{
  "pipeline_name": "Biomedical NLP & ETL Pipeline",
  "version": "1.0.0",
  "processed_at": "2026-08-29T17:30:00.000000+00:00",
  "total_records": 1,
  "total_medications_extracted": 1,
  "records": [
    {
      "record_id": "REC-1001",
      "patient_id": "PT-4821",
      "timestamp": "2026-08-25T08:30:00Z",
      "original_text": "PATIENT PRESENTED WITH ACUTE PHARYNGITIS... START ON AMOXICILLIN 500MG PO BID...",
      "cleaned_text": "Patient presented with acute pharyngitis... Start on Amoxicillin 500 mg PO BID...",
      "medications_count": 1,
      "medications": [
        {
          "drug_name": "Amoxicillin",
          "dosage": {
            "amount": "500",
            "unit": "mg",
            "frequency": "Twice daily (BID)",
            "route": "Oral (PO)",
            "raw_mention": "Amoxicillin 500 mg PO BID"
          },
          "confidence": 0.95
        }
      ],
      "metadata": {
        "department": "Urgent Care"
      }
    }
  ]
}
```

---

## Running Tests

Execute unit and integration tests using `pytest` or `unittest`:

```bash
# Using pytest
pytest tests/ -v

# Using Python standard unittest
python -m unittest discover -s tests -v
```
