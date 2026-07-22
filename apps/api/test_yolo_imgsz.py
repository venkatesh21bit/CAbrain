import os
from PIL import Image
from ultralytics import YOLO

weight_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "PID_Weights-20260721T100513Z-1-001",
    "PID_Weights",
)
text_model_path = os.path.join(weight_dir, "yolov8_text_best.pt")

yolo_model = YOLO(text_model_path)

image_path = os.path.join("uploads", "64_jpg.rf.d2KkAGYGuZvGWqe33VDc.jpg")
image = Image.open(image_path).convert("RGB")

print("Running YOLO with imgsz=2048...")
results = yolo_model(image, conf=0.25, imgsz=2048)

print("\n--- FINAL RESULTS ---")
if results and len(results) > 0:
    boxes = results[0].boxes
    print(f"YOLOv8 detected {len(boxes)} text regions.")
