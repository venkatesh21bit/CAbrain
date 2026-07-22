"""
Entity Extractor — Regex-based NER for extracting structured entities from raw text.

Extracts:
- Equipment tags (e.g. XV-101, TK-202)
- Pipe specifications (e.g. 4"-NS-4901)
- Dates (various formats)
- Regulatory references (e.g. API 521, ASME B31.3)
- Process parameters (e.g. 150 psi, 200 degC)
- Personnel names (basic heuristic)
"""
from __future__ import annotations

import re
import uuid
from typing import Optional


# --- Regex Patterns ---

# Equipment tags: 1-4 uppercase letters followed by dash and 3-5 digits
EQUIPMENT_TAG_PATTERN = re.compile(
    r'\b([A-Z]{1,4}-\d{3,5})\b'
)

# Pipe specifications: digits + inch mark + dash + 2 uppercase + dash + digits
PIPE_SPEC_PATTERN = re.compile(
    r'\b(\d{1,2}"-[A-Z]{2}-\d{3,5})\b'
)

# Dates: various formats
DATE_PATTERNS = [
    re.compile(r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b'),                    # DD/MM/YYYY or MM-DD-YY
    re.compile(r'\b(\d{4}[/-]\d{1,2}[/-]\d{1,2})\b'),                      # YYYY-MM-DD
    re.compile(r'\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4})\b', re.IGNORECASE),  # 15 Jan 2025
    re.compile(r'\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})\b', re.IGNORECASE),  # Jan 15, 2025
]

# Regulatory references: standards bodies + numbers
REGULATORY_PATTERN = re.compile(
    r'\b((?:API|ASME|ISO|ANSI|IEC|NFPA|OSHA|IEEE|NEMA|ISA)\s*[\w.-]+(?:\s+[\w.-]+)?)\b',
    re.IGNORECASE
)

# Process parameters: number + unit
PARAMETER_PATTERN = re.compile(
    r'\b(\d+(?:\.\d+)?)\s*(psi|bar|kPa|MPa|psig|barg|degC|degF|'
    r'[Cc]elsius|[Ff]ahrenheit|rpm|gpm|lpm|m3/h|kg/h|lb/h|'
    r'mm|cm|m|in|ft|%|pH)\b',
    re.IGNORECASE
)

# Dimension patterns: e.g. 4"x8"
DIMENSION_PATTERN = re.compile(
    r'\b(\d+(?:\.\d+)?"\s*x\s*\d+(?:\.\d+)?")\b'
)


class EntityExtractor:
    """Extract structured entities from raw text using regex patterns."""

    def extract_all(self, text: str, source_document: str = "") -> list[dict]:
        """Run all extractors and return a flat list of entity dicts."""
        entities = []
        entities.extend(self.extract_equipment_tags(text, source_document))
        entities.extend(self.extract_pipe_specs(text, source_document))
        entities.extend(self.extract_dates(text, source_document))
        entities.extend(self.extract_regulatory_refs(text, source_document))
        entities.extend(self.extract_parameters(text, source_document))
        return entities

    def extract_equipment_tags(self, text: str, source_document: str = "") -> list[dict]:
        """Extract equipment tag IDs like XV-101, TK-202."""
        seen = set()
        entities = []
        for match in EQUIPMENT_TAG_PATTERN.finditer(text):
            tag = match.group(1)
            if tag not in seen:
                seen.add(tag)
                entities.append({
                    "entity_type": "equipment_tag",
                    "id": tag,
                    "label": tag,
                    "properties": {"raw_match": tag},
                    "source_document": source_document,
                })
        return entities

    def extract_pipe_specs(self, text: str, source_document: str = "") -> list[dict]:
        """Extract pipe specifications like 4"-NS-4901."""
        seen = set()
        entities = []
        for match in PIPE_SPEC_PATTERN.finditer(text):
            spec = match.group(1)
            if spec not in seen:
                seen.add(spec)
                entities.append({
                    "entity_type": "pipeline",
                    "id": spec,
                    "label": spec,
                    "properties": {"raw_match": spec, "spec_type": "pipe_specification"},
                    "source_document": source_document,
                })
        return entities

    def extract_dates(self, text: str, source_document: str = "") -> list[dict]:
        """Extract dates in various formats."""
        seen = set()
        entities = []
        for pattern in DATE_PATTERNS:
            for match in pattern.finditer(text):
                date_str = match.group(1)
                if date_str not in seen:
                    seen.add(date_str)

                    # Try to determine context from surrounding text
                    start = max(0, match.start() - 50)
                    end = min(len(text), match.end() + 50)
                    context = text[start:end].strip()

                    entities.append({
                        "entity_type": "date",
                        "id": f"date_{date_str}",
                        "label": date_str,
                        "properties": {
                            "date_value": date_str,
                            "context": context,
                        },
                        "source_document": source_document,
                    })
        return entities

    def extract_regulatory_refs(self, text: str, source_document: str = "") -> list[dict]:
        """Extract regulatory references like API 521, ASME B31.3."""
        seen = set()
        entities = []
        for match in REGULATORY_PATTERN.finditer(text):
            ref = match.group(1).strip()
            ref_upper = ref.upper()
            if ref_upper not in seen and len(ref) > 3:
                seen.add(ref_upper)
                entities.append({
                    "entity_type": "regulatory_reference",
                    "id": ref_upper.replace(" ", "_"),
                    "label": ref,
                    "properties": {"standard_id": ref},
                    "source_document": source_document,
                })
        return entities

    def extract_parameters(self, text: str, source_document: str = "") -> list[dict]:
        """Extract process parameters like 150 psi, 200 degC."""
        entities = []
        for match in PARAMETER_PATTERN.finditer(text):
            value = match.group(1)
            unit = match.group(2)
            param_id = f"param_{value}_{unit}"

            # Try to determine what this parameter is for
            start = max(0, match.start() - 60)
            context = text[start:match.start()].strip()

            entities.append({
                "entity_type": "process_parameter",
                "id": param_id,
                "label": f"{value} {unit}",
                "properties": {
                    "value": value,
                    "unit": unit,
                    "context": context,
                },
                "source_document": source_document,
            })
        return entities
