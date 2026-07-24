# VJ Brain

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
