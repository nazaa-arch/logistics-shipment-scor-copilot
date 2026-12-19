import unittest

from scor_copilot.detector import ShipmentAnomalyDetector
from scor_copilot.models import ExceptionCategory, Severity, ShipmentRecord
from scor_copilot.sample_data import get_sample_shipments


def _make_shipment(**overrides: object) -> ShipmentRecord:
    base = dict(
        shipment_id="TEST-001",
        lane="CNSHA -> USLAX",
        origin_port="CNSHA",
        destination_port="USLAX",
        carrier="COSCO",
        mode="ocean",
        planned_etd="2026-12-01T00:00:00Z",
        planned_eta="2026-12-10T00:00:00Z",
        predicted_eta="2026-12-10T04:00:00Z",
        cargo_value_usd=100000.0,
        freight_cost_usd=5000.0,
        daily_demurrage_rate_usd=300.0,
        free_time_hours=72.0,
        current_dwell_hours=24.0,
        docs_complete=True,
        tracking_notes=["Departed on schedule, in transit normal."],
    )
    base.update(overrides)
    return ShipmentRecord(**base)  # type: ignore[arg-type]


class TestShipmentAnomalyDetector(unittest.TestCase):
    def setUp(self) -> None:
        self.detector = ShipmentAnomalyDetector()

    def test_healthy_shipment_produces_no_alert(self) -> None:
        shipment = _make_shipment()
        alert = self.detector.detect_shipment(shipment)
        self.assertIsNone(alert)

    def test_temperature_excursion_triggers_critical_alert(self) -> None:
        shipment = _make_shipment(
            temperature_c=9.2,
            target_temp_min_c=2.0,
            target_temp_max_c=4.0,
            tracking_notes=["Reefer temperature out of range."],
        )
        alert = self.detector.detect_shipment(shipment)
        self.assertIsNotNone(alert)
        assert alert is not None
        self.assertEqual(alert.category, ExceptionCategory.TEMPERATURE_EXCURSION)
        self.assertEqual(alert.severity, Severity.CRITICAL)
        self.assertGreater(alert.cost_at_risk_usd, 20000.0)

    def test_dwell_over_free_time_calculates_demurrage_risk(self) -> None:
        shipment = _make_shipment(
            current_dwell_hours=120.0,
            free_time_hours=72.0,
            daily_demurrage_rate_usd=250.0,
            tracking_notes=["Container held past last free day awaiting pickup."],
        )
        alert = self.detector.detect_shipment(shipment)
        self.assertIsNotNone(alert)
        assert alert is not None
        self.assertEqual(alert.category, ExceptionCategory.DETENTION_DEMURRAGE_RISK)
        self.assertEqual(alert.dwell_excess_hours, 48.0)
        self.assertGreaterEqual(alert.cost_at_risk_usd, 500.0)

    def test_missing_docs_flagged_as_documentation_mismatch(self) -> None:
        shipment = _make_shipment(
            docs_complete=False,
            tracking_notes=["Bill of lading discrepancy requires amendment."],
        )
        alert = self.detector.detect_shipment(shipment)
        self.assertIsNotNone(alert)
        assert alert is not None
        self.assertEqual(alert.category, ExceptionCategory.DOCUMENTATION_MISMATCH)
        self.assertEqual(alert.scor_attribute, "Reliability")

    def test_batch_detection_orders_highest_severity_first(self) -> None:
        alerts = self.detector.detect_batch(get_sample_shipments())
        self.assertEqual(len(alerts), 4)  # SHP-2026-104 is healthy
        self.assertEqual(alerts[0].severity, Severity.CRITICAL)
        ship_ids = [a.shipment_id for a in alerts]
        self.assertNotIn("SHP-2026-104", ship_ids)

    def test_empty_batch_returns_empty_list(self) -> None:
        self.assertEqual(self.detector.detect_batch([]), [])


if __name__ == "__main__":
    unittest.main()
