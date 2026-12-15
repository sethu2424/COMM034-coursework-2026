"""Flask web application for batch text analysis."""

import concurrent.futures
import os
import time

from flask import Flask, jsonify, render_template, request

from analysis import ANALYSES
from common.logs import configure, log_event

from . import buckets
from .worker_client import analyse_object

configure()

app = Flask(__name__)

BATCH_BUCKET = os.environ.get("BATCH_BUCKET", "")
MAX_PARALLEL_REQUESTS = int(os.environ.get("MAX_PARALLEL_REQUESTS", "10"))
UPLOADS_BUCKET = os.environ.get("UPLOADS_BUCKET", "")
RESULTS_BUCKET = os.environ.get("RESULTS_BUCKET", "")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/")
def index():
    return render_template("index.html", analyses=ANALYSES)


@app.get("/objects")
def objects():
    return jsonify(objects=buckets.list_objects(BATCH_BUCKET))


@app.post("/upload")
def upload():
    written = buckets.upload_files(BATCH_BUCKET, request.files.getlist("files"))
    log_event("batch_upload", bucket=BATCH_BUCKET, file_count=len(written))
    return jsonify(uploaded=written)


@app.post("/analyse-batch")
def analyse_batch():
    body = request.get_json(silent=True) or {}
    object_names = body.get("objects") or []
    analyses = body.get("analyses") or list(ANALYSES)
    mode = body.get("mode", "parallel")

    if not object_names:
        return jsonify(error="Select at least one file"), 400

    started = time.perf_counter()
    if mode == "sequential":
        outcomes = [_analyse_one(name, analyses) for name in object_names]
    else:
        workers = min(len(object_names), MAX_PARALLEL_REQUESTS)
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            outcomes = list(pool.map(lambda n: _analyse_one(n, analyses), object_names))

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    succeeded = sum(1 for o in outcomes if o["status"] == "ok")
    cache_hits = sum(1 for o in outcomes if o["cache_status"] == "hit")

    log_event(
        "batch_complete",
        mode=mode,
        file_count=len(object_names),
        succeeded=succeeded,
        failed=len(outcomes) - succeeded,
        cache_hits=cache_hits,                                            # <-- new
        elapsed_ms=elapsed_ms,
        analyses=analyses,
    )

    return jsonify(
        mode=mode,
        elapsed_ms=elapsed_ms,
        file_count=len(object_names),
        succeeded=succeeded,
        cache_hits=cache_hits,                                            # <-- new
        outcomes=outcomes,
    )


def _analyse_one(object_name, analyses):
    """Call the worker for one object, capturing failures per file."""
    started = time.perf_counter()
    try:
        payload = analyse_object(BATCH_BUCKET, object_name, analyses)
        status, error = "ok", None
        results = payload.get("results")
        cache_status = payload.get("cache_status")
        content_hash = payload.get("content_hash")
    except Exception as exc:
        status, error, results = "failed", str(exc), None
        cache_status, content_hash = None, None

    return {
        "object_name": object_name,
        "status": status,
        "error": error,
        "cache_status": cache_status,
        "content_hash": content_hash,
        "results": results,
        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
    }

@app.post("/send-to-pipeline")
def send_to_pipeline():
    """Submit files to the event-driven path with the chosen analyses as metadata."""
    body = request.get_json(silent=True) or {}
    object_names = body.get("objects") or []
    analyses = body.get("analyses") or list(ANALYSES)

    if not object_names:
        return jsonify(error="Select at least one file"), 400

    sent = buckets.send_to_pipeline(BATCH_BUCKET, UPLOADS_BUCKET, object_names, analyses)

    log_event(
        "pipeline_submission",
        file_count=len(sent),
        analyses=analyses,
        destination=UPLOADS_BUCKET,
    )

    return jsonify(sent=sent, analyses=analyses)


@app.get("/pipeline-status")
def pipeline_status():
    """Report which submitted files have produced a result document."""
    names = [n for n in (request.args.get("objects") or "").split(",") if n]
    since = request.args.get("since", type=float)

    if not names:
        return jsonify(completed=[], pending=[])

    completed = buckets.results_since(RESULTS_BUCKET, names, since)
    return jsonify(completed=completed, pending=[n for n in names if n not in completed])