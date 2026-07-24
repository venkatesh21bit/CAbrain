import os
import json
import shutil
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from docx import Document
from openpyxl import Workbook
try:
    from fpdf import FPDF
except ImportError:
    print("fpdf2 not installed. Run: pip install fpdf2")
    exit(1)

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "P-id Diagram.coco" / "test"
TEST_DATA_DIR = PROJECT_ROOT / "test_data"

def load_coco_annotations():
    anno_file = DATA_DIR / "_annotations.coco.json"
    if not anno_file.exists():
        raise FileNotFoundError(f"Annotations not found at {anno_file}")
    with open(anno_file, "r") as f:
        return json.load(f)

def generate_csv(equipments, filepath):
    print(f"Generating {filepath}...")
    with open(filepath, "w", newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Equipment_ID", "Type", "Status", "Installation_Date", "Operating_Pressure"])
        for idx, eq in enumerate(equipments):
            eq_id = f"TAG-{idx:03d}"
            date = (datetime.now() - timedelta(days=random.randint(100, 1000))).strftime("%Y-%m-%d")
            writer.writerow([eq_id, eq, "Active", date, f"{random.uniform(10, 100):.1f} bar"])

def generate_excel(equipments, filepath):
    print(f"Generating {filepath}...")
    wb = Workbook()
    ws = wb.active
    ws.title = "Sensor Logs"
    
    headers = ["Timestamp"] + [f"TAG-{idx:03d}_Temp" for idx in range(len(equipments))]
    ws.append(headers)
    
    base_time = datetime.now() - timedelta(hours=24)
    for i in range(24):
        row = [(base_time + timedelta(hours=i)).strftime("%Y-%m-%d %H:%M:%S")]
        for _ in equipments:
            row.append(round(random.uniform(60, 90), 2))
        ws.append(row)
    wb.save(filepath)

def generate_docx(equipments, filepath):
    print(f"Generating {filepath}...")
    doc = Document()
    doc.add_heading("Maintenance Inspection Report", 0)
    
    if equipments:
        target_eq = equipments[0]
        eq_id = "TAG-000"
        doc.add_heading(f"Equipment Focus: {target_eq} ({eq_id})", level=1)
        doc.add_paragraph(
            f"On {datetime.now().strftime('%Y-%m-%d')}, a routine inspection was performed on the {target_eq}. "
            "Visual inspection revealed minor surface corrosion on the casing. "
            "No leaks or structural integrity issues were observed."
        )
        doc.add_heading("Recommendations", level=2)
        doc.add_paragraph("1. Clean and apply anti-corrosion coating within 30 days.")
        doc.add_paragraph("2. Monitor operating temperature closely as it fluctuates near the upper limit.")
    else:
        doc.add_paragraph("No specific equipment found for this inspection.")
        
    doc.save(filepath)

def generate_pdf(equipments, filepath):
    print(f"Generating {filepath}...")
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=15)
    pdf.cell(200, 10, txt="Operating Manual & Safety Guidelines", ln=1, align='C')
    
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt="General Instructions:", ln=1)
    pdf.multi_cell(0, 10, "Ensure all personnel are wearing appropriate PPE before interacting with the system. Regular scheduled maintenance must be performed according to OEM specifications.")
    
    pdf.cell(200, 10, txt="Covered Equipment Types:", ln=1)
    for eq in list(set(equipments)):
        pdf.cell(200, 10, txt=f"- {eq}", ln=1)
        
    pdf.output(filepath)

def main():
    os.makedirs(TEST_DATA_DIR, exist_ok=True)
    
    print("Loading annotations...")
    coco = load_coco_annotations()
    
    images = coco.get("images", [])
    if not images:
        print("No images found in dataset.")
        return
        
    # Pick the first image that has annotations
    target_img = images[0]
    img_id = target_img["id"]
    img_filename = target_img["file_name"]
    
    # Get categories
    categories = {cat["id"]: cat["name"] for cat in coco.get("categories", [])}
    
    # Get annotations for this image
    annos = [a for a in coco.get("annotations", []) if a["image_id"] == img_id]
    
    # Extract equipment types present in this image
    equipments = [categories.get(a["category_id"], "Unknown") for a in annos]
    print(f"Found {len(equipments)} items in {img_filename}")
    
    # Copy the image
    src_img_path = DATA_DIR / img_filename
    dst_img_path = TEST_DATA_DIR / "pid_diagram.jpg"
    print(f"Copying {src_img_path} to {dst_img_path}...")
    shutil.copy(src_img_path, dst_img_path)
    
    # Generate mock documents referencing these equipments
    generate_csv(equipments, TEST_DATA_DIR / "equipment_list.csv")
    generate_excel(equipments, TEST_DATA_DIR / "sensor_logs.xlsx")
    generate_docx(equipments, TEST_DATA_DIR / "maintenance_report.docx")
    generate_pdf(equipments, TEST_DATA_DIR / "operating_manual.pdf")
    
    print("Successfully generated all test files in test_data/ !")

if __name__ == "__main__":
    main()
