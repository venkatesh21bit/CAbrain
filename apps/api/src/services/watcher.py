"""
File Watcher Service — monitors the uploads directory for new documents
and automatically ingests them into the Knowledge Graph.
"""
from __future__ import annotations

import os
import threading
import time
from datetime import datetime

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from .graph_service import GraphService
from .entity_extractor import EntityExtractor
from .relationship_extractor import RelationshipExtractor
from .ingest.pdf_parser import PDFParser
from .ingest.spreadsheet_parser import SpreadsheetParser
from .ingest.email_parser import EmailParser
from .ingest.scanned_form_parser import ScannedFormParser
from .ingest.pid_parser import PIDParser

# Initialize parsers
PARSERS = [PIDParser(), PDFParser(), SpreadsheetParser(), EmailParser(), ScannedFormParser()]
entity_extractor = EntityExtractor()
relationship_extractor = RelationshipExtractor()


class DocumentIngestionHandler(FileSystemEventHandler):
    """Handles watchdog events when new files appear."""

    def __init__(self, upload_dir: str):
        self.upload_dir = upload_dir
        self.processing = set()

    def on_created(self, event):
        if not event.is_directory:
            self._process_file(event.src_path)

    def on_modified(self, event):
        # On some OS, file copy triggers modified instead of created
        # We use a set to avoid processing the same file multiple times
        if not event.is_directory:
            self._process_file(event.src_path)

    def _process_file(self, filepath: str):
        filename = os.path.basename(filepath)
        
        # Avoid processing temp files or already processing files
        if filename.startswith(".") or filename in self.processing:
            return
            
        self.processing.add(filename)
        
        # Run ingestion in a separate thread so we don't block the watcher
        thread = threading.Thread(target=self._ingest, args=(filepath, filename))
        thread.daemon = True
        thread.start()

    def _ingest(self, filepath: str, filename: str):
        try:
            # Wait a moment to ensure file is fully written before reading
            time.sleep(2.0)
            
            if not os.path.exists(filepath):
                return

            print(f"[Watcher] New file detected: {filename}. Starting auto-ingest...")

            # Find a suitable parser
            parser = None
            for p in PARSERS:
                if p.can_handle(filename):
                    parser = p
                    break

            if parser is None:
                print(f"[Watcher] Skipping {filename}: unsupported type.")
                return

            with open(filepath, "rb") as f:
                file_bytes = f.read()

            # Parse the document
            parse_result = parser.parse(file_bytes, filename)

            # Update Graph
            gs = GraphService()
            doc_id = f"doc_{filename}"
            
            # Document node
            gs.add_entity(
                entity_id=doc_id,
                entity_type="document",
                label=filename,
                source_document=filename,
                properties={
                    "doc_type": parse_result.metadata.get("doc_type", "unknown"),
                    "ingested_at": datetime.utcnow().isoformat(),
                    "file_path": filepath,
                    "auto_ingested": True,
                },
            )

            # NER
            ner_entities = entity_extractor.extract_all(parse_result.raw_text, filename)
            all_entities = parse_result.entities + ner_entities

            # Relationships
            all_relationships = relationship_extractor.extract_relationships(
                all_entities, parse_result.raw_text, filename
            )
            all_relationships.extend(parse_result.relationships)

            # Add to graph
            for ent in all_entities:
                gs.add_entity(
                    entity_id=ent["id"],
                    entity_type=ent.get("entity_type", "unknown"),
                    label=ent.get("label", ent["id"]),
                    source_document=filename,
                    properties=ent.get("properties", {}),
                )

            for rel in all_relationships:
                gs.add_relationship(
                    source_id=rel["source_id"],
                    target_id=rel["target_id"],
                    rel_type=rel["relationship_type"],
                    properties=rel.get("properties", {}),
                )
                
            print(f"[Watcher] Successfully ingested {filename}: "
                  f"{len(all_entities)} entities, {len(all_relationships)} edges.")

        except Exception as e:
            print(f"[Watcher] Error ingesting {filename}: {e}")
        finally:
            if filename in self.processing:
                self.processing.remove(filename)


class WatcherService:
    """Manages the watchdog observer thread."""
    
    def __init__(self, upload_dir: str):
        self.upload_dir = upload_dir
        self.observer = Observer()
        self.handler = DocumentIngestionHandler(self.upload_dir)
        self.is_running = False

    def start(self):
        if not self.is_running:
            os.makedirs(self.upload_dir, exist_ok=True)
            self.observer.schedule(self.handler, self.upload_dir, recursive=False)
            self.observer.start()
            self.is_running = True
            print(f"[Watcher] Started auto-ingest watcher on {self.upload_dir}")

    def stop(self):
        if self.is_running:
            self.observer.stop()
            self.observer.join()
            self.is_running = False
            print("[Watcher] Stopped watcher.")
