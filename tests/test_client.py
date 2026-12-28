import json
import unittest
import unittest.mock
from pathlib import Path

import pandas as pd
import responses

from gdeltdoc import GdeltDoc, Filters, near, repeat
from gdeltdoc.errors import InvalidQueryError, RateLimitError
from tests.test_errors import build_response

API_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(mode: str) -> dict:
    return json.loads((FIXTURES / f"{mode}.json").read_text(encoding="utf-8"))


class MockApiTestCase(unittest.TestCase):
    """
    Replaces the GDELT API with canned responses. Any request that hasn't been
    mocked raises a `ConnectionError`, so these tests never use the network.
    """

    def setUp(self):
        self.api = responses.RequestsMock()
        self.api.start()
        self.addCleanup(self.api.stop)
        self.filters = Filters(keyword="environment", timespan="1d")

    def mock_response(self, body) -> None:
        self.api.get(API_URL, json=body)


class ArticleSearchTestCase(MockApiTestCase):
    """
    Test that the API client behaves correctly when doing an article search query
    """

    def test_returns_the_articles_as_a_df(self):
        fixture = load_fixture("artlist")
        self.mock_response(fixture)
        articles = GdeltDoc().article_search(self.filters)

        self.assertEqual(
            list(articles.columns),
            [
                "url",
                "url_mobile",
                "title",
                "seendate",
                "socialimage",
                "domain",
                "language",
                "sourcecountry",
            ],
        )
        self.assertIsInstance(articles["seendate"].dtype, pd.DatetimeTZDtype)
        articles["seendate"] = articles["seendate"].dt.strftime("%Y%m%dT%H%M%SZ")
        self.assertEqual(articles.to_dict("records"), fixture["articles"])

    def test_keeps_articles_with_an_invalid_date(self):
        fixture = load_fixture("artlist")
        fixture["articles"][0]["seendate"] = ""
        self.mock_response(fixture)
        articles = GdeltDoc().article_search(self.filters)
        self.assertEqual(
            list(articles["seendate"].isna()),
            [True] + [False] * (len(fixture["articles"]) - 1),
        )

    def test_handles_empty_API_response(self):
        expected_columns = list(load_fixture("artlist")["articles"][0])
        for body in [{}, {"articles": []}]:
            with self.subTest(body):
                self.api.reset()
                self.mock_response(body)
                articles = GdeltDoc().article_search(self.filters)
                self.assertTrue(articles.empty)
                self.assertEqual(list(articles.columns), expected_columns)
                self.assertIsInstance(articles["seendate"].dtype, pd.DatetimeTZDtype)


class TimelineSearchTestCase(MockApiTestCase):
    """
    Test that the various modes of timeline search behave correctly.
    """

    def test_each_mode_returns_a_column_per_series(self):
        for mode in [
            "timelinevol",
            "timelinevolraw",
            "timelinelang",
            "timelinetone",
            "timelinesourcecountry",
        ]:
            with self.subTest(mode):
                fixture = load_fixture(mode)
                self.api.reset()
                self.mock_response(fixture)
                result = GdeltDoc().timeline_search(mode, self.filters)

                series = fixture["timeline"]
                expected_columns = ["datetime"] + [s["series"] for s in series]
                if mode == "timelinevolraw":
                    expected_columns.append("All Articles")
                self.assertEqual(list(result.columns), expected_columns)

                for s in series:
                    self.assertEqual(
                        list(result[s["series"]]), [e["value"] for e in s["data"]]
                    )

                self.assertIsInstance(result["datetime"].dtype, pd.DatetimeTZDtype)
                self.assertEqual(
                    list(result["datetime"].dt.strftime("%Y%m%dT%H%M%SZ")),
                    [e["date"] for e in series[0]["data"]],
                )

    def test_vol_raw_includes_the_total_number_of_articles(self):
        fixture = load_fixture("timelinevolraw")
        self.mock_response(fixture)
        result = GdeltDoc().timeline_search("timelinevolraw", self.filters)
        self.assertEqual(
            list(result["All Articles"]),
            [e["norm"] for e in fixture["timeline"][0]["data"]],
        )

    def test_lines_up_series_with_different_dates(self):
        fixture = load_fixture("timelinelang")
        first, second = fixture["timeline"][:2]
        fixture["timeline"] = [first, second]
        dates = [e["date"] for e in first["data"]]
        # The first series is missing the first date and the second is missing the last
        first["data"].pop(0)
        second["data"].pop()
        self.mock_response(fixture)
        result = GdeltDoc().timeline_search("timelinelang", self.filters)

        self.assertEqual(
            list(result["datetime"].dt.strftime("%Y%m%dT%H%M%SZ")), dates
        )
        for series in [first, second]:
            expected = {e["date"]: e["value"] for e in series["data"]}
            values = result[series["series"]]
            for date, value in zip(dates, values):
                if date in expected:
                    self.assertEqual(value, expected[date])
                else:
                    self.assertTrue(pd.isna(value))

    def test_handles_empty_API_response(self):
        for body in [{}, {"timeline": []}]:
            with self.subTest(body):
                self.api.reset()
                self.mock_response(body)
                result = GdeltDoc().timeline_search("timelinetone", self.filters)
                self.assertIsInstance(result, pd.DataFrame)
                self.assertTrue(result.empty)

    def test_unsupported_mode(self):
        with self.assertRaisesRegex(ValueError, "not in supported API modes"):
            GdeltDoc().timeline_search("unsupported", self.filters)


