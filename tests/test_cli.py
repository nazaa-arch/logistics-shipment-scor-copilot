import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from scor_copilot.cli import main


class TestCLI(unittest.TestCase):
    def test_analyze_json_output(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            exit_code = main(["analyze", "--json"])
        self.assertEqual(exit_code, 0)
        payload = json.loads(buf.getvalue())
        self.assertIn("scor_metrics", payload)
        self.assertIn("alerts", payload)
        self.assertIn("recommendations", payload)
        self.assertEqual(payload["scor_metrics"]["total_shipments"], 5)

    def test_analyze_custom_input_file(self) -> None:
        sample_json = Path(__file__).resolve().parent.parent / "data" / "sample_shipments.json"
        buf = io.StringIO()
        with redirect_stdout(buf):
            exit_code = main(["analyze", "--input", str(sample_json), "--json"])
        self.assertEqual(exit_code, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["scor_metrics"]["total_shipments"], 3)

    def test_analyze_text_output(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            exit_code = main(["analyze"])
        self.assertEqual(exit_code, 0)
        output = buf.getvalue()
        self.assertIn("SCOR Supply-Chain Health & Exception Report", output)
        self.assertIn("Prioritized Remediation Playbooks", output)

    def test_classify_note_json(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            exit_code = main(
                ["classify-note", "Customs hold due to HS code mismatch", "--json"]
            )
        self.assertEqual(exit_code, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["category"], "customs_hold")


if __name__ == "__main__":
    unittest.main()
