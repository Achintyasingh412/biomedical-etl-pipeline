"""Tests for ClinicalTextCleaner."""

import unittest
from src.cleaner import ClinicalTextCleaner


class TestClinicalTextCleaner(unittest.TestCase):

    def setUp(self):
        self.cleaner = ClinicalTextCleaner(preserve_acronyms=True)

    def test_clean_whitespace_multiple_spaces(self):
        raw = "Patient presented   with fever   and cough ."
        cleaned = self.cleaner.clean_whitespace(raw)
        self.assertEqual(cleaned, "Patient presented with fever and cough.")

    def test_clean_whitespace_excessive_newlines(self):
        raw = "Line 1\n\n\n\n\nLine 2"
        cleaned = self.cleaner.clean_whitespace(raw)
        self.assertEqual(cleaned, "Line 1\n\nLine 2")

    def test_clean_spacing_units(self):
        raw = "Prescribed amoxicillin 500mg PO and ibuprofen 200mg ."
        cleaned = self.cleaner.clean_whitespace(raw)
        self.assertIn("500 mg", cleaned)
        self.assertIn("200 mg", cleaned)

    def test_clean_leading_decimals(self):
        raw = "Administer .5 ml of medication or .25 mg if needed."
        cleaned = self.cleaner.clean_whitespace(raw)
        self.assertIn("0.5 ml", cleaned)
        self.assertIn("0.25 mg", cleaned)

    def test_clean_dosage_ranges(self):
        raw = "Take 10 - 20 mg as required."
        cleaned = self.cleaner.clean_whitespace(raw)
        self.assertIn("10-20 mg", cleaned)

    def test_normalize_casing_all_caps_preserves_acronyms(self):
        raw = "PATIENT GIVEN AMOXICILLIN 500 MG PO BID. ECG NORMAL. BP 120/80."
        cleaned = self.cleaner.clean(raw)
        # Sentence casing should lowercase regular words while keeping PO, BID, ECG, BP
        self.assertTrue(cleaned.startswith("Patient"))
        self.assertIn("PO", cleaned)
        self.assertIn("BID", cleaned)
        self.assertIn("ECG", cleaned)
        self.assertIn("BP", cleaned)

    def test_divider_line_removal(self):
        raw = "NOTE HEADER\n-------------------------\nPatient stable."
        cleaned = self.cleaner.clean(raw)
        self.assertNotIn("-----", cleaned)
        self.assertIn("Patient stable.", cleaned)


if __name__ == "__main__":
    unittest.main()
