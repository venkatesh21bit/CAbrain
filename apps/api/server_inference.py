import io
import os
import uuid
import math

import torch
import torchvision
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from PIL import Image
from torchvision.transforms import functional as F
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
from torchvision.models.detection.rpn import AnchorGenerator

from text_extractor import TextExtractor
from topology import extract_connections
from src.api.v1 import documents, graph
from src.services.graph_service import GraphService
from src.services.watcher import WatcherService

app = FastAPI(title="P&ID Detection API")


# Mount API Routers
app.include_router(documents.router, prefix="/api/v1")
app.include_router(graph.router, prefix="/api/v1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

watcher = WatcherService(UPLOAD_DIR)

@app.on_event("startup")
async def startup_event():
    print("Starting auto-update watcher...")
    watcher.start()

@app.on_event("shutdown")
async def shutdown_event():
    print("Stopping auto-update watcher...")
    watcher.stop()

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

    in_features = model.roi_heads.box_predictor.cls_score.in_features  # type: ignore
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


# Initialize TextExtractor
text_model_path = os.path.join(weight_dir, "yolov8_text_best.pt")
try:
    text_extractor = TextExtractor(yolo_weights_path=text_model_path)
except Exception as e:
    print(f"WARNING: Failed to load TextExtractor: {e}")
    text_extractor = None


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
        return {"instrument tag": tag, "function": category_name, "loop": tag.split("-")[-1] if "-" in tag else "-"}
    if group == "Opc":
        return {"connector tag": tag, "type": "Off-page Connector"}
    return {"equipment tag": tag, "type": category_name, "service": "Process"}


@app.post("/api/detect")
async def detect_components(file: UploadFile = File(...)):
    """
    Object detection endpoint backed by the trained Faster R-CNN model.
    """
    # Read image
    content = await file.read()
    image = Image.open(io.BytesIO(content)).convert("RGB")
    width, height = image.size

    # Save file locally for reference if needed
    # (Disabled to prevent watcher.py from triggering dual model execution and causing timeouts)
    # file_path = os.path.join(UPLOAD_DIR, file.filename or "upload.png")
    # image.save(file_path)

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

        confidence = round(float(score), 2)
        
        # Normalize pixel coordinates to 0..1 so the frontend can render the
        # box correctly at any zoom level or scaled image size.
        x1, y1, x2, y2 = (float(box[0]), float(box[1]), float(box[2]), float(box[3]))
        norm_bbox = [
            round(x1 / width, 4) if width > 0 else 0.0,
            round(y1 / height, 4) if height > 0 else 0.0,
            round(x2 / width, 4) if width > 0 else 0.0,
            round(y2 / height, 4) if height > 0 else 0.0,
        ]

        detections.append({
            "id": f"det_{idx}",
            "tag": "TAG-TBD", # Placeholder, will be replaced
            "category": clean_name,
            "group": group,
            "confidence": confidence,
            "bbox": norm_bbox,
            "raw_bbox": [float(box[0]), float(box[1]), float(box[2]), float(box[3])], # Keep absolute for spatial matching
            "properties": build_properties(clean_name, group, "TAG-TBD"),
            "verified": confidence >= 0.9,
        })

    # === Text Extraction & Association ===
    extracted_texts = []
    if text_extractor:
        extracted_texts = text_extractor.extract_text(image)
        
        def get_center(bbox):
            return ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
            
        for det in detections:
            det_center = get_center(det["raw_bbox"])
            best_text = None
            min_dist = float('inf')
            
            # Dynamic threshold based on image size (e.g., 5% of max dimension or 300px min)
            dist_threshold = max(300, max(width, height) * 0.05)
            
            for text_obj in extracted_texts:
                text_center = get_center(text_obj["bbox"])
                # Calculate euclidean distance
                dist = math.hypot(det_center[0] - text_center[0], det_center[1] - text_center[1])
                
                # Threshold to prevent associating text that is too far away
                if dist < min_dist and dist < dist_threshold: 
                    min_dist = dist
                    best_text = text_obj["text"]
                    
            # Assign the text as the tag, or a fallback if none found
            final_tag = best_text if best_text else f"TAG-{str(uuid.uuid4())[:4].upper()}"
            det["tag"] = final_tag
            
            # Re-build properties with the final tag
            det["properties"] = build_properties(det["category"], det["group"], final_tag)
    else:
        for det in detections:
            final_tag = f"TAG-{str(uuid.uuid4())[:4].upper()}"
            det["tag"] = final_tag
            det["properties"] = build_properties(det["category"], det["group"], final_tag)

    # === Topology Extraction ===
    component_bboxes = [{"id": det["id"], "bbox": det["raw_bbox"]} for det in detections]
    text_bboxes_for_topo = extracted_texts
    
    try:
        pipelines = extract_connections(image, component_bboxes, text_bboxes_for_topo)
    except Exception as e:
        print(f"Topology extraction failed: {e}")
        pipelines = []

    # === DEXPI Serialization ===
    dexpi_graph = []
    for det in detections:
        connected_pipes = [pipe["id"] for pipe in pipelines if det["id"] in pipe["connected_components"]]
        dexpi_graph.append({
            "component_id": det["tag"],
            "type": det["category"],
            "connected_to": connected_pipes,
            "associated_tags": [det["tag"]]
        })
        
    # Add pipelines to graph as well
    for pipe in pipelines:
        connected_tags = [d["tag"] for d in detections if d["id"] in pipe["connected_components"]]
        dexpi_graph.append({
            "component_id": pipe["id"],
            "type": "Pipeline",
            "connected_to": connected_tags,
            "associated_tags": []
        })

    # === Graph Service Injection ===
    try:
        gs = GraphService()
        source_name = file.filename if file.filename is not None else "unknown_pid"
        gs.import_from_dexpi(dexpi_graph, source_document=source_name)
    except Exception as e:
        print(f"Failed to ingest into Knowledge Graph: {e}")

    # Remove raw_bbox before sending to client
    for det in detections:
        if "raw_bbox" in det:
            del det["raw_bbox"]

    # Sort detections by group and confidence
    detections.sort(key=lambda d: (GROUP_ORDER.get(d["group"], 99), -d["confidence"]))

    return JSONResponse(
        content={
            "status": "success",
            "filename": file.filename,
            "width": width,
            "height": height,
            "detections": detections,
            "pipelines": pipelines,
            "dexpi_graph": dexpi_graph,
        }
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
