import unittest

from scor_copilot.models import ExceptionCategory
from scor_copilot.nlp_classifier import TrackingNoteClassifier


class TestTrackingNoteClassifier(unittest.TestCase):
    def setUp(self) -> None:
        self.classifier = TrackingNoteClassifier()

    def test_classifies_customs_hold(self) -> None:
        result = self.classifier.classify_text(
            "Urgent customs hold: red channel X-ray inspection and HS code review."
        )
        self.assertEqual(result.category, ExceptionCategory.CUSTOMS_HOLD)
        self.assertGreaterEqual(result.confidence, 0.8)
        self.assertGreater(result.sentiment_risk, 0.6)
        self.assertIn("customs", result.matched_signals)

    def test_classifies_port_congestion(self) -> None:
        result = self.classifier.classify_text(
            "Vessel waiting at anchorage due to terminal congestion and crane backlog."
        )
        self.assertEqual(result.category, ExceptionCategory.PORT_CONGESTION)
        self.assertGreaterEqual(result.confidence, 0.75)

    def test_classifies_temperature_excursion(self) -> None:
        result = self.classifier.classify_text(
            "Reefer temperature excursion detected after genset fault; cold chain risk."
        )
        self.assertEqual(result.category, ExceptionCategory.TEMPERATURE_EXCURSION)
        self.assertGreater(result.sentiment_risk, 0.7)

    def test_benign_note_returns_on_track(self) -> None:
        result = self.classifier.classify_text(
            "Customs cleared; gate in complete, in transit normal with no exceptions."
        )
        self.assertEqual(result.category, ExceptionCategory.ON_TRACK)
        self.assertLess(result.sentiment_risk, 0.3)

    def test_empty_note_handled_gracefully(self) -> None:
        result = self.classifier.classify_text("   ")
        self.assertEqual(result.category, ExceptionCategory.ON_TRACK)
        self.assertEqual(result.matched_signals, [])

    def test_classify_multiple_notes(self) -> None:
        result = self.classifier.classify_notes(
            [
                "Gate in complete.",
                "Last free day exceeded; demurrage and detention risk escalating.",
            ]
        )
        self.assertEqual(result.category, ExceptionCategory.DETENTION_DEMURRAGE_RISK)


if __name__ == "__main__":
    unittest.main()
