"""
FastAPI backend -- Facade generation service with user authentication.

Endpoints:
- POST /auth/register -- User registration
- POST /auth/login   -- User login
- GET  /auth/me      -- Get current user info
- POST /predict      -- Upload a semantic segmentation map and generate a facade (auth required)
- GET  /health       -- Health check
"""

import logging
import os
import uuid
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response

from auth import get_current_user
from database import engine, Base
from model_inference import semantic_to_facade
from routers.auth import router as auth_router

# ── Logging ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ── FastAPI Application ──────────────────────────────────────────────────
app = FastAPI(
    title="Facade Generation API",
    description="CycleGAN facade generation service -- input a semantic segmentation map, output a building facade",
    version="1.0.0",
)

# ── Routes ──────────────────────────────────────────────────────────────
app.include_router(auth_router)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ── Startup: auto-create database tables (development convenience) ───────
@app.on_event("startup")
def on_startup():
    """Auto-create tables in development; use init.sql for production."""
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables are ready (created if necessary)")


# ── Endpoints ────────────────────────────────────────────────────────────


@app.get("/health")
async def health():
    """Health check."""
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.post("/predict")
async def predict(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),  # authentication required
):
    """Upload a semantic segmentation map and return the generated facade (auth required).

    Accepts common image formats (PNG, JPG, etc.) and returns a PNG facade image.
    """
    # Validate content type
    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    try:
        image_bytes = await file.read()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {exc}") from exc

    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty")

    logger.info(
        "Request received: file=%s, size=%d bytes, type=%s",
        file.filename,
        len(image_bytes),
        file.content_type,
    )

    try:
        result_bytes = semantic_to_facade(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    # Optionally save artifacts for debugging
    _save_artifact(image_bytes, result_bytes, file.filename)

    logger.info("Returning result: %d bytes", len(result_bytes))

    return Response(
        content=result_bytes,
        media_type="image/png",
        headers={
            "Content-Disposition": f'attachment; filename="facade_{uuid.uuid4().hex[:8]}.png"'
        },
    )


# ── Helpers ──────────────────────────────────────────────────────────────


def _save_artifact(input_bytes: bytes, output_bytes: bytes, original_name: str | None):
    """(Debug) Save input/output to local disk."""
    try:
        stem = os.path.splitext(original_name or "unknown")[0]
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        rid = uuid.uuid4().hex[:8]
        prefix = f"{UPLOAD_DIR}/{ts}_{rid}_{stem}"

        with open(f"{prefix}_input.png", "wb") as f:
            f.write(input_bytes)
        with open(f"{prefix}_output.png", "wb") as f:
            f.write(output_bytes)

        logger.debug("Saved to %s_{input,output}.png", prefix)
    except Exception as exc:
        logger.warning("Failed to save artifact (non-fatal): %s", exc)
