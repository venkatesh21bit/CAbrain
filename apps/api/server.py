import os
import random
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

app = FastAPI()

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

# Define mock categories based on the P&ID classes
CATEGORIES = [
    {"id": 1, "name": "Gate Valve", "type": "Valve"},
    {"id": 2, "name": "Globe Valve", "type": "Valve"},
    {"id": 3, "name": "Check Valve", "type": "Valve"},
    {"id": 4, "name": "Control Valve", "type": "Valve"},
    {"id": 5, "name": "Pump", "type": "Equipment"},
    {"id": 6, "name": "Vessel", "type": "Equipment"},
    {"id": 7, "name": "Pressure Transmitter", "type": "Instrument"},
    {"id": 8, "name": "Temperature Transmitter", "type": "Instrument"},
    {"id": 9, "name": "Level Transmitter", "type": "Instrument"}
]

@app.post("/api/detect")
async def detect_components(file: UploadFile = File(...)):
    """
    Mock endpoint that simulates the Faster R-CNN object detection.
    It returns a list of random bounding boxes to test the UI.
    """
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    
    # Save the file to serve it back if needed (or UI can just use local blob)
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
        
    # Generate 15-25 random mock detections
    detections = []
    num_detections = random.randint(15, 25)
    
    for i in range(num_detections):
        # Generate random bounding box coordinates (assuming standard image size around 1000-2000px)
        x1 = random.randint(50, 1500)
        y1 = random.randint(50, 1000)
        width = random.randint(30, 80)
        height = random.randint(30, 80)
        
        category = random.choice(CATEGORIES)
        
        # Tag name like "20-2027PL"
        tag_prefix = random.choice(["20", "43", "57", "XY", "HS", "ZL", "ZS"])
        tag_suffix = random.choice(["2027PL", "2005WI", "009", "2008", "2009", "2035CC"])
        tag = f"{tag_prefix}-{tag_suffix}"
        
        detection = {
            "id": f"det_{i}",
            "tag": tag,
            "category": category["name"],
            "group": category["type"],
            "confidence": round(random.uniform(0.85, 0.99), 2),
            "bbox": [x1, y1, x1 + width, y1 + height] # [x_min, y_min, x_max, y_max]
        }
        detections.append(detection)
        
    # Sort detections by group and confidence
    detections.sort(key=lambda x: (x["group"], -x["confidence"]))

    return JSONResponse(content={
        "status": "success",
        "filename": file.filename,
        "detections": detections
    })

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
