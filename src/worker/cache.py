"""Content-addressed cache for analysis results, backed by Firestore."""

import hashlib
import os
from datetime import datetime, timezone
from typing import NamedTuple

from google.cloud import firestore

COLLECTION = os.environ.get("FIRESTORE_COLLECTION", "analysis-cache")
DATABASE = os.environ.get("FIRESTORE_DATABASE", "(default)")
ANALYSER_VERSION = os.environ.get("ANALYSER_VERSION", "1")

# Firestore rejects nested arrays, so pair-style results are stored as maps.
_PAIR_FIELDS = {"word_frequency": ("word", "count"), "sentence_starts": ("word", "count")}

_client = None


class CacheLookup(NamedTuple):
    exists: bool
    results: dict
    missing: tuple


def _get_client():
    global _client
    if _client is None:
        _client = firestore.Client(database=DATABASE)
    return _client


def content_hash(raw):
    """SHA-256 of the raw file bytes, independent of filename."""
    return hashlib.sha256(raw).hexdigest()


def lookup(digest, requested):
    """Return which of the requested analyses are already cached for this content."""
    snapshot = _get_client().collection(COLLECTION).document(digest).get()

    if not snapshot.exists:
        return CacheLookup(False, {}, tuple(requested))

    document = snapshot.to_dict()

    # Results produced by a different analyser are stale; recompute everything.
    if document.get("analyser_version") != ANALYSER_VERSION:
        return CacheLookup(True, {}, tuple(requested))

    stored = document.get("results") or {}
    cached = {name: _decode(name, stored[name]) for name in requested if name in stored}
    missing = tuple(name for name in requested if name not in stored)
    return CacheLookup(True, cached, missing)


def save(digest, new_results, object_name, size_bytes, is_new, served_from_cache):
    """Merge newly computed results and update access counters."""
    now = datetime.now(timezone.utc)

    document = {
        "content_hash": digest,
        "analyser_version": ANALYSER_VERSION,
        "size_bytes": size_bytes,
        "last_seen_as": object_name,
        "last_accessed_at": now,
        "hit_count": firestore.Increment(1 if served_from_cache else 0),
        "miss_count": firestore.Increment(0 if served_from_cache else 1),
    }

    if new_results:
        document["results"] = {n: _encode(n, v) for n, v in new_results.items()}

    if is_new:
        document["first_seen_as"] = object_name
        document["first_seen_at"] = now

    _get_client().collection(COLLECTION).document(digest).set(document, merge=True)


def _encode(name, value):
    fields = _PAIR_FIELDS.get(name)
    if fields is None:
        return value
    key, count = fields
    return [{key: item[0], count: item[1]} for item in value]


def _decode(name, value):
    fields = _PAIR_FIELDS.get(name)
    if fields is None:
        return value
    key, count = fields
    return [[item[key], item[count]] for item in value]