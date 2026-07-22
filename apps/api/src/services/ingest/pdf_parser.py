"""
PDF Parser — extracts text from digital PDFs using PyMuPDF (fitz).
For scanned PDFs (no extractable text), falls back to PaddleOCR on rendered pages.
"""
from __future__ import annotations

import io
import os

from . import BaseParser, ParseResult


class PDFParser(BaseParser):
    """Parse PDF documents (digital or scanned)."""

    def can_handle(self, filename: str, mime_type: str = "") -> bool:
        ext = os.path.splitext(filename)[1].lower()
        return ext == ".pdf" or mime_type == "application/pdf"

    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        result = ParseResult()
        result.metadata = {"filename": filename, "doc_type": "pdf"}

        try:
            import fitz  # PyMuPDF

            doc = fitz.open(stream=file_bytes, filetype="pdf")
            full_text = ""
            page_count = len(doc)

            for page_num in range(page_count):
                page = doc[page_num]
                text = page.get_text("text")

                if text.strip():
                    full_text += f"\n--- Page {page_num + 1} ---\n{text}"
                else:
                    # Scanned page — render to image and OCR
                    full_text += f"\n--- Page {page_num + 1} (OCR) ---\n"
                    full_text += self._ocr_page(page)

            doc.close()
            result.raw_text = full_text.strip()
            result.metadata["page_count"] = page_count

        except ImportError:
            print("[PDFParser] PyMuPDF (fitz) not installed. Attempting PaddleOCR only...")
            result.raw_text = self._ocr_from_bytes(file_bytes)
        except Exception as e:
            print(f"[PDFParser] Error: {e}")

        return result

    def _ocr_page(self, page) -> str:
        """Render a PDF page to image and OCR it."""
        try:
            from paddleocr import PaddleOCR
            import numpy as np
            from PIL import Image

            pix = page.get_pixmap(dpi=200)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            img_np = np.array(img)

            ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
            results = ocr.ocr(img_np, cls=True)

            texts = []
            if results and results[0]:
                for line in results[0]:
                    if line and len(line) >= 2:
                        texts.append(line[1][0])
            return " ".join(texts)
        except Exception as e:
            print(f"[PDFParser] OCR fallback failed: {e}")
            return ""

    def _ocr_from_bytes(self, file_bytes: bytes) -> str:
        """Last-resort: convert entire PDF to images and OCR."""
        try:
            from pdf2image import convert_from_bytes
            from paddleocr import PaddleOCR
            import numpy as np

            images = convert_from_bytes(file_bytes, dpi=200)
            ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
            texts = []

            for img in images:
                img_np = np.array(img)
                results = ocr.ocr(img_np, cls=True)
                if results and results[0]:
                    for line in results[0]:
                        if line and len(line) >= 2:
                            texts.append(line[1][0])

            return " ".join(texts)
        except Exception as e:
            print(f"[PDFParser] Full OCR fallback failed: {e}")
            return ""
