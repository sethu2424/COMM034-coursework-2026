"""Flask service exposing text analysis over HTTP and Cloud Storage events."""

import logging
import os
import time
import re

from flask import Flask, jsonify, request

from analysis import ANALYSES, analyse_text

from . import storage
from common.logs import configure, log_event

_SELECTION_SPLIT_RE = re.compile(r"[,\s]+")
configure()

app = Flask(__name__)

RESULTS_BUCKET = os.environ.get("RESULTS_BUCKET")
MAX_INPUT_BYTES = int(os.environ.get("MAX_INPUT_BYTES", 10 * 1024 * 1024))


class BadRequest(Exception):
    pass


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/analyse")
def analyse():
    """Analyse an object or a request body, returning results to the caller."""
    requested = request.args.get("analyses")
    analyses = _parse_analyses(requested)
    bucket = request.args.get("bucket")
    name = request.args.get("name")

    if bucket and name:
        fetched = storage.fetch_text(bucket, name, MAX_INPUT_BYTES)
        text, source = fetched.text, f"gs://{bucket}/{name}"
    elif request.data:
        text, source = request.get_data(as_text=True), "request-body"
    else:
        raise BadRequest("Provide bucket and name parameters, or a request body")

    results, duration_ms = _timed_analysis(text, analyses)

    log_event(
        "http_analysis_complete",
        source=source,
        analyses=list(analyses),
        selection_source="query" if requested else "default",
        duration_ms=duration_ms,
    )

    return jsonify(_payload(source, analyses, results))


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
        fetched = storage.fetch_text(bucket, name, MAX_INPUT_BYTES)
        requested = fetched.metadata.get("analyses")
        analyses = _parse_analyses(requested)
    except (FileNotFoundError, ValueError, BadRequest) as error:
        # Permanent failure: acknowledge so Eventarc stops redelivering.
        log_event(
            "file_skipped",
            level=logging.WARNING,
            bucket=bucket,
            object_name=name,
            reason=str(error),
        )
        return jsonify(skipped=str(error)), 200

    log_event(
        "file_received",
        bucket=bucket,
        object_name=name,
        size_bytes=fetched.size,
        content_type=fetched.content_type,
    )

    log_event(
        "selection_resolved",
        object_name=name,
        analyses=list(analyses),
        selection_source="metadata" if requested else "default",
    )

    results, duration_ms = _timed_analysis(fetched.text, analyses)

    log_event(
        "analysis_complete",
        object_name=name,
        analyses=list(analyses),
        size_bytes=fetched.size,
        duration_ms=duration_ms,
    )

    destination, written_bytes = storage.write_json(
        RESULTS_BUCKET,
        f"{name}.json",
        _payload(f"gs://{bucket}/{name}", analyses, results),
    )

    log_event(
        "result_written",
        object_name=name,
        destination=destination,
        bytes_written=written_bytes,
    )

    return jsonify(written=destination)


@app.errorhandler(BadRequest)
def handle_bad_request(error):
    return jsonify(error=str(error)), 400


def _timed_analysis(text, analyses):
    started = time.perf_counter()
    results = analyse_text(text, analyses)
    return results, round((time.perf_counter() - started) * 1000, 1)


def _parse_analyses(raw):
    """Parse a comma- or whitespace-separated selection, defaulting to all analyses."""
    if not raw:
        return ANALYSES

    requested = tuple(part for part in _SELECTION_SPLIT_RE.split(raw.strip()) if part)
    unknown = set(requested) - set(ANALYSES)
    if unknown:
        raise BadRequest(
            f"Unknown analyses {sorted(unknown)}; valid options are {list(ANALYSES)}"
        )
    return requested


def _payload(source, analyses, results):
    return {"source": source, "analyses": list(analyses), "results": results}