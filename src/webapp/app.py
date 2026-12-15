"""Flask web application for the text analysis pipeline."""

import os
import time

from flask import Flask, jsonify, render_template, request

from analysis import ANALYSES
from common.logs import configure, log_event

from . import buckets

configure()

app = Flask(__name__)

UPLOADS_BUCKET = os.environ.get("UPLOADS_BUCKET", "")
RESULTS_BUCKET = os.environ.get("RESULTS_BUCKET", "")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/")
def index():
    return render_template("index.html", analyses=ANALYSES)


@app.post("/analyse")
def analyse():
    """Submit uploaded files to the event-driven pipeline."""
    files = request.files.getlist("files")
    analyses = request.form.getlist("analyses") or list(ANALYSES)

    if not files:
        return jsonify(error="Select at least one file"), 400

    submitted_at = time.time()
    submitted = buckets.submit(UPLOADS_BUCKET, files, analyses)

    log_event(
        "files_submitted",
        file_count=len(submitted),
        analyses=analyses,
        bucket=UPLOADS_BUCKET,
    )

    return jsonify(submitted=submitted, analyses=analyses, since=submitted_at)


@app.get("/status")
def status():
    """Report which submitted files have results, and return them."""
    names = [n for n in (request.args.get("objects") or "").split(",") if n]
    since = request.args.get("since", type=float)

    if not names:
        return jsonify(completed=[], pending=[])

    found = buckets.collect_results(RESULTS_BUCKET, names, since)
    return jsonify(
        completed=[found[n] for n in names if n in found],
        pending=[n for n in names if n not in found],
    )