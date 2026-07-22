"""Abstract base class for all document parsers."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ParseResult:
    """Standard output from every parser."""

    def __init__(self):
        self.entities: list[dict] = []       # Raw entity dicts
        self.relationships: list[dict] = []  # Raw relationship dicts
        self.metadata: dict = {}             # Doc-level metadata
        self.raw_text: str = ""              # Full extracted text

    def to_dict(self) -> dict:
        return {
            "entities": self.entities,
            "relationships": self.relationships,
            "metadata": self.metadata,
            "raw_text": self.raw_text,
        }


class BaseParser(ABC):
    """Every document parser must implement this interface."""

    @abstractmethod
    def can_handle(self, filename: str, mime_type: str = "") -> bool:
        """Return True if this parser handles the given file type."""
        ...

    @abstractmethod
    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        """
        Parse the file and return structured entities + relationships.

        Args:
            file_bytes: Raw bytes of the uploaded file.
            filename: Original filename (used for type detection).

        Returns:
            ParseResult containing entities, relationships, metadata, and raw text.
        """
        ...
