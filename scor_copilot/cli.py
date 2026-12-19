"""Command-line interface for Logistics Shipment-Exception & SCOR AI Copilot."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from .models import CopilotReport
from .nlp_classifier import TrackingNoteClassifier
from .recommender import RemediationCopilot
from .sample_data import get_sample_shipments, load_shipments_from_json
from .server import serve_http


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scor_copilot",
        description="Shipment-exception detector, SCOR KPI scorer, and AI remediation copilot.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_p = subparsers.add_parser(
        "analyze",
        help="Analyze shipments for anomalies, SCOR KPIs, and remediation actions.",
    )
    analyze_p.add_argument(
        "--input",
        type=str,
        default=None,
        help="Path to a JSON file containing shipments (defaults to built-in sample dataset).",
    )
    analyze_p.add_argument(
        "--json",
        action="store_true",
        help="Output full report as JSON.",
    )

    classify_p = subparsers.add_parser(
        "classify-note",
        help="Classify a carrier tracking note or EDI remark with the NLP engine.",
    )
    classify_p.add_argument("text", type=str, help="Carrier note text to classify.")
    classify_p.add_argument("--json", action="store_true", help="Output result as JSON.")

    serve_p = subparsers.add_parser(
        "serve",
        help="Start the zero-dependency HTTP JSON API server.",
    )
    serve_p.add_argument("--host", type=str, default="127.0.0.1")
    serve_p.add_argument("--port", type=int, default=8000)

    return parser


def format_report_text(report: CopilotReport) -> str:
    """Render a readable CLI summary of the CopilotReport."""
    m = report.scor_metrics
    lines = [
        "=== SCOR Supply-Chain Health & Exception Report ===",
        f"Summary: {report.executive_summary}",
        "",
        "SCOR KPIs:",
        f"  - Shipments Analyzed : {m.total_shipments}",
        f"  - On-Time Delivery   : {m.on_time_delivery_pct}%",
        f"  - Documentation Acc. : {m.documentation_accuracy_pct}%",
        f"  - Perfect Order (POF): {m.perfect_order_fulfillment_pct}%",
        f"  - Avg Cycle Time     : {m.avg_order_fulfillment_cycle_days} days",
        f"  - Avg ETA Drift      : {m.avg_eta_drift_hours:+.1f} hours",
        f"  - Avg Dwell Time     : {m.avg_dwell_hours:.1f} hours",
        f"  - Reroute Agility    : {m.reroute_agility_score}/100",
        f"  - Cost-at-Risk       : ${m.total_cost_at_risk_usd:,.2f} (D&D: ${m.demurrage_exposure_usd:,.2f})",
        f"  - SCOR Health Index  : {m.overall_scor_health_index}/100",
        "",
        f"Detected Alerts ({len(report.alerts)}):",
    ]
    for alert in report.alerts:
        lines.append(
            f"  [{alert.severity.value.upper():8s}] {alert.shipment_id} | "
            f"{alert.category.value} | SCOR={alert.scor_attribute} | "
            f"Risk=${alert.cost_at_risk_usd:,.2f} | {alert.summary}"
        )

    lines.append("")
    lines.append(f"Prioritized Remediation Playbooks ({len(report.recommendations)}):")
    for rec in report.recommendations:
        lines.append(
            f"  #{rec.priority} {rec.shipment_id} -> {rec.title} "
            f"(Owner: {rec.owner_role}, SLA: {rec.sla_hours}h, "
            f"Est. Avoided: ${rec.estimated_cost_avoided_usd:,.2f})"
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "analyze":
        shipments = (
            load_shipments_from_json(args.input) if args.input else get_sample_shipments()
        )
        report = RemediationCopilot().analyze(shipments)
        if args.json:
            print(json.dumps(report.to_dict(), indent=2))
        else:
            print(format_report_text(report))
        return 0

    if args.command == "classify-note":
        result = TrackingNoteClassifier().classify_text(args.text)
        payload = {
            "category": result.category.value,
            "confidence": result.confidence,
            "matched_signals": result.matched_signals,
            "sentiment_risk": result.sentiment_risk,
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(
                f"Category: {payload['category']} (confidence={payload['confidence']}, "
                f"risk={payload['sentiment_risk']}, signals={payload['matched_signals']})"
            )
        return 0

    if args.command == "serve":
        serve_http(host=args.host, port=args.port)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
