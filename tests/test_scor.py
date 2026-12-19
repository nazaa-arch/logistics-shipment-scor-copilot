import unittest

from scor_copilot.detector import ShipmentAnomalyDetector
from scor_copilot.sample_data import get_sample_shipments
from scor_copilot.scor import SCORCalculator


class TestSCORCalculator(unittest.TestCase):
    def setUp(self) -> None:
        self.calculator = SCORCalculator()
        self.detector = ShipmentAnomalyDetector()

    def test_empty_cohort_returns_baseline_100(self) -> None:
        metrics = self.calculator.compute([], [])
        self.assertEqual(metrics.total_shipments, 0)
        self.assertEqual(metrics.perfect_order_fulfillment_pct, 100.0)
        self.assertEqual(metrics.overall_scor_health_index, 100.0)

    def test_sample_cohort_metrics_are_bounded_and_consistent(self) -> None:
        shipments = get_sample_shipments()
        alerts = self.detector.detect_batch(shipments)
        metrics = self.calculator.compute(shipments, alerts)

        self.assertEqual(metrics.total_shipments, 5)
        self.assertGreaterEqual(metrics.on_time_delivery_pct, 0.0)
        self.assertLessEqual(metrics.on_time_delivery_pct, 100.0)
        self.assertLessEqual(metrics.perfect_order_fulfillment_pct, metrics.on_time_delivery_pct)
        self.assertGreater(metrics.total_cost_at_risk_usd, 0.0)
        self.assertGreater(metrics.demurrage_exposure_usd, 0.0)
        self.assertGreater(metrics.overall_scor_health_index, 0.0)
        self.assertLess(metrics.overall_scor_health_index, 100.0)

    def test_all_healthy_shipments_give_100_pof(self) -> None:
        healthy = [s for s in get_sample_shipments() if s.shipment_id == "SHP-2026-104"]
        alerts = self.detector.detect_batch(healthy)
        metrics = self.calculator.compute(healthy, alerts)
        self.assertEqual(metrics.on_time_delivery_pct, 100.0)
        self.assertEqual(metrics.documentation_accuracy_pct, 100.0)
        self.assertEqual(metrics.perfect_order_fulfillment_pct, 100.0)
        self.assertEqual(metrics.total_cost_at_risk_usd, 0.0)


if __name__ == "__main__":
    unittest.main()
