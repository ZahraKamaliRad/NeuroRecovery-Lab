"""
NeuroRecovery Lab - API Server Entrypoint (Batch 03)
Launches FastAPI with Uvicorn.
"""

import os
import sys
import uvicorn
from backend.app.config import settings

def main():
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "127.0.0.1")
    print(f"Starting NeuroRecovery Lab API on http://{host}:{port}")
    print(f"Interactive Swagger Docs: http://127.0.0.1:{port}/docs")
    print(f"Interactive ReDoc Docs:   http://127.0.0.1:{port}/redoc")
    uvicorn.run(
        "backend.app.main:app",
        host=host,
        port=port,
        reload=True if settings.APP_ENV == "development" else False,
        log_level=settings.LOG_LEVEL.lower(),
    )

if __name__ == "__main__":
    main()
