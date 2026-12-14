"""Cloud Storage access for the analysis worker."""

import json
from typing import NamedTuple

from google.cloud import storage

_client = None


class FetchedObject(NamedTuple):
    raw: bytes
    text: str
    metadata: dict
    size: int
    content_type: str


def _get_client():
    global _client
    if _client is None:
        _client = storage.Client()
    return _client


def fetch_text(bucket_name, object_name, max_bytes):
    """Return the object's text alongside the metadata needed for logging."""
    blob = _get_client().bucket(bucket_name).get_blob(object_name)
    if blob is None:
        raise FileNotFoundError(f"gs://{bucket_name}/{object_name} does not exist")
    if blob.size is not None and blob.size > max_bytes:
        raise ValueError(f"{object_name} is {blob.size} bytes; limit is {max_bytes}")

    raw = blob.download_as_bytes()
    return FetchedObject(
        raw=raw,
        text=raw.decode("utf-8", errors="ignore"),
        metadata=blob.metadata or {},
        size=blob.size or len(raw),
        content_type=blob.content_type or "unknown",
    )


def write_json(bucket_name, object_name, payload):
    """Write the payload as JSON and return its location and size."""
    body = json.dumps(payload, indent=2)
    blob = _get_client().bucket(bucket_name).blob(object_name)
    blob.upload_from_string(body, content_type="application/json")
    return f"gs://{bucket_name}/{object_name}", len(body.encode("utf-8"))