"""Tests for MedicationDosageExtractor."""

import unittest
from src.extractor import MedicationDosageExtractor


class TestMedicationDosageExtractor(unittest.TestCase):

    def setUp(self):
        self.extractor = MedicationDosageExtractor()

    def test_extract_single_medication_full_dosage(self):
        text = "Patient prescribed Amoxicillin 500 mg PO BID for 10 days."
        meds = self.extractor.extract_medications(text)
        self.assertGreaterEqual(len(meds), 1)

        amox = next((m for m in meds if m.drug_name == "Amoxicillin"), None)
        self.assertIsNotNone(amox)
        self.assertIsNotNone(amox.dosage)
        self.assertEqual(amox.dosage.amount, "500")
        self.assertEqual(amox.dosage.unit, "mg")
        self.assertEqual(amox.dosage.route, "Oral (PO)")
        self.assertEqual(amox.dosage.frequency, "Twice daily (BID)")

    def test_extract_action_pattern(self):
        text = "Administer 10 mg morphine IV STAT for severe pain."
        meds = self.extractor.extract_medications(text)
        self.assertGreaterEqual(len(meds), 1)

        morph = next((m for m in meds if m.drug_name == "Morphine"), None)
        self.assertIsNotNone(morph)
        self.assertIsNotNone(morph.dosage)
        self.assertEqual(morph.dosage.amount, "10")
        self.assertEqual(morph.dosage.unit, "mg")
        self.assertEqual(morph.dosage.route, "Intravenous (IV)")
        self.assertEqual(morph.dosage.frequency, "Immediately (STAT)")

    def test_extract_multiple_medications(self):
        text = "Increase metformin 1000 mg twice daily. Continue lisinopril 20 mg once daily."
        meds = self.extractor.extract_medications(text)
        drug_names = [m.drug_name for m in meds]
        self.assertIn("Metformin", drug_names)
        self.assertIn("Lisinopril", drug_names)

    def test_extract_dosage_range(self):
        text = "Prednisone 10-20 mg daily as needed for inflammation."
        meds = self.extractor.extract_medications(text)
        pred = next((m for m in meds if m.drug_name == "Prednisone"), None)
        self.assertIsNotNone(pred)
        self.assertEqual(pred.dosage.amount, "10-20")
        self.assertEqual(pred.dosage.unit, "mg")

    def test_pharmacological_suffix_detection(self):
        # Suffix -statin on novel or uncommon compound
        text = "Patient placed on Pitavastatin 4 mg once daily."
        meds = self.extractor.extract_medications(text)
        pitava = next((m for m in meds if "Pitavastatin" in m.drug_name), None)
        self.assertIsNotNone(pitava)
        self.assertEqual(pitava.dosage.amount, "4")
        self.assertEqual(pitava.dosage.unit, "mg")


if __name__ == "__main__":
    unittest.main()
