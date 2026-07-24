# VJbrain Technical Documentation

This document provides a deep dive into the engineering stack, machine learning models, and core technical concepts powering the VJbrain Industrial Intelligence platform.

## 1. System Architecture Overview

VJbrain operates on a decoupled client-server architecture:
- **Client**: A highly interactive, hardware-accelerated Next.js frontend built for visualizing massive engineering diagrams.
- **Server**: A high-concurrency asynchronous Python FastAPI backend that orchestrates Computer Vision inference, LLM-based RAG, and topological graph extraction.

---

## 2. Technology Stack

### Frontend Stack
* **Framework:** Next.js 16 (App Router paradigm)
* **Core Libraries:** React 19, TypeScript 5
* **Styling:** Tailwind CSS v3
* **Build System:** Turbopack (Optimized for static generation and edge-caching)
* **State Management:** Native React Hooks (optimized for zero-layout-shift and 60fps pan/zoom interactions)

### Backend Stack
* **Framework:** FastAPI (Python 3.12)
* **Server:** Uvicorn (Asynchronous ASGI server)
* **Machine Learning Pipelines:** PyTorch, Torchvision, SAHI (Slicing Aided Hyper Inference)
* **LLM Orchestration:** LangChain, `langchain-google-genai`
* **Document Processing:** PyMuPDF (fitz) for PDF rasterization and extraction.

### Data Persistence Layer
* **Knowledge Graph:** NetworkX (In-memory, directed graph structure, persisted atomically to JSON)
* **Vector Store:** FAISS (Facebook AI Similarity Search) optimized for local, high-dimensional similarity matching.

---

## 3. Machine Learning Models

### 3.1 Object Detection: Custom Faster R-CNN
- **Architecture:** `fasterrcnn_resnet50_fpn_v2` (ResNet-50 backbone with Feature Pyramid Networks).
- **Modifications:** The default Region Proposal Network (RPN) is overridden with customized, microscopic anchor sizes `((4,), (8,), (16,), (32,), (64,))`. This is critical for detecting tiny valves and instruments embedded inside giant, un-sliced 4K+ P&ID sheets.
- **Inference Strategy:** To avoid Out-of-Memory (OOM) errors during production inference on standard GPUs/CPUs, VJbrain utilizes **SAHI (Slicing Aided Hyper Inference)**. The P&ID is sliced into 640x640 overlapping tiles, inference is run on each tile, and the results are merged using WBF (Weighted Boxes Fusion).

### 3.2 Text Extraction: PaddleOCR
- **Role:** Extracts equipment tags, pipe dimensions, and process flow text from the cropped bounding boxes identified by the Faster R-CNN.
- **Why PaddleOCR?** It significantly outperforms Tesseract on dense, rotated, or stylized engineering fonts commonly found in scanned industrial diagrams.

### 3.3 Large Language Models: Gemini 3 Flash
- **Provider:** Google via `langchain-google-genai`.
- **Role:** Powers the Conversational Agent and the Root Cause Analysis (RCA) Engine. Chosen for its massive 1M+ token context window and incredibly fast time-to-first-token, making it ideal for retrieving data across dense technical manuals and graph structures.
- **Embeddings:** `GoogleGenerativeAIEmbeddings` used to map PDF manual chunks into the FAISS vector space.

---

## 4. Core Technical Concepts

### 4.1 Topology & DEXPI Extraction
The platform doesn't just detect objects; it maps the logic of the plant.
1. The CV model finds all discrete components (Valves, Equipment).
2. The pipeline maps the spatial proximity of lines (pipes) connecting these components.
3. This visual topology is converted into a standard semantic schema and exported to **DEXPI (Data Exchange in the Process Industry)** format.
4. The schema is injected into the NetworkX Knowledge Graph, creating a queryable "Digital Twin" of the plant's plumbing.

### 4.2 The RCA (Root Cause Analysis) Engine
The RCA Engine is an intelligent Agent built using LangChain. 
- When an engineer queries an anomaly (e.g., "Why is Pump A losing pressure?"), the agent queries the **NetworkX Graph** to find all upstream and downstream connections to Pump A.
- It then queries the **FAISS Vector Store** to retrieve the maintenance manuals specifically associated with those connected components.
- Finally, the LLM synthesizes this spatial and textual context to produce a deterministic troubleshooting guide.

### 4.3 Viewport-Aware Frontend Engineering
Rendering 5000x5000 pixel images with thousands of interactive bounding boxes without crashing the browser thread requires precision frontend engineering.
- **Transform-Origin Optimization:** Zoom algorithms dynamically calculate the CSS `transform-origin` relative to the user's cursor position.
- **Hardware Acceleration:** Panning and zooming utilize CSS `transform: translate3d()` and `scale()`, offloading the rendering work from the CPU to the user's GPU to maintain 60 FPS.
