"""Built-in realistic sample shipments and JSON loader utilities."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import MilestoneEvent, ShipmentRecord


def get_sample_shipments() -> list[ShipmentRecord]:
    """Return a realistic multi-lane shipment dataset for demos and tests."""
    return [
        ShipmentRecord(
            shipment_id="SHP-2026-101",
            lane="CNSHA -> USLAX",
            origin_port="CNSHA",
            destination_port="USLAX",
            carrier="COSCO",
            mode="ocean",
            planned_etd="2026-12-01T08:00:00Z",
            planned_eta="2026-12-15T12:00:00Z",
            predicted_eta="2026-12-18T18:00:00Z",
            cargo_value_usd=185000.0,
            freight_cost_usd=6400.0,
            daily_demurrage_rate_usd=320.0,
            free_time_hours=72.0,
            current_dwell_hours=118.0,
            docs_complete=True,
            tracking_notes=[
                "Vessel waiting at anchorage due to severe terminal congestion and crane backlog.",
                "Last free day approaching; gate-out pickup delayed.",
            ],
            milestones=[
                MilestoneEvent(
                    timestamp="2026-12-01T09:15:00Z",
                    location="Shanghai Yangshan",
                    status_code="VDL",
                    description="Vessel departed on schedule",
                    dwell_hours=14.0,
                ),
                MilestoneEvent(
                    timestamp="2026-12-15T10:00:00Z",
                    location="San Pedro Bay",
                    status_code="ARR",
                    description="Anchored awaiting berth queue",
                    dwell_hours=118.0,
                ),
            ],
        ),
        ShipmentRecord(
            shipment_id="SHP-2026-102",
            lane="IDJKT -> NLRTM",
            origin_port="IDJKT",
            destination_port="NLRTM",
            carrier="MAERSK",
            mode="ocean",
            planned_etd="2026-11-28T06:00:00Z",
            planned_eta="2026-12-17T10:00:00Z",
            predicted_eta="2026-12-21T16:00:00Z",
            cargo_value_usd=240000.0,
            freight_cost_usd=7800.0,
            daily_demurrage_rate_usd=290.0,
            free_time_hours=72.0,
            current_dwell_hours=84.0,
            transshipment_missed=True,
            docs_complete=False,
            tracking_notes=[
                "Customs hold triggered at transshipment hub: red channel X-ray inspection and HS code mismatch.",
                "Missed feeder connection; B/L amendment pending telex release.",
            ],
        ),
        ShipmentRecord(
            shipment_id="SHP-2026-103",
            lane="SGSIN -> AUSYD",
            origin_port="SGSIN",
            destination_port="AUSYD",
            carrier="ONE",
            mode="ocean",
            planned_etd="2026-12-08T10:00:00Z",
            planned_eta="2026-12-16T08:00:00Z",
            predicted_eta="2026-12-17T14:00:00Z",
            cargo_value_usd=142000.0,
            freight_cost_usd=5200.0,
            daily_demurrage_rate_usd=350.0,
            free_time_hours=48.0,
            current_dwell_hours=36.0,
            temperature_c=6.8,
            target_temp_min_c=2.0,
            target_temp_max_c=4.0,
            docs_complete=True,
            tracking_notes=[
                "Reefer container temperature excursion detected; genset fault alarm reported.",
            ],
        ),
        ShipmentRecord(
            shipment_id="SHP-2026-104",
            lane="DEHAM -> USNYC",
            origin_port="DEHAM",
            destination_port="USNYC",
            carrier="HAPAG-LLOYD",
            mode="ocean",
            planned_etd="2026-12-05T12:00:00Z",
            planned_eta="2026-12-16T12:00:00Z",
            predicted_eta="2026-12-16T14:00:00Z",
            cargo_value_usd=95000.0,
            freight_cost_usd=4100.0,
            daily_demurrage_rate_usd=250.0,
            free_time_hours=72.0,
            current_dwell_hours=24.0,
            docs_complete=True,
            tracking_notes=[
                "Customs cleared; gate in complete, in transit normal with no exceptions.",
            ],
        ),
        ShipmentRecord(
            shipment_id="SHP-2026-105",
            lane="TWKHH -> JPTYO",
            origin_port="TWKHH",
            destination_port="JPTYO",
            carrier="EVERGREEN",
            mode="air",
            planned_etd="2026-12-14T04:00:00Z",
            planned_eta="2026-12-15T18:00:00Z",
            predicted_eta="2026-12-16T22:00:00Z",
            cargo_value_usd=110000.0,
            freight_cost_usd=4800.0,
            daily_demurrage_rate_usd=210.0,
            free_time_hours=48.0,
            current_dwell_hours=56.0,
            docs_complete=True,
            tracking_notes=[
                "Booking rolled over due to space constraint; demurrage free time exceeded.",
            ],
        ),
    ]


def load_shipments_from_json(path: str | Path) -> list[ShipmentRecord]:
    """Load ShipmentRecord instances from a JSON file."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "shipments" in raw:
        raw = raw["shipments"]
    if not isinstance(raw, list):
        raise ValueError("JSON input must be a list of shipments or {'shipments': [...]}")
    return [shipment_from_dict(item) for item in raw]


def shipment_from_dict(data: dict[str, Any]) -> ShipmentRecord:
    """Deserialize a dictionary into a ShipmentRecord."""
    milestones = [
        MilestoneEvent(
            timestamp=str(m["timestamp"]),
            location=str(m["location"]),
            status_code=str(m["status_code"]),
            description=str(m["description"]),
            dwell_hours=float(m.get("dwell_hours", 0.0)),
        )
        for m in data.get("milestones", [])
    ]
    return ShipmentRecord(
        shipment_id=str(data["shipment_id"]),
        lane=str(data["lane"]),
        origin_port=str(data["origin_port"]),
        destination_port=str(data["destination_port"]),
        carrier=str(data["carrier"]),
        mode=str(data.get("mode", "ocean")),
        planned_etd=str(data["planned_etd"]),
        planned_eta=str(data["planned_eta"]),
        predicted_eta=str(data["predicted_eta"]),
        actual_eta=data.get("actual_eta"),
        cargo_value_usd=float(data.get("cargo_value_usd", 0.0)),
        freight_cost_usd=float(data.get("freight_cost_usd", 0.0)),
        daily_demurrage_rate_usd=float(data.get("daily_demurrage_rate_usd", 250.0)),
        free_time_hours=float(data.get("free_time_hours", 72.0)),
        current_dwell_hours=float(data.get("current_dwell_hours", 0.0)),
        transshipment_missed=bool(data.get("transshipment_missed", False)),
        docs_complete=bool(data.get("docs_complete", True)),
        temperature_c=(
            float(data["temperature_c"]) if data.get("temperature_c") is not None else None
        ),
        target_temp_min_c=(
            float(data["target_temp_min_c"])
            if data.get("target_temp_min_c") is not None
            else None
        ),
        target_temp_max_c=(
            float(data["target_temp_max_c"])
            if data.get("target_temp_max_c") is not None
            else None
        ),
        tracking_notes=[str(n) for n in data.get("tracking_notes", [])],
        milestones=milestones,
    )
