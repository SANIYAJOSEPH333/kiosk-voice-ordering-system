import os
import sys

# Ensure project root is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.database.seed import seed_database
from backend.routes import menu, orders, bills, voice

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB tables & seed on startup
    print("Initializing database and ensuring seed data...")
    seed_database()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Backend API for Voice-First Restaurant Self-Ordering Kiosk",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Mount static images directory if available
base_dir = os.path.dirname(os.path.dirname(__file__))
static_images_dir = os.path.join(base_dir, "frontend", "public", "images")
if os.path.exists(static_images_dir):
    app.mount("/images", StaticFiles(directory=static_images_dir), name="images")

# Mount API Routers
app.include_router(menu.router, prefix=settings.API_V1_STR)
app.include_router(orders.router, prefix=settings.API_V1_STR)
app.include_router(bills.router, prefix=settings.API_V1_STR)
app.include_router(voice.router, prefix=settings.API_V1_STR)

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "restaurant": settings.RESTAURANT_NAME,
        "mode": "kiosk-voice-system"
    }

# Mount Frontend Distribution for Single-URL Access
dist_dir = os.path.join(base_dir, "frontend", "dist")
dist_assets_dir = os.path.join(dist_dir, "assets")
dist_index_file = os.path.join(dist_dir, "index.html")

if os.path.exists(dist_assets_dir):
    app.mount("/assets", StaticFiles(directory=dist_assets_dir), name="assets")

@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    # Allow API endpoints, docs, and images to pass through
    if full_path.startswith("api/") or full_path.startswith("docs") or full_path.startswith("openapi.json") or full_path.startswith("images/"):
        return {"detail": "Not Found"}
    if os.path.exists(dist_index_file):
        return FileResponse(dist_index_file)
    return {
        "message": "Frontend build not found. Please run 'npm run build' inside frontend directory.",
        "api_docs": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
