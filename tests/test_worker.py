import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from worker.app import app


class WorkerHttpTestCase(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_healthz(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)

    def test_analyses_request_body(self):
        response = self.client.post(
            "/analyse?analyses=sentence_lengths",
            data="One two three. One two three four five.",
            content_type="text/plain",
        )
        self.assertEqual(response.status_code, 200)
        stats = response.get_json()["results"]["sentence_lengths"]
        self.assertEqual(stats["sentence_count"], 2)
        self.assertAlmostEqual(stats["mean"], 4.0)

    def test_defaults_to_all_analyses(self):
        response = self.client.post("/analyse", data="A sentence here.")
        self.assertEqual(sorted(response.get_json()["analyses"]), [
            "sentence_lengths", "sentence_starts", "word_frequency",
        ])

    def test_rejects_unknown_analysis(self):
        response = self.client.post("/analyse?analyses=sentiment", data="Text.")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Unknown analyses", response.get_json()["error"])

    def test_requires_input(self):
        self.assertEqual(self.client.post("/analyse").status_code, 400)

    def test_rejects_non_cloudevent_post(self):
        self.assertEqual(self.client.post("/").status_code, 400)


if __name__ == "__main__":
    unittest.main()