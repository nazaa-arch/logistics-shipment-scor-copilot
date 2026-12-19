"""SCOR (Supply Chain Operations Reference) KPI calculator."""

from __future__ import annotations

import statistics
from collections.abc import Sequence

from .models import ExceptionAlert, ExceptionCategory, SCORMetrics, ShipmentRecord


class SCORCalculator:
    """Computes SCOR Level-1/2 supply-chain KPIs across a shipment cohort."""

    def __init__(self, on_time_tolerance_hours: float = 12.0) -> None:
        self.on_time_tolerance_hours = on_time_tolerance_hours

    def compute(
        self,
        shipments: Sequence[ShipmentRecord],
        alerts: Sequence[ExceptionAlert],
    ) -> SCORMetrics:
        """Calculate Reliability, Responsiveness, Agility, and Cost SCOR metrics."""
        total = len(shipments)
        if total == 0:
            return SCORMetrics(
                total_shipments=0,
                on_time_delivery_pct=100.0,
                documentation_accuracy_pct=100.0,
                perfect_order_fulfillment_pct=100.0,
                avg_order_fulfillment_cycle_days=0.0,
                avg_eta_drift_hours=0.0,
                avg_dwell_hours=0.0,
                reroute_agility_score=100.0,
                total_freight_spend_usd=0.0,
                total_cost_at_risk_usd=0.0,
                demurrage_exposure_usd=0.0,
                cost_at_risk_ratio_pct=0.0,
                overall_scor_health_index=100.0,
            )

        alert_by_id = {a.shipment_id: a for a in alerts}

        on_time_count = 0
        docs_ok_count = 0
        perfect_count = 0
        cycle_days: list[float] = []
        eta_drifts: list[float] = []
        dwells: list[float] = []
        demurrage_exposure = 0.0
        freight_spend = 0.0

        for shipment in shipments:
            drift = shipment.eta_drift_hours()
            is_on_time = drift <= self.on_time_tolerance_hours
            is_docs_ok = shipment.docs_complete
            alert = alert_by_id.get(shipment.shipment_id)
            no_critical_damage = (
                alert is None
                or alert.category != ExceptionCategory.TEMPERATURE_EXCURSION
            )

            if is_on_time:
                on_time_count += 1
            if is_docs_ok:
                docs_ok_count += 1
            if is_on_time and is_docs_ok and not shipment.transshipment_missed and no_critical_damage:
                perfect_count += 1

            cycle_days.append(shipment.effective_transit_days())
            eta_drifts.append(drift)
            dwells.append(max(0.0, shipment.current_dwell_hours))
            freight_spend += max(0.0, shipment.freight_cost_usd)

            excess_hours = max(0.0, shipment.current_dwell_hours - shipment.free_time_hours)
            if excess_hours > 0:
                excess_days = max(1.0, excess_hours / 24.0)
                demurrage_exposure += excess_days * shipment.daily_demurrage_rate_usd

        on_time_pct = (on_time_count / total) * 100.0
        docs_pct = (docs_ok_count / total) * 100.0
        pof_pct = (perfect_count / total) * 100.0
        avg_cycle = statistics.fmean(cycle_days)
        avg_drift = statistics.fmean(eta_drifts)
        avg_dwell = statistics.fmean(dwells)

        total_cost_at_risk = sum(a.cost_at_risk_usd for a in alerts)
        cost_ratio = (total_cost_at_risk / freight_spend * 100.0) if freight_spend > 0 else 0.0

        # Agility score reflects resilience against transshipment misses & capacity rolls
        agility_penalties = sum(
            18.0
            for a in alerts
            if a.category
            in (
                ExceptionCategory.TRANSSHIPMENT_DELAY,
                ExceptionCategory.CARRIER_CAPACITY_ROLL,
                ExceptionCategory.PORT_CONGESTION,
            )
        )
        agility_score = max(10.0, min(100.0, 100.0 - agility_penalties / max(1, total) * 1.5))

        # Composite SCOR health index [0, 100]
        cost_health = max(0.0, 100.0 - min(100.0, cost_ratio * 0.8))
        responsiveness_health = max(0.0, 100.0 - min(100.0, max(0.0, avg_drift) * 0.9))
        health_index = (
            0.35 * pof_pct
            + 0.25 * responsiveness_health
            + 0.20 * agility_score
            + 0.20 * cost_health
        )

        return SCORMetrics(
            total_shipments=total,
            on_time_delivery_pct=round(on_time_pct, 1),
            documentation_accuracy_pct=round(docs_pct, 1),
            perfect_order_fulfillment_pct=round(pof_pct, 1),
            avg_order_fulfillment_cycle_days=round(avg_cycle, 2),
            avg_eta_drift_hours=round(avg_drift, 1),
            avg_dwell_hours=round(avg_dwell, 1),
            reroute_agility_score=round(agility_score, 1),
            total_freight_spend_usd=round(freight_spend, 2),
            total_cost_at_risk_usd=round(total_cost_at_risk, 2),
            demurrage_exposure_usd=round(demurrage_exposure, 2),
            cost_at_risk_ratio_pct=round(cost_ratio, 1),
            overall_scor_health_index=round(health_index, 1),
        )
