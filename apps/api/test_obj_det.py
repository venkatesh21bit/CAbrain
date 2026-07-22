import os
import torch
from PIL import Image
import torchvision.transforms.functional as F
from server import get_tuned_model, COCO_CLASSES, GROUP_ORDER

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

image_path = os.path.join("uploads", "64_jpg.rf.d2KkAGYGuZvGWqe33VDc.jpg")
image = Image.open(image_path).convert("RGB")
img_tensor = F.to_tensor(image).unsqueeze(0).to(device)

with torch.no_grad():
    predictions = model(img_tensor)[0]

boxes = predictions['boxes'].cpu().numpy()
labels = predictions['labels'].cpu().numpy()
scores = predictions['scores'].cpu().numpy()

for box, label, score in zip(boxes, labels, scores):
    if score > 0.6:
        cat_id = int(label) - 1
        name = COCO_CLASSES.get(cat_id, "Unknown")
        print(f"Det: {name}, Box: {box}, Score: {score}")
