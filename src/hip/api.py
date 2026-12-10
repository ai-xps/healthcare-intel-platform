from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from hip.config import get_settings
from hip.models import AskRequest, AskResponse
from hip.service import RagService
from hip.tracing.otel import configure_tracing

ROOT = Path(__file__).resolve().parents[2]


@lru_cache
def get_service() -> RagService:
    import os

    configure_tracing(enable_console=True)
    settings = get_settings()
    # Default local API uses in-memory vectors so unit/demo without Docker works.
    # Compose sets HIP_USE_QDRANT=1.
    use_qdrant = os.getenv("HIP_USE_QDRANT", "0") == "1"
    return RagService.create(settings, use_qdrant=use_qdrant)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Healthcare Intelligence Platform",
        description=(
            "Teaching RAG service on synthetic documents. "
            "Not clinically validated. Do not use for patient care."
        ),
        version="0.1.0",
    )

    demo_dir = ROOT / "demo"
    if demo_dir.exists():
        app.mount("/static", StaticFiles(directory=demo_dir), name="static")

    @app.get("/")
    def root():
        index = demo_dir / "index.html"
        if index.exists():
            return FileResponse(index)
        return {
            "service": "healthcare-intel-platform",
            "clinical_use": False,
            "validation": "not_clinically_validated",
        }

    @app.get("/health")
    def health():
        return {"status": "ok", "clinical_use": False}

    @app.post("/ask", response_model=AskResponse)
    def ask(request: AskRequest) -> AskResponse:
        return get_service().ask(request)

    return app


app = create_app()
