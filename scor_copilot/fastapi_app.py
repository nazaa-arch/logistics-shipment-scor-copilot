"""Optional FastAPI application adapter (requires `fastapi` + `uvicorn` installed)."""

from __future__ import annotations

from typing import Any

from .nlp_classifier import TrackingNoteClassifier
from .sample_data import get_sample_shipments
from .server import run_analysis_payload


def create_fastapi_app() -> Any:
    """Build a FastAPI app wrapping the core SCOR Copilot engine."""
    try:
        from fastapi import FastAPI, HTTPException
        from fastapi.middleware.cors import CORSMiddleware
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "FastAPI is not installed. Run `pip install fastapi uvicorn` or use "
            "`python -m scor_copilot serve` for the zero-dependency stdlib server."
        ) from exc

    app = FastAPI(
        title="Logistics Shipment-Exception & SCOR AI Copilot API",
        version="0.1.0",
        description="Shipment anomaly detection, NLP note classification, and SCOR KPI copilot.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "scor-copilot-fastapi"}

    @app.get("/api/shipments")
    def list_shipments() -> dict[str, Any]:
        return {"shipments": [s.to_dict() for s in get_sample_shipments()]}

    @app.get("/api/analyze")
    def analyze_sample() -> dict[str, Any]:
        return run_analysis_payload(None)

    @app.post("/api/analyze")
    def analyze_custom(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return run_analysis_payload(payload)
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/classify-note")
    def classify_note(payload: dict[str, Any]) -> dict[str, Any]:
        classifier = TrackingNoteClassifier()
        res = classifier.classify_text(str(payload.get("text", "")))
        return {
            "category": res.category.value,
            "confidence": res.confidence,
            "matched_signals": res.matched_signals,
            "sentiment_risk": res.sentiment_risk,
        }

    return app
