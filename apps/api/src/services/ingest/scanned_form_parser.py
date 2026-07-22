"""
Scanned Form Parser — extracts text from scanned images (TIFF, JPG, PNG)
using PaddleOCR with full-page detection (det=True).
"""
from __future__ import annotations

import io
import os

from . import BaseParser, ParseResult


class ScannedFormParser(BaseParser):
    """Parse scanned document images using PaddleOCR."""

    SUPPORTED_EXTENSIONS = {".tiff", ".tif", ".jpg", ".jpeg", ".png", ".bmp"}

    def can_handle(self, filename: str, mime_type: str = "") -> bool:
        ext = os.path.splitext(filename)[1].lower()
        # Only handle images that are NOT P&IDs
        # The PIDParser has higher priority; this is the fallback
        return ext in self.SUPPORTED_EXTENSIONS

    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        result = ParseResult()
        result.metadata = {"filename": filename, "doc_type": "scanned_form"}

        try:
            from paddleocr import PaddleOCR
            from PIL import Image
            import numpy as np

            image = Image.open(io.BytesIO(file_bytes)).convert("RGB")
            img_np = np.array(image)

            ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
            results = ocr.ocr(img_np, cls=True)

            texts = []
            if results and results[0]:
                for line in results[0]:
                    if line and len(line) >= 2:
                        text = line[1][0]
                        confidence = line[1][1]
                        bbox = line[0]
                        texts.append(text)

                        # Store each detected text block as raw entity data
                        result.entities.append({
                            "entity_type": "text_block",
                            "id": f"text_{len(result.entities)}",
                            "label": text,
                            "properties": {
                                "confidence": float(confidence),
                                "bbox": bbox,
                            },
                        })

            result.raw_text = " ".join(texts)
            result.metadata["text_blocks"] = len(texts)
            result.metadata["image_size"] = [image.width, image.height]

        except ImportError:
            print("[ScannedFormParser] PaddleOCR not installed.")
        except Exception as e:
            print(f"[ScannedFormParser] Error: {e}")

        return result
