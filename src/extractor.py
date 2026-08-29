"""Medication and dosage extraction engine using regular expressions and optional spaCy NLP."""

from __future__ import annotations
import re
from typing import Dict, List, Optional, Tuple, Set

from src.models import DosageInfo, ExtractedMedication

# Optional spaCy import
try:
    import spacy
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False


class MedicationDosageExtractor:
    """Extracts medication names, strengths, dosages, routes, and frequencies from clinical text."""

    # Common pharmaceutical drug name suffixes (stem-based recognition)
    DRUG_SUFFIXES = (
        "cillin", "statin", "olol", "pril", "sartan", "artan", "zosin", "dipine",
        "mycin", "micin", "cycline", "floxacin", "tidine", "prazole", "pam",
        "lam", "semide", "mide", "zone", "asone", "olone", "vir", "navir",
        "mab", "nib", "gliptin", "glitazone", "oxetine", "triptan", "dronate",
        "parin", "curium", "onium", "kiren", "lukast", "afil"
    )

    # Common generic & brand medication catalog
    COMMON_MEDICATIONS = {
        "acetaminophen", "tylenol", "paracetamol", "ibuprofen", "advil", "motrin",
        "aspirin", "naproxen", "aleve", "morphine", "fentanyl", "oxycodone",
        "hydrocodone", "tramadol", "codeine", "hydromorphone", "dilaudid",
        "amoxicillin", "augmentin", "ampicillin", "penicillin", "azithromycin",
        "zithromax", "clarithromycin", "ciprofloxacin", "cipro", "levofloxacin",
        "levaquin", "doxycycline", "cephalexin", "keflex", "ceftriaxone",
        "rocephin", "vancomycin", "metronidazole", "flagyl", "clindamycin",
        "lisinopril", "prinivil", "zestril", "losartan", "cozaar", "valsartan",
        "diovan", "amlodipine", "norvasc", "metoprolol", "lopressor", "toprol",
        "atenolol", "carvedilol", "coreg", "hydrochlorothiazide", "hctz",
        "furosemide", "lasix", "spironolactone", "aldactone", "atorvastatin",
        "lipitor", "simvastatin", "zocor", "rosuvastatin", "crestor", "pravastatin",
        "metformin", "glucophage", "glipizide", "glimepiride", "insulin",
        "lantus", "humalog", "novolog", "levemir", "empagliflozin", "jardiance",
        "sitagliptin", "januvia", "semaglutide", "ozempic", "rybelsus",
        "omeprazole", "prilosec", "pantoprazole", "protonix", "esomeprazole",
        "nexium", "famotidine", "pepcid", "ranitidine", "zantac", "ondansetron",
        "zofran", "promethazine", "phenergan", "metoclopramide", "reglan",
        "levothyroxine", "synthroid", "prednisone", "methylprednisolone",
        "medrol", "dexamethasone", "decadron", "hydrocortisone",
        "albuterol", "ventolin", "proair", "fluticasone", "flonase", "flovent",
        "budesonide", "symbicort", "advair", "montelukast", "singulair",
        "ipratropium", "atrovent", "tiotropium", "spiriva",
        "sertraline", "zoloft", "fluoxetine", "prozac", "escitalopram", "lexapro",
        "citalopram", "celexa", "duloxetine", "cymbalta", "venlafaxine", "effexor",
        "gabapentin", "neurontin", "pregabalin", "lyrica", "alprazolam", "xanax",
        "lorazepam", "ativan", "clonazepam", "klonopin", "diazepam", "valium",
        "zolpidem", "ambien", "trazodone", "quetiapine", "seroquel",
        "warfarin", "coumadin", "heparin", "enoxaparin", "lovenox", "apixaban",
        "eliquis", "rivaroxaban", "xarelto", "clopidogrel", "plavix"
    }

    # Units matcher regex
    UNITS_PATTERN = r"(?:mg|mcg|µg|g|gm|ml|l|meq|iu|units?|tablets?|tabs?|capsules?|caps?|puffs?|drops?|patches?)"

    # Dosage Amount matcher (e.g. 500, 0.5, 10-20, 1 to 2)
    AMOUNT_PATTERN = r"(?:\d+(?:\.\d+)?(?:\s*(?:-|to)\s*\d+(?:\.\d+)?)?)"

    # Route matcher
    ROUTE_PATTERN = (
        r"(?i)\b(?P<route>PO|by mouth|orally?|oral|IV|intravenous(?:ly)?|IM|intramuscular(?:ly)?|"
        r"SC|SQ|subcutaneous(?:ly)?|SL|sublingual(?:ly)?|PR|rectally?|topical(?:ly)?|"
        r"inhalation|nebulized|nasal|ophthalmic|otic)\b"
    )

    # Frequency pattern
    FREQUENCY_PATTERN = (
        r"(?i)\b(?P<freq>once daily|daily|QD|QAM|QPM|BID|twice daily|twice a day|2x daily|"
        r"TID|three times daily|three times a day|3x daily|QID|four times daily|four times a day|4x daily|"
        r"Q\d+H|every \d+\s*(?:to\s*\d+)?\s*(?:hours?|hrs?)|every other day|QOD|"
        r"PRN|as needed(?: for [a-z\s]+)?|QHS|at bedtime|before meals|after meals|AC|PC|STAT|with meals?)\b"
    )

    def __init__(self, spacy_model: Optional[str] = None):
        """Initializes the extractor with compiled regex and optional spaCy model."""
        self._build_regex_patterns()
        self.nlp = None
        if SPACY_AVAILABLE:
            if spacy_model:
                try:
                    self.nlp = spacy.load(spacy_model)
                except Exception:
                    self.nlp = None
            else:
                try:
                    self.nlp = spacy.blank("en")
                except Exception:
                    self.nlp = None

    # Action / Prescription Verb pattern
    ACTION_VERBS = r"(?:prescribed|prescribe|prescribing|ordered|order|ordering|administered|administer|administering|give|given|gives|giving|started|start|starting|take|takes|taking|took|received|receive|receiving|rx:?)"

    def _build_regex_patterns(self):
        """Pre-compiles extraction patterns for performance and accuracy."""
        # Pattern 1: Drug followed by dosage: [Drug] [Amount] [Unit] [Optional Route] [Optional Frequency]
        # Example: Amoxicillin 500 mg PO BID
        self.drug_dosage_pattern = re.compile(
            rf"(?i)\b(?P<drug>[a-z]{{3,}}(?:-[a-z]+)?)\s+"
            rf"(?P<amount>{self.AMOUNT_PATTERN})\s*"
            rf"(?P<unit>{self.UNITS_PATTERN})"
            rf"(?:\s+(?P<route>PO|by mouth|orally?|oral|IV|intravenous(?:ly)?|IM|intramuscular(?:ly)?|SC|SQ|subcutaneous(?:ly)?|SL|sublingual(?:ly)?|PR|rectally?|topical(?:ly)?|inhalation|nebulized|nasal))?"
            rf"(?:\s+(?P<freq>once daily|daily|QD|QAM|QPM|BID|twice daily|twice a day|2x daily|TID|three times daily|three times a day|3x daily|QID|four times daily|four times a day|4x daily|Q\d+H|every \d+\s*(?:to\s*\d+)?\s*(?:hours?|hrs?)|every other day|QOD|PRN|as needed(?: for [a-z\s]+)?|QHS|at bedtime|with meals?))?",
            re.IGNORECASE
        )

        # Pattern 2: Action / Prescription Verb + Dosage + Drug: Give 10 mg Morphine IV STAT
        self.action_dosage_pattern = re.compile(
            rf"(?i)\b{self.ACTION_VERBS}\s+"
            rf"(?P<amount>{self.AMOUNT_PATTERN})\s*"
            rf"(?P<unit>{self.UNITS_PATTERN})\s+(?:of\s+)?"
            rf"(?P<drug>[a-z]{{3,}}(?:-[a-z]+)?)"
            rf"(?:\s+(?P<route>PO|by mouth|orally?|oral|IV|intravenous(?:ly)?|IM|intramuscular(?:ly)?|SC|SQ|subcutaneous(?:ly)?|SL|sublingual(?:ly)?|PR|rectally?|topical(?:ly)?|inhalation|nebulized|nasal))?"
            rf"(?:\s+(?P<freq>once daily|daily|QD|QAM|QPM|BID|twice daily|twice a day|2x daily|TID|three times daily|three times a day|3x daily|QID|four times daily|four times a day|4x daily|Q\d+H|every \d+\s*(?:to\s*\d+)?\s*(?:hours?|hrs?)|every other day|QOD|PRN|as needed|QHS|at bedtime|STAT|with meals?))?",
            re.IGNORECASE
        )

        # Route and Frequency standalone regex
        self.route_regex = re.compile(self.ROUTE_PATTERN, re.IGNORECASE)
        self.frequency_regex = re.compile(self.FREQUENCY_PATTERN, re.IGNORECASE)

    def is_likely_drug(self, token: str) -> bool:
        """Determines if a word is likely a medication name via lexicon or pharmacological suffix."""
        token_lower = token.strip().lower()

        # Check in common medication catalog
        if token_lower in self.COMMON_MEDICATIONS:
            return True

        # Check pharmacological suffixes (minimum length 4 to avoid false positives)
        if len(token_lower) >= 4 and token_lower.endswith(self.DRUG_SUFFIXES):
            return True

        return False

    def standardize_route(self, route: Optional[str]) -> Optional[str]:
        """Normalizes route text to standard clinical representation."""
        if not route:
            return None
        r = route.strip().upper()
        if r in {"PO", "ORAL", "ORALLY", "BY MOUTH"}:
            return "Oral (PO)"
        if r in {"IV", "INTRAVENOUS", "INTRAVENOUSLY"}:
            return "Intravenous (IV)"
        if r in {"IM", "INTRAMUSCULAR", "INTRAMUSCULARLY"}:
            return "Intramuscular (IM)"
        if r in {"SC", "SQ", "SUBCUTANEOUS", "SUBCUTANEOUSLY"}:
            return "Subcutaneous (SC)"
        if r in {"SL", "SUBLINGUAL", "SUBLINGUALLY"}:
            return "Sublingual (SL)"
        if r in {"PR", "RECTAL", "RECTALLY"}:
            return "Rectal (PR)"
        if "INHAL" in r or "NEBUL" in r:
            return "Inhalation"
        if "TOPIC" in r:
            return "Topical"
        if "NASAL" in r:
            return "Nasal"
        return route.title()

    def standardize_frequency(self, freq: Optional[str]) -> Optional[str]:
        """Normalizes frequency abbreviation to clear description."""
        if not freq:
            return None
        f = freq.strip().upper()
        if f in {"QD", "ONCE DAILY", "DAILY", "Q24H"}:
            return "Once daily (QD)"
        if f in {"BID", "TWICE DAILY", "TWICE A DAY", "2X DAILY", "Q12H"}:
            return "Twice daily (BID)"
        if f in {"TID", "THREE TIMES DAILY", "THREE TIMES A DAY", "3X DAILY", "Q8H"}:
            return "Three times daily (TID)"
        if f in {"QID", "FOUR TIMES DAILY", "FOUR TIMES A DAY", "4X DAILY", "Q6H"}:
            return "Four times daily (QID)"
        if f in {"QHS", "AT BEDTIME"}:
            return "At bedtime (QHS)"
        if f in {"PRN", "AS NEEDED"} or "AS NEEDED" in f:
            return "As needed (PRN)"
        if f == "STAT":
            return "Immediately (STAT)"
        if re.match(r"^Q\d+H$", f):
            return f"Every {f[1:-1]} hours ({f})"
        return freq.strip()

    def extract_medications(self, text: str) -> List[ExtractedMedication]:
        """Extracts structured medications and dosages from input clinical note."""
        if not text:
            return []

        extracted: List[ExtractedMedication] = []
        seen_spans: Set[Tuple[int, int]] = set()

        # Step 1: Pattern 1 - Drug Name followed by Dosage
        for match in self.drug_dosage_pattern.finditer(text):
            drug_raw = match.group("drug")
            if not self.is_likely_drug(drug_raw):
                continue

            span = (match.start(), match.end())
            seen_spans.add(span)

            amount = match.group("amount")
            unit = match.group("unit").lower()
            raw_route = match.group("route")
            raw_freq = match.group("freq")

            # Look ahead slightly in text for route/frequency if not matched in strict regex
            context_end = min(len(text), match.end() + 40)
            context_window = text[match.end():context_end]

            if not raw_route:
                route_m = self.route_regex.search(context_window)
                if route_m and route_m.start() < 25:
                    raw_route = route_m.group("route")

            if not raw_freq:
                freq_m = self.frequency_regex.search(context_window)
                if freq_m and freq_m.start() < 30:
                    raw_freq = freq_m.group("freq")

            dosage_info = DosageInfo(
                amount=amount,
                unit=unit,
                frequency=self.standardize_frequency(raw_freq),
                route=self.standardize_route(raw_route),
                raw_mention=match.group(0).strip(),
            )

            extracted.append(
                ExtractedMedication(
                    drug_name=drug_raw.capitalize(),
                    dosage=dosage_info,
                    confidence=0.95,
                )
            )

        # Step 2: Pattern 2 - Action verb + Dosage + Drug Name
        for match in self.action_dosage_pattern.finditer(text):
            drug_raw = match.group("drug")
            if not self.is_likely_drug(drug_raw):
                continue

            span = (match.start(), match.end())
            # Avoid duplicate extractions overlapping with Pattern 1
            if any(abs(span[0] - s[0]) < 10 for s in seen_spans):
                continue
            seen_spans.add(span)

            amount = match.group("amount")
            unit = match.group("unit").lower()
            raw_route = match.group("route")
            raw_freq = match.group("freq")

            dosage_info = DosageInfo(
                amount=amount,
                unit=unit,
                frequency=self.standardize_frequency(raw_freq),
                route=self.standardize_route(raw_route),
                raw_mention=match.group(0).strip(),
            )

            extracted.append(
                ExtractedMedication(
                    drug_name=drug_raw.capitalize(),
                    dosage=dosage_info,
                    confidence=0.90,
                )
            )

        # Step 3: Check standalone drug mentions without explicit dosage in note
        for drug in self.COMMON_MEDICATIONS:
            pattern = rf"(?i)\b{re.escape(drug)}\b"
            for m in re.finditer(pattern, text):
                m_span = (m.start(), m.end())
                # Check if already covered by an extracted dosage span
                already_covered = any(s[0] <= m_span[0] and m_span[1] <= s[1] + 30 for s in seen_spans)
                if not already_covered:
                    seen_spans.add(m_span)
                    extracted.append(
                        ExtractedMedication(
                            drug_name=drug.capitalize(),
                            dosage=None,
                            confidence=0.75,
                        )
                    )

        return extracted
