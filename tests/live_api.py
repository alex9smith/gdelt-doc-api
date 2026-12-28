"""
Checks against the real GDELT API, to find out if its behaviour changes.

These are slow and can be rate limited, so they're not discovered by
`python -m unittest`. Run them with `python -m unittest tests.live_api`
"""

import time
import unittest

from gdeltdoc import GdeltDoc, Filters
from gdeltdoc.errors import RateLimitError

# The API allows one request every 5 seconds
SECONDS_BETWEEN_REQUESTS = 6
MAX_ATTEMPTS = 5


class LiveApiTestCase(unittest.TestCase):
    def request(self, function, *args):
        for attempt in range(1, MAX_ATTEMPTS + 1):
            time.sleep(SECONDS_BETWEEN_REQUESTS * attempt)
            try:
                return function(*args)
            except RateLimitError:
                if attempt == MAX_ATTEMPTS:
                    raise

    def setUp(self):
        self.filters = Filters(keyword="environment", timespan="1d", num_records=3)

    def test_article_search(self):
        articles = self.request(GdeltDoc().article_search, self.filters)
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
                result = self.request(GdeltDoc().timeline_search, mode, self.filters)
                self.assertGreaterEqual(result.shape[0], 1)
                self.assertIn("datetime", result.columns)

    def test_invalid_query(self):
        with self.assertRaisesRegex(ValueError, "The query was not valid"):
            self.request(GdeltDoc()._query, "artlist", "environment&timespan=mins15")
