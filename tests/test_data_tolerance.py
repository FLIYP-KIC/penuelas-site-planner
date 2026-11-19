"""Saved results may differ from a rebuild only by platform rounding."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from data_tolerance import differences


class DifferenceTests(unittest.TestCase):
    def test_numbers_within_the_tolerance_match(self):
        self.assertEqual(differences({'a': [1.0, 2.0]}, {'a': [1.05, 1.95]}, 0.1), [])

    def test_numbers_beyond_the_tolerance_are_reported_with_their_path(self):
        self.assertEqual(differences({'a': [1.0]}, {'a': [1.5]}, 0.1), ['a[0]: saved 1.0, rebuilt 1.5'])

    def test_changed_text_is_reported(self):
        self.assertEqual(len(differences({'a': 'x'}, {'a': 'y'}, 0.1)), 1)

    def test_added_or_missing_entries_are_reported(self):
        self.assertTrue(differences({'a': 1}, {'b': 1}, 0.1))
        self.assertTrue(differences([1, 2], [1], 0.1))

    def test_a_flag_is_never_treated_as_a_number(self):
        self.assertTrue(differences({'a': True}, {'a': 1}, 0.1))


if __name__ == '__main__':
    unittest.main()
