import os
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

component_bboxes = []
for idx, (box, label, score) in enumerate(zip(boxes, labels, scores)):
    if score > 0.6:
        component_bboxes.append({
            "id": f"det_{idx}",
            "bbox": [float(box[0]), float(box[1]), float(box[2]), float(box[3])]
        })

print(f"Detected {len(component_bboxes)} components.")

print("Running text extraction...")
extracted_texts = extractor.extract_text(image)

print("Running topology extraction...")
connections = extract_connections(image, component_bboxes, extracted_texts)

print(f"\n--- FOUND {len(connections)} CONNECTIONS ---")
for c in connections:
    print(c)
