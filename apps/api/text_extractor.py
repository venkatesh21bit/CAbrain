import os
import cv2
import numpy as np
from PIL import Image
from ultralytics import YOLO
import os
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"
os.environ["FLAGS_enable_pir_api"] = "0"
from paddleocr import PaddleOCR

class TextExtractor:
    def __init__(self, yolo_weights_path: str):
        # Initialize YOLOv8 for Text Detection (Localization)
        print(f"Loading YOLOv8 Text Model from {yolo_weights_path}...")
        self.yolo_model = YOLO(yolo_weights_path)
        
        # Initialize PaddleOCR for Text Recognition only
        # det=False is used during inference, but we initialize the whole pipeline
        # use_angle_cls=True helps with angled/rotated text
        print("Loading PaddleOCR...")
        self.ocr = PaddleOCR(lang='en', show_log=False)

    def extract_text(self, image: Image.Image, conf_threshold: float = 0.25):
        """
        Localize text using YOLOv8 and extract text using PaddleOCR.
        Returns a list of dicts: [{'text': str, 'bbox': [x1, y1, x2, y2], 'confidence': float}]
        """
        # Convert PIL to CV2 (BGR)
        open_cv_image = np.array(image) 
        # Convert RGB to BGR 
        open_cv_image = open_cv_image[:, :, ::-1].copy() 
        
        # 1. Localize text using YOLOv8
        results = list(self.yolo_model(image, conf=conf_threshold, verbose=False, imgsz=2048))
        
        extracted_data = []
        if not results:
            return extracted_data
            
        boxes = getattr(results[0], 'boxes', None)
        if boxes is None:
            return extracted_data
        
        # 2. Extract text from each localized bounding box using PaddleOCR
        print(f"YOLOv8 detected {len(boxes)} text regions.")
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            yolo_conf = box.conf[0].item()
            
            # Add a small padding to the bounding box for better OCR context
            pad_x = int((x2 - x1) * 0.05)
            pad_y = int((y2 - y1) * 0.05)
            
            px1 = max(0, int(x1) - pad_x)
            py1 = max(0, int(y1) - pad_y)
            px2 = min(open_cv_image.shape[1], int(x2) + pad_x)
            py2 = min(open_cv_image.shape[0], int(y2) + pad_y)
            
            # Crop the region
            crop_img = open_cv_image[py1:py2, px1:px2]
            
            if crop_img.shape[0] < 5 or crop_img.shape[1] < 5:
                continue # Skip too small crops
                
            # Rotate crop if it's vertical to help PaddleOCR
            if crop_img.shape[0] > crop_img.shape[1] * 1.2:
                # Some vertical text reads top-to-bottom, some bottom-to-top. 
                # ROTATE_90_CLOCKWISE or ROTATE_90_COUNTERCLOCKWISE might be needed.
                # Usually ROTATE_90_CLOCKWISE is standard for left-facing vertical text.
                crop_img = cv2.rotate(crop_img, cv2.ROTATE_90_CLOCKWISE)
                
            # Run PaddleOCR with detection (default det=True) since det=False crashes in 2.7.0+
            try:
                ocr_result = self.ocr.ocr(crop_img)
                # (Removed verbose raw result print)
                
                # ocr_result structure with det=True: [[ [ [x1,y1],... ], ('text', confidence) ], ...]
                if ocr_result and isinstance(ocr_result, list) and len(ocr_result) > 0 and ocr_result[0]:
                    for line in ocr_result[0]:
                        if len(line) == 2 and isinstance(line[1], (tuple, list)):
                            text, ocr_conf = line[1]
                            
                            # Only keep valid text
                            text = text.strip()
                            if len(text) > 1: # Ignore single stray characters
                                extracted_data.append({
                                    'text': text,
                                    'bbox': [float(x1), float(y1), float(x2), float(y2)],
                                    'confidence': float(ocr_conf) * yolo_conf
                                })
            except Exception as e:
                print(f"OCR failed on a crop: {e}")
                
        return extracted_data