class QueryTestCase(MockApiTestCase):
    def test_sends_the_filters_and_mode_to_the_api(self):
        self.mock_response({})
        GdeltDoc()._query("artlist", self.filters.query_string)

        request = self.api.calls[0].request
        self.assertEqual(
            request.params,
            {
                "query": '"environment" ',
                "timespan": "1d",
                "maxrecords": "250",
                "mode": "artlist",
                "format": "json",
            },
        )
        self.assertIn("GDELT DOC Python API client", request.headers["User-Agent"])

    def test_limits_the_number_of_characters_removed_from_the_response(self):
        self.api.get(
            API_URL, body=b'{"a": "\x01\x01"}', content_type="application/json"
        )
        client = GdeltDoc(max_characters_to_remove=2)
        self.assertEqual(client._query("artlist", ""), {"a": "  "})

        client = GdeltDoc(max_characters_to_remove=1)
        with self.assertRaisesRegex(ValueError, "after removing 1 characters"):
            client._query("artlist", "")

    def test_sets_a_timeout(self):
        cases = [
            (GdeltDoc(), 120),
            (GdeltDoc(timeout=30), 30),
            (GdeltDoc(timeout=None), None),
        ]
        for client, expected in cases:
            with self.subTest(expected):
                self.api.reset()
                self.mock_response({})
                client._query("artlist", self.filters.query_string)
                self.assertEqual(
                    self.api.calls[0].request.req_kwargs["timeout"], expected
                )

    def test_special_characters_are_sent_as_part_of_the_query(self):
        cases = [
            ({"keyword": "AT&T"}, '"AT&T" '),
            ({"keyword": ["C#", "C++"]}, "(C# OR C++) "),
            ({"keyword": "AT&T 50% off"}, '"AT&T 50% off" '),
            ({"near": near(5, "AT&T", "profit")}, 'near5:"AT&T profit" '),
            ({"repeat": repeat(3, "R&D")}, 'repeat3:"R&D" '),
        ]
        for filters, expected in cases:
            with self.subTest(filters):
                self.api.reset()
                self.mock_response({})
                GdeltDoc().article_search(Filters(timespan="1d", **filters))
                self.assertEqual(
                    self.api.calls[0].request.params,
                    {
                        "query": expected,
                        "timespan": "1d",
                        "maxrecords": "250",
                        "mode": "artlist",
                        "format": "json",
                    },
                )

    def test_handles_invalid_query_string(self):
        message = (FIXTURES / "invalid_query.html").read_text(encoding="utf-8")
        self.api.get(API_URL, body=message, content_type="text/html; charset=utf-8")
        with self.assertRaises(InvalidQueryError) as context:
            GdeltDoc()._query("artlist", "environment&timespan=mins15")
        self.assertEqual(
            str(context.exception),
            "The query was not valid. The API error message was: " + message.strip(),
        )
        # So that existing code which catches this still works
        self.assertIsInstance(context.exception, ValueError)

    def test_raises_an_error_when_response_is_bad_status_code(self):
        with unittest.mock.patch("requests.get", return_value=build_response(429)):
            with self.assertRaises(RateLimitError):
                GdeltDoc()._query("artlist", "")
