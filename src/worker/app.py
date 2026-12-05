"""Flask service exposing text analysis over HTTP and Cloud Storage events."""

import os

from flask import Flask, jsonify, request

from analysis import ANALYSES, analyse_text

from . import storage

app = Flask(__name__)

RESULTS_BUCKET = os.environ.get("RESULTS_BUCKET")
MAX_INPUT_BYTES = int(os.environ.get("MAX_INPUT_BYTES", 10 * 1024 * 1024))


class BadRequest(Exception):
    pass


@app.get("/healthz")
def healthz():
    return jsonify(status="ok")


@app.post("/analyse")
def analyse():
    """Analyse an object or a request body, returning results to the caller."""
    analyses = _parse_analyses(request.args.get("analyses"))
    bucket = request.args.get("bucket")
    name = request.args.get("name")

    if bucket and name:
        text, _ = storage.fetch_text(bucket, name, MAX_INPUT_BYTES)
        source = f"gs://{bucket}/{name}"
    elif request.data:
        text = request.get_data(as_text=True)
        source = "request-body"
    else:
        raise BadRequest("Provide bucket and name parameters, or a request body")

    return jsonify(_payload(source, analyses, analyse_text(text, analyses)))


@app.post("/")
def receive_storage_event():
    """Handle an Eventarc CloudEvent for a newly written object."""
    if request.headers.get("ce-type") is None:
        raise BadRequest("Expected a CloudEvent request")

    if not RESULTS_BUCKET:
        raise RuntimeError("RESULTS_BUCKET is not configured")

    event = request.get_json(silent=True) or {}
    bucket = event.get("bucket")
    name = event.get("name")
    if not bucket or not name:
        raise BadRequest("Event did not identify a storage object")

    try:
        text, metadata = storage.fetch_text(bucket, name, MAX_INPUT_BYTES)
        analyses = _parse_analyses(metadata.get("analyses"))
    except (FileNotFoundError, ValueError, BadRequest) as error:
        # Permanent failure: acknowledge so Eventarc stops redelivering.
        app.logger.warning("Skipping gs://%s/%s: %s", bucket, name, error)
        return jsonify(skipped=str(error)), 200

    written = storage.write_json(
        RESULTS_BUCKET,
        f"{name}.json",
        _payload(f"gs://{bucket}/{name}", analyses, analyse_text(text, analyses)),
    )
    return jsonify(written=written)


@app.errorhandler(BadRequest)
def handle_bad_request(error):
    return jsonify(error=str(error)), 400


def _parse_analyses(raw):
    """Parse a comma-separated selection, defaulting to every analysis."""
    if not raw:
        return ANALYSES

    requested = tuple(part.strip() for part in raw.split(",") if part.strip())
    unknown = set(requested) - set(ANALYSES)
    if unknown:
        raise BadRequest(
            f"Unknown analyses {sorted(unknown)}; valid options are {list(ANALYSES)}"
        )
    return requested


def _payload(source, analyses, results):
    return {"source": source, "analyses": list(analyses), "results": results}