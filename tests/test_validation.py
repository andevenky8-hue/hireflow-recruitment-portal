import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validation import validate_records, can_transition


class ValidationTests(unittest.TestCase):
    def test_normal_record_is_accepted(self):
        rows = [{"application_id":"T-1","role":"owner","status":"pending","submitted_date":"Submitted Date 1","reviewer_role":"recruiter"}]
        valid, errors = validate_records(rows)
        self.assertEqual(len(valid), 1)
        self.assertEqual(errors, [])

    def test_empty_input_is_rejected(self):
        valid, errors = validate_records([])
        self.assertEqual(valid, [])
        self.assertTrue(errors)

    def test_invalid_status_and_transition_are_rejected(self):
        rows = [{"application_id":"T-3","role":"agent","status":"approved","submitted_date":"Submitted Date 3","reviewer_role":"viewer"}]
        valid, errors = validate_records(rows)
        self.assertEqual(valid, [])
        self.assertTrue(errors)
        self.assertFalse(can_transition("closed", "open"))


if __name__ == "__main__":
    unittest.main()
