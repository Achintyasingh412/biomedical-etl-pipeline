"""Clinical text cleaner and regular expression-based normalization engine."""

import re
from typing import List, Set


class ClinicalTextCleaner:
    """Cleans, standardizes, and normalizes unstructured clinical text logs."""

    # Set of unambiguous clinical acronyms, routes, frequencies, and abbreviations to preserve in uppercase
    CLINICAL_ACRONYMS: Set[str] = {
        # Administration routes & instructions
        "PO", "IV", "IM", "SC", "SQ", "SL", "PR",
        "PRN", "BID", "TID", "QID", "QD", "QHS", "QAM", "QPM",
        "Q4H", "Q6H", "Q8H", "Q12H", "Q24H", "STAT", "NPO",
        # Vital signs & Clinical conditions
        "BP", "HR", "RR", "O2", "SPO2", "TEMP", "ECG", "EKG", "EHR", "EMR",
        "CT", "MRI", "CBC", "CMP", "BMP", "BUN", "WBC", "RBC", "HGB", "HCT",
        "PLT", "PTT", "INR", "ICU", "ED", "ER", "PACU", "GI", "GU",
        "ENT", "CNS", "CXR", "COPD", "DM", "HTN", "CHF", "CKD", "ESRD",
        "GERD", "UTI", "URI", "SOB", "CP", "CAD", "DVT", "PE",
        # Patient demographics / Log headers
        "DOB", "MRN", "Y/O", "YO"
    }

    # Units pattern for spacing normalization
    UNITS_REGEX = re.compile(
        r"(?i)\b(?P<val>\d+(?:\.\d+)?)\s*(?P<unit>mg|mcg|µg|g|gm|ml|l|meq|iu|units?|tablets?|tabs?|capsules?|caps?|puffs?|drops?|patches?)\b"
    )

    # Decimal normalization (e.g. .5 mg -> 0.5 mg, (.5) -> (0.5))
    LEADING_DECIMAL_REGEX = re.compile(r"(^|[\s\(\[\{/])\.(\d+)")

    # Dosage range spacing (e.g. 10 - 20 mg -> 10-20 mg)
    RANGE_SPACING_REGEX = re.compile(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)")

    # Divider and separator lines in clinical text logs
    DIVIDER_REGEX = re.compile(r"[-=_*~]{3,}")

    def __init__(self, preserve_acronyms: bool = True):
        self.preserve_acronyms = preserve_acronyms
        # Pre-compile case-insensitive matchers for acronyms
        self._acronym_patterns = {
            acronym: re.compile(rf"\b{re.escape(acronym)}\b", re.IGNORECASE)
            for acronym in self.CLINICAL_ACRONYMS
        }

    def clean_whitespace(self, text: str) -> str:
        """Normalizes irregular whitespace, tabs, and duplicate newlines."""
        if not text:
            return ""

        # Replace non-breaking spaces and other unicode whitespaces
        cleaned = re.sub(r"[\xa0\u200b\u200e\r]", " ", text)

        # Replace divider lines with a clean newline
        cleaned = self.DIVIDER_REGEX.sub("\n", cleaned)

        # Collapse horizontal whitespace (spaces and tabs) to a single space
        cleaned = re.sub(r"[ \t]+", " ", cleaned)

        # Standardize decimal notation before punctuation handling: .5 mg -> 0.5 mg
        cleaned = self.LEADING_DECIMAL_REGEX.sub(r"\g<1>0.\2", cleaned)

        # Remove spaces around newlines
        cleaned = re.sub(r" ?\n ?", "\n", cleaned)

        # Collapse 3+ consecutive newlines to 2 (preserve paragraph breaks)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

        # Fix spacing around punctuation: "word , word" -> "word, word"
        cleaned = re.sub(r"\s+([,;:!?])", r"\1", cleaned)
        cleaned = re.sub(r"\s+\.(?!\d)", ".", cleaned)

        # Ensure a space after punctuation when followed by a letter/digit (not inside decimals/urls)
        cleaned = re.sub(r"([,;:!?])([A-Za-z0-9])", r"\1 \2", cleaned)

        # Standardize dosage ranges: 10 - 20 mg -> 10-20 mg
        cleaned = self.RANGE_SPACING_REGEX.sub(r"\1-\2", cleaned)

        # Standardize unit spacing: 500mg -> 500 mg
        cleaned = self.UNITS_REGEX.sub(r"\g<val> \g<unit>", cleaned)

        return cleaned.strip()

    def normalize_casing(self, text: str) -> str:
        """Normalizes casing across sentences while preserving clinical acronyms."""
        if not text:
            return ""

        # Check if text is predominantly UPPERCASE or erratic
        words = text.split()
        if not words:
            return ""

        # Normalize sentence by sentence
        # Split by sentence boundaries (. ! ? \n)
        def sentence_case_replacer(match: re.Match) -> str:
            sentence = match.group(0)
            if not sentence:
                return sentence
            # Find first alphabetic character and capitalize
            first_letter_match = re.search(r"[A-Za-z]", sentence)
            if first_letter_match:
                idx = first_letter_match.start()
                lower_sentence = sentence.lower()
                return lower_sentence[:idx] + lower_sentence[idx].upper() + lower_sentence[idx + 1:]
            return sentence

        # Transform block into sentence case
        # Matches sentence chunks ending in punctuation or newline or string end
        sentence_pattern = re.compile(r"([^.\n!?]+(?:[.\n!?]+|$))")
        normalized = sentence_pattern.sub(sentence_case_replacer, text)

        # Restore clinical acronyms if enabled
        if self.preserve_acronyms:
            for acronym, pattern in self._acronym_patterns.items():
                normalized = pattern.sub(acronym, normalized)

        return normalized

    def clean(self, text: str) -> str:
        """Executes full cleaning pipeline: whitespace cleanup + casing normalization."""
        if not text:
            return ""

        cleaned = self.clean_whitespace(text)
        cleaned = self.normalize_casing(cleaned)
        # Final pass to ensure unit normalization is preserved in correct casing
        cleaned = self.UNITS_REGEX.sub(
            lambda m: f"{m.group('val')} {m.group('unit').lower() if m.group('unit').upper() not in self.CLINICAL_ACRONYMS else m.group('unit').upper()}",
            cleaned
        )
        return cleaned
