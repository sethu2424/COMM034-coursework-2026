"""Cloud Storage access for the web application."""

from google.cloud import storage

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = storage.Client()
    return _client


def list_objects(bucket_name, limit=200):
    """Return name and size for each object in the batch bucket."""
    blobs = _get_client().list_blobs(bucket_name, max_results=limit)
    return [{"name": blob.name, "size": blob.size} for blob in blobs]


def upload_files(bucket_name, files):
    """Upload werkzeug FileStorage objects, returning the names written."""
    bucket = _get_client().bucket(bucket_name)
    written = []
    for item in files:
        if not item.filename:
            continue
        blob = bucket.blob(item.filename)
        blob.upload_from_file(item.stream, content_type="text/plain")
        written.append(item.filename)
    return written