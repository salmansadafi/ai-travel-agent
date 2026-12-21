import os
import unittest
from datetime import date, timedelta
from unittest.mock import Mock, patch

from agents.tools.flights_finder import flights_finder
from agents.tools.hotels_finder import hotels_finder


class SearchToolTests(unittest.TestCase):
    def setUp(self):
        self.outbound = (date.today() + timedelta(days=30)).isoformat()
        self.return_date = (date.today() + timedelta(days=32)).isoformat()

    @patch.dict(os.environ, {}, clear=True)
    @patch('agents.tools.flights_finder.serpapi.search')
    def test_missing_api_key_returns_actionable_error(self, search):
        result = flights_finder.invoke({
            'params': {
                'departure_airport': 'IST',
                'arrival_airport': 'MAD',
                'outbound_date': self.outbound,
                'return_date': self.return_date,
                'adults': 1,
            },
        })
        self.assertEqual(result['code'], 'missing_api_key')
        search.assert_not_called()

    @patch.dict(os.environ, {'SERPAPI_API_KEY': 'test-key'})
    @patch('agents.tools.flights_finder.serpapi.search')
    def test_invalid_flight_dates_do_not_call_provider(self, search):
        result = flights_finder.invoke({
            'params': {
                'departure_airport': 'IST',
                'arrival_airport': 'MAD',
                'outbound_date': 'not-a-date',
                'return_date': self.return_date,
                'adults': 1,
            },
        })
        self.assertEqual(result['code'], 'invalid_dates')
        search.assert_not_called()

    @patch.dict(os.environ, {'SERPAPI_API_KEY': 'test-key'})
    @patch('agents.tools.flights_finder.serpapi.search')
    def test_one_way_flight_search_still_returns_options(self, search):
        flight = {'price': 250, 'flights': []}
        search.return_value = Mock(data={'best_flights': [flight]})
        result = flights_finder.invoke({
            'params': {
                'departure_airport': 'IST',
                'arrival_airport': 'MAD',
                'outbound_date': self.outbound,
                'return_date': None,
                'adults': 1,
            },
        })
        self.assertEqual(result, {'outbound_flights': [flight]})
        search.assert_called_once()

    @patch.dict(os.environ, {'SERPAPI_API_KEY': 'test-key'})
    @patch('agents.tools.flights_finder.serpapi.search')
    def test_round_trip_options_remain_matched_and_hide_internal_tokens(self, search):
        outbound = {'departure_token': 'private-outbound-token', 'price': 250, 'flights': []}
        return_flight = {'booking_token': 'private-booking-token', 'price': 220, 'flights': []}
        search.side_effect = [
            Mock(data={'best_flights': [outbound]}),
            Mock(data={'best_flights': [return_flight]}),
        ]
        result = flights_finder.invoke({
            'params': {
                'departure_airport': 'ist',
                'arrival_airport': 'mad',
                'outbound_date': self.outbound,
                'return_date': self.return_date,
                'adults': 1,
            },
        })
        self.assertEqual(result['trip_options'][0]['outbound_flight']['price'], 250)
        self.assertEqual(result['trip_options'][0]['return_flights'][0]['price'], 220)
        self.assertNotIn('departure_token', result['trip_options'][0]['outbound_flight'])
        self.assertNotIn('booking_token', result['trip_options'][0]['return_flights'][0])
        self.assertEqual(search.call_args_list[0].args[0]['departure_id'], 'IST')
        self.assertEqual(search.call_count, 2)

    @patch.dict(os.environ, {'SERPAPI_API_KEY': 'test-key'})
    @patch('agents.tools.hotels_finder.serpapi.search')
    def test_empty_hotel_results_are_reported(self, search):
        search.return_value = Mock(data={})
        result = hotels_finder.invoke({
            'params': {
                'q': 'Madrid',
                'check_in_date': self.outbound,
                'check_out_date': self.return_date,
                'adults': 1,
                'rooms': 1,
            },
        })
        self.assertEqual(result['code'], 'no_results')
        search.assert_called_once()

    @patch.dict(os.environ, {'SERPAPI_API_KEY': 'test-key'})
    @patch('agents.tools.hotels_finder.serpapi.search')
    def test_successful_hotel_search_preserves_results(self, search):
        properties = [{'name': 'Example Hotel'}]
        search.return_value = Mock(data={'properties': properties})
        result = hotels_finder.invoke({
            'params': {
                'q': 'Madrid',
                'check_in_date': self.outbound,
                'check_out_date': self.return_date,
                'adults': 1,
                'rooms': 1,
            },
        })
        self.assertEqual(result, properties)
        search.assert_called_once()

    @patch.dict(os.environ, {'SERPAPI_API_KEY': 'test-key'})
    @patch('agents.tools.flights_finder.serpapi.search')
    def test_provider_http_error_is_sanitized(self, search):
        error = RuntimeError('request failed')
        error.status_code = 429
        search.side_effect = error
        result = flights_finder.invoke({
            'params': {
                'departure_airport': 'IST',
                'arrival_airport': 'MAD',
                'outbound_date': self.outbound,
                'return_date': self.return_date,
                'adults': 1,
            },
        })
        self.assertEqual(result['code'], 'api_quota')
        self.assertNotIn('test-key', result['error'])


if __name__ == '__main__':
    unittest.main()
