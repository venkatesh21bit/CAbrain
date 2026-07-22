"""Phase 3 verification -- test entity and relationship extraction."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from services.entity_extractor import EntityExtractor
from services.relationship_extractor import RelationshipExtractor

print("=== Phase 3 Verification ===\n")

extractor = EntityExtractor()
rel_extractor = RelationshipExtractor()

# Sample text simulating a mixed document
sample_text = """
The valve XV-101 has been commissioned on 15/01/2025.
Operating pressure is 150 psi per API 521.
Tank TK-202 is connected via pipe 4"-NS-4901 to pump PMP-303.
Temperature at TK-202 outlet is 200 degC.
Reviewed by John Smith on 2025-02-20.
Compliance with ASME B31.3 and ISO 14001 confirmed.
Reducer size is 4"x8" per spec.
Valve CV-09239 set to 75 psi backpressure.
Reference: NFPA 30 Section 4.2.
"""

# 1. Equipment tags
print("1. Extracting equipment tags...")
tags = extractor.extract_equipment_tags(sample_text, "test.pdf")
tag_ids = [t["id"] for t in tags]
print(f"   Found: {tag_ids}")
assert "XV-101" in tag_ids
assert "TK-202" in tag_ids
assert "PMP-303" in tag_ids
assert "CV-09239" in tag_ids
print(f"   [PASS] Found {len(tags)} equipment tags.\n")

# 2. Pipe specs
print("2. Extracting pipe specifications...")
pipes = extractor.extract_pipe_specs(sample_text, "test.pdf")
pipe_ids = [p["id"] for p in pipes]
print(f"   Found: {pipe_ids}")
assert '4"-NS-4901' in pipe_ids
print(f"   [PASS] Found {len(pipes)} pipe specs.\n")

# 3. Dates
print("3. Extracting dates...")
dates = extractor.extract_dates(sample_text, "test.pdf")
date_labels = [d["label"] for d in dates]
print(f"   Found: {date_labels}")
assert any("15/01/2025" in d for d in date_labels)
assert any("2025-02-20" in d for d in date_labels)
print(f"   [PASS] Found {len(dates)} dates.\n")

# 4. Regulatory references
print("4. Extracting regulatory references...")
regs = extractor.extract_regulatory_refs(sample_text, "test.pdf")
reg_labels = [r["label"] for r in regs]
print(f"   Found: {reg_labels}")
assert any("API" in r for r in reg_labels)
assert any("ASME" in r for r in reg_labels)
assert any("ISO" in r for r in reg_labels)
print(f"   [PASS] Found {len(regs)} regulatory references.\n")

# 5. Process parameters
print("5. Extracting process parameters...")
params = extractor.extract_parameters(sample_text, "test.pdf")
param_labels = [p["label"] for p in params]
print(f"   Found: {param_labels}")
assert any("150 psi" in p for p in param_labels)
assert any("200 degC" in p for p in param_labels)
assert any("75 psi" in p for p in param_labels)
print(f"   [PASS] Found {len(params)} parameters.\n")

# 6. Full extraction
print("6. Testing extract_all()...")
all_entities = extractor.extract_all(sample_text, "test.pdf")
print(f"   Total entities: {len(all_entities)}")
types = set(e["entity_type"] for e in all_entities)
print(f"   Entity types: {types}")
assert "equipment_tag" in types
assert "date" in types
assert "regulatory_reference" in types
assert "process_parameter" in types
print("   [PASS] extract_all works.\n")

# 7. Relationship extraction
print("7. Testing relationship extraction...")
rels = rel_extractor.extract_relationships(all_entities, sample_text, "test.pdf")
print(f"   Total relationships: {len(rels)}")
rel_types = set(r["relationship_type"] for r in rels)
print(f"   Relationship types: {rel_types}")
# Should have at least co_occurs_with and mentioned_in
assert "mentioned_in" in rel_types
# Print a few sample relationships
for r in rels[:5]:
    print(f"   {r['source_id']} --{r['relationship_type']}--> {r['target_id']}")
print("   [PASS] Relationship extraction works.\n")

print("=" * 40)
print("[PASS] PHASE 3 COMPLETE -- All tests passed!")
print("=" * 40)
