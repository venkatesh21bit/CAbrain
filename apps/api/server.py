"""
Uvicorn entry point.
Run: uvicorn server:app --host 0.0.0.0 --port 8000 --reload
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from src.main import app  # noqa: F401 — re-exported for uvicorn

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
