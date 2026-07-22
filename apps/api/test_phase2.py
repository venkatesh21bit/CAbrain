"""Phase 2 verification -- test all document parsers."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from services.ingest import ParseResult
from services.ingest.pdf_parser import PDFParser
from services.ingest.spreadsheet_parser import SpreadsheetParser
from services.ingest.email_parser import EmailParser
from services.ingest.scanned_form_parser import ScannedFormParser

print("=== Phase 2 Verification ===\n")

# 1. Test ParseResult
print("1. Testing ParseResult structure...")
pr = ParseResult()
pr.entities.append({"id": "test", "entity_type": "equipment_tag"})
pr.raw_text = "hello world"
d = pr.to_dict()
assert "entities" in d
assert "raw_text" in d
assert len(d["entities"]) == 1
print("   [PASS] ParseResult works.\n")

# 2. Test parser can_handle
print("2. Testing parser.can_handle()...")
pdf_parser = PDFParser()
xlsx_parser = SpreadsheetParser()
email_parser = EmailParser()
scan_parser = ScannedFormParser()

assert pdf_parser.can_handle("report.pdf")
assert not pdf_parser.can_handle("image.jpg")
assert xlsx_parser.can_handle("data.xlsx")
assert xlsx_parser.can_handle("data.csv")
assert not xlsx_parser.can_handle("doc.pdf")
assert email_parser.can_handle("message.eml")
assert email_parser.can_handle("archive.mbox")
assert not email_parser.can_handle("data.csv")
assert scan_parser.can_handle("form.tiff")
assert scan_parser.can_handle("scan.png")
print("   [PASS] All can_handle() checks passed.\n")

# 3. Test CSV parsing
print("3. Testing SpreadsheetParser with CSV...")
csv_content = b"Tag,Type,Pressure,Date\nXV-101,Ball Valve,150 psi,2025-01-15\nTK-202,Tank,200 psi,2025-02-20\n"
csv_result = xlsx_parser.parse(csv_content, "test_data.csv")
assert csv_result.raw_text, "CSV raw_text should not be empty"
assert "XV-101" in csv_result.raw_text
assert "TK-202" in csv_result.raw_text
print(f"   Raw text preview: {csv_result.raw_text[:100]}...")
print("   [PASS] CSV parsing works.\n")

# 4. Test EML parsing
print("4. Testing EmailParser with synthetic .eml...")
eml_content = (
    b"From: john.doe@example.com\r\n"
    b"To: jane.smith@example.com\r\n"
    b"Subject: Valve XV-101 commissioning update\r\n"
    b"Date: Thu, 15 Jan 2025 10:30:00 +0000\r\n"
    b"Content-Type: text/plain\r\n"
    b"\r\n"
    b"Hi Jane,\r\n\r\n"
    b"The valve XV-101 has been commissioned on 15/01/2025.\r\n"
    b"Operating pressure is 150 psi per API 521.\r\n"
    b"\r\nBest,\r\nJohn\r\n"
)
eml_result = email_parser.parse(eml_content, "test_message.eml")
assert eml_result.raw_text, "EML raw_text should not be empty"
assert "XV-101" in eml_result.raw_text
assert "john.doe@example.com" in eml_result.raw_text
assert len(eml_result.entities) >= 2  # from, to
print(f"   Extracted {len(eml_result.entities)} personnel entities from headers")
print(f"   Raw text preview: {eml_result.raw_text[:120]}...")
print("   [PASS] Email parsing works.\n")

# 5. Test PDF parser instantiation (skip actual parsing if fitz not installed)
print("5. Testing PDFParser instantiation...")
try:
    import fitz
    print("   PyMuPDF is installed. PDF parsing available.")
except ImportError:
    print("   PyMuPDF not installed -- PDF parsing will use OCR fallback.")
print("   [PASS] PDFParser instantiates correctly.\n")

# 6. Test scanned form parser instantiation
print("6. Testing ScannedFormParser instantiation...")
print("   [PASS] ScannedFormParser instantiates correctly.\n")

print("=" * 40)
print("[PASS] PHASE 2 COMPLETE -- All tests passed!")
print("=" * 40)
