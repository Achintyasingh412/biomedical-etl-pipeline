"""Tests for BiomedicalETLPipeline orchestrator."""

import json
import tempfile
import unittest
from pathlib import Path
import pandas as pd

from src.pipeline import BiomedicalETLPipeline
from src.models import PipelineOutput


class TestBiomedicalETLPipeline(unittest.TestCase):

    def setUp(self):
        self.pipeline = BiomedicalETLPipeline()

    def test_ingest_and_transform_dict_list(self):
        records = [
            {
                "record_id": "TEST-1",
                "patient_id": "P-100",
                "raw_text": "PATIENT TO TAKE AMOXICILLIN 500MG PO BID FOR 7 DAYS.",
            },
            {
                "record_id": "TEST-2",
                "patient_id": "P-200",
                "raw_text": "CONTINUE METFORMIN 500 MG TWICE DAILY.",
            },
        ]
        logs = self.pipeline.ingest(records)
        self.assertEqual(len(logs), 2)

        processed = self.pipeline.transform(logs)
        self.assertEqual(len(processed), 2)
        self.assertEqual(processed[0].record_id, "TEST-1")
        self.assertEqual(processed[0].patient_id, "P-100")
        self.assertGreaterEqual(processed[0].medications_count, 1)
        self.assertEqual(processed[0].medications[0].drug_name, "Amoxicillin")

    def test_ingest_dataframe(self):
        df = pd.DataFrame([
            {"record_id": "DF-1", "patient_id": "P-5", "raw_text": "Lisinopril 10 mg PO once daily."},
            {"record_id": "DF-2", "patient_id": "P-6", "raw_text": "Atorvastatin 20 mg PO QHS."},
        ])
        logs = self.pipeline.ingest(df)
        self.assertEqual(len(logs), 2)
        processed = self.pipeline.transform(logs)
        self.assertEqual(len(processed), 2)
        self.assertEqual(processed[0].medications[0].drug_name, "Lisinopril")
        self.assertEqual(processed[1].medications[0].drug_name, "Atorvastatin")

    def test_end_to_end_json_export(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            input_file = Path(tmpdir) / "test_input.json"
            output_file = Path(tmpdir) / "test_output.json"

            sample_data = [
                {
                    "record_id": "E2E-1",
                    "patient_id": "PT-99",
                    "raw_text": "START PATIENT ON CIPROFLOXACIN 500 MG PO BID FOR UTI.",
                }
            ]
            with open(input_file, "w", encoding="utf-8") as f:
                json.dump(sample_data, f)

            result = self.pipeline.run(input_source=input_file, output_path=output_file)

            self.assertIsInstance(result, PipelineOutput)
            self.assertEqual(result.total_records, 1)
            self.assertEqual(result.total_medications_extracted, 1)
            self.assertTrue(output_file.exists())

            with open(output_file, "r", encoding="utf-8") as f:
                saved_json = json.load(f)

            self.assertEqual(saved_json["pipeline_name"], "Biomedical NLP & ETL Pipeline")
            self.assertEqual(len(saved_json["records"]), 1)
            rec = saved_json["records"][0]
            self.assertEqual(rec["record_id"], "E2E-1")
            self.assertEqual(rec["medications"][0]["drug_name"], "Ciprofloxacin")
            self.assertEqual(rec["medications"][0]["dosage"]["amount"], "500")
            self.assertEqual(rec["medications"][0]["dosage"]["unit"], "mg")


if __name__ == "__main__":
    unittest.main()
