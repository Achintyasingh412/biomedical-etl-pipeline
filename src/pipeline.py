"""Core Biomedical NLP & ETL Pipeline Engine."""

from __future__ import annotations
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from src.cleaner import ClinicalTextCleaner
from src.extractor import MedicationDosageExtractor
from src.models import (
    PipelineOutput,
    ProcessedClinicalRecord,
    RawClinicalLog,
)


class BiomedicalETLPipeline:
    """End-to-end Extract, Transform, and Load (ETL) pipeline for clinical text logs."""

    def __init__(
        self,
        cleaner: Optional[ClinicalTextCleaner] = None,
        extractor: Optional[MedicationDosageExtractor] = None,
        spacy_model: Optional[str] = None,
    ):
        self.cleaner = cleaner or ClinicalTextCleaner(preserve_acronyms=True)
        self.extractor = extractor or MedicationDosageExtractor(spacy_model=spacy_model)

    def ingest(self, source: Union[str, Path, List[Dict[str, Any]], pd.DataFrame]) -> List[RawClinicalLog]:
        """Ingests raw clinical text logs from files (JSON, CSV, TXT), DataFrames, or Python objects."""
        logs: List[RawClinicalLog] = []

        if isinstance(source, list):
            for item in source:
                if isinstance(item, RawClinicalLog):
                    logs.append(item)
                elif isinstance(item, dict):
                    logs.append(
                        RawClinicalLog(
                            record_id=item.get("record_id") or str(uuid.uuid4())[:8],
                            patient_id=item.get("patient_id"),
                            timestamp=item.get("timestamp"),
                            raw_text=item.get("raw_text") or item.get("text") or item.get("note") or "",
                            metadata=item.get("metadata", {}),
                        )
                    )
                elif isinstance(item, str):
                    logs.append(
                        RawClinicalLog(
                            record_id=str(uuid.uuid4())[:8],
                            raw_text=item,
                        )
                    )

        elif isinstance(source, pd.DataFrame):
            for _, row in source.iterrows():
                logs.append(
                    RawClinicalLog(
                        record_id=str(row.get("record_id") or str(uuid.uuid4())[:8]),
                        patient_id=str(row.get("patient_id")) if "patient_id" in row else None,
                        timestamp=str(row.get("timestamp")) if "timestamp" in row else None,
                        raw_text=str(row.get("raw_text") or row.get("text") or row.get("note") or ""),
                        metadata={k: v for k, v in row.items() if k not in ["record_id", "patient_id", "timestamp", "raw_text", "text", "note"]},
                    )
                )

        elif isinstance(source, (str, Path)):
            path = Path(source)
            if not path.exists():
                raise FileNotFoundError(f"Input source file not found: {source}")

            suffix = path.suffix.lower()
            if suffix == ".json":
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return self.ingest(data)
                    elif isinstance(data, dict) and "records" in data:
                        return self.ingest(data["records"])
                    elif isinstance(data, dict):
                        return self.ingest([data])
            elif suffix == ".csv":
                df = pd.read_csv(path)
                return self.ingest(df)
            elif suffix in {".txt", ".log"}:
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                    # If multiple entries separated by double newline or headers
                    chunks = [c.strip() for c in content.split("\n\n") if c.strip()]
                    return self.ingest(chunks)
            else:
                # Default fallback read as text
                with open(path, "r", encoding="utf-8") as f:
                    return self.ingest([f.read()])
        else:
            raise ValueError(f"Unsupported data source type: {type(source)}")

        return logs

    def transform(self, raw_logs: List[RawClinicalLog]) -> List[ProcessedClinicalRecord]:
        """Cleans clinical text and extracts structured medication dosage entities."""
        processed_records: List[ProcessedClinicalRecord] = []

        for log in raw_logs:
            # 1. Clean and normalize raw text
            cleaned_text = self.cleaner.clean(log.raw_text)

            # 2. Extract structured medications & dosages
            medications = self.extractor.extract_medications(cleaned_text)

            # 3. Create structured record
            rec_id = log.record_id or f"REC-{uuid.uuid4().hex[:6].upper()}"
            processed_rec = ProcessedClinicalRecord(
                record_id=rec_id,
                patient_id=log.patient_id,
                timestamp=log.timestamp,
                original_text=log.raw_text,
                cleaned_text=cleaned_text,
                medications_count=len(medications),
                medications=medications,
                metadata=log.metadata,
            )
            processed_records.append(processed_rec)

        return processed_records

    def export_json(
        self,
        records: List[ProcessedClinicalRecord],
        output_path: Union[str, Path],
        indent: int = 2,
    ) -> PipelineOutput:
        """Serializes processed records into a structured JSON file."""
        total_meds = sum(r.medications_count for r in records)
        now_iso = datetime.now(timezone.utc).isoformat()

        pipeline_output = PipelineOutput(
            pipeline_name="Biomedical NLP & ETL Pipeline",
            version="1.0.0",
            processed_at=now_iso,
            total_records=len(records),
            total_medications_extracted=total_meds,
            records=records,
        )

        out_path = Path(output_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(pipeline_output.model_dump(), f, indent=indent, ensure_ascii=False)

        return pipeline_output

    def run(
        self,
        input_source: Union[str, Path, List[Dict[str, Any]], pd.DataFrame],
        output_path: Optional[Union[str, Path]] = None,
    ) -> PipelineOutput:
        """Executes full ETL cycle: Ingest -> Transform (Clean + NLP Extract) -> Export."""
        raw_logs = self.ingest(input_source)
        processed_records = self.transform(raw_logs)

        if output_path:
            return self.export_json(processed_records, output_path)

        total_meds = sum(r.medications_count for r in processed_records)
        return PipelineOutput(
            pipeline_name="Biomedical NLP & ETL Pipeline",
            version="1.0.0",
            processed_at=datetime.now(timezone.utc).isoformat(),
            total_records=len(processed_records),
            total_medications_extracted=total_meds,
            records=processed_records,
        )
