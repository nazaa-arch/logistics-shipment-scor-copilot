import json
import threading
import unittest
import urllib.error
import urllib.request

from scor_copilot.server import create_http_server


class TestHTTPServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_http_server(host="127.0.0.1", port=0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def _get(self, path: str) -> dict:
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}") as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _post(self, path: str, body: dict) -> dict:
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def test_health_and_analyze_endpoints(self) -> None:
        health = self._get("/health")
        self.assertEqual(health["status"], "ok")

        report = self._get("/api/analyze")
        self.assertEqual(report["scor_metrics"]["total_shipments"], 5)
        self.assertGreater(len(report["alerts"]), 0)

    def test_classify_note_post_endpoint(self) -> None:
        res = self._post(
            "/api/classify-note",
            {"text": "Container past last free day; demurrage charges accruing."},
        )
        self.assertEqual(res["category"], "detention_demurrage_risk")

    def test_analyze_custom_payload_post_endpoint(self) -> None:
        shipments = self._get("/api/shipments")["shipments"][:2]
        report = self._post("/api/analyze", {"shipments": shipments})
        self.assertEqual(report["scor_metrics"]["total_shipments"], 2)


if __name__ == "__main__":
    unittest.main()
