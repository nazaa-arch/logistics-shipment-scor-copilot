"""Actionable AI Remediation Copilot mapping anomalies & SCOR KPIs to playbooks."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timezone

from .detector import ShipmentAnomalyDetector
from .models import (
    CopilotReport,
    ExceptionAlert,
    ExceptionCategory,
    RemediationAction,
    SCORMetrics,
    Severity,
    ShipmentRecord,
)
from .scor import SCORCalculator

_PLAYBOOKS: dict[ExceptionCategory, dict[str, object]] = {
    ExceptionCategory.CUSTOMS_HOLD: {
        "title": "Expedite Customs Clearance & Pre-File Broker Packet",
        "owner_role": "Customs & Trade Compliance Lead",
        "sla_hours": 6,
        "savings_factor": 0.65,
        "scor_impact": "Protects Reliability (POF %) and caps Cost (demurrage accrual)",
        "steps": [
            "Audit HS classification, commercial invoice, and certificate of origin for discrepancies.",
            "Trigger pre-clearance broker escalation with port customs desk before LFD cutoff.",
            "Notify consignee warehouse to reserve priority dock slot upon customs release.",
        ],
    },
    ExceptionCategory.PORT_CONGESTION: {
        "title": "Activate Port Diversion or Priority Berth/Rail Slot",
        "owner_role": "Ocean Operations & Carrier Manager",
        "sla_hours": 12,
        "savings_factor": 0.50,
        "scor_impact": "Improves Responsiveness (Order Cycle Time) and Agility",
        "steps": [
            "Evaluate alternate discharge port or inland intermodal rail ramp with carrier.",
            "Split urgent SKUs to air-sea bridge or regional safety stock buffer.",
            "Update downstream ERP/WMS promise dates to prevent customer SLA breach.",
        ],
    },
    ExceptionCategory.TRANSSHIPMENT_DELAY: {
        "title": "Rebook Next-Available Feeder & Protect Downstream Assembly",
        "owner_role": "Global Routing & Control Tower Lead",
        "sla_hours": 8,
        "savings_factor": 0.55,
        "scor_impact": "Restores Agility (Upside Adaptability) and Reliability",
        "steps": [
            "Lock confirmed space on next feeder sailing or partner alliance vessel.",
            "Assess split-shipment partial air uplift for high-margin backorder lines.",
            "Recalculate safety stock days-of-supply at destination DC.",
        ],
    },
    ExceptionCategory.DETENTION_DEMURRAGE_RISK: {
        "title": "Execute Immediate Gate-Out & Chassis Dispatch Before LFD",
        "owner_role": "Drayage & Yard Dispatch Coordinator",
        "sla_hours": 4,
        "savings_factor": 0.78,
        "scor_impact": "Directly reduces Cost (D&D Exposure) and Asset Dwell Time",
        "steps": [
            "Dispatch dedicated drayage carrier with pre-cleared terminal appointment.",
            "Request 48-hour free-time extension from carrier rep citing terminal bottleneck.",
            "Transload container to regional cross-dock to accelerate empty equipment return.",
        ],
    },
    ExceptionCategory.DOCUMENTATION_MISMATCH: {
        "title": "Issue Amended Bill of Lading & Telex Release Override",
        "owner_role": "Export/Import Documentation Specialist",
        "sla_hours": 4,
        "savings_factor": 0.80,
        "scor_impact": "Boosts Reliability (Documentation Accuracy %)",
        "steps": [
            "Reconcile B/L weight, consignee tax ID, and packing list quantities with shipper.",
            "Submit electronic telex release / B/L manifest amendment to carrier EDI desk.",
            "Confirm broker receipt of corrected packet before vessel arrival.",
        ],
    },
    ExceptionCategory.TEMPERATURE_EXCURSION: {
        "title": "Quarantine Reefer Unit & Run Cold-Chain QA Protocol",
        "owner_role": "Cold-Chain Quality & Risk Officer",
        "sla_hours": 2,
        "savings_factor": 0.60,
        "scor_impact": "Protects Asset Management & prevents total cargo write-off",
        "steps": [
            "Instruct terminal/carrier to verify reefer genset power and setpoint immediately.",
            "Pull continuous IoT logger trace to calculate Mean Kinetic Temperature exposure.",
            "Trigger backup replenishment order for compromised perishable lots.",
        ],
    },
    ExceptionCategory.CARRIER_CAPACITY_ROLL: {
        "title": "Shift Rolled Booking to Backup Contracted Carrier Allocation",
        "owner_role": "Procurement & Capacity Planning Lead",
        "sla_hours": 8,
        "savings_factor": 0.52,
        "scor_impact": "Raises Agility and preserves Delivery Commit Date",
        "steps": [
            "Invoke secondary carrier contract allocation or spot-market NVOCC space.",
            "File carrier service-failure notice to waive roll-over storage fees.",
            "Re-sequence production/fulfillment schedule at destination facility.",
        ],
    },
    ExceptionCategory.ETA_DRIFT: {
        "title": "Re-Baseline Customer Promise Dates & Stage Buffer Inventory",
        "owner_role": "Supply-Chain Control Tower Analyst",
        "sla_hours": 12,
        "savings_factor": 0.45,
        "scor_impact": "Stabilizes Responsiveness and customer SLA communication",
        "steps": [
            "Verify AIS vessel position against carrier schedule to confirm net delay.",
            "Reallocate regional DC stock to cover near-term customer orders.",
            "Send proactive revised ETA notice to commercial & account teams.",
        ],
    },
}


class RemediationCopilot:
    """Orchestrates anomaly detection, SCOR KPI scoring, and remediation playbooks."""

    def __init__(
        self,
        detector: ShipmentAnomalyDetector | None = None,
        scor_calculator: SCORCalculator | None = None,
    ) -> None:
        self.detector = detector or ShipmentAnomalyDetector()
        self.scor_calculator = scor_calculator or SCORCalculator()

    def analyze(self, shipments: Sequence[ShipmentRecord]) -> CopilotReport:
        """Run full pipeline and return a structured CopilotReport."""
        alerts = self.detector.detect_batch(shipments)
        scor_metrics = self.scor_calculator.compute(shipments, alerts)
        recommendations = self.recommend(alerts)
        executive_summary = self._build_executive_summary(scor_metrics, alerts, recommendations)

        return CopilotReport(
            generated_at=datetime.now(timezone.utc).isoformat(),
            scor_metrics=scor_metrics,
            alerts=alerts,
            recommendations=recommendations,
            executive_summary=executive_summary,
        )

    def recommend(self, alerts: Sequence[ExceptionAlert]) -> list[RemediationAction]:
        """Generate prioritized remediation actions from detected alerts."""
        actions: list[RemediationAction] = []
        for idx, alert in enumerate(alerts, start=1):
            playbook = _PLAYBOOKS.get(alert.category, _PLAYBOOKS[ExceptionCategory.ETA_DRIFT])
            sla_hours = int(playbook["sla_hours"])  # type: ignore[arg-type]
            if alert.severity == Severity.CRITICAL:
                sla_hours = max(1, sla_hours // 2)

            savings_factor = float(playbook["savings_factor"])  # type: ignore[arg-type]
            estimated_avoided = round(alert.cost_at_risk_usd * savings_factor, 2)

            steps = list(playbook["steps"])  # type: ignore[arg-type]
            rationale = (
                f"Detected {alert.category.value.replace('_', ' ')} ({alert.severity.value}) "
                f"impacting SCOR {alert.scor_attribute}; signals: {', '.join(alert.signals[:4])}."
            )

            actions.append(
                RemediationAction(
                    shipment_id=alert.shipment_id,
                    priority=idx,
                    title=str(playbook["title"]),
                    owner_role=str(playbook["owner_role"]),
                    sla_hours=sla_hours,
                    action_steps=steps,
                    estimated_cost_avoided_usd=estimated_avoided,
                    scor_impact=str(playbook["scor_impact"]),
                    rationale=rationale,
                )
            )
        return actions

    def _build_executive_summary(
        self,
        metrics: SCORMetrics,
        alerts: Sequence[ExceptionAlert],
        recommendations: Sequence[RemediationAction],
    ) -> str:
        if metrics.total_shipments == 0:
            return "No shipments supplied for analysis."
        if not alerts:
            return (
                f"All {metrics.total_shipments} shipments are operating within SCOR thresholds "
                f"(POF {metrics.perfect_order_fulfillment_pct}%, "
                f"Health Index {metrics.overall_scor_health_index}/100)."
            )

        critical_count = sum(1 for a in alerts if a.severity == Severity.CRITICAL)
        high_count = sum(1 for a in alerts if a.severity == Severity.HIGH)
        potential_savings = sum(r.estimated_cost_avoided_usd for r in recommendations)
        top_alert = alerts[0]

        return (
            f"Analyzed {metrics.total_shipments} shipments: flagged {len(alerts)} exceptions "
            f"({critical_count} critical, {high_count} high) with "
            f"${metrics.total_cost_at_risk_usd:,.0f} total cost-at-risk "
            f"(${metrics.demurrage_exposure_usd:,.0f} D&D exposure). "
            f"SCOR POF is {metrics.perfect_order_fulfillment_pct}% and Health Index is "
            f"{metrics.overall_scor_health_index}/100. Top priority: {top_alert.shipment_id} "
            f"({top_alert.category.value.replace('_', ' ')}). Executing all {len(recommendations)} "
            f"copilot playbooks can avoid an estimated ${potential_savings:,.0f}."
        )
