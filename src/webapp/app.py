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

    log_event(
        "batch_complete",
        mode=mode,
        file_count=len(object_names),
        succeeded=succeeded,
        failed=len(outcomes) - succeeded,
        elapsed_ms=elapsed_ms,
        analyses=analyses,
    )

    return jsonify(
        mode=mode,
        elapsed_ms=elapsed_ms,
        file_count=len(object_names),
        succeeded=succeeded,
        outcomes=outcomes,
    )


def _analyse_one(object_name, analyses):
    """Call the worker for one object, capturing failures per file."""
    started = time.perf_counter()
    try:
        payload = analyse_object(BATCH_BUCKET, object_name, analyses)
        status, error, results = "ok", None, payload.get("results")
    except Exception as exc:
        status, error, results = "failed", str(exc), None

    return {
        "object_name": object_name,
        "status": status,
        "error": error,
        "results": results,
        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
    }