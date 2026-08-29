"""Pydantic data models for Biomedical NLP and ETL pipeline."""

from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DosageInfo(BaseModel):
    """Structured dosage information extracted from clinical note."""
    amount: Optional[str] = Field(
        default=None,
        description="Numeric dosage amount or range (e.g. '500', '0.5', '1-2')",
    )
    unit: Optional[str] = Field(
        default=None,
        description="Standardized unit of measurement (e.g. 'mg', 'mcg', 'ml', 'units')",
    )
    frequency: Optional[str] = Field(
        default=None,
        description="Dosing schedule/frequency (e.g. 'once daily', 'twice daily', 'PRN')",
    )
    route: Optional[str] = Field(
        default=None,
        description="Administration route (e.g. 'oral', 'IV', 'subcutaneous')",
    )
    raw_mention: str = Field(
        default="",
        description="Original text snippet from which dosage details were extracted",
    )


class ExtractedMedication(BaseModel):
    """Individual medication entity and associated dosage attributes."""
    drug_name: str = Field(
        ...,
        description="Standardized or identified name of the medication",
    )
    dosage: Optional[DosageInfo] = Field(
        default=None,
        description="Detailed dosage parameters",
    )
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Extraction confidence score",
    )


class RawClinicalLog(BaseModel):
    """Raw incoming clinical text record."""
    record_id: Optional[str] = Field(
        default=None,
        description="Unique identifier for the note / record",
    )
    patient_id: Optional[str] = Field(
        default=None,
        description="Patient or subject identifier",
    )
    timestamp: Optional[str] = Field(
        default=None,
        description="Timestamp or log date of clinical encounter",
    )
    raw_text: str = Field(
        ...,
        description="Unstructured clinical text log",
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional context, department, doctor ID, etc.",
    )


class ProcessedClinicalRecord(BaseModel):
    """Cleaned and enriched clinical record with extracted medication entities."""
    record_id: str = Field(
        ...,
        description="Unique identifier for the record",
    )
    patient_id: Optional[str] = Field(
        default=None,
        description="Patient identifier",
    )
    timestamp: Optional[str] = Field(
        default=None,
        description="Encounter timestamp",
    )
    original_text: str = Field(
        ...,
        description="Raw input clinical note",
    )
    cleaned_text: str = Field(
        ...,
        description="Normalized and sanitized clinical text",
    )
    medications_count: int = Field(
        default=0,
        description="Total medication entities identified",
    )
    medications: List[ExtractedMedication] = Field(
        default_factory=list,
        description="List of extracted medications with dosage information",
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Pass-through and ETL metadata",
    )


class PipelineOutput(BaseModel):
    """Batch output format for the ETL pipeline."""
    pipeline_name: str = Field(
        default="Biomedical NLP & ETL Pipeline",
        description="Pipeline identifier",
    )
    version: str = Field(
        default="1.0.0",
        description="Pipeline version",
    )
    processed_at: str = Field(
        ...,
        description="ISO-8601 timestamp of batch execution",
    )
    total_records: int = Field(
        ...,
        description="Total number of clinical logs processed",
    )
    total_medications_extracted: int = Field(
        ...,
        description="Total number of medication entities extracted",
    )
    records: List[ProcessedClinicalRecord] = Field(
        default_factory=list,
        description="Processed and enriched clinical records",
    )
