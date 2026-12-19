"""Zero-dependency HTTP JSON API server and FastAPI adapter."""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .nlp_classifier import TrackingNoteClassifier
from .recommender import RemediationCopilot
from .sample_data import get_sample_shipments, shipment_from_dict


def run_analysis_payload(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run copilot analysis on request payload or built-in sample shipments."""
    if payload and "shipments" in payload:
        raw_shipments = payload["shipments"]
        if not isinstance(raw_shipments, list):
            raise ValueError("'shipments' must be a JSON array")
        shipments = [shipment_from_dict(item) for item in raw_shipments]
    else:
        shipments = get_sample_shipments()

    copilot = RemediationCopilot()
    report = copilot.analyze(shipments)
    return report.to_dict()


class CopilotHTTPHandler(BaseHTTPRequestHandler):
    """REST JSON handler using Python standard library only."""

    server_version = "SCORCopilotHTTP/0.1"

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._write_json(HTTPStatus.OK, {"status": "ok", "service": "scor-copilot"})
            return

        if self.path == "/api/shipments":
            shipments = [s.to_dict() for s in get_sample_shipments()]
            self._write_json(HTTPStatus.OK, {"shipments": shipments})
            return

        if self.path == "/api/analyze" or self.path == "/api/scor":
            report = run_analysis_payload(None)
            self._write_json(HTTPStatus.OK, report)
            return

        self._write_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown route: {self.path}"})

    def do_POST(self) -> None:  # noqa: N802
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            payload = json.loads(raw_body.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object")
        except (ValueError, json.JSONDecodeError) as exc:
            self._write_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        if self.path == "/api/analyze":
            try:
                result = run_analysis_payload(payload)
            except (KeyError, TypeError, ValueError) as exc:
                self._write_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return
            self._write_json(HTTPStatus.OK, result)
            return

        if self.path == "/api/classify-note":
            text = str(payload.get("text", ""))
            classifier = TrackingNoteClassifier()
            res = classifier.classify_text(text)
            self._write_json(
                HTTPStatus.OK,
                {
                    "category": res.category.value,
                    "confidence": res.confidence,
                    "matched_signals": res.matched_signals,
                    "sentiment_risk": res.sentiment_risk,
                },
            )
            return

        self._write_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown route: {self.path}"})

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _write_json(self, status: HTTPStatus, data: dict[str, Any]) -> None:
        encoded = json.dumps(data, indent=2).encode("utf-8")
        self.send_response(status)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def create_http_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    """Create a ThreadingHTTPServer instance ready to serve."""
    return ThreadingHTTPServer((host, port), CopilotHTTPHandler)


def serve_http(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start blocking HTTP server until interrupted."""
    server = create_http_server(host=host, port=port)
    print(f"SCOR Copilot stdlib API listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
