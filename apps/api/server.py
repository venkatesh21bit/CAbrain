import io
import os
import random

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

try:
    from PIL import Image
except ImportError:  # Pillow is listed in requirements.txt
    Image = None

app = FastAPI(title="P&ID Detection API")

# Allow CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# P&ID component categories. `group` matches the frontend ComponentGroup type.
CATEGORIES = [
    {"name": "Gate Valve", "group": "Valve"},
    {"name": "Globe Valve", "group": "Valve"},
    {"name": "Check Valve", "group": "Valve"},
    {"name": "Control Valve", "group": "Valve"},
    {"name": "Pump", "group": "Equipment"},
    {"name": "Vessel", "group": "Equipment"},
    {"name": "Pressure Transmitter", "group": "Instrument"},
    {"name": "Temperature Transmitter", "group": "Instrument"},
    {"name": "Level Transmitter", "group": "Instrument"},
    {"name": "OPC Connector", "group": "Opc"},
]

GROUP_ORDER = {"Equipment": 0, "Valve": 1, "Instrument": 2, "Opc": 3}


def build_tag() -> str:
    prefix = random.choice(["20", "43", "57", "63", "XY", "ZS", "ZL", "PT", "TT", "LT"])
    suffix = random.choice(
        ["2027PL", "2005WI", "2001DC", "2000DC", "2070PL", "009", "2008", "VA50", "2002"]
    )
    return f"{prefix}-{suffix}"


def build_properties(category: dict, tag: str) -> dict:
    group = category["group"]
    if group == "Valve":
        return {
            "valve tag": tag,
            "valve size": "2\"",
            "valve type": category["name"],
            "valve state": random.choice(["NO", "NC", "FC"]),
            "actuator type": random.choice(["Manual", "Pneumatic"]),
        }
    if group == "Equipment":
        return {"equipment tag": tag, "type": category["name"], "service": "Process"}
    if group == "Instrument":
        return {"instrument tag": tag, "function": category["name"], "loop": tag.split("-")[-1]}
    return {"connector tag": tag, "type": "Off-page Connector"}


@app.post("/api/detect")
async def detect_components(file: UploadFile = File(...)):
    """
    Object detection endpoint.

    Returns bounding boxes as NORMALIZED coordinates (0..1) relative to the
    image so any client can render them at any zoom level or image size.

    NOTE: This is a mock that mirrors the real Faster R-CNN output contract.
    Swap `generate_mock_detections` with a call into the trained model
    (see pipelines/ingestion/cv/detector.py) to enable real inference.
    """
    content = await file.read()
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        buffer.write(content)

    width = height = 0
    if Image is not None:
        try:
            with Image.open(io.BytesIO(content)) as img:
                width, height = img.size
        except Exception:
            width = height = 0

    detections = generate_mock_detections()
    detections.sort(key=lambda d: (GROUP_ORDER[d["group"]], -d["confidence"]))

    return JSONResponse(
        content={
            "status": "success",
            "filename": file.filename,
            "width": width,
            "height": height,
            "detections": detections,
        }
    )


def generate_mock_detections() -> list:
    detections = []
    num = random.randint(90, 160)
    for i in range(num):
        category = random.choice(CATEGORIES)

        if category["group"] == "Equipment":
            bw = random.uniform(0.04, 0.12)
            bh = random.uniform(0.04, 0.12)
        else:
            bw = random.uniform(0.012, 0.032)
            bh = random.uniform(0.012, 0.032)

        x1 = random.uniform(0.03, 0.94 - bw)
        y1 = random.uniform(0.05, 0.90 - bh)

        tag = build_tag()
        confidence = round(random.uniform(0.60, 0.99), 2)

        detections.append(
            {
                "id": f"det_{i}",
                "tag": tag,
                "category": category["name"],
                "group": category["group"],
                "confidence": confidence,
                "bbox": [round(x1, 4), round(y1, 4), round(x1 + bw, 4), round(y1 + bh, 4)],
                "properties": build_properties(category, tag),
                "verified": confidence >= 0.9,
            }
        )
    return detections


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
