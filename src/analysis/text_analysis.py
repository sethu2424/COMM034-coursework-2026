"""Linguistic analysis of plain-text files (COMM034 Task A1)."""

import re
import statistics
from collections import Counter

STOP_WORDS = frozenset({
    "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your",
    "yours", "yourself", "yourselves", "he", "him", "his", "himself", "she",
    "her", "hers", "herself", "it", "its", "itself", "they", "them", "their",
    "theirs", "themselves", "what", "which", "who", "whom", "this", "that",
    "these", "those", "am", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "having", "do", "does", "did", "doing", "a", "an",
    "the", "and", "but", "if", "or", "because", "as", "until", "while", "of",
    "at", "by", "for", "with", "about", "against", "between", "into",
    "through", "during", "before", "after", "above", "below", "to", "from",
    "up", "down", "in", "out", "on", "off", "over", "under", "again",
    "further", "then", "once", "here", "there", "when", "where", "why", "how",
    "all", "any", "both", "each", "few", "more", "most", "other", "some",
    "such", "no", "nor", "not", "only", "own", "same", "so", "than", "too",
    "very", "s", "t", "can", "will", "just", "don", "should", "now",
})

ANALYSES = ("word_frequency", "sentence_starts", "sentence_lengths")

# A word is a run of letters and apostrophes, so contractions stay intact.
_WORD_RE = re.compile(r"[A-Za-z']+")
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


def word_frequency(filepath, top_n=50):
    """Return the top_n most frequent words, excluding stop words."""
    return _word_frequency(_read(filepath), top_n)


def sentence_start_words(filepath, top_n=30):
    """Return the top_n most frequent sentence-opening words."""
    return _sentence_start_words(_read(filepath), top_n)


def sentence_length_stats(filepath):
    """Return count, mean, median and standard deviation of sentence length."""
    return _sentence_length_stats(_read(filepath))


def analyse_text(text, analyses=ANALYSES):
    """Run any combination of analyses on an in-memory string."""
    unknown = set(analyses) - set(ANALYSES)
    if unknown:
        raise ValueError(f"Unknown analyses: {sorted(unknown)}")

    results = {}
    if "word_frequency" in analyses:
        results["word_frequency"] = _word_frequency(text)
    if "sentence_starts" in analyses:
        results["sentence_starts"] = _sentence_start_words(text)
    if "sentence_lengths" in analyses:
        results["sentence_lengths"] = _sentence_length_stats(text)
    return results


def analyse_file(filepath, analyses=ANALYSES):
    """Run any combination of analyses on a file, reading it only once."""
    return analyse_text(_read(filepath), analyses)


def _read(filepath):
    with open(filepath, encoding="utf-8", errors="ignore") as handle:
        return handle.read()


def _tokenise(text):
    return [word.lower() for word in _WORD_RE.findall(text)]


def _split_sentences(text):
    # Collapse newlines first, or line breaks mid-sentence defeat the split.
    return [s for s in _SENTENCE_RE.split(" ".join(text.split())) if s]


def _word_frequency(text, top_n=50):
    words = (w for w in _tokenise(text) if w not in STOP_WORDS)
    return Counter(words).most_common(top_n)


def _sentence_start_words(text, top_n=30):
    # Stop words are retained here: sentences legitimately open with them,
    # so filtering would discard the signal being measured.
    starts = []
    for sentence in _split_sentences(text):
        words = _tokenise(sentence)
        if words:
            starts.append(words[0])
    return Counter(starts).most_common(top_n)


def _sentence_length_stats(text):
    lengths = [n for n in (len(_tokenise(s)) for s in _split_sentences(text)) if n]
    if not lengths:
        return {"sentence_count": 0, "mean": 0.0, "median": 0.0, "stdev": 0.0}

    return {
        "sentence_count": len(lengths),
        "mean": statistics.mean(lengths),
        "median": statistics.median(lengths),
        # Population stdev: every sentence in the file is present, not a sample.
        "stdev": statistics.pstdev(lengths),
    }