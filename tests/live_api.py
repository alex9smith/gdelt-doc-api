"""
Checks against the real GDELT API, to find out if its behaviour changes.

These are slow and can be rate limited, so they're not discovered by
`python -m unittest`. Run them with `python -m unittest tests.live_api`
"""

import time
import unittest

import requests

from gdeltdoc import GdeltDoc, Filters
from gdeltdoc.errors import RateLimitError

# How long to wait before each attempt, in seconds. The API allows one request every
# 5 seconds, but it can take much longer than that to recover once we're rate limited.
WAIT_BEFORE_ATTEMPTS = [6, 60, 120]

# Longer than the default because we'd rather wait than fail when the API is slow
TIMEOUT = 240

RETRYABLE_ERRORS = (RateLimitError, requests.ConnectionError, requests.Timeout)


class LiveApiTestCase(unittest.TestCase):
    def request(self, function, *args):
        for attempt, wait in enumerate(WAIT_BEFORE_ATTEMPTS, start=1):
            time.sleep(wait)
            try:
                return function(*args)
            except RETRYABLE_ERRORS:
                if attempt == len(WAIT_BEFORE_ATTEMPTS):
                    raise

    def setUp(self):
        self.client = GdeltDoc(timeout=TIMEOUT)
        self.filters = Filters(keyword="environment", timespan="1d", num_records=3)

    def test_article_search(self):
        articles = self.request(self.client.article_search, self.filters)
        self.assertGreaterEqual(articles.shape[0], 1)
        self.assertIn("url", articles.columns)

    def test_timeline_search(self):
        for mode in [
            "timelinevol",
            "timelinevolraw",
            "timelinelang",
            "timelinetone",
            "timelinesourcecountry",
        ]:
            with self.subTest(mode):
                result = self.request(self.client.timeline_search, mode, self.filters)
                self.assertGreaterEqual(result.shape[0], 1)
                self.assertIn("datetime", result.columns)

    def test_invalid_query(self):
        with self.assertRaisesRegex(ValueError, "The query was not valid"):
            self.request(self.client._query, "artlist", "environment&timespan=mins15")
