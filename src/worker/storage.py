"""Cloud Storage access for the analysis worker."""

import json

from google.cloud import storage

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = storage.Client()
    return _client


def fetch_text(bucket_name, object_name, max_bytes):
    """Return the object's text and its custom metadata."""
    blob = _get_client().bucket(bucket_name).get_blob(object_name)
    if blob is None:
        raise FileNotFoundError(f"gs://{bucket_name}/{object_name} does not exist")
    if blob.size is not None and blob.size > max_bytes:
        raise ValueError(f"{object_name} is {blob.size} bytes; limit is {max_bytes}")

    text = blob.download_as_bytes().decode("utf-8", errors="ignore")
    return text, blob.metadata or {}


def write_json(bucket_name, object_name, payload):
    blob = _get_client().bucket(bucket_name).blob(object_name)
    blob.upload_from_string(
        json.dumps(payload, indent=2), content_type="application/json"
    )
    return f"gs://{bucket_name}/{object_name}"