import os
import json
import torch
from PIL import Image
import torchvision.transforms.functional as F
from server import get_tuned_model, COCO_CLASSES, GROUP_ORDER
from text_extractor import TextExtractor
from topology import extract_connections

device = torch.device('cuda') if torch.cuda.is_available() else torch.device('cpu')
model = get_tuned_model(34)
weight_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "PID_Weights-20260721T100513Z-1-001",
    "PID_Weights",
)
weight_path = os.path.join(weight_dir, "faster_rcnn_pid_full_img_epoch_4.pth")
model.load_state_dict(torch.load(weight_path, map_location=device))
model.to(device)
model.eval()

text_model_path = os.path.join(weight_dir, "yolov8_text_best.pt")
extractor = TextExtractor(yolo_weights_path=text_model_path)

image_path = os.path.join("uploads", "64_jpg.rf.d2KkAGYGuZvGWqe33VDc.jpg")
image = Image.open(image_path).convert("RGB")
img_tensor = F.to_tensor(image).unsqueeze(0).to(device)

print("Running component detection...")
with torch.no_grad():
    predictions = model(img_tensor)[0]

boxes = predictions['boxes'].cpu().numpy()
labels = predictions['labels'].cpu().numpy()
scores = predictions['scores'].cpu().numpy()

detections = []
for idx, (box, label, score) in enumerate(zip(boxes, labels, scores)):
    if score > 0.6:
        cat_id = int(label) - 1
        raw_name = COCO_CLASSES.get(cat_id, "Unknown")
        clean_name = raw_name.replace('"', '').split('/')[-1]
        
        detections.append({
            "id": f"det_{idx}",
            "tag": f"TAG-{idx}", # mock tag
            "category": clean_name,
            "raw_bbox": [float(box[0]), float(box[1]), float(box[2]), float(box[3])]
        })

print(f"Detected {len(detections)} components.")

print("Running text extraction (mocked for speed)...")
# extracted_texts = extractor.extract_text(image)
extracted_texts = [] # skip OCR for this fast test

print("Running topology extraction...")
component_bboxes = [{"id": det["id"], "bbox": det["raw_bbox"]} for det in detections]
pipelines = extract_connections(image, component_bboxes, extracted_texts)

print("Building DEXPI Graph...")
dexpi_graph = []
for det in detections:
    connected_pipes = [pipe["id"] for pipe in pipelines if det["id"] in pipe["connected_components"]]
    if len(connected_pipes) > 0:
        dexpi_graph.append({
            "component_id": det["tag"],
            "type": det["category"],
            "connected_to": connected_pipes,
            "associated_tags": [det["tag"]]
        })
    
for pipe in pipelines:
    connected_tags = [d["tag"] for d in detections if d["id"] in pipe["connected_components"]]
    dexpi_graph.append({
        "component_id": pipe["id"],
        "type": "Pipeline",
        "connected_to": connected_tags,
        "associated_tags": []
    })

print("\n--- SAMPLE DEXPI OUTPUT ---")
print(json.dumps(dexpi_graph[:5], indent=2))
