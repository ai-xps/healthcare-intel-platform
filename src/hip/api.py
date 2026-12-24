from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from hip.auth import verify_api_key
from hip.config import get_settings
from hip.govern.mcp import handle_mcp
from hip.govern.models import ClaimDecision, GovernClaimRequest, GovernClaimResponse, TraceRecord
from hip.govern.store import TraceStore
from hip.govern.workflow import GovernWorkflow
from hip.models import AskRequest, AskResponse, RetrieveRequest, RetrieveResponse
from hip.service import RagService
from hip.tracing.otel import configure_tracing

ROOT = Path(__file__).resolve().parents[2]

# Four synthetic teaching documents. /health returns 503 if any are missing.
REQUIRED_SYNTHETIC = (
    "northmere-hand-hygiene.md",
    "northmere-visitor-laptop.md",
    "northmere-medicines-cupboard.md",
    "northmere-acs-chest-pain.md",
)


@lru_cache
def get_service() -> RagService:
    import os

    configure_tracing(enable_console=True)
    settings = get_settings()
    # Default local API uses in-memory vectors so unit/demo without Docker works.
    # Compose sets HIP_USE_QDRANT=1.
    use_qdrant = os.getenv("HIP_USE_QDRANT", "0") == "1"
    return RagService.create(settings, use_qdrant=use_qdrant)


@lru_cache
def get_trace_store() -> TraceStore:
    return TraceStore(get_settings().trace_dir)


def get_govern() -> GovernWorkflow:
    settings = get_settings()
    return GovernWorkflow(
        get_service(),
        get_trace_store(),
        timeout_seconds=settings.govern_timeout_seconds,
        max_retries=settings.govern_max_retries,
    )


def corpus_data_ok() -> tuple[bool, list[str]]:
    """Data check for the deploy health monitor. Synthetic files only."""
    data_dir = get_settings().data_dir
    missing = [name for name in REQUIRED_SYNTHETIC if not (data_dir / name).is_file()]
    return (not missing, missing)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Healthcare Intelligence Platform",
        description=(
            "Teaching RAG service on synthetic documents. "
            "Not clinically validated. Do not use for patient care. "
            "Not a production agent, not a bank system, and not the NHS system."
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
            "limits": [
                "synthetic_or_public_data_only",
                "not_a_production_agent",
                "not_a_bank_system",
                "not_the_nhs_system",
            ],
        }

    @app.get("/health")
    def health():
        ok, missing = corpus_data_ok()
        body = {
            "status": "ok" if ok else "degraded",
            "clinical_use": False,
            "validation": "not_clinically_validated",
            "limits": [
                "synthetic_or_public_data_only",
                "not_a_production_agent",
                "not_a_bank_system",
                "not_the_nhs_system",
            ],
        }
        if not ok:
            body["missing_synthetic"] = missing
            return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content=body)
        return body

    @app.get("/documents")
    def documents():
        # Catalogue only. Building the service also builds the indexes.
        return {
            "clinical_use": False,
            "validation": "not_clinically_validated",
            "note": (
                "DocumentReference-shaped catalogue of fictional documents. "
                "No Patient resource. Not for patient care."
            ),
            "documents": get_service().document_references,
        }

    @app.post("/ask", response_model=AskResponse)
    def ask(
        request: AskRequest,
        _: None = Depends(verify_api_key),
    ) -> AskResponse:
        # verify_api_key is a no-op when HIP_API_KEY is unset, so the local
        # demo stays open. A set key is a shared secret, not a corpus login.
        return get_service().ask(request)

    @app.post("/retrieve", response_model=RetrieveResponse)
    def retrieve(
        request: RetrieveRequest,
        _: None = Depends(verify_api_key),
    ) -> RetrieveResponse:
        """Return citations only. The extractive writer is not called."""
        return get_service().retrieve_citations(request)

    @app.post("/govern/claims", response_model=GovernClaimResponse)
    def govern_start(
        request: GovernClaimRequest,
        _: None = Depends(verify_api_key),
    ) -> GovernClaimResponse:
        """Retrieve, extract one claim, require a source span, stop for a human."""
        return get_govern().start(request)

    @app.post("/govern/claims/{trace_id}/decision", response_model=GovernClaimResponse)
    def govern_decide(
        trace_id: str,
        body: ClaimDecision,
        _: None = Depends(verify_api_key),
    ) -> GovernClaimResponse:
        """Human yes/no only. Nothing is approved without this step."""
        return get_govern().decide(trace_id, body)

    @app.get("/govern/claims/{trace_id}", response_model=TraceRecord)
    def govern_get(
        trace_id: str,
        _: None = Depends(verify_api_key),
    ) -> TraceRecord:
        record = get_govern().get(trace_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Trace not found")
        return record

    @app.post("/mcp")
    def mcp_endpoint(
        payload: dict,
        _: None = Depends(verify_api_key),
    ) -> dict:
        """MCP familiarity: initialize, tools/list, tools/call for read_claim_trace only."""
        return handle_mcp(get_trace_store(), payload)

    return app


app = create_app()
