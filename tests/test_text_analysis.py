import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from analysis import (
    analyse_file,
    sentence_length_stats,
    sentence_start_words,
    word_frequency,
)


def temp_file(content):
    handle = tempfile.NamedTemporaryFile(
        mode="w", suffix=".txt", delete=False, encoding="utf-8"
    )
    handle.write(content)
    handle.close()
    return handle.name


class AnalysisTestCase(unittest.TestCase):
    def setUp(self):
        self.paths = []

    def tearDown(self):
        for path in self.paths:
            os.remove(path)

    def make(self, content):
        path = temp_file(content)
        self.paths.append(path)
        return path


class TestWordFrequency(AnalysisTestCase):
    def test_excludes_stop_words(self):
        path = self.make("The cat sat on the mat. The cat ran.")
        result = dict(word_frequency(path))
        self.assertNotIn("the", result)
        self.assertNotIn("on", result)
        self.assertEqual(result["cat"], 2)

    def test_is_case_insensitive(self):
        path = self.make("Apple apple APPLE banana.")
        self.assertEqual(dict(word_frequency(path))["apple"], 3)

    def test_keeps_contractions_intact(self):
        path = self.make("Won't won't cannot.")
        self.assertEqual(dict(word_frequency(path))["won't"], 2)

    def test_respects_top_n(self):
        path = self.make("alpha beta gamma delta epsilon.")
        self.assertEqual(len(word_frequency(path, top_n=3)), 3)


class TestSentenceStartWords(AnalysisTestCase):
    def test_counts_first_word_of_each_sentence(self):
        path = self.make("The dog ran. The cat slept. A bird flew.")
        result = dict(sentence_start_words(path))
        self.assertEqual(result["the"], 2)
        self.assertEqual(result["a"], 1)

    def test_retains_stop_words(self):
        path = self.make("The sun rose. The sky was clear.")
        self.assertEqual(dict(sentence_start_words(path))["the"], 2)

    def test_splits_across_line_breaks(self):
        path = self.make("First one here.\nSecond one here.")
        self.assertEqual(dict(sentence_start_words(path))["second"], 1)


class TestSentenceLengthStats(AnalysisTestCase):
    def test_known_values(self):
        path = self.make(
            "One two three. One two three four five. "
            "One two three four five six seven."
        )
        stats = sentence_length_stats(path)
        self.assertEqual(stats["sentence_count"], 3)
        self.assertAlmostEqual(stats["mean"], 5.0)
        self.assertEqual(stats["median"], 5)
        self.assertAlmostEqual(stats["stdev"], 1.632993, places=5)

    def test_empty_file(self):
        path = self.make("")
        self.assertEqual(sentence_length_stats(path)["sentence_count"], 0)


class TestAnalyseFile(AnalysisTestCase):
    def test_runs_selected_analyses_only(self):
        path = self.make("The cat sat. The dog ran.")
        results = analyse_file(path, analyses=("word_frequency",))
        self.assertEqual(list(results), ["word_frequency"])

    def test_rejects_unknown_analysis(self):
        path = self.make("Text here.")
        with self.assertRaises(ValueError):
            analyse_file(path, analyses=("sentiment",))