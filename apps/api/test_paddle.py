import os
import cv2
import numpy as np
from PIL import Image
from paddleocr import PaddleOCR

image_path = os.path.join("uploads", "64_jpg.rf.d2KkAGYGuZvGWqe33VDc.jpg")
image = Image.open(image_path).convert("RGB")

open_cv_image = np.array(image) 
open_cv_image = open_cv_image[:, :, ::-1].copy() 

print("Loading PaddleOCR...")
ocr = PaddleOCR(use_angle_cls=True, lang='en')

print("Running PaddleOCR with det=True...")
result = ocr.ocr(open_cv_image, det=True, cls=True)

print("\n--- FINAL RESULTS ---")
if result and result[0]:
    for line in result[0]:
        print(line)
else:
    print("No text detected.")
