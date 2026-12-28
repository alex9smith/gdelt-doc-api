from gdeltdoc.validation import VALID_SORT_TYPES, validate_sort, validate_tone
import unittest


class ValidateToneTestCase(unittest.TestCase):
    def test_valid_tone_doesnt_raise_error(self):
        validate_tone(">5")

    def test_raises_when_comparator_missing(self):
        with self.assertRaises(ValueError):
            validate_tone("10")

    def test_raises_when_equals_in_comparator(self):
        with self.assertRaises(ValueError):
            validate_tone(">=10")

    def test_raises_when_multiple_tones(self):
        with self.assertRaises(NotImplementedError):
            validate_tone([">5", "<10"])


class ValidateSortTestCase(unittest.TestCase):
    def test_valid_sort_doesnt_raise_error(self):
        for sort in VALID_SORT_TYPES:
            validate_sort(sort)

    def test_raises_when_sort_not_recognised(self):
        with self.assertRaises(ValueError):
            validate_sort("Relevance")

    def test_raises_when_sort_has_wrong_case(self):
        with self.assertRaises(ValueError):
            validate_sort("datedesc")
