"""Domain data models for shipment-exception detection and SCOR analytics."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ExceptionCategory(str, Enum):
    CUSTOMS_HOLD = "customs_hold"
    PORT_CONGESTION = "port_congestion"
    TRANSSHIPMENT_DELAY = "transshipment_delay"
    DETENTION_DEMURRAGE_RISK = "detention_demurrage_risk"
    ETA_DRIFT = "eta_drift"
    DOCUMENTATION_MISMATCH = "documentation_mismatch"
    TEMPERATURE_EXCURSION = "temperature_excursion"
    CARRIER_CAPACITY_ROLL = "carrier_capacity_roll"
    ON_TRACK = "on_track"


@dataclass(frozen=True)
class MilestoneEvent:
    """Single carrier tracking milestone or port EDI event."""

    timestamp: str
    location: str
    status_code: str
    description: str
    dwell_hours: float = 0.0


@dataclass
class ShipmentRecord:
    """Normalized shipment record combining schedule, cost, and tracking context."""

    shipment_id: str
    lane: str
    origin_port: str
    destination_port: str
    carrier: str
    mode: str  # ocean | air | multimodal
    planned_etd: str
    planned_eta: str
    predicted_eta: str
    actual_eta: str | None = None
    cargo_value_usd: float = 0.0
    freight_cost_usd: float = 0.0
    daily_demurrage_rate_usd: float = 250.0
    free_time_hours: float = 72.0
    current_dwell_hours: float = 0.0
    transshipment_missed: bool = False
    docs_complete: bool = True
    temperature_c: float | None = None
    target_temp_min_c: float | None = None
    target_temp_max_c: float | None = None
    tracking_notes: list[str] = field(default_factory=list)
    milestones: list[MilestoneEvent] = field(default_factory=list)

    def eta_drift_hours(self) -> float:
        """Compute hours between planned ETA and current predicted/actual ETA."""
        planned = _parse_iso(self.planned_eta)
        effective = _parse_iso(self.actual_eta or self.predicted_eta)
        return round((effective - planned).total_seconds() / 3600.0, 2)

    def planned_transit_days(self) -> float:
        """Compute planned order fulfillment transit duration in days."""
        etd = _parse_iso(self.planned_etd)
        eta = _parse_iso(self.planned_eta)
        return max(0.0, round((eta - etd).total_seconds() / 86400.0, 2))

    def effective_transit_days(self) -> float:
        """Compute predicted or actual transit duration in days."""
        etd = _parse_iso(self.planned_etd)
        eta = _parse_iso(self.actual_eta or self.predicted_eta)
        return max(0.0, round((eta - etd).total_seconds() / 86400.0, 2))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class NoteClassification:
    """Result of NLP heuristic classification on carrier/customs text."""

    category: ExceptionCategory
    confidence: float
    matched_signals: list[str]
    sentiment_risk: float  # 0.0 (benign) to 1.0 (severe disruption)


@dataclass(frozen=True)
class ExceptionAlert:
    """Detected anomaly on a shipment with financial exposure and SCOR mapping."""

    shipment_id: str
    category: ExceptionCategory
    severity: Severity
    eta_drift_hours: float
    dwell_excess_hours: float
    cost_at_risk_usd: float
    confidence: float
    scor_attribute: str  # Reliability | Responsiveness | Agility | Cost | Asset Management
    summary: str
    signals: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["category"] = self.category.value
        data["severity"] = self.severity.value
        return data


@dataclass(frozen=True)
class RemediationAction:
    """Actionable copilot recommendation tied to an exception alert."""

    shipment_id: str
    priority: int
    title: str
    owner_role: str
    sla_hours: int
    action_steps: list[str]
    estimated_cost_avoided_usd: float
    scor_impact: str
    rationale: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SCORMetrics:
    """Aggregated SCOR Level-1 & Level-2 supply-chain KPIs."""

    total_shipments: int
    on_time_delivery_pct: float
    documentation_accuracy_pct: float
    perfect_order_fulfillment_pct: float
    avg_order_fulfillment_cycle_days: float
    avg_eta_drift_hours: float
    avg_dwell_hours: float
    reroute_agility_score: float
    total_freight_spend_usd: float
    total_cost_at_risk_usd: float
    demurrage_exposure_usd: float
    cost_at_risk_ratio_pct: float
    overall_scor_health_index: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CopilotReport:
    """Full end-to-end analysis output for a batch of shipments."""

    generated_at: str
    scor_metrics: SCORMetrics
    alerts: list[ExceptionAlert]
    recommendations: list[RemediationAction]
    executive_summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "generated_at": self.generated_at,
            "scor_metrics": self.scor_metrics.to_dict(),
            "alerts": [a.to_dict() for a in self.alerts],
            "recommendations": [r.to_dict() for r in self.recommendations],
            "executive_summary": self.executive_summary,
        }


def _parse_iso(value: str) -> datetime:
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    return datetime.fromisoformat(normalized)
