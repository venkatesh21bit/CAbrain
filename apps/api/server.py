import io
import os
import uuid

import torch
import torchvision
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from PIL import Image
from torchvision.transforms import functional as F
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.models.detection.rpn import AnchorGenerator

app = FastAPI(title="P&ID Detection API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# COCO mappings based on dataset
COCO_CLASSES = {
    0: 'ball-valve',
    1: 'Instrument/Indicator/Field mounted discrete indicator',
    2: 'Instrument/Indicator/Field mounted discrete recorder',
    3: 'Instrument/Indicator/Solenoid actuator',
    4: 'Instrument/Indicator/discrete with Aux Loc access',
    5: 'Instrument/Indicator/discrete with Pri. Loc access',
    6: 'Instrument/Indicator/shared control logic',
    7: 'Instrument/Indicator/shared with Pri. Loc access',
    8: 'Instrument/Valve/Ball valve',
    9: 'Instrument/Valve/Butterfly Valve',
    10: 'Instrument/Valve/Check valve',
    11: 'Instrument/Valve/Circle valve',
    12: 'Instrument/Valve/Control Valve',
    13: 'Instrument/Valve/Diaphragm valve',
    14: 'Instrument/Valve/Gate valve NC',
    15: 'Instrument/Valve/Gate valve NO',
    16: 'Instrument/Valve/Globe valve NC',
    17: 'Instrument/Valve/Globe valve NO',
    18: 'Instrument/Valve/Manual gate valve',
    19: 'Instrument/Valve/Needle Valve',
    20: 'Instrument/Valve/Plug valve',
    21: 'Instrument/Valve/Rotary valve NC',
    22: 'Instrument/Valve/Rotary valve NO',
    23: 'Instrument/Valve/Sealing gate valve',
    24: 'Piping/Fittings/Flanged connection',
    25: 'Piping/Fittings/Heating coil tubes',
    26: 'Piping/Fittings/Jacketed pipe',
    27: 'Piping/Fittings/Mid arrow flow direction',
    28: 'Piping/Fittings/Right concentric reducer',
    29: 'Piping/Fittings/Spade blind',
    30: 'Piping/Fittings/Spade close blind (flanged)',
    31: 'Piping/Fittings/Spade open blind(flanged)',
    32: 'ball-valve'
}

GROUP_ORDER = {"Equipment": 0, "Valve": 1, "Instrument": 2, "Opc": 3}


def get_tuned_model(num_classes):
    model = torchvision.models.detection.fasterrcnn_resnet50_fpn(
        weights=None,
        weights_backbone=None,
        max_size=2048
    )

    anchor_sizes = ((4,), (8,), (16,), (32,), (64,))
    aspect_ratios = ((0.5, 1.0, 2.0),) * len(anchor_sizes)
    rpn_anchor_generator = AnchorGenerator(
        sizes=anchor_sizes,
        aspect_ratios=aspect_ratios
    )
    model.rpn.anchor_generator = rpn_anchor_generator

    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)
    return model


# Global Model Init
device = torch.device('cuda') if torch.cuda.is_available() else torch.device('cpu')
num_classes = 34  # 33 object classes + 1 background

print(f"Loading Faster R-CNN on {device}...")
model = get_tuned_model(num_classes)

# Find weight path dynamically since folder name has timestamp
weight_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "PID_Weights-20260721T100513Z-1-001",
    "PID_Weights",
)
weight_path = os.path.join(weight_dir, "faster_rcnn_pid_full_img_epoch_4.pth")

if os.path.exists(weight_path):
    print(f"Loading weights from {weight_path}")
    model.load_state_dict(torch.load(weight_path, map_location=device))
else:
    print(f"WARNING: Weights not found at {weight_path}! Run will be random/untrained.")

model.to(device)
model.eval()


def parse_group(category_name: str) -> str:
    cat_lower = category_name.lower()
    if 'valve' in cat_lower:
        return 'Valve'
    elif 'instrument' in cat_lower or 'indicator' in cat_lower:
        return 'Instrument'
    elif 'piping' in cat_lower or 'fitting' in cat_lower:
        return 'Equipment'  # Using Equipment for piping in UI
    else:
        return 'Equipment'


def build_properties(category_name: str, group: str, tag: str) -> dict:
    """Frontend-friendly property set keyed by component group."""
    if group == "Valve":
        return {
            "valve tag": tag,
            "valve type": category_name,
            "valve state": "NO" if "NO" in category_name else ("NC" if "NC" in category_name else "-"),
            "actuator type": "Manual" if "Manual" in category_name else "-",
        }
    if group == "Instrument":
        return {"instrument tag": tag, "function": category_name, "loop": tag.split("-")[-1]}
    if group == "Opc":
        return {"connector tag": tag, "type": "Off-page Connector"}
    return {"equipment tag": tag, "type": category_name, "service": "Process"}


@app.post("/api/detect")
async def detect_components(file: UploadFile = File(...)):
    """
    Object detection endpoint backed by the trained Faster R-CNN model.

    Bounding boxes are returned as NORMALIZED coordinates (0..1) relative to
    the image so any client can render them at any zoom level or image size.
    Each detection also carries `properties` and `verified` fields consumed
    by the frontend graph/detail views.
    """
    # Read image
    content = await file.read()
    image = Image.open(io.BytesIO(content)).convert("RGB")
    width, height = image.size

    # Save file locally for reference if needed
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    image.save(file_path)

    # Convert to tensor
    img_tensor = F.to_tensor(image).unsqueeze(0).to(device)

    # Run Inference
    with torch.no_grad():
        predictions = model(img_tensor)[0]

    boxes = predictions['boxes'].cpu().numpy()
    labels = predictions['labels'].cpu().numpy()
    scores = predictions['scores'].cpu().numpy()

    detections = []

    # Filter confidence > 0.6
    for idx, (box, label, score) in enumerate(zip(boxes, labels, scores)):
        if score < 0.6:
            continue

        # Label is 1-indexed, so 1 -> COCO_CLASSES[0]
        cat_id = int(label) - 1
        raw_name = COCO_CLASSES.get(cat_id, "Unknown")

        # Clean up the name string (strip quotes and prefix paths)
        clean_name = raw_name.replace('"', '').split('/')[-1]
        group = parse_group(raw_name)

        # Generate a tag for demonstration (OCR tagging not implemented yet)
        tag = f"TAG-{str(uuid.uuid4())[:4].upper()}"

        confidence = round(float(score), 2)

        # Normalize pixel coordinates to 0..1 so the frontend can render the
        # box correctly at any zoom level or scaled image size.
        x1, y1, x2, y2 = (float(box[0]), float(box[1]), float(box[2]), float(box[3]))
        norm_bbox = [
            round(x1 / width, 4) if width else 0.0,
            round(y1 / height, 4) if height else 0.0,
            round(x2 / width, 4) if width else 0.0,
            round(y2 / height, 4) if height else 0.0,
        ]

        detections.append({
            "id": f"det_{idx}",
            "tag": tag,
            "category": clean_name,
            "group": group,
            "confidence": confidence,
            "bbox": norm_bbox,
            "properties": build_properties(clean_name, group, tag),
            "verified": confidence >= 0.9,
        })

    # Sort detections by group and confidence
    detections.sort(key=lambda d: (GROUP_ORDER.get(d["group"], 99), -d["confidence"]))

    return JSONResponse(
        content={
            "status": "success",
            "filename": file.filename,
            "width": width,
            "height": height,
            "detections": detections,
        }
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
