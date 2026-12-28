import sys
import unittest
from datetime import datetime, timedelta, timezone

import pandas as pd

from gdeltdoc.helpers import encode_special_characters, format_date, load_json


class FormatDateTestCase(unittest.TestCase):
    def test_returns_string_input(self):
        date = "2020-01-01"
        self.assertEqual("20200101000000", format_date(date))

    def test_converts_a_datetime_to_string_in_correct_format(self):
        date = datetime(year=2020, month=1, day=1, hour=12, minute=30, second=30)
        self.assertEqual("20200101123030", format_date(date))

    def test_raises_when_a_string_is_not_in_the_right_format(self):
        for date in ["01/02/2024", "20240201", "2024-02-30", "2024-02-01 12:00", ""]:
            with self.subTest(date):
                with self.assertRaisesRegex(ValueError, "Must be in YYYY-MM-DD"):
                    format_date(date)

    def test_converts_datetimes_with_a_timezone_to_utc(self):
        date = datetime(2020, 1, 1, 2, tzinfo=timezone(timedelta(hours=5)))
        self.assertEqual("20191231210000", format_date(date))

    def test_accepts_pandas_timestamps(self):
        cases = {
            "2020-01-01 12:30:30": "20200101123030",
            "2020-01-01 12:30:30+05:00": "20200101073030",
        }
        for timestamp, expected in cases.items():
            with self.subTest(timestamp):
                self.assertEqual(expected, format_date(pd.Timestamp(timestamp)))

    def test_raises_when_type_is_unsupported(self):
        with self.assertRaisesRegex(ValueError, "Unsupported type for date"):
            format_date(20200101)


class LoadJsonTestCase(unittest.TestCase):
    def test_loads_valid_json(self):
        for message in ['{"a": [1, 2]}', b'{"a": [1, 2]}']:
            with self.subTest(message=message):
                self.assertEqual(load_json(message), {"a": [1, 2]})

    def test_replaces_illegal_characters_with_a_space(self):
        cases = {
            "control character": (b'{"a": "x\x01y"}', {"a": "x y"}),
            "invalid escape": (b'{"a": "x\\dy"}', {"a": "x dy"}),
            "several characters": (b'{"a": "\x01x\x02y\x03"}', {"a": " x y "}),
        }
        for name, (message, expected) in cases.items():
            with self.subTest(name):
                self.assertEqual(load_json(message), expected)

    def test_limits_the_number_of_replacements(self):
        message = b'{"a": "\x01\x01\x01"}'
        self.assertEqual(load_json(message, 3), {"a": "   "})
        with self.assertRaisesRegex(ValueError, "after removing 2 characters"):
            load_json(message, 2)

    def test_can_replace_more_characters_than_the_python_recursion_limit(self):
        count = sys.getrecursionlimit() + 1
        message = b'{"a": "' + b"\x01" * count + b'"}'
        self.assertEqual(load_json(message, count), {"a": " " * count})

    def test_replaces_invalid_utf8(self):
        self.assertEqual(load_json(b'{"a": "x\xffy"}'), {"a": "x\ufffdy"})

    def test_raises_when_the_message_is_empty_or_incomplete(self):
        for message in [b"", b'{"a": [1, 2', b'{"a": "x']:
            with self.subTest(message):
                with self.assertRaisesRegex(ValueError, "empty or incomplete"):
                    load_json(message)


class EncodeSpecialCharactersTestCase(unittest.TestCase):
    def test_encodes_special_characters(self):
        cases = {
            "climate change": "climate change",
            "AT&T": "AT%26T",
            "C#": "C%23",
            "C++": "C%2B%2B",
            "50% off": "50%25 off",
            "AT%26T": "AT%26T",
        }
        for value, expected in cases.items():
            with self.subTest(value):
                self.assertEqual(encode_special_characters(value), expected)
