"""Authenticated client for calling the analysis worker."""

import os
import threading
import time

import requests
from google.auth.transport.requests import Request
from google.oauth2 import id_token

WORKER_URL = os.environ.get("WORKER_URL", "").rstrip("/")
REQUEST_TIMEOUT = int(os.environ.get("WORKER_TIMEOUT_SECONDS", "120"))

_TOKEN_LIFETIME_SECONDS = 1800

_token = None
_token_expires_at = 0.0
_token_lock = threading.Lock()


def _identity_token():
    """Return a cached identity token scoped to the worker service."""
    global _token, _token_expires_at

    with _token_lock:
        if _token and time.time() < _token_expires_at:
            return _token

        _token = id_token.fetch_id_token(Request(), WORKER_URL)
        _token_expires_at = time.time() + _TOKEN_LIFETIME_SECONDS
        return _token


def analyse_object(bucket, object_name, analyses):
    """Ask the worker to analyse one object and return its JSON response."""
    params = {"bucket": bucket, "name": object_name}
    if analyses:
        params["analyses"] = ",".join(analyses)

    response = requests.post(
        f"{WORKER_URL}/analyse",
        params=params,
        headers={"Authorization": f"Bearer {_identity_token()}"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()