import unittest

from scor_copilot.recommender import RemediationCopilot
from scor_copilot.sample_data import get_sample_shipments


class TestRemediationCopilot(unittest.TestCase):
    def setUp(self) -> None:
        self.copilot = RemediationCopilot()

    def test_analyze_produces_complete_report(self) -> None:
        shipments = get_sample_shipments()
        report = self.copilot.analyze(shipments)

        self.assertEqual(report.scor_metrics.total_shipments, len(shipments))
        self.assertEqual(len(report.alerts), len(report.recommendations))
        self.assertGreater(len(report.recommendations), 0)
        self.assertIn("Analyzed 5 shipments", report.executive_summary)

        priorities = [r.priority for r in report.recommendations]
        self.assertEqual(priorities, list(range(1, len(report.recommendations) + 1)))
        for rec in report.recommendations:
            self.assertGreaterEqual(len(rec.action_steps), 3)
            self.assertGreater(rec.sla_hours, 0)
            self.assertGreater(rec.estimated_cost_avoided_usd, 0.0)

    def test_analyze_empty_shipments(self) -> None:
        report = self.copilot.analyze([])
        self.assertEqual(report.alerts, [])
        self.assertEqual(report.recommendations, [])
        self.assertIn("No shipments supplied", report.executive_summary)


if __name__ == "__main__":
    unittest.main()
