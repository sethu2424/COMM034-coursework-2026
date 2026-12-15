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

@app.get("/files")
def files():
    return jsonify(files=buckets.list_objects(UPLOADS_BUCKET))


@app.post("/analyse")
def analyse():
    """Submit uploaded files and/or existing bucket objects to the pipeline."""
    uploads = request.files.getlist("files")
    existing = request.form.getlist("existing")
    analyses = request.form.getlist("analyses") or list(ANALYSES)

    if not uploads and not existing:
        return jsonify(error="Choose at least one file"), 400

    submitted_at = time.time()
    submitted = buckets.submit(UPLOADS_BUCKET, uploads, analyses)
    submitted += buckets.resubmit(UPLOADS_BUCKET, existing, analyses)
    submitted = list(dict.fromkeys(submitted))

    log_event(
        "files_submitted",
        file_count=len(submitted),
        uploaded=len(uploads),
        resubmitted=len(existing),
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