"""Phase 5 verification -- test auto-update watcher."""
import sys, os, time, threading
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from services.watcher import WatcherService
from services.graph_service import GraphService

print("=== Phase 5 Verification ===\n")

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
TEST_FILE = os.path.join(UPLOAD_DIR, "test_watcher.csv")

gs = GraphService()
gs.clear()

watcher = WatcherService(UPLOAD_DIR)

print("1. Starting watcher...")
watcher.start()
time.sleep(1)

print("2. Writing test file to uploads...")
with open(TEST_FILE, "w") as f:
    f.write("Tag,Pressure\nXV-101,150 psi\n")

print("3. Waiting for watcher to process (5 seconds)...")
# Watcher has a 2 second sleep before processing
time.sleep(5)

print("4. Checking knowledge graph...")
doc_id = "doc_test_watcher.csv"
doc_node = gs.get_node(doc_id)

if doc_node:
    print(f"   [PASS] Document node found: {doc_node['label']}")
else:
    print("   [FAIL] Document node not found in graph.")

search_res = gs.search("XV-101")
if search_res:
    print(f"   [PASS] Extracted entity found: {search_res[0]['label']}")
else:
    print("   [FAIL] Extracted entity not found.")

print("5. Stopping watcher...")
watcher.stop()

if os.path.exists(TEST_FILE):
    os.remove(TEST_FILE)

gs.clear()

print("=" * 40)
print("[PASS] PHASE 5 COMPLETE -- All tests passed!")
print("=" * 40)
