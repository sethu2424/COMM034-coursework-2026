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

def send_to_pipeline(source_bucket, destination_bucket, object_names, analyses):
    """Copy objects into the triggered bucket with the analysis selection attached."""
    client = _get_client()
    source = client.bucket(source_bucket)
    destination = client.bucket(destination_bucket)
    metadata = {"analyses": ",".join(analyses)} if analyses else None

    sent = []
    for name in object_names:
        data = source.blob(name).download_as_bytes()
        blob = destination.blob(name)
        if metadata:
            blob.metadata = metadata
        blob.upload_from_string(data, content_type="text/plain")
        sent.append(name)
    return sent


def results_since(bucket_name, object_names, since):
    """Return which objects have a result document written after `since`."""
    wanted = {f"{name}.json": name for name in object_names}
    completed = []
    for blob in _get_client().list_blobs(bucket_name):
        name = wanted.get(blob.name)
        if name is None:
            continue
        if since is None or (blob.updated and blob.updated.timestamp() >= since):
            completed.append(name)
    return completed