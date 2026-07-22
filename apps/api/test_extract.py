import os
from PIL import Image
from text_extractor import TextExtractor

# Find weight path dynamically since folder name has timestamp
weight_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "PID_Weights-20260721T100513Z-1-001",
    "PID_Weights",
)
text_model_path = os.path.join(weight_dir, "yolov8_text_best.pt")

extractor = TextExtractor(yolo_weights_path=text_model_path)

image_path = os.path.join("uploads", "64_jpg.rf.d2KkAGYGuZvGWqe33VDc.jpg")
image = Image.open(image_path).convert("RGB")

print("Running extraction with lower confidence (0.1)...")
results = extractor.extract_text(image, conf_threshold=0.1)

print("\n--- FINAL RESULTS ---")
for r in results:
    print(r)
