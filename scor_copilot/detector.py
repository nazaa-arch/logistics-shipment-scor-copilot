"""Portcast-inspired shipment anomaly and cost-risk detection engine."""

from __future__ import annotations

import statistics
from collections.abc import Sequence

from .models import (
    ExceptionAlert,
    ExceptionCategory,
    Severity,
    ShipmentRecord,
)
from .nlp_classifier import TrackingNoteClassifier

_CATEGORY_TO_SCOR: dict[ExceptionCategory, str] = {
    ExceptionCategory.CUSTOMS_HOLD: "Reliability",
    ExceptionCategory.PORT_CONGESTION: "Responsiveness",
    ExceptionCategory.TRANSSHIPMENT_DELAY: "Agility",
    ExceptionCategory.DETENTION_DEMURRAGE_RISK: "Cost",
    ExceptionCategory.ETA_DRIFT: "Reliability",
    ExceptionCategory.DOCUMENTATION_MISMATCH: "Reliability",
    ExceptionCategory.TEMPERATURE_EXCURSION: "Asset Management",
    ExceptionCategory.CARRIER_CAPACITY_ROLL: "Agility",
    ExceptionCategory.ON_TRACK: "Reliability",
}


class ShipmentAnomalyDetector:
    """Detects schedule, dwell, cold-chain, documentation, and cost-risk anomalies."""

    def __init__(
        self,
        eta_drift_threshold_hours: float = 18.0,
        critical_eta_drift_hours: float = 72.0,
        dwell_zscore_threshold: float = 1.65,
        classifier: TrackingNoteClassifier | None = None,
    ) -> None:
        self.eta_drift_threshold_hours = eta_drift_threshold_hours
        self.critical_eta_drift_hours = critical_eta_drift_hours
        self.dwell_zscore_threshold = dwell_zscore_threshold
        self.classifier = classifier or TrackingNoteClassifier()

    def detect_batch(self, shipments: Sequence[ShipmentRecord]) -> list[ExceptionAlert]:
        """Analyze a cohort of shipments and return alerts ordered by risk."""
        if not shipments:
            return []

        dwell_values = [max(0.0, s.current_dwell_hours) for s in shipments]
        dwell_mean = statistics.fmean(dwell_values)
        dwell_std = statistics.pstdev(dwell_values) if len(dwell_values) > 1 else 0.0

        alerts: list[ExceptionAlert] = []
        for shipment in shipments:
            alert = self.detect_shipment(
                shipment=shipment,
                cohort_dwell_mean=dwell_mean,
                cohort_dwell_std=dwell_std,
            )
            if alert is not None:
                alerts.append(alert)

        severity_rank = {
            Severity.CRITICAL: 4,
            Severity.HIGH: 3,
            Severity.MEDIUM: 2,
            Severity.LOW: 1,
        }
        alerts.sort(
            key=lambda a: (severity_rank[a.severity], a.cost_at_risk_usd, a.eta_drift_hours),
            reverse=True,
        )
        return alerts

    def detect_shipment(
        self,
        shipment: ShipmentRecord,
        cohort_dwell_mean: float = 36.0,
        cohort_dwell_std: float = 20.0,
    ) -> ExceptionAlert | None:
        """Evaluate a single shipment for operational anomalies and cost exposure."""
        eta_drift = shipment.eta_drift_hours()
        dwell_excess = max(0.0, shipment.current_dwell_hours - shipment.free_time_hours)
        dwell_z = (
            (shipment.current_dwell_hours - cohort_dwell_mean) / cohort_dwell_std
            if cohort_dwell_std > 1e-6
            else 0.0
        )

        milestone_texts = [
            f"{m.status_code} {m.description} {m.location}" for m in shipment.milestones
        ]
        note_result = self.classifier.classify_notes([*shipment.tracking_notes, *milestone_texts])

        temp_excursion = _has_temperature_excursion(shipment)
        has_eta_anomaly = eta_drift >= self.eta_drift_threshold_hours
        has_dwell_anomaly = dwell_excess > 0 or dwell_z >= self.dwell_zscore_threshold
        has_doc_issue = not shipment.docs_complete
        has_nlp_exception = note_result.category != ExceptionCategory.ON_TRACK

        if not any(
            [
                temp_excursion,
                has_doc_issue,
                shipment.transshipment_missed,
                has_eta_anomaly,
                has_dwell_anomaly,
                has_nlp_exception,
            ]
        ):
            return None

        category = self._resolve_primary_category(
            shipment=shipment,
            temp_excursion=temp_excursion,
            has_doc_issue=has_doc_issue,
            dwell_excess=dwell_excess,
            eta_drift=eta_drift,
            nlp_category=note_result.category,
        )
        cost_at_risk = self._estimate_cost_at_risk(
            shipment=shipment,
            category=category,
            eta_drift=eta_drift,
            dwell_excess=dwell_excess,
            temp_excursion=temp_excursion,
        )
        severity = self._classify_severity(
            eta_drift=eta_drift,
            dwell_excess=dwell_excess,
            cost_at_risk=cost_at_risk,
            cargo_value=shipment.cargo_value_usd,
            temp_excursion=temp_excursion,
            sentiment_risk=note_result.sentiment_risk,
        )

        signals = list(note_result.matched_signals)
        if has_eta_anomaly:
            signals.append(f"eta_drift:{eta_drift:+.1f}h")
        if dwell_excess > 0:
            signals.append(f"dwell_over_free_time:{dwell_excess:.1f}h")
        if shipment.transshipment_missed:
            signals.append("missed_transshipment_connection")
        if has_doc_issue:
            signals.append("incomplete_trade_docs")
        if temp_excursion:
            signals.append(f"temp_excursion:{shipment.temperature_c}C")

        confidence = max(
            note_result.confidence,
            0.88 if (temp_excursion or shipment.transshipment_missed or has_eta_anomaly) else 0.75,
        )

        summary = _build_alert_summary(
            shipment=shipment,
            category=category,
            eta_drift=eta_drift,
            dwell_excess=dwell_excess,
            cost_at_risk=cost_at_risk,
        )

        return ExceptionAlert(
            shipment_id=shipment.shipment_id,
            category=category,
            severity=severity,
            eta_drift_hours=eta_drift,
            dwell_excess_hours=round(dwell_excess, 2),
            cost_at_risk_usd=round(cost_at_risk, 2),
            confidence=round(min(0.99, confidence), 3),
            scor_attribute=_CATEGORY_TO_SCOR[category],
            summary=summary,
            signals=signals,
        )

    def _resolve_primary_category(
        self,
        shipment: ShipmentRecord,
        temp_excursion: bool,
        has_doc_issue: bool,
        dwell_excess: float,
        eta_drift: float,
        nlp_category: ExceptionCategory,
    ) -> ExceptionCategory:
        if temp_excursion:
            return ExceptionCategory.TEMPERATURE_EXCURSION
        if shipment.transshipment_missed:
            return ExceptionCategory.TRANSSHIPMENT_DELAY
        if nlp_category in (
            ExceptionCategory.CUSTOMS_HOLD,
            ExceptionCategory.PORT_CONGESTION,
            ExceptionCategory.CARRIER_CAPACITY_ROLL,
            ExceptionCategory.DOCUMENTATION_MISMATCH,
        ):
            return nlp_category
        if has_doc_issue:
            return ExceptionCategory.DOCUMENTATION_MISMATCH
        if dwell_excess >= 24.0 or nlp_category == ExceptionCategory.DETENTION_DEMURRAGE_RISK:
            return ExceptionCategory.DETENTION_DEMURRAGE_RISK
        if eta_drift >= self.eta_drift_threshold_hours:
            return ExceptionCategory.ETA_DRIFT
        return nlp_category

    def _estimate_cost_at_risk(
        self,
        shipment: ShipmentRecord,
        category: ExceptionCategory,
        eta_drift: float,
        dwell_excess: float,
        temp_excursion: bool,
    ) -> float:
        # Demurrage/detention accrual based on excess hours over free time
        excess_days = max(0.0, dwell_excess / 24.0)
        if dwell_excess > 0:
            excess_days = max(1.0, excess_days)
        demurrage_cost = excess_days * shipment.daily_demurrage_rate_usd

        # Working-capital holding & late-delivery SLA penalty proportional to delay & cargo value
        delay_days = max(0.0, eta_drift / 24.0)
        sla_penalty = shipment.cargo_value_usd * min(0.06, 0.0045 * delay_days)

        # Spoilage risk for cold-chain excursion
        spoilage_risk = shipment.cargo_value_usd * 0.22 if temp_excursion else 0.0

        # Reroute / expedite surcharge for missed transshipment or capacity roll
        reroute_surcharge = 0.0
        if category in (
            ExceptionCategory.TRANSSHIPMENT_DELAY,
            ExceptionCategory.CARRIER_CAPACITY_ROLL,
        ):
            reroute_surcharge = max(450.0, shipment.freight_cost_usd * 0.18)

        return demurrage_cost + sla_penalty + spoilage_risk + reroute_surcharge

    def _classify_severity(
        self,
        eta_drift: float,
        dwell_excess: float,
        cost_at_risk: float,
        cargo_value: float,
        temp_excursion: bool,
        sentiment_risk: float,
    ) -> Severity:
        value_ratio = (cost_at_risk / cargo_value) if cargo_value > 0 else 0.0
        if (
            temp_excursion
            or eta_drift >= self.critical_eta_drift_hours
            or dwell_excess >= 72.0
            or cost_at_risk >= 10000.0
            or value_ratio >= 0.10
        ):
            return Severity.CRITICAL
        if (
            eta_drift >= 36.0
            or dwell_excess >= 24.0
            or cost_at_risk >= 3500.0
            or sentiment_risk >= 0.78
        ):
            return Severity.HIGH
        if eta_drift >= self.eta_drift_threshold_hours or dwell_excess > 0 or cost_at_risk >= 800.0:
            return Severity.MEDIUM
        return Severity.LOW


def _has_temperature_excursion(shipment: ShipmentRecord) -> bool:
    if shipment.temperature_c is None:
        return False
    if shipment.target_temp_min_c is not None and shipment.temperature_c < shipment.target_temp_min_c:
        return True
    if shipment.target_temp_max_c is not None and shipment.temperature_c > shipment.target_temp_max_c:
        return True
    return False


def _build_alert_summary(
    shipment: ShipmentRecord,
    category: ExceptionCategory,
    eta_drift: float,
    dwell_excess: float,
    cost_at_risk: float,
) -> str:
    label = category.value.replace("_", " ").title()
    parts = [f"{label} on {shipment.lane} ({shipment.carrier})"]
    if eta_drift > 0:
        parts.append(f"ETA drift +{eta_drift:.1f}h")
    if dwell_excess > 0:
        parts.append(f"{dwell_excess:.1f}h past free time")
    parts.append(f"est. ${cost_at_risk:,.0f} cost-at-risk")
    return " — ".join(parts) + "."
