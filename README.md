# VJ Brain

> **One-Line Problem Summary**: An intelligent retrieval-augmented generation (RAG) system with advanced document processing pipelines for extracting and querying insights from complex, multi-modal documents.

## Architecture Diagram

```mermaid
graph TD
    Client[Next.js Frontend] -->|REST API| API[FastAPI Backend]
    API --> DocProcessor[Document Processing Pipeline]
    DocProcessor -->|YOLOv8 / PaddleOCR| Models[Vision & OCR Models]
    API --> RAG[LangChain RAG Pipeline]
    RAG --> VectorStore[(FAISS Vector DB)]
    RAG --> LLM[Large Language Model]
```

## Solution Approach and Line of Thinking

Our primary goal is to accurately parse complex documents, store them intelligently, and retrieve relevant information with high precision. The solution is structured around the following core concepts:

1. **Multi-Modal Document Ingestion**: Standard text extractors often fail on complex layouts. We utilize computer vision models (YOLOv8) and robust OCR (PaddleOCR) to accurately identify and extract content from diverse document layouts, including tables and images.
2. **Vectorization & Storage**: Extracted information is embedded and stored in a FAISS vector database, enabling fast semantic similarity searches over the document corpus.
3. **Retrieval-Augmented Generation (RAG)**: When a user submits a query, we use LangChain to orchestrate retrieving the most relevant context from our vector database and providing it to a Large Language Model (LLM) to generate an accurate, context-aware response.
4. **Decoupled Architecture**: A clean separation between the React/Next.js frontend and the Python/FastAPI backend ensures scalability and allows the intensive machine learning inference tasks to be managed independently of the user interface.

This project consists of a Python FastAPI backend and a Next.js frontend. It features RAG (Retrieval-Augmented Generation) capabilities and document processing pipelines.

## Prerequisites
- Python 3.9+
- Node.js 18+ and npm
- (Optional) Docker and Docker Compose

## Setup Instructions

### 1. Backend (FastAPI)
The backend is located in `apps/api`.

1. Navigate to the backend directory:
   ```bash
   cd apps/api
   ```
2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Mac/Linux:
   source venv/bin/activate
   ```
3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure environment variables:
   Copy `.env.example` to `.env` and fill in the required values.
5. Start the backend server:
   ```bash
   uvicorn server_inference:app --reload
   ```
   *(Note: The main entry point might vary based on your environment. Check the python scripts in `apps/api/`)*

### 2. Frontend (Next.js)
The frontend is located in `apps/web`.

1. Navigate to the frontend directory:
   ```bash
   cd apps/web
   ```
2. Install the dependencies:
   ```bash
   npm install
   ```
3. Start the development server:
   ```bash
   npm run dev
   ```
4. Open [http://localhost:3000](http://localhost:3000) in your browser.

## Tech Stack
- **API**: FastAPI, LangChain, FAISS, PyTorch (YOLOv8/PaddleOCR for document ingestion).
- **Web**: Next.js, React, TailwindCSS.
