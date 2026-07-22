"""Phase 1 verification — test the graph service and entity schemas."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from schemas.entities import (
    EquipmentTag, PipelineEntity, DocumentEntity, Relationship, RelationshipType
)
from services.graph_service import GraphService

# Use a temp path so we don't pollute the real graph
TEST_GRAPH_PATH = os.path.join(os.path.dirname(__file__), "data", "test_graph.json")

# Reset singleton for testing
GraphService._instance = None
gs = GraphService(persist_path=TEST_GRAPH_PATH)
gs.clear()

print("=== Phase 1 Verification ===\n")

# 1. Test entity schemas
print("1. Testing Pydantic entity schemas...")
eq = EquipmentTag(tag_id="XV-101", equipment_type="Ball Valve", source_document="test.jpg")
pipe = PipelineEntity(pipe_id="PIPE-0864", connected_equipment=["XV-101", "TK-202"])
doc = DocumentEntity(filename="test.jpg", doc_type="pid")
rel = Relationship(source_id="XV-101", target_id="PIPE-0864", relationship_type=RelationshipType.CONNECTED_TO)
print(f"   EquipmentTag: {eq.tag_id} ({eq.equipment_type})")
print(f"   Pipeline:     {pipe.pipe_id} -> {pipe.connected_equipment}")
print(f"   Document:     {doc.filename} ({doc.doc_type})")
print(f"   Relationship: {rel.source_id} --{rel.relationship_type.value}--> {rel.target_id}")
print("   [PASS] All schemas valid.\n")

# 2. Test graph service — add entities
print("2. Testing GraphService — add entities...")
gs.add_entity("XV-101", "equipment_tag", label="XV-101", source_document="test.jpg",
              properties={"component_type": "Ball Valve"})
gs.add_entity("TK-202", "equipment_tag", label="TK-202", source_document="test.jpg",
              properties={"component_type": "Tank"})
gs.add_entity("PIPE-0864", "pipeline", label="PIPE-0864", source_document="test.jpg",
              properties={"component_type": "Pipeline"})
print(f"   Nodes: {gs.node_count}")
assert gs.node_count == 3, f"Expected 3 nodes, got {gs.node_count}"
print("   [PASS] Nodes added correctly.\n")

# 3. Test graph service — add relationships
print("3. Testing GraphService — add relationships...")
gs.add_relationship("XV-101", "PIPE-0864", "connected_to")
gs.add_relationship("TK-202", "PIPE-0864", "connected_to")
gs.add_relationship("PIPE-0864", "XV-101", "connected_to")
gs.add_relationship("PIPE-0864", "TK-202", "connected_to")
print(f"   Edges: {gs.edge_count}")
assert gs.edge_count == 4, f"Expected 4 edges, got {gs.edge_count}"
print("   [PASS] Edges added correctly.\n")

# 4. Test merge/dedup
print("4. Testing entity merge/dedup...")
gs.merge_entity("XV-101", "equipment_tag", label="XV-101", source_document="spec_sheet.pdf")
node = gs.get_node("XV-101")
assert "test.jpg" in node["source_documents"]
assert "spec_sheet.pdf" in node["source_documents"]
print(f"   XV-101 source_documents: {node['source_documents']}")
print("   [PASS] Merge preserved both sources.\n")

# 5. Test neighbor query
print("5. Testing neighbor query...")
result = gs.query_neighbors("XV-101", depth=1)
print(f"   Neighbors of XV-101: {len(result['nodes'])} nodes, {len(result['edges'])} edges")
assert len(result["nodes"]) >= 2  # XV-101 + PIPE-0864 at minimum
print("   [PASS] Neighbor query works.\n")

# 6. Test search
print("6. Testing search...")
results = gs.search("XV-101")
assert len(results) >= 1
print(f"   Search 'XV-101': found {len(results)} result(s)")
results = gs.search("Ball Valve")
print(f"   Search 'Ball Valve': found {len(results)} result(s)")
print("   [PASS] Search works.\n")

# 7. Test DEXPI import
print("7. Testing DEXPI import...")
gs.clear()
dexpi_sample = [
    {"component_id": "CV-09239", "type": "Control Valve", "connected_to": ["PIPE-1073"], "associated_tags": ["CV-09239"]},
    {"component_id": "PIPE-1073", "type": "Pipeline", "connected_to": ["CV-09239", "TK-500"], "associated_tags": []},
    {"component_id": "TK-500", "type": "Tank", "connected_to": ["PIPE-1073"], "associated_tags": ["TK-500"]},
]
gs.import_from_dexpi(dexpi_sample, source_document="sample_pid.jpg")
print(f"   After DEXPI import: {gs.node_count} nodes, {gs.edge_count} edges")
assert gs.node_count == 3
assert gs.edge_count >= 3
print("   [PASS] DEXPI import works.\n")

# 8. Test JSON export
print("8. Testing JSON export...")
export = gs.export_json()
print(f"   Export: {export['total_nodes']} nodes, {export['total_edges']} edges")
assert export["total_nodes"] == 3
print("   [PASS] Export works.\n")

# 9. Test disk persistence
print("9. Testing disk persistence...")
assert os.path.exists(TEST_GRAPH_PATH), "Graph file not found!"
print(f"   Graph persisted to: {TEST_GRAPH_PATH}")
# Reload from disk
GraphService._instance = None
gs2 = GraphService(persist_path=TEST_GRAPH_PATH)
assert gs2.node_count == 3, f"Reloaded graph has {gs2.node_count} nodes, expected 3"
print(f"   Reloaded graph: {gs2.node_count} nodes, {gs2.edge_count} edges")
print("   [PASS] Persistence works.\n")

# Cleanup
gs2.clear()
os.remove(TEST_GRAPH_PATH)
GraphService._instance = None

print("=" * 40)
print("[PASS] PHASE 1 COMPLETE -- All tests passed!")
print("=" * 40)
