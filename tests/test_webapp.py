import io
import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from webapp import buckets
from webapp.app import app

UPLOADS = "test-uploads"
RESULTS = "test-results"


class FakeBlob:
    """Minimal stand-in for google.cloud.storage.Blob."""

    def __init__(self, bucket, name, record=None):
        self._bucket = bucket
        self.name = name
        self.metadata = record["metadata"] if record else None
        self.content_type = record["content_type"] if record else None
        self.size = len(record["data"]) if record else None
        self.updated = record["updated"] if record else None

    def _store(self, data, content_type):
        self._bucket.objects[self.name] = {
            "data": data,
            "metadata": self.metadata,
            "content_type": content_type,
            "updated": self._bucket.tick(),
        }

    def upload_from_file(self, stream, content_type=None):
        self._store(stream.read(), content_type)

    def upload_from_string(self, data, content_type=None):
        self._store(data.encode() if isinstance(data, str) else data, content_type)

    def download_as_bytes(self):
        return self._bucket.objects[self.name]["data"]


class FakeBucket:
    def __init__(self, client, name):
        self._client = client
        self.name = name
        self.objects = {}

    def tick(self):
        return self._client.tick()

    def blob(self, name):
        return FakeBlob(self, name)

    def get_blob(self, name):
        record = self.objects.get(name)
        return FakeBlob(self, name, record) if record else None


class FakeClient:
    def __init__(self):
        self.buckets = {}
        self._now = datetime(2027, 1, 1, tzinfo=timezone.utc)

    def tick(self):
        self._now += timedelta(seconds=1)
        return self._now

    def bucket(self, name):
        return self.buckets.setdefault(name, FakeBucket(self, name))

    def list_blobs(self, bucket_name, max_results=None):
        bucket = self.bucket(bucket_name)
        names = list(bucket.objects)[:max_results]
        return [FakeBlob(bucket, name, bucket.objects[name]) for name in names]

    def seed(self, bucket_name, name, data, metadata=None):
        blob = self.bucket(bucket_name).blob(name)
        blob.metadata = metadata
        blob.upload_from_string(data, content_type="text/plain")


class WebappTestCase(unittest.TestCase):
    def setUp(self):
        self.storage = FakeClient()
        client = patch.object(buckets, "_get_client", return_value=self.storage)
        client.start()
        self.addCleanup(client.stop)

        env = patch.multiple(
            "webapp.app", UPLOADS_BUCKET=UPLOADS, RESULTS_BUCKET=RESULTS
        )
        env.start()
        self.addCleanup(env.stop)

        self.client = app.test_client()

    def upload(self, name, text):
        return (io.BytesIO(text.encode()), name)

    def test_lists_existing_objects_newest_first(self):
        self.storage.seed(UPLOADS, "older.txt", "One.")
        self.storage.seed(UPLOADS, "newer.txt", "Two.")

        response = self.client.get("/files")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["name"] for item in response.get_json()["files"]],
            ["newer.txt", "older.txt"],
        )

    def test_requires_a_file(self):
        response = self.client.post("/analyse", data={"analyses": "word_frequency"})
        self.assertEqual(response.status_code, 400)

    def test_upload_attaches_the_analysis_selection(self):
        response = self.client.post(
            "/analyse",
            data={
                "files": self.upload("fresh.txt", "A sentence."),
                "analyses": ["word_frequency", "sentence_lengths"],
            },
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["submitted"], ["fresh.txt"])

        stored = self.storage.bucket(UPLOADS).objects["fresh.txt"]
        self.assertEqual(stored["data"], b"A sentence.")
        self.assertEqual(
            stored["metadata"], {"analyses": "word_frequency,sentence_lengths"}
        )

    def test_resubmit_rewrites_the_object_with_new_metadata(self):
        self.storage.seed(UPLOADS, "old.txt", "Kept text.", {"analyses": "word_frequency"})
        before = self.storage.bucket(UPLOADS).objects["old.txt"]["updated"]

        response = self.client.post(
            "/analyse",
            data={"existing": "old.txt", "analyses": "sentence_starts"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["submitted"], ["old.txt"])

        stored = self.storage.bucket(UPLOADS).objects["old.txt"]
        self.assertEqual(stored["data"], b"Kept text.")
        self.assertEqual(stored["metadata"], {"analyses": "sentence_starts"})
        self.assertGreater(stored["updated"], before)

    def test_resubmit_skips_objects_that_disappeared(self):
        response = self.client.post("/analyse", data={"existing": "ghost.txt"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["submitted"], [])

    def test_deduplicates_an_upload_that_matches_a_selection(self):
        self.storage.seed(UPLOADS, "same.txt", "Original.")

        response = self.client.post(
            "/analyse",
            data={"files": self.upload("same.txt", "Replaced."), "existing": "same.txt"},
            content_type="multipart/form-data",
        )

        self.assertEqual(response.get_json()["submitted"], ["same.txt"])

    def test_status_separates_completed_from_pending(self):
        self.storage.seed(
            RESULTS, "done.txt.json", json.dumps({"content_hash": "abc", "cache_status": "miss"})
        )

        response = self.client.get("/status?objects=done.txt,waiting.txt")
        payload = response.get_json()

        self.assertEqual(payload["pending"], ["waiting.txt"])
        self.assertEqual(len(payload["completed"]), 1)
        self.assertEqual(payload["completed"][0]["object_name"], "done.txt")

    def test_status_ignores_results_written_before_submission(self):
        self.storage.seed(RESULTS, "stale.txt.json", json.dumps({"cache_status": "hit"}))
        written = self.storage.bucket(RESULTS).objects["stale.txt.json"]["updated"]
        since = written.timestamp() + 60

        response = self.client.get(f"/status?objects=stale.txt&since={since}")
        self.assertEqual(response.get_json()["pending"], ["stale.txt"])

    def test_status_without_objects_is_empty(self):
        response = self.client.get("/status")
        self.assertEqual(response.get_json(), {"completed": [], "pending": []})


if __name__ == "__main__":
    unittest.main()