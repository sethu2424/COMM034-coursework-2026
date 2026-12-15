"""Cloud Storage access for the web application."""

import json

from google.cloud import storage

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = storage.Client()
    return _client


def submit(bucket_name, files, analyses):
    """Upload files to the triggered bucket with the analysis selection attached."""
    bucket = _get_client().bucket(bucket_name)
    metadata = {"analyses": ",".join(analyses)} if analyses else None

    submitted = []
    for item in files:
        if not item.filename:
            continue
        blob = bucket.blob(item.filename)
        if metadata:
            blob.metadata = metadata
        blob.upload_from_file(item.stream, content_type="text/plain")
        submitted.append(item.filename)
    return submitted


def list_objects(bucket_name, limit=200):
    """List objects available for re-analysis, newest first."""
    blobs = _get_client().list_blobs(bucket_name, max_results=limit)
    listed = [{"name": b.name, "size": b.size, "updated": b.updated} for b in blobs]
    listed.sort(key=lambda item: item["updated"] or 0, reverse=True)

    for item in listed:
        item["updated"] = item["updated"].isoformat() if item["updated"] else None
    return listed


def resubmit(bucket_name, object_names, analyses):
    """Rewrite existing objects so the storage trigger fires again."""
    bucket = _get_client().bucket(bucket_name)
    metadata = {"analyses": ",".join(analyses)} if analyses else None

    resubmitted = []
    for name in object_names:
        source = bucket.get_blob(name)
        if source is None:
            continue

        data = source.download_as_bytes()
        content_type = source.content_type or "text/plain"

        blob = bucket.blob(name)
        if metadata:
            blob.metadata = metadata
        blob.upload_from_string(data, content_type=content_type)
        resubmitted.append(name)
    return resubmitted


def collect_results(bucket_name, object_names, since):
    """Return result documents written after `since` for the named objects."""
    wanted = {f"{name}.json": name for name in object_names}
    completed = {}

    for blob in _get_client().list_blobs(bucket_name):
        name = wanted.get(blob.name)
        if name is None:
            continue
        if since is not None and blob.updated and blob.updated.timestamp() < since:
            continue
        document = json.loads(blob.download_as_bytes())
        document["object_name"] = name
        completed[name] = document

    return completed