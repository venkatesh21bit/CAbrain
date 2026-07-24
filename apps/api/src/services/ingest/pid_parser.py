"""
P&ID Image Parser — wraps the existing Faster R-CNN + YOLOv8 + PaddleOCR + Topology pipeline.

Converts the existing server.py detection pipeline into the standard parser interface
so P&ID images flow through the same ingestion path as PDFs, spreadsheets, etc.
"""
from __future__ import annotations

import io
import os

from PIL import Image

from . import BaseParser, ParseResult


class PIDParser(BaseParser):
    """Parse P&ID images using the existing ML pipeline."""

    SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif"}

    def can_handle(self, filename: str, mime_type: str = "") -> bool:
        ext = os.path.splitext(filename)[1].lower()
        return ext in self.SUPPORTED_EXTENSIONS or mime_type.startswith("image/")

    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        """
        Run the full P&ID pipeline and convert DEXPI output to entities.
        
        NOTE: This imports from the server module lazily to avoid circular imports
        and heavy model loading at import time.
        """
        result = ParseResult()
        result.metadata = {"filename": filename, "doc_type": "pid"}

        try:
            # Lazy import to avoid loading ML models at module level
            import torch
            from torchvision.transforms import functional as F

            # These are loaded as globals in server_inference.py
            import server_inference as srv

            image = Image.open(io.BytesIO(file_bytes)).convert("RGB")
            width, height = image.size

            # Run Faster R-CNN
            img_tensor = F.to_tensor(image).unsqueeze(0).to(srv.device)
            with torch.no_grad():
                predictions = srv.model(img_tensor)[0]

            boxes = predictions["boxes"].cpu().numpy()
            labels = predictions["labels"].cpu().numpy()
            scores = predictions["scores"].cpu().numpy()

            # Build raw detections
            detections = []
            for idx, (box, label, score) in enumerate(zip(boxes, labels, scores)):
                if score < 0.6:
                    continue
                cat_id = int(label) - 1
                raw_name = srv.COCO_CLASSES.get(cat_id, "Unknown")
                clean_name = raw_name.replace('"', '').split('/')[-1]
                group = raw_name.split('/')[0] if '/' in raw_name else "Equipment"

                detections.append({
                    "id": f"det_{idx}",
                    "category": clean_name,
                    "group": group,
                    "confidence": float(score),
                    "raw_bbox": [float(box[0]), float(box[1]), float(box[2]), float(box[3])],
                })

            # Run text extraction
            extracted_texts = []
            if not getattr(srv, "text_extractor", None):
                try:
                    print("Lazy loading TextExtractor...")
                    from text_extractor import TextExtractor
                    import os
                    weight_dir = os.path.join(
                        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))),
                        "PID_Weights-20260721T100513Z-1-001",
                        "PID_Weights"
                    )
                    text_model_path = os.path.join(weight_dir, "yolov8_text_best.pt")
                    srv.text_extractor = TextExtractor(yolo_weights_path=text_model_path)
                except Exception as e:
                    print(f"Failed to lazy load TextExtractor: {e}")
                    
            if getattr(srv, "text_extractor", None):
                extracted_texts = srv.text_extractor.extract_text(image)

            # Associate tags
            import math
            def get_center(bbox):
                return ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)

            import uuid
            for det in detections:
                det_center = get_center(det["raw_bbox"])
                best_text = None
                min_dist = float("inf")
                dist_threshold = max(300, max(width, height) * 0.05)

                for text_obj in extracted_texts:
                    text_center = get_center(text_obj["bbox"])
                    dist = math.hypot(det_center[0] - text_center[0], det_center[1] - text_center[1])
                    if dist < min_dist and dist < dist_threshold:
                        min_dist = dist
                        best_text = text_obj["text"]

                det["tag"] = best_text if best_text else f"TAG-{str(uuid.uuid4())[:4].upper()}"

            # Run topology
            from topology import extract_connections
            component_bboxes = [{"id": d["id"], "bbox": d["raw_bbox"]} for d in detections]
            try:
                pipelines = extract_connections(image, component_bboxes, extracted_texts)
            except Exception:
                pipelines = []

            # Convert to entities
            for det in detections:
                result.entities.append({
                    "entity_type": "equipment_tag",
                    "id": det["tag"],
                    "label": det["tag"],
                    "properties": {
                        "component_type": det["category"],
                        "group": det["group"],
                        "confidence": det["confidence"],
                    },
                })

            for pipe in pipelines:
                result.entities.append({
                    "entity_type": "pipeline",
                    "id": pipe["id"],
                    "label": pipe["id"],
                    "properties": {
                        "connected_components": pipe["connected_components"],
                    },
                })

                # Relationships: pipeline <-> components
                for det in detections:
                    if det["id"] in pipe["connected_components"]:
                        result.relationships.append({
                            "source_id": det["tag"],
                            "target_id": pipe["id"],
                            "relationship_type": "connected_to",
                        })

            # Collect raw text
            result.raw_text = " ".join([t["text"] for t in extracted_texts])

            # Store the raw detections with normalized bboxes for the UI
            result.metadata["detections"] = []
            for det in detections:
                box = det["raw_bbox"]
                # Convert absolute coords to relative coords (0..1)
                rel_box = [
                    float(box[0]) / width,
                    float(box[1]) / height,
                    float(box[2]) / width,
                    float(box[3]) / height
                ]
                result.metadata["detections"].append({
                    "id": det["id"],
                    "bbox": rel_box,
                    "tag": det["tag"],
                    "category": det["category"],
                    "group": det["group"],
                    "confidence": det["confidence"],
                    "properties": {
                        "component_type": det["category"],
                        "group": det["group"],
                        "confidence": det["confidence"],
                    },
                    "verified": det["confidence"] >= 0.9,
                })


        except Exception as e:
            print(f"[PIDParser] Error: {e}")
            import traceback
            traceback.print_exc()

        return result
