#!/usr/bin/env python3
"""
Biomedical NLP & ETL Pipeline CLI Entrypoint.

Usage:
    python pipeline.py --input data/raw/sample_clinical_logs.json --output data/processed/extracted_clinical_data.json
"""

import argparse
import sys
import time
from pathlib import Path

# Add workspace directory to python path if not present
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.pipeline import BiomedicalETLPipeline


def main():
    parser = argparse.ArgumentParser(
        description="Biomedical NLP & ETL Pipeline - Ingest, clean, and extract medication dosages from clinical notes."
    )
    parser.add_argument(
        "-i", "--input",
        type=str,
        default="data/raw/sample_clinical_logs.json",
        help="Path to input raw clinical logs (JSON, CSV, or TXT). Default: data/raw/sample_clinical_logs.json",
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default="data/processed/extracted_clinical_data.json",
        help="Path to save the structured output JSON. Default: data/processed/extracted_clinical_data.json",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable detailed terminal log outputs for each record.",
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    # Ensure safe stdout encoding on Windows
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in {"utf-8", "utf8"}:
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    print("=" * 70)
    print(" [*] BIOMEDICAL NLP & ETL PIPELINE")
    print("=" * 70)
    print(f"[*] Input file  : {input_path}")
    print(f"[*] Output file : {output_path}")

    if not input_path.exists():
        print(f"[!] Error: Input file '{input_path}' does not exist.")
        sys.exit(1)

    start_time = time.time()

    try:
        pipeline = BiomedicalETLPipeline()
        print("\n[1/3] Ingesting clinical text records...")
        raw_logs = pipeline.ingest(input_path)
        print(f"      -> Successfully ingested {len(raw_logs)} raw clinical logs.")

        print("\n[2/3] Cleaning text and extracting medication entities & dosages...")
        processed_records = pipeline.transform(raw_logs)
        total_medications = sum(r.medications_count for r in processed_records)
        print(f"      -> Transformed {len(processed_records)} records.")
        print(f"      -> Extracted {total_medications} structured medication instances.")

        print("\n[3/3] Exporting structured JSON payload...")
        result = pipeline.export_json(processed_records, output_path)
        elapsed = time.time() - start_time
        print(f"      -> Saved output to: {output_path.resolve()}")

        # Display summary table / preview
        print("\n" + "-" * 70)
        print(" SUMMARY OF EXTRACTION RESULTS")
        print("-" * 70)
        for i, rec in enumerate(processed_records, 1):
            pt_str = f" [Patient: {rec.patient_id}]" if rec.patient_id else ""
            print(f" Record #{i} ({rec.record_id}){pt_str} -> {rec.medications_count} medication(s) identified:")
            for med in rec.medications:
                dos = med.dosage
                if dos:
                    dos_str = (
                        f"{dos.amount or ''} {dos.unit or ''}"
                        f"{f' via {dos.route}' if dos.route else ''}"
                        f"{f' ({dos.frequency})' if dos.frequency else ''}"
                    ).strip()
                else:
                    dos_str = "No specific dosage indicated"
                print(f"   - {med.drug_name:<18} | Dosage: {dos_str}")
            if args.verbose:
                print(f"   [Cleaned Text]: {rec.cleaned_text[:120]}...")
            print()

        print("=" * 70)
        print(f" [OK] Pipeline completed successfully in {elapsed:.3f} seconds.")
        print("=" * 70)

    except Exception as e:
        print(f"\n[!] Pipeline execution failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
