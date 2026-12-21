import unittest
from datetime import date

from agents.tools.validation import validate_date_range, validate_iata_code


class ValidateDateRangeTests(unittest.TestCase):
    def test_accepts_future_range(self):
        error = validate_date_range(
            '2027-01-10', '2027-01-12', 'Outbound date', 'Return date',
            today=date(2027, 1, 1),
        )
        self.assertIsNone(error)

    def test_rejects_past_or_reversed_dates(self):
        past_error = validate_date_range(
            '2026-12-31', None, 'Outbound date', 'Return date',
            today=date(2027, 1, 1),
        )
        reversed_error = validate_date_range(
            '2027-01-12', '2027-01-10', 'Check-in date', 'Check-out date',
            today=date(2027, 1, 1),
        )
        self.assertIn('past', past_error)
        self.assertIn('after', reversed_error)

    def test_rejects_invalid_date_format(self):
        error = validate_date_range(
            '01-10-2027', None, 'Outbound date', 'Return date',
            today=date(2027, 1, 1),
        )
        self.assertIn('YYYY-MM-DD', error)

    def test_validates_iata_code(self):
        self.assertIsNone(validate_iata_code('MAD', 'Arrival airport'))
        self.assertIsNotNone(validate_iata_code('Madrid', 'Arrival airport'))


if __name__ == '__main__':
    unittest.main()
